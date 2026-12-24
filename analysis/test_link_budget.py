import pytest

from link_budget import interpolate_log, lora_airtime_s, points, usable_distance_m


def test_lora_airtime_matches_hand_calculation():
    # SF7, 125 kHz, 20 bytes: 12.25 preamble symbols and 43 payload symbols of 1.024 ms
    assert lora_airtime_s(20, 7, 125e3) == pytest.approx(56.576e-3)


def test_interpolation_returns_the_measured_points():
    points = {"915": 40, "2450": 56}
    assert interpolate_log(915e6, points) == pytest.approx(40)
    assert interpolate_log(2450e6, points) == pytest.approx(56)


def test_distance_uses_the_whole_budget_and_never_goes_negative():
    assert usable_distance_m(50, 0.25) == pytest.approx(200)
    assert usable_distance_m(-5, 0.25) == 0


def test_points_follow_the_limits():
    assert [points(v, [20, 50, 100], True) for v in (10, 50, 90, 101)] == [3, 2, 1, 0]
    assert [points(v, [72, 24, 12], False) for v in (80, 24, 13, 5)] == [3, 2, 1, 0]
