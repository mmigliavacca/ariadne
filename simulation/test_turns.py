import random

import pytest

from turns import BASE, RelayMap, not_online, placement, run_round, turns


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


def test_a_relay_needed_by_others_cannot_be_collected():
    with pytest.raises(ValueError):
        chain(3).remove(2)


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
