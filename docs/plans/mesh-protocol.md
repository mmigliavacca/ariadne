# Mesh protocol

* **Status:** draft. The base is decided in [0004](../decisions/0004-scheduled-relay-chain.md). The rules below are proposals until they are simulated.
* **Code:** [`simulation/turns.py`](../../simulation/turns.py) holds the logic of the turns, without radio.

## Round

One message at a time is in the network. It leaves the entrance, passes from relay to relay to the far end, and comes back collecting data. This is a round.

* **Out:** time, version of the map, confirmations, alarms for the team, evacuation order, relays not online.
* **Back:** alarms first, then the status of one or two people, and one presence bit for each node.
* **Free turn:** at the end of each round, for devices that are not in the map yet.

A network of n nodes, entrance and people included, takes 2 n - 1 turns, whatever the number of branches. A node works out its turns from the messages it hears, so it only has to keep time for a few rounds.

## Order of the relays

Every node keeps the same small map: who comes after whom. Each relay has a fixed identity from the factory, and its place in the map comes only from the placement.

1. A new relay is switched on and listens for one round. It hears the relays nearby and measures them.
2. It shows green if it hears the last two relays with enough margin. The person can walk on.
3. It asks to join in the free turn. The entrance gives the change a number and sends it out in two consecutive rounds.
4. Every node applies the change from the same round. A node with an old map stays silent, and asks a neighbour for what it missed.

Every message says how recent the news from the entrance is. A node may send in its turn, even if this round has not reached it yet, while its news is of the last three rounds. A change is announced in two rounds and applies in the third, so a node that missed it is already silent by then.

| Case | Where the new relay goes |
|---|---|
| It hears only the last relays | At the end |
| A relay nearby is not online | In its place |
| It hears two consecutive relays whose link is too weak, and hears both better | Between them |
| Any other case | A new branch, which never changes the existing order |

Only the last relay of a branch can be collected. For any other relay the system warns that it is still needed.

## Junctions

The map is a tree. The message goes down the first branch, comes back to the junction, then goes down the next one. People are handled as short moving branches of the relay they hear best.

The first relay of each branch must hear the junction relay and the one before it. Then the loss of the junction relay cuts neither branch. This may need extra relays around the corner, not counted yet.

## Relays not online

Every relay sends in every round, even without data. Whoever hears it sets its presence bit.

* **Missing for 3 rounds:** the relay is declared not online, to the entrance and to the team. The 3 is an assumption, to be set by the simulation.
* **Offline or unknown:** if a node near the silent relay is online, that relay is *offline*. Relays beyond an interruption are *unknown*, because nobody online is close enough to hear them.
* **Early warning:** each relay also reports its battery and the quality of its links, one relay per round.

One lost relay leaves the others connected. Two consecutive lost relays cut the network. The part without the entrance elects the relay nearest to it as temporary head after 3 silent rounds, and alarms keep reaching the team there.

## Estimated times

Calculated, without lost messages. LoRa uses SF7, 812 kHz at 2.4 GHz and 250 kHz at 869.5 MHz. Messages are 48 B out and 59 B back: a 16 B header, 11 B of presence bits and 32 B of status or alarms. Each turn adds 1 ms. The first and second attempts are the worst case for an alarm raised just after its turn.

| Radio | Relays, people | Round | Alarm at the entrance, first / second attempt | Relay not online after 3 rounds |
|---|---|---|---|---|
| LoRa 2.4 GHz | 50, 4 | 1.9 s | 2.9 s / 4.8 s | 5.7 s |
| LoRa 2.4 GHz | 75, 10 | 3.0 s | 4.5 s / 7.5 s | 8.9 s |
| FSK 869.5 MHz, 50 kbit/s | 75, 10 | 2.0 s | 3.0 s / 5.0 s | 5.9 s |
| LoRa 869.5 MHz | 75, 10 | 9.2 s | 14.2 s / 23.4 s | 27.7 s |

With 75 relays and 10 people on LoRa at 2.4 GHz, 10 rounds fit in 30 s. That is exactly one status per person (PER-05), with no room for a repeat. Two statuses per message leave room, and bring the round to 3.6 s and the second attempt to 9.3 s. LoRa at 869.5 MHz misses PER-01.

## Checked so far

`test_turns.py` builds 200 random networks from 60 changes each: relays added at the end, in the middle, on new branches, replaced and collected.

* With every single relay lost in turn, all the others are reached and heard, and exactly the lost one is reported offline.
* With 30 % of receptions lost and 20 % of the nodes on an old map, two nodes never send in the same turn.

These checks assume that every node hears those one and two steps away. They say nothing about radio margins.

## Next

1. Simulate the chain in `mesh.py` with fading, people, failures and clock errors, and compare it with flooding on the same tunnels, seeds and traffic.
2. Set from it the number of silent rounds, the statuses per message and the repeats of a change, and check false offline reports.
3. Cross-check in OMNeT++ with FLoRa, then on a few real boards.

## Open

* How the two maps merge when an interrupted network is joined again, if relays were added in both parts.
* Keys, and how a new relay proves that it belongs to the team (SEC-01, SEC-02).
* Relays around a corner at a junction.
