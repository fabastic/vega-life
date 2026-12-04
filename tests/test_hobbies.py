"""Hobbies: taken up, practised, crowded out by work and small children, returned to."""
from vegalife import factors as fx
from vegalife.family import Relative
from vegalife.hobbies import HOBBIES, Hobbies
from vegalife.people import Circle
from vegalife.world import Person


def test_hobbies_grow_with_practice_and_pause_when_life_is_full():
    F = fx.sample(501)
    p = Person(F, 501, Circle(F, 501))
    h = Hobbies(501)
    h.active["guitar"] = {"since": 0, "skill": 0.05, "paused": False, "milestone": False}
    p.age = 20 * 12
    for _ in range(240):
        h.step(p, F)
        p.age += 1
    assert "guitar" in h.dropped or h.active.get("guitar", {}).get("skill", 0) > 0.3
    p.family.people.append(Relative("Theo", "child", p.age - 6, 0.8))       # a baby: no time
    q = Hobbies(502)
    q.active["painting"] = {"since": 0, "skill": 0.3, "paused": False, "milestone": False}
    for _ in range(600):
        q.step(p, F)
    assert q.active.get("painting", {}).get("paused", True)
    assert all(isinstance(v[1], bool) for v in HOBBIES.values())
