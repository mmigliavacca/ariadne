# Requirements

Version 0.9, 2026-12-27. Draft: the user has confirmed the scope, the environment and the team. Most numeric limits are still assumptions.

Ariadne is a radio mesh that carries telemetry from a team moving through an underground tunnel, to monitor the team's status and report emergencies. These requirements are used to compare radio technologies, to set up the simulations, and in the end to define the hardware. They do not choose a technology.

## How to read the tables

* **Origin.** `User`: stated by the user. `Source [n]`: taken from a source listed in [resources](resources/requirements-sources.md). `Source [n], adapted`: a source sets a similar value for another context. `Assumed`: our choice, to be confirmed. `Derived`: calculated from other rows.
* **Verify.** A: analysis or calculation. S: simulation. T: test on hardware. I: inspection of design or documents.
* Rows that say "should" only change a candidate's score. All the others can reject it.
* Terms such as delivery ratio, latency and coverage are defined in [metrics](metrics.md).

## Open questions

None at the moment. Values marked `Assumed` can still be changed by the user.

Answered by the user on 2026-12-24: type of tunnel, gas, route length, team size, destination of data and alarms, use of relays, voice and video, smallest cross-section, water level, market, light relays, limit of 50 relays, raised to 75 in rough rock and then to 100 on 2026-12-26.

## Environment and operation

| ID | Condition | Value | Verify | Origin |
|---|---|---|---|---|
| ENV-01 | Tunnel type | Water channel or mine tunnel. Walls of concrete or bare rock, rarely of metal. Dry to wet. | I | User. Wetness: Assumed |
| ENV-02 | Route length from the entrance | Up to 10 000 m. A 2000 m route is also simulated, as an easier case. | I | 10 000 m: User. 2000 m: Assumed |
| ENV-03 | Cross-section | Reference: 1.5 m wide, 2.0 m high. Wider tunnels up to 6 m × 5 m are also simulated. | I | Reference: User. Wider tunnels: Assumed |
| ENV-04 | Bends and junctions | At least one 90° bend and one junction in the reference route. A straight route is only the best case. | I | Assumed |
| ENV-05 | Team size | Usually 2 to 4 people, 10 at most | I | User |
| ENV-06 | Team layout | One group within 100 m, or two groups up to 500 m apart | I | Assumed |
| ENV-07 | Movement speed | 1.2 m/s walking, 3 m/s maximum | I | Source [3]: measured mean of 1.15 m/s, cited emergency walking of 1.40 m/s to 3.00 m/s |
| ENV-08 | Mission length | 8 h. Walking 10 000 m and back at 1.2 m/s takes 4.6 h without stops. | I | Assumed |
| ENV-09 | Air | -10 °C to 40 °C, up to 100 % relative humidity, dust, smoke possible | I | Assumed |
| ENV-10 | Existing infrastructure | No power, cable, GNSS or cellular coverage in the tunnel | I | Assumed |
| ENV-11 | Water on the floor | Usually puddles, up to 0.3 m deep | I | User |
| ENV-12 | People in the tunnel | One person can block much of the 1.5 m width, so every run includes people between the antennas | I | Derived from ENV-03 |

## Functions

