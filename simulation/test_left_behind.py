import numpy as np
import pytest

from left_behind import Device, Shadows, longest_gap_s


def test_the_warning_waits_and_stops_the_same_way():
    device = Device({"warn_s": 2, "warn_rounds": 2})
    seen = []
    for k, missing in enumerate([1, 0, 1, 1, 1, 0, 1, 0, 0, 0]):
        device.update(bool(missing), time_s=float(k), round_now=k)
        seen.append(device.on)
    assert seen == [False, False, False, False, True, True, True, True, True, False]


def test_shadows_change_with_the_distance():
    shadows = Shadows(np.random.default_rng(1), distance_m=5)
    def draw(moved_m):
        shadows.start(moved_m)
        return shadows.standard_normal((40000,))
    first, same, near = draw(0), draw(0), draw(5)
    assert np.array_equal(first, same)
    assert np.corrcoef(first, near)[0, 1] == pytest.approx(np.exp(-1), abs=0.02)
    assert near.std() == pytest.approx(1, abs=0.02)


def test_longest_gap():
    assert longest_gap_s([]) == 0
    assert longest_gap_s([(0, 2), (2, 2), (10, 3)]) == 4
