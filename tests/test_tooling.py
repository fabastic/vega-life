"""The life-story tools (timeline lanes, places, the written story, the weekday record) and the population check."""
import json

from vegalife import factors as fx
from vegalife.character import Character
from vegalife.people import Circle
from vegalife.story import CITIES, lane_of, places, story_markdown, timeline
from vegalife.world import Person


def test_lanes_come_from_keys_then_words():
    assert lane_of("wedding") == "love" and lane_of("work") == "work"
    assert lane_of("", "is diagnosed with asthma") == "body" and lane_of("", "meets Yuki, a new friend") == "friends"
    assert lane_of("", "something unclassifiable") == "world" and lane_of("joy", "finishes what he set out to do") == "mind"


def test_places_follow_region_and_emigration():
    L = {"factors": {"region": {"value": 0.6}}, "family": {"people": [{"name": "Mum", "relation": "mother"}]}}
    pl = places(L, 3)
    assert pl["born"]["region"] == "Sub-Saharan Africa" and pl["now"] == pl["born"] and not pl["moves"]
    L["economy"] = {"emigrated": {"from": "Sub-Saharan Africa", "to": "Western Europe", "at": 27.5}}
    pl = places(L, 3)
    assert pl["now"]["region"] == "Western Europe" and pl["moves"]
    assert pl["people"][0]["city"] == pl["born"]["city"]                 # his mother stayed behind
    assert all(-90 <= c[1] <= 90 and -180 <= c[2] <= 180 for cs in CITIES.values() for c in cs)


