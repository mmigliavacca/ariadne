import json
from pathlib import Path

import pytest

from cave import level_change_db, slope_db_per_m

CFG = json.loads((Path(__file__).parent / "cave.json").read_text())


def test_slope_ignores_what_comes_before_the_start():
    distance = list(range(1, 31))
    loss = [90 if d < 10 else 40 + 1.5 * d for d in distance]
    assert slope_db_per_m(distance, loss, 10)[0] == pytest.approx(1.5)


def test_level_change_across_a_step():
    curve = {"distance_m": list(range(1, 21)), "loss_db": [50] * 10 + [62] * 10}
    assert level_change_db(curve, [5, 8], [12, 15]) == pytest.approx(12)


def test_every_measured_distance_has_a_loss():
    for cave in (CFG["straight_cave"], CFG["bends"]):
        for curve in cave["measured"].values():
            assert len(curve["distance_m"]) == len(curve["loss_db"])
