"""Do the parts talk to each other? Cross-module agreement over whole lives, and every field the pages read is one the
trainer sends."""
import re
from pathlib import Path

from vegalife import factors as fx
from vegalife.people import Circle
from vegalife.world import Person

ROOT = Path(__file__).resolve().parents[1]


def _lives(seeds, years):
    for seed in seeds:
        F = fx.sample(seed)
        p = Person(F, seed, Circle(F, seed))
        while p.alive and p.age < years * 12:
            p.step_month(F)
            p.happenings.clear()
            yield p, F


def test_identity_prejudice_groups_and_society_agree_every_month():
    for p, F in _lives(range(200, 212), 45):
        idt = p.identity
        if idt.identifies and (idt.queer or idt.trans):
            assert p.prejudice.out == idt.out, "prejudice must see what identity says about coming out"
        if p.age % 12 == 1:                                  # groups refresh at each birthday
            assert ("LGBTQ+" in p.groups.member) == bool(idt.identifies and (idt.queer or idt.trans))
        e = p.economy.emigrated
        assert p.society.region == (e["to"] if e else p.school.region)


def test_every_field_the_life_page_reads_is_sent():
    page = (ROOT / "ui" / "life.html").read_text(encoding="utf-8")
    trainer = (ROOT / "vegalife" / "trainer.py").read_text(encoding="utf-8")
    stand = page[page.index("function stand("):page.index("// ---------------------------------------------------------------- beliefs")]
    for part in ("society", "identity", "groups", "psyche", "country"):
        assert f'"{part}"' in trainer, f"status does not send {part}"
    F = fx.sample(9)
    p = Person(F, 9, Circle(F, 9))
    psyche = dict(p.psyche.to_json(), meaning=p.psyche.meaning(p), defences=0.5, values={}, loss_paths={})   # as trainer sends
    for field in set(re.findall(r"\bP\.(\w+)", stand)):
        assert field in psyche, f"life page reads psyche.{field}, which is not sent"
    for field in set(re.findall(r"\bI\.(\w+)", stand)):
        assert field in p.identity.to_json(), f"life page reads identity.{field}, which is not sent"
    for field in set(re.findall(r"\bG\.(\w+)", stand)):
        assert field in p.groups.to_json(), f"life page reads groups.{field}, which is not sent"
    for field in set(re.findall(r"\bS\.(\w+)", stand)):
        assert field in p.society.to_json(), f"life page reads society.{field}, which is not sent"


def test_after_emigrating_every_part_follows_him():
    from vegalife.prejudice import ACCEPT
    F = fx.sample(214)
    p = Person(F, 214, Circle(F, 214))
    while p.age < 25 * 12:
        p.step_month(F)
        p.happenings.clear()
    p.economy._emigrate(p, F, p.school.region, [])
    there = p.economy.emigrated["to"]
    for _ in range(24):
        p.step_month(F)
        p.happenings.clear()
    assert p.society.region == there and p.prejudice.region == there
    assert p.identity.accept == ACCEPT.get(there, 0.5)
    assert "migrant" in p.groups.member
    from vegalife.mental import STIGMA
    assert p.hardships.region == there and p.mind.stigma == STIGMA.get(there, 0.4)


def test_the_psyche_listens_for_keys_the_modules_emit():
    """Generativity and identity status once waited for event keys no module emits; keep the listened-for keys real."""
    import collections
    from vegalife.psyche import EVENT_FEED
    keys = collections.Counter()
    for seed in range(900, 915):
        F = fx.sample(seed)
        p = Person(F, seed, Circle(F, seed))
        while p.alive and p.age < 70 * 12:
            p.step_month(F)
            keys.update(h.get("key", "") for h in p.happenings)
            p.happenings.clear()
    for listened in ("partner", "study", "work", "moving_in", "identity", "out", "move", "divorce", "death",
                     "breakup", "estranged"):
        assert listened in keys, f"psyche listens for '{listened}', which nothing emitted in 15 lives"


def test_hardship_events_carry_their_kind_to_beliefs():
    """Hardship events are keyed "hardship"; beliefs update from the kind ("assault", "prison") they now carry."""
    F = fx.sample(920)
    p = Person(F, 920, Circle(F, 920))
    p.age = 25 * 12
    out = []
    p.hardships._say(p, "is mugged at knifepoint on the way home", -0.7, "assault", out)
    assert out[0]["key"] == "hardship" and out[0]["kind"] == "assault"
    p.note(out[0]["text"], -0.7, 0.8, key=out[0]["key"], kind=out[0]["kind"])
    h = p.happenings[-1]
    moved = p.beliefs.evidence(p, h.get("kind") or h["key"], h["valence"], 0.8, h["text"])
    assert moved, "an assault should move his beliefs (world_fair, people_trustworthy)"