def test_story_reads_a_timeline(tmp_path):
    rows = [{"age": 4.2, "text": "meets Yuki", "key": "friend", "lane": "friends", "v": 0.6, "a": 0.5},
            {"age": 27.0, "text": "marries Sam, surrounded by everyone they love", "key": "wedding", "lane": "love",
             "v": 1.0, "a": 0.9},
            {"age": 27.5, "text": "the flat floods", "key": "disaster", "lane": "world", "v": -0.5, "a": 0.6}]
    (tmp_path / "timeline.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    (tmp_path / "config.json").write_text(json.dumps({"seed": 4}), encoding="utf-8")
    (tmp_path / "live.json").write_text(json.dumps({"age_years": 30.0, "factors": {"region": {"value": 0.2}},
                                                    "mind": {"inner": "Tay in maths."}}), encoding="utf-8")
    assert [r["lane"] for r in timeline(tmp_path)] == ["friends", "love", "world"]
    md = story_markdown(tmp_path)
    assert "## Childhood" in md and "At 4 he meets Yuki." in md and "At 27: The flat floods." in md
    assert "Born in" in md and "Tay in maths." in md
    live = json.loads((tmp_path / "live.json").read_text(encoding="utf-8"))
    live["factors"]["sex"] = {"value": 0.0}
    (tmp_path / "live.json").write_text(json.dumps(live), encoding="utf-8")
    assert "At 4 she meets Yuki." in story_markdown(tmp_path)


def test_weekday_is_recorded_each_birthday():
    F = fx.sample(21)
    p = Person(F, 21, Circle(F, 21))
    ch = Character(p, F)
    while p.age < 8 * 12:
        p.step_month(F)
        ch.step(p, F)
        p.happenings.clear()
    days = p.surroundings.days
    assert set(days) >= {3, 5, 7} and days[7]["school"] > 0 and days[7]["sleep"] > 6


def test_population_summary_scores_against_targets():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import population
    rows = [population.one(s, 40) for s in (9000, 9001, 9002)]
    rep = population.summarise(rows)
    names = {x["name"] for x in rep["lines"]}
    assert names == set(population.TARGETS) and all(isinstance(x["ok"], bool) for x in rep["lines"])
    assert "| Rate |" in population.markdown(rep)


def test_evidence_tools_round_18():
    import sys
    import numpy as np
    sys.path.insert(0, "tools")
    import population as P
    import predict
    import sources
    t = sources.table()
    assert all(k.replace("_", " ") in t for k in list(P.TARGETS) + list(P.HELDOUT))
    rng = np.random.default_rng(0)
    X = rng.normal(size=(600, 4))
    y = (X[:, 0] + 0.3 * rng.normal(size=600) > 0).astype(float)
    res = predict.evaluate(X, {"signal": y, "noise": rng.integers(0, 2, 600).astype(float)})
    assert res["signal"]["auc"] > 0.85 and 0.35 < res["noise"]["auc"] < 0.65
    rows = [P.one(s, 40) for s in range(9000, 9006)]
    b = P.between_blocks(rows, 2)
    assert b["k"] == 2 and b["size"] == 3 and "ace_any" in b["rates"]


def test_network_tools_round_40_to_45(tmp_path):
    import json
    import sys
    import types
    import torch
    sys.path.insert(0, "tools")
    import budget
    import compare_minds
    import psyche_score
    from vegalife.psyche import ITEMS, SCHEMAS
    from vegalife.trainer import Life
    g = torch.Generator().manual_seed(0)
    a = torch.randn(80, 8, generator=g)
    b = a.clone()
    b[:, 0] += 3.0                                    # the second mind leans hard on one direction
    rows = compare_minds.compare(a, b, n=16, steps=300)
    assert rows and abs(rows[0]["d"]) > 0.5
    st = {"curves": {"params": [[10.0, 1000], [20.0, 2000]], "bytes_heard": [[10.0, 5000], [20.0, 40000]]}}
    assert [r["per_param"] for r in budget.table(st)] == [5.0, 20.0]
    items = {i: "4" for k in SCHEMAS for i in ITEMS[k]}
    recs = [{"age": 18, "who": "I am kind.", "story": "I lost my dog. Then I found a friend who loved me.",
             "items": items, "truth": {"schemas": {k: 0.1 * n for n, k in enumerate(SCHEMAS)}, "record": {}}},
            {"age": 18, "repeat": True, "items": items}]
    s = psyche_score.score(recs)
    assert s["repeat_agreement"] == 1.0 and s["at 18"]["story"]["redemption"] == 1
    probe = types.SimpleNamespace(x=[torch.randn(8, generator=g) for _ in range(70)],
                                  y=[[float(v) for v in torch.rand(len(SCHEMAS), generator=g)] for _ in range(70)])
    fake = types.SimpleNamespace(p=types.SimpleNamespace(years=20.0), schema_probe=probe, features_done=set(), probe_events=[],
                                 dir=tmp_path)
    Life._dictionary(fake)
    assert 20 in fake.features_done and "20" in json.loads((tmp_path / "features.json").read_text())


def test_scorecard_and_ledger_round_54_55():
    import sys
    sys.path.insert(0, "tools")
    import ledger
    import population as P
    card = P.scorecard({"x": {"le_men": [70.0, 72.0], "le_women": [70.0, 80.0], "births": [None, 2.0],
                              "under5": [10.0, 12.0], "suicide": [1.0, 20.0]}})
    assert card["le_men"] == {"close": 1, "of": 1} and card["le_women"]["close"] == 0 and card["births"]["of"] == 0
    assert any("judgement" in text.lower() for _, _, text in ledger.ledger())


def test_network_rounds_81_to_85():
    import types
    import torch
    from vegalife.trainer import Life
    from vegalife.psyche import SCHEMAS
    g = torch.Generator().manual_seed(1)
    psyche = types.SimpleNamespace(salient=[(10.0, -0.8, "his dog Biscuit dies in the road")])
    fake = types.SimpleNamespace(babble="I like the park. The dog runs fast!", curves={}, r=None,
                                 p=types.SimpleNamespace(age=30 * 12, years=30.0, psyche=psyche),
                                 _ask=lambda q, n: "my dog Biscuit died in the road")
    Life._speech_and_memory(fake)
    assert fake.curves["speech"][0][1] > 0.5 and fake.curves["recall"][0][2] >= 0.6
    probe = types.SimpleNamespace(x=[torch.randn(8, generator=g) for _ in range(70)],
                                  y=[[float(v) for v in torch.rand(len(SCHEMAS), generator=g)] for _ in range(70)])
    import tempfile, pathlib, json
    d = pathlib.Path(tempfile.mkdtemp())
    fake2 = types.SimpleNamespace(p=types.SimpleNamespace(years=30.0), schema_probe=probe, features_done=set(), dir=d,
                                  probe_events=[f"event {i}" for i in range(70)])
    Life._dictionary(fake2)
    rec = json.loads((d / "features.json").read_text())["30"]["schemas"]
    assert all("fires_on" in f for feats in rec.values() for f in feats)


def test_rounds_94_to_96_cross_society_regions_blocks():
    import sys
    sys.path.insert(0, "tools")
    import population as P
    from vegalife import arena
    assert P.rank_r([1, 2, 3, 4, 5], [2, 4, 6, 8, 10]) == 1.0
    country = {f"s{i}": {"gini": [float(i), float(i)], "strain": [float(i), float(5 - i)]} for i in range(6)}
    cs = P.cross_society(country)
    assert cs["wealth Gini vs income Gini"]["r"] == 1.0 and cs["money strain vs poverty"]["r"] == -1.0
    rows = [{"region": "Oceania", "years": 80.0} for _ in range(9)]
    assert P.regions(rows)["Oceania"][2] == 9
    lives = [{"arms": {"control": {"mean": {"x": 0.0}}, "arm": {"mean": {"x": 1.0 + 0.1 * i}}}} for i in range(15)]
    b = arena.block_spread(lives, "control", "arm", "x", 5)
    assert b["same_sign"] and len(b["means"]) == 5


def test_feature_dictionary_fits_inside_measure_no_grad(tmp_path):
    """measure() runs under torch.no_grad() and calls _dictionary at each decade from 10; the fit must still learn
    (it crashed at age ~15 with 'element 0 of tensors does not require grad')."""
    import types
    import torch
    from vegalife.psyche import SCHEMAS
    from vegalife.trainer import Life
    g = torch.Generator().manual_seed(0)
    probe = types.SimpleNamespace(x=[torch.randn(8, generator=g) for _ in range(70)],
                                  y=[[float(v) for v in torch.rand(len(SCHEMAS), generator=g)] for _ in range(70)])
    fake = types.SimpleNamespace(p=types.SimpleNamespace(years=10.0), schema_probe=probe, features_done=set(),
                                 probe_events=[], dir=tmp_path)
    with torch.no_grad():
        Life._dictionary(fake)
    assert 10 in fake.features_done and "10" in json.loads((tmp_path / "features.json").read_text())