| ID | Requirement | Value | Verify | Origin |
|---|---|---|---|---|
| FUN-01 | The status of every team member must reach a base station at the tunnel entrance. | All members | S, T | User |
| FUN-02 | Every alarm must reach the base station and all team members in the same connected part of the network, even when that part has lost the base station. | All members | S, T | Recipients: User. Without the base station: Assumed |
| FUN-03 | The device must raise these alarms: manual button, no movement, sensor limit exceeded, contact lost. | 4 types | T | Assumed |
| FUN-04 | The base station must be able to send an evacuation order, confirmed by each device. | All members | S, T | Assumed |
| FUN-05 | Status must include identity, time, position, movement, heart rate, gas readings, temperature and battery level. | 24 B payload, 32 B until version 0.8 | A | Sensors and alarms: User. List and size: Assumed. Gas is read from a certified detector apart ([0018](decisions/0018-gas-detector-apart.md)): User. See [traffic](#traffic) |
| FUN-06 | Images and video are out of scope. Short text is in scope. | Text up to 100 B | I | Video: User. Text: Assumed |
| FUN-07 | The team must be able to extend the network with relays while walking, and the system must say when to place the next one. | 10 s or less per relay, with gloves | T | Relays: User. Time and guidance: Assumed |
| FUN-08 | Devices must store data while disconnected and send it after reconnecting, alarms first. | 8 h of status | S, T | Assumed |
| FUN-09 | Position should be known along the tunnel. | 60 m or better, updated every 60 s or less | S, T | Source [4], adapted: 200 ft and 60 s in US coal mines |
| FUN-10 | The team must be able to collect relays on the way back without cutting off anyone who is farther from the entrance. The system must warn before a relay that is still needed is switched off. | No path lost because of a collected relay | S, T | Collection: User. Warning: Assumed |
| FUN-11 | The system must also work when relays are left in the tunnel. | No function depends on collection | I | User: relays are collected in most cases, not always |
| FUN-12 | Voice should be available if it is feasible without weakening any other requirement. | 1 push-to-talk channel | S, T | User, who expects it not to be feasible |

## Performance

Each value applies to every required scenario separately, not to an average over scenarios. Results are judged on the worst team member and the worst scenario.

| ID | Requirement | Value | Verify | Origin |
|---|---|---|---|---|
| PER-01 | Alarm latency, from trigger to display at the base station, while a path exists | 10 s or less at the 99th percentile, never more than 30 s. Goal: 2 s | S, T | 30 s: Source [5]. Goal: Source [6], adapted. 10 s: Assumed |
| PER-02 | Alarm delivery ratio within 30 s, while a path exists | 99.9 % or more | S, T | Assumed. See [below](#what-a-long-chain-requires) |
| PER-03 | An alarm raised without a path must be repeated until confirmed, and delivered after the path returns. | 100 %, within 30 s of the path returning | S, T | Assumed |
| PER-04 | The person who raised an alarm must see whether it was received. | Shown within 30 s | S, T | Assumed |
| PER-05 | Status interval for each person | 30 s or less | S, T | Assumed. [4] accepts 60 s for position |
| PER-06 | Status delivery ratio | 99 % or more | S, T | Derived from PER-07 and PER-08, see [below](#why-status-needs-99-) |
| PER-07 | Contact-lost alarm, at the base station and on the device | 90 s or less after the last message received | S, T | Assumed. [6] allows 10 min for a failed radio link |
| PER-08 | False contact-lost alarms for the whole team | 0.1 or fewer per 8 h mission | A, S | Assumed |
| PER-09 | Coverage of the route by a path to the base station | 99 % or more of positions | S, T | Assumed |
| PER-10 | Recovery time after the loss of any single relay | 30 s or less, with PER-09 still met | S, T | Redundancy: Source [4], adapted. 30 s: Assumed |
| PER-11 | No-movement alarm | Raised 90 s or less after movement stops, with a warning the wearer can cancel for up to 15 s | T | Source [6]. US practice is 30 s without movement [5] |
| PER-12 | Alarms must meet PER-01 and PER-02 while all other traffic is at its maximum. | Full traffic of 10 people, 3 alarms at the same time | S, T | Assumed |

## Radio rules

| ID | Requirement | Value | Verify | Origin |
|---|---|---|---|---|
| RAD-01 | Every radio must respect the rules for short-range devices in the European Union, also during an emergency. | Table below | A, I | Market in Europe: User. Rules: Source [7], [8] |
| RAD-02 | Duty cycle must be calculated for each transmitter over any continuous hour, counting forwarded messages, confirmations and network control. | Limit of the band used | A, S | Source [7] |
| RAD-03 | Part of the allowed airtime must stay reserved for alarms. | 20 % or more of the limit | A, S | Assumed |
| RAD-04 | The same hardware should be usable in every EU country with no individual licence. National exceptions must be listed for each candidate band. | No licence, one hardware version | I | Market: User. One version: Assumed. The exact list of countries is still to be set, for example the United Kingdom, Switzerland and Norway |
| RAD-05 | The design must allow the declarations needed to sell it in the EU. | Radio equipment (Directive 2014/53/EU), explosive atmospheres for the certified version (Directive 2014/34/EU), cybersecurity (Regulation (EU) 2024/2847, in full from 11 December 2027) | I | Market: User. Dates: Source [15] |

Main candidate bands, from [7]:

| Band | Maximum radiated power | Access rule |
|---|---|---|
| 169.4 MHz to 169.475 MHz | 500 mW (27 dBm) e.r.p. | Duty cycle 1 % or less |
| 433.05 MHz to 434.79 MHz | 10 mW (10 dBm) e.r.p. | Duty cycle 10 % or less |
| 868.0 MHz to 868.6 MHz | 25 mW (14 dBm) e.r.p. | Duty cycle 1 % or less, or listening techniques |
| 869.4 MHz to 869.65 MHz | 500 mW (27 dBm) e.r.p. | Duty cycle 10 % or less, or listening techniques |
| 2400 MHz to 2483.5 MHz, any use | 10 mW (10 dBm) e.i.r.p. | None |
| 2400 MHz to 2483.5 MHz, wideband data | 100 mW (20 dBm) e.i.r.p., with density limits | Listening or similar techniques |

* **Italian exception to check.** The national plan allows non-specific short-range use of 862 MHz to 870 MHz without a licence (note 110B), but asks for a general authorisation for LPWAN systems in 865 MHz to 868 MHz, 868.0 MHz to 868.6 MHz and 869.40 MHz to 869.65 MHz (note 110F) [9]. It is not clear whether a private LoRa mesh counts as an LPWAN system. This must be settled before one is chosen, and the plans of the other countries must be checked in the same way.
* Other bands, such as 5 GHz and ultra-wideband, have not been checked yet. A candidate that uses them needs its own check.

## Safety and security

| ID | Requirement | Value | Verify | Origin |
|---|---|---|---|---|
| SAF-01 | Explosive gas is uncommon but possible, so a version of the worn device and of the relay certified for explosive atmospheres must be feasible. Equipment without certification is used only where the site's risk assessment excludes explosive gas. | Certified version feasible for both devices | I | Gas risk: User. Rules: Source [10], [11]. Interpretation: Assumed |
| SAF-02 | In a mine with firedamp, worn devices and relays must keep working in an explosive atmosphere. Category M2 is switched off in that case, which would stop the alarms. | Group I, category M1 | I | Source [10]. Choice of M1: Derived |
| SAF-05 | In a water channel where explosive gas is possible, the equipment category must follow the site's risk assessment. | Group II, category 1, 2 or 3 | I | Source [10] |
| SAF-03 | The device must give an audible and visible alarm without the network. | Audible at 10 m in 80 dB(A) of noise | T | Assumed |
| SAF-04 | The system supports the emergency procedures and communications required by law, and does not replace them. | Stated in the documentation | I | Assumed. In Italy, [11] requires signalling to the outside for work positions more than 300 m from the entrance |
| SEC-01 | Messages must be encrypted and authenticated, with protection against replay. | AES-128 or stronger | I, T | Assumed. Heart rate is health data [12] |
| SEC-02 | A lost or stolen device must be removable from the network. | Removable without collecting the other devices | T | Assumed |

## Hardware

These are limits for the later hardware definition, not a design.

| ID | Requirement | Value | Verify | Origin |
|---|---|---|---|---|
| HW-01 | Battery life of a worn device | 12 h or more at 40 °C and at -10 °C | A, T | Source [4]: normal shift plus 4 h, 12 h minimum |
| HW-02 | Battery life of a relay | 24 h or more | A, T | Source [4], adapted: standby power of fixed equipment |
| HW-03 | Mass | Worn device 300 g or less, relay 120 g or less | I, T | Light relay with one 18650 cell: User. 120 g: Assumed, with a 48 g cell [16]. A version certified for explosive gas may weigh more |
| HW-04 | Relays for the 10 000 m route | 50 or fewer, and 3 kg or less per person in a team of 2. In rough rock 100 or fewer, and 6 kg or less. Where the walls are more uneven than about 10 cm RMS, the guaranteed route is shorter than 10 000 m | A, S | Number: User, see [decision 0007](decisions/0007-network-size.md). Weight: Derived from HW-03 |
| HW-05 | Protection against water and dust | Worn device IP67. Relay IP68, 1 m for 24 h | T | Assumed, from ENV-11 |
| HW-06 | Radio performance must be met with the worn device on the body and the relay on a wall or on the floor above the water, not only in open space. | Antenna position and body loss included in every run | S, T | Assumed |
| HW-07 | Parts should be available from more than one supplier, or have an equivalent. | Radio module and battery | I | Assumed |
| HW-08 | Average power of a relay, from one 18650 cell | 0.35 W or less, receiving included | A, T | Derived: 11.9 Wh minimum [16], 70 % usable in the cold (assumed), over 24 h (HW-02) |

## What these values imply

### Traffic

* Status payload, 24 B: identity 1, position 4, movement 1, heart rate 1, oxygen saturation 1, battery 1, temperature 1, four gas readings 8, alarm flags 1, two relays and their signal 4, spare 1. The time is that of the round in the header. Network headers and security add to this.
* The relay nearest the entrance forwards the status of everyone. In a band with a duty cycle limit, this leaves a fixed airtime for each message:

| Team | Status messages per hour | Payload rate | Airtime per message, 1 % duty cycle | Airtime per message, 10 % duty cycle |
|---|---|---|---|---|
| 4 people | 480 | 34 bit/s | 60 ms | 600 ms |
| 10 people | 1200 | 85 bit/s | 24 ms | 240 ms |

* The airtime already leaves out the 20 % reserved for alarms (RAD-03). Confirmations and network control must fit in the same time.
* Duty cycle can therefore reject a slow radio before range does, unless messages are combined, the status interval is longer, or listening techniques are used.

### Relay spacing

On a 10 000 m route, more relays make each radio link shorter but add weight. To survive the loss of any one relay (PER-10), each link must also work over two intervals.

| Relays | Average spacing | Two intervals | Weight per person at 120 g, team of 2 | Team of 4 |
|---|---|---|---|---|
| 20 | 500 m | 1000 m | 1.2 kg | 0.6 kg |
| 50 | 200 m | 400 m | 3 kg | 1.5 kg |
| 100 | 100 m | 200 m | 6 kg | 3 kg |

Light relays make a spacing of 200 m realistic, and this changes the comparison between bands. In the reference tunnel, 2450 MHz is better than 869.5 MHz only beyond about 160 m to 200 m, or 230 m to 290 m with a 90° corner. At 200 m the two are close, at 400 m 2450 MHz is better. See [band-comparison-001](experiments/band-comparison-001.md). Both bands go on to the simulations.

The [mesh simulation](experiments/mesh-simulation-001.md) finds that 50 relays with a spare path cover 10 000 m in smooth concrete, but not in rough rock. There the user raised the limit to 75, with the antenna 0.3 m from the wall. A [better model of the rock](experiments/rock-model-001.md) shows that this covers 90 % of the simulated tunnels only up to a wall roughness of about 8 cm RMS. At 10 cm, 75 relays reach 7.7 km or more in 90 % of the tunnels with LoRa at 2.4 GHz alone, the radio of [decision 0005](decisions/0005-one-band.md), and 8 km with both bands. The user first chose to keep 75 relays and guarantee a shorter route there, then raised the limit to 100. With LoRa these cover 10 km in 90 % of the tunnels at 10 cm, 7.1 km at 12.5 cm and 4.9 km at 15 cm ([hundred-relays-001](experiments/hundred-relays-001.md#route)). These counts assume that every relay is put in the best place. A team guided by its devices uses about 11 % more relays, and at 10 cm 100 relays reach 8.8 km in 90 % of the tunnels ([placing-signal-001](experiments/placing-signal-001.md)).

If no technology covers 400 m with corners, the options are more relays, closer pairs of relays near corners, or a weaker PER-10. That choice belongs to the user.

### What a long chain requires

* With 50 hops, a delivery ratio of 99.9 % from end to end needs 99.998 % on each hop, after repetitions.
* With 50 hops, 10 s from end to end leaves 0.2 s for each hop, repetitions included. The 2 s goal leaves 0.04 s, which excludes slow radios.

### Why status needs 99 %

Contact is declared lost after 90 s, which is three missed messages in a row. If losses are independent, 9600 messages per mission (10 people, 8 h) give this many false alarms:

| Status delivery ratio | False contact-lost alarms per mission |
|---|---|
| 95 % | 1.2 |
| 98 % | 0.08 |
| 99 % | 0.01 |

Real losses come in bursts, so 98 % leaves no margin and 99 % is used. The simulations must check PER-08 directly.

### Proving 99.9 %

To show a delivery ratio of 99.9 % with 95 % confidence, a scenario needs about 3000 simulated alarms with no failure, or more if some fail. Simulation plans must allow for this number.

## Changes

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | First draft, before the user's answers |
| 0.2 | 2026-12-24 | User's answers: water channels and mines, 10 km, 2 to 4 people, relays collected on the way back, gas possible, voice only if feasible. New: ENV-11, FUN-10, FUN-11, FUN-12, SAF-05. Open questions renumbered. |
| 0.3 | 2026-12-24 | User's answers: reference tunnel 1.5 m × 2.0 m, puddles, product for Europe, light relays with one 18650 cell. Up to 50 relays of 120 g. Band comparison added. New: ENV-12, RAD-05, HW-08. |
| 0.4 | 2026-12-24 | User confirmed the limit of 50 relays. No open questions left. |
| 0.5 | 2026-12-24 | User raised the limit to 75 relays in rough rock (HW-04), after the mesh simulation. |
| 0.6 | 2026-12-24 | HW-04: in rock rougher than about 8 cm RMS the user accepts a route shorter than 10 km. Relay spacing updated with the new rock model. |
| 0.7 | 2026-12-25 | The user excluded the dual band. Shorter route in rough rock updated for one band. |
| 0.8 | 2026-12-26 | User raised the limit to 100 relays (HW-04) and set 12 people as the largest network. Status shortened from 32 B to 24 B (FUN-05), so that three fit in each message. |
| 0.9 | 2026-12-27 | Relay spacing: the route with 100 relays is shorter when a team is guided by its devices. FUN-05: the user chose a certified gas detector apart. No limit changed. |
