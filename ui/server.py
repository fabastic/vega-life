"""A small local server for watching and setting up a life. Standard library only.

    python ui/server.py            then open http://127.0.0.1:8765
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
import hashlib
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from vegalife import factors as fx          # noqa: E402
from vegalife import growth                 # noqa: E402
from vegalife import proc                   # noqa: E402
from vegalife.brainmap import BrainMap      # noqa: E402
from vegalife.family import Family          # noqa: E402
from vegalife.people import Circle          # noqa: E402
from vegalife.trainer import DEFAULTS       # noqa: E402
from vegalife import story                  # noqa: E402

RUNS = ROOT / "runs"
NAME = re.compile(r"[A-Za-z0-9_.-]{1,64}")
SERVER_VERSION = 20                # the page compares this with its own and warns if the server is older
MAX_BODY = 1 << 20                 # largest POST body accepted, in bytes
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; "
       "img-src 'self' data:; "
       "connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'")
WIN_RESERVED = re.compile(r"(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?", re.IGNORECASE)
_cache = {"at": 0.0, "procs": {}}
TRAINER_CMD = re.compile(r"runs[\\/]+([A-Za-z0-9_-]+)[\"']?\s*$")


def parse_seed(seed) -> tuple:
    """(number, phrase). A seed can be a number or any words: the same words always make the same life."""
    t = str(seed if seed is not None else "").strip()
    if not t:
        raise ValueError("give a seed: a number or a few words")
    if t.lstrip("-").isdigit():
        return int(t), ""
    return int(hashlib.sha256(t.lower().encode("utf-8")).hexdigest()[:12], 16) % 10 ** 10, t


def preview(body: dict) -> dict:
    """Everything the seed would give him, before he is born: every factor, his family, his friends. Whatever
    you have moved is kept; the rest follows the seed."""
    seed, phrase = parse_seed(body.get("seed"))
    over = {k: float(v) for k, v in (body.get("factors") or {}).items() if k in fx.ALL}
    F = fx.sample(seed, over, [])
    circle = Circle(F, seed, body.get("friends") or [], bool(body.get("friend_seed", True)))
    fam = Family(F, seed, body.get("family") or None, round(3 * F["siblings"]))
    people = []
    for r in sorted(fam.people, key=lambda r: r.born):
        people.append({"relation": r.relation, "name": r.name, "age_at_his_birth": round(-r.born / 12, 1),
                       "closeness": round(r.closeness, 2), "joins_at_years": round(r.joined / 12, 1),
                       "dies_at_years": None if r.dies_at is None else round(r.dies_at / 12, 1),
                       "lifespan_years": round(r.lifespan / 12, 1) if r.lifespan else None})
    friends = [{"name": f.name, "joined_years": round(f.joined / 12, 1),
                "left_years": None if f.left is None else round(f.left / 12, 1), "closeness": round(f.closeness, 2),
                "kindness": round(f.kindness, 2), "risk": round(f.risk, 2), "studiousness": round(f.studiousness, 2),
                "online": f.online} for f in sorted(circle.friends, key=lambda f: f.joined)]
    return {"seed": seed, "phrase": phrase, "factors": F.to_json(), "family": people, "friends": friends}


def valid_name(name) -> bool:
    """Safe as one path segment: no separators, no "..", not "." itself, not a Windows device name."""
    return (isinstance(name, str) and NAME.fullmatch(name) is not None and ".." not in name
            and name.strip(".") != "" and WIN_RESERVED.fullmatch(name) is None)


def run_dir(name: str) -> Path:
    if not valid_name(name):
        raise ValueError("run names use letters, digits, - _ and . only (up to 64 characters, no '..')")
    d = RUNS / name
    if d.resolve().parent != RUNS.resolve():
        raise ValueError("a run name must stay inside the runs folder")
    return d


def trainer_procs(max_age: float = 30.0) -> dict:
    """{run name: [pids]} found from process command lines. Slow (it scans every python process), so it is used only
    when killing a run that predates the exact pid files, never while listing runs. It runs with no window."""
    if time.time() - _cache["at"] < max_age:
        return _cache["procs"]
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object "
          "{ $_.CommandLine -match 'vegalife.trainer' } | ForEach-Object { \"$($_.ProcessId)|$($_.CommandLine)\" }")
    found: dict = {}
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True,
                             text=True, timeout=30, creationflags=proc.NO_WINDOW).stdout
    except (OSError, subprocess.TimeoutExpired):
        out = ""
    for line in out.splitlines():
        pid, _, cmd = line.partition("|")
        m = TRAINER_CMD.search(cmd.strip())
        if pid.strip().isdigit() and m:
            found.setdefault(m.group(1), []).append(int(pid))
    _cache.update(at=time.time(), procs=found)
    return found


def is_running(d: Path, status: str = "") -> bool:
    """Exact when the run wrote a pid file with a creation time (pid reuse cannot fool it). Never starts a process.
    Older runs with a plain pid file count as running while that pid exists and live.json was written in the last
    ten minutes; a run that has just been started counts as running until its pid file appears."""
    a = proc.alive(d)
    if a is not None:
        return a
    if status not in ("running", "stopping", "starting", None, ""):
        return False
    try:
        fresh = time.time() - (d / "live.json").stat().st_mtime < 600
    except OSError:
        fresh = False
    old = proc.legacy_pid(d)
    if old is not None:
        return fresh and proc.create_time(old) is not None
    try:
        return time.time() - (d / "config.json").stat().st_mtime < 90        # starting: pid not written yet
    except OSError:
        return False


_brains: dict = {}
_brain_lock = threading.Lock()


def brain(d: Path):
    """A run's brain map, loaded once and then extended with whatever new lines the trainer has written since."""
    if not (d / "brain_nodes.jsonl").exists():
        return None
    with _brain_lock:                                      # requests run on several threads
        entry = _brains.get(d.name)
        if entry is None:
            entry = _brains[d.name] = {"bm": BrainMap(None), "pos": None}
        entry["pos"] = entry["bm"].extend(d, entry["pos"])
        return entry["bm"]


