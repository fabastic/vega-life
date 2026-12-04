"""The psychological phase (round 11): how what happened to him becomes how he sees himself.

Schemas (11.1)
  Early maladaptive schemas, after Young's schema therapy model (Young, Klosko & Weishaar 2003; the full list has 18,
  in five domains; nine are used here and the list was not checked on a source page). Each is a strength 0-1 built
  from what happens to him: ACEs, losses, bullying, prejudice, rejection, cold care, failure, a strict home. They form
  fast in childhood and set hard after 18; they are reinforced easily and erode slowly, faster with a warm partner or
  treatment. They show in his answers: `ITEMS` are statements in our own words (not the Young Schema Questionnaire),
  answered 1-6 from the schema's strength.

Coping (11.2)
  After Lazarus & Folkman (1984): when something bad happens he either approaches it (deals with the problem) or avoids
  it (distraction, numbing, withdrawal). Which he picks is learned from what worked before: approach pays off when
  the problem can be changed and costs when it cannot; avoidance brings relief now and wear later, and the later cost
  is not in what he learns from, which is how avoidance becomes a habit. Values update by a simple delta rule.

Narrative identity (11.3)
  After McAdams: at 18, 30 and 50 his life story is told from his own record of salient events. Redemption sequences
  (a bad scene followed by a good one) and contamination sequences (good turned bad) are counted in the record, as
  ground truth. `story_score` scores any told story, his network's included, by the same two kinds of sequence, so
  his account can be compared with his life. Scoring his network's story needs a trained life that talks.

Self-concept clarity (11.4)
  After Campbell et al. (1996): how clearly and consistently he knows who he is. Every year from 12 his self-model
  (conscious.py) is recorded; clarity is the mean overlap between consecutive answers. `clarity_of` scores any series
  of answers, his network's included.

Identity status (17.1)
  After Marcia (1966): from 12 to 30, how much he explores (tries courses, partners, places, beliefs; questions who he
  is) and how much he commits (a job he keeps, a partner he marries, a faith he practises). The four statuses are the
  quadrants: diffusion (little of either), foreclosure (commitment without exploring), moratorium (exploring, not yet
  committed) and achievement (committed after exploring). Weights are judgement.

Cognitive distortions (17.2)
  After Beck and Burns: a strong schema bends how he reads a bad event. Each schema has its typical distortion
  (vulnerability: catastrophising; mistrust: mind-reading; failure and unrelenting standards: all-or-nothing;
  defectiveness: personalising; abandonment: fortune-telling; social isolation: overgeneralising). They are counted
  and can surface as his thought.

Resilience (17.3)
  After Bonanno (2004): measured, not set. After each strong blow, the months until his mood is back near where it
  was: within 3 months is resilient, within 12 recovery, longer chronic.

Adult attachment (32)
  After Hazan & Shaver (1987), who found about 56% secure, 25% avoidant and 19% anxious in adult love (not checked on a
  source page): set at 18 from his childhood attachment and his schemas (abandonment leans anxious; mistrust and
  emotional deprivation lean avoidant), then moved slowly by a secure partner (earned security).

Defences (33)
  After Vaillant: the share of mature defences (humour, sublimation, anticipation) against immature ones (projection,
  acting out) rises with age and falls under load. Direction only; the slope is judgement.

Meaning in life (34)
  After Steger et al. (2006): presence of meaning from his bonds, work, faith and generativity; search for meaning
  from identity crisis and its absence.

Generativity (35)
  After Erikson and McAdams: care for the next generation at midlife, from his children, mentoring and volunteering.

Values (36)
  Schwartz's ten basic values, read from his traits and his society's tightness. The links follow Roccas et al.
  (2002) in direction only (not checked on a source page). Benevolence tilts volunteering and tradition tilts
  religious practice (seasons._value, hardships); nothing else.

Emotion regulation (68)
  After Gross & John (2003): when something bad happens he reappraises (sees it another way) or suppresses (holds the
  feeling in). Learned like coping. Reappraisal lifts the month a little; suppression calms the surface now, costs
  load and closeness later. Weights are judgement.

Self-esteem (69)
  After Orth & Robins: low in adolescence, rising to a peak around 60, falling in old age, pulled down by the
  defectiveness and failure schemas and up by work and love. Shape from their findings, sizes judgement.

Life satisfaction (70)
  A 0-10 ladder from mood, health, money, love and meaning, read on demand; no target.

Purpose and regret (71)
  The goals he set at 18 (a course, a family, work), whether he met them, and the regrets counted from his record.

Moral life (73)
  Forgiveness: a forgiving disposition (agreeableness, approach coping) lets grudges fade faster. Moral identity from
  how often he stood up for someone against how often he acted on his own bias.

His children's childhoods (76-77)
  The parent he becomes, from his own childhood (warmth he had, ACEs, attachment); and the adverse experiences his
  children live through in his home: separation, his drinking, his depression, his prison time.

Its own random generator. It changes calibrated outcomes in two ways: coping's small effects on anxiety and
allostatic load, and the schema load that feeds the depression hazard (mental.DEP_TRIGGERS["schemas"], round 12.3).
"""
from __future__ import annotations

