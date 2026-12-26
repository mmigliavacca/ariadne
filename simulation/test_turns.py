import random

import pytest

from turns import ANNOUNCE_ROUNDS, BASE, PEOPLE, RelayMap, may_send, not_online, placement, run_round, turns


def chain(n):
    relay_map = RelayMap()
    for node in range(1, n + 1):
        relay_map.add(node, node - 1)
    return relay_map


def random_change(relay_map, new, rng):
    """One thing a team can do: extend, insert, branch, replace or collect."""
    nodes = list(relay_map.parent)
    relays = nodes[1:]
    action = rng.choice(["extend"] * 6 + ["insert", "branch", "replace", "collect"])
    ends = [n for n in nodes if not relay_map.children[n]]
    if action == "extend" or not relays:
        relay_map.add(new, rng.choice(ends) if relays else BASE)
    elif action == "insert":
        before = rng.choice(relays)
        relay_map.add(new, relay_map.parent[before], before)
    elif action == "branch":
        relay_map.add(new, rng.choice(nodes))
    elif action == "replace":
        relay_map.replace(rng.choice(relays), new)
    elif len(relays) > 1:
        relay_map.remove(rng.choice([n for n in ends if n != BASE]))


def random_map(rng, changes=60):
    relay_map = RelayMap()
    for new in range(1, changes + 1):
        random_change(relay_map, new, rng)
    return relay_map


def shared(relay_map):
    return dict.fromkeys(relay_map.parent, relay_map)


def test_turns_go_out_and_back_along_a_chain():
    assert turns(chain(3)) == [0, 1, 2, 3, 2, 1, 0]


def test_a_junction_serves_one_branch_after_the_other():
    relay_map = chain(3)
    relay_map.add(4, 1)
    assert turns(relay_map) == [0, 1, 2, 3, 2, 1, 4, 1, 0]


def test_a_relay_added_in_the_middle_takes_its_turn_in_place():
    relay_map = chain(3)
    relay_map.add(9, 1, before=2)
    assert turns(relay_map) == [0, 1, 9, 2, 3, 2, 9, 1, 0]


def test_collecting_a_relay_leaves_its_people_to_the_one_before():
    relay_map = chain(3)
    first, second, third = PEOPLE[:3]
    relay_map.add(first, 3)
    relay_map.add(second, first)
    relay_map.add(third, 2)
    relay_map.remove(3)
    assert relay_map.children == {0: [1], 1: [2], 2: [third, first, second], first: [], second: [], third: []}
    relay_map.move([first, third], 1)
    assert relay_map.children[1] == [2, first, third] and relay_map.children[2] == [second]
    with pytest.raises(ValueError):
        relay_map.remove(first)


def test_placement_defaults_to_a_branch():
    assert placement(25, 25, 15, 10) == "branch"
    assert placement(25, 25, 4, 10) == "between"
    assert placement(25, 2, 4, 10) == "branch"


def test_two_neighbours_lost_are_told_apart_from_the_relays_cut_off_behind_them():
    relay_map = chain(8)
    _, _, at_base = run_round(relay_map, shared(relay_map), {4, 5})
    assert not_online(relay_map, at_base) == ({4, 5}, {6, 7, 8})


@pytest.mark.parametrize("seed", range(200))
def test_any_single_loss_in_a_random_network_isolates_nobody(seed):
    relay_map = random_map(random.Random(seed))
    everyone = set(relay_map.parent)
    assert len(turns(relay_map)) == 2 * len(everyone) - 1
    for lost in [None, *(everyone - {BASE})]:
        senders, reached, at_base = run_round(relay_map, shared(relay_map), {lost})
        assert max(map(len, senders)) == 1
        assert reached == at_base == everyone - {lost}
        assert not_online(relay_map, at_base) == ({lost} - {None}, set())


@pytest.mark.parametrize("seed", range(200))
def test_never_two_senders_with_missed_messages_and_old_maps(seed):
    rng = random.Random(seed)
    old = random_map(rng)
    new = old.copy()
    for node in range(1000, 1003):
        random_change(new, node, rng)
    new.version = old.version + 3
    copies = {n: old if n in old.parent and n != BASE and rng.random() < 0.2 else new for n in new.parent}
    for _ in range(5):
        senders, _, _ = run_round(new, copies, heard=lambda *_: rng.random() > 0.3)
        assert max(map(len, senders)) <= 1


@pytest.mark.parametrize("loss", [0.3, 0.7])
@pytest.mark.parametrize("seed", range(40))
def test_never_two_senders_while_the_map_changes(seed, loss):
    """Nodes with recent news may send, even before this round reaches them."""
    rng = random.Random(seed)
    current = random_map(rng, 30)
    nodes = list(current.parent)
    maps = dict.fromkeys(nodes, current)  # the map each node uses
    news = dict.fromkeys(nodes, 0)
    in_force = dict.fromkeys(nodes, current.version)  # what each node believes
    announced = {}  # what each node knows of the next change: the whole change, or only that there is one
    pending, applies_at, sent = None, 3, 0
    for number in range(1, 61):
        if number == applies_at and pending:
            current, pending = pending, None
            for node, whole in announced.items():
                in_force[node] = current.version
                if whole and maps[node].version == current.version - 2:
                    maps[node] = current
            maps[BASE], announced = current, {}
        elif pending is None:
            pending = current.copy()
            moved = rng.choice([n for n in nodes if n != BASE and not pending.children[n]])
            pending.remove(moved)
            pending.add(moved, rng.choice([n for n in nodes if n != moved]))
            announced, applies_at = {BASE: True}, number + ANNOUNCE_ROUNDS
        news[BASE], in_force[BASE] = number, current.version
        schedule = {id(m): turns(m) for m in maps.values()}
        near = {n: current.neighbours(n) for n in nodes}
        for turn in range(2 * len(nodes) - 1):
            senders = [n for n in nodes if schedule[id(maps[n])][turn] == n
                       and may_send(number, news[n], maps[n].version, in_force[n])]
            assert len(senders) <= 1
            for sender in senders:
                sent += 1
                for node in near[sender]:
                    if rng.random() > loss:
                        news[node] = max(news[node], news[sender])
                        in_force[node] = max(in_force[node], in_force[sender])
                        if sender in announced:  # the details of a change can be lost on their own
                            announced[node] = announced.get(node, False) or (announced[sender] and rng.random() > 0.2)
        for node in nodes:  # a node with an old map gets the current one from a neighbour
            if maps[node].version < in_force[node] == current.version and rng.random() > loss:
                maps[node] = current
    assert sent > 300
