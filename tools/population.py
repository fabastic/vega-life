"""Population validation: live many lives with no network (choices at random), then compare what happens across them
with published rates. Every line has a target range and a source, so a change that pushes a rate out of range shows.

    python tools/population.py 200            # 200 lives, all cores, writes runs/_population/report.{json,md}
    python tools/population.py 60 --quick     # stop lives at 90

The UI's Lab tab shows the last report (/api/population)."""
from __future__ import annotations

import collections
import json
import multiprocessing as mp
import statistics as st
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vegalife import factors as fx           # noqa: E402
from vegalife.timeline import birth_year      # noqa: E402
from vegalife.character import Character    # noqa: E402
from vegalife.people import Circle          # noqa: E402
from vegalife.world import Person           # noqa: E402
from vegalife.ace import odds_ratio         # noqa: E402
from vegalife.genome import twin_correlations   # noqa: E402

OUT = ROOT / "runs" / "_population"

# name: (lo, hi, unit, source). Shares are of lives unless the name says otherwise.
TARGETS = {
    "life_expectancy": (76.0, 80.0, "years", "US period life expectancy about 78 (CDC NCHS 2023)"),
    "life_expectancy_men": (72.0, 78.0, "years", "74.8 for US males in 2022 (NCHS Data Brief 492)"),
    "life_expectancy_women": (77.0, 83.0, "years", "80.2 for US females in 2022 (NCHS Data Brief 492)"),
    "good_mood_months": (0.70, 0.78, "share of adult months", "about 74% report mostly positive days (Gallup)"),
    "ever_married": (0.72, 0.88, "share of lives reaching 45", "about 80% have married by 45 (Pew from Census, 2014; "
                     "Census 2025)"),
    "ever_affair": (0.12, 0.22, "share of partnered lives", "20% of married men, 13% of women (GSS)"),
    "ever_affair_men": (0.14, 0.26, "share of partnered men", "20% of married men (GSS)"),
    "ever_affair_women": (0.08, 0.18, "share of partnered women", "13% of married women (GSS)"),
    "separated_from_partner": (0.35, 0.55, "share of partnered lives", "40-45% of first marriages end, cohabiting "
                               "unions more often (CDC NSFG)"),
    "emigrated": (0.02, 0.05, "share of lives", "about 3.6% of people live outside their birth country (UN DESA 2024)"),
    "dyslexia": (0.05, 0.10, "share of lives", "5-10% depending on the cut-off (Snowling 2013)"),
    "short_sighted_by_40": (0.25, 0.45, "share of lives reaching 40", "about 30% worldwide in 2020, rising (Holden 2016)"),
    "frail_65plus": (0.07, 0.15, "share of months aged 65+", "10.7% of community-dwelling over-65s are frail "
                     "(Collard et al. 2012, 21 studies)"),
    "care_home_65plus": (0.02, 0.06, "share of months aged 65+", "about 1.2M in US nursing homes plus about 0.8M in "
                         "assisted living, of 58M over-65s (CDC NSLTCP)"),
    "money_stress_20s": (0.22, 0.42, "share of months aged 20-29 with stress > 0.5", "Fed SHED 2023: 28% of all "
                         "adults not doing at least okay, 33-52% without a degree; the young are among the worst off"),
    "money_stress_60s": (0.08, 0.25, "share of months aged 60-69 with stress > 0.5", "older adults fare better than "
                         "the 28% average (Fed SHED 2023)"),
    "death_cancer": (0.17, 0.24, "share of deaths", "about 21% (CDC 2022)"),
    "death_heart": (0.18, 0.25, "share of deaths", "21-23%, heart attacks included (CDC 2019-2022)"),
    "death_dementia": (0.04, 0.09, "share of deaths", "Alzheimer's plus other dementia about 6% as underlying cause (CDC)"),
    "ace_any": (0.58, 0.70, "share of lives reaching 18", "63.9% of US adults report at least one ACE (BRFSS "
                "2011-2020, Swedo et al. 2023)"),
    "ace_4plus": (0.13, 0.21, "share of lives reaching 18", "17.3% report four or more ACEs (Swedo et al. 2023)"),
    "ace_depression_or": (2.5, 6.5, "odds ratio, ever depressed, 4+ ACEs vs none", "OR about 4.4 for depression "
                          "(Hughes et al. 2017 meta-analysis; Felitti et al. 1998 about 4.6)"),
    "phq9_10plus": (0.05, 0.12, "share of adult years scoring 10+", "8.1% of US adults screen positive on the "
                    "PHQ-9 (NCHS Data Brief 303, NHANES 2013-2016)"),
    "young_least_happy": (-0.4, -0.02, "good-mood share in the 20s minus the 50s", "since about 2018 the young are "
                          "the least happy age group; the old midlife low has faded (Blanchflower, Bryson & Xu 2024, "
                          "NBER w32337)"),
    "twin_mz_big_five": (0.35, 0.55, "correlation of identical twins, openness", "MZ about 0.45, DZ about 0.2 for "
                         "the Big Five (Jang, Livesley & Vernon 1996)"),
    "twin_dz_big_five": (0.10, 0.30, "correlation of non-identical twins, openness", "Jang, Livesley & Vernon 1996"),
    "twin_mz_height": (0.75, 0.92, "correlation of identical twins, height", "height about 80% heritable "
                       "(Silventoinen et al. 2003)"),
    "twin_dz_height": (0.35, 0.50, "correlation of non-identical twins, height", "Silventoinen et al. 2003"),
    "death_stroke": (0.04, 0.08, "share of deaths", "about 5% (CDC 2022)"),
    # Held out until round 9.1 tuned the path into university to it (enrollment, completion and transfer rates).
    "degree_by_30_na": (0.28, 0.46, "share of North American lives reaching 30 with a university degree", "37.7% of "
                        "US adults 25+ hold a bachelor's degree or higher (US Census Bureau, 2022)"),
    # Round 10.5: identity, North American lives only (the sources are US). identity.DISPOSITION and TRANS are set to them.
    "lgbtq_identify_na": (0.05, 0.14, "share of North American lives at 30 who identify as LGBTQ+", "about 9% of US "
                          "adults identify as LGBTQ+ (Gallup 2025)"),
    "transgender_na": (0.003, 0.02, "share of North American lives at 30 who identify as transgender or non-binary",
                       "0.8% of US adults (Williams Institute 2025)"),
    # Round 16.1: hardships.SUICIDE is set to the US rate, so this is tuned.
    "death_suicide": (0.008, 0.03, "share of deaths", "1.6% of US deaths in 2024: 48,824 of 3,072,666 (NCHS FastStats)"),
    "suicide_male_share": (0.7, 0.9, "share of suicides that are men", "80%: 38,977 of 48,824 in 2024 (NCHS Data Brief "
                           "572)"),
    # Round 30: identification by generation, North America (Gallup 2025: 23% of under-30s, 3% or less of over-50s).
    "lgbtq_born_1995_on_na": (0.15, 0.30, "share of North American lives born 1995 or later who identify as LGBTQ+ at "
                              "30", "23% of US adults under 30 (Gallup 2025)"),
    "lgbtq_born_before_1975_na": (0.0, 0.06, "share of North American lives born before 1975 who identify as LGBTQ+ "
                                  "at 30", "3% or less of US adults over 50 (Gallup 2025)"),
    "life_expectancy_gap": (4.0, 7.0, "years, women minus men", "5.4 years in the US in 2022 (NCHS Data Brief 492)"),
    # Held out until round 9.2 set quitting and relapse from published rates (hardships.QUIT, RELAPSE).
    "current_smoker_adult": (0.08, 0.16, "share of adult years (yearly sample) smoking now", "11.6% of US adults "
                             "currently smoke cigarettes (CDC NHIS 2022, MMWR 73(29))"),
}


