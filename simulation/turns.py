"""Turns of the scheduled relay chain: who transmits when, with relays added in any order and junctions.

Logic only: a link works or it does not. Radio margins belong to mesh.py.
See docs/plans/mesh-protocol.md for the protocol these functions describe.
"""
import copy

BASE = 0
NEWS_ROUNDS = 3  # a node may send with news of the last three rounds, this one included
ANNOUNCE_ROUNDS = NEWS_ROUNDS - 1  # a change is announced in these rounds, and applies from the next one


class RelayMap:
    """The order of the network. Every node keeps a copy and applies the same numbered changes to it."""

    def __init__(self):
        self.version = 0
        self.parent = {BASE: None}
        self.children = {BASE: []}

    def copy(self):
        return copy.deepcopy(self)

    def add(self, node, after, before=None):
        """Append node after a relay, as its last branch, or insert it between two consecutive relays."""
        if node in self.parent:
            raise ValueError(f"{node} is already in the map")
        siblings = self.children[after]
        if before is None:
            siblings.append(node)
            self.children[node] = []
        else:
            siblings[siblings.index(before)] = node
            self.children[node] = [before]
            self.parent[before] = node
        self.parent[node] = after
        self.version += 1

    def replace(self, old, new):
        """Put a new relay in the place of a lost one."""
        if old == BASE or new in self.parent:
            raise ValueError("cannot replace the base, or use a relay twice")
        self.parent[new], self.children[new] = self.parent.pop(old), self.children.pop(old)
        siblings = self.children[self.parent[new]]
        siblings[siblings.index(old)] = new
        for child in self.children[new]:
            self.parent[child] = new
        self.version += 1

    def remove(self, node):
        """Collect the last relay of a branch. Any other relay is still needed."""
        if node == BASE or self.children[node]:
            raise ValueError(f"{node} is still needed by the relays beyond it")
        self.children[self.parent.pop(node)].remove(node)
        del self.children[node]
        self.version += 1

    def neighbours(self, node):
        """Nodes one or two steps away, which the placement rule guarantees can be heard."""
        def adjacent(n):
            return self.children[n] + ([] if self.parent[n] is None else [self.parent[n]])
        near = set(adjacent(node))
        return near.union(*(adjacent(n) for n in near)) - {node}


def turns(relay_map):
    """Transmitter of every turn: out from the base, back at each end, one branch after the other.

    n nodes take 2 n - 1 turns, whatever the number of branches.
    """
    order, stack = [], [(BASE, 0)]
    while stack:
        node, branch = stack.pop()
        order.append(node)
        if branch < len(relay_map.children[node]):
            stack += [(node, branch + 1), (relay_map.children[node][branch], 0)]
    return order


def placement(margin_prev_db, margin_next_db, margin_prev_next_db, needed_db):
    """Whether a relay that hears two consecutive relays goes between them or starts a new branch.

    It goes between them only when their own link is too weak and both new links are better.
    Otherwise it is a branch, which never breaks the existing order.
    """
    weak = margin_prev_next_db < needed_db
    return "between" if weak and min(margin_prev_db, margin_next_db) > margin_prev_next_db else "branch"


def run_round(true_map, copies, lost=(), heard=lambda sender, receiver: True):
    """One round. Returns the senders of each turn, the nodes reached, and the nodes the base heard from.

    copies holds the map known to each node. A node transmits only after hearing this round,
    and only if its map has the version announced by the base. What travels back is the set of
    nodes heard, in practice one bit for each.
    """
    announced = {id(m): m for m in copies.values() if m.version == copies[BASE].version}
    schedules = {key: turns(m) for key, m in announced.items()}  # each node works out its own turns
    near = {node: true_map.neighbours(node) - set(lost) for node in true_map.parent}
    knows = {node: {node} for node in true_map.parent}
    reached = {BASE}
    senders = []
    for turn in range(len(schedules[id(copies[BASE])])):
        active = []
        for key, schedule in schedules.items():
            node = schedule[turn] if turn < len(schedule) else None
            if node in reached and id(copies[node]) == key:
                active.append(node)
        senders.append(active)
        if len(active) == 1:  # two senders at once would be a collision
            for node in near[active[0]]:
                if heard(active[0], node):
                    reached.add(node)
                    knows[node] |= knows[active[0]]
    return senders, reached, knows[BASE]


def may_send(round_now, news, map_version, version_in_force):
    """Whether a node transmits in its turn.

    news is the latest round whose news from the base has reached the node, directly or through others:
    each message carries the news of its sender. A change is announced in ANNOUNCE_ROUNDS rounds
    before it applies, so a node that has not heard of it is silent by then. version_in_force is what the node knows.
    """
    return round_now - news < NEWS_ROUNDS and map_version == version_in_force


def not_online(relay_map, at_base):
    """Split the silent nodes into (offline, unknown).

    Offline: a node close enough to hear it is online, and did not. Unknown: beyond an interruption.
    """
    silent = set(relay_map.parent) - at_base
    offline = {n for n in silent if relay_map.neighbours(n) & at_base}
    return offline, silent - offline
