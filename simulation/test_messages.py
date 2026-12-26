import random

import pytest

from messages import (BASE, CHANGES, KINDS, NUMBERS, PEOPLE, RELAYS, REPORT_BYTES, REQUEST_BIT, SIZE_BYTES,
                      STATUS_BYTES, STATUS_FIELDS, Change, Header, Links, bits, kinds, numbers, owner_of_free_turn, pack_back, pack_map, pack_out,
                      people_due,                      pack_request, unpack_map)
from test_turns import chain, random_map, shared
from turns import RelayMap, run_round, turns

STATUS = bytes(range(STATUS_BYTES))


def test_sizes_are_those_of_the_simulations():
    everybody = set(range(NUMBERS))
    people = {n - PEOPLE[0] for n in PEOPLE}
    change = Change("between", node=100, after=99, before=98)
    header = Header("out", 2**24 - 1, 255, 224, 112, 2)
    assert len(pack_out(header, everybody, everybody, people, people, people, change, 255, 100)) == 58
    back = pack_back(Header("back", 0, 0, 1, 1), everybody, people, people, people, people, [STATUS] * 3,
                     change.pack(), change, 255)
    assert len(back) == 120
    assert len(pack_request(Header("request", 0, 0, 225, 112), change, STATUS)) == 44
    assert SIZE_BYTES == {"out": 58, "back": 120, "map": 120, "request": 44}
    assert sum(STATUS_FIELDS.values()) == STATUS_BYTES


def test_the_largest_network_fits():
    assert len(RELAYS) == 100 and len(PEOPLE) == 12 and NUMBERS == 113  # presence: 15 bytes
    assert 2 * NUMBERS - 1 < 256  # turns, with the free one: 1 byte


@pytest.mark.parametrize("kind", KINDS)
def test_header_comes_back(kind):
    header = Header(kind, 123456, 200, 224, 112, 3, True, 41)
    assert Header.unpack(header.pack()) == header


@pytest.mark.parametrize("kind", CHANGES)
def test_change_comes_back(kind):
    change = Change(kind, 41, 40, 42, rounds_left=1)
    if kind == "move":
        change = Change(kind, after=40, people=0b101, rounds_left=2)
    assert Change.unpack(change.pack()) == change and len(change.pack()) == 4


def test_the_links_of_a_person_come_back():
    links = Links(100, True, 99, False, frozenset({PEOPLE[0], PEOPLE[-1]}))
    data = links.pack()
    assert Links.unpack(data) == links and len(data) == REPORT_BYTES
    assert not data[0] & REQUEST_BIT  # told apart from a request


def test_bits_come_back():
    assert numbers(bits({0, 7, 8, 112}, 15)) == {0, 7, 8, 112}


@pytest.mark.parametrize("seed", range(200))
def test_every_node_gets_the_same_turns_from_the_map_it_receives(seed):
    relay_map = random_map(random.Random(seed))
    received = unpack_map(pack_map(Header("map", 9, relay_map.version % 256, 0, 0), relay_map, 0))
    assert received.parent == relay_map.parent
    assert turns(received) == turns(relay_map)
    senders, reached, at_base = run_round(received, shared(received))
    assert max(map(len, senders)) == 1 and reached == at_base == set(relay_map.parent)


def test_a_node_goes_out_once_then_comes_back():
    relay_map = chain(3)
    relay_map.add(4, 1)
    assert kinds(relay_map) == [(0, "out"), (1, "out"), (2, "out"), (3, "back"), (2, "back"), (1, "back"),
                                (4, "back"), (1, "back"), (0, "back")]


def test_the_free_turn_has_one_owner_when_a_node_enters():
    assert owner_of_free_turn(Change("end", 5, 4)) == 4
    assert owner_of_free_turn(Change("move", after=4, people=3)) is None
    assert owner_of_free_turn(Change()) is None


def test_turns_do_not_depend_on_when_a_node_was_added():
    """People are after relay 1 when relay 2 enters. Relay 2 gets the map in a message, relay 1 has built it."""
    relay_map = RelayMap()
    for node, after in ((1, BASE), (102, 1), (101, 1), (2, 1)):
        relay_map.add(node, after)
    header = Header("map", 9, relay_map.version, 0, BASE)
    received = unpack_map(pack_map(header, relay_map, 0))
    assert turns(received) == turns(relay_map) == [BASE, 1, 2, 1, 101, 1, 102, 1, BASE]


def test_biggest_map_has_room():
    relay_map = RelayMap()
    for number in range(1, NUMBERS):
        relay_map.add(number, number - 1)
    assert unpack_map(pack_map(Header("map", 0, 112, 0, BASE), relay_map, 2**32 - 1)).parent == relay_map.parent


@pytest.mark.parametrize("count", range(1, 13))
def test_everybody_sends_a_status_as_often_as_the_others(count):
    people = list(PEOPLE[:count])
    rounds = [people_due(r, people) for r in range(24 * count)]
    assert all(len(set(due)) == min(3, count) for due in rounds)
    longest = -(-count // 3)
    for person in people:
        at = [r for r, due in enumerate(rounds) if person in due]
        assert max(b - a for a, b in zip(at, at[1:])) <= longest
