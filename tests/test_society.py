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