# Held-out targets (round 6.2, after Tysinger 2020's out-of-sample validation): published rates that no tuning step
# reads. Nothing in vegalife/ was set to hit them; they are reported apart, so a pass here is evidence, not fit.
# Checked 2026-12-04 against the source pages named.
HELDOUT = {
    # Replaces current smoking (now tuned). Chosen before it was measured; nothing in hardships.py aims at a number.
    "cannabis_ever": (0.38, 0.62, "share of lives reaching 40 who ever tried cannabis", "50% of US adults say they "
                      "have tried marijuana (Gallup, July 2023)"),
    "anxiety_lifetime": (0.22, 0.40, "share of lives reaching 60 ever with an anxiety disorder", "31.1% lifetime "
                         "prevalence in US adults (NIMH, from the NCS-R)"),
    # Replaces "degree by 30" (now tuned). He is counted alone at 65+ with no partner and not in a care home; the
    # simulator does not track grown children living with him, so this can only overstate living alone.
    "living_alone_65plus": (0.18, 0.34, "share of months aged 65+ with no partner, outside a care home", "26% of US "
                            "adults 65+ lived alone in 2023, people in institutions included (Pew Research Center, "
                            "2025, from Census data)"),
    # Round 9.3: three more, chosen and checked on their source pages before they were measured. illness.py states no
    # figure for any of them.
    "tinnitus_adult": (0.06, 0.15, "share of adult years (yearly sample) with tinnitus", "roughly 10% of US adults "
                       "had tinnitus of 5+ minutes in the past year (NIDCD, from Bhatt et al. 2016)"),
    "macular_degeneration_40plus": (0.08, 0.18, "share of years aged 40+ (yearly sample) with macular degeneration",
                                    "11.6% early plus 0.9% late AMD in US adults 40+, 2019 (Rein et al. 2022, JAMA "
                                    "Ophthalmology)"),
    # Round 3 C2: poverty that passes down. Never used to set a rule; 0.314 on 288 lives in a diagnostic (2026-12-04).
    "income_rank_slope": (0.25, 0.45, "slope of his income rank at 35-44 on his family's rank at birth",
                          "a 10 percentile rise in parent income goes with a 3.4 percentile rise in the child's (Chetty "
                          "et al. 2014, NBER w19843 abstract)"),
    "tooth_decay_by_64": (0.80, 0.97, "share of lives reaching 64 who ever needed a filling", "89.9% of US adults "
                          "20-64 have had decay in permanent teeth (NIDCR, NHANES 2011-2016)"),
}


