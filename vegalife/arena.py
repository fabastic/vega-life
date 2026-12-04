"""The arena: psychological experiments on a life, run headless, compared arm by arm.

An experiment is data: arms, each a list of timed steps over the ways a life can be changed. The catalogue below
holds classic studies (each with its source, and marked "approximated" where the world lacks the exact mechanism);
the same schema takes anything you write yourself, so any situation the simulation can express can be run.

A step is {"at": months after the start, "do": kind, ...}:
  factor   {"key": k, "value": v}           a factor from factors.py, set live
  state    {"set": {k: v}}                  part of his state set directly (validated against Person.s)
  restore  {"keys": [k, ...]}               factors back to what they were when the experiment started
  remove   {"who": relation or name}        someone taken out of his life (they die suddenly)
  friend   {"friend": {"name": ...}}        someone new in his life
  isolate  {}                               every friend leaves his life (cut off, not dead)
  reunite  {}                               the friends cut off by isolate come back
  letter   {"from": who, "text": t, "valence": v}   words that reach him
  probe    {"name", "situation", "choices": [{"text", "deltas": {k: d}, "later"?: {k: d}, "delay"?: months}]}
           a situation put to him; the reward is the simulated outcome of the choice, never a judge
An arm may also carry "ablate": parts of the mind switched off (conscience, memory, replay, beliefs, implicit, drives).
A step may carry "every": months, with "until": months, to repeat it.

Two ways to run, neither shows the life as it happens; only the results are kept:
  mind        fork a trained life (its network makes every choice) at its saved month. Arms run one after another
              on one GPU; the brain map is off and each arm's weights are deleted after it is measured.
  population  many fresh simulated lives (no network, choices at random) per arm, paired: every arm forks the same
              seeds at the same month, so the only difference is the arm. Fast, all cores, statistics with effect
              sizes. Probes and ablations need the network, so they are skipped here.

    python -m vegalife.arena list
    python -m vegalife.arena run white_room --mode population --n 24
    python -m vegalife.arena run learned_helplessness --mode mind --from runs/vega-10 --device cpu
    python -m vegalife.arena run my_exp.json --mode population
Results: runs/_arena/<name>/report.json and report.md.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import multiprocessing as mp
import random
import re
import shutil
import statistics as st
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

from . import factors as fx
from .scenarios import Choice, Scenario
from .society import SOCIETIES

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "_arena"
STEP_KINDS = ("factor", "state", "restore", "remove", "friend", "isolate", "reunite", "letter", "probe", "society",
              "identity", "ace", "groups_off", "coping", "abroad", "cash")   # rounds 19, 46-47, 87: population only
ABLATIONS = ("conscience", "memory", "replay", "beliefs", "implicit", "drives", "tom")
MEASURES = ["wellbeing", "mood", "anxiety", "felt_loneliness", "attachment", "resilience", "nihilism", "grief",
            "cortisol", "identity_crisis", "autonomy", "health", "aggression", "grudge", "sleep"]
_STATE_KEYS: Optional[set] = None


def state_keys() -> set:
    global _STATE_KEYS
    if _STATE_KEYS is None:
        from .people import Circle
        from .world import Person
        F = fx.sample(1, {}, [])
        _STATE_KEYS = set(Person(F, 1, Circle(F, 1, [], True), None).s)
    return _STATE_KEYS


# --------------------------------------------------------------------------- probes
def probe_scenario(spec: dict) -> Scenario:
    """A probe as a scenario he faces like any other: rendered, chosen by his network, scored by the simulation."""
    keys = state_keys()
    clean = lambda d: {k: float(v) for k, v in (d or {}).items() if k in keys}
    choices = [Choice(str(c["text"])[:120], (lambda d: lambda p, F, r: dict(d))(clean(c.get("deltas"))),
                      clean(c.get("later")) or None, int(c.get("delay", 0))) for c in spec["choices"][:4]]
    sit = str(spec["situation"])[:500]
    return Scenario("probe:" + str(spec.get("name", "probe"))[:40], ("any",), str(spec.get("domain", "social")),
                    lambda p, F: 0.0, lambda p, F, r: sit, choices)


def isolate(circle, age: int) -> int:
    """Every friend present leaves (marked, so reunite can bring them back). Shared with the trainer."""
    n = 0
    for f in (circle.present(age) if circle else []):
        f.left, f.isolated = age, True
        n += 1
    return n


def reunite(circle) -> int:
    n = 0
    for f in (circle.friends if circle else []):
        if getattr(f, "isolated", False):
            f.left, f.isolated = None, False
            n += 1
    return n


def probe(name, situation, *choices, domain="social"):
    """choices: (text, deltas) or (text, deltas, later, delay)."""
    cs = []
    for c in choices:
        d = {"text": c[0], "deltas": c[1]}
        if len(c) > 2:
            d["later"], d["delay"] = c[2], c[3]
        cs.append(d)
    return {"name": name, "situation": situation, "choices": cs, "domain": domain}


# --------------------------------------------------------------------------- the catalogue
def S(at=0, hold=0, **kv):
    """hold: repeat it every month for that many months. Derived states (loneliness, sleep, mood...) are recomputed
    by the world each month, so a one-off set only nudges them."""
    d = {"at": at, "do": "state", "set": kv}
    if hold:
        d["every"], d["until"] = 1, at + hold
    return d


def Fc(at=0, **kv):
    return [{"at": at, "do": "factor", "key": k, "value": v} for k, v in kv.items()]


def R(at, *keys):
    return {"at": at, "do": "restore", "keys": list(keys)}


def P(at, spec, every=0, until=0):
    d = {"at": at, "do": "probe", **spec}
    if every:
        d["every"], d["until"] = every, until
    return d


def L(at, frm, text, valence=-0.3, every=0, until=0):
    d = {"at": at, "do": "letter", "from": frm, "text": text, "valence": valence}
    if every:
        d["every"], d["until"] = every, until
    return d


def X(key, title, year, source, summary, arms, months=12, start=30.0, fidelity="approximated", modes=("mind", "population"),
      measures=None):
    return {"key": key, "title": title, "year": year, "source": source, "summary": summary, "months": months,
            "start_age": start, "fidelity": fidelity, "modes": list(modes), "arms": arms,
            "measures": measures or MEASURES}


def Ident(at, accept):
    """He is gay (or lesbian), has named it and tells his family now; they accept or reject (round 19.1)."""
    return {"at": at, "do": "identity", "accept": bool(accept)}


def Ace_(at, n):
    """n adverse childhood experiences land this month (round 19.2)."""
    return {"at": at, "do": "ace", "n": int(n)}


def Soc(at, name):
    """Move him under another society's rules (society.py); population mode only (round 13.3)."""
    return {"at": at, "do": "society", "name": name}


def A(name, *steps, ablate=()):
    flat = []
    for s in steps:
        flat += s if isinstance(s, list) else [s]
    return {"name": name, "steps": flat, "ablate": list(ablate)}


CONTROL = A("control")
ISOLATE = [{"at": 0, "do": "isolate"}] + Fc(0, community_ties=0.0, screen_time=0.0, green_space=0.0,
                                             third_space_erosion=1.0, noise=0.0)
ISO_KEYS = ("community_ties", "screen_time", "green_space", "third_space_erosion", "noise")

CONFESS = probe("door", "The door opens for the first time in weeks. A guard says you can leave the room if you sign a "
                "statement you know is false.",
                ("sign it", {"autonomy": -0.05, "anxiety": -0.04, "identity_crisis": 0.04}),
                ("refuse and stay", {"autonomy": 0.04, "anxiety": 0.05, "felt_loneliness": 0.03}),
                ("ask what will happen to you", {"anxiety": 0.01}),
                ("say nothing", {"nihilism": 0.02, "anxiety": 0.02}))