import math
import random
import re
from typing import Dict, List, Tuple

SCHEMAS = ["abandonment", "mistrust", "emotional deprivation", "defectiveness", "social isolation", "failure",
           "vulnerability", "subjugation", "unrelenting standards"]
ITEMS = {
    "abandonment": ["People I love will leave me in the end.", "I hold on to people because I expect to lose them."],
    "mistrust": ["If I let my guard down, someone will use it against me.", "People usually have a hidden reason."],
    "emotional deprivation": ["No one really understands what I need.", "I have rarely felt looked after."],
    "defectiveness": ["If people knew the real me they would not want me.", "Something about me is wrong."],
    "social isolation": ["I do not fit in anywhere.", "I am different from everyone around me."],
    "failure": ["I am less capable than other people.", "Whatever I try, I fall short."],
    "vulnerability": ["Something terrible could happen at any moment.", "The world is not a safe place."],
    "subjugation": ["I do what others want so they will not be angry.", "My wishes do not count."],
    "unrelenting standards": ["Anything less than the best is a failure.", "I cannot rest until everything is right."],
}
THOUGHT = {
    "abandonment": "Everyone leaves in the end.", "mistrust": "I cannot trust people.",
    "emotional deprivation": "No one is really there for me.", "defectiveness": "There is something wrong with me.",
    "social isolation": "I do not belong anywhere.", "failure": "I am not good enough.",
    "vulnerability": "Something bad is going to happen.", "subjugation": "What I want does not matter.",
    "unrelenting standards": "It has to be perfect.",
}
# What feeds each schema: event keys (or words in the event) and state levels. Judgement, to be checked against the
# schema measures in round 11's tests and the population report.
EVENT_FEED = {
    "abandonment": ("divorce", "breakup", "own_divorce", "death", "estranged", "abandoned"),   # "loss" was never emitted
    "mistrust": ("affair", "betray", "abuse", "hit at home", "sexually abused", "assault"),
    "emotional deprivation": ("too unwell in their mind", "worthless"),
    "defectiveness": ("worthless", "bullied", "prejudice", "do not take it well"),
    "social isolation": ("left out", "no one to sit with", "bullied"),
    "failure": ("fails", "loses his job", "rejected", "drops out"),
    "vulnerability": ("hurt the other", "gunfire", "floods", "diagnosed", "mugged", "pandemic"),
    "subjugation": ("shouted at", "is not allowed", "is forbidden", "has to obey"),
    "unrelenting standards": ("cram school", "the one exam"),
}
DISTORTION = {"vulnerability": ("catastrophising", "This is going to end in disaster."),
              "mistrust": ("mind-reading", "I know what they really think of me."),
              "failure": ("all-or-nothing", "If it is not perfect, it is a failure."),
              "unrelenting standards": ("all-or-nothing", "If it is not perfect, it is a failure."),
              "defectiveness": ("personalising", "This happened because of me."),
              "abandonment": ("fortune-telling", "They are going to leave, I can tell."),
              "social isolation": ("overgeneralising", "This always happens to me."),
              "emotional deprivation": ("overgeneralising", "No one ever comes through for me."),
              "subjugation": ("should statements", "I should just do what they want.")}
