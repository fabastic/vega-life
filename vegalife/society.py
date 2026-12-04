"""The society he grows up in: the rules a life is judged by, layered on the region (round 10.1), and the events that
happen only in some societies (round 10.2).

The region keeps the geography and everything already keyed to it (faith, stigma, acceptance, schooling, prisons).
A society is drawn within the region and adds what the region cannot say: whether the law punishes who he loves, whether
men are conscripted, how hard the exam year is, whether caste or land shapes a family's fortunes.

The levels below (0-1) are coarse judgement, not index values. Each column names the index to check it against in
round 10.5; until then treat them as priors:
  tight         Gelfand et al. 2011, tightness-looseness (33 nations)
  welfare       WHO UHC service coverage index; OECD social spending
  law           World Justice Project Rule of Law index
  violence      UNODC homicide rate per 100,000
  faith         Pew Global Religious Landscape; WVS importance of God
  equal         World Bank Women, Business and the Law
  exam          share of the year's life set by one entrance exam (gaokao, suneung, JEE)
  arranged      share of marriages arranged by families (DHS, national surveys)
Flags: same_sex_illegal and same_sex_marriage follow ILGA World's 2024 lists as remembered, not page-checked per
country; conscription is the share of young men called up, judgement; caste, monsoon and land mark where those apply.

Its own random generator.
"""
from __future__ import annotations

import random
from typing import Dict, List

from .factors import FactorSet


def clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


D = dict(tight=0.5, welfare=0.5, law=0.5, violence=0.3, faith=0.5, equal=0.6, exam=0.2, arranged=0.0,
         same_sex_illegal=False, same_sex_marriage=False, conscription=0.0, caste=False, monsoon=False, land=False)


def S(name: str, weight: float, **kw) -> dict:
    return {**D, "name": name, "weight": weight, **kw}


