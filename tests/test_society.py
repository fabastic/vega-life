"""Round 10: society, region-only events, identity and groups."""
import collections

from vegalife import factors as fx
from vegalife.schooling import region_of
from vegalife.society import SOCIETIES, Society
from vegalife.people import Circle
from vegalife.world import Person


def test_every_society_belongs_to_its_region_and_weights_sum_to_one():
    assert sum(len(v) for v in SOCIETIES.values()) >= 25
    for region, options in SOCIETIES.items():
        assert abs(sum(o["weight"] for o in options) - 1.0) < 1e-9, region
    for seed in range(40):
        F = fx.sample(seed)
        soc = Society(F, seed, region_of(F))
        assert soc.name in {o["name"] for o in SOCIETIES[region_of(F)]}
        assert Society(F, seed, region_of(F)).name == soc.name          # the same seed, the same society


def test_conscription_and_exam_year_come_where_the_society_has_them():
    F = fx.sample(5, {"sex": 1.0})
    p = Person(F, 5, Circle(F, 5))
    p.society = Society(F, 5, "East Asia")
    p.society.s = dict(next(o for o in SOCIETIES["East Asia"] if o["name"] == "Seoul"))
    p.school.stage = "upper"
    keys = collections.Counter()
    for age in range(17 * 12, 19 * 12):
        p.age = age
        for h in p.society.step(p, F):
            keys[h["key"]] += 1
    assert keys["society"] >= 1                                         # the exam year
    assert p.society.served


def test_identity_surfaces_more_where_it_is_safe_and_comes_out_once():
    from vegalife.identity import Identity
    from vegalife.society import S
    F_old, F_young = fx.sample(1, {"birth_year": 0.0}), fx.sample(1, {"birth_year": 1.0})
    safe, banned = S("open", 1.0), S("banned", 1.0, same_sex_illegal=True)
    assert Identity(F_young, 1, "Nordic countries", safe).open > Identity(F_old, 1, "Nordic countries", safe).open
    assert Identity(F_young, 1, "Nordic countries", safe).open > Identity(F_young, 1, "Nordic countries", banned).open
    shares = [Identity(fx.sample(s), s, "North America", safe).queer for s in range(400)]
    assert 0.15 <= sum(shares) / 400 <= 0.3
    for seed in range(60):
        F = fx.sample(seed)
        p = Person(F, seed, Circle(F, seed))
        if not p.identity.queer:
            continue
        p.identity.open, p.identity.accept = 1.0, 1.0
        outs = 0
        for age in range(12 * 12, 40 * 12):
            p.age = age
            outs += sum(h["key"] == "out" for h in p.identity.step(p, F) + p.prejudice.step(p, F))
        assert outs <= 1
        assert p.prejudice.out == p.identity.out


def test_group_costs_stack_and_scale_with_the_society():
    from vegalife.groups import Groups
    from vegalife.society import S
    F = fx.sample(7, {"sex": 0.0, "ses": 0.1})
    p = Person(F, 7, Circle(F, 7))
    p.groups.refresh(p, F)
    one = p.groups.cost
    assert "woman" in p.groups.member and "poor" in p.groups.member
    p.groups.caste = True
    p.groups.refresh(p, F)
    one = p.groups.cost
    p.groups.faith_minority = True
    p.groups.refresh(p, F)
    assert one < p.groups.cost < 1.0
    fair, harsh = S("fair", 1.0, law=0.95, equal=0.95), S("harsh", 1.0, law=0.2, equal=0.3)
    p.society.s = fair
    p.groups.refresh(p, F)
    low = p.groups.cost
    p.society.s = harsh
    p.groups.refresh(p, F)
    assert p.groups.cost > low
    assert Groups(F, 7).hiring() == 1.0