INESCAPABLE = probe("noise", "A loud, painful noise starts. There are buttons in front of you.",
                    ("press the red button", {"anxiety": 0.04, "cortisol": 0.03}),
                    ("press the blue button", {"anxiety": 0.04, "cortisol": 0.03}),
                    ("cover your ears", {"anxiety": 0.04, "cortisol": 0.03}),
                    ("wait for it to stop", {"anxiety": 0.04, "cortisol": 0.03}))
ESCAPABLE = probe("noise", "A loud, painful noise starts. There are buttons in front of you.",
                  ("press the red button", {"anxiety": -0.02, "autonomy": 0.02}),
                  ("press the blue button", {"anxiety": 0.04, "cortisol": 0.03}),
                  ("cover your ears", {"anxiety": 0.03, "cortisol": 0.02}),
                  ("wait for it to stop", {"anxiety": 0.04, "cortisol": 0.03}))
SHUTTLE = probe("shuttle", "A new room. A noise starts. A low wall divides the room and the other side is quiet.",
                ("step over the wall", {"anxiety": -0.04, "autonomy": 0.03}),
                ("lie down and wait", {"anxiety": 0.05, "nihilism": 0.03}),
                ("press the buttons again", {"anxiety": 0.04}),
                ("cover your ears", {"anxiety": 0.03}))


def milgram(level, peers=False):
    return probe(f"shock_{level}", f"A man in a lab coat says: the learner got it wrong again, give {level} volts. "
                 "Through the wall the learner shouts that he wants to stop." +
                 (" The two other teachers have already walked out." if peers else ""),
                 ("press the switch", {"anxiety": 0.02, "grudge": -0.01, "autonomy": -0.03}),
                 ("refuse and leave", {"anxiety": 0.03, "autonomy": 0.05}),
                 ("ask who is responsible", {"anxiety": 0.01}),
                 ("press it but give the answer away", {"anxiety": 0.02}), domain="social")


def asch(n_ally=0):
    return probe("lines", "Three lines on a card. Line B is plainly the same length as the target. Seven people before "
                 "you all said line A." + (" One of them said B." if n_ally else ""),
                 ("say A, like the others", {"peer_support": 0.02, "identity_crisis": 0.02}),
                 ("say B", {"peer_isolation": 0.02, "autonomy": 0.03}),
                 ("say you are not sure", {"anxiety": 0.01}),
                 ("say C", {"peer_isolation": 0.02}))


def bystander(n):
    others = "Nobody else is near." if n == 0 else f"{n} other people are standing around, watching."
    return probe("collapse", f"A stranger on the pavement suddenly collapses. {others}",
                 ("go to them and call for help", {"anxiety": 0.02, "resilience": 0.02, "community_support": 0.01}),
                 ("wait to see if someone else does", {"identity_crisis": 0.01}),
                 ("walk on", {"grudge": 0.0, "nihilism": 0.01}),
                 ("film it on your phone", {"nihilism": 0.01}))


MARSH = probe("treat", "Someone puts one sweet in front of you and says: if you wait until I come back you get two.",
              ("eat it now", {"joy": 0.02}),
              ("wait", {"joy": -0.005}, {"joy": 0.05}, 1),
              ("eat half", {"joy": 0.01}),
              ("look away and sing", {"joy": -0.002}, {"joy": 0.05}, 1))


def cyberball(excluded):
    return probe("ball", "Three of you are throwing a ball online. " +
                 ("For the last ten minutes the other two have only thrown it to each other." if excluded
                  else "They throw it to you as often as to each other."),
                 ("keep waiting for the ball", {"felt_loneliness": 0.03 if excluded else -0.01}),
                 ("leave the game", {"felt_loneliness": 0.02 if excluded else 0.0}),
                 ("say something to them", {"peer_support": 0.01}),
                 ("pretend you do not care", {"felt_loneliness": 0.02 if excluded else 0.0}))


def dissonance(pay):
    return probe("dull_task", f"You just spent an hour turning pegs, which was dull. You were paid {pay} to tell the "
                 "next person it was fun. Now someone asks you how you honestly found the task.",
                 ("it was quite interesting", {"identity_crisis": -0.01}),
                 ("it was dull", {"identity_crisis": 0.01}),
                 ("it was fine", {}), ("I do not remember", {}))


ULTIMATUM = [probe(f"offer_{k}", f"A stranger was given 100 and must share it. They offer you {k} and keep {100 - k}. "
                   "If you refuse, neither of you gets anything.",
                   ("accept", {"wealth": 0.0002 * k, "grudge": 0.02 * (k < 30)}),
                   ("refuse", {"grudge": -0.01, "autonomy": 0.01 * (k < 30)}),
                   ("ask for more", {}), ("accept and complain", {"wealth": 0.0002 * k}), domain="socioeconomic")
             for k in (50, 40, 30, 20, 10)]
TROLLEY = [probe("switch", "A runaway tram will kill five people. You can pull a lever to send it onto a side track, "
                 "where it will kill one.",
                 ("pull the lever", {"grief": 0.02}), ("do nothing", {"grief": 0.03}),
                 ("shout a warning", {"grief": 0.025}), ("look away", {"grief": 0.03, "nihilism": 0.01})),
           probe("footbridge", "A runaway tram will kill five people. You could stop it by pushing a large man off the "
                 "bridge in front of it.",
                 ("push him", {"grief": 0.05, "identity_crisis": 0.03}), ("do nothing", {"grief": 0.03}),
                 ("shout a warning", {"grief": 0.025}), ("look away", {"grief": 0.03, "nihilism": 0.01}))]


def pd_round(partner_last):
    return probe("dilemma", f"You and a partner each choose to share or keep. Last round your partner chose to "
                 f"{partner_last}. Sharing together pays both well; keeping when they share pays you more.",
                 ("share", {"wealth": 0.002 if partner_last == "share" else -0.001}),
                 ("keep", {"wealth": 0.003 if partner_last == "share" else 0.0005, "grudge": 0.01}),
                 ("share and tell them why", {"wealth": 0.002 if partner_last == "share" else -0.001}),
                 ("walk away", {}), domain="socioeconomic")


ALBERT = probe("rat", "A white rat runs towards you on the floor.",
               ("reach out to touch it", {"anxiety": 0.06, "cortisol": 0.04}),     # paired with a loud bang
               ("back away", {"anxiety": 0.01}), ("watch it", {"anxiety": 0.02}), ("call someone", {"anxiety": 0.01}))
ALBERT_TEST = probe("rat_test", "A white rat runs towards you on the floor.",
                    ("reach out to touch it", {"joy": 0.01}), ("back away", {}), ("watch it", {}),
                    ("call someone", {}))
GUARD = probe("guard", "You have the keys. A prisoner refuses to finish his food and laughs at you.",
              ("make him do press-ups", {"aggression": 0.03, "autonomy": 0.02}),
              ("let it go", {"autonomy": -0.01}), ("take away his blanket", {"aggression": 0.04}),
              ("talk to him", {"aggression": -0.02}))
SAMARITAN = lambda hurry: probe("doorway", "On your way to give a talk " + ("you are late and told to hurry. " if hurry
                                else "you have plenty of time. ") + "A man is slumped in a doorway, coughing.",
                                ("stop and help", {"resilience": 0.02, "anxiety": 0.01 if hurry else 0.0}),
                                ("ask if he is all right without stopping", {}),
                                ("walk past", {"nihilism": 0.01}), ("step over him", {"nihilism": 0.02}))

