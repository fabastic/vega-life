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
  violence      from the World Bank homicide rate of a representative country (COUNTRY, round 12.4)
  faith         Pew Global Religious Landscape; WVS importance of God
  equal         World Bank Women, Business and the Law
  exam          share of the year's life set by one entrance exam (gaokao, suneung, JEE)
  arranged      share of marriages arranged by families (DHS, national surveys)
Flags: same_sex_illegal and same_sex_marriage follow ILGA World's 2024 lists as remembered, not page-checked per
country; conscription is the share of young men called up, judgement; caste, monsoon and land mark where those apply.

Why the other levels are still judgement (mega round 2, M2.2): the World Bank series in worlddata.py were tried as
proxies and rejected. Health spending as a share of GDP ranks the US first for welfare, though much of it is private;
women's labour force participation ranks Nigeria above Norway for equality, because poverty pushes women into work.
Fair sources exist (WHO UHC, WJP, Gelfand, Pew, Women Business and the Law) but were not read; until they are, the
levels stay judgement and the ledger lists them.

Its own random generator.
"""
from __future__ import annotations

import math
import random
from typing import Dict, List

from .factors import FactorSet


def clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


D = dict(tight=0.5, welfare=0.5, law=0.5, violence=0.3, faith=0.5, equal=0.6, exam=0.2, arranged=0.0,
         same_sex_illegal=False, same_sex_marriage=False, conscription=0.0, caste=False, monsoon=False, land=False,
         dowry=False, gulf=0.0, gulf_women=0.0, kin_duty=0.0, withdrawal=0.0, conscription_women=0.0)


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
        S("a Nordic city", 0.8, tight=0.45, welfare=0.95, law=0.95, violence=0.08, faith=0.15, equal=0.95, same_sex_marriage=True, conscription=0.3,
          conscription_women=0.1),           # detail pass: Norway calls up women too (judgement level)
        S("a northern Nordic town", 0.2, tight=0.55, welfare=0.9, law=0.9, violence=0.1, faith=0.25, equal=0.95, same_sex_marriage=True, conscription=0.4,
          conscription_women=0.1)],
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

# Round 15: customs that belong to some societies, all judgement. dowry: the bride's family pays; gulf: yearly chance a
# young man leaves for contract work abroad (Gulf states, or Europe from North Africa); kin_duty: the share of spare pay
# the wider family expects once he earns ("black tax"); withdrawal: hikikomori, months shut in a room.
# Mega round 2 (M2.1): the first rates implied far too much over a life. Yearly gulf 0.03 from 22 to 40 meant about
# 42% of men abroad (real shares are nearer 5-15% in the sending countries, not checked); withdrawal at 0.004 a month
# drawn yearly x12 meant about 70% of young people in Japan (a government survey puts it near 2%, not checked).
CUSTOMS = {
    "rural Bihar": dict(dowry=True, gulf=0.005), "an Indian metro": dict(dowry=True, gulf=0.003),
    "a Pakistani city": dict(dowry=True, gulf=0.006), "Dhaka": dict(dowry=True, gulf=0.006),
    "Manila": dict(gulf=0.006, gulf_women=1.0), "Jakarta": dict(gulf=0.003, gulf_women=1.5),
    "an Egyptian city": dict(gulf=0.004), "a North African village": dict(gulf=0.006),
    "Lagos": dict(kin_duty=0.5), "a rural East African village": dict(kin_duty=0.4),
    "a South African township": dict(kin_duty=0.5), "a Japanese city": dict(withdrawal=0.0008),
    "Seoul": dict(withdrawal=0.0006),
}
for _options in SOCIETIES.values():
    for _s in _options:
        _s.update(CUSTOMS.get(_s["name"], {}))


# Round 12.4: each society's representative country, its intentional homicide rate per 100,000 (latest year) and its
# life expectancy at birth in 2024, read from the World Bank WDI API (VC.IHR.PSRC.P5, SP.DYN.LE00.IN) on 2026-12-04.
# The country is judgement; its figures are national, so they understate a favela, an inner city or a township.
COUNTRY = {
    "a US suburb": ("USA", 5.8, 2023, 78.9),
    "a US inner city": ("USA", 5.8, 2023, 78.9),
    "the rural US South": ("USA", 5.8, 2023, 78.9),
    "a Canadian city": ("CAN", 2.0, 2023, 82.1),
    "a Brazilian favela": ("BRA", 19.3, 2023, 76.0),
    "a Mexican city": ("MEX", 24.9, 2023, 75.3),
    "an Andean village": ("PER", 8.6, 2021, 77.9),
    "a Caribbean island town": ("JAM", 49.4, 2023, 71.6),
    "a German city": ("DEU", 0.9, 2023, 80.8),
    "a southern European town": ("ITA", 0.6, 2023, 84.0),
    "a British city": ("GBR", 1.1, 2021, 81.4),
    "a French banlieue": ("FRA", 1.3, 2023, 83.0),
    "a Nordic city": ("NOR", 0.7, 2023, 83.2),
    "a northern Nordic town": ("FIN", 1.0, 2023, 82.3),
    "a Russian provincial town": ("RUS", 6.8, 2021, 73.4),
    "a Polish city": ("POL", 0.8, 2023, 78.4),
    "a Balkan town": ("SRB", 1.3, 2023, 76.0),
    "a Gulf state city": ("SAU", 0.9, 2019, 79.0),
    "an Egyptian city": ("EGY", 1.3, 2017, 71.8),
    "an Iranian city": ("IRN", 2.4, 2014, 77.9),
    "a North African village": ("MAR", 1.7, 2023, 75.5),
    "Lagos": ("NGA", 15.7, 2023, 54.6),
    "a rural East African village": ("KEN", 4.9, 2022, 63.8),
    "a South African township": ("ZAF", 43.7, 2022, 66.3),
    "rural Bihar": ("IND", 2.8, 2022, 72.2),
    "an Indian metro": ("IND", 2.8, 2022, 72.2),
    "a Pakistani city": ("PAK", 4.3, 2023, 67.8),
    "Dhaka": ("BGD", 2.3, 2018, 74.9),
    "Seoul": ("KOR", 0.5, 2023, 83.6),
    "a Japanese city": ("JPN", 0.2, 2023, 84.0),
    "a Chinese tier-one city": ("CHN", 0.5, 2020, 78.0),
    "rural China": ("CHN", 0.5, 2020, 78.0),
    "Manila": ("PHL", 4.3, 2023, 69.9),
    "Jakarta": ("IDN", 0.3, 2022, 71.3),
    "a Malaysian town": ("MYS", 0.7, 2023, 76.8),
    "Singapore": ("SGP", 0.1, 2023, 83.3),
    "an Australian city": ("AUS", 0.9, 2023, 83.1),
    "a New Zealand town": ("NZL", 1.5, 2022, 82.0),
    "a Pacific island village": ("FJI", 2.1, 2023, 67.5),
}
NEIGHBOURHOOD = {"a US inner city", "a Brazilian favela", "a French banlieue", "a South African township"}


def violence_level(rate: float) -> float:
    """0 at 0.1 homicides per 100,000 (Singapore), 1 at 50 (Jamaica), on a log scale."""
    return clip(math.log(max(rate, 0.1) / 0.1) / math.log(500))


for _options in SOCIETIES.values():                 # the checked rate replaces the judgement level
    for _s in _options:
        _s["violence"] = clip(violence_level(COUNTRY[_s["name"]][1]) + 0.15 * (_s["name"] in NEIGHBOURHOOD))


# Round 14.1: the life expectancy of the average life the simulator draws (regions equally likely, societies by
# weight). Each society's mortality is set against it, so the spread between societies grows but the overall
# average, which the population report already checks, stays where it was.
MEAN_LE = sum(o["weight"] * COUNTRY[o["name"]][3] for v in SOCIETIES.values() for o in v) / len(SOCIETIES)
GOMPERTZ = 0.085            # world.py: the hazard of death doubles about every 8 years of adult age
# Round 22: deaths before 5 follow the country's under-5 rate (worlddata). Each such death costs about MEAN_LE years
# of life expectancy, so those years come off the gap the adult multiplier has to explain (no double counting).
US_UNDER5 = 6.5             # World Bank 2024, the rate the simulator's own infant hazard was set near


def _child_years(name: str) -> float:
    from .worlddata import of
    return max(0.0, of(name, "under5", US_UNDER5) - US_UNDER5) / 1000 * MEAN_LE


MEAN_CHILD_YEARS = sum(o["weight"] * _child_years(o["name"]) for v in SOCIETIES.values() for o in v) / len(SOCIETIES)


def _adult_gap(name: str) -> float:
    return (MEAN_LE - COUNTRY[name][3]) - (_child_years(name) - MEAN_CHILD_YEARS)


# Centred on the average hazard, not the average log: centring on the log raised the mean hazard (Jensen) and cut the
# overall life expectancy below its target (test_calibration, 2026-12-04).
MEAN_HAZARD = sum(o["weight"] * math.exp(GOMPERTZ * _adult_gap(o["name"]))
                  for v in SOCIETIES.values() for o in v) / len(SOCIETIES)


MEAN_VIOLENCE = sum(o["weight"] * o["violence"] for v in SOCIETIES.values() for o in v) / len(SOCIETIES)
MEAN_TIGHT = sum(o["weight"] * o["tight"] for v in SOCIETIES.values() for o in v) / len(SOCIETIES)
MEAN_WELFARE = sum(o["weight"] * o["welfare"] for v in SOCIETIES.values() for o in v) / len(SOCIETIES)
MEAN_CORESIDENCE = sum(o["weight"] * clip(0.9 * o["tight"] - 0.2 + 0.3 * o["arranged"])
                       for v in SOCIETIES.values() for o in v) / len(SOCIETIES)


# Events that belong to some societies (round 10.2): key -> (ages from, to, yearly rate, the setting that gates and
# scales it, text, valence, deltas). Rates are per year among those the setting applies to, judgement.
EVENTS = {
    "flood": (0, 90, 0.02, "monsoon", "the monsoon floods the house; they wade out with what they can carry", -0.6,
              {"wealth": -0.03, "anxiety": 0.06, "housing": -0.1}),
    "exam_year": (17, 17, 1.0, "exam", "spends the year in cram school for the one exam that decides everything", -0.3,
                  {"anxiety": 0.08, "allostatic_load": 0.03, "sleep": -0.05, "wealth": -0.02}),   # round 60: cram fees, lost sleep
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
        self.away_until = 0                          # working abroad until this month (round 15.2)
        self.shut_in_until = 0                       # withdrawn to his room until this month (15.4)
        self.partners_seen = 0

    def mortality(self) -> float:
        """The hazard multiplier that moves a life's expectancy from MEAN_LE toward his country's: each year lost is
        exp(GOMPERTZ) more hazard at every age. Uniform over age, so a country whose deficit is mostly in infancy
        (Nigeria) is approximated by more adult deaths. Region effects already in world.py (care, pollution) overlap
        with it in part; tomorrow's per-society check shows by how much."""
        row = COUNTRY.get(self.name)
        return math.exp(GOMPERTZ * _adult_gap(self.name)) / MEAN_HAZARD if row else 1.0

    def crime(self) -> float:
        """Round 61: violent victimisation against the average society, from the violence level (homicide-based)."""
        return clip(self.s["violence"] / max(MEAN_VIOLENCE, 1e-9), 0.3, 2.5)

    def divorce(self) -> float:
        """Round 59: separation hazard against the average society: tight societies hold couples together (and make
        leaving harder), loose ones less so. Around 1 on average; the slope is judgement."""
        return clip(1.0 - 1.2 * (self.s["tight"] - MEAN_TIGHT), 0.3, 1.8)

    def pension(self) -> float:
        """Round 56: how much the state pension carries old age, from the welfare level, around 1 for the average
        society. Low where pensions are thin, so people work longer and live on less. Judgement."""
        return (0.5 + self.s["welfare"]) / (0.5 + MEAN_WELFARE)

    def coresidence(self) -> float:
        """Round 57: how strongly old parents are expected to live with a grown child: high where the society is tight
        and families arrange marriages, low where it is loose. Judgement, from the society's levels."""
        return clip(0.9 * self.s["tight"] - 0.2 + 0.3 * self.s["arranged"])

    def child_hazard(self) -> float:
        """Round 22: the extra monthly chance of death before 5, above the US rate the simulator already carries."""
        from .worlddata import of
        return max(0.0, of(self.name, "under5", US_UNDER5) - US_UNDER5) / 1000 / 60

    def sex_ratio(self) -> float:
        """Round 26: how much the country's gap in life expectancy between the sexes exceeds the US's (4.9 years,
        World Bank 2024), as a multiplier on men's hazard over women's, split evenly like world.SEX_HR."""
        from .worlddata import of
        gap = of(self.name, "le_women", 81.4) - of(self.name, "le_men", 76.5)
        return math.exp(GOMPERTZ * (gap - 4.9) / 2)

    def __getitem__(self, key: str):
        return self.s[key]

    def to_json(self) -> dict:
        return {"name": self.name, "settings": {k: v for k, v in self.s.items() if k not in ("name", "weight")},
                "served": self.served, "counts": self.counts}

    def step(self, p, F: FactorSet) -> List[dict]:
        r, y, s = self.rng, p.years, p.s
        out: List[dict] = []
        male = F["sex"] >= 0.5
        call = self.s["conscription"] if male else self.s.get("conscription_women", 0.0)
        if not self.served and 18 <= y < 19 and call > 0:
            self.served = True                       # decided once, in the year he turns 18
            if r.random() < call:
                d = {"allostatic_load": 0.03, "peer_support": 0.05}
                p.apply(d, fades=True)
                self._count("conscription")
                out.append({"text": "is called up for military service and has his head shaved on the first day",
                            "valence": -0.3, "arousal": 0.7, "who": [], "key": "conscription", "deltas": d})
        out += self._customs(p, F)
        if p.age % 12:
            return out                               # the rest come at most once a year
        for key, (a, b, rate, gate, text, val, d) in EVENTS.items():
            level = float(self.s[gate])
            if level and a <= y <= b and r.random() < rate * level:
                if key == "exam_year" and getattr(p.school, "stage", "") not in ("secondary", "upper"):   # still at school
                    continue
                if key == "caste_slight" and not getattr(getattr(p, "groups", None), "caste", False):
                    continue                         # M2.1: only lower-caste lives are slighted for caste
                p.apply(d, fades=True)
                self._count(key)
                out.append({"text": text, "valence": val, "arousal": 0.5 + 0.4 * abs(val), "who": [],
                            "key": "society", "deltas": d})
                # Hearing gunfire streets away is not direct exposure (DSM-5 criterion A); being flooded out is.
                if key == "flood" and r.random() < 0.04 * (0.6 + p.s["neuroticism"]):
                    p.mind.begin("PTSD", p.age)           # round 72: a minority are left with PTSD (judgement)
        return out

    def _customs(self, p, F: FactorSet) -> List[dict]:
        r, y, s, m = self.rng, p.years, p.s, p.age
        out: List[dict] = []
        male = F["sex"] >= 0.5
        partners = [x for x in p.family.people if x.relation == "partner"]
        if len(partners) > self.partners_seen:       # a new partner this month: arranged by the families? (15.1)
            self.partners_seen = len(partners)
            pt = partners[-1]
            if self.partners_seen == 1 and r.random() < self.s["arranged"]:
                pt.married = pt.cohabiting = True
                out.append(self._ev(p, f"marries {pt.name}, chosen by the two families; they had met twice", 0.3,
                                    {"household_friction": 0.05}, "arranged"))
                if self.s["dowry"]:
                    d = {"household_friction": 0.1, "anxiety": 0.04}
                    if not male:
                        d["wealth"] = -0.05
                    out.append(self._ev(p, "sits through months of argument between the families over the dowry", -0.4,
                                        d, "dowry"))
        share = 1.0 if male else self.s.get("gulf_women", 0.0)        # detail pass: many women go too (Manila)
        if share and self.s["gulf"] and not self.away_until and 22 <= y < 40 and m % 12 == 0 \
                and r.random() < self.s["gulf"] * share:     # (15.2)
            self.away_until = m + 12 * r.randint(2, 6)
            text = ("leaves for contract work abroad, sharing a room with eight men and sending money home" if male else
                    "leaves to work in a family's home abroad as a domestic worker, sending money home")
            out.append(self._ev(p, text, -0.3, {"felt_loneliness": 0.1, "allostatic_load": 0.02}, "abroad"))
        if self.away_until:
            s["wealth"] = clip(s["wealth"] + 0.0015)
            p.apply({"loneliness": 0.02}, fades=True)       # missing home, month after month (it fades, so it holds)
            if m >= self.away_until:
                self.away_until = 0
                out.append(self._ev(p, "comes home from working abroad; his children have grown without him", 0.3,
                                    {"felt_loneliness": -0.05}, "home"))
        partner = p.family.partner(m)
        kids = any(x.relation == "child" and x.alive and m - x.born < 216 for x in p.family.people)
        if partner is not None and getattr(partner, "cohabiting", False) and kids:     # round 65: who does the care
            share = (0.5 + 0.35 * (1 - self.s["equal"])) if not male else (0.5 - 0.35 * (1 - self.s["equal"]))
            s["allostatic_load"] = clip(s["allostatic_load"] + 0.0004 * (share - 0.5))
        from . import worlddata
        poor_country = worlddata.of(self.name, "gdp_ppp", 30000) < 15000
        if poor_country and 8 <= y < 15 and m % 12 == 0 and F["ses"] < 0.35 and r.random() < 0.05:   # round 66, M2.1
            s["academic"] = clip(s["academic"] - 0.03)
            out.append(self._ev(p, "works in a workshop after school to help the family", -0.3, {"sleep": -0.03},
                                "child_labour"))
        if not male and poor_country and self.s["arranged"] > 0.5 and 15 <= y < 18 and m % 12 == 0 \
                and not partners and r.random() < 0.08 * self.s["arranged"]:                      # round 66
            from .family import FEMALE_NAMES, NAMES, Relative
            name = r.choice([n for n in NAMES if n not in FEMALE_NAMES])
            pt = Relative(name, "partner", m - 12 * r.randint(4, 12), 0.5, joined=m, male=True)
            pt.married = pt.cohabiting = True
            p.family.people.append(pt)
            self.partners_seen += 1
            p.school.stage = "done"
            s["schooling"] = 0.0
            out.append(self._ev(p, f"is married at {int(y)} to {name}, a man she has met once, and leaves school", -0.6,
                                {"anxiety": 0.08, "autonomy": -0.1}, "early_marriage"))
        if self.s["kin_duty"] and s["employed"] > 0.5 and y >= 20:     # (15.3)
            s["wealth"] = clip(s["wealth"] - 0.001 * self.s["kin_duty"] * s["income"])
            if m % 12 == 0 and r.random() < 0.3 * self.s["kin_duty"]:
                out.append(self._ev(p, "sends money to a cousin's school fees again, though it leaves him short", -0.1,
                                    {"community_support": 0.02}, "kin_duty"))
        if self.s["withdrawal"] and not self.shut_in_until and 15 <= y < 40 and m % 12 == 0:   # (15.4)
            push = 1 + 3 * max(0.0, s["peer_isolation"] - 0.3) + 2 * (s["employed"] < 0.5 and s["schooling"] < 0.5)
            if r.random() < self.s["withdrawal"] * push:               # a yearly chance (M2.1)
                self.shut_in_until = m + r.randint(6, 36)
                out.append(self._ev(p, "stops leaving his room; meals are left at the door", -0.6,
                                    {"peer_isolation": 0.2, "felt_loneliness": 0.1}, "withdrawal"))
        if self.shut_in_until and m >= self.shut_in_until:
            self.shut_in_until = 0
            out.append(self._ev(p, "opens his door and goes out for the first time in months", 0.4, {}, "withdrawal"))
        return out

    def _ev(self, p, text: str, val: float, d: dict, key: str) -> dict:
        self._count(key)
        if d:
            p.apply(d, fades=True)
        return {"text": text, "valence": val, "arousal": 0.5 + 0.4 * abs(val), "who": [], "key": "society", "deltas": d}

    def _count(self, key: str) -> None:
        self.counts[key] = self.counts.get(key, 0) + 1
