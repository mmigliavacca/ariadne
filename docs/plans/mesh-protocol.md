# Mesh protocol

* **Status:** complete proposal, to be discussed with the user. [Section 14](#14-decisions) lists the decisions.
* **Reference code:** [`turns.py`](../../simulation/turns.py) (map and turns), [`messages.py`](../../simulation/messages.py) (bytes), [`node.py`](../../simulation/node.py) (what each node decides alone).
* **Diagrams:** drawn from the same code by [`draw_protocol.py`](../../simulation/draw_protocol.py).

## 1. In short

The relays stand in a line, and one node speaks at a time. A message leaves the entrance, passes from relay to relay to the far end, and comes back collecting data. This is a **round**, and rounds follow each other without end.

| | 10 people | 4 people |
|---|---|---|
| One round with 100 relays | 5.9 s | 5.5 s |
| One round with 75 relays | 4.6 s | 4.2 s |
| One round with 20 relays | 1.8 s | 1.4 s |

**The radio is LoRa at 2.4 GHz alone,** see [decision 0005](../decisions/0005-one-band.md). The protocol would also work with others. [Relay-chain-007](../experiments/relay-chain-007.md) compares it with FSK at 869.5 MHz.

## 2. Nodes, numbers and the map

* **Three kinds of node:** the entrance (E), relays (R) and worn devices (P, one for each person).
* **Number.** Every device has a fixed number, written once when the kit is prepared: 0 the entrance, 1 to 100 the relays, spares included, 101 to 112 the people. The number says who a device is, never where it stands or in which order it is placed. The number of a broken or lost device simply stays unused. See [decision 0008](../decisions/0008-fixed-number-and-key.md).
* **Map.** For each number, the node it comes after. This makes a tree with the entrance as its root. Every node keeps the same map, with a version. The places come only from the placement, see [section 7](#7-placing-moving-and-collecting).
* **People** are in the map as short branches of a relay near them, see [section 7](#7-placing-moving-and-collecting).

## 3. Turns

Every node works out the turns from the map. It walks the tree from the entrance: down the first branch, back to the junction, down the next one. Branches of the same node follow the order of their numbers.

![A chain](images/turns-chain.svg)

* **Out or back.** The first message of a node goes *out*, if somebody comes after it. All its other messages come *back*.
* **Number of turns.** A network of n nodes, entrance and people included, takes 2 n - 1 turns, however many junctions it has.
* **Free turn.** One more turn at the end, for devices that are not in the map, or to send the map.
* **Length of a round.** b nodes have somebody after them, so b messages go out: b × t(out) + (2 n - b) × t(back), free turn included.

| Turn, with the pause of 2 ms | Out, 58 B | Back and free, 120 B |
|---|---|---|
| LoRa 2.4 GHz, SF7, 812 kHz | 19.4 ms | 32.8 ms |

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
| Turn | 1 | 0 to 225 |
| Sender | 1 | Number of the node |
| Head | 1 | Who gives the time: 0 the entrance, or a temporary head, see [section 10](#10-relays-lost) |
| Check code | 8 | At the end of the message, see [section 12](#12-security) |

The evacuation order is in every header, so a node learns it from any message it hears.

### Out, 58 B

![Message out](images/message-out.svg)

| | Field | Bytes | Content |
|---|---|---|---|
| 1 | Header | 8 | |
| 2 | Presence | 15 | One bit for each number: heard in this round, directly or through others |
| 3 | Received | 2 | One bit for each person: their alarm has reached the entrance |
| 4 | Heard | 2 | One bit for each person: the entrance heard them in the round before the one of this news. See [section 9](#the-time-to-the-entrance) |
| 5 | Change of the map | 4 | See below |
| 6 | Version of the change | 1 | |
| 7 | Alarms | 2 | One bit for each person with an alarm |
| 8 | Not online | 15 | One bit for each number, as known at the entrance |
| 9 | Surely offline | 1 | One relay reported as *offline* and not only *to check*. If there are more, one each round |
| 10 | Check code | 8 | |

### Back, 120 B

![Message back](images/message-back.svg)

| | Field | Bytes | Content |
|---|---|---|---|
| 1 to 7 | As in the message out | 34 | |
| 8 | Evacuation seen | 2 | One bit for each person who confirmed the order |
| 9 to 11 | Three statuses | 72 | First those of people with an alarm not received yet, then those due in this round |
| 12 | Report | 4 | A request, the report of one relay, or the links of the person who sends |
| 13 | Check code | 8 | |

**What the entrance says is in both** (fields 3 to 6). Beyond a lost relay the news can arrive only through a person, whose message goes back. An earlier version had these fields only in the messages out: some people there would never have seen that their alarm had been received ([hundred-relays-001](../experiments/hundred-relays-001.md)). Only the list of the devices not online stays in the messages out.

### Status of one person, 24 B

| Field | Bytes | Field | Bytes |
|---|---|---|---|
| Person | 1 | Four gas readings | 8 |
| Position | 4 | Types of the alarms active: button, no movement, gas or other limit, contact lost | 1 |
| Movement | 1 | Relay heard best, and its signal | 2 |
| Heart rate | 1 | Second relay, and its signal | 2 |
| Oxygen saturation | 1 | Free | 1 |
| Battery | 1 | | |
| Temperature | 1 | | |

The time and the sequence number are those of the round, in the header: a status is measured in the round in which it leaves.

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

### Map, 120 B, and request, 44 B

Both use the free turn, which is long enough for the map.

| Map | Bytes | Request | Bytes |
|---|---|---|---|
| Header | 8 | Header | 8 |
| Time | 4 | Request, as a change of the map | 4 |
| For each of the 112 numbers, the node it comes after, 7 bits each. 127: not in the map | 98 | Status, for a person: it carries their alarm even if they are not in the map | 24 |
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

Relay R2 passes on, in round 1000, the first announcement that R5 comes after R4. The alarm of P1 is active and received. In round 999 the entrance heard P1 and P2. The check code is left at zero.

```
00 03 e8 06 00 02 02 00                       header
07 00 00 00 00 00 00 00 00 00 00 00 00 00 00  presence: E, R1, R2
01 00                                         received: P1
03 00                                         heard: P1, P2
31 05 00 04                                   change: R5 after R4, in 3 rounds
07                                            version 7
01 00                                         alarms: P1
00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  not online: nobody
00                                            surely offline: nobody
00 00 00 00 00 00 00 00                       check code
```

## 5. What is sent, and how often

No message holds the state of everybody. Data are shared among rounds.

| Data | Refreshed | 100 relays, 10 people | 75 relays, 10 people | 20 relays, 4 people |
|---|---|---|---|---|
| Alarms, confirmations, evacuation order | Every round | 5.9 s | 4.6 s | 1.4 s |
| Presence of every relay and person | Every round | 5.9 s | 4.6 s | 1.4 s |
| Status of each person | Three for each round: every 3 or 4 rounds with 10 people, 1 or 2 with 4 | 24 s at most, 20 s on average | 19 s, 15 s | 2.7 s, 1.8 s |
| Battery and links of each relay | One for each round | 9.9 min | 5.8 min | 27 s |

**The relay nearest the entrance** does the same work as any other. With nobody after it but the next relay, in each round it sends one message out and one back: 58 + 120 = **178 B**. It never sends 100 relay states and 10 statuses together: relays take one bit each, and the statuses come three at a time.

**Whose turn it is.** Three people in each round, in the order of their numbers, and each round goes on from where the last one stopped. With 10 people somebody waits 3 or 4 rounds. A person in alarm takes the place of one of them.

A person due in a round puts their status in their own turn, and it reaches the entrance in the same round. Simulated in rock with up to 100 relays and one lost, 99.3 % to 99.4 % arrive this way ([hundred-relays-001](../experiments/hundred-relays-001.md#statuses)). That meets PER-06 on average, but not in 5 tunnels out of 30, where the share is between 95 % and 99 %. With 15 cm of roughness the average is 98.8 %, under PER-06.

**A lost status is not asked for again.** It was tried and it does not help: beyond a lost relay the request comes a round late, and losses come in groups. Sending more often works better. With 10 people, 0.1 % of the intervals are longer than the 30 s of PER-05, 0.7 % in the worst tunnel ([statuses-001](../experiments/statuses-001.md)). After one lost status 36 s to 41 s pass with 100 relays.

## 6. When a node may speak

Three rules, checked before each turn. They keep two nodes from speaking together even when messages are lost.

| Rule | Why |
|---|---|
| It has news of the entrance from the last 4 rounds, this one included | A node may speak even if this round has not reached it, but not with an old idea of the network. When a message passes from somebody to a node whose turn has already gone, the news waits a round: 4 rounds allow for three such steps ([news-age-001](../experiments/news-age-001.md)) |
| Its map has the version in force | Two maps would give two different orders |
| A change is announced in 3 rounds, and applies in the fourth | A node that heard no announcement is silent by then |

| State | Enters when | Does |
|---|---|---|
| **Active** | Recent news and the right map | Speaks in its turns, listens in the others |
| **Old map** | Hears a version it does not have | Listens. The message out repeats the last four changes, one for each round, and the node applies those it misses. If they are not enough, it asks for the map in a free turn |
| **Silent** | No news for 4 rounds | Listens all the time |
| **Temporary head** | No news for one more round, and its turn comes before it hears anybody | Starts rounds of its own, see [section 10](#10-relays-lost) |

## 7. Placing, moving and collecting

![Placing a relay](images/placing.svg)

The person walks on after the green light, in round 1. The rest goes on alone, in 5 to 6 rounds: 30 s to 36 s with 100 relays and 10 people, 7 s to 8 s with 20 relays and 4 people. One change at a time is announced, so one relay can enter every 4 rounds.

| What the new relay hears | Where it goes |
|---|---|
| Only the last relays | After the last one |
| A relay nearby is not online | In its place |
| Two consecutive relays whose link is too weak, both better than they hear each other | Between them |
| Any other case | A new branch, which never changes the existing order |

* **Two devices ask in the same free turn.** Neither is heard. Each tries again after 3 rounds, or 4 at random.
* **People** move along the tunnel, so their relay changes. A person comes after **the farther of the two relays they hear best**, if they hear both well (10 dB of margin), otherwise after the one they hear well. Somebody who hears no relay well goes with the farthest relay of the others. When this has pointed to another relay for 3 rounds, the entrance moves them, and people who go to the same relay move with one change. Everything it needs is in the [report](#report-4-b) of each person. Nobody is cut off in the meantime, because anyone who hears a person passes on their data. See [moving-team-001](../experiments/moving-team-001.md).

### Collecting

On the way back only the last relay of a branch can be taken away. It decides alone whether to show **"collect me"**, and does so when all of this holds:

* **No relay comes after it,** in its own map and in the changes already announced, apart from those reported as not online. An announced change can't be withdrawn, so there is no need to wait until it applies.
* **The whole team is here.** Every person after it has a strong link (10 dB of margin) with this relay, or with somebody who has one, and so on from person to person. Somebody who was not heard for 3 rounds, and whom nobody else hears, turns the signal off.
* It is not cut off from the entrance.

This is also true on the way in, just after a relay is placed. A switch for the way back is proposed in [sensors and user experience](sensors-and-user-experience.md#6-coming-back), with the lights and sounds of the relay.

**The relay taken stays on.** The team carries it, and it goes on working until nobody needs it: somebody hears well (10 dB) a relay that stays, and all the others are linked to them. Then it asks to leave by itself. If the team is around a corner, this happens a few steps later, without stopping.

| Step | When, with 75 relays and rounds of 4.0 s |
|---|---|
| Somebody takes relay 75 and presses its button | |
| Relay 75 sees that it is no longer needed. Its next message back carries the request | Usually at once |
| The entrance checks that no relay online comes after 75, and announces the change in the next message out | Within 1 round |
| Relay 74 hears the announcement: **it knows that it is the last** | Typically 4 s after the button, 8 s at most |
| The change applies everywhere, and relay 75 turns itself off | 3 rounds later |
| The team reaches relay 74, which shows "collect me" | At once in 84 % of the cases, within 7 s in the others, if the team is gathered |

* **If the signal stays off,** the team comes close to the relay, about 2 m from one person to the next. With people 8 m apart the relay stays dark in 1.6 % of the cases with 4 people and 4.1 % with 10. Gathered, in 0.8 % and 0.4 %.
* **One change.** Removing a relay also moves its people to the relay before it. Without this rule a relay with the team next to it would always have somebody after it, and would never be the last.
* **Why one person is enough.** People block those who walk behind them. Next to the last relay, usually only the first person hears the relay before well. If everybody had to, the signal would stay off in about half of the cases. The others are reached through the first person, so this needs worn devices to repeat the messages of others.
* **A lost relay** does not block the others. The entrance also accepts to remove a relay when all those after it are reported as not online. They leave the map with the same change.
* **At a junction,** the relay where the branches start waits until all of them have been collected.
* A relay passes a request back for 3 rounds, and the one that asks repeats it until it hears the announcement.

Times are simulated with the radio signal of 30 rock tunnels, see [collecting-radio-001](../experiments/collecting-radio-001.md). They were found with shorter messages. They follow the length of the round, so with 100 relays they are about 1.5 times longer.

### Somebody stays behind

Decided, see [0014](../decisions/0014-warning-for-people-left-behind.md). While the team carries a relay to the next one, somebody can stay behind and lose the link. Each worn device knows who hears whom, because everybody sends their links in every message.

1. **The warning.** It starts when somebody has no strong chain of links (15 dB of margin), from person to person, to its wearer or to a relay that is on, for 2 rounds and at least 2 s. It says who is missing, and stops in the same way.
2. **Those ahead stop,** and those behind close up.
3. **If the missing person is not heard at all for 3 rounds,** those ahead go back until somebody hears them.
4. **Not where there is no link:** if the group itself has no news from the entrance, it goes on until it does.
5. **A button** silences the warning when the team can see that everybody is there.

It costs no bytes. In the simulation, when somebody stops, the time without a path falls from 8.7 % to 2.3 % and the longest gap from 238 s to 73 s. For somebody 100 m behind it helps little, from 3.2 % to 2.7 %, because the link is lost all at once at a corner. So the team should still walk together. See [left-behind-001](../experiments/left-behind-001.md).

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
| Length of a round, for each branch more | | 1 message back instead of out: 13 ms |
| Relays | | 0 to 1 more for a side tunnel at 90° in the median tunnel, 5 at most ([relay-chain-002](../experiments/relay-chain-002.md)) |
| Airtime of the junction | 1 out, 1 back | 1 out, k back. At 869.5 MHz this counts, see [section 11](#11-airtime-at-8695-mhz) |

**Placing in two branches at once** needs nothing more: each relay asks in the free turn, and the changes are announced one after the other.

## 9. Alarms and evacuation

1. The alarm starts in the next turn of the person's device: its bit, and their status in the first place.
2. Every node that hears it repeats it, in both directions.
3. The entrance sets the *received* bit in the next round. The device shows that the alarm has arrived, and stops putting its status first.
4. The others see the alarm in the first message that carries it.
5. Without a confirmation the device repeats the alarm in every round, for as long as it takes (PER-03).

**Worst case without losses:** the person is at the far end and has just spoken. The alarm waits one round, then comes back along the chain. With 10 people this is 5.9 + 3.3 = 9.2 s with 100 relays, and 4.6 + 2.5 = 7.1 s with 75.

**Three alarms together:** the three bits travel in the same round. So do the three statuses.

**A person who is not in the map** sends the alarm with the request, in the free turn.

### The time to the entrance

Asked for by the user on 2026-12-26. Each device shows how long its messages really take to reach the entrance, and not a value worked out from the length of the chain.

1. The device sends in its own turn and notes the time.
2. In the next round the entrance says, with one bit for each person, whom it heard. The answer comes with the news, so the device knows which round it is about.
3. If the bit is on, the message arrived in that round. The turns give the moment, since a round always runs in the same order.
4. If the bit is off, the message counts as arrived when a later one does. An alarm works in the same way, because it is repeated in every round.

**On the screen:** the longest time of the last minute, counted from the turn before, so that it covers a button pressed at any moment. If no answer comes for more than two rounds, the time grows until one does.

* **The age of the news is not enough.** It measures only the way from the entrance to the device.
* **An answer can be lost too.** Then the device shows a time that is too long, never too short.
* **Cost:** 2 B in each message.

### Evacuation

The order is a bit in every header, so it reaches everybody within one round. Each device confirms with its own bit, after the person has pressed the button. The entrance shows who has not confirmed.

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

1. **The part beyond falls silent** after 4 rounds without news, and listens for one more.
2. **Its first relay becomes the temporary head.** The turns decide: the relay nearest the entrance is the first to speak, and the others hear it before their own turn. No vote is needed.
3. **Alarms keep reaching the team** in that part. The *received* bit never comes, so the device shows that the entrance does not know.
4. **The entrance makes only the changes that repair the cut.** The part beyond then misses few versions.
5. **When the path returns,** the news of the entrance wins over any temporary head. Each node that hears it takes the time, the round and the missing change, and passes them on in the same round.

If two parts have different heads, the one nearer the entrance wins.

## 11. Airtime at 869.5 MHz

The figures of this section are for the earlier messages of 48 B and 99 B. **Not needed with LoRa at 2.4 GHz,** the radio chosen in [decision 0005](../decisions/0005-one-band.md): there the rounds follow each other without a wait. This section only matters if 869.5 MHz comes back.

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
* **Fixed key.** All the devices of a kit have the same key, written once by cable or contact together with the number. It must be shared, because every relay reads and rewrites the messages. See [decision 0008](../decisions/0008-fixed-number-and-key.md).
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
| News good for | 4 rounds | Simulated, [news-age-001](../experiments/news-age-001.md) |
| Announcements of a change | 3 rounds | Follows from the previous one |
| Silent rounds before a report | 3 | Simulated, [relay-chain-002](../experiments/relay-chain-002.md) |
| Rounds before a temporary head | 4 + 1 | Checked in logic only |
| Changes repeated | The last 4 | Checked in logic only |
| Signal for *offline* | 6 dB of margin | Simulated |
| Moving a person to another relay | After 3 rounds | Simulated |
| A request passed back for | 3 rounds | Simulated |
| A relay is heard well | 10 dB of margin | As when placing. Simulated |
| A strong link between people | 10 dB of margin | Simulated |
| A strong link, for somebody left behind | 15 dB of margin, for 2 rounds and 2 s | Simulated |
| Largest airtime at 869.5 MHz | 8 % | From RAD-03. Not used at 2.4 GHz |

### Battery

A relay may listen all the time: with one 18650 cell it lasts 95 h in the worst case (LoRa at 2.4 GHz, old cell, cold, a whole team attached to it), over the 24 h of HW-02, and an ordinary relay 238 h with a new cell. A worn device lasts 41 h in the worst case. Every node listens all the time ([0011](../decisions/0011-always-listening.md)). Listening only when needed stays an option, for relays far from the team. The rule that loses no alarm in the simulation is this:

* A relay listens in the turns of the nodes up to 4 steps away in the map, and in the free turn.
* It listens all the time if in the round before it missed a node next to it, if a person is within 2 steps, or if it has had no news for 4 rounds.
* People and the entrance always listen all the time.

An ordinary relay then lasts 2.3 times as long. The worst relay and the worn devices gain nothing. Listening only one or two steps away is not safe: with 10 people it loses 2 % of the alarms when a relay stops ([listening-001](../experiments/listening-001.md)).

## 14. Decisions

**Decided by the user:** the scheduled chain as the base, an order found while placing, data grouped on the way back, relays not online recognised, junctions handled if possible, LoRa at 2.4 GHz alone ([0005](../decisions/0005-one-band.md)), worn devices that repeat the messages of others ([0006](../decisions/0006-worn-devices-repeat.md)), at most 100 relays and 12 people ([0007](../decisions/0007-network-size.md)), fixed numbers and key ([0008](../decisions/0008-fixed-number-and-key.md)), on each device the measured time to the entrance, and the warning for people left behind while collecting ([0014](../decisions/0014-warning-for-people-left-behind.md)).

**Chosen while simulating, easy to change:** three short statuses in each message ([0009](../decisions/0009-three-short-statuses.md)), people after the farther of the two relays they hear best ([0012](../decisions/0012-farther-of-two-relays.md)), and news good for 4 rounds ([0013](../decisions/0013-news-good-for-four-rounds.md)).

No choice waits for the user. What is not solved is in [section 16](#16-open).

## 15. What has been checked

| What | How | Result |
|---|---|---|
| One sender at a time, any single loss | Logic, 200 random networks with junctions, relays added, replaced and removed | No two senders. Everybody else is reached |
| Bytes and map | Code, 200 random networks | Every node gets the same turns from the map it receives |
| Cut and repair | Logic, 100 random networks, also with 10 % of the messages lost | One temporary head for each part. After the repair the alarm waiting beyond reaches the entrance |
| Alarms with radio losses | Simulated in rock, up to 100 relays, one lost, 10 people and 3 alarms | 99 % within 9.2 s, all those with a path within 15.2 s. With links 10 dB weaker 99 % within 11.6 s, over PER-01. See [statuses-001](../experiments/statuses-001.md#alarms) |
| The time to the entrance shown on a device | The same simulation | The next alarm was not later than shown in 99.1 % to 99.96 % of the cases |
| Alarms in ns-3 | Up to 100 relays and these messages, [hundred-relays-ns3-001](../experiments/hundred-relays-ns3-001.md) and [news-age-001](../experiments/news-age-001.md#in-ns-3) | Without fading, all 1798 alarms arrive in the same turn. With fading every alarm with a path arrives in both simulators |
| Alarms in OMNeT++ | 75 relays and the earlier messages, [relay-chain-005](../experiments/relay-chain-005.md) | It agrees with ns-3 |
| One junction at 90° | Simulated in rock and concrete, [relay-chain-002](../experiments/relay-chain-002.md) | All alarms with a path arrive |
| Collecting | Radio signal of 30 rock tunnels, and logic with up to 30 % of the messages lost | With LoRa and the team gathered, the relay stayed dark in 0.8 % of the cases with 4 people and 0.4 % with 10. The longest wait on arrival was 6.9 s |
| Somebody left behind | Radio signal of 30 rock tunnels, [left-behind-001](../experiments/left-behind-001.md) | When somebody stops, a quarter of the time without a path. Little help for somebody 100 m behind |
| Statuses of 10 people | Simulated in the same tunnels, [statuses-001](../experiments/statuses-001.md) | One every 24 s or less, apart from losses. Asking again for the lost ones made it worse |
| Listening only when needed | Simulated in the same tunnels, with a relay that stops during the alarm, [listening-001](../experiments/listening-001.md) | Up to 4 steps away, and all the time near people or when a neighbour is missing: no alarm lost or late. One or two steps: 2 % lost |
| People who walk ahead of the map | Radio signal of 30 rock tunnels, placing, walking in and out, [moving-team-001](../experiments/moving-team-001.md) and [news-age-001](../experiments/news-age-001.md) | 99 % of the alarms within 9.4 s even at the far end of the route with a relay lost, and within 9.9 s with links 10 dB weaker |
| A person linked only through others | The same tunnels, all 10 people with an alarm when a relay stops, [news-age-001](../experiments/news-age-001.md) | Every alarm with a path arrives: none lost of 34 020. With news good for 3 rounds 3 were lost |
| Battery life | Calculated from the turns and the datasheets | A relay lasts 95 h and a worn device 41 h in the worst case, see [hundred-relays-001](../experiments/hundred-relays-001.md#battery) |
| Real boards | Not done | |

**PER-06 is not met in the worst tunnels,** see [section 5](#5-what-is-sent-and-how-often).

**Not checked with radio losses:** more than one junction, the message of a relay that enters, the temporary head and the return, security. The logic check of a cut assumes turns of equal length, and that a node listens all the time while it is cut off.

## 16. Open

* Two kits in the same tunnel. Their keys differ, but their turns would collide.
* A second alarm of a different kind from the same person: the confirmation does not tell them apart.
* A relay that works but is heard by nobody because its receiver is broken.
* **A person who follows 100 m behind while collecting** still has no path for 2.7 % of the walk, even with the warning.
