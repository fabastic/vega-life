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


def test_a_hobby_milestone_changes_him_not_only_his_record():
    F = fx.sample(503)
    p = Person(F, 503, Circle(F, 503))
    p.age = 30 * 12
    p.s["identity_crisis"] = 0.5
    h = Hobbies(503)
    h.active["chess"] = {"since": 0, "skill": 0.7, "paused": False, "milestone": False}
    out = h.step(p, F)
    assert any(e["text"] == HOBBIES["chess"][2] for e in out) and p.s["identity_crisis"] < 0.5
