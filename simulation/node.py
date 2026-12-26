"""What each node decides alone: when to send, whose time to follow, which map to use, when it can be collected.

Logic only, for the rules of docs/plans/mesh-protocol.md that chain.py does not cover: a part cut off
from the entrance, its return, and collecting the relays. Time goes in turns of the same length for everybody, but two parts
may be at different points of their rounds. A node that hears two senders at once hears nothing.
"""
from messages import Change
from turns import ANNOUNCE_ROUNDS, BASE, NEWS_ROUNDS, PEOPLE, turns

LEAD_AFTER_ROUNDS = NEWS_ROUNDS + 1  # silent rounds, and a whole one listening
HEARD_ROUNDS = 3  # how long a request is passed back, and how long what somebody said about their links counts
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
    elif change.kind == "move":
        relay_map.move([p for k, p in enumerate(PEOPLE) if change.people >> k & 1], change.after)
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
        self.asked = None  # the change this node asks for, until it is announced
        self.request, self.request_round = None, 0  # the request to pass back, and when it arrived
        self.reach = {}  # for each person heard directly: round, their links, and whether they are close to this node
        self.hears_well, self.near = set(), set()  # links of a person: relays heard well, of the best two, people close
        self.offline = set()  # relays reported as not online
        self.leaving = False  # taken by the team, which carries it on until nobody needs it
        self.schedule = turns(self.map)

    # --- time

    def advance(self):
        self.turn += 1
        if self.turn > len(self.schedule):  # the free turn is over
            self.turn, self.round = 0, self.round + 1
            self.start_round()

    def start_round(self):
        if self.round - self.request_round >= HEARD_ROUNDS:
            self.request = None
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
        if self.leaving and self.number in self.announced_map().parent:
            self.asked = Change("remove", self.number) if self.is_no_longer_needed() else None
        return {"round": self.round, "turn": self.turn, "sender": self.number, "news": self.news, "head": self.head,
                "version": self.in_force, "change": self.passing, "alarms": set(self.alarms),
                "received": set(self.received), "request": self.request_to_send(),
                "hears_well": self.hears_well, "near": self.near, "offline": None if self.goes_back() else self.offline}

    def goes_back(self):
        """The first message of a node with somebody after it goes out. It has no room for a request."""
        return not self.map.children[self.number] or self.schedule.index(self.number) < self.turn

    def request_to_send(self):
        """A person only sends their own: the same bytes hold their links."""
        if not self.goes_back():
            return None
        return self.asked if self.number in PEOPLE else self.asked or self.request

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

    def hear(self, message, close=False):
        """close: the signal is strong enough to say that the sender is next to this node."""
        self.alarms |= message["alarms"]
        self.received |= message["received"]
        if message["request"] and not self.request:
            self.request, self.request_round = message["request"], self.round
        if message["sender"] in PEOPLE:
            self.reach[message["sender"]] = self.round, message["hears_well"], message["near"], close
        if not self.follows(message):
            return
        self.head, self.news = message["head"], message["news"]
        self.in_force = message["version"]
        if message["offline"] is not None:  # only the messages out list the relays not online
            self.offline = message["offline"]
        if message["change"]:
            version, change, first = message["change"]
            self.known[version], self.applies[version], self.passing = change, first, message["change"]
            if change == self.asked:
                self.asked = None
            if change == self.request:
                self.request = None
        self.catch_up()
        self.round, self.turn = message["round"], message["turn"]


    # --- collecting

    def announced_map(self):
        """The map with the changes already announced, which can't be withdrawn. Only to be read."""
        if self.map.version + 1 not in self.known:
            return self.map
        relay_map = self.map.copy()
        while relay_map.version + 1 in self.known:
            apply(relay_map, self.known[relay_map.version + 1])
        return relay_map

    def is_last(self):
        """No relay online comes after this one, or the entrance has announced that they leave."""
        relay_map = self.announced_map()
        return self.number in relay_map.parent and set(relay_map.relays_beyond(self.number)) <= self.offline

    def team_is_linked(self, starts):
        """Whether everybody after this relay is linked, person by person, to somebody who meets the condition.

        starts(relays heard well, close to this relay). Somebody not heard lately counts if others say they are close.
        """
        people = set(self.announced_map().beyond(self.number)) & set(PEOPLE)
        return self.linked(people, starts) == people

    def linked(self, people, starts):
        """Those among these people who are linked, person by person, to somebody who meets the condition."""
        reports = {p: r[1:] for p, r in self.reach.items() if p in people and self.round - r[0] < HEARD_ROUNDS}
        if self.number in people:
            reports[self.number] = self.hears_well, self.near, None
        linked = {p for p, (well, _, close) in reports.items() if starts(well, close)}
        while more := {p for p in people - linked if (p in reports and reports[p][1] & linked)
                       or any(p in reports[q][1] for q in linked & set(reports))}:
            linked |= more
        return linked

    def left_behind(self):
        """For a person's device: people with no strong chain of links to this person, or to a relay that is on."""
        people = set(self.map.parent) & set(PEOPLE)
        return people - self.linked(people, lambda well, own: own is None or bool(well - self.offline))

    def has_news(self):
        """Whether this node is in touch with the entrance."""
        return self.head == BASE and self.round - self.news < NEWS_ROUNDS

    def silent(self):
        """People heard neither directly nor by somebody who reports them, for three rounds."""
        reports = {p: r[2] for p, r in self.reach.items() if self.round - r[0] < HEARD_ROUNDS}
        return set(self.map.parent) & set(PEOPLE) - {self.number} - set(reports) - set().union(*reports.values())

    def can_be_collected(self):
        """The signal on the relay: it is the last, and the whole team is here. The relay stays on when it is taken."""
        return self.head == BASE and self.is_last() and self.team_is_linked(lambda _, close: close)

    def is_no_longer_needed(self):
        """For a relay carried by the team: somebody hears well a relay that stays, and the others are linked to them."""
        leave = {self.number, *self.announced_map().beyond(self.number)} | self.offline
        return self.team_is_linked(lambda well, _: bool(well - leave))


class Entrance(Node):
    def __init__(self, relay_map):
        super().__init__(BASE, relay_map)
        self.waiting, self.history = [], []

    def hear(self, message, close=False):
        super().hear(message, close)
        request = message["request"]
        if request and request not in self.waiting and self.accepts(request):
            self.waiting.append(request)

    def accepts(self, change):
        """A request, against the map with everything announced or waiting. A repeated one no longer fits."""
        relay_map = self.announced_map().copy()
        for other in self.waiting:
            apply(relay_map, other)
        if change.kind == "remove":
            return change.node in relay_map.parent and set(relay_map.relays_beyond(change.node)) <= self.offline
        if change.kind == "move":
            return change.after in relay_map.parent and any(
                relay_map.parent.get(p) != change.after for k, p in enumerate(PEOPLE) if change.people >> k & 1)
        return change.node not in relay_map.parent and change.after in relay_map.parent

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


def step(nodes, links, heard=lambda sender, receiver: True, close=lambda sender, receiver: False):
    """One turn for everybody. links[node]: who is near enough to hear. Returns the senders."""
    sent = {n.number: m for n in nodes if (m := n.message())}
    for node in nodes:
        near = [s for s in sent if s in links[node.number]]
        if node.number not in sent and len(near) == 1 and heard(near[0], node.number):
            node.hear(sent[near[0]], close(near[0], node.number))
    for node in nodes:
        node.advance()
    return set(sent)


__all__ = ["Change", "Entrance", "Node", "apply", "step"]
