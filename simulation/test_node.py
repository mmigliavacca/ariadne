import random

import pytest

from messages import Change
from node import Entrance, Node, step
from test_turns import chain, random_map
from turns import BASE, PEOPLE, RelayMap


class Network:
    def __init__(self, relay_map, rng=None, loss=0.0):
        self.map, self.rng, self.loss = relay_map, rng, loss
        self.nodes = {n: Entrance(relay_map) if n == BASE else Node(n, relay_map) for n in relay_map.parent}
        self.off = set()
        self.links = {n: relay_map.neighbours(n) for n in relay_map.parent}
        self.clashes = 0

    def run(self, rounds, until=lambda: False):
        """Turns of about so many rounds of the entrance. Returns the rounds taken before until() holds."""
        base = self.nodes[BASE]
        start = base.round
        while base.round < start + rounds:
            if until():
                return base.round - start
            on = [n for number, n in self.nodes.items() if number not in self.off]
            heard = (lambda *_: self.rng.random() >= self.loss) if self.loss else (lambda *_: True)
            senders = step(on, self.links, heard)
            self.clashes += any(len(senders & self.links[n.number]) > 1 for n in on)
        return None

    def heads(self, among):
        return {self.nodes[n].head for n in among}


def cut(network, first, second):
    """Turn off two consecutive relays, and return the nodes left without the entrance."""
    network.off = {first, second}
    seen, todo = {BASE}, [BASE]
    while todo:
        for n in network.links[todo.pop()] - network.off - seen:
            seen.add(n)
            todo.append(n)
    return set(network.nodes) - seen - network.off


def test_the_part_cut_off_follows_its_relay_nearest_the_entrance():
    network = Network(chain(12))
    network.run(3)
    beyond = cut(network, 5, 6)
    assert beyond == set(range(7, 13))
    network.run(6)
    assert network.heads(beyond) == {7} and network.heads({1, 2, 3, 4}) == {BASE}
    network.nodes[12].alarms.add(12)
    network.run(2)
    assert all(12 in network.nodes[n].alarms for n in beyond)
    assert 12 not in network.nodes[12].received  # its device shows that the entrance does not know


@pytest.mark.parametrize("loss", [0.0, 0.1])
@pytest.mark.parametrize("seed", range(100))
def test_a_cut_network_comes_back_after_a_repair(seed, loss):
    """Two consecutive relays are lost, one is replaced later, and the alarm waiting beyond arrives."""
    rng = random.Random(seed)
    relay_map = random_map(rng, 30)
    pairs = [(relay_map.parent[n], n) for n in relay_map.parent
             if n != BASE and relay_map.parent[n] != BASE and relay_map.children[n]]
    if not pairs:
        pytest.skip("no two consecutive relays with others beyond")
    network = Network(relay_map, rng, loss)
    network.run(3)
    lost = rng.choice(pairs)
    beyond = cut(network, *lost)
    if not beyond:
        pytest.skip("nobody is cut off")
    raised = rng.choice(sorted(beyond))
    network.nodes[raised].alarms.add(raised)
    assert network.run(rng.randint(8, 30), lambda: raised in network.nodes[BASE].alarms) is None
    if not loss:
        assert BASE not in network.heads(beyond)
    base = network.nodes[BASE]
    new = 1000
    base.waiting.append(Change("replace", new, relay_map.parent[lost[1]], lost[1]))
    network.run(3)  # announced twice
    network.nodes[new] = node = Node(new, relay_map, base.round, base.turn)
    node.known, node.applies, node.in_force = dict(base.known), dict(base.applies), base.in_force
    node.catch_up()
    network.links[new] = set(network.links[lost[1]])
    for n in network.links[new]:
        network.links[n] = network.links[n] | {new}
    taken = network.run(8, lambda: raised in base.alarms)
    assert taken is not None
    assert network.run(6, lambda: raised in network.nodes[raised].received) is not None
    network.run(4)
    assert network.heads(set(network.nodes) - network.off) == {BASE}


@pytest.mark.parametrize("seed", range(100))
def test_without_a_cut_there_is_one_sender_at_a_time(seed):
    rng = random.Random(seed)
    network = Network(random_map(rng, 30), rng, 0.1)
    base = network.nodes[BASE]
    for new in range(100, 108):
        ends = [n for n in base.map.parent if n != BASE and not base.map.children[n]]
        base.waiting.append(Change("end", new, rng.choice(ends)))
        network.run(rng.randint(3, 5))  # the new relay stays off: only the maps change
    assert network.clashes == 0
    network.loss = 0
    network.run(5)
    assert {n.map.version for n in network.nodes.values()} == {base.map.version}


def test_left_behind_follows_the_chain_of_links():
    """Four people in a line: each has a strong link only with the next one. Then the last one drops out."""
    p = PEOPLE[:4]
    relay_map = RelayMap()
    relay_map.add(1, BASE)
    for person in p:
        relay_map.add(person, 1)
    node = Node(p[0], relay_map)
    node.hears_well, node.near = {1}, {p[1]}
    for k in (1, 2, 3):
        node.reach[p[k]] = 0, set(), {p[k - 1], *p[k + 1:k + 2]}, k == 1
    assert node.left_behind() == set()
    node.reach[p[3]] = 0, set(), set(), False
    node.reach[p[2]] = 0, set(), {p[1]}, False
    assert node.left_behind() == {p[3]}
    node.reach[p[3]] = 0, {1}, set(), False  # far from the others, but next to a relay
    assert node.left_behind() == set()


def test_silent_people_are_those_nobody_hears():
    p = PEOPLE[:3]
    relay_map = RelayMap()
    relay_map.add(1, BASE)
    for person in p:
        relay_map.add(person, 1)
    node = Node(p[0], relay_map, round_now=10)
    node.reach[p[1]] = 9, set(), {p[2]}, True
    assert node.silent() == set()
    node.reach[p[1]] = 9, set(), set(), True
    assert node.silent() == {p[2]}
