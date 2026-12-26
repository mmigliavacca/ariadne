"""Diagrams of the protocol, drawn from the same code that gives the turns and the messages.

Usage: python3 simulation/draw_protocol.py docs/plans/images
"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from messages import kinds
from turns import BASE, RelayMap

WIDTH = 480
COLOURS = {"ink": "#191919", "quiet": "#666666", "rule": "#e7e7e7", "axis": "#999999", "out": "#257de0",
           "back": "#c2500f", "apart": "#6a4ce2", "surface": "#ffffff", "tint": "#f1f1f1", "bad": "#dc3c3d"}
OUT_FIELDS = [("Header", 8), ("Presence", 15), ("3", 2), ("4", 2), ("Change", 4), ("6", 1), ("7", 2),
              ("Not online", 15), ("9", 1), ("Check code", 8)]
BACK_FIELDS = [("Header", 8), ("Presence", 15), ("3", 2), ("4", 2), ("Change", 4), ("6", 1), ("7", 2), ("8", 2),
               ("Status of one person", 24),
               ("Status of a second person", 24), ("Status of a third person", 24), ("Report", 4), ("Check code", 8)]


class Drawing:
    """Shapes in a list, so that they can be written in more than one format."""

    def __init__(self, name, title):
        self.name, self.title, self.items, self.height = name, title, [], 0
        for i, line in enumerate(title.split("\n")):
            self.text(16, 26 + 20 * i, line, size=16, bold=True, anchor="start")

    def rect(self, x, y, w, h, fill="none", stroke="none", opacity=1.0, dashed=False, radius=5):
        self.items.append(("rect", dict(x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, opacity=opacity,
                                        dashed=dashed, radius=radius)))
        self.height = max(self.height, y + h)

    def line(self, x1, y1, x2, y2, stroke="axis", width=1.5, dashed=False):
        self.items.append(("line", dict(x1=x1, y1=y1, x2=x2, y2=y2, stroke=stroke, width=width, dashed=dashed)))

    def text(self, x, y, words, size=13, bold=False, fill="ink", anchor="middle"):
        self.items.append(("text", dict(x=x, y=y, words=words, size=size, bold=bold, fill=fill, anchor=anchor)))
        self.height = max(self.height, y + 4)

    def svg(self):
        height = self.height + 16
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height:g}" width="{WIDTH * 1.4:g}" '
                 f'role="img" font-family="sans-serif">', f"<title>{escape(self.title)}</title>",
                 f'<rect width="{WIDTH}" height="{height:g}" fill="{COLOURS["surface"]}"/>']
        for kind, a in self.items:
            dash = ' stroke-dasharray="4 3"' if a.get("dashed") else ""
            if kind == "rect":
                fill, stroke = (COLOURS.get(a[k], "none") for k in ("fill", "stroke"))
                parts.append(f'<rect x="{a["x"]:g}" y="{a["y"]:g}" width="{a["w"]:g}" height="{a["h"]:g}" '
                             f'rx="{a["radius"]}" fill="{fill}" fill-opacity="{a["opacity"]}" '
                             f'stroke="{stroke}"{dash}/>')
            elif kind == "line":
                parts.append(f'<line x1="{a["x1"]:g}" y1="{a["y1"]:g}" x2="{a["x2"]:g}" y2="{a["y2"]:g}" '
                             f'stroke="{COLOURS[a["stroke"]]}" stroke-width="{a["width"]}"{dash}/>')
            else:
                weight = ' font-weight="600"' if a["bold"] else ""
                parts.append(f'<text x="{a["x"]:g}" y="{a["y"]:g}" font-size="{a["size"]}"{weight} '
                             f'text-anchor="{a["anchor"]}" fill="{COLOURS[a["fill"]]}">{escape(a["words"])}</text>')
        return "\n".join([*parts, "</svg>", ""])


def tree(*branches):
    """A map from branches such as "E R1 R2", each starting from a node already placed. Returns map and names."""
    relay_map, number = RelayMap(), {"E": BASE}
    for branch in branches:
        names = branch.split()
        for before, name in zip(names, names[1:]):
            number[name] = len(number)
            relay_map.add(number[name], number[before])
    return relay_map, {n: name for name, n in number.items()}


def draw_map(drawing, y, relay_map, names, lost, apart):
    """The network as a tree: distance from the entrance to the right, branches downwards."""
    place, rows = {}, 0

    def depth(node):
        return 0 if node == BASE else 1 + depth(relay_map.parent[node])

    step = min(56, (WIDTH - 72) / max(map(depth, relay_map.parent)))

    def put(node, x):
        nonlocal rows
        children = relay_map.children[node]
        place[node] = x, y + 17 + 42 * rows
        for i, child in enumerate(children):
            rows += i > 0
            put(child, x + step)

    put(BASE, 36)
    for node, parent in relay_map.parent.items():
        if parent is not None:
            (x1, y1), (x2, y2) = place[parent], place[node]
            broken = node in lost or parent in lost
            if y1 != y2:
                drawing.line(x1, y1, x1, y2, dashed=broken)
            drawing.line(x1, y2, x2, y2, dashed=broken)
    for node, (x, row) in place.items():
        person = names[node].startswith("P")
        colour = "bad" if node in lost else "apart" if node in apart else "axis"
        drawing.rect(x - 17, row - 14, 34, 28, "surface", colour, dashed=node in lost, radius=14 if person else 5)
        drawing.text(x, row + 4.5, names[node], bold=not person, fill="bad" if node in lost else "ink")
    return y + 34 + 42 * rows


def turn_grid(name, title, branches, lost=(), apart=(), notes=()):
    """One column for each node and one row for each turn, from the first at the top."""
    drawing = Drawing(name, title)
    relay_map, names = tree(*branches)
    number = {v: k for k, v in names.items()}
    lost, apart = {number[n] for n in lost}, {number[n] for n in apart}
    y = draw_map(drawing, 40 + 20 * title.count("\n"), relay_map, names, lost, apart) + 24
    legend = [("out", "→", "out, 58 B"), ("back", "←", "back, 120 B")]
    if apart:
        legend.append(("apart", "", "with its own time"))
    elif lost:
        legend.append(("bad", "×", "silent"))
    x = 16
    for colour, sign, words in legend:
        drawing.rect(x, y - 13, 26, 18, colour if colour != "bad" else "none", colour, dashed=colour == "bad")
        drawing.text(x + 13, y, sign, fill="bad" if colour == "bad" else "surface", bold=True)
        drawing.text(x + 33, y, words, anchor="start", fill="quiet")
        x += 136
    schedule = kinds(relay_map)
    columns = list(dict.fromkeys(node for node, _ in schedule))
    left, step, row_h = 56, (WIDTH - 72) / len(columns), 24
    at = {node: left + step * (i + 0.5) for i, node in enumerate(columns)}
    y += 30
    drawing.text(16, y, "Turn", anchor="start", fill="quiet", size=12)
    for node, x in at.items():
        drawing.text(x, y, names[node], bold=True, fill="bad" if node in lost else "ink")
        drawing.line(x, y + 8, x, y + 14 + row_h * len(schedule), "rule", 1)
    y0 = y + 12
    for turn, (node, _) in enumerate(schedule[:-1]):
        drawing.line(at[node], y0 + row_h * (turn + 0.5), at[schedule[turn + 1][0]], y0 + row_h * (turn + 1.5), "axis")
    for turn, (node, kind) in enumerate(schedule):
        x, y = at[node], y0 + row_h * turn
        drawing.text(40, y + 16, str(turn), anchor="end", fill="quiet", size=12)
        w = min(step - 6, 40)
        if node in lost:
            drawing.rect(x - w / 2, y + 2, w, row_h - 4, "surface", "bad", dashed=True)
            drawing.text(x, y + 16, "×", fill="bad", bold=True)
        else:
            drawing.rect(x - w / 2, y + 2, w, row_h - 4, "apart" if node in apart else kind)
            drawing.text(x, y + 16.5, "→" if kind == "out" else "←", fill="surface", bold=True)
    y = y0 + row_h * len(schedule)
    drawing.text(40, y + 17, str(len(schedule)), anchor="end", fill="quiet", size=12)
    drawing.rect(left, y + 3, WIDTH - 72, row_h - 4, "none", "axis", dashed=True)
    drawing.text(left + (WIDTH - 72) / 2, y + 17, "free turn", fill="quiet", size=12)
    for i, note in enumerate(notes):
        drawing.text(16, y + 46 + 18 * i, note, anchor="start", fill="quiet")
    return drawing


def layout(name, title, fields):
    """The bytes of a message, 16 in each row. Names that don't fit are numbers, explained in the text."""
    drawing = Drawing(name, title)
    cell, row_h, y0, place = 28, 40, 44, 0
    for words, size in fields:
        colour = {"Header": "out", "Check code": "out"}.get(words, "back" if "Status" in words else "tint")
        rest = size
        widest = max(min(16 - (place % 16), size), min(16, size - min(16 - (place % 16), size)))
        named = False
        while rest:
            part = min(rest, 16 - place % 16)
            x, y = 16 + cell * (place % 16), y0 + (row_h + 6) * (place // 16)
            drawing.rect(x + 1, y, cell * part - 2, row_h, colour, "axis", 0.14 if colour != "tint" else 1.0, radius=3)
            if part == widest and not named:
                drawing.text(x + cell * part / 2, y + 17, words, bold=True, size=12)
                drawing.text(x + cell * part / 2, y + 32, f"{size} B", fill="quiet", size=11)
                named = True
            place, rest = place + part, rest - part
    return drawing


def rounds(name, title, rows):
    """What happens in each round, one row for each."""
    drawing = Drawing(name, title)
    y = 44 + 20 * title.count("\n")
    for label, colour, lines in rows:
        height = 14 + 18 * len(lines)
        drawing.rect(16, y, 84, height, colour)
        drawing.text(58, y + height / 2 + 5, label, bold=True, fill="ink" if colour == "tint" else "surface")
        drawing.rect(104, y, WIDTH - 120, height, "none", "axis")
        for i, line in enumerate(lines):
            drawing.text(116, y + 20 + 18 * i, line, anchor="start")
        y += height + 8
    return drawing


def one_turn():
    drawing = Drawing("turn", "Between two messages there are 2 ms")
    y = 62
    for who, row in (("R4", 0), ("R5", 1)):
        drawing.text(16, y + 46 * row + 21, who, bold=True, anchor="start")
        drawing.line(48, y + 46 * row + 33, WIDTH - 16, y + 46 * row + 33, "rule", 1)
    drawing.rect(52, y, 158, 32, "out")
    drawing.text(131, y + 21, "sends", fill="surface", bold=True)
    drawing.rect(276, y + 46, 158, 32, "out")
    drawing.text(355, y + 67, "sends", fill="surface", bold=True)
    drawing.rect(36 + 4, y + 46, 180, 32, "none", "axis", dashed=True)
    drawing.text(131, y + 67, "listens", fill="quiet")
    drawing.rect(262, y, 182, 32, "none", "axis", dashed=True)
    drawing.text(355, y + 21, "listens", fill="quiet")
    drawing.line(210, y - 6, 210, y + 92, "axis", 1, True)
    drawing.line(276, y - 6, 276, y + 92, "axis", 1, True)
    drawing.text(243, y + 108, "pause 2 ms", bold=True)
    drawing.text(16, y + 134, "Listening starts 1.5 ms before the expected message and,", anchor="start", fill="quiet")
    drawing.text(16, y + 152, "if nothing comes, stops 1.5 ms after it. Not to scale.", anchor="start", fill="quiet")
    return drawing


def everything():
    yield one_turn()
    yield turn_grid("turns-chain", "A chain: out to the end, then back", ["E R1 R2 R3 R4 P1", "R4 P2"])
    yield turn_grid("turns-one-junction", "One junction: a branch after the other", ["E R1 R2 R3 R4 P1", "R2 R5 R6 P2"])
    yield turn_grid("turns-two-junctions", "Two junctions in a row",
                    ["E R1 R2 R3 R4 P1", "R1 R5", "R3 R6 R7 P2"])
    yield turn_grid("turns-nested", "A junction inside a side tunnel", ["E R1 R2 R3", "R1 R4 R5 R6", "R4 R7 R8"])
    yield turn_grid("turns-crossing", "A crossing with three ways on", ["E R1 R2 R3", "R2 R4", "R2 R5 R6"])
    yield turn_grid("turns-junction-lost", "The relay at the junction is lost", ["E R1 R2 R3 R4 P1", "R2 R5 R6 P2"],
                    lost=["R2"], notes=["R3 and R5 also hear R1, so both branches stay connected."])
    yield turn_grid("turns-cut", "Two relays in a row are lost", ["E R1 R2 R3 R4 R5 R6 R7 P1"],
                    lost=["R3", "R4"], apart=["R5", "R6", "R7", "P1"],
                    notes=["R5 leads the part beyond. Its rounds no longer start",
                           "together with those of the entrance."])
    yield rounds("placing", "A new relay enters the network in six rounds", [
        ("Round 1", "tint", ["R5 is switched on and listens to a whole round.",
                             "Green: it hears the last two relays well.",
                             "In the free turn it asks to enter, after R4."]),
        ("Round 2", "tint", ["The relays that heard it, R4 and R3, carry the", "request back to the entrance."]),
        ("Round 3", "out", ["First announcement: R5 comes after R4.",
                            "In the free turn R4 sends the whole map to R5."]),
        ("Round 4", "out", ["Second announcement. R4 sends the map again."]),
        ("Round 5", "out", ["Third announcement, and the map once more."]),
        ("Round 6", "back", ["The new map applies. R5 has its own turn."])])
    yield layout("message-out", "Message out: 58 B", OUT_FIELDS)
    yield layout("message-back", "Message back: 120 B", BACK_FIELDS)


def main(target):
    target.mkdir(parents=True, exist_ok=True)
    for drawing in everything():
        (target / f"{drawing.name}.svg").write_text(drawing.svg())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