def mark(d: Path, status: str) -> None:
    live = d / "live.json"
    try:
        data = json.loads(live.read_text(encoding="utf-8"))
        data["status"] = status
        tmp = live.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        tmp.replace(live)
    except (ValueError, OSError):
        pass


def stop_run(name: str) -> str:
    """Asks the life to stop at its next safe point (seconds, even in the middle of a long step) and save."""
    d = run_dir(name)
    (d / "STOP").write_text("stop", encoding="utf-8")
    return "stopping: it finishes the current step, saves, and ends"


def kill_run(name: str) -> dict:
    """Ends a run's trainer at once. Two independent routes: a KILL file that the trainer's own control thread obeys
    within half a second, and ending the process tree directly. Only a process proven to be this run's trainer is
    ever touched (matching pid and creation time, or its command line for runs that predate pid files)."""
    d = run_dir(name)
    exact = proc.alive(d)
    if exact:
        pids = {proc.read_pidfile(d)["pid"]}
    elif exact is None:
        pids = set(trainer_procs(0).get(name, []))
    else:
        pids = set()
    if not pids:
        (d / "KILL").unlink(missing_ok=True)
        return {"ok": False, "killed": [], "message": "nothing is running for this life"}
    (d / "KILL").write_text("kill", encoding="utf-8")
    for pid in sorted(pids):
        proc.kill_tree(pid)
    deadline = time.time() + 5
    while time.time() < deadline and (proc.alive(d) if exact is not None else name in trainer_procs(0)):
        time.sleep(0.2)
    gone = not (proc.alive(d) if exact is not None else name in trainer_procs(0))
    (d / "KILL").unlink(missing_ok=True)
    if gone:
        mark(d, "killed")
    _cache["at"] = 0.0
    return {"ok": gone, "killed": sorted(pids),
            "message": "killed" if gone else "the process did not end within 5 seconds"}


