"""Screens of the worn device and light signals of the relay, for docs/plans/sensors-and-user-experience.md.

Usage: python3 design/draw.py docs/plans/images [--words FILE]
The screens have the pixels of the OLED taken as reference, 600 x 450 in colour, so what does not fit here does not
fit there. FILE is an optional JSON object with translations of the English words.
It also prints how much of each screen is lit, and the power that takes. See docs/decisions/0019-oled-display.md.
"""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 600, 450
PIXEL_MM = 0.0816
MARGIN = 15
FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
COLOURS = {"green": "#1a9850", "red": "#d7191c", "amber": "#f5a300", "blue": "#2166d1", "white": "#b9c4cc"}
INKS = {"white": "#ffffff", "green": "#2fd06f", "amber": "#ffb000", "red": "#ff4b3e"}  # on black
BANDS = {"white": ("#ffffff", "#000000"), "blue": ("#1f6fe5", "#ffffff"), "amber": ("#ffb000", "#000000"),
         "red": ("#d7191c", "#ffffff")}  # background and ink
SIGNALS = json.loads((Path(__file__).parent / "signals.json").read_text())
OLED = json.loads((Path(__file__).parent / "oled.json").read_text())


def font(size, bold=True):
    return ImageFont.truetype(str(FONTS / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)


class Screen:
    """One screen, dark except for the words. Text that does not fit is an error."""

    def __init__(self, words=None):
        self.words = words or {}
        self.image = Image.new("RGB", (WIDTH, HEIGHT), "black")
        self.draw = ImageDraw.Draw(self.image)

    def say(self, words):
        return self.words.get(words, words)

    def width(self, words, size, bold=True):
        return self.draw.textbbox((0, 0), self.say(words), font=font(size, bold))[2]

    def text(self, x, y, words, size, bold=True, right=False, width=None, ink="white"):
        room, needs = width or WIDTH - 2 * MARGIN, self.width(words, size, bold)
        if needs > room:
            raise ValueError(f"{self.say(words)!r} is {needs} pixels wide, over {room}")
        self.draw.text((WIDTH - x - needs if right else x, y), self.say(words), font=font(size, bold),
                       fill=INKS.get(ink, ink))

    def rule(self, y):
        self.draw.line((0, y, WIDTH, y), fill="#5a5a5a", width=2)

    def top(self, link=2, seconds="base 6 s"):
        """Always there: links heard well, time to the entrance, own battery."""
        ink = ("red", "amber", "green")[link]
        for k in range(2):
            self.draw.ellipse((MARGIN + 36 * k, 14, MARGIN + 28 + 36 * k, 42), outline=INKS[ink], width=3,
                              fill=INKS[ink] if k < link else None)
        self.text(94, 8, ("NO LINK", "WEAK", "GOOD")[link], 33, width=190, ink=ink)
        self.text(140, 8, seconds, 33, right=True, width=168)
        self.text(MARGIN, 8, "82%", 33, right=True, width=105)
        self.rule(58)

    def bottom(self, left, right=""):
        self.rule(394)
        self.text(MARGIN, 402, left, 33, bold=False, width=435 if right else None)
        self.text(MARGIN, 402, right, 33, bold=False, right=True, width=225)

    def big(self, y, lines, most=96, ink="white"):
        """The words that matter, all of one size, as large as fits. Returns where they end."""
        size = next((s for s in range(most, 59, -2) if all(self.width(w, s) <= WIDTH - 2 * MARGIN for w in lines)), None)
        if size is None:
            raise ValueError(f"{[self.say(w) for w in lines]} do not fit in capitals of 3.5 mm")
        for k, line in enumerate(lines):
            self.text(MARGIN, y + round(1.1 * size * k), line, size, ink=ink)
        return y + round(1.1 * size * len(lines)) + 14

    def band(self, colour, lines, y=0, most=96):
        """The same on a coloured background."""
        paper, ink = BANDS[colour]
        end = self.big(y + 6, lines, most)
        self.draw.rectangle((0, y, WIDTH, end), fill=paper)
        self.big(y + 6, lines, most, ink)
        return end


def placing(words, title, share):
    s = Screen(words)
    s.top()
    s.big(70, [title], 84)
    s.draw.rectangle((MARGIN, 182, WIDTH - MARGIN, 230), outline=INKS["white"], width=3)
    s.draw.rectangle((MARGIN, 182, MARGIN + int((WIDTH - 2 * MARGIN) * share), 230), fill=INKS["white"])
    s.text(MARGIN, 240, "last relay 17", 33, bold=False, width=300)
    s.text(MARGIN, 240, "place", 33, bold=False, right=True, width=180)
    s.text(MARGIN, 322, "O2 20.9  CO 0  H2S 0  CH4 0", 33)
    s.bottom("team 4 of 4", "41 placed")
    return s.image


def place_now(words):
    s = Screen(words)
    y = s.band("white", ["PLACE", "A RELAY"])
    s.text(MARGIN, y + 22, "wait for the green light", 38, ink="green")
    s.text(MARGIN, y + 82, "amber: back a few steps", 36, ink="amber")
    s.bottom("relay 23 is on")
    return s.image


def team(words):
    s = Screen(words)
    s.top()
    for k, (who, where, state) in enumerate((("P1", "relay 17", "you"), ("P2", "relay 17", "ok"), ("P3", "relay 9", "ok"),
                                              ("P4", "relay 9", "70 s ago"))):
        y, ink = 72 + 78 * k, "amber" if k == 3 else "white"
        s.text(MARGIN, y, who, 48, width=90, ink=ink)
        s.text(120, y + 7, where, 40, bold=False, width=225, ink=ink)
        s.text(MARGIN, y + 7, state, 40, right=True, width=230, ink=ink)
    s.bottom("41 relays to the exit", "14:32")
    return s.image


def take(words):
    s = Screen(words)
    s.top()
    y = s.band("blue", ["TAKE", "RELAY 17"], 60)
    s.text(MARGIN, y + 20, "everybody is here", 40, bold=False)
    s.bottom("then relay 9", "40 left")
    return s.image


def wait(words):
    s = Screen(words)
    s.top()
    y = s.big(70, ["WAIT", "P3 MISSING"], ink="amber")
    s.text(MARGIN, y + 20, "leave relay 17 where it is", 40, bold=False)
    s.bottom("relay 17 is the last", "41 left")
    return s.image


def put_back(words):
    s = Screen(words)
    y = s.band("red", ["PUT BACK", "RELAY 9"])
    s.text(MARGIN, y + 24, "relay 17 needs it", 44)
    s.text(MARGIN, y + 88, "P3 is still beyond it", 38, bold=False)
    s.bottom("stops when it is back")
    return s.image


def stop(words):
    s = Screen(words)
    y = s.band("amber", ["STOP", "P4 IS BEHIND"])
    s.text(MARGIN, y + 34, "wait until P4 is near", 42)
    s.bottom("OK: P4 is here")
    return s.image


def alarm(words):
    s = Screen(words)
    y = s.band("red", ["ALARM P3"])
    s.text(MARGIN, y + 26, "no movement", 54)
    s.text(MARGIN, y + 114, "near relay 9", 46)
    s.text(MARGIN, y + 184, "1 relay towards the exit", 40, bold=False)
    s.bottom("OK: I have seen it", "2 min")
    return s.image


def own_alarm(words):
    s = Screen(words)
    y = s.band("red", ["ALARM SENT"])
    s.text(MARGIN, y + 26, "entrance: received", 48, ink="green")
    s.text(MARGIN, y + 98, "at 14:32, after 5 s", 40, bold=False)
    s.text(MARGIN, y + 184, "stay near relay 17", 46)
    s.bottom("hold OK: cancel")
    return s.image


def evacuation(words):
    s = Screen(words)
    y = s.band("red", ["GET OUT"])
    s.text(MARGIN, y + 26, "follow the green lights", 42, ink="green")
    s.text(MARGIN, y + 98, "next: relay 9", 54)
    s.text(MARGIN, y + 184, "leave the relays in place", 38, bold=False)
    s.bottom("OK: I am going")
    return s.image


def no_link(words):
    s = Screen(words)
    s.top(link=0, seconds="base ---")
    y = s.big(70, ["NO LINK", "FOR 1:20"], ink="red")
    s.text(MARGIN, y + 24, "go back towards relay 17", 38)
    s.bottom("alarms wait and repeat")
    return s.image


SHEETS = {
    "screens-walking-in": (("Go on", lambda w: placing(w, "GO ON", 0.45)), ("Get ready", lambda w: placing(w, "GET READY", 0.86)),
                           ("Place now", place_now), ("The team, with the button NEXT", team)),
    "screens-coming-back": (("The relay can be taken", take), ("Not yet", wait),
                            ("A relay was taken too early", put_back), ("Somebody stays behind", stop)),
    "screens-emergency": (("Alarm of a teammate", alarm), ("My own alarm", own_alarm),
                          ("Evacuation", evacuation), ("No contact", no_link)),
}


def sheet(screens, words):
    """Four screens, two by two, pixel by pixel."""
    gap, caption = 40, 48
    page = Image.new("RGB", (2 * WIDTH + 3 * gap, 2 * (HEIGHT + caption + gap) + gap // 2), "white")
    draw = ImageDraw.Draw(page)
    for k, (name, screen) in enumerate(screens):
        x, y = gap + k % 2 * (WIDTH + gap), gap // 2 + k // 2 * (HEIGHT + caption + gap)
        draw.text((x, y), words.get(name, name), font=font(26), fill="#191919")
        page.paste(screen(words), (x, y + caption))
        draw.rectangle((x - 2, y + caption - 2, x + WIDTH + 1, y + caption + HEIGHT + 1), outline="#999999", width=2)
    return page


def lit_share(image):
    """Light of a screen over that of a white one. Pixels are taken from sRGB to light, and the three colours are
    assumed to cost the same."""
    return float(np.mean((np.asarray(image) / 255) ** 2.2))


def display_power_w(share, luminance_cd_m2):
    """While the display is on, before the losses of the converter."""
    return OLED["driver_w"] + OLED["white_w"] * share * luminance_cd_m2 / OLED["white_cd_m2"]


def contrast(luminance_cd_m2, lamp_lx):
    """White over black under a lamp, if all that the glass and the panel reflect reached the eye."""
    reflected = OLED["reflectance"] * lamp_lx / np.pi
    return (luminance_cd_m2 + reflected) / reflected


def lit(signal, seconds, window_s=5.0):
    """When the light is on in the window, with the signal starting after some seconds."""
    period, spans = signal["period_s"], []
    for turn in range(-1, int(window_s / period) + 1):
        for start, end in signal["flashes_s"]:
            on, off = max(start + turn * period + seconds, 0), min(end + turn * period + seconds, window_s)
            if off > on:
                spans.append((on, off))
    return spans


def light_power_w(signal):
    on_s = sum(end - start for start, end in signal["flashes_s"])
    return SIGNALS["led_current_a"] * SIGNALS["led_voltage_v"] * on_s / signal["period_s"]


def lights(words):
    """Each signal of the relay in 5 seconds."""
    rows = []
    for signal in SIGNALS["relay"]:
        name = words.get(signal["name"], signal["name"])
        if "wave_s" in signal:
            rows += [(name if k == 0 else "", signal, k * signal["wave_s"], words.get(where, where))
                     for k, where in enumerate(("far relay", "middle relay", "near the exit"))]
        else:
            rows.append((name, signal, 0, ""))
    row_px, left, scale, top = 58, 980, 150, 70
    page = Image.new("RGB", (left + 5 * scale + 40, top + row_px * len(rows) + 20), "white")
    draw = ImageDraw.Draw(page)
    for second in range(6):
        x = left + second * scale
        draw.line((x, top - 12, x, top + row_px * len(rows)), fill="#dddddd", width=2)
        draw.text((x, top - 34), f"{second} s", font=font(24, False), fill="#666666", anchor="mm")
    for k, (name, signal, seconds, where) in enumerate(rows):
        y = top + k * row_px
        draw.text((20, y + row_px // 2), name, font=font(28), fill="#191919", anchor="lm")
        draw.text((left - 20, y + row_px // 2), where, font=font(24, False), fill="#666666", anchor="rm")
        for on, off in lit(signal, seconds):
            draw.rectangle((left + on * scale, y + 8, left + off * scale, y + row_px - 8), fill=COLOURS[signal["colour"]])
    return page


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--words", type=Path)
    args = parser.parse_args()
    words = json.loads(args.words.read_text()) if args.words else {}
    for name, screens in SHEETS.items():
        sheet(screens, words).quantize(64).save(args.output / f"{name}.png")
    lights(words).quantize(32).save(args.output / "relay-lights.png")
    for signal in SIGNALS["relay"]:
        print(f"{signal['id']:12} {1000 * light_power_w(signal):5.1f} mW")
    shares = {name: lit_share(screen(words)) for screens in SHEETS.values() for name, screen in screens}
    for name, share in shares.items():
        print(f"{name:32} {100 * share:4.1f} % lit, {1000 * display_power_w(share, 100):3.0f} mW at 100 cd/m2, "
              f"{1000 * display_power_w(share, OLED['white_cd_m2']):3.0f} mW at full brightness")
    for luminance in (100, 300, OLED["white_cd_m2"]):
        print(f"{luminance} cd/m2: contrast {contrast(luminance, OLED['lamp_lx']):.1f} in the centre of a cap lamp")


if __name__ == "__main__":
    main()
