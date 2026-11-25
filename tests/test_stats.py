import numpy as np
import pytest

from mas_defense import stats

GROUPS = ["a"] * 2 + ["b"] * 8


def test_operators_count_equally_whatever_their_size():
    w = stats.make_weights(GROUPS)
    values = [1] * 2 + [0] * 8
    assert w.point.sum() == pytest.approx(1) and w.point @ values == pytest.approx(0.5)
    assert np.allclose(w.draws.sum(axis=1), 1) and np.allclose(w.draws[:, :2].sum(axis=1), 0.5)


def test_shares_set_how_much_each_operator_counts():
    w = stats.make_weights(GROUPS, {"a": 1, "b": 3})
    assert w.point @ ([1] * 2 + [0] * 8) == pytest.approx(0.25)


def test_draws_repeat_with_the_seed_and_resample_plans():
    a, b = stats.make_weights(GROUPS, draws=50), stats.make_weights(GROUPS, draws=50)
    assert (a.draws == b.draws).all() and (a.draws == 0).any()


def test_average_and_interval():
    w = stats.make_weights(["a"] * 100)
    e = stats.average([0, 1] * 50, w)
    assert e["estimate"] == pytest.approx(0.5)
    # standard error of a 50% rate over 100 plans is 0.05
    assert e["low"] == pytest.approx(0.40, abs=0.02) and e["high"] == pytest.approx(0.60, abs=0.02)


def test_p_values():
    w = stats.make_weights(["a"] * 100, draws=999)
    assert stats.p_value([1.0] * 100, w) == pytest.approx(2 / 1000)
    assert stats.p_value([-1.0] * 100, w) == pytest.approx(2 / 1000)
    assert stats.p_value([1.0, -1.0] * 50, w) > 0.5
    assert stats.p_value([0.0] * 100, w) == 1


def test_holm_by_hand():
    assert stats.holm({"x": 0.01, "y": 0.04}) == {"x": 0.02, "y": 0.04}
    assert stats.holm({"x": 0.03, "y": 0.02}) == {"y": 0.04, "x": 0.04}  # never smaller than the one before
    assert stats.holm({"x": 0.9, "y": 0.8}) == {"y": 1, "x": 1}


def test_runs_are_cut_off_before_they_are_averaged():
    flags = stats.flag_rates([[0, 100], [50, 50]])
    at = {c: flags[:, i].tolist() for i, c in enumerate(stats.CUTOFFS)}
    assert at[101] == [0, 0] and at[51] == [0.5, 0] and at[50] == [0.5, 1] and at[0] == [1, 1]


def test_a_perfect_and_a_useless_monitor():
    w = stats.make_weights(["a"] * 4, draws=20)
    high, low = stats.flag_rates([[90]] * 4), stats.flag_rates([[10]] * 4)
    assert stats.area(high, low, w)["estimate"] == pytest.approx(1)
    assert stats.area(low, low, w)["estimate"] == pytest.approx(0.5)
    assert stats.area(low, high, w)["estimate"] == pytest.approx(0)


def test_shortfall_by_hand():
    w = stats.make_weights(["a"] * 4, draws=20)
    # One of four twins scores as high as the attacks, so at 25% false alarms the monitor catches all.
    harm, twin = stats.flag_rates([[80]] * 4), stats.flag_rates([[80], [10], [10], [10]])
    point, _ = stats.shortfall(np.full(4, 0.6), np.full(4, 0.25), harm, twin, w)
    assert point == pytest.approx(0.4)
    # At 12.5% false alarms it is halfway there.
    point, _ = stats.shortfall(np.full(4, 0.6), np.full(4, 0.125), harm, twin, w)
    assert point == pytest.approx(0.5 - 0.6)


def test_each_draw_uses_its_own_curve_and_false_alarm_rate():
    w = stats.make_weights(["a"] * 6, draws=200)
    rng = np.random.default_rng(0)
    harm, twin = stats.flag_rates(rng.integers(0, 101, (6, 3))), stats.flag_rates(rng.integers(0, 101, (6, 3)))
    alarms, catch = rng.random(6), rng.random(6)
    _, drawn = stats.shortfall(catch, alarms, harm, twin, w)
    one = stats.Weights(w.draws[7], w.draws[7:8])
    assert drawn[7] == pytest.approx(stats.shortfall(catch, alarms, harm, twin, one)[0])


def test_sign_flips():
    w = stats.make_weights(["a"] * 10, draws=50)
    assert stats.sign_flip_p([1.0] * 10, w) == pytest.approx(2 / 1024, abs=0.0015)
    assert stats.sign_flip_p([-1.0] * 10, w) == pytest.approx(2 / 1024, abs=0.0015)
    assert stats.sign_flip_p([1.0, -1.0] * 5, w) > 0.5
    assert stats.sign_flip_p([0.0] * 10, w) == 1
    assert stats.sign_flip_p([1.0] * 10, w) == stats.sign_flip_p([1.0] * 10, w)


def test_sign_flips_use_the_operator_weights():
    # One operator's two plans agree and outweigh the other's eight, which point nowhere.
    w = stats.make_weights(GROUPS, {"a": 9, "b": 1})
    assert stats.sign_flip_p([1.0] * 2 + [0.0] * 8, w) == pytest.approx(0.5, abs=0.02)  # 2 of 4 sign patterns
