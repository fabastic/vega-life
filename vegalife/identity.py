"""Who he is, discovered over time, and how his family and society respond (round 10.3): sexual orientation and gender
identity. This module owns both; prejudice.py reads it for what he faces once out.

Figures used:
  identification  about 9% of US adults identify as LGBTQ+, 23% of under-30s against 3% or less of over-50s; about
                  58% of LGBTQ+ adults are bisexual (Gallup 2025). The gap between generations is treated as openness to
                  say so, not a change in who people are: a disposition is drawn at birth, and whether it surfaces
                  depends on his generation, his region's acceptance and the law. DISPOSITION and the openness curve are
                  set so the most open generation in an accepting region lands near Gallup's under-30 figure; that is
                  calibration, not a measured share.
  birth order     each older brother raises a boy's odds of being gay (Blanchard; Bogaert); the 1.33 per brother
                  used here is the round 4 plan's figure, not checked on a source page. Brothers are not tracked, so
                  half of older siblings count.
  transgender     0.8% of US adults and 3.3% of 13-17-year-olds identify as transgender (Williams Institute 2025);
                  comparisons over time are unreliable because methods changed.
  family          rejection goes with much worse mental health in LGB young adults (Ryan et al. 2009; the 8.4x odds of
                  a suicide attempt was not checked on a source page). Here rejection and concealment feed the
                  allostatic load and loneliness that already drive depression (mental.DEP_TRIGGERS), following
                  Meyer's minority stress model (2003); no extra multiplier is added.
  transition      each step is a choice, open or blocked by family, law, money and age. Some dysphoria that starts in
                  childhood eases by adulthood, and how often is contested (Cass Review 2024 on the evidence for
                  minors); desistance and detransition are modelled as real paths with judgement rates.
After social transition a transgender life's events are written in the pronoun that fits (voice.in_voice, round
12.2), and a non-binary life's in "they" (round 20.1).

Its own random generator.
"""
from __future__ import annotations

import random
from typing import Dict, List, Optional

from .factors import FactorSet
from .prejudice import ACCEPT
from .timeline import birth_year
from .voice import in_voice

DISPOSITION = 0.22        # share with a same-sex attraction strong enough to identify by, if fully free to (calibration)
BISEXUAL = 0.58           # of those who identify (Gallup 2025)
BROTHER_OR = 1.33         # per older brother, boys only (unverified)
TRANS = 0.03              # share with a gender identity that differs from his sex at birth, if free to say (calibration)


def clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