# Started through a stub that exits at once, so the trainer is not this server's child: stopping or restarting the
# server (which ends its whole process tree) must never end a life. vega-9 was lost for a few minutes that way.
_STUB = ("import json,subprocess,sys\n"
         "a=json.loads(sys.argv[1]);f=open(a['log'],a['mode'],encoding='utf-8')\n"
         "try:\n"
         "    subprocess.Popen(a['args'],cwd=a['cwd'],stdout=f,stderr=subprocess.STDOUT,creationflags=a['flags']|0x01000000)\n"
         "except OSError:\n"
         "    subprocess.Popen(a['args'],cwd=a['cwd'],stdout=f,stderr=subprocess.STDOUT,creationflags=a['flags'])\n")


def spawn_detached(args: list, log: Path, append: bool, env: dict) -> None:
    """A hidden console of its own (not DETACHED_PROCESS: with no console at all, the venv launcher's child python
    opens a visible window), its own process group, out of this server's job and process tree when Windows allows."""
    flags = (proc.NO_WINDOW | 0x00000200) if os.name == "nt" else 0
    a = {"args": args, "cwd": str(ROOT), "log": str(log), "mode": "a" if append else "w", "flags": flags}
    subprocess.Popen([sys.executable, "-c", _STUB, json.dumps(a)], cwd=ROOT, env=env, creationflags=flags,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).wait(timeout=30)


def launch(d: Path, device: str = "", resume: bool = False) -> None:
    """Starts a life's trainer, detached from this server."""
    env = dict(os.environ)
    if device in ("cpu", "cuda"):
        env["VEGA_DEVICE"] = device
    args = [sys.executable, "-m", "vegalife.trainer", str(d)] + (["--resume"] if resume else [])
    spawn_detached(args, d / "trainer.log", resume, env)


# ---------------------------------------------------------------------------- tools: experiments and the population check
def any_life_running() -> bool:
    from vegalife.arena import running_lives                  # arena arms live under runs/_arena
    return any(proc.alive(d) for d in running_lives(RUNS))


def start_experiment(body: dict) -> dict:
    """Fork a life at its last checkpoint into arms and run them one after another (vegalife/experiment.py). On the
    CPU whenever any life is running, so the GPU is never shared."""
    src = run_dir(body.get("run", ""))
    if not (src / "resume.pt").exists():
        raise ValueError(f"{src.name} has no checkpoint to fork from")
    name = str(body.get("name", "")).strip() or f"{src.name}-whatif-{time.strftime('%m%d%H%M')}"
    if not valid_name(name):
        raise ValueError("experiment names use letters, digits, - _ and . only (up to 64 characters, no '..')")
    if (RUNS / f"{name}-running.json").exists() or (RUNS / f"{name}-report.json").exists():
        raise ValueError(f"an experiment called {name} already exists")
    months = max(1, min(240, int(body.get("months", 12))))
    arms = [str(a).strip() for a in body.get("arms", []) if str(a).strip()]
    if not arms:
        raise ValueError("give at least one arm, like poor:state.wealth=0.02")
    from vegalife.experiment import parse_arm
    for a in arms:
        try:
            parse_arm(a)
        except SystemExit as e:
            raise ValueError(str(e))
    device = "cpu" if any_life_running() or body.get("device") == "cpu" else ""
    args = [sys.executable, "-m", "vegalife.experiment", "--from", str(src), "--name", name, "--months", str(months)]
    for a in arms:
        args += ["--arm", a]
    if device:
        args += ["--device", device]
    (RUNS / f"{name}-running.json").write_text(json.dumps({"name": name, "from": src.name, "months": months,
                                                            "arms": arms, "device": device or "cuda",
                                                            "started": time.time()}), encoding="utf-8")
    spawn_detached(args, RUNS / f"{name}-experiment.log", False, dict(os.environ))
    return {"ok": True, "name": name, "device": device or "cuda"}


