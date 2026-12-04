"""Round 11: schemas, coping, narrative identity, self-concept clarity."""
from vegalife import factors as fx
from vegalife.people import Circle
from vegalife.psyche import ITEMS, SCHEMAS, Psyche, clarity_of, story_score
from vegalife.world import Person


def _ev(text, valence, key=""):
    return {"text": text, "valence": valence, "key": key or text.split(" ")[0], "who": [], "deltas": {}}


def test_childhood_events_build_schemas_that_show_in_his_answers():
    F = fx.sample(3)
    p = Person(F, 3, Circle(F, 3))
    p.psyche = Psyche(3)
    for age in range(6 * 12, 12 * 12):
        p.age = age
        p.happenings = [_ev("is told again and again at home that he is worthless", -0.8)] if age % 6 == 0 else []
        p.psyche.step(p, F)
    sc = p.psyche.schema
    assert sc["defectiveness"] > 0.3 > sc["unrelenting standards"]
    answers = p.psyche.survey()
    assert answers["defectiveness"] > answers["unrelenting standards"]
    assert set(answers) == set(SCHEMAS) == set(ITEMS)


def test_avoidance_becomes_a_habit_when_problems_cannot_be_changed():
    F = fx.sample(4)
    p = Person(F, 4, Circle(F, 4))
    a, b = Psyche(4), Psyche(4)
    for _ in range(300):
        a._cope(p, _ev("loses his job", -0.7, "work"))           # something he can act on
        b._cope(p, _ev("a storm passes over", -0.7, "weather"))   # mostly something he cannot
    assert a.approach_share() > b.approach_share()


def test_story_scores_and_record_sequences():
    s = story_score("My father died when I was nine. Years later I found a family that loved me. Then I lost my job.")
    assert s == {"redemption": 1, "contamination": 1}
    ps = Psyche(1)
    ps.salient = [(10.0, -0.8, "a"), (12.0, 0.7, "b"), (30.0, -0.6, "c"), (31.0, 0.9, "d")]
    assert ps.sequences(40) == {"redemption": 2, "contamination": 0}
    assert ps.sequences(20) == {"redemption": 1, "contamination": 0}


def test_clarity_is_high_for_a_steady_self_and_low_for_a_shifting_one():
    steady = ["I am kind. I am a teacher.", "I am kind. I am a teacher.", "I am kind and a teacher."]
    shifting = ["I am shy.", "Football is my life.", "Nobody knows me really."]
    assert clarity_of(steady) > 0.6 > clarity_of(shifting)


def test_feature_dictionary_recovers_planted_features_and_finds_a_schema():
    import torch
    from vegalife.features import match, train
    g = torch.Generator().manual_seed(0)
    d, k, n = 32, 8, 3000
    truth = torch.randn(d, k, generator=g)
    truth /= truth.norm(dim=0, keepdim=True)
    on = (torch.rand(n, k, generator=g) < 0.1).float() * torch.rand(n, k, generator=g) * 3
    x = on @ truth.T + 0.01 * torch.randn(n, d, generator=g)
    sae = train(x, 16, l1=0.02, steps=2500)
    cos = (truth.T @ sae.dec).abs().max(1).values
    assert (cos > 0.9).sum() >= 6
    labels = {"abandonment": on[:, 2].tolist(), "noise": torch.rand(n, generator=g).tolist()}
    m = match(sae, x, labels)
    assert m["abandonment"][0][1] > 0.8 > abs(m["noise"][0][1])


def test_heavy_schemas_carry_a_larger_load_into_the_depression_hazard():
    from vegalife import mental
    F = fx.sample(8)
    p = Person(F, 8, Circle(F, 8))
    p.age = 30 * 12
    light = Psyche(8)
    heavy = Psyche(8)
    heavy.schema.update({"defectiveness": 0.8, "social isolation": 0.7, "abandonment": 0.6})
    assert heavy.load() > light.load()
    assert mental.DEP_TRIGGERS["schemas"] > 0


def test_identity_status_distortions_and_resilience():
    ps = Psyche(2)
    ps.explore, ps.commit = 0.1, 0.1
    assert ps.status() == "diffusion"
    ps.commit = 0.6
    assert ps.status() == "foreclosure"
    ps.explore, ps.commit = 0.6, 0.1
    assert ps.status() == "moratorium"
    ps.commit = 0.6
    assert ps.status() == "achievement"
    ps.schema["vulnerability"] = 1.0
    for _ in range(5):
        ps._distort()
    assert ps.distortions == {"catastrophising": 5} and ps.last_distortion
    ps.blows = [[30.0, 0.6, 2, True], [31.0, 0.6, 8, True], [32.0, 0.6, 24, True]]
    assert ps.resilience() == {"resilient": 0.333, "recovered": 0.333, "chronic": 0.333, "blows": 3}