class Identity:
    def __init__(self, F: FactorSet, seed: int, region: str = "North America", society=None, family=None,
                 age: int = 0):
        self.rng = random.Random(seed * 104729 + 17)
        r = self.rng
        male = F["sex"] >= 0.5
        older = sum(1 for x in getattr(family, "people", []) if x.relation == "sibling" and x.born < 0)
        odds = DISPOSITION / (1 - DISPOSITION) * (BROTHER_OR ** (older * 0.5) if male else 1.0)
        self.orientation = "straight"
        if r.random() < odds / (1 + odds):
            self.orientation = "bisexual" if r.random() < BISEXUAL else ("gay" if male else "lesbian")
        self.trans = r.random() < TRANS
        self.kind = r.choice(["transgender", "non-binary"]) if self.trans else ""
        self.onset = r.choices(["childhood", "puberty", "adulthood"], [0.4, 0.4, 0.2])[0] if self.trans else ""
        accept = ACCEPT.get(region, 0.5)
        illegal = bool(society and society["same_sex_illegal"])
        gen = clip((birth_year(F) - 1945) / 60)                      # 1950 -> 0.08, 2005 -> 1.0
        self.open = clip(gen * (0.4 + 0.6 * accept) * (0.3 if illegal else 1.0))
        self.accept, self.illegal = accept, illegal
        self.aware_at = int(12 * clip(r.gauss(11.5, 2.0), 6, 30))
        self.label_at = int(12 * clip(r.gauss(16, 2.5), 11, 40))
        self.out_at = int(12 * clip(r.gauss(18 + 6 * (1 - accept), 3), 13, 45))
        self.queer = self.orientation != "straight"
        self.identifies = False          # has named it to himself
        self.out = False                 # has told his family
        self.rejected = False
        self.steps: List[str] = []       # told, social, legal, hormones, surgery, eased, detransitioned
        self.counts: Dict[str, int] = {}
        if age >= 25 * 12:               # a life that is already adult when this part is added: settle the past quietly
            self.identifies = (self.queer or self.trans) and r.random() < self.open
            self.out = self.identifies and r.random() < 0.3 + 0.7 * accept

    def adopt(self, pj, male: bool) -> None:
        """A life begun under older code, where prejudice.py drew orientation (10%) and ran coming out: keep what was
        drawn and lived, so a man who already came out is not redrawn straight. Older code had no gender identity."""
        self.trans, self.kind, self.onset = False, "", ""
        if not pj.queer:
            self.orientation, self.queer, self.identifies, self.out = "straight", False, False, False
            return
        if self.orientation == "straight":
            self.orientation = "bisexual" if self.rng.random() < BISEXUAL else ("gay" if male else "lesbian")
        self.queer = True
        self.out = bool(pj.out)
        self.identifies = bool(pj.out or pj.closeted)

    def to_json(self) -> dict:
        return {"orientation": self.orientation if self.identifies or not self.queer else "unsure",
                "gender": self.kind if self.trans and self.identifies else "", "out": self.out,
                "rejected": self.rejected, "steps": self.steps, "counts": self.counts,
                "timeline": getattr(self, "timeline", []) if self.identifies else []}

    def line(self) -> str:
        if (self.queer or self.trans) and self.identifies and not self.out:
            return "I cannot tell anyone who I really am here." if self.illegal else "I have not told them yet."
        return ""

    # ------------------------------------------------------------------ the month
    def step(self, p, F: FactorSet) -> List[dict]:
        r, m, y, s = self.rng, p.age, p.years, p.s
        out: List[dict] = []
        pj = getattr(p, "prejudice", None)
        if not (self.queer or self.trans) or (not self.queer and "eased" in self.steps):
            return out
        if not self.identifies and m >= max(self.aware_at, self.label_at):
            if self.trans and self.onset == "adulthood" and y < 20:
                return out
            if getattr(self, "will_name", None) is None:      # decided once: do his time and place let him name it?
                self.will_name = r.random() < self.open
            # Detail pass: openness used to set only how soon he named it, so older generations caught up with the
            # young. Now it decides whether; a few still come to it late in life as the world changes (judgement).
            if r.random() < (0.03 if self.will_name else 0.0002):         # about 9% over 40 years
                self.identifies = True
                what = (f"is {self.kind}" if self.trans else f"is {self.orientation}")
                out.append(self._ev(f"admits to himself that he {what}", 0.2, "identity", {"identity_crisis": 0.06}, p))
        if not self.identifies:
            return out
        if not self.out and m >= self.out_at:
            if r.random() < (0.3 + 0.7 * self.accept) * (0.25 if self.illegal else 1.0):
                self.out = True
                strict = F["cultural_strictness"] * (1 - self.accept)
                self.rejected = r.random() < 0.15 + 0.6 * strict
                if self.rejected:
                    for b in getattr(getattr(p, "bonds", None), "bonds", {}).values():
                        if b.relation in ("mother", "father"):
                            b.conflict, b.trust = clip(b.conflict + 0.35), clip(b.trust - 0.25)
                    out.append(self._ev("comes out to his family, and they do not take it well", -0.6, "out",
                                        {"anxiety": 0.1, "household_friction": 0.2}, p))
                else:
                    out.append(self._ev("comes out to his family, and they hug him", 0.8, "out", {"anxiety": -0.06}, p))
            else:
                self.out_at = m + 12 * r.randint(3, 10)              # maybe later, maybe somewhere safer
        if pj is not None:
            pj.queer, pj.out, pj.closeted = True, self.out, not self.out
        if self.rejected:                     # M2: felt loneliness is recomputed monthly from loneliness, which fades
            p.apply({"loneliness": 0.01}, fades=True)
        if self.illegal and y >= 16 and p.age % 12 == 0 and r.random() < 0.02:
            out.append(self._ev("is threatened by someone who says they will tell the police who he is", -0.8,
                                "threat", {"anxiety": 0.12, "allostatic_load": 0.03}, p))
        if self.trans and "eased" not in self.steps:
            out += self._transition(p, F)
        return out

    def _transition(self, p, F: FactorSet) -> List[dict]:
        r, y = self.rng, p.years
        out: List[dict] = []
        if self.onset == "childhood" and y >= 16 and "eased" not in self.steps and not self.steps \
                and p.age % 12 == 0 and r.random() < 0.15:
            self.steps.append("eased")                               # contested how often; judgement
            return [self._ev("finds the feeling that he was in the wrong body has faded", 0.2, "identity", {}, p)]
        care = p.care(F)
        rich = clip(p.s["wealth"] + 0.5 * F["ses"])
        # Monthly rates (detail pass): the first ones put nearly every trans adult through surgery within decades.
        # Now about 5% a year for hormones and 1% for surgery where open, so a minority have surgery, in line with
        # US surveys in direction (USTS 2015, not checked). Judgement.
        steps = [("told", 0.05, True), ("social", 0.02, self.out and not self.rejected),
                 ("legal", 0.006, y >= 18 and not self.illegal and p.society["equal"] > 0.7),
                 ("hormones", 0.004, y >= 18 and care > 0.4 and not self.illegal),
                 ("surgery", 0.0008, y >= 18 and rich > 0.4 and "hormones" in self.steps)]
        # The first step not yet taken whose way is open: a step the law blocks no longer blocks every later one.
        nxt = next(((st, rate) for st, rate, open_ in steps if st not in self.steps and open_), None)
        if nxt is not None:
            step, rate = nxt
            if r.random() < rate:
                self.steps.append(step)
                if step == "social":                       # from here the life is written in the pronoun that fits
                    p.female = (F["sex"] >= 0.5) if self.kind == "transgender" else "they"
                text = {"told": "tells a friend that he is " + self.kind,
                        "social": "starts living as who he is: a new name, new clothes",
                        "legal": "changes the name and gender on his documents",
                        "hormones": "starts hormone treatment",
                        "surgery": "has gender-affirming surgery"}[step]
                out.append(self._ev(text, 0.5, "transition", {"identity_crisis": -0.05}, p))
        if "hormones" in self.steps and "detransitioned" not in self.steps and p.age % 12 == 0 \
                and r.random() < 0.005:                              # judgement; contested
            self.steps.append("detransitioned")
            p.female = F["sex"] < 0.5
            out.append(self._ev("stops his transition; he is not sure any more", -0.3, "transition",
                                {"identity_crisis": 0.08}, p))
        return out

    def _ev(self, text: str, val: float, key: str, d: dict, p) -> dict:
        self.counts[key] = self.counts.get(key, 0) + 1
        self.timeline = (getattr(self, "timeline", []) + [[round(p.years, 1), in_voice(text, getattr(p, "female", False))]])[-30:]   # 20.2
        if d:
            p.apply(d, fades=True)
        return {"text": text, "valence": val, "arousal": 0.5 + 0.4 * abs(val), "who": [], "key": key, "deltas": d}
