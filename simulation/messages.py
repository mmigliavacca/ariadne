"""Byte layout of the messages of the scheduled relay chain, and which one is sent in each turn.

docs/plans/mesh-protocol.md describes the fields. Encryption is not done here: the check code is left at zero.
"""
from dataclasses import dataclass

from turns import BASE, PEOPLE, RELAYS, RelayMap, turns

NUMBERS = 1 + len(RELAYS) + len(PEOPLE)
NOBODY = 127  # in 7 bits: not in the map

KINDS = ("out", "back", "map", "request")
HEADER_BYTES, CHECK_BYTES, STATUS_BYTES, REPORT_BYTES = 8, 8, 24, 4
PRESENCE_BYTES = (NUMBERS + 7) // 8
TABLE_BYTES = (7 * (NUMBERS - 1) + 7) // 8
SIZE_BYTES = {"out": 58, "back": 120, "map": 120, "request": 44}
STATUSES = 3  # in each back message
# Bytes of each field of a status. The time and the sequence number are those of the round in the header
STATUS_FIELDS = {"person": 1, "relay heard best": 1, "position": 4, "movement": 1, "heart rate": 1,
                 "oxygen saturation": 1, "battery": 1, "temperature": 1, "four gas readings": 8, "alarm types": 1,
                 "signal of the relay heard best": 1, "second relay": 1, "signal of the second relay": 1, "free": 1}
CHANGES = ("none", "end", "between", "replace", "remove", "move", "send map")
REQUEST_BIT = 0x80  # in the first byte of the report: a request from a device, not a report of a relay


@dataclass
class Header:
    """Readable by anyone, protected by the check code."""

    kind: str
    round: int
    map_version: int
    turn: int
    sender: int
    news_age: int = 0  # rounds since the news of the head
    evacuate: bool = False
    head: int = BASE  # who gives the time: the entrance, or the temporary head of a part cut off

    def pack(self):
        flags = KINDS.index(self.kind) | self.news_age << 2 | self.evacuate << 4
        return self.round.to_bytes(3, "big") + bytes([self.map_version, flags, self.turn, self.sender, self.head])

    @classmethod
    def unpack(cls, data):
        version, flags, turn, sender, head = data[3:HEADER_BYTES]
        return cls(KINDS[flags & 3], int.from_bytes(data[:3], "big"), version, turn, sender,
                   flags >> 2 & 3, bool(flags >> 4 & 1), head)


@dataclass
class Change:
    """One change of the map. before is used by "between", people by "move" (bit k: person k).

    "remove" takes away a relay and any relay beyond it. Their people go after the relay before it.

    rounds_left: rounds before it applies, counted from the round of the news. 0: already in force.
    """

    kind: str = "none"
    node: int = 0
    after: int = 0
    before: int = 0
    people: int = 0
    rounds_left: int = 0

    def pack(self):
        middle = self.people.to_bytes(2, "big") if self.kind == "move" else bytes([self.node, self.before])
        return bytes([CHANGES.index(self.kind) | self.rounds_left << 4]) + middle + bytes([self.after])

    @classmethod
    def unpack(cls, data):
        kind, left = CHANGES[data[0] & 15], data[0] >> 4
        if kind == "move":
            return cls(kind, after=data[3], people=int.from_bytes(data[1:3], "big"), rounds_left=left)
        return cls(kind, node=data[1], after=data[3], before=data[2], rounds_left=left)


@dataclass
class Links:
    """What a person hears, in the report of each message they send. A person has no relay to report about.

    best, second: the two relays heard best. Well: with enough margin to use them. near: people with a strong link.
    """

    best: int
    best_well: bool
    second: int
    second_well: bool
    near: frozenset = frozenset()

    def pack(self):
        mask = sum(1 << PEOPLE.index(p) for p in self.near) | self.best_well << len(PEOPLE)
        return bytes([self.best, self.second | self.second_well << 7]) + mask.to_bytes(2, "big")

    @classmethod
    def unpack(cls, data):
        mask = int.from_bytes(data[2:4], "big")
        return cls(data[0], bool(mask >> len(PEOPLE) & 1), data[1] & 127, bool(data[1] >> 7),
                   frozenset(p for k, p in enumerate(PEOPLE) if mask >> k & 1))


