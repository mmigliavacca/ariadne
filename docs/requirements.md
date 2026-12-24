# Requirements

Version 0.1, 2026-12-24. Draft: most values are assumptions that the user has not confirmed.

Ariadne is a radio mesh that carries telemetry from a team moving through an underground tunnel, to monitor the team's status and report emergencies. These requirements are used to compare radio technologies, to set up the simulations, and in the end to define the hardware. They do not choose a technology.

## How to read the tables

* **Origin.** `User`: stated by the user. `Source [n]`: taken from a source listed in [resources](resources/requirements-sources.md). `Source [n], adapted`: a source sets a similar value for another context. `Assumed`: our choice, to be confirmed. `Derived`: calculated from other rows.
* **Verify.** A: analysis or calculation. S: simulation. T: test on hardware. I: inspection of design or documents.
* Rows that say "should" only change a candidate's score. All the others can reject it.
* Terms such as delivery ratio, latency and coverage are defined in [metrics](metrics.md).

## Open questions

These answers can change the choice of technology. Until they arrive, the work continues with the assumption in the last column.

| # | Question | Why it matters | Assumption used now |
|---|---|---|---|
| Q1 | What kind of tunnel is it, who is the team, and can there be explosive gas or dust? | Sets geometry, walls and propagation. Explosive gas requires certified equipment, which limits power, battery and available products. | Rock or concrete tunnel, gas possible only in an emergency (ENV-01, SAF-01) |
| Q2 | How long is the route, and how many people are in the team? | Sets the number of hops, the traffic and the number of relays. | 2 km, up to 10 people (ENV-02, ENV-05) |
| Q3 | Where must the data arrive? | A link to the surface or the Internet is a separate system. With no base station, the network can be much smaller. | Base station at the entrance, plus alarms between team members (FUN-01, FUN-02) |
| Q4 | Can the team leave relays along the route? | Without relays, coverage ends where the team's own chain of devices ends. | Yes, up to 20 relays (FUN-07, HW-04) |
| Q5 | Is voice or video needed, or only sensor data and alarms? | Voice and video exclude the low-rate technologies. | Sensor data, alarms and short text only (FUN-06) |
| Q6 | Which country? | Sets bands, power and duty cycle. | Italy (RAD-01) |

## Environment and operation

| ID | Condition | Value | Verify | Origin |
|---|---|---|---|---|
| ENV-01 | Tunnel type | Single main tunnel in rock or concrete, walls dry to wet, with metal parts possible (mesh, rails, pipes) | I | Assumed (Q1) |
| ENV-02 | Route length from the entrance | 2000 m | I | Assumed (Q2) |
| ENV-03 | Cross-section | Width 3 m to 6 m, height 2 m to 5 m | I | Assumed. The measured tunnels in [1] and [2] are 1.8 m to 6.1 m wide and 1.7 m to 4 m high |
| ENV-04 | Bends and junctions | At least one 90° bend and one junction in the reference route. A straight route is only the best case. | I | Assumed |
| ENV-05 | Team size | 4 to 10 people | I | Assumed (Q2) |
| ENV-06 | Team layout | One group within 100 m, or two groups up to 500 m apart | I | Assumed |
| ENV-07 | Movement speed | 1.2 m/s walking, 3 m/s maximum | I | Source [3]: measured mean of 1.15 m/s, cited emergency walking of 1.40 m/s to 3.00 m/s |
| ENV-08 | Mission length | 8 h | I | Assumed |
| ENV-09 | Air | -10 °C to 40 °C, up to 100 % relative humidity, dust, smoke possible | I | Assumed |
| ENV-10 | Existing infrastructure | No power, cable, GNSS or cellular coverage in the tunnel | I | Assumed |

## Functions