def test_personality_matures_and_attachment_meaning_values_exist():
    import statistics as st
    rise = {"conscientiousness": [], "agreeableness": [], "neuroticism": []}
    for seed in range(40, 52):
        F = fx.sample(seed)
        p = Person(F, seed, Circle(F, seed))
        at20 = None
        while p.alive and p.age < 60 * 12:
            p.step_month(F)
            p.happenings.clear()
            if p.age == 20 * 12:
                at20 = {k: p.s[k] for k in rise}
        if at20 and p.alive:
            for k in rise:
                rise[k].append(p.s[k] - at20[k])
        if seed == 40:
            assert p.psyche.attachment in ("secure", "anxious", "avoidant")
            assert set(p.psyche.meaning(p)) == {"presence", "search"} and len(p.psyche.values(p)) == 10
    assert st.mean(rise["conscientiousness"]) > 0 and st.mean(rise["agreeableness"]) > 0
    assert st.mean(rise["neuroticism"]) < 0


def test_rounds_68_to_80_regulation_esteem_goals_and_kids():
    import sys
    sys.path.insert(0, "tools")
    import population as P
    F = fx.sample(31)
    p = Person(F, 31, Circle(F, 31))
    ps = p.psyche
    for _ in range(60):
        ps._regulate(p)
    assert 0.0 < sum(ps.regulated) / len(ps.regulated) <= 1.0
    p.age = 40 * 12
    p.mind.active["depression"] = p.age
    from vegalife.family import Relative
    p.family.people.append(Relative("Theo", "child", p.age - 60, 0.8))
    ps._late(p, F)
    assert "parent_mental_illness" in ps.kid_aces
    assert 0 <= ps.ladder(p) <= 10 and ps.parent_style(p) in ("authoritative", "authoritarian", "permissive", "neglectful")
    assert P.gini([1, 1, 1, 1, 1]) == 0.0 and P.gini([0, 0, 0, 0, 10]) == 80.0


def test_m2_heavy_schemas_bring_depression_sooner_on_the_same_random_draws():
    import copy
    F = fx.sample(8)
    base = Person(F, 8, Circle(F, 8))
    base.age = 30 * 12
    light, heavy = copy.deepcopy(base), copy.deepcopy(base)
    heavy.psyche.schema.update({"defectiveness": 0.9, "social isolation": 0.9, "abandonment": 0.9})

    def onsets(p):
        n = 0
        for _ in range(600):                     # the same random draws in both copies: only the hazard differs
            before = p.mind.had.get("depression", 0)
            p.mind.step(p, F)
            n += p.mind.had.get("depression", 0) > before
        return n
    from vegalife import mental
    keep = mental.DEP_TRIGGERS["schemas"]
    mental.DEP_TRIGGERS["schemas"] = 6.0          # large, so the wiring shows in 600 months; restored below
    try:
        h, l_ = onsets(heavy), onsets(light)
    finally:
        mental.DEP_TRIGGERS["schemas"] = keep
    assert h > l_ and h >= 1


def test_detail_values_tilt_volunteering():
    from vegalife.seasons import _value
    F = fx.sample(50)
    p = Person(F, 50, Circle(F, 50))
    p.s["agreeableness"] = 0.9
    kind = _value(p, "benevolence")
    p.s["agreeableness"] = 0.1
    assert kind > _value(p, "benevolence")


def test_detail_loss_paths_read_the_grief_his_losses_took():
    from vegalife.family import Loss
    F = fx.sample(60)
    p = Person(F, 60, Circle(F, 60))
    p.family.losses = [Loss("A", "mother", "death", 100, 0.9, "prolonged"), Loss("B", "friend", "death", 120, 0.4, "resilient"),
                       Loss("C", "grandparent", "dementia", 130, 0.5, "recovering")]
    lp = p.psyche.loss_paths(p)
    assert lp == {"resilient": 0.5, "recovering": 0.0, "prolonged": 0.5, "losses": 2}


def test_detail_volunteering_and_grandchildren_count_toward_generativity():
    F = fx.sample(61)
    a = Person(F, 61, Circle(F, 61))
    b = Person(F, 61, Circle(F, 61))
    a.age = b.age = 50 * 12
    b.seasons.counts["volunteer"] = 1
    b.family.grandchildren = 2
    for _ in range(120):
        a.psyche._adult(a, F)
        b.psyche._adult(b, F)
        a.age += 1
        b.age += 1
    assert b.psyche.generativity > a.psyche.generativity
