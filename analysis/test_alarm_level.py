import math

import pytest

from alarm_level import A_WEIGHTS_DB, in_a_tunnel_db, in_the_open_db, third_octave_noise_db


def test_open_air_loses_20_db_in_ten_times_the_distance():
    assert in_the_open_db(95, 1, 10) == pytest.approx(75)


def test_tunnel_equals_open_air_where_the_sphere_has_the_area_of_the_two_ways():
    distance_m = math.sqrt(2 * 3 / (4 * math.pi))
    assert in_a_tunnel_db(95, 0.3, 3) == pytest.approx(in_the_open_db(95, 0.3, distance_m))


def test_bands_of_the_noise_add_up_to_its_level():
    band_db = third_octave_noise_db(80)
    assert 10 * math.log10(sum(10 ** ((band_db + a) / 10) for a in A_WEIGHTS_DB)) == pytest.approx(80)