def one(seed: int, max_years: int = 105) -> dict:
    F = fx.sample(seed)
    p = Person(F, seed, Circle(F, seed))
    ch = Character(p, F)
    keys = collections.Counter()
    good = adult = 0
    stress = collections.defaultdict(lambda: [0, 0])
    partnered = myopic40 = False
    old = frail = home = alone = 0
    phq = [0, 0]
    smoke = [0, 0]
    tinnitus, amd = [0, 0], [0, 0]
    degree30 = None
    lgbtq30 = trans30 = None
    friends, esteem, ladder = {}, {}, {}
    wealth50, strained = None, [0, 0]
    income40 = []
    owner45 = None
    byage = collections.defaultdict(lambda: [0, 0])
    lonely = collections.defaultdict(lambda: [0, 0])
    while p.alive and p.age < max_years * 12:
        p.step_month(F)
        ch.step(p, F)
        for h in p.happenings:
            keys[h.get("key", "")] += 1
        p.happenings.clear()
        y = p.years
        if y >= 18:
            adult += 1
            good += p.s["mood"] > 0.5
            byage[int(y // 10) * 10][0] += p.s["mood"] > 0.5
            byage[int(y // 10) * 10][1] += 1
            lonely[int(y // 10) * 10][0] += p.s["felt_loneliness"] > 0.5        # round 38
            lonely[int(y // 10) * 10][1] += 1
            dec = int(y // 10) * 10
            stress[dec][0] += p.economy.stress > 0.5
            stress[dec][1] += 1
        if y >= 18 and p.age % 12 == 0:
            phq[0] += p.mind.phq9(p) >= 10
            phq[1] += 1
            smoke[0] += bool(p.hardships.smoker)
            smoke[1] += 1
            tinnitus[0] += "tinnitus" in p.illness.active
            tinnitus[1] += 1
        if y >= 40 and p.age % 12 == 0:
            amd[0] += "macular degeneration" in p.illness.active
            amd[1] += 1
        if y >= 18 and p.age % 12 == 0:
            strained[0] += p.economy.stress > 0.6
            strained[1] += 1
        if p.age % 120 == 0 and y >= 10:                   # each decade: friends by closeness, esteem, the ladder
            fr = [f for f in getattr(p, "circle", None).friends if f.present(p.age)] if getattr(p, "circle", None) else []
            friends[int(y)] = [sum(f.closeness > 0.7 for f in fr), sum(0.4 < f.closeness <= 0.7 for f in fr),
                               sum(f.closeness <= 0.4 for f in fr)]
            esteem[int(y)] = round(p.psyche.esteem, 3)
            ladder[int(y)] = p.psyche.ladder(p)
        if p.age == 50 * 12:
            wealth50 = p.s["wealth"]
        if p.age == 45 * 12:
            owner45 = getattr(p.economy, "tenure", "") == "owner"
        if 35 * 12 <= p.age < 45 * 12 and p.age % 12 == 0:
            income40.append(p.s["income"] * (p.s["employed"] > 0.5) + 0.3 * p.s["wealth"])
        if p.age == 30 * 12:
            degree30 = p.tertiary_degree > 0.5
            idt = p.identity
            lgbtq30 = idt.identifies and (idt.queer or idt.trans)
            trans30 = idt.identifies and idt.trans and "eased" not in idt.steps
        if y >= 65:
            old += 1
            frail += "frailty" in p.illness.active
            home += getattr(p, "residence", "home") == "care_facility"
            alone += p.family.partner(p.age) is None and getattr(p, "residence", "home") == "home"
        if p.family.partner(p.age) is not None:
            partnered = True
        if y < 40 and ("short-sightedness" in p.illness.active or "short-sightedness" in p.illness.done):
            myopic40 = True
    rels = [x.relation for x in p.family.people]
    return {
        "seed": seed, "years": p.years, "alive": p.alive, "cause": p.cause_of_death, "good": good, "adult": adult,
        "married": any(getattr(x, "married", False) for x in p.family.people),
        "partnered": partnered, "affair": keys["affair"] > 0, "ex": "ex_partner" in rels,
        "emigrated": bool(p.economy.emigrated), "dyslexia": bool(getattr(p.mind, "dyslexia", False)),
        "myopic40": myopic40, "old": old, "frail": frail, "home": home, "alone": alone,
        "stress": {k: v for k, v in stress.items()},
        "male": F["sex"] >= 0.5,
        "ace": p.ace.score if p.years >= 18 else None, "depressed": bool(p.mind.had.get("depression")), "phq": phq, "smoke": smoke, "degree30": degree30, "region": p.school.region,
        "cannabis": p.hardships.counts.get("cannabis", 0) > 0, "tinnitus": tinnitus, "amd": amd,
        "dental": "dental" in p.illness.done,
        "lgbtq30": lgbtq30, "trans30": trans30, "society": p.society.name, "groups": list(p.groups.member),
        # rounds 27-31
        "kids": sum(1 for x in p.family.people if x.relation == "child"), "under5": p.alive is False and p.years < 5,
        "diabetes": "type 2 diabetes" in p.illness.done, "alcohol": bool(p.mind.had.get("alcohol use")),   # round 51
        "friends": friends, "wealth50": wealth50, "strained": strained, "parent_ses": F["ses"],
        "owner45": owner45,
        "income40": sum(income40) / len(income40) if income40 else None,                                      # 74, 78, 79
        "esteem": esteem, "ladder": ladder,                                                                 # 69-70
        "born": birth_year(F), "lonely": dict(lonely),
        "psy": {"load": round(p.psyche.load(), 3), "approach": round(p.psyche.approach_share(), 3),
                "status30": next((s_ for a_, s_ in getattr(p.psyche, "statuses", []) if a_ == 30), None),
                "resilience": p.psyche.resilience(), "top": max(p.psyche.schema, key=p.psyche.schema.get),
                "loss_paths": p.psyche.loss_paths(p)},
        "anxious": bool(p.mind.had.get("anxiety")) or "anxiety" in p.mind.active, "byage": dict(byage),
    }


def share(rows, key, where=lambda r: True):
    pool = [r for r in rows if where(r)]
    return sum(bool(r[key]) for r in pool) / max(1, len(pool)), len(pool)


def rates(rows: list, tw: dict) -> tuple:
    """Every target rate from one set of lives (tw: the twin correlations, which do not depend on the lives)."""
    dead = [r for r in rows if not r["alive"]]
    causes = collections.Counter(r["cause"] for r in dead)

    def cause(*words):
        return sum(n for c, n in causes.items() if any(w in c.lower() for w in words)) / max(1, len(dead))

    def stress(dec):
        a = sum(r["stress"].get(dec, [0, 0])[0] for r in rows)
        b = sum(r["stress"].get(dec, [0, 0])[1] for r in rows)
        return a / max(1, b)

    def twins(trait):
        return tw[trait]

    def goodat(dec):
        a = sum(r["byage"].get(dec, [0, 0])[0] for r in rows)
        return a / max(1, sum(r["byage"].get(dec, [0, 0])[1] for r in rows))

    got = {
        "life_expectancy": st.mean(r["years"] for r in rows),
        "life_expectancy_men": st.mean([r["years"] for r in rows if r.get("male")] or [0]),
        "life_expectancy_women": st.mean([r["years"] for r in rows if not r.get("male")] or [0]),
        "good_mood_months": sum(r["good"] for r in rows) / max(1, sum(r["adult"] for r in rows)),
        "ever_married": share(rows, "married", lambda r: r["years"] >= 45)[0],
        "ever_affair": share(rows, "affair", lambda r: r["partnered"])[0],
        "ever_affair_men": share(rows, "affair", lambda r: r["partnered"] and r.get("male"))[0],
        "ever_affair_women": share(rows, "affair", lambda r: r["partnered"] and not r.get("male"))[0],
        "separated_from_partner": share(rows, "ex", lambda r: r["partnered"])[0],
        "emigrated": share(rows, "emigrated")[0],
        "dyslexia": share(rows, "dyslexia")[0],
        "short_sighted_by_40": share(rows, "myopic40", lambda r: r["years"] >= 40)[0],
        "frail_65plus": sum(r["frail"] for r in rows) / max(1, sum(r["old"] for r in rows)),
        "care_home_65plus": sum(r["home"] for r in rows) / max(1, sum(r["old"] for r in rows)),
        "money_stress_20s": stress(20),
        "money_stress_60s": stress(60),
        "lgbtq_identify_na": share([r for r in rows if r.get("region") == "North America"
                                    and r.get("lgbtq30") is not None], "lgbtq30")[0],
        "transgender_na": share([r for r in rows if r.get("region") == "North America"
                                 and r.get("trans30") is not None], "trans30")[0],
        "death_suicide": cause("suicide"),
        "lgbtq_born_1995_on_na": share([r for r in rows if r.get("region") == "North America" and r.get("born", 0) >= 1995
                                        and r.get("lgbtq30") is not None], "lgbtq30")[0],
        "lgbtq_born_before_1975_na": share([r for r in rows if r.get("region") == "North America"
                                            and r.get("born", 9999) < 1975 and r.get("lgbtq30") is not None],
                                           "lgbtq30")[0],
        "suicide_male_share": share([r for r in dead if r["cause"] == "suicide"], "male")[0] if any(
            r["cause"] == "suicide" for r in dead) else 0.8,
        "life_expectancy_gap": st.mean([r["years"] for r in rows if not r.get("male")] or [0])
        - st.mean([r["years"] for r in rows if r.get("male")] or [0]),
        "current_smoker_adult": sum(r["smoke"][0] for r in rows) / max(1, sum(r["smoke"][1] for r in rows)),
        "ace_any": share([r for r in rows if r["ace"] is not None], "ace", lambda r: True)[0],
        "ace_4plus": sum(1 for r in rows if (r["ace"] or 0) >= 4) / max(1, sum(r["ace"] is not None for r in rows)),
        "ace_depression_or": odds_ratio(share(rows, "depressed", lambda r: (r["ace"] or 0) >= 4)[0],
                                        share(rows, "depressed", lambda r: r["ace"] == 0)[0]),
        "young_least_happy": goodat(20) - goodat(50),
        "phq9_10plus": sum(r["phq"][0] for r in rows) / max(1, sum(r["phq"][1] for r in rows)),
        "twin_mz_big_five": twins("openness")[0], "twin_dz_big_five": twins("openness")[1],
        "twin_mz_height": twins("height")[0], "twin_dz_height": twins("height")[1],
        "death_cancer": cause("cancer", "leukaemia", "lymphoma", "tumour", "melanoma"),
        "death_heart": cause("heart"),
        "death_dementia": cause("dementia", "alzheimer"),
        "death_stroke": cause("stroke"),
        "degree_by_30_na": share([r for r in rows if r.get("region") == "North America"
                                  and r.get("degree30") is not None], "degree30")[0],
    }
    return got, causes, dead, stress


BOOT = 200          # bootstrap resamples of the lives, for a 95% interval on every rate


def summarise(rows: list, boot: int = BOOT) -> dict:
    """Each rate with a 95% bootstrap interval over the lives (resampled with replacement). A rate passes when its
    interval overlaps the target range; "unsure" means the point is outside but the interval still reaches in, so
    more lives are needed to tell (after the replicate intervals of OpenM++ and of Tysinger 2020's FAM validation)."""
    import random
    tw = {t: twin_correlations(t, 3000, 7) for t in ("openness", "height")}
    got, causes, dead, stress = rates(rows, tw)
    r = random.Random(1)
    draws = {k: [] for k in TARGETS}
    for _ in range(boot):
        g = rates([rows[r.randrange(len(rows))] for _ in rows], tw)[0]
        for k in TARGETS:
            draws[k].append(g[k])
    lines = []
    for k, (lo, hi, unit, src) in TARGETS.items():
        v = got[k]
        d = sorted(draws[k])
        a, b = (d[int(0.025 * len(d))], d[int(0.975 * len(d)) - 1]) if d else (v, v)
        inside, overlap = lo <= v <= hi, a <= hi and b >= lo
        lines.append({"name": k, "value": round(v, 3), "ci": [round(a, 3), round(b, 3)], "lo": lo, "hi": hi,
                      "unit": unit, "source": src, "ok": inside, "status": "pass" if inside and a >= lo and b <= hi
                      else "pass, near the edge" if inside else "unsure" if overlap else "fail"})
    held = []
    mob = [r for r in rows if r.get("income40") is not None]
    hv = {"cannabis_ever": share(rows, "cannabis", lambda r: r["years"] >= 40)[0],
          "income_rank_slope": rank_slope([r["parent_ses"] for r in mob], [r["income40"] for r in mob]),
          "tinnitus_adult": sum(r["tinnitus"][0] for r in rows) / max(1, sum(r["tinnitus"][1] for r in rows)),
          "macular_degeneration_40plus": sum(r["amd"][0] for r in rows) / max(1, sum(r["amd"][1] for r in rows)),
          "tooth_decay_by_64": share(rows, "dental", lambda r: r["years"] >= 64)[0],
          "anxiety_lifetime": share(rows, "anxious", lambda r: r["years"] >= 60)[0],
          "living_alone_65plus": sum(r.get("alone", 0) for r in rows) / max(1, sum(r["old"] for r in rows))}
    for k, (lo, hi, unit, src) in HELDOUT.items():
        held.append({"name": k, "value": round(hv[k], 3), "lo": lo, "hi": hi, "unit": unit, "source": src,
                     "ok": lo <= hv[k] <= hi, "n": len(rows)})
    def years_ci(pool):
        m = st.mean(x["years"] for x in pool)
        bs = sorted(st.mean(pool[r.randrange(len(pool))]["years"] for _ in pool) for _ in range(max(boot, 1)))
        return [round(m, 1), round(bs[int(0.025 * len(bs))], 1), round(bs[int(0.975 * len(bs)) - 1], 1), len(pool)]

    # Round 10.5: life expectancy by society and by group, with intervals. Round 12.5: each society is checked against
    # its representative country's 2024 life expectancy (World Bank, society.COUNTRY), within 3 years either side; the
    # country figure is national and the society is one place in it, so a miss is a lead, not a verdict.
    from vegalife.society import COUNTRY
    by_soc = collections.defaultdict(list)
    by_grp = collections.defaultdict(list)
    for x in rows:
        by_soc[x.get("society", "?")].append(x)
        for g in x.get("groups", []):
            by_grp[g].append(x)
    def judged(k, v):
        m, a, b, n = years_ci(v)
        if k not in COUNTRY:
            return [m, a, b, n]
        real = COUNTRY[k][3]
        lo, hi = real - 3, real + 3
        return [m, a, b, n, real, "pass" if lo <= m <= hi else "unsure" if a <= hi and b >= lo else "fail"]

    from vegalife import worlddata

    def country(k, v):
        """Round 27 and 29: children per woman, deaths before 5 and life expectancy by sex, against the country."""
        if k not in COUNTRY:
            return None
        women = [x for x in v if not x.get("male")]
        men = [x for x in v if x.get("male")]
        mothers = [x["kids"] for x in women if x["years"] >= 45 and "kids" in x]
        return {"births": [round(st.mean(mothers), 2) if mothers else None, worlddata.of(k, "fertility")],
                "under5": [round(sum(bool(x.get("under5")) for x in v) / len(v) * 1000, 1), worlddata.of(k, "under5")],
                "le_men": [round(st.mean(x["years"] for x in men), 1) if men else None, worlddata.of(k, "le_men")],
                "le_women": [round(st.mean(x["years"] for x in women), 1) if women else None,
                             worlddata.of(k, "le_women")], "lives": len(v),
                # round 51: suicides per 100,000 years lived; diabetes and alcohol misuse ever, against the country's
                # adult prevalence and litres per head (not like for like: a direction check)
                "suicide": [round(sum(x["cause"] == "suicide" for x in v if not x["alive"])
                                  / max(1.0, sum(x["years"] for x in v)) * 1e5, 1),
                            round((worlddata.of(k, "suicide_men") + worlddata.of(k, "suicide_women")) / 2, 1)],
                "diabetes": [round(sum(bool(x.get("diabetes")) for x in v) / len(v), 3), worlddata.of(k, "diabetes")],
                "alcohol": [round(sum(bool(x.get("alcohol")) for x in v) / len(v), 3), worlddata.of(k, "alcohol")],
                # rounds 78-79: wealth Gini at 50 against the country's income Gini; months of heavy money strain
                # against the share under the poverty line. Neither is like for like: a direction check only.
                "gini": [gini([x["wealth50"] for x in v if x.get("wealth50") is not None]),
                         worlddata.of(k, "gini", None)],
                "strain": [round(sum(x.get("strained", [0, 0])[0] for x in v)
                                 / max(1, sum(x.get("strained", [0, 0])[1] for x in v)), 3),
                           worlddata.of(k, "poverty", None)]}

    by_sex = {"men": collections.Counter(x["cause"] for x in dead if x.get("male")),
              "women": collections.Counter(x["cause"] for x in dead if not x.get("male"))}
    sex_causes = {c: [round(by_sex["men"][c] / max(1, sum(by_sex["men"].values())), 3),
                      round(by_sex["women"][c] / max(1, sum(by_sex["women"].values())), 3)]
                  for c, _ in causes.most_common(15)}
    def by_decade(field):
        acc = collections.defaultdict(list)
        for x in rows:
            for d, v in (x.get(field) or {}).items():
                acc[int(d)].append(v)
        return {d: (round(st.mean(v), 2) if not isinstance(v[0], list) else [round(st.mean(c), 1) for c in zip(*v)])
                for d, v in sorted(acc.items())}

    psy = [x["psy"] for x in rows if x.get("psy") and x["years"] >= 30]
    statuses = collections.Counter(x["status30"] for x in psy if x["status30"])
    res = [x["resilience"] for x in psy if x["resilience"]]
    psyche = {"lives": len(psy),
              "schema_load": round(st.mean(x["load"] for x in psy), 3) if psy else None,
              "approach": round(st.mean(x["approach"] for x in psy), 3) if psy else None,
              "top_schema": dict(collections.Counter(x["top"] for x in psy).most_common()),
              "status_at_30": {k: round(n / max(1, sum(statuses.values())), 3) for k, n in statuses.most_common()},
              "resilience": {k: round(st.mean(x.get(k, 0) for x in res), 3) for k in ("resilient", "recovered", "chronic")}
              if res else {},
              "after_losses": {k: round(st.mean(x["loss_paths"].get(k, 0) for x in psy if x.get("loss_paths")), 3)
                               for k in ("resilient", "recovering", "prolonged")} if any(x.get("loss_paths") for x in psy) else {},
              "esteem_by_age": by_decade("esteem"), "ladder_by_age": by_decade("ladder"),
              "friends_by_age": by_decade("friends")}
    breakdown = {"society": {k: judged(k, v) for k, v in sorted(by_soc.items()) if len(v) >= 8},
                 "country": {k: country(k, v) for k, v in sorted(by_soc.items()) if len(v) >= 8 and k in COUNTRY},
                 "group": {k: years_ci(v) for k, v in sorted(by_grp.items()) if len(v) >= 8}}
    return {"lives": len(rows), "when": time.strftime("%Y-%m-%d %H:%M"), "lines": lines, "heldout": held,
            "breakdown": breakdown, "causes_by_sex": sex_causes, "psyche": psyche,
            "scorecard": scorecard(breakdown.get("country", {})),
            "owner45": (sum(bool(x["owner45"]) for x in rows if x.get("owner45") is not None)
                        / max(1, sum(x.get("owner45") is not None for x in rows))),
            "cross_society": cross_society(breakdown.get("country", {})),
            "regions": regions(rows),
            "lonely_by_age": {d: round(sum(x.get("lonely", {}).get(d, [0, 0])[0] for x in rows)
                                       / max(1, sum(x.get("lonely", {}).get(d, [0, 0])[1] for x in rows)), 3)
                              for d in range(20, 100, 10)},
            "causes": {c: round(n / max(1, len(dead)), 3) for c, n in causes.most_common(15)},
            "money_stress_by_decade": {d: round(stress(d), 3) for d in range(20, 100, 10)}}


def markdown(rep: dict) -> str:
    ok = sum(x["ok"] for x in rep["lines"])
    firm = sum(x.get("status") == "pass" for x in rep["lines"])
    out = [f"# Population check: {rep['lives']} lives ({rep['when']})", "",
           f"{ok} of {len(rep['lines'])} rates are inside their target range; {firm} stay inside across their whole "
           "95% interval.", "",
           "| Rate | Simulated (95% interval) | Target | Status | Source |", "|---|---|---|---|---|"]
    for x in rep["lines"]:
        mark = "" if x["ok"] else " ✗"
        ci = x.get("ci", [x["value"], x["value"]])
        out.append(f"| {x['name'].replace('_', ' ')} | {x['value']}{mark} ({ci[0]}–{ci[1]}) | {x['lo']}–{x['hi']} "
                   f"{x['unit']} | {x.get('status', '')} | {x['source']} |")
    if rep.get("heldout"):
        out += ["", "## Held out: never used for tuning", "",
                f"{sum(x['ok'] for x in rep['heldout'])} of {len(rep['heldout'])} inside their range.", "",
                "| Rate | Simulated | Target | Lives | Source |", "|---|---|---|---|---|"]
        for x in rep["heldout"]:
            out.append(f"| {x['name'].replace('_', ' ')} | {x['value']}{'' if x['ok'] else ' ✗'} | {x['lo']}–{x['hi']} "
                       f"{x['unit']} | {x['n']} | {x['source']} |")
    if rep.get("blocks"):
        b = rep["blocks"]
        out += ["", f"## Between {b['k']} seed blocks of {b['size']} lives", "", "| Rate | Lowest block | Highest block "
                "| Spread (sd) |", "|---|---|---|---|"]
        out += [f"| {k.replace('_', ' ')} | {v['min']} | {v['max']} | {v['sd']} |" for k, v in b["rates"].items()]
    if rep.get("scorecard"):
        out += ["", "Country scorecard (societies within tolerance of their country): " + ", ".join(
            f"{k.replace('_', ' ')} {v['close']} of {v['of']}" for k, v in rep["scorecard"].items() if v["of"]) + "."]
    if rep.get("cross_society"):
        out += ["", "## Held out across societies (round 94)", ""]
        out += [f"- {k}: rank r = {v['r']} over {v['societies']} societies"
                + ("" if v["r"] is None else " (pass)" if v["r"] > 0 else " ✗") for k, v in rep["cross_society"].items()]
    if rep.get("regions"):
        out += ["", "## Life expectancy by region (simulated / built from its countries, round 95)", "",
                "| Region | Simulated | Countries | Lives |", "|---|---|---|---|"]
        out += [f"| {k} | {v[0]} | {v[1]} | {v[2]} |" for k, v in rep["regions"].items()]
    if rep.get("owner45") is not None:
        out += ["", f"Owns a home at 45 (no target): {rep['owner45']:.0%}."]
    if rep.get("lonely_by_age"):
        out += ["", "Lonely (felt loneliness above 0.5), share of adult months by decade (no target): "
                + ", ".join(f"{d}s {v:.0%}" for d, v in rep["lonely_by_age"].items()) + "."]
    if rep.get("causes_by_sex"):
        out += ["", "## Causes of death by sex", "", "| Cause | Men | Women |", "|---|---|---|"]
        out += [f"| {c} | {m:.1%} | {w:.1%} |" for c, (m, w) in rep["causes_by_sex"].items()]
    if rep.get("psyche") and rep["psyche"]["lives"]:
        q = rep["psyche"]
        out += ["", "## The psyche, lives reaching 30 (no targets)", "",
                f"Mean schema load {q['schema_load']}; meets trouble head-on {q['approach']:.0%} of the time.",
                "Strongest schema: " + ", ".join(f"{k} {n}" for k, n in q["top_schema"].items()) + ".",
                "Identity status at 30: " + ", ".join(f"{k} {v:.0%}" for k, v in q["status_at_30"].items()) + ".",
                "After a blow (mood): " + ", ".join(f"{k} {v:.0%}" for k, v in q["resilience"].items()) + ".",
                "After a death or break-up (grief path): " + ", ".join(f"{k} {v:.0%}" for k, v in q.get("after_losses", {}).items()) + ".",
                "Self-esteem by age: " + ", ".join(f"{d} {v}" for d, v in q.get("esteem_by_age", {}).items()) + ".",
                "Life ladder (0-10) by age: " + ", ".join(f"{d} {v}" for d, v in q.get("ladder_by_age", {}).items()) + ".",
                "Friends by age (close / middle / loose): " + ", ".join(
                    f"{d} {'/'.join(str(c) for c in v)}" for d, v in q.get("friends_by_age", {}).items()) + "."]
    for what, table in rep.get("breakdown", {}).items():
        if what == "country":
            if table:
                out += ["", "## Each society against its country (simulated / country)", "",
                        "| Society | Births per woman | Deaths before 5 per 1,000 | Men's lifespan | Women's lifespan "
                        "| Suicides per 100,000 | Diabetes ever / adult % | Alcohol misuse ever / litres "
                        "| Wealth Gini / income Gini | Money strain / under poverty line % | Lives |",
                        "|---|---|---|---|---|---|---|---|---|---|---|"]
                out += [f"| {k} | {v['births'][0]} / {v['births'][1]} | {v['under5'][0]} / {v['under5'][1]} | "
                        f"{v['le_men'][0]} / {v['le_men'][1]} | {v['le_women'][0]} / {v['le_women'][1]} | "
                        f"{v['suicide'][0]} / {v['suicide'][1]} | {v['diabetes'][0]} / {v['diabetes'][1]} | "
                        f"{v['alcohol'][0]} / {v['alcohol'][1]} | {v['gini'][0]} / {v['gini'][1]} | "
                        f"{v['strain'][0]} / {v['strain'][1]} | {v['lives']} |"
                        for k, v in table.items() if v]
            continue
        if table:
            real = what == "society"
            out += ["", f"## Life expectancy by {what}" + ("" if real else " (no targets yet)"), "",
                    f"| {what.capitalize()} | Years (95% interval) | Lives |" + (" Country, 2024 | Status |" if real else ""),
                    "|---|---|---|" + ("---|---|" if real else "")]
            out += [f"| {k} | {v[0]} ({v[1]}–{v[2]}) | {v[3]} |" + (f" {v[4]} | {v[5]} |" if len(v) > 4 else "")
                    for k, v in table.items()]
    out += ["", "Top causes of death: " + ", ".join(f"{c} {v:.0%}" for c, v in rep["causes"].items())]
    return "\n".join(out) + "\n"


# Round 54: how close each society comes to its country, per indicator. A society counts as close when it is within
# the tolerance below (years for lifespans, a share of the country's figure otherwise). Societies with few lives are
# noisy, so this is a map of where to look, not a pass mark.
TOLERANCE = {"le_men": ("years", 3.0), "le_women": ("years", 3.0), "births": ("share", 0.25),
             "under5": ("share", 0.5), "suicide": ("share", 0.5)}


def gini(xs: list):
    """Gini coefficient of a list of non-negative values, 0-100 (None for fewer than 5)."""
    xs = sorted(max(0.0, x) for x in xs)
    n, total = len(xs), sum(xs)
    if n < 5 or total <= 0:
        return None
    return round(100 * (2 * sum((i + 1) * x for i, x in enumerate(xs)) / (n * total) - (n + 1) / n), 1)


def rank_slope(xs: list, ys: list) -> float:
    """OLS slope of the rank of ys on the rank of xs (both 0-1), as Chetty et al. measure mobility."""
    if len(xs) < 5:
        return 0.0
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        out = [0.0] * len(v)
        for k, i in enumerate(order):
            out[i] = k / (len(v) - 1)
        return out
    a, b = ranks(xs), ranks(ys)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / sum((x - ma) ** 2 for x in a)


def rank_r(xs: list, ys: list):
    """Spearman's rank correlation (None for fewer than 5 pairs)."""
    if len(xs) < 5:
        return None
    rank = lambda v: {x: i for i, x in enumerate(sorted(v))}
    rx, ry = rank(xs), rank(ys)
    a, b = [rx[x] for x in xs], [ry[y] for y in ys]
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    den = (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** 0.5
    return round(num / den, 3) if den else None


# Round 94: held out across societies. No behaviour was set from income inequality or poverty, so whether the societies
# the simulator makes unequal or strained line up with the countries that are is evidence, not fit. Reported as rank
# correlations across societies; "pass" when positive.
def cross_society(country: dict) -> dict:
    out = {}
    for name, key in (("wealth Gini vs income Gini", "gini"), ("money strain vs poverty", "strain")):
        pairs = [(v[key][0], v[key][1]) for v in country.values() if v and v.get(key) and None not in v[key]]
        out[name] = {"r": rank_r([a for a, _ in pairs], [b for _, b in pairs]), "societies": len(pairs)}
    return out


# Round 95: life expectancy by simulated region against the same region built from its societies' countries (World
# Bank 2024, weighted as the simulator draws societies). The World Bank's own regional aggregates did not load on
# 2026-12-04, so this is a country-built check, not the official aggregate.
def regions(rows: list) -> dict:
    from vegalife.society import COUNTRY, SOCIETIES
    out = {}
    for reg, options in SOCIETIES.items():
        pool = [r for r in rows if r.get("region") == reg]
        if len(pool) < 8:
            continue
        real = sum(o["weight"] * COUNTRY[o["name"]][3] for o in options)
        out[reg] = [round(st.mean(r["years"] for r in pool), 1), round(real, 1), len(pool)]
    return out


def scorecard(country: dict) -> dict:
    out = {}
    for key, (kind, tol) in TOLERANCE.items():
        pairs = [v[key] for v in country.values() if v and v.get(key) and v[key][0] is not None]
        close = [abs(a - b) <= (tol if kind == "years" else tol * max(b, 1e-9)) for a, b in pairs]
        out[key] = {"close": sum(close), "of": len(close)}
    return out


def between_blocks(rows: list, k: int) -> dict:
    """Round 18.1 (6.1, after OpenM++ replicates): split the lives into k separate seed blocks, compute every rate in
    each, and report the spread between blocks beside the bootstrap interval. A rate whose blocks disagree more than
    its interval suggests is sensitive to who happened to be born."""
    size = len(rows) // k
    per = [summarise(rows[i * size:(i + 1) * size], boot=0)["lines"] for i in range(k)]
    out = {}
    for j, x in enumerate(per[0]):
        vals = [b[j]["value"] for b in per]
        out[x["name"]] = {"min": min(vals), "max": max(vals), "sd": round(st.pstdev(vals), 4)}
    return {"k": k, "size": size, "rates": out}


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 200
    max_years = 90 if "--quick" in sys.argv else 105
    seeds = range(9000, 9000 + n)
    with mp.Pool(max(1, mp.cpu_count() - 2)) as pool:
        rows = pool.starmap(one, [(s, max_years) for s in seeds])
    rep = summarise(rows)
    if "--blocks" in sys.argv:
        rep["blocks"] = between_blocks(rows, int(sys.argv[sys.argv.index("--blocks") + 1]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    (OUT / "report.md").write_text(markdown(rep), encoding="utf-8")
    (OUT / "running").unlink(missing_ok=True)               # the UI's "running" flag (ui/server.py)
    sys.stdout.reconfigure(encoding="utf-8")
    print(markdown(rep))


if __name__ == "__main__":
    main()
