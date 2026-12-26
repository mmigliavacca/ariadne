import random

import pytest

from collecting import Retreat
from messages import Change
from node import Entrance, Node
from turns import BASE, PEOPLE


class Second:
    """Every turn lasts one second."""

    def turn_s(self, base):
        return 1.0


def team(relays=6, people=2, loss=0.0):
    return Retreat(relays, people, Second(), loss, random.Random(1))


def test_the_last_relay_signals_and_the_others_do_not():
    network = team()
    assert [n for n in range(1, 7) if network.nodes[n].can_be_collected()] == [6]


def test_a_relay_does_not_signal_while_somebody_is_farther_away():
    network = team(people=3)
    first, second, away = (network.nodes[p] for p in PEOPLE[:3])
    network.links[6] = network.links[6] - {away.number}  # only the others hear them
    network.run(100)
    assert network.nodes[6].can_be_collected()  # the others say that they are close
    first.near, second.near = {second.number}, {first.number}
    network.run(100)
    assert not network.nodes[6].can_be_collected()


def test_a_relay_carried_on_leaves_when_somebody_hears_another():
    network = team(people=3)
    first, second, third = (network.nodes[p] for p in PEOPLE[:3])
    for person in (first, second, third):
        person.hears_well = {6}
    network.run(100)
    network.nodes[6].leaving = True
    network.run(100)
    assert 6 in network.nodes[BASE].map.parent
    third.hears_well = {5, 6}
    second.near, first.near, third.near = {third.number}, set(), set()  # nobody is linked to the first
    network.run(100)
    assert 6 in network.nodes[BASE].map.parent
    first.near = {second.number}
    network.run(100)
    assert 6 not in network.nodes[BASE].map.parent and network.nodes[5].is_last()


@pytest.mark.parametrize("loss", [0.0, 0.3])
def test_the_next_relay_signals_within_two_rounds_without_losses(loss):
    network = team(loss=loss)
    longest = 0
    for relay in range(6, 1, -1):
        round_turns = len(network.nodes[BASE].schedule) + 1
        result = network.collect(relay, "one change")
        longest = max(longest, result["signal_s"] / round_turns)
        assert network.nodes[relay - 1].can_be_collected()
        assert network.nodes[BASE].map.parent[PEOPLE[0]] == relay - 1
    assert longest <= 2 or loss


def test_the_entrance_refuses_a_relay_that_others_need_unless_they_are_offline():
    network = team()
    base = network.nodes[BASE]
    assert base.accepts(Change("remove", 6)) and not base.accepts(Change("remove", 5))
    base.offline = {6}
    assert base.accepts(Change("remove", 5))
    base.waiting.append(Change("remove", 5))
    assert not base.accepts(Change("remove", 6)) and not base.accepts(Change("remove", 5))


def test_a_relay_at_a_junction_waits_for_both_branches():
    network = team(relays=3)
    relay_map = network.map
    relay_map.add(10, 2)
    base = Entrance(relay_map)
    node = Node(2, relay_map)
    for version, relay in enumerate((3, 10), relay_map.version + 1):
        assert not node.is_last()
        node.known[version] = Change("remove", relay)
    assert node.is_last() and base.accepts(Change("remove", 10))