def experiments() -> list:
    RUNS.mkdir(exist_ok=True)
    out = []
    for f in sorted(RUNS.glob("*-running.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        x = json.loads(f.read_text(encoding="utf-8"))
        if (RUNS / f"{x['name']}-report.json").exists():
            f.unlink(missing_ok=True)
            continue
        log = RUNS / f"{x['name']}-experiment.log"
        tail = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-1:] if log.exists() else []
        out.append(x | {"running": True, "last": tail[0] if tail else "starting"})
    reps = sorted(RUNS.glob("*-report.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:20]
    return out + [json.loads(p.read_text(encoding="utf-8")) for p in reps]


# ---------------------------------------------------------------------------- the arena (vegalife/arena.py)
def arena_catalogue() -> dict:
    from vegalife import arena
    return {"experiments": arena.CATALOGUE, "factors": sorted(fx.ALL), "states": sorted(arena.state_keys()),
            "ablations": list(arena.ABLATIONS), "steps": list(arena.STEP_KINDS), "measures": arena.MEASURES,
            "lives": [d.name for d in sorted(RUNS.iterdir()) if d.is_dir() and (d / "resume.pt").exists()
                      and not d.name.startswith("_")] if RUNS.exists() else []}


def start_arena(body: dict) -> dict:
    """An experiment from the catalogue (by key) or written in the page, run headless in its own process."""
    from vegalife import arena
    exp = arena.load(body["key"]) if body.get("key") in arena.BY_KEY else arena.load(json.dumps(body["experiment"]))
    for k in ("months", "start_age"):
        if body.get(k) not in (None, ""):
            exp[k] = max(0, min(1200, float(body[k]))) if k == "start_age" else max(1, min(1200, int(body[k])))
    errs = arena.validate(exp)
    mode = body.get("mode", "population")
    if mode not in exp["modes"]:
        errs.append(f"this experiment runs in {' or '.join(exp['modes'])} mode")
    if errs:
        raise ValueError("; ".join(errs))
    d = arena.OUT / exp["key"]
    if (d / f"running-{mode}").exists() and time.time() - (d / f"running-{mode}").stat().st_mtime < 6 * 3600:
        raise ValueError(f"{exp['key']} is already running in {mode} mode")
    d.mkdir(parents=True, exist_ok=True)
    (d / "experiment.json").write_text(json.dumps(exp, indent=1), encoding="utf-8")
    args = [sys.executable, "-m", "vegalife.arena", "run", str(d / "experiment.json"), "--mode", mode,
            "--n", str(max(2, min(500, int(body.get("n", 24)))))]
    device = ""
    if mode == "mind":
        live = [m.parent.name for m in arena.OUT.glob("*/running-mind") if time.time() - m.stat().st_mtime < 6 * 3600]
        if live:
            raise ValueError(f"a trained-mind experiment is already running ({', '.join(live)}); one at a time")
        src = run_dir(body.get("run", ""))
        if not (src / "resume.pt").exists():
            raise ValueError(f"{src.name} has no checkpoint to fork from")
        device = "cpu" if any_life_running() or body.get("device") == "cpu" else ""
        args += ["--from", str(src)] + (["--device", device] if device else [])
    (d / f"running-{mode}").write_text(str(time.time()), encoding="utf-8")
    (d / f"report-{mode}.json").unlink(missing_ok=True)
    spawn_detached(args + ["--done", str(d / f"running-{mode}")], d / f"{mode}.log", False, dict(os.environ))
    return {"ok": True, "key": exp["key"], "mode": mode, "device": device or ("cuda" if mode == "mind" else "cpu")}


def arena_runs() -> list:
    from vegalife import arena
    out = []
    if not arena.OUT.exists():
        return out
    for d in sorted(arena.OUT.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        for mode in ("population", "mind"):
            rep_f, run_f, log = d / f"report-{mode}.json", d / f"running-{mode}", d / f"{mode}.log"
            if rep_f.exists():
                out.append({"key": d.name, "mode": mode, "done": True, "report": json.loads(rep_f.read_text(encoding="utf-8"))})
            elif log.exists():                              # running, or it stopped without a report: say why
                tail = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-3:]
                out.append({"key": d.name, "mode": mode, "done": False, "failed": not run_f.exists(),
                            "last": " / ".join(tail)[:400] if tail else "starting"})
    return out


POP = RUNS / "_population"


def start_population(body: dict) -> dict:
    n = max(20, min(2000, int(body.get("n", 200))))
    POP.mkdir(parents=True, exist_ok=True)
    if (POP / "running").exists() and time.time() - (POP / "running").stat().st_mtime < 3600:
        raise ValueError("a population check is already running")
    (POP / "running").write_text(str(n), encoding="utf-8")
    spawn_detached([sys.executable, str(ROOT / "tools" / "population.py"), str(n)], POP / "population.log", False,
                   dict(os.environ))
    return {"ok": True, "lives": n}


def population() -> dict:
    rep = json.loads((POP / "report.json").read_text(encoding="utf-8")) if (POP / "report.json").exists() else None
    return {"report": rep, "running": (POP / "running").exists()}


# ---------------------------------------------------------------------------- talking to him (vegalife/chat.py)
def chat_worker_alive(d: Path) -> bool:
    try:
        w = json.loads((d / "chat.pid").read_text(encoding="utf-8"))
        return w.get("created") is not None and proc.create_time(int(w["pid"])) == w["created"]
    except (OSError, ValueError, KeyError):
        return False


def chat_reply(d: Path, rid: str):
    try:
        lines = (d / "chat_out.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in reversed(lines[-200:]):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("id") == rid:
            return r
    return None


def chat_send(d: Path, message: str, history: list) -> dict:
    """Leaves the message for him. A running life answers it between learning steps; otherwise a small worker
    wakes his last checkpoint to answer. Waits up to 40 s for the reply, then the page polls."""
    message = message.strip()
    if not message:
        raise ValueError("say something first")
    if len(message) > 300:
        raise ValueError("keep it under 300 characters: his whole context is 512 bytes")
    if not (d / "resume.pt").exists() and not (d / "mind.pt").exists() and not is_running(d):
        raise ValueError(f"{d.name} has no saved mind to talk to yet")
    rid = uuid.uuid4().hex[:12]
    hist = [{"who": h.get("who"), "text": str(h.get("text", ""))[:300]} for h in history[-8:] if isinstance(h, dict)]
    with open(d / "chat_in.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"id": rid, "t": time.time(), "message": message, "history": hist}) + "\n")
    live = is_running(d)
    if not live and not chat_worker_alive(d):
        spawn_detached([sys.executable, "-m", "vegalife.chat", str(d)], d / "chat.log", True, dict(os.environ))
    deadline = time.time() + 40
    while time.time() < deadline:
        r = chat_reply(d, rid)
        if r:
            return r
        time.sleep(0.25)
    return {"id": rid, "pending": True,
            "message": "he is still thinking" + ("" if live else " (waking his saved mind can take a minute)")}


def resume_info(d: Path) -> dict:
    """Whether a life can be carried on from its checkpoint, and from what age."""
    ck = d / "resume.pt"
    if not ck.exists():
        return {"resumable": False}
    return {"resumable": True, "checkpoint_at": time.strftime("%Y-%m-%d %H:%M", time.localtime(ck.stat().st_mtime))}


def run_info(p: Path) -> dict:
    info = {"name": p.name, "running": False, "status": "no data", "age_years": None, "params": None,
            "profile": None, "optimizer": None}
    try:
        L = json.loads((p / "live.json").read_text(encoding="utf-8"))
        info.update(status=L.get("status"), age_years=L.get("age_years"), params=L.get("model", {}).get("params"),
                    profile=L.get("profile"), optimizer=L.get("optimizer"))
    except (ValueError, OSError):
        pass
    info["running"] = is_running(p, info["status"] or "")
    if info["status"] == "starting":                     # just launched (or resumed): its pid file may not exist yet
        try:
            info["running"] = info["running"] or time.time() - (p / "live.json").stat().st_mtime < 90
        except OSError:
            pass
    if info["status"] in ("running", "stopping") and not info["running"]:
        info["status"] = "not running (stopped without finishing)"
    info.update(resume_info(p))
    info["resumable"] = info["resumable"] and not info["running"] and not str(info["status"]).startswith("finished")
    return info


class RequestTooLarge(ValueError):
    pass


def refusal(headers, port: int, post: bool) -> str:
    """Why a request is refused, or "" if it may go on. The Host check stops DNS rebinding (another site's domain
    pointed at 127.0.0.1); the Origin and Referer checks stop a page from another site POSTing from the browser."""
    if headers.get("Host") not in (f"localhost:{port}", f"127.0.0.1:{port}"):
        return "bad Host header"
    if post:
        for h in ("Origin", "Referer"):
            v = headers.get(h)
            if v is not None and not any(v == o or v.startswith(o + "/")
                                         for o in (f"http://localhost:{port}", f"http://127.0.0.1:{port}")):
                return "cross-site request"
    return ""


def read_json(headers, rfile) -> dict:
    try:
        n = int(headers.get("Content-Length") or 0)
    except ValueError:
        raise ValueError("bad Content-Length")
    if n < 0:
        raise ValueError("bad Content-Length")
    if n > MAX_BODY:
        raise RequestTooLarge(f"request body is larger than {MAX_BODY} bytes")
    body = json.loads(rfile.read(n) or b"{}")
    if not isinstance(body, dict):
        raise ValueError("the request body must be a JSON object")
    return body


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", CSP)
        super().end_headers()

    def send(self, code: int, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if refusal(self.headers, self.server.server_address[1], post=False):
            return self.send(403, {"error": "refused: this server answers only its own pages"})
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == "/":
                return self.send(200, (ROOT / "ui" / "index.html").read_bytes(), "text/html; charset=utf-8")
            if u.path in ("/classic", "/classic/"):                    # the first interface, kept as it was
                return self.send(200, (ROOT / "ui" / "classic" / "index.html").read_bytes(), "text/html; charset=utf-8")
            if u.path == "/classic/life":
                return self.send(200, (ROOT / "ui" / "classic" / "life.html").read_bytes(), "text/html; charset=utf-8")
            if u.path in ("/classic/brain", "/classic/cortex"):
                return self.send(200, (ROOT / "ui" / "classic" / (u.path.rsplit("/", 1)[1] + ".html")).read_bytes(),
                                 "text/html; charset=utf-8")
            if u.path == "/vega.css":
                return self.send(200, (ROOT / "ui" / "vega.css").read_bytes(), "text/css; charset=utf-8")
            if u.path == "/brain":
                return self.send(200, (ROOT / "ui" / "brain.html").read_bytes(), "text/html; charset=utf-8")
            if u.path == "/cortex":
                return self.send(200, (ROOT / "ui" / "cortex.html").read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/cortex":
                f = run_dir(q.get("run", "")) / "cortex.json"
                if not f.exists():
                    return self.send(200, {"none": True, "message": "No network map yet: it is written every few "
                                           "months by lives started with this version."})
                return self.send(200, f.read_bytes())
            if u.path == "/api/experiments":
                return self.send(200, experiments())
            if u.path == "/api/population":
                return self.send(200, population())
            if u.path == "/arena":
                return self.send(200, (ROOT / "ui" / "arena.html").read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/arena/catalogue":
                return self.send(200, arena_catalogue())
            if u.path == "/api/arena/runs":
                return self.send(200, arena_runs())
            if u.path == "/life":
                return self.send(200, (ROOT / "ui" / "life.html").read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/timeline":
                d = run_dir(q.get("run", ""))
                return self.send(200, {"rows": story.timeline(d), "lanes": story.LANES, "labels": story.LANE_LABEL})
            if u.path in ("/api/places", "/api/story"):
                d = run_dir(q.get("run", ""))
                L = json.loads((d / "live.json").read_text(encoding="utf-8")) if (d / "live.json").exists() else {}
                if u.path == "/api/places":
                    cfg = json.loads((d / "config.json").read_text(encoding="utf-8-sig"))
                    return self.send(200, story.places(L, int(cfg.get("seed", 1))))
                md = story.story_markdown(d).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/markdown; charset=utf-8")
                if q.get("download"):
                    self.send_header("Content-Disposition", f'attachment; filename="{d.name}-life-story.md"')
                self.send_header("Content-Length", str(len(md)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(md)
                return
            if u.path == "/fx.js":
                return self.send(200, (ROOT / "ui" / "fx.js").read_bytes(), "text/javascript; charset=utf-8")
            if u.path == "/theme.css":
                return self.send(200, (ROOT / "ui" / "theme.css").read_bytes(), "text/css; charset=utf-8")
            if u.path == "/api/catalogue":
                return self.send(200, {"factors": fx.catalogue(), "stages": fx.STAGE_LABEL, "defaults": DEFAULTS,
                                       "profiles": growth.PROFILES, "notes": growth.NOTES,
                                       "schedule": growth.describe(growth.PROFILES["full"])})
            if u.path == "/api/runs":
                RUNS.mkdir(exist_ok=True)
                runs = sorted((p for p in RUNS.iterdir() if (p / "config.json").exists()),
                              key=lambda p: p.stat().st_mtime, reverse=True)
                return self.send(200, [run_info(p) for p in runs])
            if u.path == "/api/chat":
                r = chat_reply(run_dir(q.get("run", "")), q.get("id", ""))
                return self.send(200, r or {"id": q.get("id"), "pending": True})
            if u.path == "/api/chat/history":
                d = run_dir(q.get("run", ""))
                out = {}
                try:
                    for line in (d / "chat_out.jsonl").read_text(encoding="utf-8").splitlines()[-200:]:
                        r = json.loads(line)
                        out[r.get("id")] = r
                    turns = []
                    for line in (d / "chat_in.jsonl").read_text(encoding="utf-8").splitlines()[-40:]:
                        m = json.loads(line)
                        turns.append({"id": m["id"], "t": m["t"], "message": m["message"], "reply": out.get(m["id"])})
                except (OSError, ValueError):
                    turns = []
                return self.send(200, {"turns": turns})
            if u.path == "/api/version":
                return self.send(200, {"version": SERVER_VERSION})
            if u.path.startswith("/api/brain/"):
                bm = brain(run_dir(q.get("run", "")))
                if bm is None:
                    return self.send(200, {"none": True, "message": "this life has no brain map (it predates it)"})
                num = lambda k, d: int(q[k]) if q.get(k, "").lstrip("-").isdigit() else d
                if u.path == "/api/brain/top":
                    kinds = set(q["kinds"].split(",")) if q.get("kinds") else None
                    a, b = num("from", -1), num("to", -1)
                    out = bm.top(a * 12 if a >= 0 else None, b * 12 + 11 if b >= 0 else None, min(num("n", 300), 600),
                                 kinds, q.get("q", ""))
                    return self.send(200, out | {"stats": bm.stats()})
                if u.path == "/api/brain/overview":
                    a, b = num("from", -1), num("to", -1)
                    out = bm.overview(a * 12 if a >= 0 else None, b * 12 + 11 if b >= 0 else None)
                    return self.send(200, out | {"stats": bm.stats()})
                if u.path == "/api/brain/node":
                    return self.send(200, bm.neighbourhood(q.get("id", "")))
                if u.path == "/api/brain/trace":
                    return self.send(200, bm.trace(q.get("id", ""), q.get("dir", "up"), min(num("depth", 4), 8),
                                                   min(num("limit", 300), 600)))
            if u.path == "/api/live":
                f = run_dir(q.get("run", "")) / "live.json"
                if not f.exists():
                    return self.send(200, {"status": "starting"})
                raw = f.read_bytes()
                try:
                    L = json.loads(raw)
                except ValueError:
                    return self.send(200, {"status": "starting"})      # caught between writes; the page polls again
                if L.get("status") in ("running", "stopping") and not is_running(f.parent, L["status"]):
                    L["status"] = "not running (stopped without finishing)"   # e.g. the computer slept or restarted
                    return self.send(200, L)
                return self.send(200, raw)
        except (ValueError, OSError) as e:
            return self.send(400, {"error": str(e)})
        self.send(404, {"error": "not found"})

    def do_POST(self):
        if refusal(self.headers, self.server.server_address[1], post=True):
            return self.send(403, {"error": "refused: this server answers only its own pages"})
        u = urlparse(self.path)
        try:
            body = read_json(self.headers, self.rfile)
            if u.path == "/api/preview":                    # before he exists: no run yet
                return self.send(200, preview(body))
            if u.path == "/api/experiment":
                return self.send(200, start_experiment(body))
            if u.path == "/api/population":
                return self.send(200, start_population(body))
            if u.path == "/api/arena/run":
                return self.send(200, start_arena(body))
            d = run_dir(body.get("run", ""))
            if u.path == "/api/start":
                if d.exists():
                    raise ValueError(f"run {d.name} already exists")
                cfg = {k: body[k] for k in ("seed", "profile", "max_age_years", "factors", "timeline", "sim", "corpus_dir",
                                            "friends", "friend_seed", "family") if k in body}
                cfg["seed"], cfg["seed_phrase"] = parse_seed(body.get("seed", 1))
                for rel in cfg.get("family", []):
                    if not isinstance(rel, dict) or not str(rel.get("relation", "")).strip():
                        raise ValueError("every family member needs a relation")
                for fr in cfg.get("friends", []):
                    if not isinstance(fr, dict) or not str(fr.get("name", "")).strip():
                        raise ValueError("every listed friend needs a name")
                for k in cfg.get("factors", {}):
                    if k not in fx.ALL:
                        raise ValueError(f"unknown factor {k}")
                if cfg.get("profile", "laptop") not in growth.PROFILES:
                    raise ValueError("unknown profile")
                d.mkdir(parents=True)
                (d / "config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
                launch(d, body.get("device", ""))
                return self.send(200, {"ok": True, "run": d.name})
            if u.path == "/api/resume":
                if not d.exists():
                    raise ValueError(f"no run called {d.name}")
                info = run_info(d)
                if info["running"]:
                    raise ValueError(f"{d.name} is already running")
                if not (d / "resume.pt").exists():
                    raise ValueError(f"{d.name} has no checkpoint: it was started before resume existed")
                if str(info["status"]).startswith("finished"):
                    raise ValueError(f"{d.name} has finished its life")
                mark(d, "starting")
                launch(d, body.get("device", ""), resume=True)
                return self.send(200, {"ok": True, "run": d.name, "message": "resuming from the last checkpoint"})
            if u.path == "/api/chat":
                if not d.exists():
                    raise ValueError(f"no run called {d.name}")
                return self.send(200, chat_send(d, str(body.get("message", "")), list(body.get("history", []))))
            if u.path == "/api/intervene":
                if isinstance(body.get("friend"), dict):
                    fr = body["friend"]
                    if not str(fr.get("name", "")).strip():
                        raise ValueError("a friend needs a name")
                    with open(d / "interventions.jsonl", "a", encoding="utf-8") as f:
                        f.write(json.dumps({"friend": fr}) + "\n")
                    return self.send(200, {"ok": True})
                if body.get("key") not in fx.ALL:
                    raise ValueError("unknown factor")
                v = float(body["value"])
                with open(d / "interventions.jsonl", "a", encoding="utf-8") as f:
                    f.write(json.dumps({"key": body["key"], "value": max(0.0, min(1.0, v))}) + "\n")
                return self.send(200, {"ok": True})
            if u.path == "/api/kill":
                if not d.exists():
                    raise ValueError(f"no run called {d.name}")
                return self.send(200, kill_run(d.name))
            if u.path == "/api/stop":
                if not d.exists():
                    raise ValueError(f"no run called {d.name}")
                return self.send(200, {"ok": True, "message": stop_run(d.name)})
        except RequestTooLarge as e:
            return self.send(413, {"error": str(e)})
        except (ValueError, KeyError, OSError) as e:
            return self.send(400, {"error": str(e)})
        self.send(404, {"error": "not found"})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    host = os.environ.get("VEGA_HOST") or "127.0.0.1"          # 0.0.0.0 only when set on purpose
    print(f"Vega life UI on http://127.0.0.1:{port}", flush=True)
    if host != "127.0.0.1":
        print(f"listening on {host}; requests whose Host or Origin is not this computer's are refused", flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()