# Weights are rough population shares within the region (judgement).
SOCIETIES: Dict[str, List[dict]] = {
    "North America": [
        S("a US suburb", 0.45, tight=0.4, welfare=0.4, law=0.7, violence=0.35, faith=0.55, equal=0.85, same_sex_marriage=True),
        S("a US inner city", 0.2, tight=0.4, welfare=0.35, law=0.55, violence=0.7, faith=0.6, equal=0.85, same_sex_marriage=True),
        S("the rural US South", 0.15, tight=0.6, welfare=0.3, law=0.65, violence=0.5, faith=0.8, equal=0.8, same_sex_marriage=True, land=True),
        S("a Canadian city", 0.2, tight=0.35, welfare=0.75, law=0.8, violence=0.15, faith=0.35, equal=0.9, same_sex_marriage=True)],
    "Latin America": [
        S("a Brazilian favela", 0.25, tight=0.35, welfare=0.45, law=0.35, violence=0.85, faith=0.75, equal=0.7, same_sex_marriage=True),
        S("a Mexican city", 0.45, tight=0.5, welfare=0.5, law=0.4, violence=0.65, faith=0.75, equal=0.75, same_sex_marriage=True),
        S("an Andean village", 0.2, tight=0.65, welfare=0.35, law=0.35, violence=0.35, faith=0.85, equal=0.6, land=True),
        S("a Caribbean island town", 0.1, tight=0.6, welfare=0.4, law=0.45, violence=0.6, faith=0.85, equal=0.65, same_sex_illegal=True)],
    "Western Europe": [
        S("a German city", 0.35, tight=0.65, welfare=0.85, law=0.85, violence=0.1, faith=0.3, equal=0.9, same_sex_marriage=True),
        S("a southern European town", 0.3, tight=0.55, welfare=0.75, law=0.65, violence=0.1, faith=0.55, equal=0.85, same_sex_marriage=True),
        S("a British city", 0.2, tight=0.45, welfare=0.8, law=0.8, violence=0.12, faith=0.3, equal=0.9, same_sex_marriage=True),
        S("a French banlieue", 0.15, tight=0.5, welfare=0.75, law=0.6, violence=0.3, faith=0.5, equal=0.85, same_sex_marriage=True)],
    "Nordic countries": [
        S("a Nordic city", 0.8, tight=0.45, welfare=0.95, law=0.95, violence=0.08, faith=0.15, equal=0.95, same_sex_marriage=True, conscription=0.3),
        S("a northern Nordic town", 0.2, tight=0.55, welfare=0.9, law=0.9, violence=0.1, faith=0.25, equal=0.95, same_sex_marriage=True, conscription=0.4)],
    "Eastern Europe": [
        S("a Russian provincial town", 0.45, tight=0.6, welfare=0.45, law=0.3, violence=0.5, faith=0.45, equal=0.6, conscription=0.6),
        S("a Polish city", 0.35, tight=0.6, welfare=0.65, law=0.65, violence=0.12, faith=0.7, equal=0.85),
        S("a Balkan town", 0.2, tight=0.6, welfare=0.5, law=0.45, violence=0.2, faith=0.6, equal=0.75)],
    "Middle East and North Africa": [
        S("a Gulf state city", 0.2, tight=0.9, welfare=0.7, law=0.6, violence=0.1, faith=0.9, equal=0.35, same_sex_illegal=True, conscription=0.5),
        S("an Egyptian city", 0.4, tight=0.85, welfare=0.4, law=0.35, violence=0.2, faith=0.9, equal=0.4, same_sex_illegal=True, conscription=0.7),
        S("an Iranian city", 0.25, tight=0.85, welfare=0.5, law=0.3, violence=0.25, faith=0.8, equal=0.3, same_sex_illegal=True, conscription=0.9),
        S("a North African village", 0.15, tight=0.85, welfare=0.35, law=0.4, violence=0.2, faith=0.9, equal=0.4, same_sex_illegal=True, land=True)],
    "Sub-Saharan Africa": [
        S("Lagos", 0.3, tight=0.8, welfare=0.25, law=0.3, violence=0.55, faith=0.95, equal=0.5, same_sex_illegal=True),
        S("a rural East African village", 0.45, tight=0.75, welfare=0.3, law=0.4, violence=0.4, faith=0.9, equal=0.6, same_sex_illegal=True, land=True),
        S("a South African township", 0.25, tight=0.5, welfare=0.45, law=0.45, violence=0.9, faith=0.85, equal=0.85, same_sex_marriage=True)],
    "South Asia": [
        S("rural Bihar", 0.35, tight=0.85, welfare=0.3, law=0.35, violence=0.3, faith=0.9, equal=0.5, exam=0.6, arranged=0.85, caste=True, monsoon=True, land=True),
        S("an Indian metro", 0.3, tight=0.75, welfare=0.4, law=0.5, violence=0.25, faith=0.8, equal=0.55, exam=0.8, arranged=0.6, caste=True, monsoon=True),
        S("a Pakistani city", 0.2, tight=0.9, welfare=0.3, law=0.35, violence=0.4, faith=0.95, equal=0.4, exam=0.5, arranged=0.85, same_sex_illegal=True, monsoon=True),
        S("Dhaka", 0.15, tight=0.85, welfare=0.35, law=0.35, violence=0.25, faith=0.9, equal=0.45, exam=0.5, arranged=0.8, same_sex_illegal=True, monsoon=True)],
    "East Asia": [
        S("Seoul", 0.2, tight=0.75, welfare=0.7, law=0.8, violence=0.05, faith=0.35, equal=0.75, exam=0.95, conscription=0.95),
        S("a Japanese city", 0.3, tight=0.75, welfare=0.8, law=0.85, violence=0.03, faith=0.2, equal=0.7, exam=0.75),
        S("a Chinese tier-one city", 0.3, tight=0.8, welfare=0.6, law=0.45, violence=0.05, faith=0.1, equal=0.7, exam=0.95),
        S("rural China", 0.2, tight=0.8, welfare=0.45, law=0.4, violence=0.08, faith=0.15, equal=0.65, exam=0.85, land=True)],
    "Southeast Asia": [
        S("Manila", 0.35, tight=0.6, welfare=0.4, law=0.4, violence=0.45, faith=0.85, equal=0.75),
        S("Jakarta", 0.4, tight=0.75, welfare=0.45, law=0.45, violence=0.2, faith=0.9, equal=0.6, monsoon=True),
        S("a Malaysian town", 0.15, tight=0.75, welfare=0.6, law=0.6, violence=0.15, faith=0.85, equal=0.6, same_sex_illegal=True, monsoon=True),
        S("Singapore", 0.1, tight=0.85, welfare=0.7, law=0.9, violence=0.03, faith=0.5, equal=0.8, exam=0.85, conscription=0.95)],
    "Oceania": [
        S("an Australian city", 0.65, tight=0.4, welfare=0.8, law=0.85, violence=0.1, faith=0.3, equal=0.9, same_sex_marriage=True),
        S("a New Zealand town", 0.2, tight=0.4, welfare=0.8, law=0.85, violence=0.1, faith=0.3, equal=0.9, same_sex_marriage=True),
        S("a Pacific island village", 0.15, tight=0.75, welfare=0.4, law=0.5, violence=0.25, faith=0.95, equal=0.6, land=True)],
}