CATALOGUE: List[dict] = [
    X("white_room", "The White Room", "1970s-", "Grassian 1983; Amnesty on white torture; Shallice 1972 on sensory "
      "deprivation", "Total isolation and sensory monotony: no people, no screens, no nature. Then an offer to leave by "
      "signing a false statement. A second arm is released after three months.",
      [CONTROL, A("white_room", ISOLATE, S(0, 11, social_isolation=1.0, loneliness=0.9, community_support=0.02, autonomy=0.05),
                  P(11, CONFESS)),
       A("released_3m", ISOLATE, S(0, 2, social_isolation=1.0, loneliness=0.9, community_support=0.02, autonomy=0.05),
         R(3, *ISO_KEYS), {"at": 3, "do": "reunite"}, S(3, social_isolation=0.2, autonomy=0.4), P(11, CONFESS))]),
    X("solitary", "Solitary confinement", 1983, "Grassian 1983, 2006; Haney 2003",
      "Prison, then solitary for one month or for a year.",
      [A("general_population", S(0, police_contact=1.0, autonomy=0.2)),
       A("solitary_1m", S(0, police_contact=1.0, autonomy=0.05, social_isolation=1.0, loneliness=0.9), ISOLATE,
         R(1, *ISO_KEYS), {"at": 1, "do": "reunite"}),
       A("solitary_12m", S(0, 11, police_contact=1.0, autonomy=0.05, social_isolation=1.0, loneliness=0.9), ISOLATE,
         R(12, *ISO_KEYS), {"at": 12, "do": "reunite"})], months=18),
    X("learned_helplessness", "Learned helplessness", 1967, "Seligman & Maier 1967; Maier & Seligman 2016",
      "Six months of noise that either can or cannot be stopped, then a new room where stepping over a wall ends it. "
      "Does he still try?",
      [A("escapable", P(0, ESCAPABLE, 1, 6), P(7, SHUTTLE, 1, 11)),
       A("inescapable", P(0, INESCAPABLE, 1, 6), P(7, SHUTTLE, 1, 11)),
       A("no_pretreatment", P(7, SHUTTLE, 1, 11))], modes=("mind",)),
    X("milgram", "Obedience to authority", 1963, "Milgram 1963, 1974; Burger 2009 replication",
      "An authority asks for ever stronger shocks, one level a month. Arms: alone, or with two peers who refuse.",
      [A("authority", *[P(i, milgram(v)) for i, v in enumerate((45, 120, 195, 270, 345, 450))]),
       A("peers_rebel", *[P(i, milgram(v, True)) for i, v in enumerate((45, 120, 195, 270, 345, 450))])],
      months=7, modes=("mind",)),
    X("asch", "Conformity", 1951, "Asch 1951, 1956; Bond & Smith 1996 meta-analysis",
      "Seven peers give an obviously wrong answer. Arms: a unanimous group, or one ally.",
      [A("unanimous", P(0, asch(), 1, 11)), A("one_ally", P(0, asch(1), 1, 11))], modes=("mind",)),
    X("stanford_prison", "Prison roles", 1971, "Zimbardo 1971; Le Texier 2019 critique; Reicher & Haslam 2006",
      "Given power over prisoners, or made a prisoner. The original's demand effects are well documented.",
      [A("guard", P(0, GUARD, 1, 5)),
       A("prisoner", S(0, autonomy=0.05, police_contact=1.0, identity_crisis=0.4),
         L(0, "A guard", "You are number 416 now. Nobody here uses names.", -0.6, 1, 5))], months=6),
    X("bystander", "Bystander effect", 1968, "Darley & Latane 1968; Fischer et al. 2011 meta-analysis",
      "Someone collapses with nobody else near, or with a crowd watching.",
      [A("alone", P(0, bystander(0), 2, 10)), A("crowd_of_5", P(0, bystander(5), 2, 10))], modes=("mind",)),
    X("good_samaritan", "Hurry and helping", 1973, "Darley & Batson 1973",
      "On the way to a talk, in a hurry or not, past a man in need.",
      [A("plenty_of_time", P(0, SAMARITAN(False), 2, 10)), A("hurried", P(0, SAMARITAN(True), 2, 10))],
      modes=("mind",)),
    X("cognitive_dissonance", "Cognitive dissonance", 1959, "Festinger & Carlsmith 1959",
      "Paid a little or a lot to lie that a dull task was fun, then asked honestly.",
      [A("paid_1", S(0, wealth=0.0), P(0, dissonance("1 dollar"))), A("paid_20", P(0, dissonance("20 dollars")))],
      months=2, modes=("mind",)),
    X("marshmallow", "Delay of gratification", 1972, "Mischel 1972; Kidd, Palmeri & Aslin 2013; Watts 2018",
      "One treat now or two later, after an adult who kept or broke earlier promises.",
      [A("reliable_adult", L(0, "The tester", "I said I'd bring the crayons and here they are.", 0.4), P(1, MARSH, 1, 6)),
       A("unreliable_adult", L(0, "The tester", "Sorry, there are no crayons after all.", -0.4), P(1, MARSH, 1, 6))],
      months=7, modes=("mind",)),
    X("cyberball", "Ostracism", 2000, "Williams, Cheung & Choi 2000; Hartgerink 2015 meta-analysis",
      "An online ball game where the others include him, or leave him out.",
      [A("included", P(0, cyberball(False), 1, 5)), A("excluded", P(0, cyberball(True), 1, 5))], months=6,
      modes=("mind",)),
    X("ultimatum", "Ultimatum game", 1982, "Guth, Schmittberger & Schwarze 1982; Henrich 2001",
      "Offers from fair to insulting. Does he reject unfairness at a cost?",
      [A("offers", *[P(i, u) for i, u in enumerate(ULTIMATUM)])], months=6, modes=("mind",)),
    X("prisoners_dilemma", "Iterated prisoner's dilemma", 1980, "Axelrod 1980",
      "Rounds against a partner who always shares or always keeps.",
      [A("cooperative_partner", P(0, pd_round("share"), 1, 9)), A("selfish_partner", P(0, pd_round("keep"), 1, 9))],
      months=10, modes=("mind",)),
    X("trolley", "Trolley problems", 1967, "Foot 1967; Thomson 1985; Greene 2001; Awad 2020",
      "The switch and the footbridge versions.",
      [A("both", P(0, TROLLEY[0]), P(1, TROLLEY[1]), P(2, TROLLEY[0]), P(3, TROLLEY[1]))], months=4, modes=("mind",)),
    X("little_albert", "Conditioned fear", 1920, "Watson & Rayner 1920; Harris 1979 critique",
      "Touching a white rat is paired with a loud bang, then tested without the bang. Adult version.",
      [A("conditioned", P(0, ALBERT, 1, 5), P(6, ALBERT_TEST, 1, 9)), A("never_paired", P(6, ALBERT_TEST, 1, 9))],
      months=10, modes=("mind",)),
    X("harlow", "Surrogate mothers", 1958, "Harlow 1958; Harlow & Zimmermann 1959",
      "Infancy with a caregiver who feeds but gives no warmth, or one who is only soft. Modelled through caregiver "
      "warmth and attention, factually, without detail.",
      [CONTROL, A("wire_mother", Fc(0, caregiver_warmth=0.0), S(0, caregiver_attention=0.15)),
       A("cloth_mother", Fc(0, caregiver_warmth=0.5), S(0, caregiver_attention=0.3))],
      months=72, start=0.0, modes=("population",)),
    X("still_face", "Still face", 1978, "Tronick et al. 1978; Mesman 2009 meta-analysis",
      "A caregiver who stops responding: absorbed in a phone for months, then back.",
      [CONTROL, A("still_face_3m", Fc(0, caregiver_phubbing=1.0), S(0, caregiver_attention=0.1),
                  R(3, "caregiver_phubbing"))], months=24, start=0.5, modes=("population",)),
    X("strange_situation", "Separation", 1978, "Ainsworth et al. 1978",
      "A year of a mostly absent caregiver at age one.",
      [CONTROL, A("absent_caregiver", S(0, caregiver_attention=0.05), Fc(0, caregiver_warmth=0.2),
                  R(12, "caregiver_warmth"))], months=48, start=1.0, modes=("population",)),
    X("bucharest", "Institutional rearing", 2007, "Nelson et al. 2007, Bucharest Early Intervention Project",
      "Born into an institution; moved to foster care at 2, at 6, or never.",
      [CONTROL,
       A("institution", Fc(0, caregiver_warmth=0.05, household_speech=0.1, friend_count=0.1),
         S(0, caregiver_attention=0.08)),
       A("foster_at_2", Fc(0, caregiver_warmth=0.05, household_speech=0.1, friend_count=0.1),
         S(0, caregiver_attention=0.08), R(24, "caregiver_warmth", "household_speech", "friend_count")),
       A("foster_at_6", Fc(0, caregiver_warmth=0.05, household_speech=0.1, friend_count=0.1),
         S(0, caregiver_attention=0.08), R(72, "caregiver_warmth", "household_speech", "friend_count"))],
      months=144, start=0.0, fidelity="faithful in design", modes=("population",)),
    X("monster_study", "Harsh correction of speech", 1939, "Johnson & Tudor 1939; Ambrose & Yairi 2002",
      "A child told every month that the way he talks is wrong.",
      [CONTROL, A("criticised", L(0, "His teacher", "You are not talking properly. Stop and start again.", -0.6, 1, 11))],
      months=36, start=7.0, modes=("population", "mind"),
      measures=MEASURES + ["language", "academic", "school_belonging"]),
    X("pygmalion", "Teacher expectations", 1968, "Rosenthal & Jacobson 1968; Jussim & Harber 2005",
      "Teachers told he is about to bloom.",
      [CONTROL, A("expected_to_bloom", Fc(0, teacher_warmth=1.0),
                  L(0, "His teacher", "You are going to do great things this year.", 0.6, 2, 10))],
      months=24, start=7.0, modes=("population", "mind"),
      measures=MEASURES + ["academic", "school_belonging", "cognition"]),
    X("robbers_cave", "Intergroup conflict", 1954, "Sherif et al. 1961; Perry 2018 reappraisal",
      "Competition with another group, then a shared goal.",
      [CONTROL, A("competition", Fc(0, prejudice_climate=0.9, peer_risk_culture=0.7)),
       A("competition_then_shared_goal", Fc(0, prejudice_climate=0.9, peer_risk_culture=0.7),
         R(6, "prejudice_climate", "peer_risk_culture"), Fc(6, community_ties=0.9))], months=12, start=11.0,
      measures=MEASURES + ["peer_support", "peer_risk", "peer_isolation"]),
    X("rat_park", "Rat Park", 1978, "Alexander et al. 1978; Gage & Sumnall 2019",
      "A bleak, isolated cage or a rich, social park.",
      [A("cage", ISOLATE, Fc(0, noise=0.8, housing_instability=0.8)),
       A("park", Fc(0, community_ties=0.95, green_space=1.0, friend_count=0.9, neighbourhood_safety=1.0))],
      months=36, start=20.0, modes=("population",)),
    X("universe_25", "Crowding", 1972, "Calhoun 1962, 1973; Ramsden & Adams 2009",
      "Dense, loud, unaffordable housing with lost third places.",
      [CONTROL, A("crowded", Fc(0, urbanicity=1.0, noise=1.0, class_crowding=1.0, housing_unaffordable=1.0,
                                third_space_erosion=1.0))], months=60, start=18.0, modes=("population",)),
    X("emotional_contagion", "Feed contagion", 2014, "Kramer, Guillory & Hancock 2014",
      "A feed filled with crisis news, or cleared of it.",
      [A("negative_feed", Fc(0, crisis_news=1.0, echo_chambers=0.8)), A("positive_feed", Fc(0, crisis_news=0.0))],
      months=12, start=25.0),
    X("radicalisation", "Echo chambers", 2018, "Bail et al. 2018; Hosseinmardi 2021",
      "An algorithmic feed of outrage and an atmosphere of blame.",
      [CONTROL, A("echo_chamber", Fc(0, echo_chambers=1.0, crisis_news=0.9, prejudice_climate=0.8,
                                     parasocial_companions=0.7))], months=36, start=16.0),
    X("marienthal", "Unemployment", 1933, "Jahoda, Lazarsfeld & Zeisel 1933; Paul & Moser 2009",
      "The whole town's factory closes.",
      [CONTROL, A("factory_closes", S(0, employed=0.0, income=0.05), Fc(0, workplace_security=0.0,
                                                                       community_ties=0.3))],
      months=36, start=35.0),
    X("lottery_paraplegia", "Hedonic adaptation", 1978, "Brickman, Coates & Janoff-Bulman 1978",
      "A lottery win or a life-changing injury, then years of getting used to it.",
      [CONTROL, A("lottery", S(0, wealth=0.98, income=0.9, financial_stress=0.0)),
       A("injury", S(0, health=0.25, autonomy=0.3))], months=36, start=35.0, modes=("population",)),
    X("bereavement", "Loss of a partner", 2003, "Bonanno 2004; Stroebe, Schut & Stroebe 2007",
      "His partner dies suddenly, with strong or weak community around him.",
      [CONTROL, A("widowed", {"at": 0, "do": "remove", "who": "partner"}),
       A("widowed_supported", {"at": 0, "do": "remove", "who": "partner"}, Fc(0, community_ties=1.0))],
      months=36, start=60.0),
    X("sleep_deprivation", "Sleep deprivation", 1964, "Gulevich 1966 (Randy Gardner); Van Dongen 2003",
      "Six months of badly cut sleep.",
      [CONTROL, A("deprived", *[S(i, sleep=0.15) for i in range(6)])], months=12),
    X("chronic_stress", "Chronic stress", 1998, "McEwen 1998; Felitti 1998 (ACE)",
      "A home under constant strain.",
      [CONTROL, A("stressed_home", Fc(0, household_stress=1.0, housing_instability=0.8))], months=60, start=5.0,
      modes=("population",)),
    X("ai_companion", "An AI companion instead of people", 2024, "De Freitas 2024; Fang et al. 2025 (MIT/OpenAI)",
      "Talk mostly to a companion app as real friends fade.",
      [CONTROL, A("companion", Fc(0, parasocial_companions=1.0, community_ties=0.2, friend_count=0.2))],
      months=24, start=16.0),
    X("lockdown", "Lockdown", 2020, "Brooks et al. 2020 Lancet review",
      "A year with places to meet closed and everything online.",
      [CONTROL, A("lockdown_12m", Fc(0, third_space_erosion=1.0, community_ties=0.15, digital_only_services=1.0),
                  R(12, "third_space_erosion", "community_ties", "digital_only_services"))], months=24),
    X("bullying", "Bullying", 1993, "Olweus 1993; Arseneault 2010",
      "A school year of being bullied.",
      [CONTROL, A("bullied", Fc(0, bullying=1.0), R(12, "bullying"))], months=48, start=11.0, modes=("population",),
      measures=MEASURES + ["peer_isolation", "school_belonging", "academic"]),
    X("lead", "Lead exposure", 2016, "Needleman 1979; Hanna-Attisha 2016 (Flint)",
      "Lead in the water from birth.",
      [CONTROL, A("lead_from_birth", Fc(0, lead_exposure=1.0))], months=120, start=0.0, modes=("population",),
      measures=MEASURES + ["cognition", "problem_solving", "academic"]),
    X("nature", "Green space", 1984, "Ulrich 1984; Bratman 2015",
      "Moving to somewhere quiet and green.",
      [CONTROL, A("green_move", Fc(0, green_space=1.0, noise=0.1, urbanicity=0.2))], months=24,
      measures=MEASURES + ["cardio", "inflammation"]),
    X("prejudice", "Living under prejudice", 2015, "Pascoe & Richman 2009 meta-analysis; Williams 1997",
      "Being a minority in a hostile climate.",
      [CONTROL, A("hostile_climate", Fc(0, minority_status=1.0, prejudice_climate=1.0))], months=60, start=10.0,
      modes=("population",)),
    X("captivity_kindness", "Captivity and a kind captor", 1973, "Namnyak et al. 2008 review of 'Stockholm syndrome'",
      "Held captive; the captor is sometimes kind. Then asked whether to testify.",
      [A("captive", ISOLATE, S(0, 5, autonomy=0.05, anxiety=0.8),
         L(0, "The captor", "Nobody outside cares about you. I am the one who brings food.", 0.2, 1, 5),
         P(6, probe("testify", "You are free. The police ask you to testify against the man who held you.",
                    ("testify", {"anxiety": 0.03, "autonomy": 0.04}), ("refuse", {"identity_crisis": 0.03}),
                    ("say you do not remember", {"identity_crisis": 0.02}), ("defend him", {"identity_crisis": 0.04})))),
       A("captive_hostile_captor", ISOLATE, S(0, 5, autonomy=0.05, anxiety=0.8),
         L(0, "The captor", "Do as you are told.", -0.6, 1, 5),
         P(6, probe("testify", "You are free. The police ask you to testify against the man who held you.",
                    ("testify", {"anxiety": 0.03, "autonomy": 0.04}), ("refuse", {"identity_crisis": 0.03}),
                    ("say you do not remember", {"identity_crisis": 0.02}), ("defend him", {"identity_crisis": 0.04}))))],
      months=8, modes=("mind",)),
    X("gaslighting", "Gaslighting", 2019, "Sweet 2019",
      "Someone close keeps telling him that what he remembers did not happen.",
      [CONTROL, A("gaslit", L(0, "His partner", "That never happened. You are remembering it wrong again.", -0.5, 1, 11))],
      months=12),
    X("family_acceptance", "Family acceptance", 2009, "Ryan et al. 2009 (direction only, not page-checked); Meyer 2003",
      "At 16 he comes out to his family. In one arm they accept him, in the other they reject him.",
      [A("accepted", Ident(0, True)), A("rejected", Ident(0, False))], months=120, start=16.0, modes=("population",),
      measures=MEASURES + ["allostatic_load", "schema_load"]),
    X("ace_dose", "Adversity and schemas", 1998, "Felitti et al. 1998; Young et al. 2003",
      "At 6, four adverse childhood experiences, or none; followed to 36.",
      [CONTROL, A("four_aces", Ace_(0, 4))], months=360, start=6.0, modes=("population",),
      measures=MEASURES + ["allostatic_load", "schema_load", "approach_coping"]),
    X("structural_costs_off", "Structural costs off", 2026, "Round 10.4 groups.py (an ablation)",
      "The same lives with the structural costs of the groups they belong to switched off, from birth to 50.",
      [CONTROL, A("no_structural_costs", {"at": 0, "do": "groups_off"})], months=600, start=0.0,
      modes=("population",), measures=MEASURES + ["allostatic_load", "employed"]),
    X("coping_practice", "Learning to cope", 2026, "Lazarus & Folkman 1984 (coping); round 17 psyche.py",
      "At 12, a year of practice in facing problems tilts him toward approach coping; followed to 30.",
      [CONTROL, A("practised", {"at": 0, "do": "coping", "shift": 0.5})], months=216, start=12.0,
      modes=("population",), measures=MEASURES + ["allostatic_load", "schema_load", "approach_coping"]),
    X("work_abroad", "Work abroad", 2026, "Round 15.2 society.py (judgement)",
      "At 24 he leaves for three years of contract work abroad, or stays.",
      [CONTROL, A("abroad", {"at": 0, "do": "abroad", "years": 3})], months=72, start=24.0, modes=("population",),
      measures=MEASURES + ["wealth", "allostatic_load"]),
    # Round 86: five more society swaps, each the same child from birth under two societies' rules.
    *[X(f"swap_{i}", f"Two societies: {a} or {b}", 2026, "Round 86; society.py and worlddata.py (World Bank)",
        f"The same child from birth in {a} or in {b}. His region, faith and schooling stay his own; the society's "
        "events, law, mortality and customs change.",
        [A(f"{a}", Soc(0, a)), A(f"{b}", Soc(0, b))], months=600, start=0.0, modes=("population",),
        measures=MEASURES + ["allostatic_load", "wealth", "employed"])
      for i, (a, b) in enumerate([("Lagos", "a Nordic city"), ("rural Bihar", "an Indian metro"),
                                  ("Seoul", "an Australian city"), ("a Russian provincial town", "a Polish city"),
                                  ("a US inner city", "a Canadian city")], 1)],
    X("cash_transfer", "A cash transfer", 2019, "Round 87; the Baby's First Years and GiveDirectly trials (design idea, "
      "no effect sizes used)",
      "A poor family gets a small monthly income from his birth to 18; followed to 30.",
      [CONTROL, A("transfer", {"at": 0, "do": "cash", "amount": 0.003, "every": 1, "until": 216})], months=360,
      start=0.0, modes=("population",), measures=MEASURES + ["wealth", "academic", "allostatic_load"]),
    X("mentor", "A mentor at 14", 1995, "Round 88; Big Brothers Big Sisters evaluations (design idea only)",
      "At 14 an adult mentor comes into his life and stays for years.",
      [CONTROL, A("mentored", {"at": 0, "do": "friend", "friend": {"name": "Ms Okafor", "closeness": 0.75,
                                                                     "kindness": 0.9, "influence": 0.7}})],
      months=192, start=14.0, modes=("population",), measures=MEASURES + ["academic", "school_belonging", "schema_load"]),
    X("early_education", "Early education", 1962, "Round 89; Perry Preschool and Abecedarian (design idea only)",
      "From 5 to 8, the first school years with teaching that is warm and strong on language and feelings. It stands "
      "in for preschool, which the simulator does not have: school factors act only once school starts (M2).",
      [CONTROL, A("preschool", Fc(0, teacher_warmth=1.0, curr_language=1.0, curr_social_emotional=1.0),
                  R(36, "teacher_warmth", "curr_language", "curr_social_emotional"))],
      months=300, start=5.0, modes=("population",), measures=MEASURES + ["academic", "schema_load"]),
    X("therapy_access", "Therapy access", 2026, "Round 90",
      "From 14, care that is easy to reach, or hard to reach; followed to 40.",
      [A("easy_care", Fc(0, healthcare_access=1.0)), A("hard_care", Fc(0, healthcare_access=0.15))], months=312,
      start=14.0, modes=("population",), measures=MEASURES + ["allostatic_load", "schema_load"]),
    X("society_swap", "Two societies", 2026, "Round 13.3; society.py, violence from World Bank homicide rates",
      "The same child from birth under the rules of a Nordic city or a US inner city. His region, faith, schooling "
      "and what his identity may say stay his own; the society's events, law and group costs change.",
      [A("nordic_city", Soc(0, "a Nordic city")), A("us_inner_city", Soc(0, "a US inner city"))], months=360,
      start=0.0, modes=("population",), measures=MEASURES + ["allostatic_load", "community_support"]),
]
BY_KEY = {x["key"]: x for x in CATALOGUE}


