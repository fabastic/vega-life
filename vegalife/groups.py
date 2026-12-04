"""The groups he belongs to at once, and what each costs or gives him in his society (round 10.4).

prejudice.py already carries the interpersonal side: the remark, the guard who follows him, the callback that never
comes for a foreign-sounding name. This module carries the structural side: what laws and institutions do to a
group whatever any one person thinks. Each cost scales with how weak the rule of law is and how unequal the society's
rules are (society.py), and costs stack rather than add: the combined cost is 1 minus the product of (1 - each), so two
heavy memberships weigh more than either but never more than everything (intersectionality, after Crenshaw).

Weights are judgement until round 10.5 puts per-group targets against them. Lower-caste share uses India's 2011
census (Scheduled Castes about 17%, Scheduled Tribes about 9%), not checked on a source page.

Its own random generator.
"""
from __future__ import annotations

import random
from typing import Dict, List

from .factors import FactorSet

# group: (structural cost 0-1 before the society scales it, cut to hiring, community it gives)
GROUPS = {
    "poor": (0.0, 0.0, 0.0),                     # carried already by money stress (economy.py)
    "lower caste": (0.6, 0.25, 0.3),
    "religious minority": (0.35, 0.1, 0.4),
    "ethnic minority": (0.3, 0.0, 0.2),          # hiring bias for ethnicity and migrants is in prejudice.callback
    "migrant": (0.3, 0.0, 0.3),
    "disabled": (0.4, 0.3, 0.0),
    "neurodivergent": (0.2, 0.1, 0.0),
    "LGBTQ+": (0.3, 0.05, 0.2),
    "woman": (0.0, 0.0, 0.0),                    # the sex gap in depression is already in mental.DEP_TRIGGERS
    "rural": (0.2, 0.0, 0.2),
    "older": (0.15, 0.0, 0.0),
}


def clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


class Groups:
    def __init__(self, F: FactorSet, seed: int, society=None):
        self.rng = random.Random(seed * 15485863 + 29)
        r = self.rng
        self.caste = bool(society and society["caste"]) and r.random() < 0.26
        self.faith_minority = r.random() < 0.12
        self.member: List[str] = []
        self.cost = 0.0
        self.seen = False

    def to_json(self) -> dict:
        return {"groups": self.member, "cost": round(self.cost, 3)}

    def refresh(self, p, F: FactorSet) -> None:
        mind, h, idt = p.mind, getattr(p, "hardships", None), getattr(p, "identity", None)
        name = p.society.name if getattr(p, "society", None) else ""
        have = {"poor": F["ses"] < 0.3, "lower caste": self.caste, "religious minority": self.faith_minority,
                "ethnic minority": F["minority_status"] >= 1, "migrant": F["migrant_background"] >= 1,
                "disabled": bool(h and getattr(h, "disabled", False)),
                "neurodivergent": bool(mind.autism or mind.adhd),
                "LGBTQ+": bool(idt and (idt.queer or idt.trans) and idt.identifies),
                "woman": F["sex"] < 0.5, "rural": "village" in name or "rural" in name, "older": p.years >= 65}
        self.member = [g for g, on in have.items() if on]
        soc = p.society if getattr(p, "society", None) else None
        weak = 1.0 if soc is None else clip(0.4 + 0.6 * (1 - soc["law"]) + 0.4 * (1 - soc["equal"]))
        keep = 1.0
        for g in self.member:
            c = GROUPS[g][0] * weak
            if g == "LGBTQ+" and soc is not None and soc["same_sex_illegal"]:
                c = min(1.0, c * 2.5)
            keep *= 1 - c
        self.cost = 1 - keep

    def hiring(self) -> float:
        """Structural barriers to being hired, on top of prejudice.callback (1 = none)."""
        if getattr(self, "off", False):
            return 1.0
        keep = 1.0
        for g in self.member:
            keep *= 1 - GROUPS[g][1]
        return keep

    def step(self, p, F: FactorSet) -> List[dict]:
        if p.age % 12 == 0 or not self.seen:
            self.refresh(p, F)
            self.seen = True
        s = p.s
        if getattr(self, "off", False):             # switched off by an arena ablation (round 19.3)
            return []
        s["allostatic_load"] = clip(s["allostatic_load"] + 0.0006 * self.cost)
        give = max((GROUPS[g][2] for g in self.member), default=0.0)
        if give:
            s["community_support"] = clip(s["community_support"] + 0.0004 * give * max(0.0, 0.6 - s["community_support"]))
        return []
