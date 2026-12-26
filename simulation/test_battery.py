from pathlib import Path

import pytest

from battery import average_power_w, use_of_time
from collecting import line
from run import load
from turns import BASE, PEOPLE

ROOT = Path(__file__).parents[1]


@pytest.fixture
def cfg(monkeypatch):
    monkeypatch.chdir(ROOT)
    cfg = load("simulation/battery.json")
    cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    return cfg


def test_a_radio_that_only_listens(cfg):
    radio = cfg["radios"]["LoRa 2.4 GHz SF7/812"]
    watts = average_power_w(cfg, [radio], [0.0], 1.0, 1.0, [])
    assert watts == pytest.approx((0.027 + 0.010) / 0.85)


def test_time_on_air_by_hand(cfg):
    """Two relays and one person: the relay with the person sends once out and once back."""
    radio = cfg["radios"]["LoRa 2.4 GHz SF7/812"]
    round_s, sending_s, listening_s = use_of_time(cfg, [radio], line(2, 1))
    assert sending_s[2][0] == pytest.approx(0.0150 + 0.0260, abs=2e-4)
    assert sending_s[PEOPLE[0]][0] == pytest.approx(0.0260, abs=1e-4)
    # out from 0, 1, 2 and back from the person, 2, 1, 0 and the free turn
    assert round_s == pytest.approx(3 * 0.0170 + 5 * 0.0280, abs=5e-4)
    assert max(listening_s.values()) <= round_s and set(listening_s) == {BASE, 1, 2, PEOPLE[0]}


def test_the_airtime_rule_holds(cfg):
    radio = cfg["radios"]["FSK 869.5 MHz 50 kbit/s"]
    round_s, sending_s, _ = use_of_time(cfg, [radio], line(5, 10))
    assert max(s[0] for s in sending_s.values()) / round_s == pytest.approx(0.08)