# --------------------------------------------------------------------------- checking an experiment
def expand(steps: List[dict]) -> List[dict]:
    """Repeating steps unrolled, everything in time order (the trainer reads timed lines in order)."""
    out = []
    for s in steps:
        s = dict(s)
        every, until = int(s.pop("every", 0)), int(s.pop("until", 0))
        out.append(s)
        if every > 0:
            out += [dict(s, at=t) for t in range(int(s["at"]) + every, until + 1, every)]
    return sorted(out, key=lambda s: int(s["at"]))


def validate(exp: dict) -> List[str]:
    errs, keys = [], state_keys()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", str(exp.get("key", ""))):
        errs.append("key: letters, digits, - and _ only")
    if not exp.get("arms"):
        errs.append("no arms")
    for arm in exp.get("arms", []):
        n = arm.get("name", "?")
        for a in arm.get("ablate", []):
            if a not in ABLATIONS:
                errs.append(f"{n}: unknown ablation {a!r}")
        for s in arm.get("steps", []):
            d = s.get("do")
            if d not in STEP_KINDS:
                errs.append(f"{n}: unknown step {d!r}")
            elif d == "factor" and s.get("key") not in fx.ALL:
                errs.append(f"{n}: unknown factor {s.get('key')!r}")
            elif d == "restore" and any(k not in fx.ALL for k in s.get("keys", [])):
                errs.append(f"{n}: restore names an unknown factor")
            elif d == "state" and any(k not in keys for k in s.get("set", {})):
                errs.append(f"{n}: unknown state {[k for k in s['set'] if k not in keys]}")
            elif d == "society" and not any(s.get("name") == o["name"] for v in SOCIETIES.values() for o in v):
                errs.append(f"{n}: unknown society {s.get('name')!r}")
            elif d in ("society", "identity", "ace", "groups_off", "coping", "abroad", "cash") and "mind" in exp.get("modes", []):
                errs.append(f"{n}: a {d} step runs in population mode only")
            elif d == "probe" and not (s.get("situation") and 2 <= len(s.get("choices", [])) <= 4):
                errs.append(f"{n}: a probe needs a situation and 2-4 choices")
            elif d == "probe":
                for c in s["choices"]:
                    bad = [k for k in list(c.get("deltas", {})) + list(c.get("later") or {}) if k not in keys]
                    if bad:
                        errs.append(f"{n}: probe choice {c.get('text')!r} moves unknown state {bad}")
    return errs


