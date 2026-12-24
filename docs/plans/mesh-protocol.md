# Mesh protocol

* **Status:** draft. The base is decided in [0004](../decisions/0004-scheduled-relay-chain.md). The rules below are proposals until they are simulated.
* **Code:** [`simulation/turns.py`](../../simulation/turns.py) holds the logic of the turns, without radio.

## Round

One message at a time is in the network. It leaves the entrance, passes from relay to relay to the far end, and comes back collecting data. This is a round.

* **Out:** time, version of the map, confirmations, alarms for the team, evacuation order, relays not online.
* **Back:** alarms first, then the status of one or two people, and one presence bit for each node.
* **Free turn:** at the end of each round, for devices that are not in the map yet.

A network of n nodes, entrance and people included, takes 2 n - 1 turns, whatever the number of branches. A node works out its turns from the messages it hears, so it only has to keep time for a few rounds.

## Messages

| Part | Out, 48 B | Back, 99 B |
|---|---|---|
| Header: round 3, map version 1, turn 2, sender 1, age of the news 1, check code 8 | 16 B | 16 B |
| Presence in this round, one bit for each node | 11 B | 11 B |
| Relays not online, as known at the entrance | 11 B | |
| Confirmations, one bit for each person | 2 B | 2 B |
| Alarms, one bit for each person | 2 B | 2 B |
| Evacuation order | 1 B | |
| Change of the map | 4 B | |
| Two statuses of 32 B, those of people with an alarm first | | 64 B |
| Report of one relay: identity, battery, quality of its two links | | 4 B |
| Free | 1 B | |

A message never holds the state of everybody. Data are shared among rounds:

| Data | Refreshed | With 75 relays and 10 people: FSK / LoRa 2.4 GHz |
|---|---|---|
| Alarms, presence of every relay and person | Every round | 2.8 s / 4.0 s |
| Status of each person, two for each round | Every 5 rounds with 10 people, every 2 with 4 | 14 s / 20 s |
| Battery and links of each relay, one for each round | Every 75 rounds with 75 relays | 3.5 min / 5 min |

With 10 people and LoRa, the status arrives every 20 s against the 30 s of PER-05. One lost status is not made up for in time, so PER-06 must be checked.

The simulations up to run 013 had 93 B messages back. They missed the alarm bits and the relay report.

## Time

The entrance gives the time. A node sets its clock from each message it hears, if the news of that message is at least as recent as its own. The pause between two turns is 2 ms, and a node starts listening at least 1.3 ms early. Simulated: ordinary ±20 ppm crystals are then enough, see [relay-chain-003](../experiments/relay-chain-003.md). In ns-3, listening from 1.5 ms before to 1.5 ms after the expected start, clocks up to 80 ppm work and 100 ppm with 50 µs of timestamp error does not, see [relay-chain-004](../experiments/relay-chain-004.md).

## Airtime

**Proposed, not confirmed by the user.** At 869.5 MHz a node may transmit for 10 % of the time (RAD-02), and we plan with 8 % (RAD-03). A node with c branches sends 1 + c messages in each round, so short networks with rounds in a row would break the limit. The next round waits until no node goes over 8 %. Every node works out the same wait from the map. Simulated: up to 44 % without the wait, 8 % with it, and the slowest alarms stay the same, see [relay-chain-006](../experiments/relay-chain-006.md).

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

The first relay of each branch must hear the junction relay and the one before it. Then the loss of the junction relay cuts neither branch. Simulated: a side tunnel at 90° needs 0 to 1 relays more than a straight one in the median tunnel, and up to 5. The best place for the first one is the crossing itself, see [relay-chain-002](../experiments/relay-chain-002.md).

## Relays not online

Every relay sends in every round, even without data. Whoever hears it sets its presence bit.

* **Missing for 3 rounds:** the relay is declared not online, to the entrance and to the team. Simulated: a real loss is always found, within 14 s with 75 relays, or 16 s with a pause of 2 ms and 10 people. It is then called *offline* only if a nearby relay used to hear it well and nobody is near that stretch. Otherwise it is *to check*, shown without an alarm sound. False *offline* reports are 0.1 per 8 h at most, see [relay-chain-002](../experiments/relay-chain-002.md).
* **Offline or unknown:** if a node near the silent relay is online, that relay is *offline*. Relays beyond an interruption are *unknown*, because nobody online is close enough to hear them.
* **Early warning:** each relay also reports its battery and the quality of its links, one relay per round.

One lost relay leaves the others connected. Two consecutive lost relays cut the network. The part without the entrance elects the relay nearest to it as temporary head after 3 silent rounds, and alarms keep reaching the team there.

## Times

Simulated in [relay-chain-001](../experiments/relay-chain-001.md) with one relay lost. These runs had a pause of 1 ms between turns. With 2 ms the round takes 3.9 s for LoRa with 10 people, and the 99th percentile is 6.2 s. Messages were 48 B out and 93 B back.

| Radio | 75 relays, 10 people: round | Alarm at the entrance, 99th percentile / maximum |
|---|---|---|
| LoRa 2.4 GHz | 3.7 s | 6.0 s / 9.8 s |
| FSK 869.5 MHz, 50 kbit/s | 2.5 s | 4.1 s / 6.3 s |

LoRa at 869.5 MHz is too slow: calculated without losses, one round takes about 11 s with 75 relays and 10 people, and an alarm up to 18 s.

## Checked so far

`test_turns.py` builds 200 random networks from 60 changes each: relays added at the end, in the middle, on new branches, replaced and collected.

* With every single relay lost in turn, all the others are reached and heard, and exactly the lost one is reported offline.
* With 30 % of receptions lost and 20 % of the nodes on an old map, two nodes never send in the same turn.

Independent versions in ns-3 and in OMNeT++, where each node decides alone, give the same results: [relay-chain-004](../experiments/relay-chain-004.md) and [005](../experiments/relay-chain-005.md).

The checks in `test_turns.py` assume that every node hears those one and two steps away. Radio losses are in [relay-chain-001](../experiments/relay-chain-001.md).

## Next

1. Measure timestamp errors and switching times on a few real boards.

## Open

* How the two maps merge when an interrupted network is joined again, if relays were added in both parts.
* Keys, and how a new relay proves that it belongs to the team (SEC-01, SEC-02).
* How a part cut off, which kept its own time, takes the time of the entrance again.
* Relays placed in two branches at the same time.