def bits(numbers, size_bytes):
    return sum(1 << n for n in numbers).to_bytes(size_bytes, "little")


def numbers(data):
    value = int.from_bytes(data, "little")
    return {n for n in range(8 * len(data)) if value >> n & 1}


def seal(header, payload):
    """A complete message. The check code is computed by the radio software, not here."""
    message = header.pack() + payload + bytes(CHECK_BYTES)
    assert len(message) == SIZE_BYTES[header.kind], (header.kind, len(message))
    return message


def pack_news(received, arrived, change, change_version):
    """What the entrance says to everybody, in every message: it can reach a node through a message that goes back.

    received: people whose alarm has arrived. arrived: people heard in the round before the one of the news.
    """
    return bits(received, 2) + bits(arrived, 2) + change.pack() + bytes([change_version])


def pack_out(header, present, not_online, received, arrived, alarms, change=Change(), change_version=0, sure_offline=0):
    return seal(header, bits(present, PRESENCE_BYTES) + pack_news(received, arrived, change, change_version)
                + bits(alarms, 2) + bits(not_online, PRESENCE_BYTES) + bytes([sure_offline]))


def pack_back(header, present, received, arrived, alarms, evacuating, statuses, report=bytes(REPORT_BYTES),
              change=Change(), change_version=0):
    assert len(statuses) <= STATUSES and all(len(s) == STATUS_BYTES for s in statuses)
    return seal(header, bits(present, PRESENCE_BYTES) + pack_news(received, arrived, change, change_version)
                + bits(alarms, 2) + bits(evacuating, 2)
                + b"".join(statuses).ljust(STATUSES * STATUS_BYTES, b"\0") + report)


def pack_map(header, relay_map, time_s, alarms=()):
    """The whole map: for each number, the node it comes after, in 7 bits. Branches follow the order of the numbers."""
    table = 0
    for number in range(1, NUMBERS):
        table |= relay_map.parent.get(number, NOBODY) << 7 * (number - 1)
    return seal(header, time_s.to_bytes(4, "big") + table.to_bytes(TABLE_BYTES, "little")
                + bits(alarms, 2))


def unpack_map(message):
    header = Header.unpack(message)
    table = int.from_bytes(message[HEADER_BYTES + 4:HEADER_BYTES + 4 + TABLE_BYTES], "little")
    parents = {n: table >> 7 * (n - 1) & 127 for n in range(1, NUMBERS)}
    relay_map = RelayMap()
    waiting = [n for n, parent in parents.items() if parent != NOBODY]
    relay_map.parent.update({n: parents[n] for n in waiting})
    relay_map.children.update({n: [] for n in waiting})
    for number in waiting:  # in the order of the numbers
        relay_map.children[parents[number]].append(number)
    relay_map.version = header.map_version
    return relay_map


def pack_request(header, change, status=bytes(STATUS_BYTES)):
    return seal(header, change.pack() + status)


def kinds(relay_map):
    """(sender, kind) of every turn of the map. The free turn comes after these.

    The first message of a node goes out, if somebody comes after it. All its others come back.
    """
    seen, result = set(), []
    for node in turns(relay_map):
        out = node not in seen and relay_map.children[node]
        result.append((node, "out" if out else "back"))
        seen.add(node)
    return result


def owner_of_free_turn(change):
    """Who uses the free turn: the node that sends the map to a new one, or None if it is open to requests."""
    return change.after if change.kind in ("end", "between", "replace", "send map") else None


def people_due(round_number, people):
    """Who sends a status in this round, from the people in the map. Each round goes on from where the last stopped."""
    people = sorted(people)
    places = min(STATUSES, len(people))
    return [people[(round_number * places + place) % len(people)] for place in range(places)]
