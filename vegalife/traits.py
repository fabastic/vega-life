"""Heritable traits beyond the Big Five and IQ (round 4, step 2): how each one comes about and how it develops.

Each trait is genes + shared family + his own experience and chance (genome.py), read here as a z-score and
turned into a small push on an existing part of his life. Every push is centred on zero, so the population rates
those modules were calibrated to stay where they were; the traits only spread people out.

  honesty_humility   HEXACO's sixth factor (Ashton & Lee): a firmer conscience (conscious.py moral_sense)
  sensation_seeking  the pull toward thrills; drives.py's teen peak rides on top of it
  loneliness         proneness to feel alone in the same company (world.py felt_loneliness)
  optimism           explanatory style: a little less depression risk for optimists (mental.py)
  religiosity        how drawn he is to faith (hardships.py); in childhood it is mostly his family's, the genes
                     show from adolescence (heritability near zero in children, about 40% in adults)
  height             his adult height (hormones.py), 80% heritable
  empathy, political_lean, chronotype
                     carried and shown, not yet used by any module

Development: `z(p, trait)` blends the family share and his own genes by age where the literature says
heritability rises with age (religiosity); other traits are stable.
"""
from __future__ import annotations

from .genome import TRAITS, phenotype

# trait -> how far one standard deviation moves the module it feeds
PUSH = {"honesty_humility": 0.08, "sensation_seeking": 0.08, "loneliness": 0.15, "optimism": 0.15,
        "religiosity": 0.12, "height_cm_male": 7.0, "height_cm_female": 6.5}
UNUSED = ("empathy", "political_lean", "chronotype")


def z(p, trait: str) -> float:
    """His trait as a z-score now, or 0 for a life with no genome."""
    g = getattr(p, "genome", None)
    if g is None:
        return 0.0
    if trait == "religiosity":
        h2, c2, _ = TRAITS[trait]
        grown = min(1.0, max(0.0, (p.years - 8) / 12))          # genes show through from adolescence
        h = h2 * grown
        c = c2 + (h2 - h)                                        # until then his family's faith fills the gap
        return phenotype(h, c, g.g[trait], g.family[trait], g.own[trait])
    return g.z(trait)


def moral_push(p) -> float:
    return PUSH["honesty_humility"] * z(p, "honesty_humility")


def thrill_push(p) -> float:
    return PUSH["sensation_seeking"] * z(p, "sensation_seeking")


def loneliness_mult(p) -> float:
    return max(0.0, 1 + PUSH["loneliness"] * z(p, "loneliness"))


def depression_risk(p) -> float:
    """Log-hazard shift: optimists slightly less at risk. exp of a centred normal averages a little above 1, so the
    variance term is taken off to keep the population mean hazard unchanged."""
    k = PUSH["optimism"]
    return -k * z(p, "optimism") - k * k / 2


def faith_push(p) -> float:
    return PUSH["religiosity"] * z(p, "religiosity")


def height_cm(genome, male: bool) -> float:
    """Adult height before nutrition: the population mean plus his genetic and own share."""
    sd = PUSH["height_cm_male" if male else "height_cm_female"]
    return (176.0 if male else 163.0) + sd * genome.z("height")


def to_json(p) -> dict:
    out = {k: round(z(p, k), 2) for k in TRAITS if k not in ("openness", "conscientiousness", "extraversion",
                                                            "agreeableness", "neuroticism", "iq", "height")}
    out["unused"] = list(UNUSED)
    return out


