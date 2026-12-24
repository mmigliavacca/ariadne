import pytest

from tunnel_loss import antenna_loss_db, wall_loss_db_per_m


@pytest.mark.parametrize("mhz, published_db", [
    (415, 15.2), (1000, 22.9), (2000, 28.9), (3000, 32.4), (4000, 35.0)])
def test_antenna_loss_matches_emslie_table_iv(mhz, published_db):
    # 14 ft x 7 ft tunnel
    assert antenna_loss_db(mhz * 1e6, 4.267, 2.134) == pytest.approx(published_db, abs=0.2)


@pytest.mark.parametrize("mhz, polarisation, measured_db_per_100m", [
    (915, "vertical", 14.16), (915, "horizontal", 25.06),
    (2450, "vertical", 2.03), (2450, "horizontal", 3.67)])
def test_wall_loss_matches_measured_concrete_tunnel(mhz, polarisation, measured_db_per_100m):
    slope = 100 * wall_loss_db_per_m(mhz * 1e6, 1.8, 2.35, 8.9, polarisation)
    assert slope == pytest.approx(measured_db_per_100m, rel=0.1)


def test_square_tunnel_has_no_preferred_polarisation():
    assert wall_loss_db_per_m(1e9, 2, 2, 5, "vertical") == pytest.approx(
        wall_loss_db_per_m(1e9, 2, 2, 5, "horizontal"))