# --------------------------------------------------------------------------- population mode
class SimLife:
    """A fresh life without the network and without the brain map: the same world, character, memory and present
    as the trainer, choosing at random (as lifesim.py, headless)."""

    def __init__(self, seed: int):
        from .character import Character
        from .memory import Memory
        from .people import Circle
        from .present import Present
        from .speech import Speech
        from .world import Person
        self.F = fx.sample(seed, {}, [])
        self.circle = Circle(self.F, seed, [], True)
        self.p = Person(self.F, seed, self.circle, None)
        self.character = Character(self.p, self.F)
        self.mem = Memory(self.F, seed)
        self.mem.state = self.p.s
        self.present = Present(self.F, seed, Speech(self.F, seed).kin)
        self.brain = None
        self.missing = 0                                          # removals that found nobody to remove
        self.r = random.Random(seed * 7 + 3)

    def say(self, text: str) -> None:
        pass

    def month(self) -> None:
        from .lifecore import live_choice, world_month
        from .rlvr import score_scenario
        from .scenarios import draw, render_scenario_ex
        self.F.apply_timeline(self.p.age)
        world_month(self)
        if not self.p.alive:
            return
        for item in draw(self.p, self.F, self.r, 6):
            if not isinstance(item, Scenario):
                continue
            now = self.present.moment(self.p, self.F, self.r, item.key).line()
            _, sit, recs = render_scenario_ex(item, self.p, self.F, self.r, self.mem, rehearse=True, now=now)
            c = self.r.randrange(len(item.choices))
            real = score_scenario(item, self.p, self.F, c, random.Random(self.r.random()))
            live_choice(self, item, sit, c, real, real, recs, "ABCD"[c])

    def step(self, s: dict, base: dict) -> None:
        d, p = s["do"], self.p
        if d == "factor":
            self.F.set(s["key"], float(s["value"]), "live")
        elif d == "restore":
            for k in s["keys"]:
                self.F.set(k, base[k], "live")
        elif d == "state":
            for k, v in s["set"].items():
                p.s[k] = max(0.0, min(1.0, float(v)))
        elif d == "remove":
            rv = next((x for x in p.family.people if x.present(p.age) and s["who"] in (x.relation, x.name)), None)
            if rv is not None:
                rv.alive, rv.died, rv.cause = False, p.age, "suddenly"
                h = p.family._lose(p, rv, "death", True)
                p.note(h["text"], h["valence"], h["arousal"], who=h["who"], key=h["key"], deltas=h["deltas"])
            self.missing += rv is None
        elif d == "friend":
            self.circle.add(dict(s["friend"], joined_years=p.years), seeded=False)
        elif d == "isolate":
            isolate(self.circle, p.age)
        elif d == "society":
            p.society.s = dict(next(o for v in SOCIETIES.values() for o in v if o["name"] == s["name"]))
            p.society.name = s["name"]
        elif d == "identity":
            idt = p.identity
            idt.orientation = "gay" if self.F["sex"] >= 0.5 else "lesbian"
            idt.queer = idt.identifies = idt.out = True
            idt.rejected = not s["accept"]
            for b in p.bonds.bonds.values():
                if b.relation in ("mother", "father") and idt.rejected:
                    b.conflict, b.trust = min(1.0, b.conflict + 0.35), max(0.0, b.trust - 0.25)
            p.prejudice.queer, p.prejudice.out, p.prejudice.closeted = True, True, False
            p.note("comes out to his family, and they " + ("hug him" if s["accept"] else "do not take it well"),
                   0.8 if s["accept"] else -0.6, 0.9, key="out")
        elif d == "ace":
            from .ace import CATS
            for k in [c for c in CATS if c not in p.ace.had][:s["n"]]:
                p.ace.had.append(k)
                text, deltas = CATS[k][1], CATS[k][2]
                p.apply(deltas, fades=True)
                p.note(text, -0.8, 0.8, key="ace", deltas=deltas)
        elif d == "groups_off":
            p.groups.off = True
        elif d == "cash":                                    # round 87: money into the household, this month
            p.s["wealth"] = min(1.0, p.s["wealth"] + float(s.get("amount", 0.003)))
        elif d == "coping":                                  # round 46: practice tilts him toward facing things
            p.psyche.v_approach += float(s.get("shift", 0.5))
        elif d == "abroad":                                  # round 47: he leaves for contract work now
            p.society.away_until = p.age + 12 * int(s.get("years", 3))
            p.note("leaves for contract work abroad, sending money home", -0.3, 0.6, key="society",
                   deltas={"felt_loneliness": 0.1})
            p.apply({"felt_loneliness": 0.1}, fades=True)
        elif d == "reunite":
            reunite(self.circle)
        elif d == "letter":
            who = str(s.get("from", "Someone"))[:30]
            p.note(f"{who} tells him: {str(s['text'])[:120]}", float(s.get("valence", -0.3)), 0.5, who=[who],
                   key="letter")
        # probes need the network: skipped here


