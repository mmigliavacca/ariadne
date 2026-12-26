import numpy as np
import pytest

from messages import PEOPLE, people_due
from statuses import follow_statuses, in_turn

ROUNDS = 40


def network(people=10):
    """Everybody is heard, and hears the news of the round before their own turn."""
    return np.ones((ROUNDS, people), bool), np.repeat(np.arange(ROUNDS)[:, None], people, 1)


def test_the_turns_are_those_of_the_messages():
    due = in_turn(ROUNDS, 10, 3)
    for r in range(ROUNDS):
        assert np.flatnonzero(due[r]).tolist() == sorted(p - PEOPLE[0] for p in people_due(r, PEOPLE[:10]))


@pytest.mark.parametrize("turns, names", [(3, 0), (2, 1), (0, 3)])
def test_without_losses_every_place_is_used(turns, names):
    received = follow_statuses(*network(), turns, names)
    assert (received[5:].sum(1) == 3).all()
    assert received[5:].sum(0).min() >= 7  # 10.5 on average. The names even out the age, not the count


def test_the_entrance_asks_again_two_rounds_after_a_loss():
    heard, known = network()
    due = in_turn(ROUNDS, 10, 2)
    person = np.flatnonzero(due[20])[0]
    heard[20, person] = False
    received = follow_statuses(heard, known, 2, 1)
    assert not received[20, person] and received[21:24, person].any()


def test_who_does_not_hear_the_names_does_not_send():
    heard, known = network()
    known[:, 0] = 0
    assert not follow_statuses(heard, known, 0, 3)[5:, 0].any()
    assert follow_statuses(heard, known, 3, 0)[5:, 0].any()  # turns need no names
