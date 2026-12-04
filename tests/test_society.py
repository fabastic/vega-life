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


def test_partners_follow_orientation_and_marriage_follows_the_law():
    import random
    from vegalife.family import FEMALE_NAMES, partner_male
    from vegalife.society import S
    F = fx.sample(9, {"sex": 1.0})
    p = Person(F, 9, Circle(F, 9))
    r = random.Random(0)
    p.identity.orientation, p.identity.queer = "straight", False
    assert not any(partner_male(p, F, r) for _ in range(50))
    p.identity.orientation, p.identity.queer, p.identity.identifies, p.identity.out = "gay", True, True, True
    assert all(partner_male(p, F, r) for _ in range(50))
    p.society.s = S("no marriage", 1.0, same_sex_marriage=False)
    from vegalife.family import Relative
    pt = Relative("Theo", "partner", -300, 0.8, joined=0, male=True, cohabiting=True)
    p.family.people.append(pt)
    p.age = 30 * 12
    for _ in range(400):
        p.family._household(p, F)
    assert not pt.married
    assert "Theo" not in FEMALE_NAMES


def test_social_transition_changes_the_voice():
    F = fx.sample(12, {"sex": 1.0})
    p = Person(F, 12, Circle(F, 12))
    idt = p.identity
    idt.trans, idt.kind, idt.identifies, idt.out, idt.rejected, idt.onset = True, "transgender", True, True, False, "puberty"
    idt.steps = ["told"]
    p.age = 20 * 12
    for _ in range(600):
        idt._transition(p, F)
        if "social" in idt.steps:
            break
    assert "social" in idt.steps and p.female
    p.note("finds his keys")
    assert p.history[-1][1] == "finds her keys"


def test_arena_can_move_a_life_under_another_society():
    from vegalife import arena
    exp = next(x for x in arena.CATALOGUE if x["key"] == "society_swap")
    assert arena.validate(exp) == []
    assert arena.validate(dict(exp, modes=["mind"]))


def test_a_resumed_life_keeps_the_orientation_older_code_drew():
    from vegalife.identity import Identity
    F = fx.sample(14, {"sex": 1.0})
    p = Person(F, 14, Circle(F, 14))
    p.prejudice.queer, p.prejudice.out, p.prejudice.closeted = True, True, False
    idt = Identity(F, 14, "North America", p.society, p.family, 30 * 12)
    idt.adopt(p.prejudice, True)
    assert idt.queer and idt.out and idt.orientation in ("gay", "bisexual") and not idt.trans
    p.prejudice.queer, p.prejudice.out = False, False
    idt.adopt(p.prejudice, True)
    assert idt.orientation == "straight" and not idt.queer


def test_society_mortality_spreads_lifespans_around_the_mean():
    from vegalife.society import SOCIETIES
    soc = Society(fx.sample(1), 1, "Sub-Saharan Africa")
    soc.name = "Lagos"
    assert soc.mortality() > 1.0
    soc.name = "a Japanese city"
    assert soc.mortality() < 1.0
    total = 0.0
    for v in SOCIETIES.values():
        for o in v:
            soc.name = o["name"]
            total += o["weight"] * soc.mortality()
    assert abs(total / len(SOCIETIES) - 1.0) < 1e-9          # the average hazard is unchanged


def test_customs_happen_where_they_belong():
    from vegalife.family import Relative
    F = fx.sample(21, {"sex": 1.0})
    p = Person(F, 21, Circle(F, 21))
    p.society.s = dict(next(o for o in SOCIETIES["South Asia"] if o["name"] == "rural Bihar"), arranged=1.0)
    p.society.name = "rural Bihar"
    p.age = 24 * 12
    p.family.people.append(Relative("Leela", "partner", -280, 0.8, joined=p.age, male=False))
    keys = p.society.counts
    p.society._customs(p, F)
    assert keys.get("arranged") == 1 and keys.get("dowry") == 1
    assert p.family.people[-1].married
    p.society.s["gulf"] = 1.0
    p.society._customs(p, F)
    assert p.society.away_until > p.age


def test_round_19_experiments_validate_and_stay_out_of_mind_mode():
    from vegalife import arena
    for key in ("family_acceptance", "ace_dose", "structural_costs_off", "coping_practice", "work_abroad", "swap_1",
                "swap_5", "cash_transfer", "mentor", "early_education", "therapy_access"):
        exp = next(x for x in arena.CATALOGUE if x["key"] == key)
        assert arena.validate(exp) == []
        if key not in ("mentor", "early_education", "therapy_access"):   # these use steps mind mode can run too
            assert arena.validate(dict(exp, modes=["mind"]))