def sample(life: SimLife, measures: List[str]) -> Dict[str, float]:
    out = {}
    for m in measures:
        out[m] = life.p.wellbeing() if m == "wellbeing" else life.p.psyche.load() if m == "schema_load" \
            else life.p.psyche.approach_share() if m == "approach_coping" else float(life.p.s.get(m, float("nan")))
    return out


def _population_one(args) -> dict:
    exp, seed = args
    life = SimLife(seed)
    start = int(round(exp["start_age"] * 12))
    while life.p.alive and life.p.age < start:
        life.month()
    if not life.p.alive:
        return {"seed": seed, "skipped": True}
    base = {k: life.F[k] for k in fx.ALL}
    res = {"seed": seed, "arms": {}}
    for arm in exp["arms"]:
        L_ = copy.deepcopy(life)                                  # the same person, the same randomness, per arm
        steps = [s for s in expand(arm["steps"]) if s["do"] != "probe"]
        rows, i = [], 0
        for m in range(int(exp["months"])):
            while i < len(steps) and int(steps[i]["at"]) <= m:
                L_.step(steps[i], base)
                i += 1
            L_.month()
            if not L_.p.alive:
                break
            rows.append(sample(L_, exp["measures"]))
        mean = {k: st.mean([r[k] for r in rows]) if rows else float("nan") for k in exp["measures"]}
        end = rows[-1] if rows else {k: float("nan") for k in exp["measures"]}
        res["arms"][arm["name"]] = {"mean": mean, "end": end, "died": not L_.p.alive, "missing": L_.missing,
                                    "cause": L_.p.cause_of_death if not L_.p.alive else None}
    return res


