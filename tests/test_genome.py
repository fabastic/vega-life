"""Round 4, steps 1 and 2: genes and heritable traits."""
import random
import statistics as st

from vegalife import factors as fx
from vegalife import traits
from vegalife.genome import TRAITS, Genome, twin_correlations
from vegalife.people import Circle
from vegalife.world import Person


def corr(a, b):
    return st.correlation(a, b)


def test_twins_resemble_as_falconer_says():
    for t in ("height", "religiosity", "openness"):
        h2, c2, _ = TRAITS[t]
        mz, dz = twin_correlations(t, 4000, 3)
        assert abs(mz - (h2 + c2)) < 0.05 and abs(dz - (h2 / 2 + c2)) < 0.05


def test_parents_and_siblings_share_half_the_genes():
    rng = random.Random(1)
    me, sib, mid = [], [], []
    for s in range(3000):
        g = Genome(None, s)
        me.append(g.g["height"])
        sib.append(g.sibling(rng)["height"])
        mid.append((g.mother["height"] + g.father["height"]) / 2)
    assert 0.44 < corr(me, sib) < 0.56
    assert abs(st.pvariance(me) - 1) < 0.08


def test_seeded_traits_keep_their_values_and_genes_follow_them():
    zs, gs = [], []
    for s in range(1500):
        F = fx.sample(s)
        g = Genome(F, s)
        zs.append((F["trait_openness"] - 0.5) / 0.18)
        assert abs(g.z("openness") - zs[-1]) < 1e-12           # what the seed made him, unchanged
        gs.append(g.g["openness"])
    assert 0.55 < corr(zs, gs) < 0.72            # sqrt(0.4) about 0.63


def test_a_child_takes_after_him():
    rng = random.Random(2)
    a, b = [], []
    for s in range(2000):
        g = Genome(None, s)
        a.append(g.g["iq"])
        b.append(g.child(rng)["iq"])
    assert 0.44 < corr(a, b) < 0.56


def test_traits_are_centred_and_feed_his_life():
    F = fx.sample(5)
    p = Person(F, 5, Circle(F, 5))
    assert p.genome is not None
    pushes = [traits.moral_push(Person(fx.sample(s), s, None)) for s in range(300)]
    assert abs(st.mean(pushes)) < 0.01
    assert set(traits.to_json(p)) >= {"honesty_humility", "sensation_seeking", "unused"}


def test_religiosity_genes_show_only_from_adolescence():
    p = Person(fx.sample(5), 5, None)
    g = p.genome
    g.family["religiosity"], g.g["religiosity"], g.own["religiosity"] = 1.0, -1.0, 0.0
    p.age = 5 * 12
    child = traits.z(p, "religiosity")
    p.age = 30 * 12
    adult = traits.z(p, "religiosity")
    assert child > 0 > adult


def test_old_saved_genome_gains_new_traits():
    g = Genome(None, 1)
    state = {k: {t: v for t, v in d.items() if t != "height"} if isinstance(d, dict) else d
             for k, d in g.__dict__.items()}
    old = Genome.__new__(Genome)
    old.__setstate__(state)
    assert old.z("height") == 0.0