# Round 37: mean-level change from 20 to 60 (Roberts, Walton & Viechtbauer 2006: conscientiousness and agreeableness
# rise, neuroticism falls). The simulator had none (24 lives: C 0.431 to 0.436). Totals over the 40 years, about half
# a standard deviation for C; the sizes are judgement, the directions are the paper's (not checked on a source page).
MATURE = {"conscientiousness": 0.075, "agreeableness": 0.045, "neuroticism": -0.06}
AVOID_WEAR = 0.0005      # allostatic load per avoidance (2026-12-04: 0.002 saturated the load by 12); judgement
STATUSES = ("diffusion", "foreclosure", "moratorium", "achievement")
CONTROLLABLE = ("work", "school", "money", "debt", "exam", "argue", "conflict", "job")


def clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


class Psyche:
    def __init__(self, seed: int):
        self.rng = random.Random(seed * 49979687 + 41)
        self.schema: Dict[str, float] = {k: 0.05 for k in SCHEMAS}
        self.v_approach, self.v_avoid = 0.2, 0.2          # learned value of each coping style
        self.coped: List[int] = []                         # 1 approach, 0 avoid, most recent last
        self.salient: List[Tuple[float, float, str]] = []  # (age in years, valence, text) of strong events
        self.stories: Dict[int, dict] = {}
        self.selves: List[Tuple[int, List[str]]] = []
        self.explore, self.commit = 0.2, 0.1              # Marcia's two axes (17.1)
        self.statuses: List[Tuple[int, str]] = []          # (age in years, status), yearly from 12 to 30
        self.distortions: Dict[str, int] = {}              # how often each bent a bad event (17.2)
        self.last_distortion = ""
        self.blows: List[list] = []                        # [age, mood before, months so far, done] (17.3)
        self.attachment = ""                               # secure, anxious or avoidant, from 18 (32)
        self.v_reappraise, self.v_suppress = 0.2, 0.2      # (68)
        self.regulated: List[int] = []                     # 1 reappraised, 0 suppressed
        self.esteem = 0.45                                 # (69)
        self.goals: Dict[str, bool] = {}                   # goal -> met (71)
        self.kid_aces: Dict[str, bool] = {}                # what his children lived through in his home (77)
        self.generativity = 0.0                            # (35)

    def to_json(self) -> dict:
        regulated = getattr(self, "regulated", [])
        return {"attachment": getattr(self, "attachment", ""), "generativity": round(getattr(self, "generativity", 0.0), 3),
                "reappraisal": round(sum(regulated) / len(regulated), 3) if regulated else None,
                "esteem": round(getattr(self, "esteem", 0.45), 3), "goals": dict(getattr(self, "goals", {})),
                "kid_aces": sorted(getattr(self, "kid_aces", {})), "inner": getattr(self, "inner", [])[::5],
                "status": self.status(), "distortions": dict(getattr(self, "distortions", {})),
                "resilience": self.resilience(), "schemas": {k: round(v, 3) for k, v in self.schema.items()},
                "coping": round(self.approach_share(), 3), "stories": self.stories, "clarity": round(self.clarity(), 3)}

    # ------------------------------------------------------------------ schemas
    def answer(self, item: str) -> int:
        """His answer, 1 (not at all like me) to 6 (exactly like me), to one of ITEMS."""
        k = next(k for k, v in ITEMS.items() if item in v)
        return 1 + round(5 * clip(self.schema[k] + self.rng.gauss(0, 0.08)))

    def load(self) -> float:
        """The mean of his three strongest schemas: how much they weigh on him now (feeds mental.DEP_TRIGGERS)."""
        return sum(sorted(self.schema.values())[-3:]) / 3

    def survey(self) -> Dict[str, float]:
        return {k: sum(self.answer(i) for i in ITEMS[k]) / len(ITEMS[k]) for k in SCHEMAS}

    def line(self) -> str:
        k = max(self.schema, key=self.schema.get)
        if getattr(self, "last_distortion", "") and self.rng.random() < 0.3:
            text, self.last_distortion = self.last_distortion, ""
            return text
        return THOUGHT[k] if self.schema[k] > 0.45 and self.rng.random() < 0.3 else ""

    def _feed(self, p, F) -> Tuple[Dict[str, float], set]:
        """How strongly this month pushes each schema, and which pushes came from a single strong event (these teach
        fast, as one scene can; the rest are slow pressures from how things are)."""
        s = p.s
        drive = {k: 0.0 for k in SCHEMAS}
        hit = set()
        for h in p.happenings:
            text, key, val = h.get("text", ""), h.get("key", ""), h.get("valence", 0.0)
            if val > -0.3:
                continue
            for k, words in EVENT_FEED.items():
                if key in words or any(w in text for w in words):
                    drive[k] = max(drive[k], 0.35 + 0.5 * min(1.0, -val))
                    hit.add(k)
        drive["emotional deprivation"] = max(drive["emotional deprivation"], 0.8 * (0.5 - s["caregiver_attention"]) * (p.years < 14))
        drive["social isolation"] = max(drive["social isolation"], 0.9 * (s["peer_isolation"] - 0.3))
        drive["subjugation"] = max(drive["subjugation"], 0.5 * F["cultural_strictness"] * s["household_friction"] * (p.years < 18))
        soc = getattr(p, "society", None)
        if soc is not None and p.years < 19:
            drive["unrelenting standards"] = max(drive["unrelenting standards"], 0.5 * soc["exam"] * s["conscientiousness"])
        return drive, hit

    def _schemas(self, p, F) -> None:
        young = p.years < 18
        bonds = getattr(p, "bonds", None)
        warm = any(b.relation == "partner" and b.pattern == "secure" for b in getattr(bonds, "bonds", {}).values())
        treated = bool(getattr(p.mind, "treated", {}))
        down = 0.0004 * (1 + 2 * warm + 2 * treated) if not young else 0.001
        drive, hit = self._feed(p, F)
        for k, d in drive.items():
            up = (0.2 if young else 0.05) if k in hit else (0.02 if young else 0.004)
            v = self.schema[k]
            self.schema[k] = clip(v + up * (d - v)) if d > v else clip(v - down * v)

    # ------------------------------------------------------------------ coping
    def approach_share(self, last: int = 40) -> float:
        xs = self.coped[-last:]
        return sum(xs) / len(xs) if xs else 0.5

    def _cope(self, p, h: dict) -> None:
        r, s = self.rng, p.s
        lean = 3 * (self.v_approach - self.v_avoid) + 1.5 * (s["conscientiousness"] - 0.5) \
            - 1.5 * (s["neuroticism"] - 0.5) - 1.0 * self.schema["vulnerability"] - 0.8 * self.schema["failure"]
        approach = r.random() < 1 / (1 + math.exp(-lean))
        can_change = any(w in h.get("text", "") or w == h.get("key") for w in CONTROLLABLE) or r.random() < 0.3
        if approach:
            reward = 1.0 if can_change else -0.3
            s["anxiety"] = clip(s["anxiety"] + (-0.03 if can_change else 0.02))
            self.v_approach += 0.1 * (reward - self.v_approach)
        else:
            s["anxiety"] = clip(s["anxiety"] - 0.015)                       # relief now
            s["allostatic_load"] = clip(s["allostatic_load"] + AVOID_WEAR)  # wear later, not in what he learns from
            self.v_avoid += 0.1 * (0.3 - self.v_avoid)
        self.coped = (self.coped + [int(approach)])[-200:]

    # ------------------------------------------------------------------ the month
    def step(self, p, F) -> None:
        y = p.years
        if y < 3:
            return
        self._schemas(p, F)
        for h in p.happenings:
            v = h.get("valence", 0.0)
            if abs(v) >= 0.7:
                self.salient = (self.salient + [(round(y, 1), v, h.get("text", ""))])[-600:]
            if v <= -0.5 and y >= 8:
                self._distort()
            if v <= -0.7 and y >= 6:
                before = getattr(self, "mood_ema", p.s["mood"])
                self.blows = (getattr(self, "blows", []) + [[round(y, 1), before, 0, False]])[-60:]
        worst = min((h for h in p.happenings if h.get("valence", 0.0) <= -0.5), key=lambda h: h["valence"], default=None)
        if worst is not None and y >= 8:
            self._cope(p, worst)                          # one coping choice a month, for the worst thing in it
            self._regulate(p)
        self._late(p, F)
        self._recover(p)
        if 12 <= y <= 30:
            self._identity(p, F)
        self._adult(p, F)
        if p.age % 12 == 0 and y >= 12:
            me = p.conscious.build_self_model(p)               # as conscious.py builds it; it uses no randomness
            self.selves = (self.selves + [(p.age, me)])[-100:]
        if p.age in (18 * 12, 30 * 12, 50 * 12):
            self.stories[p.age // 12] = self.story(p.age // 12)

    # ------------------------------------------------------------------ identity status, distortions, resilience
    def _identity(self, p, F) -> None:
        s, keys = p.s, {h.get("key", "") for h in p.happenings}
        texts = " ".join(h.get("text", "") for h in p.happenings)
        # Keys as the modules emit them (an audit found "abroad", "emigrated" and "faith" never arrive as keys), plus
        # the texts of leaving the country and of faith found or lost.
        tried = len(keys & {"partner", "study", "work", "moving_in", "identity", "out", "move"}) \
            + sum(w in texts for w in ("a new life in", "contract work abroad", "faith", "converts", "believe"))
        explore = 0.5 * s["openness"] + 0.8 * s.get("identity_crisis", 0.0)
        bonds = getattr(p, "bonds", None)
        married = any(x.relation == "partner" and x.married and not x.gone for x in p.family.people)
        commit = 0.5 * (s["employed"] > 0.5) + 0.4 * married + 0.3 * getattr(p.hardships, "attends", False) \
            + 0.3 * (s["schooling"] > 0.5 and getattr(p.school, "course", None) is not None)
        self.explore = clip(self.explore + 0.02 * (clip(explore) - self.explore) + 0.06 * tried)   # each try adds
        self.commit += 0.02 * (clip(commit) - self.commit)
        if p.age % 12 == 0:
            self.statuses = (getattr(self, "statuses", []) + [(int(p.years), self.status())])[-40:]

    # ------------------------------------------------------------------ rounds 32-36
    def _adult(self, p, F) -> None:
        s, y, r = p.s, p.years, self.rng
        if p.age == 18 * 12 or (y >= 18 and not getattr(self, "attachment", "")):
            sc = self.schema
            anx = 0.5 - s["attachment"] + 0.8 * sc["abandonment"] + 0.2 * s["neuroticism"] + 0.06 + r.gauss(0, 0.15)
            avo = 0.5 - s["attachment"] + 0.5 * (sc["mistrust"] + sc["emotional deprivation"]) \
                + 0.2 * (0.5 - s["agreeableness"]) + 0.03 + r.gauss(0, 0.15)  # M2: +0.1 gave 42% avoidant on 40 lives
            self.attachment = "secure" if max(anx, avo) < 0.45 else ("anxious" if anx >= avo else "avoidant")
        if self.attachment in ("anxious", "avoidant") and y >= 20 and p.age % 12 == 0:
            bonds = getattr(p, "bonds", None)
            if any(b.relation == "partner" and b.pattern == "secure" for b in getattr(bonds, "bonds", {}).values()) \
                    and r.random() < 0.08:
                self.attachment = "secure"                 # earned security with a steady partner (judgement)
        if 20 <= y < 60:                                   # round 37: the maturity principle
            s["conscientiousness"] = clip(s["conscientiousness"] + MATURE["conscientiousness"] / 480)
            s["agreeableness"] = clip(s["agreeableness"] + MATURE["agreeableness"] / 480)
            s["neuroticism"] = clip(s["neuroticism"] + MATURE["neuroticism"] / 480)
        if 35 <= y < 70:
            kids = sum(1 for x in p.family.people if x.relation == "child")
            keys = {h.get("key", "") for h in p.happenings}
            seen = getattr(getattr(p, "seasons", None), "counts", {})    # seasons tags events joy/sorrow, so read its counts
            gives = bool(seen.get("volunteer") or seen.get("grandchild_care")) or bool(keys & {"mentor", "teach"})
            give = 0.3 * min(kids, 2) / 2 + 0.3 * gives + 0.1 * (getattr(p.family, "grandchildren", 0) > 0) \
                + 0.2 * s["agreeableness"] + 0.2 * (s.get("goal_horizon", 0.5) > 0.6)
            self.generativity = clip(getattr(self, "generativity", 0.0) + 0.01 * (give - getattr(self, "generativity", 0.0)))

    # ------------------------------------------------------------------ rounds 68-77
    def _regulate(self, p) -> None:
        r, s = self.rng, p.s
        v_re, v_sup = getattr(self, "v_reappraise", 0.2), getattr(self, "v_suppress", 0.2)
        lean = 3 * (v_re - v_sup) + 1.5 * (s["openness"] - 0.5) - 1.0 * (s["neuroticism"] - 0.5) \
            - 0.8 * (getattr(self, "attachment", "") == "avoidant")
        if r.random() < 1 / (1 + math.exp(-lean)):
            p.apply({"anxiety": -0.015}, fades=True)        # M2: mood is recomputed monthly, so ease worry instead
            self.v_reappraise = v_re + 0.1 * (0.6 - v_re)
            pick = 1
        else:
            s["anxiety"] = clip(s["anxiety"] - 0.01)
            s["allostatic_load"] = clip(s["allostatic_load"] + 0.0003)
            p.apply({"loneliness": 0.01}, fades=True)        # holding it in keeps people at a distance
            self.v_suppress = v_sup + 0.1 * (0.4 - v_sup)
            pick = 0
        self.regulated = (getattr(self, "regulated", []) + [pick])[-200:]

    def _late(self, p, F) -> None:
        s, y, m = p.s, p.years, p.age
        if y >= 10 and m % 12 == 0:                        # (93) a yearly record of the inner life, for the life page
            self.inner = (getattr(self, "inner", []) + [[int(y), round(getattr(self, "esteem", 0.45), 3),
                                                          self.ladder(p), round(self.load(), 3)]])[-110:]
        if y >= 10:                                        # (69) self-esteem
            shape = -0.08 + 0.18 * clip((y - 15) / 45) - 0.2 * clip((y - 65) / 30)
            partner = p.family.partner(m) is not None
            target = clip(0.5 + shape - 0.4 * self.schema["defectiveness"] - 0.2 * self.schema["failure"]
                          + 0.08 * (s["employed"] > 0.5) + 0.08 * partner)
            self.esteem = clip(getattr(self, "esteem", 0.45) + 0.02 * (target - getattr(self, "esteem", 0.45)))
        if m == 19 * 12 + 1:                               # (71) the goals he sets, once the course is decided
            self.goals = {"study": p.school.wanted is not None, "family": s["children"] >= 0.5 or p.s["openness"] < 0.6,
                          "good work": True}
            self.goals = {k: False for k, want in self.goals.items() if want}
        g = getattr(self, "goals", {})
        if "study" in g and p.tertiary_degree > 0.5 and not p.school.dropped_out:
            g["study"] = True
        if "family" in g and any(x.relation == "child" for x in p.family.people):
            g["family"] = True
        if "good work" in g and (getattr(p.economy, "tier", None) or 0) >= 2:
            g["good work"] = True
        forgive = clip(0.5 * s["agreeableness"] + 0.5 * self.approach_share())     # (73)
        if s.get("grudge", 0) > 0:
            s["grudge"] = clip(s["grudge"] * (1 - 0.02 * forgive))
        kids = [x for x in p.family.people if x.relation == "child" and x.alive and 0 <= m - x.born < 216]
        if kids:                                           # (77) his children's ACEs, from what happens in his home
            ka = getattr(self, "kid_aces", {})
            if any(h.get("key") in ("own_divorce", "breakup") for h in p.happenings):
                ka["parental_separation"] = True
            if "alcohol use" in p.mind.active:
                ka["parent_substance"] = True
            if "depression" in p.mind.active:
                ka["parent_mental_illness"] = True
            if getattr(p.hardships, "in_prison_until", 0):
                ka["household_prison"] = True
            self.kid_aces = ka

    def parent_style(self, p) -> str:
        """(76) The parent he becomes: warmth from his own attachment and schemas, firmness from his conscientiousness
        and his society; Baumrind's four styles as world.parenting_style names them. Transmission is partial."""
        s = p.s
        warm = (getattr(self, "attachment", "") == "secure") + (self.schema["emotional deprivation"] < 0.3) \
            + (s["agreeableness"] > 0.5) >= 2
        firm = s["conscientiousness"] + 0.3 * (p.society["tight"] if getattr(p, "society", None) else 0.5) > 0.6
        return {(1, 1): "authoritative", (0, 1): "authoritarian", (1, 0): "permissive", (0, 0): "neglectful"}[(int(warm), int(firm))]

    def ladder(self, p) -> float:
        """(70) Life satisfaction, 0-10."""
        s = p.s
        partner = p.family.partner(p.age) is not None
        v = 0.35 * s["mood"] + 0.2 * s["health"] + 0.15 * clip(s["wealth"] * 2) + 0.15 * partner \
            + 0.15 * self.meaning(p)["presence"]
        return round(10 * clip(v), 1)

    def regrets(self, p) -> List[str]:
        """(71) Regrets read from his record: goals unmet, people lost to estrangement, betrayals, roads not taken."""
        out = [f"never managed {k}" for k, met in getattr(self, "goals", {}).items() if not met]
        if any(getattr(b, "pattern", "") == "estranged" for b in getattr(getattr(p, "bonds", None), "bonds", {}).values()):
            out.append("stopped speaking to someone close")
        if getattr(p.hardships, "counts", {}).get("quit", 0) == 0 and getattr(p.hardships, "ever_smoked", False):
            out.append("never quit smoking")
        return out

    def moral_identity(self, p) -> float:
        """(73) How much doing right is part of who he is: standing up for people against acting on bias."""
        pj = p.prejudice
        return clip(0.5 + 0.05 * (pj.stood_up - pj.acted))

    def defences(self, p) -> float:
        """Share of mature defences (33)."""
        return clip(0.3 + 0.008 * (p.years - 20) - 0.4 * p.s["allostatic_load"] + 0.2 * self.approach_share())

    def meaning(self, p) -> Dict[str, float]:
        """Presence of and search for meaning (34)."""
        s = p.s
        bonds = getattr(p, "bonds", None)
        close = sum(1 for b in getattr(bonds, "bonds", {}).values() if b.trust > 0.6) / 5
        presence = clip(0.3 * min(1.0, close) + 0.25 * (s["employed"] > 0.5) + 0.2 * p.hardships.faith
                        + 0.25 * getattr(self, "generativity", 0.0) + 0.1)
        return {"presence": round(presence, 3), "search": round(clip(s.get("identity_crisis", 0.0) + 0.3 * (1 - presence)), 3)}

    def values(self, p) -> Dict[str, float]:
        """Schwartz's ten values, 0-1 (36)."""
        s = p.s
        tight = p.society["tight"] if getattr(p, "society", None) else 0.5
        O, C, E, A, N = s["openness"], s["conscientiousness"], s["extraversion"], s["agreeableness"], s["neuroticism"]
        v = {"self-direction": O, "stimulation": 0.6 * O + 0.4 * E, "hedonism": 0.5 * E + 0.5 * (1 - C),
             "achievement": 0.5 * C + 0.5 * E, "power": 0.6 * (1 - A) + 0.4 * E, "security": 0.5 * C + 0.5 * N,
             "conformity": 0.5 * C + 0.5 * tight, "tradition": 0.4 * (1 - O) + 0.6 * tight,
             "benevolence": A, "universalism": 0.6 * O + 0.4 * A}
        return {k: round(clip(x), 3) for k, x in v.items()}

    def status(self) -> str:
        e, c = getattr(self, "explore", 0.2), getattr(self, "commit", 0.1)
        return STATUSES[(e >= 0.35) * 2 + (c >= 0.35)]

    def _distort(self) -> None:
        k = max(self.schema, key=self.schema.get)
        if self.schema[k] >= 0.35 and self.rng.random() < self.schema[k]:
            name, text = DISTORTION[k]
            self.distortions[name] = self.distortions.get(name, 0) + 1
            self.last_distortion = text

    def _recover(self, p) -> None:
        """Mood moves month to month; recovery is judged on its smoothed level (a 0.15 moving average), from the
        month after the blow, so a one-month dip is not counted as already over."""
        self.mood_ema = getattr(self, "mood_ema", p.s["mood"]) * 0.85 + 0.15 * p.s["mood"]
        for b in getattr(self, "blows", []):
            if not b[3]:
                b[2] += 1
                if (b[2] > 1 and self.mood_ema >= b[1] - 0.02) or b[2] >= 24:
                    b[3] = True

    @staticmethod
    def loss_paths(p) -> Dict[str, float]:
        """Detail pass: the course each of his deaths and break-ups actually took (family.Loss.path, Bonanno's three:
        resilient, recovering, prolonged). The mood-based resilience below counts every hard blow and reads near 90%
        resilient, because mood re-centres within months; losses are where Bonanno's trajectories were found."""
        paths = [l.path for l in getattr(p.family, "losses", []) if l.kind in ("death", "own_divorce", "breakup")]
        if not paths:
            return {}
        n = len(paths)
        return {k: round(paths.count(k) / n, 3) for k in ("resilient", "recovering", "prolonged")} | {"losses": n}

    def resilience(self) -> Dict[str, float]:
        """Bonanno's trajectories over his finished blows: shares resilient (<= 3 months), recovered (<= 12) and
        chronic (longer, or never back within two years)."""
        done = [b[2] for b in getattr(self, "blows", []) if b[3]]
        if not done:
            return {}
        n = len(done)
        return {"resilient": round(sum(m <= 3 for m in done) / n, 3),
                "recovered": round(sum(3 < m <= 12 for m in done) / n, 3),
                "chronic": round(sum(m > 12 for m in done) / n, 3), "blows": n}

    # ------------------------------------------------------------------ narrative identity
    def sequences(self, upto: float, gap: float = 5.0) -> Dict[str, int]:
        """Redemption (a strong bad scene, then a strong good one between half a year and `gap` years later) and
        contamination (good, then bad) in his own record. Scenes in the same half year are one stretch, not a turn."""
        ev = [e for e in self.salient if e[0] <= upto]
        red = con = 0
        for (a1, v1, _), (a2, v2, _) in zip(ev, ev[1:]):
            if 0.5 <= a2 - a1 <= gap:
                red += v1 < 0 < v2
                con += v1 > 0 > v2
        return {"redemption": red, "contamination": con}

    def story(self, age: int) -> dict:
        ev = [e for e in self.salient if e[0] <= age]
        high = sorted(ev, key=lambda e: -e[1])[:3]
        low = sorted(ev, key=lambda e: e[1])[:3]
        scenes = sorted(high + low)
        text = " ".join(f"At {int(a)}: {t}." for a, _, t in scenes)
        return {"text": text, "record": self.sequences(age)}

    # ------------------------------------------------------------------ self-concept clarity
    def clarity(self) -> float:
        return clarity_of([" ".join(me) for _, me in self.selves])


GOOD = r"\b(better|happy|proud|loved|grew|learned|healed|found|hope|grateful|strong|best|good)\b"
BAD = r"\b(lost|died|alone|failed|hurt|ruined|afraid|broke|worst|bad|sick|left|never the same)\b"


def story_score(text: str) -> Dict[str, int]:
    """Count redemption and contamination sequences in a told story: each sentence is good, bad or neither by its
    words, and a bad sentence followed by a good one is a redemption (good then bad: contamination)."""
    marks = []
    for sent in re.split(r"(?<=[.!?])\s+", text.lower()):
        g, b = len(re.findall(GOOD, sent)), len(re.findall(BAD, sent))
        if g != b:
            marks.append(1 if g > b else -1)
    red = sum(a < 0 < c for a, c in zip(marks, marks[1:]))
    con = sum(a > 0 > c for a, c in zip(marks, marks[1:]))
    return {"redemption": red, "contamination": con}


def clarity_of(answers: List[str]) -> float:
    """Mean word overlap (Jaccard) between consecutive answers to "who are you?": 1 is the same self every time."""
    sets = [set(re.findall(r"[a-z']+", a.lower())) for a in answers if a.strip()]
    pairs = [(a, b) for a, b in zip(sets, sets[1:]) if a or b]
    return sum(len(a & b) / len(a | b) for a, b in pairs) / len(pairs) if pairs else 0.0
