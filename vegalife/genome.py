"""His genes (round 4, step 1): one polygenic score per trait, inherited from his parents and passed to his children.

The rule for every trait (Polderman et al. 2015, 17,804 traits from 14.5 million twin pairs; Turkheimer 2000):

    trait = sqrt(h2) * genes + sqrt(c2) * shared family + sqrt(1 - h2 - c2) * his own experience and chance

Each score is a standard normal. His score is his parents' average plus a segregation draw of variance 1/2, so a
parent and child, or two full siblings, share half their genetic variance and identical twins share all of it. The
population report checks this with simulated twin pairs: identical twins should correlate about h2 + c2 and
non-identical twins about h2 / 2 + c2 (Falconer).

Traits that were already seeded as factors (the Big Five and IQ) keep the values their seed gives: his genetic score
is drawn consistent with that value (genes given phenotype), and his parents' scores consistent with his. Older seeds
therefore live the same lives; the genes add resemblance to his family and something to pass on.

Its own random generator: it never shifts his world.
"""
from __future__ import annotations

import math
import random
from typing import Dict, Optional

# trait: (h2, c2, source). Twin-study heritability (h2) and shared-environment share (c2) in adults.
# "unverified" marks figures taken from the round 4 plan that still need checking against the paper.
TRAITS: Dict[str, tuple] = {
    "openness": (0.40, 0.0, "about 40% pooled across the Big Five (Vukasovic & Bratko 2015)"),
    "conscientiousness": (0.40, 0.0, "about 40% pooled across the Big Five (Vukasovic & Bratko 2015)"),
    "extraversion": (0.40, 0.0, "about 40% pooled across the Big Five (Vukasovic & Bratko 2015)"),
    "agreeableness": (0.40, 0.0, "about 40% pooled across the Big Five (Vukasovic & Bratko 2015)"),
    "neuroticism": (0.40, 0.0, "about 40% pooled across the Big Five (Vukasovic & Bratko 2015)"),
    "iq": (0.70, 0.0, "adult heritability 70-80%, near-zero shared environment (Bouchard 2013, the Wilson effect)"),
    "honesty_humility": (0.40, 0.0, "HEXACO sixth factor (Ashton & Lee), about 40% like the Big Five (unverified)"),
    "sensation_seeking": (0.50, 0.0, "about 40-60% (Zuckerman; Koopmans et al. 1995)"),
    "empathy": (0.30, 0.0, "about 30% in twin studies (round 4 plan; unverified)"),
    "religiosity": (0.40, 0.20, "adults about 40% with a family share (round 4 plan; unverified)"),
    "political_lean": (0.40, 0.10, "about 40% (Hatemi et al. 2014)"),
    "chronotype": (0.50, 0.0, "about 50% (round 4 plan; unverified)"),
    "optimism": (0.25, 0.0, "about 25% (round 4 plan; unverified)"),
    "loneliness": (0.37, 0.0, "about 37% (round 4 plan; Boomsma et al. 2005 report 37-48%, unverified)"),
    "height": (0.80, 0.0, "about 80% (Silventoinen et al. 2003)"),
}
# factor keys seeded before round 4, as (factor, mean, sd) so genes can be drawn consistent with them
SEEDED = {"openness": ("trait_openness", 0.5, 0.18), "conscientiousness": ("trait_conscientiousness", 0.5, 0.18),
          "extraversion": ("trait_extraversion", 0.5, 0.18), "agreeableness": ("trait_agreeableness", 0.5, 0.18),
          "neuroticism": ("trait_neuroticism", 0.5, 0.18), "iq": ("iq", 0.4, 0.2)}
HALF = math.sqrt(0.5)


def phenotype(h2: float, c2: float, g: float, c: float, e: float) -> float:
    """The trait as a z-score from its three sources."""
    return math.sqrt(h2) * g + math.sqrt(c2) * c + math.sqrt(max(0.0, 1 - h2 - c2)) * e


def to_level(z: float, mean: float = 0.5, sd: float = 0.18) -> float:
    """A z-score on the 0..1 scale the factors use."""
    return min(1.0, max(0.0, mean + sd * z))


