"""What he does for the love of it: hobbies he takes up, gets good at, drops when life leaves no time, and comes back to.

Each hobby grows from what he liked at school (`schooling.interest`) and from his openness. Practice raises his skill
with diminishing returns. A group hobby (a team, a choir, a club) brings people and community; any hobby he keeps up
eases chronic stress a little. Long working weeks and a child under five crowd hobbies out, and many come back in
retirement. The rates and sizes are judgement. The direction follows work on serious leisure and on leisure and
stress (Stebbins 1982; Pressman et al. 2009, more enjoyable leisure with lower stress and better health). Neither was
checked on a source page.

Its own random generator.
"""
from __future__ import annotations

import random
from typing import Dict, List

# hobby: (school subjects it grows from, a group activity?, what he says at a milestone)
HOBBIES = {
    "football": (("sport",), True, "scores the winner for his Sunday league team"),
    "running": (("sport",), False, "runs his first half-marathon"),
    "guitar": (("music",), False, "plays guitar at a friend's wedding"),
    "a choir": (("music",), True, "sings a solo at the choir's winter concert"),
    "painting": (("art",), False, "sells a painting for the first time"),
    "chess": (("maths",), True, "wins a game at the local chess club against its best player"),
    "coding side projects": (("computing", "technical"), False, "ships a small app that strangers use"),
    "reading": (("literature", "history"), False, "finishes his hundredth book of the decade"),
    "gardening": ((), False, "grows enough tomatoes to give them away"),
    "cooking": ((), False, "cooks a whole feast for his family"),
    "dance": (("sport", "art"), True, "dances at a show in front of a full hall"),
    "languages": (("languages",), False, "holds a whole conversation in a language he taught himself"),
}


def clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


class Hobbies:
    def __init__(self, seed: int):
        self.rng = random.Random(seed * 1299709 + 53)
        self.active: Dict[str, dict] = {}       # name -> {"since": month, "skill": 0-1, "paused": bool, "milestone": bool}
        self.dropped: List[str] = []

    def to_json(self) -> dict:
        return {"active": {k: {"skill": round(v["skill"], 2), "since_years": round(v["since"] / 12, 1),
                               "paused": v["paused"]} for k, v in self.active.items()},
                "dropped": self.dropped[-6:]}

    def _pick(self, p) -> str:
        interest = getattr(p.school, "interest", {})
        free = [h for h in HOBBIES if h not in self.active]
        weights = [0.4 + sum(interest.get(sub, 0.4) for sub in HOBBIES[h][0]) / max(1, len(HOBBIES[h][0])) for h in free]
        return self.rng.choices(free, weights)[0]

    def step(self, p, F) -> List[dict]:
        r, s, y, m = self.rng, p.s, p.years, p.age
        out: List[dict] = []
        if y < 6:
            return out
        work = getattr(p, "work", None)
        busy = (s["employed"] > 0.5 and getattr(work, "hours", 40) > 50) or any(
            x.relation == "child" and x.alive and 0 <= m - x.born < 60 for x in p.family.people)
        retired = bool(work is not None and getattr(work, "retired", False))
        live = [v for v in self.active.values() if not v["paused"]]
        if len(self.active) < 3 and m % 12 == 0:                        # taking something up
            chance = (0.35 if y < 18 else 0.15 if not busy else 0.05) * (0.4 + s["openness"]) * (1.5 if retired else 1.0)
            if r.random() < chance:
                name = self._pick(p)
                self.active[name] = {"since": m, "skill": 0.05, "paused": False, "milestone": False}
                out.append(self._ev(f"takes up {name}", 0.4, {}))
        for name, h in list(self.active.items()):
            if h["paused"]:
                if not busy and r.random() < 0.02:                       # comes back to it
                    h["paused"] = False
                    out.append(self._ev(f"picks {name} up again after years away", 0.5, {}))
                continue
            if busy and r.random() < 0.01:
                h["paused"] = True
                out.append(self._ev(f"has no time for {name} any more", -0.2, {}))
                continue
            if r.random() < 0.003 * (1.5 - s["conscientiousness"]):       # loses interest
                del self.active[name]
                self.dropped.append(name)
                continue
            h["skill"] = clip(h["skill"] + 0.006 * (1 - h["skill"]) * (0.5 + s["conscientiousness"]))
            if h["skill"] > 0.6 and not h["milestone"]:
                h["milestone"] = True
                p.apply({"identity_crisis": -0.03}, fades=True)      # world.note only records deltas
                out.append(self._ev(HOBBIES[name][2], 0.7, {"identity_crisis": -0.03}))
        live = [n for n, v in self.active.items() if not v["paused"]]
        if live:                                                         # time that is his own eases the load
            s["allostatic_load"] = clip(s["allostatic_load"] - 0.0004 * min(2, len(live)))
            if any(HOBBIES[n][1] for n in live):
                s["community_support"] = clip(s["community_support"] + 0.0005 * max(0.0, 0.7 - s["community_support"]))
        return out

    def _ev(self, text: str, val: float, d: dict) -> dict:
        return {"text": text, "valence": val, "arousal": 0.4 + 0.3 * abs(val), "who": [], "key": "hobby", "deltas": d}
