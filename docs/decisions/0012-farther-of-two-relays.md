# 0012: people come after the farther of the two relays they hear best

* **Status:** chosen by Claude on 2026-12-26 while the user is away. Easy to change: only the entrance applies the rule
* **Details:** [moving-team-001](../experiments/moving-team-001.md)

## Context

People walk, and the map follows them some rounds later. A person who speaks after the relay that hears them has already spoken waits for the next round. The rule so far (move for 6 dB, after 3 rounds) was assumed.

## Options

| | Gain | Cost |
|---|---|---|
| Nearest relay, 6 dB for 3 rounds | Simple | At the far end 99 % of the alarms take up to 10.9 s, over PER-01 |
| The same, quicker | None | More changes of the map, and slower alarms |
| Always one relay ahead | The best while walking | In a few tunnels fewer messages arrive, because a person who is the bridge between two relays speaks too early |
| People speak before the relays beyond theirs | Never late while placing | Slower alarms in the middle of the network |
| **The farther of the two heard best, if both are heard well** | 9.2 s at most at the far end, more messages in their round, fewer changes while placing | The rule has one more case, for people who hear no relay well |

These times are with news good for 3 rounds. After [decision 0013](0013-news-good-for-four-rounds.md) the chosen rule takes at most 9.9 s.

## Choice

The last one. It needs no new bytes, because people already report the two relays they hear best.