class Genome:
    def __init__(self, F, seed: int):
        r = self.rng = random.Random(seed * 7919 + 303)
        self.g: Dict[str, float] = {}           # his polygenic score per trait (z)
        self.mother: Dict[str, float] = {}
        self.father: Dict[str, float] = {}
        self.family: Dict[str, float] = {}      # the shared family environment he grew up in (z), per trait
        self.own: Dict[str, float] = {}         # his own experience and chance (z), per trait
        self.seeded: Dict[str, float] = {}      # traits his seed already fixed (z): these are what he is
        for k, (h2, c2, _) in TRAITS.items():
            if k in SEEDED and F is not None:
                fk, mean, sd = SEEDED[k]
                z = (F[fk] - mean) / sd
                self.seeded[k] = z
                g = math.sqrt(h2) * z + math.sqrt(1 - h2) * r.gauss(0, 1)      # genes given his seeded trait
                self.family[k] = 0.0
                self.own[k] = 0.0                                              # his trait is fixed by the seed
            else:
                g = r.gauss(0, 1)
                self.family[k] = r.gauss(0, 1)
                self.own[k] = r.gauss(0, 1)
            m = g / 2 + 0.5 * r.gauss(0, 1)              # mid-parent given his score: N(g/2, 1/4)
            d = HALF * r.gauss(0, 1)                     # parents differ around their mid-point
            self.g[k], self.mother[k], self.father[k] = g, m + d, m - d

    def z(self, trait: str) -> float:
        """His trait as a z-score (genes, family and his own share). Seeded traits keep their factor value."""
        if trait in getattr(self, "seeded", {}):
            return self.seeded[trait]
        h2, c2, _ = TRAITS[trait]
        return phenotype(h2, c2, self.g[trait], self.family[trait], self.own[trait])

    def level(self, trait: str, mean: float = 0.5, sd: float = 0.18) -> float:
        return to_level(self.z(trait), mean, sd)

    def child(self, rng: random.Random, partner: Optional[Dict[str, float]] = None) -> Dict[str, float]:
        """A child's polygenic scores: his and the other parent's average plus segregation."""
        partner = partner or {k: rng.gauss(0, 1) for k in TRAITS}
        return {k: (self.g[k] + partner[k]) / 2 + HALF * rng.gauss(0, 1) for k in TRAITS}

    def sibling(self, rng: random.Random) -> Dict[str, float]:
        """A full sibling's scores, from the same two parents."""
        return {k: (self.mother[k] + self.father[k]) / 2 + HALF * rng.gauss(0, 1) for k in TRAITS}

    def __setstate__(self, state: dict) -> None:
        self.__dict__.update(state)
        for k in TRAITS:                            # a trait added after this life was saved: fresh, average draws
            for part in (self.g, self.mother, self.father, self.family, self.own):
                part.setdefault(k, 0.0)

    def to_json(self) -> dict:
        return {"z": {k: round(self.z(k), 2) for k in TRAITS}}


def twin_correlations(trait: str, pairs: int = 4000, seed: int = 1) -> tuple:
    """Identical and non-identical twin correlations for a trait, from the same rule his genome uses."""
    r = random.Random(seed)
    h2, c2, _ = TRAITS[trait]
    mz, dz = [], []
    for _ in range(pairs):
        m, f = r.gauss(0, 1), r.gauss(0, 1)
        c = r.gauss(0, 1)
        g1 = (m + f) / 2 + HALF * r.gauss(0, 1)
        g2 = (m + f) / 2 + HALF * r.gauss(0, 1)
        mz.append((phenotype(h2, c2, g1, c, r.gauss(0, 1)), phenotype(h2, c2, g1, c, r.gauss(0, 1))))
        dz.append((phenotype(h2, c2, g1, c, r.gauss(0, 1)), phenotype(h2, c2, g2, c, r.gauss(0, 1))))
    return _corr(mz), _corr(dz)


def _corr(pairs) -> float:
    n = len(pairs)
    ax = sum(a for a, _ in pairs) / n
    bx = sum(b for _, b in pairs) / n
    cov = sum((a - ax) * (b - bx) for a, b in pairs)
    va = sum((a - ax) ** 2 for a, _ in pairs)
    vb = sum((b - bx) ** 2 for _, b in pairs)
    return cov / math.sqrt(va * vb)
