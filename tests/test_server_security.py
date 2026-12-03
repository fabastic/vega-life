"""The local UI server's security layer: where it listens, who may call it, what names and bodies it accepts.

Only requests that are refused are sent over HTTP, so nothing here starts a training run or touches the real runs/.
"""
import http.client
import importlib.util
import io
import json
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def server():
    spec = importlib.util.spec_from_file_location("ui_server", ROOT / "ui" / "server.py")
    srv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(srv)
    return srv


@pytest.fixture
def srv(tmp_path, monkeypatch):
    s = server()
    monkeypatch.setattr(s, "RUNS", tmp_path / "runs")
    (tmp_path / "runs").mkdir()
    return s


@pytest.fixture
def live(srv):
    httpd = srv.ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield httpd.server_address[1]
    httpd.shutdown()
    httpd.server_close()


def request(port, method, path, body=None, headers=None):
    """Raw request so the test controls Host, Origin and Content-Length exactly."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
    hdrs = {"Host": f"127.0.0.1:{port}"} | (headers or {})
    for k, v in hdrs.items():
        conn.putheader(k, v)
    if body is not None:
        conn.putheader("Content-Length", str(len(body)))
    conn.endheaders()
    if body is not None:
        conn.send(body)
    r = conn.getresponse()
    data = r.read()
    out = (r.status, {k.lower(): v for k, v in r.getheaders()}, data)
    conn.close()
    return out


@pytest.mark.parametrize("name", ["vega-1", "life_2", "a.b", "v1.0-run", "x" * 64, "-", "_population"])
def test_valid_names_are_accepted(srv, name):
    assert srv.valid_name(name)


@pytest.mark.parametrize("name", ["", None, 5, "..", ".", "...", "a..b", "../x", "a/b", "a\\b", "x" * 65,
                                  "a\n", "a b", "CON", "nul.txt", "COM1", "LPT9.log", "C:x", "é"])
def test_bad_names_are_refused(srv, name):
    assert not srv.valid_name(name)


def test_run_dir_stays_inside_runs(srv):
    assert srv.run_dir("vega-1").parent == srv.RUNS
    with pytest.raises(ValueError):
        srv.run_dir("../escape")
    with pytest.raises(ValueError):
        srv.run_dir("..")


@pytest.mark.parametrize("headers,post,ok", [
    ({"Host": "localhost:8765"}, False, True),
    ({"Host": "127.0.0.1:8765"}, True, True),
    ({"Host": "evil.example:8765"}, False, False),
    ({"Host": "localhost:9999"}, False, False),
    ({"Host": "localhost:8765.evil.example"}, True, False),
    ({"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765"}, True, True),
    ({"Host": "localhost:8765", "Origin": "http://localhost:8765"}, True, True),
    ({"Host": "localhost:8765", "Origin": "http://evil.example"}, True, False),
    ({"Host": "localhost:8765", "Origin": "null"}, True, False),
    ({"Host": "localhost:8765", "Origin": "http://localhost:8765.evil.example"}, True, False),
    ({"Host": "localhost:8765", "Origin": "https://localhost:8765"}, True, False),
    ({"Host": "localhost:8765", "Origin": "http://evil.example"}, False, True),   # GET is not a cross-site write
    ({"Host": "localhost:8765", "Referer": "http://127.0.0.1:8765/brain?run=a"}, True, True),
    ({"Host": "localhost:8765", "Referer": "http://evil.example/page"}, True, False),
    ({"Host": "localhost:8765"}, True, True),                                     # no Origin: curl-style, Host decides
    ({}, True, False),
])
def test_refusal_rules(srv, headers, post, ok):
    assert (srv.refusal(headers, 8765, post) == "") is ok


def test_body_cap_and_json(srv):
    big = io.BytesIO(b"")
    with pytest.raises(srv.RequestTooLarge):
        srv.read_json({"Content-Length": str(srv.MAX_BODY + 1)}, big)
    with pytest.raises(ValueError):
        srv.read_json({"Content-Length": "-5"}, big)
    with pytest.raises(ValueError):
        srv.read_json({"Content-Length": "abc"}, big)
    with pytest.raises(ValueError):
        srv.read_json({"Content-Length": "3"}, io.BytesIO(b"{x:"))
    with pytest.raises(ValueError):
        srv.read_json({"Content-Length": "2"}, io.BytesIO(b"[]"))
    assert srv.read_json({"Content-Length": "2"}, io.BytesIO(b"{}")) == {}
    assert srv.read_json({}, io.BytesIO(b"")) == {}


def test_every_response_carries_security_headers(live):
    status, h, _ = request(live, "GET", "/api/version")
    assert status == 200
    assert h["x-content-type-options"] == "nosniff"
    assert h["x-frame-options"] == "DENY"
    assert h["referrer-policy"] == "no-referrer"
    assert "default-src 'self'" in h["content-security-policy"]
    assert "script-src 'self' 'unsafe-inline'" in h["content-security-policy"]


def test_the_pages_still_load(live):
    for path in ("/", "/brain", "/cortex", "/arena", "/life", "/fx.js", "/theme.css"):
        status, h, _ = request(live, "GET", path)
        assert status == 200, path
        assert "content-security-policy" in h


def test_cross_site_post_is_refused_and_writes_nothing(live, srv, tmp_path):
    body = json.dumps({"run": "evil"}).encode()
    status, h, _ = request(live, "POST", "/api/start", body, {"Origin": "http://evil.example",
                                                              "Content-Type": "application/json"})
    assert status == 403
    assert not (srv.RUNS / "evil").exists()
    assert "content-security-policy" in h


def test_rebinding_host_is_refused_on_get(live):
    status, _, _ = request(live, "GET", "/api/runs", headers={"Host": "evil.example"})
    assert status == 403


def test_bad_run_name_over_http_is_400_and_nothing_is_created(live, srv, tmp_path):
    body = json.dumps({"run": "../escape"}).encode()
    status, _, data = request(live, "POST", "/api/start", body, {"Content-Type": "application/json"})
    assert status == 400
    assert "run names" in json.loads(data)["error"]
    assert not (tmp_path / "escape").exists()
    status, _, _ = request(live, "GET", "/api/live?run=..%2F..%2Fsecret")
    assert status == 400


def test_bad_json_is_400_not_a_crash(live):
    status, _, data = request(live, "POST", "/api/preview", b"{not json", {"Content-Type": "application/json"})
    assert status == 400
    status, _, _ = request(live, "POST", "/api/preview", b"[1, 2]", {"Content-Type": "application/json"})
    assert status == 400


def test_oversized_body_is_413(live):
    status, _, _ = request(live, "POST", "/api/preview", None,
                           {"Content-Length": str(2 * 1024 * 1024), "Content-Type": "application/json"})
    assert status == 413


def test_preview_still_works_for_a_good_request(live):
    status, _, data = request(live, "POST", "/api/preview", json.dumps({"seed": 7}).encode(),
                              {"Content-Type": "application/json", "Origin": "http://localhost:" + str(live)})
    assert status == 200
    assert json.loads(data)["seed"] == 7