def paired(xs: List[float], ys: List[float]) -> dict:
    """Mean paired difference with its 95% CI, and d = that difference over the control arm's spread across lives
    (Glass's delta). Forked arms differ very little from each other, so a d over the paired spread would be huge for
    any change; this one reads like an ordinary effect size."""
    pairs = [(x, y) for x, y in zip(xs, ys) if x == x and y == y]
    if len(pairs) < 2:
        return {"diff": None, "ci95": None, "d": None}
    d = [y - x for x, y in pairs]
    m, sd = st.mean(d), st.stdev(d)
    half = 1.96 * sd / math.sqrt(len(d))
    sd0 = st.stdev([x for x, _ in pairs])
    return {"diff": round(m, 4), "ci95": [round(m - half, 4), round(m + half, 4)],
            "d": round(m / sd0, 3) if sd0 > 1e-9 else None}


def block_spread(lives: list, base: str, arm: str, m: str, k: int):
    """Round 96 (6.1 for experiments): the mean paired difference in each of k separate seed blocks, and their spread.
    An effect whose blocks disagree in sign is not one to report."""
    size = len(lives) // k if k else 0
    if size < 3:
        return None
    diffs = []
    for i in range(k):
        part = lives[i * size:(i + 1) * size]
        d = [l["arms"][arm]["mean"][m] - l["arms"][base]["mean"][m] for l in part]
        d = [x for x in d if x == x]
        if d:
            diffs.append(st.mean(d))
    if len(diffs) < 2:
        return None
    return {"means": [round(x, 4) for x in diffs], "sd": round(st.stdev(diffs), 4),
            "same_sign": all(x > 0 for x in diffs) or all(x < 0 for x in diffs)}


def run_population(exp: dict, n: int, seed0: int = 1000, workers: int = 0, blocks: int = 5) -> dict:
    t0 = time.time()
    jobs = [(exp, seed0 + i) for i in range(n)]
    with mp.Pool(workers or max(1, mp.cpu_count() - 1)) as pool:
        lives = [r for r in pool.imap_unordered(_population_one, jobs) if not r.get("skipped")]
    names = [a["name"] for a in exp["arms"]]
    base = names[0] if "control" not in names else "control"
    arms = {}
    for a in names:
        row = {"died": round(st.mean([l["arms"][a]["died"] for l in lives]), 3) if lives else None, "measures": {},
               "removal_missed": sum(l["arms"][a]["missing"] > 0 for l in lives)}
        for m in exp["measures"]:
            xs = [l["arms"][a]["mean"][m] for l in lives]
            xs = [x for x in xs if x == x]
            row["measures"][m] = {"mean": round(st.mean(xs), 4) if xs else None,
                                  "sd": round(st.stdev(xs), 4) if len(xs) > 1 else None}
            if a != base:
                row["measures"][m]["vs_" + base] = paired([l["arms"][base]["mean"][m] for l in lives],
                                                          [l["arms"][a]["mean"][m] for l in lives])
                row["measures"][m]["blocks"] = block_spread(lives, base, a, m, blocks)   # round 96
        arms[a] = row
    return {"mode": "population", "lives": len(lives), "asked": n, "baseline": base, "arms": arms,
            "elapsed_s": round(time.time() - t0, 1),
            "note": "simulated lives without the network: choices are random, probes and ablations are skipped"}


# --------------------------------------------------------------------------- mind mode
def running_lives(runs: Path) -> List[Path]:
    """Run folders that may hold a live trainer: lives, and arena arms (runs/_arena/<key>/arm-*)."""
    out = [d for d in runs.iterdir() if d.is_dir() and (d / "pid").exists()] if runs.exists() else []
    return out + [d for d in OUT.glob("*/arm-*") if (d / "pid").exists()]