def test_a_non_binary_life_is_written_in_they_and_keeps_birth_sex_for_partners():
    import random
    from vegalife.family import he_is_male
    from vegalife.voice import in_voice
    assert in_voice("smokes his first cigarette and keeps going", "they") == "smoke their first cigarette and keep going"
    assert in_voice("is told that he is worthless", "they") == "are told that they are worthless"
    F = fx.sample(30, {"sex": 1.0})
    p = Person(F, 30, Circle(F, 30))
    p.female = "they"
    assert he_is_male(p, F)
    p.note("finds his keys")
    assert p.history[-1][1] == "find their keys"
    idt = p.identity
    idt.queer, idt.identifies = True, True
    idt._ev("admits to himself that he is gay", 0.2, "identity", {}, p)
    assert idt.to_json()["timeline"][-1][1] == "admit to themself that they are gay"     # in the life's voice


def test_world_data_covers_every_society():
    from vegalife import worlddata
    from vegalife.society import COUNTRY
    assert {iso for iso, *_ in COUNTRY.values()} <= set(worlddata.WB)
    assert 1.0 < worlddata.mean("fertility") < 3.0 and worlddata.of("Lagos", "under5") > 100


def test_rounds_22_to_26_follow_the_country():
    soc = Society(fx.sample(1), 1, "Sub-Saharan Africa")
    soc.name = "Lagos"
    assert soc.child_hazard() > 0 and soc.sex_ratio() < 1.0          # Nigeria: many child deaths, a small sex gap
    soc.name = "a US suburb"
    assert soc.child_hazard() == 0 and abs(soc.sex_ratio() - 1.0) < 1e-9
    soc.name = "a Russian provincial town"
    assert soc.sex_ratio() > 1.2                                       # a gap of 10.6 years
    F = fx.sample(3, {"sex": 0.0})
    p = Person(F, 3, Circle(F, 3))
    p.society.name = "an Egyptian city"
    low = p.women_work(F)
    p.society.name = "Lagos"
    assert p.women_work(F) > 1.0 > low


def test_round_51_health_follows_the_country():
    from vegalife import worlddata
    F = fx.sample(5, {"sex": 1.0})
    p = Person(F, 5, Circle(F, 5))
    p.society.name = "a Russian provincial town"
    assert worlddata.ratio(p, "suicide_men", 24.7) > 1.3 and worlddata.ratio(p, "alcohol") > 1.0
    p.society.name = "a Gulf state city"
    assert worlddata.ratio(p, "alcohol") < 0.5
    p.society.name = "a US suburb"
    assert abs(worlddata.ratio(p, "suicide_men", 24.7) - 1.0) < 1e-9


def test_rounds_52_53_work_care_and_phones_follow_the_country():
    from vegalife import worlddata
    F = fx.sample(5)
    p = Person(F, 5, Circle(F, 5))
    p.society.name = "a South African township"
    assert worlddata.ratio(p, "unemployment", 0, 0.4, 2.5) > 2.0
    p.society.name = "Lagos"
    lagos_care = p.care(F)
    p.society.name = "a US suburb"
    assert p.care(F) >= lagos_care
    p.society.name = "Lagos"
    p.online.phone_at, p.age = 0, 14 * 12
    delays = 0
    for _ in range(50):
        p.online.has_phone, p.online.phone_at = False, p.age
        p.online.step(p, F)
        delays += not p.online.has_phone
    assert delays > 10                                   # 41% online: most years he waits


def test_rounds_56_57_pensions_and_living_with_family():
    from vegalife.seasons import MOMENTS
    from vegalife.society import S
    soc = Society(fx.sample(1), 1, "Nordic countries")
    soc.s = S("thin", 1.0, welfare=0.2, tight=0.9, arranged=0.8)
    thin, close = soc.pension(), soc.coresidence()
    soc.s = S("thick", 1.0, welfare=0.95, tight=0.3)
    assert thin < 1.0 < soc.pension() and close > soc.coresidence()
    assert any(m.key == "with_family" for m in MOMENTS)


def test_rounds_58_to_61_faith_divorce_school_crime():
    import statistics as st
    from vegalife.society import EVENTS, S
    old = st.mean(Person(fx.sample(s, {"birth_year": 0.0}), s, Circle(fx.sample(s, {"birth_year": 0.0}), s)).hardships.faith
                  for s in range(10))
    young = st.mean(Person(fx.sample(s, {"birth_year": 1.0}), s, Circle(fx.sample(s, {"birth_year": 1.0}), s)).hardships.faith
                    for s in range(10))
    assert young < old                                    # each generation a little less religious (round 58)
    soc = Society(fx.sample(1), 1, "x")
    soc.s = S("tight", 1.0, tight=0.9, violence=0.9)
    tight_div, rough = soc.divorce(), soc.crime()
    soc.s = S("loose", 1.0, tight=0.3, violence=0.1)
    assert tight_div < soc.divorce() and rough > soc.crime()
    assert EVENTS["exam_year"][6].get("wealth", 0) < 0     # cram school costs money (round 60)


