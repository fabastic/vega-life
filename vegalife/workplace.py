"""The people at work (round 3 C8): a boss and a few colleagues, new with each job.

A boss is supportive, ordinary or harsh:
- **Harsh:** wears him down and adds to burnout, and some people quit to get away. Abusive supervision has been
  estimated at around one worker in seven in US surveys (Tepper 2007, not checked).
- **Supportive:** eases burnout and teaches him, raising the value of his skills a little.
- **Colleagues:** some become friends outside work, and there are the ordinary rows of office life.

All rates and sizes are judgement. Its own random generator.
"""
from __future__ import annotations

import random
from typing import List, Optional

NAMES = ["Priya", "Marcus", "Aisha", "Tom", "Wei", "Sofia", "Daniel", "Fatima", "Jakob", "Lena", "Carlos", "Mei"]


def clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


class Workplace:
    def __init__(self, seed: int):
        self.rng = random.Random(seed * 2750159 + 61)
        self.boss: Optional[dict] = None          # {"name", "style"}
        self.colleagues: List[str] = []
        self.jobs = 0
        self.quit_boss = 0

    def to_json(self) -> dict:
        return {"boss": self.boss, "colleagues": self.colleagues, "jobs": self.jobs, "quit_over_boss": self.quit_boss}

    def step(self, p, F) -> List[dict]:
        r, s = self.rng, p.s
        out: List[dict] = []
        work = getattr(p, "work", None)
        if s["employed"] < 0.5 or work is None or getattr(work, "retired", False):
            self.boss = None
            return out
        if self.boss is None or work.tenure <= 1:                        # a new job: new people
            if self.boss is None or work.tenure == 0:
                self.jobs += 1
                u = r.random()
                style = "harsh" if u < 0.15 else "supportive" if u < 0.5 else "ordinary"
                self.boss = {"name": r.choice(NAMES), "style": style}
                self.colleagues = r.sample([n for n in NAMES if n != self.boss["name"]], r.randint(2, 4))
        style = self.boss["style"]
        if style == "harsh":
            s["allostatic_load"] = clip(s["allostatic_load"] + 0.0006)
            work.burnout = clip(work.burnout + 0.002)
            if r.random() < 0.01:
                self.quit_boss += 1
                s["employed"] = 0.0
                self.boss = None
                p.apply({"anxiety": 0.05}, fades=True)
                out.append(self._ev("quits rather than face his boss another day", -0.4))
                return out
            if p.age % 12 == 0 and r.random() < 0.3:
                out.append(self._ev(f"is shouted at by {self.boss['name']} in front of everyone", -0.6))
        elif style == "supportive":
            work.burnout = clip(work.burnout - 0.002)
            s["skill_value"] = clip(s["skill_value"] + 0.0005)
            if p.age % 12 == 0 and r.random() < 0.3:
                out.append(self._ev(f"is told by {self.boss['name']} that he is ready for more", 0.6))
        if self.colleagues and r.random() < 0.004:                      # a colleague becomes a friend
            name = self.colleagues.pop(r.randrange(len(self.colleagues)))
            circle = getattr(p, "circle", None)
            if circle is not None:
                circle.add({"name": name, "joined_years": p.years, "closeness": 0.5, "kindness": 0.6})
                out.append(self._ev(f"goes from working with {name} to being friends outside work", 0.5))
        if p.age % 12 == 6 and r.random() < 0.2:
            out.append(self._ev("gets caught in a row between colleagues over whose fault a mistake was", -0.3))
        return out

    def _ev(self, text: str, val: float) -> dict:
        return {"text": text, "valence": val, "arousal": 0.4 + 0.4 * abs(val), "who": [], "key": "work", "deltas": {}}
