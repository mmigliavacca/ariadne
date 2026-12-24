"""Clocks of the nodes of the scheduled relay chain: when each one really sends in its turn.

Errors are in seconds, positive when the node is late. See docs/plans/relay-chain-simulation.md.
"""

import numpy as np


class Clocks:
    """One clock for each node of every trial, set again from the messages it hears."""

    def __init__(self, settings, shape, rng):
        self.settings, self.rng = settings, rng
        # Every clock is as wrong as its limit, fast or slow: worse than real crystals
        self.rate = rng.choice([-1, 1], size=shape) * settings["error_ppm"] * 1e-6
        self.error_s, self.set_at_s = np.zeros(shape), np.zeros(shape)
        self.sent = self.clashes = 0
        self.smallest_gap_s, self.largest_offset_s = np.inf, 0.0

    def late_s(self, at_s):
        """Error of every clock. at_s holds one time for each trial."""
        return self.error_s + self.rate * (at_s[:, None] - self.set_at_s)

    def gap_s(self, sender, start_s, following, next_start_s, pause_s):
        """Silence between two turns in a row, with the clocks as they are before the first one."""
        rows = np.arange(len(sender))
        return pause_s + self.late_s(next_start_s)[rows, following] - self.late_s(start_s)[rows, sender]

    def hear(self, sender, start_s, heard, trusted, synchronised):
        """Nodes that heard a message set their clock from it, if trusted.

        trusted: the news of the message is at least as recent as theirs. synchronised: nodes that
        expect the message, whose offset from the sender tells how early they must start listening.
        """
        rows = np.arange(len(sender))
        late = self.late_s(start_s)
        offset = np.abs(late - late[rows, sender][:, None])[heard & synchronised]
        self.largest_offset_s = max(self.largest_offset_s, offset.max(initial=0))
        measured = late[rows, sender][:, None] + self.settings["hop_delay_s"] + \
            self.settings["timestamp_error_s"] * self.rng.standard_normal(late.shape)
        adopt = heard & trusted
        adopt[:, 0] = False  # the base gives the time
        self.error_s = np.where(adopt, measured, self.error_s)
        self.set_at_s = np.where(adopt, start_s[:, None], self.set_at_s)
