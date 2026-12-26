# Mesh protocol

* **Status:** complete proposal, to be discussed with the user. [Section 14](#14-to-confirm) lists what is decided and what is not.
* **Reference code:** [`turns.py`](../../simulation/turns.py) (map and turns), [`messages.py`](../../simulation/messages.py) (bytes), [`node.py`](../../simulation/node.py) (what each node decides alone).
* **Diagrams:** drawn from the same code by [`draw_protocol.py`](../../simulation/draw_protocol.py).

## 1. In short

The relays stand in a line, and one node speaks at a time. A message leaves the entrance, passes from relay to relay to the far end, and comes back collecting data. This is a **round**, and rounds follow each other without end.

| | LoRa 2.4 GHz | FSK 869.5 MHz, 50 kbit/s |
|---|---|---|
| One round with 75 relays and 10 people | 4.0 s | 2.8 s |
| One round with 20 relays and 4 people | 1.2 s | 0.8 s |

**The radio is LoRa at 2.4 GHz alone,** see [decision 0005](../decisions/0005-one-band.md). FSK at 869.5 MHz stays in the tables for comparison. The protocol works with either one.

## 2. Nodes, numbers and the map

* **Three kinds of node:** the entrance (E), relays (R) and worn devices (P, one for each person).
* **Number.** Every device has a fixed number, written once when the kit is prepared: 0 the entrance, 1 to 75 the relays, spares included, 76 to 87 the people. The number says who a device is, never where it stands or in which order it is placed. The number of a broken or lost device simply stays unused. Fixed numbers are a proposal, see [decision 0008](../decisions/0008-fixed-number-and-key.md).
* **Map.** For each number, the node it comes after. This makes a tree with the entrance as its root. Every node keeps the same map, with a version. The places come only from the placement, see [section 7](#7-placing-moving-and-collecting).
* **People** are in the map as short branches of the relay they hear best.

## 3. Turns

Every node works out the turns from the map. It walks the tree from the entrance: down the first branch, back to the junction, down the next one. Branches of the same node follow the order of their numbers.

![A chain](images/turns-chain.svg)

* **Out or back.** The first message of a node goes *out*, if somebody comes after it. All its other messages come *back*.
* **Number of turns.** A network of n nodes, entrance and people included, takes 2 n - 1 turns, however many junctions it has.
* **Free turn.** One more turn at the end, for devices that are not in the map, or to send the map.
* **Length of a round.** b nodes have somebody after them, so b messages go out: b × t(out) + (2 n - b) × t(back), free turn included.

| Turn, with the pause of 2 ms | Out, 48 B | Back and free, 99 B |
|---|---|---|
| LoRa 2.4 GHz, SF7, 812 kHz | 17.0 ms | 28.0 ms |
| FSK 869.5 MHz, 50 kbit/s | 11.6 ms | 19.8 ms |

![One turn](images/turn.svg)

A lost message does not stop the round. The next node knows the time of its own turn from the messages it heard before, and has usually heard the node before the silent one.

## 4. Messages

All numbers are unsigned, with the first byte the most significant. In a set of bits, bit k is in byte k / 8, from the least significant bit.

### Header, 8 B, and check code, 8 B

In every message. Anyone can read the header, nobody can change it without the key.

| Field | Bytes | Content |
|---|---|---|
| Round | 3 | Counts from the start of the mission, never goes back |
| Map version | 1 | Version in force |
| Flags | 1 | Bits 0 and 1: kind of message. Bits 2 and 3: age of the news, in rounds. Bit 4: **evacuation order** |
| Turn | 1 | 0 to 175 |
| Sender | 1 | Number of the node |
| Head | 1 | Who gives the time: 0 the entrance, or a temporary head, see [section 10](#10-relays-lost) |
| Check code | 8 | At the end of the message, see [section 12](#12-security) |

The evacuation order is in every header, so a node learns it from any message it hears.

### Out, 48 B

![Message out](images/message-out.svg)

| | Field | Bytes | Content |
|---|---|---|---|
| 1 | Header | 8 | |
| 2 | Presence | 11 | One bit for each number: heard in this round, directly or through others |
| 3 | Not online | 11 | One bit for each number, as known at the entrance |
| 4 | Received | 2 | One bit for each person: their alarm has reached the entrance |
| 5 | Alarms | 2 | One bit for each person with an alarm |
| 6 | Change of the map | 4 | See below |
| 7 | Version of the change | 1 | |
| 8 | Surely offline | 1 | One relay reported as *offline* and not only *to check*. If there are more, one each round |
| 9 | Check code | 8 | |

### Back, 99 B

![Message back](images/message-back.svg)

| | Field | Bytes | Content |
|---|---|---|---|
| 1 | Header | 8 | |
| 2 | Presence | 11 | As above |
| 3 | Evacuation seen | 2 | One bit for each person who confirmed the order |
| 4 | Alarms | 2 | One bit for each person with an alarm |
| 5, 6 | Two statuses | 64 | First those of people with an alarm not received yet, then those due in this round |
| 7 | Report | 4 | A request, the report of one relay, or the links of the person who sends |
| 8 | Check code | 8 | |

### Status of one person, 32 B

| Field | Bytes | Field | Bytes |
|---|---|---|---|
| Person | 1 | Four gas readings | 8 |
| Time | 4 | Sequence number | 2 |
| Position | 4 | Types of the alarms active: button, no movement, gas or other limit, contact lost | 1 |
| Movement | 1 | Relay heard best, and its signal | 2 |
| Heart rate | 1 | Second relay, and its signal | 2 |
| Oxygen saturation | 1 | Free | 2 |
| Battery | 1 | | |
| Temperature | 2 | | |

The list of the data is an assumption, see FUN-05 in the [requirements](../requirements.md). The two relays let the entrance follow a person along the tunnel.

### Report, 4 B

| First byte | Then |
|---|---|
| Number of a relay | Battery, and the signal of its two best links towards the entrance: 1 B each |
| Bit 7 set | A request to change the map, in the same format as a change. It goes before any report |
| Relay heard best, when the sender is a person | The second relay (7 bits), whether each of the two is heard well (2 bits), and one bit for each person with a strong link: 3 B in all |

People send their links in every message, because the last relay needs them fresh to know when it can be collected. They only send their own requests. Relays pass on those of others.

### Change of the map, 4 B

| Byte 0 | Byte 1 | Byte 2 | Byte 3 |
|---|---|---|---|
| Bits 0 to 3: kind. Bits 4 and 5: rounds before it applies | Node | Before | After |
| *Move* | People who move together, one bit for each | (2 B) | The relay they now come after |

Kinds: none, at the end or on a new branch, between two relays, in the place of a lost one, remove, move people, send the map.

### Map, 99 B, and request, 52 B

Both use the free turn.

| Map | Bytes | Request | Bytes |
|---|---|---|---|
| Header | 8 | Header | 8 |
| Time | 4 | Request, as a change of the map | 4 |
| For each of the 87 numbers, the node it comes after, 7 bits each. 127: not in the map | 77 | Status, for a person: it carries their alarm even if they are not in the map | 32 |
| Alarms | 2 | | |
| Check code | 8 | Check code | 8 |

### Question, 24 B, and answer, 40 B

For a device just switched on, which does not know the mission yet. Both use the free turn, and the fixed key instead of the key of the mission.

| Question | Bytes | Answer | Bytes |
|---|---|---|---|
| Header | 8 | Header: round and turn now | 8 |
| Random number | 8 | The same random number | 8 |
| | | Mission value | 16 |
| Check code | 8 | Check code | 8 |

The two bits for the kind of message are all taken: these two use bit 5 of the flags.

### An example

Relay R2 passes on, in round 1000, the first announcement that R5 comes after R4. The alarm of P1 is active and received. The check code is left at zero.

```
00 03 e8 06 00 02 02 00           header
07 00 00 00 00 00 00 00 00 00 00  presence: E, R1, R2
00 00 00 00 00 00 00 00 00 00 00  not online: nobody
01 00                             received: P1
01 00                             alarms: P1
21 05 00 04                       change: R5 after R4, in 2 rounds
07                                version 7
00                                surely offline: nobody
00 00 00 00 00 00 00 00           check code
```

## 5. What is sent, and how often

No message holds the state of everybody. Data are shared among rounds.

| Data | Refreshed | 75 relays, 10 people: FSK / LoRa 2.4 GHz | 20 relays, 4 people |
|---|---|---|---|
| Alarms, confirmations, evacuation order | Every round | 2.8 s / 4.0 s | 0.8 s / 1.2 s |
| Presence of every relay and person | Every round | 2.8 s / 4.0 s | 0.8 s / 1.2 s |
| Status of each person | Two for each round: every 5 rounds with 10 people, every 2 with 4 | 14 s / 20 s | 1.6 s / 2.3 s |
| Battery and links of each relay | One for each round | 3.5 min / 5 min | 16 s / 23 s |

**The relay nearest the entrance** does the same work as any other. With nobody after it but the next relay, in each round it sends one message out and one back: 48 + 99 = **147 B**. It never sends 75 relay states and 10 statuses together: relays take one bit each, and the statuses come two at a time.

A person due in a round puts their status in their own turn, and it reaches the entrance in the same round. Simulated in rock with one relay lost, 99.0 % to 99.6 % of the statuses arrive this way ([relay-chain-007](../experiments/relay-chain-007.md)). That meets PER-06 on average, but not in the worst tunnels: in 6 to 8 tunnels out of 30 the share is under 99 %, usually between 96 % and 99 %. One tunnel falls to 90 %, mostly because some people there have no path at all. A lost status comes again after 7 s with 4 people and LoRa, and after 20 s with 10 people. In this last case 40 s pass between two statuses, over the 30 s of PER-05.

## 6. When a node may speak

Three rules, checked before each turn. They keep two nodes from speaking together even when messages are lost.

| Rule | Why |
|---|---|
| It has news of the entrance from the last 3 rounds, this one included | A node may speak even if this round has not reached it, but not with an old idea of the network |
| Its map has the version in force | Two maps would give two different orders |
| A change is announced in 2 rounds, and applies in the third | A node that heard neither announcement is silent by then |

| State | Enters when | Does |
|---|---|---|
| **Active** | Recent news and the right map | Speaks in its turns, listens in the others |
| **Old map** | Hears a version it does not have | Listens. The message out repeats the last four changes, one for each round, and the node applies those it misses. If they are not enough, it asks for the map in a free turn |
| **Silent** | No news for 3 rounds | Listens all the time |
| **Temporary head** | No news for one more round, and its turn comes before it hears anybody | Starts rounds of its own, see [section 10](#10-relays-lost) |

## 7. Placing, moving and collecting

![Placing a relay](images/placing.svg)

The person walks on after the green light, in round 1. The rest goes on alone, in 16 s to 20 s with LoRa and 75 relays, 11 s to 14 s with FSK. One change at a time is announced, so one relay can enter every 3 rounds.

| What the new relay hears | Where it goes |
|---|---|
| Only the last relays | After the last one |
| A relay nearby is not online | In its place |
| Two consecutive relays whose link is too weak, both better than they hear each other | Between them |
| Any other case | A new branch, which never changes the existing order |

* **Two devices ask in the same free turn.** Neither is heard. Each tries again after 3 rounds, or 4 at random.
* **People** move along the tunnel, so their relay changes. The entrance announces it when another relay is better by 6 dB for 3 rounds, and moves people who walk together with one change. It is not urgent: anyone who hears a person passes on their data.

### Collecting

On the way back only the last relay of a branch can be taken away. It decides alone whether to show **"collect me"**, and does so when all of this holds:

* **No relay comes after it,** in its own map and in the changes already announced, apart from those reported as not online. An announced change can't be withdrawn, so there is no need to wait until it applies.
* **The whole team is here.** Every person after it has a strong link (10 dB of margin) with this relay, or with somebody who has one, and so on from person to person. Somebody who was not heard for 3 rounds, and whom nobody else hears, turns the signal off.
* It is not cut off from the entrance.

**The relay taken stays on.** The team carries it, and it goes on working until nobody needs it: somebody hears well (10 dB) a relay that stays, and all the others are linked to them. Then it asks to leave by itself. If the team is around a corner, this happens a few steps later, without stopping.

| Step | When, with 75 relays |
|---|---|
| Somebody takes relay 75 and presses its button | |
| Relay 75 sees that it is no longer needed. Its next message back carries the request | Usually at once |
| The entrance checks that no relay online comes after 75, and announces the change in the next message out | Within 1 round |
| Relay 74 hears the announcement: **it knows that it is the last** | Typically 4 s after the button, 8 s at most |
| The change applies everywhere, and relay 75 turns itself off | 2 rounds later |
| The team reaches relay 74, which shows "collect me" | At once in 84 % of the cases, within 7 s in the others, if the team is gathered |

* **If the signal stays off,** the team comes close to the relay, about 2 m from one person to the next. With people 8 m apart the relay stays dark in 1.6 % of the cases with 4 people and 4.1 % with 10. Gathered, in 0.8 % and 0.4 %.
* **One change.** Removing a relay also moves its people to the relay before it. Without this rule a relay with the team next to it would always have somebody after it, and would never be the last.
* **Why one person is enough.** People block those who walk behind them. Next to the last relay, usually only the first person hears the relay before well. If everybody had to, the signal would stay off in about half of the cases. The others are reached through the first person, so this needs worn devices to repeat the messages of others.
* **A lost relay** does not block the others. The entrance also accepts to remove a relay when all those after it are reported as not online. They leave the map with the same change.
* **At a junction,** the relay where the branches start waits until all of them have been collected.
* A relay passes a request back for 3 rounds, and the one that asks repeats it until it hears the announcement.

Times are simulated with the radio signal of 30 rock tunnels, see [collecting-radio-001](../experiments/collecting-radio-001.md).

## 8. Junctions

A junction is a node with more than one branch. No special messages are needed: after each branch the turn comes back to the junction, which then speaks to the next one.

**One rule for placing:** the first relay of each branch must hear the relay at the junction *and* the one before it. Then no single relay cuts a branch off.

### One junction

![One junction](images/turns-one-junction.svg)

R2 speaks three times. Its turn 2 already gave the news to both R3 and R5. Turn 8 brings back the data of the first branch, and turn 14 those of the second.

### More junctions

![Two junctions](images/turns-two-junctions.svg)

![A junction inside a side tunnel](images/turns-nested.svg)

![A crossing](images/turns-crossing.svg)

| Case | How it works |
|---|---|
| Two junctions in a row | R3 finishes its branches before R1 opens its second one |
| A junction inside a side tunnel | The same rule again, one level down |
| A crossing with k ways on | The relay at the crossing speaks 1 + k times |
| Two tunnels from the entrance | The entrance is the junction |
| Tunnels that meet again | The map stays a tree, cut at one point. The relays at the two ends also hear each other, and that extra link only helps |

What junctions cost:

| | Chain | With junctions |
|---|---|---|
| Turns | 2 n - 1 | 2 n - 1, the same |
| Length of a round, for each branch more | | 1 message back instead of out: 11 ms with LoRa, 8 ms with FSK |
| Relays | | 0 to 1 more for a side tunnel at 90° in the median tunnel, 5 at most ([relay-chain-002](../experiments/relay-chain-002.md)) |
| Airtime of the junction | 1 out, 1 back | 1 out, k back. At 869.5 MHz this counts, see [section 11](#11-airtime-at-8695-mhz) |

**Placing in two branches at once** needs nothing more: each relay asks in the free turn, and the changes are announced one after the other.

## 9. Alarms and evacuation

1. The alarm starts in the next turn of the person's device: its bit, and their status in the first place.
2. Every node that hears it repeats it, in both directions.
3. The entrance sets the *received* bit in the next round. The device shows that the alarm has arrived, and stops putting its status first.
4. The others see the alarm in the first message that carries it.
5. Without a confirmation the device repeats the alarm in every round, for as long as it takes (PER-03).

**Worst case without losses:** the person is at the far end and has just spoken. The alarm waits one round, then comes back along the chain. With 75 relays and 10 people this is 4.0 + 2.1 = 6.1 s with LoRa, and 2.8 + 1.5 = 4.3 s with FSK.

**Three alarms together:** the three bits travel in the same round. The details of the third come one round later.

**A person who is not in the map** sends the alarm with the request, in the free turn.

**Evacuation.** The order is a bit in every header, so it reaches everybody within one round. Each device confirms with its own bit, after the person has pressed the button. The entrance shows who has not confirmed.

## 10. Relays lost

### One relay

![The relay at the junction is lost](images/turns-junction-lost.svg)

Its turns pass in silence. The others stay connected, because each hears two relays back. Nobody changes the map until the relay is replaced or removed.

| Report | When | How it is shown |
|---|---|---|
| **Offline** | Missing for 3 rounds, a relay nearby used to hear it with 6 dB of margin or more, and nobody is in that stretch | With a sound, at the entrance and to the team |
| **To check** | Missing for 3 rounds, but the signal was weak or people are in the way | On the map, without a sound |
| **Unknown** | Beyond an interruption, so nobody can hear it | On the map, with the point of the interruption |
| **At risk** | Low battery, or a link that gets worse | On the map |

### Two in a row

![Two relays in a row are lost](images/turns-cut.svg)

1. **The part beyond falls silent** after 3 rounds without news, and listens for one more.
2. **Its first relay becomes the temporary head.** The turns decide: the relay nearest the entrance is the first to speak, and the others hear it before their own turn. No vote is needed.
3. **Alarms keep reaching the team** in that part. The *received* bit never comes, so the device shows that the entrance does not know.
4. **The entrance makes only the changes that repair the cut.** The part beyond then misses few versions.
5. **When the path returns,** the news of the entrance wins over any temporary head. Each node that hears it takes the time, the round and the missing change, and passes them on in the same round.

If two parts have different heads, the one nearer the entrance wins.

## 11. Airtime at 869.5 MHz

**Not needed with LoRa at 2.4 GHz,** the radio chosen in [decision 0005](../decisions/0005-one-band.md): there the rounds follow each other without a wait. This section only matters if 869.5 MHz comes back.

At 869.5 MHz a node may transmit for 10 % of the time (RAD-02), and we plan with 8 % (RAD-03). At 2.4 GHz there is no such limit.

A node with c branches sends 1 + c messages in each round. In a short network the rounds follow each other quickly, and a node with many people around would break the limit. So the next round waits until no node goes over 8 %. Every node works out the same wait from the map.

| Network, everybody after the same node | Busiest node: FSK alone / both bands, no wait | Time between rounds with the 8 % rule |
|---|---|---|
| No relays, 10 people | **44 %** / **31 %** | 2.3 s |
| 5 relays, 4 people | **28 %** / **20 %** | 1.2 s |
| 5 relays, 10 people | **35 %** / **24 %** | 2.6 s |
| 20 relays, 10 people | **19 %** / **14 %** | 2.6 s |
| 75 relays, 10 people | 7.4 % / 5.1 % | No wait: 2.8 s / 4.0 s |
| 75 relays, 10 people, 3 side branches | 8.9 % / 6.2 % | 3.2 s / no wait: 4.2 s |
| 75 relays, the team far away | 1.1 % / 0.8 % | No wait: 2.4 s / 3.4 s |

Bold is over the legal limit. The wait costs little: the slowest alarms are those of long networks, which don't wait. A fixed 3 s between rounds is slower, with alarms up to 13 s instead of 6.3 s with both bands, and it reaches 8.6 % in one case. See [relay-chain-006](../experiments/relay-chain-006.md) and [007](../experiments/relay-chain-007.md).

## 12. Security

A proposal for SEC-01 and SEC-02, not simulated.

* **Encryption:** AES-128 in CCM mode ([RFC 3610](https://www.rfc-editor.org/rfc/rfc3610)). The header is protected and readable, the rest is encrypted. The check code of 8 B is one of the sizes allowed.
* **Fixed key.** All the devices of a kit have the same key, written once by cable or contact together with the number. It must be shared, because every relay reads and rewrites the messages. This is a proposal, see [decision 0008](../decisions/0008-fixed-number-and-key.md).
* **Mission value.** The entrance makes 16 random bytes when somebody starts a new mission. Every device works out the key of the mission from the fixed key and this value, with AES-CMAC ([RFC 4493](https://www.rfc-editor.org/rfc/rfc4493)). It is random and not a clock or a counter, so it never repeats, even with another entrance.
* **Never the same nonce twice.** Round, turn, sender and head make the nonce, under the key of the mission. A node speaks once in a turn, and the rounds of one head never go back.
* **Joining.** A device just switched on sends a question with a random number. A device already in the mission answers with the mission value and the same number. So a recording is useless, and the entrance does not have to be in reach. A device follows nobody before this answer.
* **Restarts.** The entrance saves the mission value, and the round number every 4096 rounds. When it is switched on it listens and asks first. It resumes the mission, from the next multiple of 4096 that nobody has used. A temporary head does the same with its own rounds.
* **Copies.** A message with a round already passed under the same head is ignored.
* **A device is stolen.** The entrance removes its number from the map. That does not stop somebody who can read the key from it, now or in later missions. At the base the whole kit gets a new key. The chip should keep the key where it can't be read.
* **Before leaving,** all the devices are switched on near the entrance for a few seconds. They get the mission, and those that don't work are found.

## 13. Time and fixed values

A node sets its clock from each message it hears, if the news of that message is at least as recent as its own. Ordinary ±20 ppm crystals are enough. Up to 80 ppm between two nodes works, and 100 ppm with 50 µs of timestamp error does not ([relay-chain-004](../experiments/relay-chain-004.md)).

| Value | Proposed | Origin |
|---|---|---|
| Pause between two turns | 2 ms | Simulated, [relay-chain-003](../experiments/relay-chain-003.md) |
| Listening before and after the expected start | 1.5 ms | Simulated in ns-3 and OMNeT++ |
| News good for | 3 rounds | Simulated |
| Announcements of a change | 2 rounds | Follows from the previous one |
| Silent rounds before a report | 3 | Simulated, [relay-chain-002](../experiments/relay-chain-002.md) |
| Rounds before a temporary head | 3 + 1 | Checked in logic only |
| Changes repeated | The last 4 | Checked in logic only |
| Signal for *offline* | 6 dB of margin | Simulated |
| Better relay for a person | 6 dB for 3 rounds | Assumed |
| A request passed back for | 3 rounds | Simulated |
| A relay is heard well | 10 dB of margin | As when placing. Simulated |
| A strong link between people | 10 dB of margin | Simulated |
| Largest airtime at 869.5 MHz | 8 % | From RAD-03. Not used at 2.4 GHz |

### Battery

A relay may listen all the time: with one 18650 cell it lasts 96 h in the worst case (LoRa at 2.4 GHz, old cell, cold, a whole team attached to it), over the 24 h of HW-02, and an ordinary relay 238 h with a new cell. A worn device lasts 41 h in the worst case. Listening only in the turns of the nodes one or two steps away, and in the free turn, more than halves the energy of an ordinary relay. It is worth having, but nothing depends on it.

## 14. To confirm

**Decided by the user:** the scheduled chain as the base, an order found while placing, data grouped on the way back, relays not online recognised, junctions handled if possible, LoRa at 2.4 GHz alone ([0005](../decisions/0005-one-band.md)), worn devices that repeat the messages of others ([0006](../decisions/0006-worn-devices-repeat.md)), at most 75 relays and 12 people ([0007](../decisions/0007-network-size.md)).

**Proposed, for the user to choose:**

| Question | Proposal | Otherwise |
|---|---|---|
| Number and key of each device | Fixed, written when the kit is prepared ([0008](../decisions/0008-fixed-number-and-key.md)) | Given by the entrance before each mission: a stolen key opens one mission only, but it takes work every time |

## 15. What has been checked

| What | How | Result |
|---|---|---|
| One sender at a time, any single loss | Logic, 200 random networks with junctions, relays added, replaced and removed | No two senders. Everybody else is reached |
| Bytes and map | Code, 200 random networks | Every node gets the same turns from the map it receives |
| Cut and repair | Logic, 100 random networks, also with 10 % of the messages lost | One temporary head for each part. After the repair the alarm waiting beyond reaches the entrance |
| Alarms with radio losses | Simulated in rock, one relay lost | 99 % within 6.4 s with LoRa and 4.5 s with FSK, 10 people and 3 alarms. All those with a path within 13.1 s, see [relay-chain-007](../experiments/relay-chain-007.md) |
| The same alarms in other simulators | ns-3 and OMNeT++ | Without fading, all 2400 alarms arrive in the same turn. With fading, the 99th percentiles are 6.4 s to 6.5 s in all three |
| One junction at 90° | Simulated in rock and concrete, [relay-chain-002](../experiments/relay-chain-002.md) | All alarms with a path arrive |
| Collecting | Radio signal of 30 rock tunnels, and logic with up to 30 % of the messages lost | With LoRa and the team gathered, the relay stayed dark in 0.8 % of the cases with 4 people and 0.4 % with 10. The longest wait on arrival was 6.9 s |
| Battery life | Calculated from the turns and the datasheets | A relay lasts 32 h and a worn device 29 h in the worst case, see [battery-and-collecting-001](../experiments/battery-and-collecting-001.md) |
| Real boards | Not done | |

**PER-06 is not met in the worst tunnels,** see [section 5](#5-what-is-sent-and-how-often).

**Not checked with radio losses:** more than one junction, a relay that enters, people who change relay, the temporary head and the return, security. The logic check of a cut assumes turns of equal length, and that a node listens all the time while it is cut off.

## 16. Open

* **Statuses with 10 people and LoRa.** This must be solved now that LoRa is the only radio, see [section 5](#5-what-is-sent-and-how-often). Three statuses in each message back, 131 B, would bring each one about every 16 s instead of 20 s, but a round would take 4.7 s instead of 4.0 s, and alarms would be slower. Asking again only for the missing statuses looks better, and is not designed yet.
* Two kits in the same tunnel. Their keys differ, but their turns would collide.
* A second alarm of a different kind from the same person: the confirmation does not tell them apart.
* A relay that works but is heard by nobody because its receiver is broken.
* **A person far behind the others while collecting.** 100 m behind, they have no path for 4 % to 10 % of the walk, and the last relay does not always warn, see [collecting-radio-001](../experiments/collecting-radio-001.md).
* The format of the position.
