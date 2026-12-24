# 0001: Technologies to simulate

* **Status:** proposed on 2026-12-24, accepted when the user merges the pull request
* **Evidence:** [survey](../resources/technology-survey.md), [technology-screening-001](../experiments/technology-screening-001.md), [technology-screening-002](../experiments/technology-screening-002.md)
* **Change:** the user asked on 2026-12-24 to simulate also 868 MHz and 2.4 GHz alone (D and E). Reading "868" as the band from 868.0 MHz to 868.6 MHz, distinct from B, is our interpretation

## Context

The [requirements](../requirements.md) ask for alarms across up to 50 light relays on 10 km, in tunnels 1.5 m wide, with corners and people in the way. No product found does this. The simulations are expensive, so only a few radios can go on.

## Options

Fourteen radio settings and one combination were calculated. Cable, fibre, radio through the rock, 169 MHz and 5 GHz were judged on published figures.

## Choice

| Candidate | Role in the simulations |
|---|---|
| **A. Dual band:** 869.4 MHz to 869.65 MHz with LoRa SF7 or FSK, and 2.4 GHz LoRa | Main candidate. Alarms on both bands, status on the faster one that works |
| **B. 869.4 MHz to 869.65 MHz alone,** LoRa SF7 or FSK 50 kbit/s | Simpler and cheaper. Shows whether the second band is worth its cost |
| **C. DECT NR+ at 1.9 GHz** | Different approach: fast, long reach in a straight line, and a relay at every corner |
| **D. 868.0 MHz to 868.6 MHz alone,** 25 mW, LoRa SF7 or FSK 50 kbit/s | Requested by the user. No amplifier, but shorter links and a 1 % duty cycle. LoRa needs combined status messages to stay legal |
| **E. 2.4 GHz alone,** LoRa or 802.15.4 | Requested by the user. No duty cycle, long reach in a straight line, and a relay at every corner |

All use the same protocol idea: scheduled synchronous flooding, so that an alarm does not depend on one path.

In reserve: optical fibre as an optional backbone.

## Reasons

* Alarms come first, so the weakest link decides. Only 869.5 MHz passes a severe corner with a person in the way.
* 2.4 GHz adds long reach in smooth tunnels, capacity for 10 people, and a second independent path for alarms.
* B, D and E also show what each half of the dual-band relay is worth by itself.
* DECT NR+ scores lower than some rejected options. It is kept because it has the longest calculated reach in rough rock (303 m), no duty cycle in the sources read, and higher legal power than 2.4 GHz.

## Rejected

| Technology | Main reason |
|---|---|
| LoRa SF11 and similar slow settings | 27 s or more over 50 hops, 5 times the legal duty cycle with 10 people |
| Wi-Fi HaLow | Same band as LoRa with 13 dB less legal power. Weakest links among the sub-GHz options near 868 MHz |
| Bluetooth coded | Same weaknesses as 802.15.4, slower |
| 433 MHz, 169 MHz | The narrow tunnel blocks long waves: under 85 m with a person at 433 MHz |
| Wi-Fi and mesh radios for robots | 2.8 W idle, 8 times the limit |
| 5 GHz, cable, radio through the rock | See the [survey](../resources/technology-survey.md#rejected-on-published-figures) |

## What could change this

* The ministry's answer on LoRa in Italy. FSK in the same band avoids the question.
* The legal position of DECT NR+ in Europe.
* Measurements in a tunnel of the right size. They would be worth more than any further calculation.