# Events that belong to some societies (round 10.2): key -> (ages from, to, yearly rate, the setting that gates and
# scales it, text, valence, deltas). Rates are per year among those the setting applies to, judgement.
EVENTS = {
    "flood": (0, 90, 0.02, "monsoon", "the monsoon floods the house; they wade out with what they can carry", -0.6,
              {"wealth": -0.03, "anxiety": 0.06, "housing": -0.1}),
    "exam_year": (17, 17, 1.0, "exam", "spends the year in cram school for the one exam that decides everything", -0.3,
                  {"anxiety": 0.08, "allostatic_load": 0.03}),
    "land_dispute": (25, 75, 0.01, "land", "is dragged into a family fight over a strip of land", -0.4,
                     {"household_friction": 0.15, "anxiety": 0.04}),
    "caste_slight": (6, 80, 0.02, "caste", "is reminded of his caste by someone who will not share a meal with him", -0.5,
                     {"anxiety": 0.04, "allostatic_load": 0.01}),
    "violence_near": (8, 80, 0.03, "violence", "hears gunfire two streets away and keeps the children in", -0.4,
                      {"anxiety": 0.05}),
}


class Society:
    def __init__(self, F: FactorSet, seed: int, region: str = "North America"):
        self.rng = random.Random(seed * 7919 + 13)
        r = self.rng
        options = SOCIETIES.get(region) or [S(region, 1.0)]
        self.region = region
        self.s = dict(r.choices(options, [o["weight"] for o in options])[0])
        self.name = self.s["name"]
        self.served = False
        self.counts: Dict[str, int] = {}

    def __getitem__(self, key: str):
        return self.s[key]

    def to_json(self) -> dict:
        return {"name": self.name, "settings": {k: v for k, v in self.s.items() if k not in ("name", "weight")},
                "served": self.served, "counts": self.counts}

    def step(self, p, F: FactorSet) -> List[dict]:
        r, y, s = self.rng, p.years, p.s
        out: List[dict] = []
        male = F["sex"] >= 0.5
        if male and not self.served and 18 <= y < 19 and self.s["conscription"] > 0:
            self.served = True                       # decided once, in the year he turns 18
            if r.random() < self.s["conscription"]:
                d = {"allostatic_load": 0.03, "peer_support": 0.05}
                p.apply(d, fades=True)
                self._count("conscription")
                out.append({"text": "is called up for military service and has his head shaved on the first day",
                            "valence": -0.3, "arousal": 0.7, "who": [], "key": "conscription", "deltas": d})
        if p.age % 12:
            return out                               # the rest come at most once a year
        for key, (a, b, rate, gate, text, val, d) in EVENTS.items():
            level = float(self.s[gate])
            if level and a <= y <= b and r.random() < rate * level:
                if key == "exam_year" and getattr(p.school, "stage", "") in ("home", "primary"):
                    continue
                p.apply(d, fades=True)
                self._count(key)
                out.append({"text": text, "valence": val, "arousal": 0.5 + 0.4 * abs(val), "who": [],
                            "key": "society", "deltas": d})
        return out

    def _count(self, key: str) -> None:
        self.counts[key] = self.counts.get(key, 0) + 1
