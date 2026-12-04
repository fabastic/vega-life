"""Round 99: checks that the parts added in rounds 9-98 agree with each other."""
import importlib
import sys

from vegalife import arena
from vegalife import factors as fx
from vegalife.people import Circle
from vegalife.society import COUNTRY, SOCIETIES
from vegalife.worlddata import WB
from vegalife.world import Person

KEYS = ("fertility", "under5", "women_work", "tertiary", "le_men", "le_women", "suicide_men", "suicide_women",
        "alcohol", "diabetes", "unemployment", "internet", "urban", "over65", "health_spend", "gdp_ppp", "migrants")


def test_every_society_has_a_country_with_every_indicator():
    names = {o["name"] for v in SOCIETIES.values() for o in v}
    assert names == set(COUNTRY)
    for name, (iso, *_ ) in COUNTRY.items():
        assert all(k in WB[iso] for k in KEYS), (name, [k for k in KEYS if k not in WB[iso]])


def test_every_arena_experiment_validates():
    bad = {x["key"]: arena.validate(x) for x in arena.CATALOGUE}
    assert not {k: v for k, v in bad.items() if v}


def test_every_sweep_knob_names_a_real_constant():
    sys.path.insert(0, "tools")
    import sensitivity
    for name, (mod, attr, idx, _) in sensitivity.KNOBS.items():
        v = getattr(importlib.import_module(mod), attr)
        if idx is not None:
            v = v[idx[0]]
            if len(idx) > 1:
                v = v[idx[1]]
        assert isinstance(v, (int, float)), name


def test_a_new_life_has_every_part_and_they_serialise():
    F = fx.sample(77)
    p = Person(F, 77, Circle(F, 77))
    for part in p.PARTS:
        assert hasattr(p, part), part
    for part in ("society", "identity", "groups", "psyche"):
        assert isinstance(getattr(p, part).to_json(), dict)


def test_the_ledger_finds_the_judgement_values():
    sys.path.insert(0, "tools")
    import ledger
    files = {f for f, _, _ in ledger.ledger()}
    assert {"vegalife/society.py", "vegalife/psyche.py", "vegalife/identity.py"} <= files