| ID | Requirement | Value | Verify | Origin |
|---|---|---|---|---|
| FUN-01 | The status of every team member must reach a base station at the tunnel entrance. | All members | S, T | Monitoring: User. Base station: Assumed (Q3) |
| FUN-02 | Every alarm must reach the base station and all team members in the same connected part of the network, even when that part has lost the base station. | All members | S, T | Alarms: User. Recipients: Assumed (Q3) |
| FUN-03 | The device must raise these alarms: manual button, no movement, sensor limit exceeded, contact lost. | 4 types | T | Assumed |
| FUN-04 | The base station must be able to send an evacuation order, confirmed by each device. | All members | S, T | Assumed |
| FUN-05 | Status must include identity, time, position, movement, heart rate, gas readings, temperature and battery level. | 32 B payload | A | Assumed (Q5). See [traffic](#traffic) |
| FUN-06 | Voice, images and video are out of scope. Short text is in scope. | Text up to 100 B | I | Assumed (Q5) |
| FUN-07 | The team must be able to extend the network with relays while walking, and the system must say when to place the next one. | 10 s or less per relay, with gloves | T | Assumed (Q4) |
| FUN-08 | Devices must store data while disconnected and send it after reconnecting, alarms first. | 8 h of status | S, T | Assumed |
| FUN-09 | Position should be known along the tunnel. | 60 m or better, updated every 60 s or less | S, T | Source [4], adapted: 200 ft and 60 s in US coal mines |

## Performance

Each value applies to every required scenario separately, not to an average over scenarios. Results are judged on the worst team member and the worst scenario.

| ID | Requirement | Value | Verify | Origin |
|---|---|---|---|---|
| PER-01 | Alarm latency, from trigger to display at the base station, while a path exists | 10 s or less at the 99th percentile, never more than 30 s. Goal: 2 s | S, T | 30 s: Source [5]. Goal: Source [6], adapted. 10 s: Assumed |
| PER-02 | Alarm delivery ratio within 30 s, while a path exists | 99.9 % or more | S, T | Assumed |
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
| RAD-01 | Every radio must respect the rules for short-range devices in Italy, also during an emergency. | Table below | A, I | Source [7], [8], [9]. Country: Assumed (Q6) |
| RAD-02 | Duty cycle must be calculated for each transmitter over any continuous hour, counting forwarded messages, confirmations and network control. | Limit of the band used | A, S | Source [7] |
| RAD-03 | Part of the allowed airtime must stay reserved for alarms. | 20 % or more of the limit | A, S | Assumed |
| RAD-04 | The design should need no individual licence. | None | I | Assumed |

Main candidate bands, from [7]:

| Band | Maximum radiated power | Access rule |
|---|---|---|
| 169.4 MHz to 169.475 MHz | 500 mW (27 dBm) e.r.p. | Duty cycle 1 % or less |
| 433.05 MHz to 434.79 MHz | 10 mW (10 dBm) e.r.p. | Duty cycle 10 % or less |
| 868.0 MHz to 868.6 MHz | 25 mW (14 dBm) e.r.p. | Duty cycle 1 % or less, or listening techniques |
| 869.4 MHz to 869.65 MHz | 500 mW (27 dBm) e.r.p. | Duty cycle 10 % or less, or listening techniques |
| 2400 MHz to 2483.5 MHz, any use | 10 mW (10 dBm) e.i.r.p. | None |
| 2400 MHz to 2483.5 MHz, wideband data | 100 mW (20 dBm) e.i.r.p., with density limits | Listening or similar techniques |

* **Italian exception to check.** The national plan allows non-specific short-range use of 862 MHz to 870 MHz without a licence (note 110B), but asks for a general authorisation for LPWAN systems in 865 MHz to 868 MHz, 868.0 MHz to 868.6 MHz and 869.40 MHz to 869.65 MHz (note 110F) [9]. It is not clear whether a private LoRa mesh counts as an LPWAN system. This must be settled before one is chosen.
* Other bands, such as 5 GHz and ultra-wideband, have not been checked yet. A candidate that uses them needs its own check.

## Safety and security

| ID | Requirement | Value | Verify | Origin |
|---|---|---|---|---|
| SAF-01 | If explosive gas or dust is possible at any time, including in an emergency, equipment must be certified for it. Until Q1 is answered, every candidate must state whether a certified version is feasible. | Equipment category set by the site's risk assessment | I | Source [10], [11] |
| SAF-02 | In a mine with firedamp, the alarm device must be able to keep working in an explosive atmosphere. | Group I, category M1. Category M2 is switched off in that case. | I | Source [10] |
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
| HW-03 | Mass | Worn device 300 g or less, relay 500 g or less | I, T | Assumed |
| HW-04 | Relays for the 2 km route | 20 or fewer, shared among the team | A, S | Assumed (Q4) |
| HW-05 | Protection against water and dust | IP67 | T | Assumed |
| HW-06 | Radio performance must be met with the worn device on the body and the relay on the floor or a wall, not only in open space. | Antenna position and body loss included in every run | S, T | Assumed |
| HW-07 | Parts should be available from more than one supplier, or have an equivalent. | Radio module and battery | I | Assumed |

## What these values imply

### Traffic

* Status payload, 32 B: identity 2, time 4, position 4, movement 1, heart rate 1, oxygen saturation 1, battery 1, temperature 2, four gas readings 8, sequence number 2, alarm flags 1, spare 5. Network headers and security add to this.
* Ten people sending 32 B every 30 s produce 85 bit/s of payload, or 1200 messages per hour.
* A relay that forwards all of them in a band with a 1 % duty cycle has 36 s of airtime per hour, so 30 ms per message. With a 10 % duty cycle it has 300 ms. Reserving 20 % for alarms (RAD-03) leaves 24 ms and 240 ms. Confirmations and network control must fit in the same time.
* Duty cycle can therefore reject a slow radio before range does, unless messages are combined, the status interval is longer, or listening techniques are used.

### Relay spacing

* 20 relays over 2000 m give an average spacing of 100 m. To survive the loss of any one relay (PER-10), each link must also work over two intervals, about 200 m, bends included.
* Without relays, a team spread over 100 m cannot cover 2000 m unless one radio link spans almost the whole route.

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
| 0.1 | 2026-12-24 | First draft, before the user's answers to Q1 to Q6 |