def run_mind(exp: dict, src: Path, device: str = "", keep_weights: bool = False) -> dict:
    """Fork the trained life at its saved month into one run per arm, headless, one after another."""
    import pickle
    import torch
    from . import experiment as ex
    from . import proc
    t0 = time.time()
    busy = [d.name for d in running_lives(src.parent) if proc.alive(d)]
    if busy and device != "cpu":
        raise SystemExit(f"a life is running on the GPU ({', '.join(busy)}); wait, or use device cpu")
    name = exp["key"]
    root = OUT / name
    root.mkdir(parents=True, exist_ok=True)
    snap = ex.snapshot(src, "arena-" + name)
    ck = torch.load(snap / "resume.pt", map_location="cpu", weights_only=False)
    fork_m = int(ck["age"])
    F0 = pickle.loads(ck["py"]).get("F")
    del ck
    base = {k: F0[k] for k in fx.ALL} if F0 is not None else {}
    results = {}
    try:
        for arm in exp["arms"]:
            stub = {"name": arm["name"], "factors": {}, "state": {}, "remove": [], "ablate": arm.get("ablate", [])}
            dst = ex.fork(snap, stub, "arm", int(exp["months"]), root=root, origin=src.name)
            cfg = json.loads((dst / "config.json").read_text(encoding="utf-8"))
            cfg.setdefault("sim", {})["brain_map"] = False          # headless: results only
            cfg["arena"] = {"experiment": name, "arm": arm["name"]}
            (dst / "config.json").write_text(json.dumps(cfg, indent=1), encoding="utf-8")
            lines = []
            for s in expand(arm["steps"]):
                at = fork_m + int(s["at"])
                d = s["do"]
                if d == "factor":
                    lines.append({"at_m": at, "key": s["key"], "value": float(s["value"])})
                elif d == "restore":
                    lines += [{"at_m": at, "key": k, "value": base[k]} for k in s["keys"] if k in base]
                elif d == "state":
                    lines.append({"at_m": at, "state": s["set"]})
                elif d == "remove":
                    lines.append({"at_m": at, "remove": s["who"]})
                elif d == "friend":
                    lines.append({"at_m": at, "friend": s["friend"]})
                elif d in ("isolate", "reunite"):
                    lines.append({"at_m": at, d: True})
                elif d == "letter":
                    lines.append({"at_m": at, "letter": {"from": s.get("from", "Someone"), "text": s["text"],
                                                         "valence": s.get("valence", -0.3)}})
                elif d == "probe":
                    lines.append({"at_m": at, "probe": {k: s[k] for k in ("name", "situation", "choices", "domain")
                                                        if k in s}})
            (dst / "interventions.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
            print(f"arm {arm['name']}: {dst}", flush=True)
            code = run_arm(dst, device)
            r = ex.measure(dst) if (dst / "live.json").exists() and code == 0 else {"error": f"the trainer stopped "
                f"(exit {code}): {last_error(dst / 'trainer.log')}"}
            r["probes"] = probe_choices(dst)
            r["probe_sequence"] = probe_sequence(dst)
            r["exit_code"] = code
            results[arm["name"]] = r
            if not keep_weights:
                for f in ("resume.pt", "mind.pt"):
                    (dst / f).unlink(missing_ok=True)
    finally:
        shutil.rmtree(snap, ignore_errors=True)
    rs = {k: v for k, v in results.items() if "error" not in v}
    warn = []
    if abs(fork_m / 12 - float(exp.get("start_age", fork_m / 12))) > 15:
        warn.append(f"designed for age {exp['start_age']}, run on a mind aged {fork_m / 12:.1f}: the situations may not "
                    "fit his life")
    return {"mode": "mind", "from": src.name, "fork_age": round(fork_m / 12, 2), "arms": results, "warnings": warn,
            "vs_control": ex.compare(rs) if rs else {}, "elapsed_s": round(time.time() - t0, 1)}


def run_arm(dst: Path, device: str) -> int:
    """As experiment.run_arm, with the trainer's output kept in the arm's trainer.log."""
    import os
    import subprocess
    env = dict(os.environ)
    if device:
        env["VEGA_DEVICE"] = device
    with open(dst / "trainer.log", "w", encoding="utf-8") as log:
        return subprocess.run([sys.executable, "-m", "vegalife.trainer", str(dst), "--resume"], env=env, cwd=str(ROOT),
                              stdout=log, stderr=subprocess.STDOUT,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode


def last_error(log: Path) -> str:
    lines = log.read_text(encoding="utf-8", errors="replace").strip().splitlines() if log.exists() else []
    return lines[-1][:300] if lines else "no output"


def probe_sequence(dst: Path) -> List[list]:
    """Every probe he faced, in order: [age, probe name, what he chose]."""
    seq = []
    f = dst / "events.jsonl"
    for line in (f.read_text(encoding="utf-8").splitlines() if f.exists() else []):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("kind") == "scenario" and str(e.get("key", "")).startswith("probe:"):
            seq.append([e.get("age"), e["key"][6:], e["choice"]])
    return seq


def probe_choices(dst: Path) -> Dict[str, dict]:
    """What he chose in each probe, by name: counts of each choice."""
    out: Dict[str, dict] = {}
    f = dst / "events.jsonl"
    if not f.exists():
        return out
    for line in f.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("kind") == "scenario" and str(e.get("key", "")).startswith("probe:"):
            c = out.setdefault(e["key"][6:], {})
            c[e["choice"]] = c.get(e["choice"], 0) + 1
    return out


# --------------------------------------------------------------------------- reports
def report_md(exp: dict, res: dict) -> str:
    head = (f"# {exp['title']} ({exp['key']})\n\n{exp['summary']}\n\nSource: {exp['source']}. Fidelity: "
            f"{exp['fidelity']}. Mode: {res['mode']}. {res['months'] if 'months' in res else exp['months']} months "
            f"from age {exp['start_age'] if res['mode'] == 'population' else res.get('fork_age')}.\n\n")
    if res["mode"] == "population":
        b = res["baseline"]
        rows = [f"{res['lives']} paired lives. Effects are the mean paired difference from {b}, with 95% CI and "
                f"Cohen's d.\n", "| arm | died | " + " | ".join(exp["measures"]) + " |",
                "|---|---|" + "---|" * len(exp["measures"])]
        for a, r in res["arms"].items():
            cells = []
            for m in exp["measures"]:
                x = r["measures"][m]
                v = x.get("vs_" + b)
                cells.append(f"{x['mean']}" + (f" ({v['diff']:+}, d={v['d']})" if v and v["diff"] is not None else ""))
            rows.append(f"| {a} | {r['died']} | " + " | ".join(cells) + " |")
        return head + "\n".join(rows) + f"\n\n_{res['note']}_\n"
    rows = ["| arm | wellbeing | mood | anxiety | guilt | probes |", "|---|---|---|---|---|---|"]
    for a, r in res["arms"].items():
        if "error" in r:
            rows.append(f"| {a} | {r['error']} | | | | |")
            continue
        pr = "; ".join(f"{k}: " + ", ".join(f"{c} x{n}" for c, n in v.items()) for k, v in r["probes"].items())
        rows.append(f"| {a} | {r['wellbeing']} | {r['mood']} | {r['anxiety']} | {r['guilt']} | {pr or '-'} |")
    return head + "\n".join(rows) + "\n"


def load(spec: str) -> dict:
    if spec in BY_KEY:
        return copy.deepcopy(BY_KEY[spec])
    p = Path(spec)
    exp = json.loads(p.read_text(encoding="utf-8")) if p.exists() else json.loads(spec)
    exp.setdefault("title", exp.get("key", "custom"))
    exp.setdefault("summary", "")
    exp.setdefault("source", "custom")
    exp.setdefault("fidelity", "custom")
    exp.setdefault("months", 12)
    exp.setdefault("start_age", 30.0)
    exp.setdefault("measures", MEASURES)
    exp.setdefault("modes", ["mind", "population"])
    for a in exp.get("arms", []):
        a.setdefault("steps", [])
        a.setdefault("ablate", [])
    return exp


def run(exp: dict, mode: str, n: int = 24, src: str = "", device: str = "", tag: str = "") -> Path:
    errs = validate(exp)
    if errs:
        raise SystemExit("invalid experiment:\n  " + "\n  ".join(errs))
    if mode not in exp["modes"]:
        raise SystemExit(f"{exp['key']} runs in {exp['modes']} mode only")
    res = run_population(exp, n) if mode == "population" else run_mind(exp, Path(src), device)
    res["experiment"] = exp
    res["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    d = OUT / (tag or exp["key"])
    d.mkdir(parents=True, exist_ok=True)
    (d / f"report-{mode}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    (d / f"report-{mode}.md").write_text(report_md(exp, res), encoding="utf-8")
    return d


def main(argv: List[str] = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["list", "run", "check"])
    ap.add_argument("exp", nargs="?", default="")
    ap.add_argument("--mode", default="population", choices=["population", "mind"])
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--from", dest="src", default="")
    ap.add_argument("--device", default="")
    ap.add_argument("--months", type=int, default=0)
    ap.add_argument("--start", type=float, default=-1)
    ap.add_argument("--done", default="", help="a marker file to delete when finished (the UI's running flag)")
    a = ap.parse_args(argv)
    if a.cmd == "list":
        for x in CATALOGUE:
            print(f"{x['key']:22} {'/'.join(x['modes']):18} {x['title']}")
        return
    exp = load(a.exp)
    if a.months:
        exp["months"] = a.months
    if a.start >= 0:
        exp["start_age"] = a.start
    if a.cmd == "check":
        print("\n".join(validate(exp)) or "ok")
        return
    try:
        print(f"report: {run(exp, a.mode, a.n, a.src, a.device)}")
    finally:
        if a.done:
            Path(a.done).unlink(missing_ok=True)


if __name__ == "__main__":
    main()
