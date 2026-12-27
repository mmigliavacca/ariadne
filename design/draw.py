"""Screens of the worn device and light signals of the relay, for docs/plans/sensors-and-user-experience.md.

Usage: python3 design/draw.py docs/plans/images [--words FILE]
The screens are drawn with the pixels of the real display, 400 x 240 in black and white, so what does not fit here
does not fit there. FILE is an optional JSON object with translations of the English words.
"""

import argparse
import json
from pathlib import Path

import matplotlib
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 400, 240
MARGIN = 10
FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
COLOURS = {"green": "#1a9850", "red": "#d7191c", "amber": "#f5a300", "blue": "#2166d1", "white": "#b9c4cc"}
SIGNALS = json.loads((Path(__file__).parent / "signals.json").read_text())


def font(size, bold=True):
    return ImageFont.truetype(str(FONTS / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)


class Screen:
    """One screen. Text that does not fit is an error."""

    def __init__(self, words=None, alarm=False):
        self.words, self.ink, self.paper = words or {}, int(alarm), int(not alarm)
        self.image = Image.new("1", (WIDTH, HEIGHT), self.paper)
        self.draw = ImageDraw.Draw(self.image)
        self.draw.fontmode = "1"

    def say(self, words):
        return self.words.get(words, words)

    def text(self, x, y, words, size, bold=True, right=False, width=None):
        words, room = self.say(words), width or WIDTH - 2 * MARGIN
        box = self.draw.textbbox((0, 0), words, font=font(size, bold))
        if box[2] > room:
            raise ValueError(f"{words!r} is {box[2]} pixels wide, over {room}")
        self.draw.text((WIDTH - x - box[2] if right else x, y), words, font=font(size, bold), fill=self.ink)

    def rule(self, y):
        self.draw.line((0, y, WIDTH, y), fill=self.ink, width=2)

    def top(self, link=2, seconds="base 6 s"):
        """Always there: links heard well, time to the entrance, own battery."""
        for k in range(2):
            self.draw.ellipse((MARGIN + 24 * k, 9, MARGIN + 18 + 24 * k, 27), outline=self.ink, width=2,
                              fill=self.ink if k < link else self.paper)
        self.text(64, 5, ("NO LINK", "WEAK", "GOOD")[link], 22, width=126)
        self.text(94, 5, seconds, 22, right=True, width=112)
        self.text(MARGIN, 5, "82%", 22, right=True, width=70)
        self.rule(38)

    def bottom(self, left, right=""):
        self.rule(204)
        self.text(MARGIN, 208, left, 22, bold=False, width=290 if right else None)
        self.text(MARGIN, 208, right, 22, bold=False, right=True, width=150)

    def big(self, y, words, size=50):
        self.text(MARGIN, y, words, size)


def placing(words, title, share):
    s = Screen(words)
    s.top()
    s.big(44, title, 46)
    s.draw.rectangle((MARGIN, 108, WIDTH - MARGIN, 136), outline=s.ink, width=2)
    s.draw.rectangle((MARGIN, 108, MARGIN + int((WIDTH - 2 * MARGIN) * share), 136), fill=s.ink)
    s.text(MARGIN, 142, "last relay 17", 22, bold=False, width=200)
    s.text(MARGIN, 142, "place", 22, bold=False, right=True, width=120)
    s.text(MARGIN, 172, "O2 20.9  CO 0  H2S 0  CH4 0", 22)
    s.bottom("team 4 of 4", "41 placed")
    return s.image


def place_now(words):
    s = Screen(words, alarm=True)
    s.big(8, "PLACE", 60)
    s.big(72, "A RELAY", 60)
    s.text(MARGIN, 142, "wait for the green light", 24)
    s.text(MARGIN, 171, "amber: back a few steps", 24)
    s.bottom("relay 23 is on")
    return s.image


def team(words):
    s = Screen(words)
    s.top()
    for k, (who, where, state) in enumerate((("P1", "relay 17", "you"), ("P2", "relay 17", "ok"), ("P3", "relay 9", "ok"),
                                              ("P4", "relay 9", "70 s ago"))):
        y = 44 + 39 * k
        s.text(MARGIN, y, who, 30, width=60)
        s.text(76, y + 4, where, 26, bold=False, width=150)
        s.text(MARGIN, y + 4, state, 26, right=True, width=160)
    s.bottom("41 relays to the exit", "14:32")
    return s.image


def take(words):
    s = Screen(words)
    s.top()
    s.big(44, "TAKE", 52)
    s.big(100, "RELAY 17", 52)
    s.text(MARGIN, 168, "everybody is here", 26, bold=False)
    s.bottom("then relay 9", "40 left")
    return s.image


def wait(words):
    s = Screen(words)
    s.top()
    s.big(44, "WAIT", 52)
    s.big(100, "P3 MISSING", 48)
    s.text(MARGIN, 168, "leave relay 17 where it is", 26, bold=False)
    s.bottom("relay 17 is the last", "41 left")
    return s.image


def put_back(words):
    s = Screen(words, alarm=True)
    s.big(8, "PUT RELAY 9", 50)
    s.big(68, "BACK", 60)
    s.text(MARGIN, 146, "relay 17 needs it", 28)
    s.text(MARGIN, 178, "P3 is still beyond it", 20, bold=False)
    s.bottom("stops when it is back")
    return s.image


def stop(words):
    s = Screen(words, alarm=True)
    s.big(8, "STOP", 60)
    s.big(76, "P4 IS BEHIND", 46)
    s.text(MARGIN, 146, "wait until P4 is near", 28)
    s.bottom("OK: P4 is here")
    return s.image


def alarm(words):
    s = Screen(words, alarm=True)
    s.big(12, "ALARM P3", 52)  # smaller, so that translations fit
    s.text(MARGIN, 82, "no movement", 34)
    s.text(MARGIN, 128, "near relay 9", 28)
    s.text(MARGIN, 164, "1 relay towards the exit", 26, bold=False)
    s.bottom("OK: I have seen it", "2 min")
    return s.image


def own_alarm(words):
    s = Screen(words, alarm=True)
    s.big(8, "ALARM SENT", 48)
    s.text(MARGIN, 76, "entrance: received", 32)
    s.text(MARGIN, 116, "at 14:32, after 5 s", 26, bold=False)
    s.text(MARGIN, 160, "stay near relay 17", 28)
    s.bottom("hold OK: cancel")
    return s.image


def evacuation(words):
    s = Screen(words, alarm=True)
    s.big(8, "GET OUT", 60)
    s.text(MARGIN, 82, "follow the green lights", 28)
    s.text(MARGIN, 124, "next: relay 9", 34)
    s.text(MARGIN, 168, "leave the relays in place", 26, bold=False)
    s.bottom("OK: I am going")
    return s.image


def no_link(words):
    s = Screen(words)
    s.top(link=0, seconds="base ---")
    s.big(44, "NO LINK", 52)
    s.big(104, "FOR 1:20", 40)
    s.text(MARGIN, 160, "go back towards relay 17", 24)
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
    """Four screens, two by two, each pixel twice as large."""
    gap, caption = 40, 56
    page = Image.new("RGB", (2 * 2 * WIDTH + 3 * gap, 2 * (2 * HEIGHT + caption + gap) + gap // 2), "white")
    draw = ImageDraw.Draw(page)
    for k, (name, screen) in enumerate(screens):
        x, y = gap + k % 2 * (2 * WIDTH + gap), gap // 2 + k // 2 * (2 * HEIGHT + caption + gap)
        draw.text((x, y), words.get(name, name), font=font(32), fill="#191919")
        page.paste(screen(words).resize((2 * WIDTH, 2 * HEIGHT), Image.NEAREST).convert("RGB"), (x, y + caption))
        draw.rectangle((x - 3, y + caption - 3, x + 2 * WIDTH + 2, y + caption + 2 * HEIGHT + 2), outline="#999999", width=3)
    return page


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
        sheet(screens, words).quantize(16).save(args.output / f"{name}.png")
    lights(words).quantize(32).save(args.output / "relay-lights.png")
    for signal in SIGNALS["relay"]:
        print(f"{signal['id']:12} {1000 * light_power_w(signal):5.1f} mW")


if __name__ == "__main__":
    main()
