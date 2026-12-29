from itertools import combinations

import pytest

from PIL import Image

from draw import HEIGHT, OLED, SHEETS, SIGNALS, WIDTH, Screen, contrast, display_power_w, light_power_w, lit, lit_share


def rhythm(signal):
    return signal["period_s"], tuple(map(tuple, signal["flashes_s"]))


def test_signals_can_be_told_apart_without_colours():
    for a, b in combinations(SIGNALS["relay"], 2):
        assert rhythm(a) != rhythm(b), (a["id"], b["id"])


def test_no_light_flashes_more_than_three_times_a_second():
    for signal in SIGNALS["relay"]:
        assert len(signal["flashes_s"]) / signal["period_s"] <= 3


def test_the_evacuation_light_runs_towards_the_exit():
    signal = next(s for s in SIGNALS["relay"] if "wave_s" in s)
    first = [lit(signal, k * signal["wave_s"])[0][0] for k in range(3)]
    assert first == sorted(first) and first[0] < first[-1]


def test_every_screen_fits_the_display():
    for screens in SHEETS.values():
        for _, screen in screens:
            assert screen({}).size == (WIDTH, HEIGHT)


def test_words_that_do_not_fit_are_an_error():
    with pytest.raises(ValueError):
        Screen().text(0, 0, "far too many words for one line", 60)


def test_power_of_a_light_always_on():
    assert light_power_w({"period_s": 1, "flashes_s": [[0, 1]]}) == pytest.approx(0.066)


def test_light_of_a_white_a_black_and_a_red_screen():
    for colour, share in (("white", 1), ("black", 0), ("#ff0000", 1 / 3)):
        assert lit_share(Image.new("RGB", (10, 10), colour)) == pytest.approx(share)


def test_power_of_the_display():
    assert display_power_w(0, 800) == pytest.approx(OLED["driver_w"])
    assert display_power_w(1, OLED["white_cd_m2"]) == pytest.approx(OLED["driver_w"] + OLED["white_w"])


def test_screens_stay_mostly_dark():
    for screens in SHEETS.values():
        for name, screen in screens:
            assert lit_share(screen({})) < 0.45, name


def test_contrast_falls_under_a_lamp():
    assert contrast(800, 1) > contrast(800, 6000) > contrast(100, 6000) > 1