def test_rounds_62_to_67_migration_childhood_and_care():
    labour = 0
    for seed in range(33, 45):                              # child labour is ~30% of poor children: look across lives
        F = fx.sample(seed, {"sex": 0.0, "ses": 0.1})
        p = Person(F, seed, Circle(F, seed))
        p.society.s = dict(next(o for o in SOCIETIES["South Asia"] if o["name"] == "rural Bihar"))
        p.society.name = "rural Bihar"
        for age in range(8 * 12, 18 * 12):
            p.age = age
            labour += any("workshop" in h["text"] for h in p.society._customs(p, F))
    assert labour >= 1
    home = p.society.region
    p.age = 25 * 12
    p.economy._emigrate(p, F, "South Asia", [])
    assert p.society.region != home and p.society.name in {o["name"] for o in SOCIETIES[p.society.region]}


def test_m2_customs_imply_plausible_lifetime_shares():
    from vegalife.society import CUSTOMS
    life = lambda p, years: 1 - (1 - p) ** years
    for name, c in CUSTOMS.items():
        if c.get("gulf"):
            assert 0.03 <= life(c["gulf"], 18) <= 0.15, name          # men who ever work abroad
        if c.get("withdrawal"):
            assert life(c["withdrawal"] * 3, 25) <= 0.08, name        # even with the strongest push
    assert life(0.05, 7) <= 0.4                                         # child labour among poor children


def test_m2_caste_slights_only_for_lower_caste_lives():
    F = fx.sample(41)
    p = Person(F, 41, Circle(F, 41))
    p.society.s = dict(next(o for o in SOCIETIES["South Asia"] if o["name"] == "an Indian metro"))
    p.society.name = "an Indian metro"
    p.groups.caste = False
    for age in range(10 * 12, 60 * 12, 12):
        p.age = age
        p.society.step(p, F)
    assert p.society.counts.get("caste_slight", 0) == 0


def test_detail_transition_steps_do_not_block_each_other_and_women_work_abroad():
    from vegalife.society import S
    F = fx.sample(12, {"sex": 1.0})
    p = Person(F, 12, Circle(F, 12))
    idt = p.identity
    idt.trans, idt.kind, idt.identifies, idt.out, idt.rejected, idt.onset = True, "transgender", True, True, False, "puberty"
    idt.illegal = False
    p.society.s = S("no legal change", 1.0, equal=0.3)            # the law blocks a legal change of gender
    p.age = 25 * 12
    for _ in range(2400):
        idt._transition(p, F)
    assert "legal" not in idt.steps and "hormones" in idt.steps   # hormones still possible
    G = fx.sample(13, {"sex": 0.0})
    q = Person(G, 13, Circle(G, 13))
    q.society.s = dict(next(o for o in SOCIETIES["Southeast Asia"] if o["name"] == "Manila"), gulf=1.0)
    q.society.name = "Manila"
    q.age = 25 * 12
    out = q.society._customs(q, G)
    assert q.society.away_until > q.age and any("domestic worker" in h["text"] for h in out)


def test_detail_women_can_be_called_up_where_the_law_says():
    F = fx.sample(15, {"sex": 0.0})
    p = Person(F, 15, Circle(F, 15))
    p.society.s = dict(next(o for o in SOCIETIES["Nordic countries"] if o["name"] == "a Nordic city"), conscription_women=1.0)
    p.age = 18 * 12
    assert any(h["key"] == "conscription" for h in p.society.step(p, F))


def test_detail_generation_decides_whether_he_names_it():
    from vegalife.schooling import region_of
    share = {}
    for by in (0.0, 1.0):
        tot = named = 0
        for s in range(1500):
            F = fx.sample(s, {"birth_year": by})
            if region_of(F) != "North America":
                continue
            tot += 1
            p = Person(F, s, Circle(F, s))
            if not p.identity.queer:
                continue
            for age in range(10 * 12, 30 * 12 + 1):
                p.age = age
                p.identity.step(p, F)
            named += p.identity.identifies
        share[by] = named / max(1, tot)
    assert share[0.0] < 0.06 < share[1.0]                # Gallup 2025: 3% or less over 50, 23% under 30


def test_detail_he_makes_friends_as_an_adult_and_they_grow_closer():
    made = closer = 0
    for seed in range(300, 312):
        F = fx.sample(seed)
        p = Person(F, seed, Circle(F, seed))
        while p.alive and p.age < 40 * 12:
            p.step_month(F)
            p.happenings.clear()
        made += getattr(p.circle, "made", 0)
        closer += sum(f.closeness > 0.7 for f in p.circle.present(p.age))
    assert made >= 12 and closer >= 6                    # new friends after 18, and some close ones by 40
