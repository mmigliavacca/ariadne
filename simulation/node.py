"""What each node decides alone: when to send, whose time to follow, which map to use.

Logic only, for the rules of docs/plans/mesh-protocol.md that chain.py does not cover: a part cut off
from the entrance, and its return. Time goes in turns of the same length for everybody, but two parts
may be at different points of their rounds. A node that hears two senders at once hears nothing.
"""
from messages import Change
from turns import ANNOUNCE_ROUNDS, BASE, NEWS_ROUNDS, turns

LEAD_AFTER_ROUNDS = NEWS_ROUNDS + 1  # three silent rounds, and a whole one listening
REPEATED_CHANGES = 4  # with nothing new to announce, the last changes are repeated one per round


def apply(relay_map, change):
    if change.kind == "end":
        relay_map.add(change.node, change.after)
    elif change.kind == "between":
        relay_map.add(change.node, change.after, change.before)
    elif change.kind == "replace":
        relay_map.replace(change.before, change.node)
    elif change.kind == "remove":
        relay_map.remove(change.node)
    else:
        raise ValueError(change.kind)


class Node:
    def __init__(self, number, relay_map, round_now=0, turn=0):
        self.number, self.map = number, relay_map.copy()
        self.round, self.turn = round_now, turn
        self.head, self.news = BASE, round_now
        self.in_force = self.map.version
        self.known = {}  # changes by version
        self.passing = None  # the change to pass on: version, change, first round in force
        self.applies = {}  # first round in force of the changes announced
        self.alarms, self.received = set(), set()
        self.schedule = turns(self.map)

    # --- time

    def advance(self):
        self.turn += 1
        if self.turn > len(self.schedule):  # the free turn is over
            self.turn, self.round = 0, self.round + 1
            self.start_round()

    def start_round(self):
        if self.head == BASE:
            for version, first in self.applies.items():
                if version == self.in_force + 1 and first <= self.round:
                    self.in_force = version
                    break
        self.catch_up()

    def catch_up(self):
        old = self.map.version
        while self.map.version < self.in_force and self.map.version + 1 in self.known:
            apply(self.map, self.known[self.map.version + 1])
        if self.map.version != old:
            self.schedule = turns(self.map)

    # --- sending

    def message(self):
        """What the node sends in this turn, or None."""
        if self.turn >= len(self.schedule) or self.schedule[self.turn] != self.number:
            return None
        if self.map.version != self.in_force:
            return None
        if self.number == BASE or self.head == self.number or self.round - self.news >= LEAD_AFTER_ROUNDS:
            self.head, self.news = self.number, self.round
        if self.round - self.news >= NEWS_ROUNDS:
            return None
        return {"round": self.round, "turn": self.turn, "sender": self.number, "news": self.news, "head": self.head,
                "version": self.in_force, "change": self.passing, "alarms": set(self.alarms),
                "received": set(self.received)}

    # --- hearing

    def follows(self, message):
        """Whether the time and the news of this message replace those of the node."""
        if self.number == BASE:
            return False
        if message["head"] == self.head:
            return message["news"] >= self.news
        if message["head"] == BASE or self.round - self.news >= NEWS_ROUNDS:
            return True
        return self.head != BASE and self.position(message["head"]) < self.position(self.head)

    def position(self, node):
        return self.schedule.index(node) if node in self.map.parent else len(self.schedule)

    def hear(self, message):
        self.alarms |= message["alarms"]
        self.received |= message["received"]
        if not self.follows(message):
            return
        self.head, self.news = message["head"], message["news"]
        self.in_force = message["version"]
        if message["change"]:
            version, change, first = message["change"]
            self.known[version], self.applies[version], self.passing = change, first, message["change"]
        self.catch_up()
        self.round, self.turn = message["round"], message["turn"]


class Entrance(Node):
    def __init__(self, relay_map):
        super().__init__(BASE, relay_map)
        self.waiting, self.history = [], []

    def start_round(self):
        super().start_round()
        self.received |= self.alarms
        announced = self.passing and self.passing[0] > self.in_force
        if announced:
            return
        if self.waiting:
            version = self.in_force + 1
            entry = version, self.waiting.pop(0), self.round + ANNOUNCE_ROUNDS
            self.known[version], self.applies[version], self.passing = entry[1], entry[2], entry
            self.history.append(entry)
        elif self.history:
            last = self.history[-REPEATED_CHANGES:]
            self.passing = last[self.round % len(last)]


def step(nodes, links, heard=lambda sender, receiver: True):
    """One turn for everybody. links[node]: who is close enough to hear. Returns the senders."""
    sent = {n.number: m for n in nodes if (m := n.message())}
    for node in nodes:
        near = [s for s in sent if s in links[node.number]]
        if node.number not in sent and len(near) == 1 and heard(near[0], node.number):
            node.hear(sent[near[0]])
    for node in nodes:
        node.advance()
    return set(sent)


__all__ = ["Change", "Entrance", "Node", "apply", "step"]
