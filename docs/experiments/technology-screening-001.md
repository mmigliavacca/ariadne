# technology-screening-001: which radios to simulate

> **Correction, 2026-12-24.** The corner losses used here (40 dB at 915 MHz, 56 dB at 2450 MHz, and 33 dB in the milder corner) were read from the wrong columns of source [13]: they were measured at 5.8 GHz. With vertical antennas the source gives 47 dB, 40 dB and 30 dB at 915 MHz, and 28 dB, 47 dB and 27 dB at 2450 MHz, in three sites. The comparison at corners is therefore wrong, and it was too favourable to 869.5 MHz. The other results don't use these values. See [rock-model-001](rock-model-001.md#corners).

**Result.** No single radio covers both corners and long distances. Only the bands below 1 GHz cross a severe corner with a person in the way, and 869.5 MHz reaches farthest among them. In smooth tunnels 2.4 GHz and 1.9 GHz reach much farther in a straight line. A relay with both 869.5 MHz and 2.4 GHz leads the weighted ranking under all three assumptions tested, and goes to the simulations with some alternatives. See the [decision](../decisions/0001-technologies-to-simulate.md).

| Run | Value |
|---|---|
| Plan | [technology-screening](../plans/technology-screening.md) |
| Date | 2026-12-24 |
| Commit | e45670d |
| Command | `python3 analysis/link_budget.py analysis/technology_screening.json` |
| Tools | Python 3.13.18, no other packages. Tests: `python3 -m pytest analysis`, pytest 9.1.1 |
| Seeds | None, the calculation has no random part |
| Raw output | Shared files, `data/technology-screening-001/output.txt`, 9.4 kB, SHA-256 `e7853412a12dd9df58d927fd13d74d9efd2dd1e4339f1b14c28eafe9f3232a5f` |
| Type of result | Calculated, from vendor sensitivities and measured corner losses |

## Usable distance

Metres between two relays in the reference tunnel, with a fade margin of 10 dB. The three values are smooth concrete / rough rock / slope measured in a hard-rock mine 3 m wide.

| Technology | Straight, one person in the way | Severe corner and one person |
|---|---|---|
| LoRa 869.5 MHz, SF7 | 334 / 258 / 255 | 182 / 141 / 127 |
| FSK 869.5 MHz, 50 kbit/s | 291 / 225 / 219 | 140 / 108 / 91 |
| Wi-Fi HaLow | 227 / 176 / 166 | 78 / 60 / 39 |
| DECT NR+ 1.9 GHz | 855 / 303 / 406 | 0 / 0 / 0 |
| LoRa 2.4 GHz, 812 kHz | 1195 / 257 / 480 | 0 / 0 / 0 |
| 802.15.4 2.4 GHz | 921 / 198 / 341 | 0 / 0 / 0 |
| Bluetooth coded | 981 / 211 / 372 | 0 / 0 / 0 |
| LoRa 433 MHz | 78 / 72 / 84 | 52 / 47 / 52 |
| **Dual band 869.5 MHz and 2.4 GHz** | **1195 / 258 / 480** | **182 / 141 / 127** |

* **Zero means that a relay is needed at every corner**, where it sees both sides.
* **The severe corner is a real tunnel** of 1.8 m × 2.4 m: 40 dB at 915 MHz, 56 dB at 2450 MHz. In a milder one, with 33 dB in both bands, 2.4 GHz LoRa reaches 190 / 41 / 0 m with a person, and 869.5 MHz still does better, 206 / 159 / 147 m.
* **With a margin of 20 dB**, the 869.5 MHz distances with corner and person fall to 144 / 111 / 94 m.

## Latency, capacity and energy

Packet of 48 B (32 B of status and 16 B assumed for header and security), 50 hops, 10 people with status every 30 s, one message at a time in the whole network, up to three transmissions for each hop.

| Technology | Airtime | Alarm latency, 1 to 3 transmissions per hop | Channel time used | Relay duty cycle (limit) | Relay power | Battery life |
|---|---|---|---|---|---|---|
| LoRa 869.5 MHz, SF7 | 49 ms | 2.5 s to 7.5 s | 90 % | 4.9 % (10 %) | 88 mW | 94 h |
| LoRa 869.5 MHz, SF11 | 535 ms | 27 s to 80 s | 964 % | 53 % (10 %) | 696 mW | 12 h |
| FSK 869.5 MHz | 9.6 ms | 0.5 s to 1.6 s | 19 % | 1.0 % (10 %) | 40 mW | 209 h |
| Wi-Fi HaLow | 5 ms | 0.3 s to 0.9 s | 11 % | 0.5 % (2.8 %) | 82 mW | 102 h |
| DECT NR+ | 0.4 ms in a 10 ms frame | 0.5 s to 1.5 s | 18 % | no limit found | 184 mW | 45 h |
| LoRa 2.4 GHz, 812 kHz | 15 ms | 0.8 s to 2.4 s | 29 % | no limit | 38 mW | 218 h |
| 802.15.4 | 1.9 ms | 0.1 s to 0.4 s | 5 % | no limit | 31 mW | 268 h |

* **Slow LoRa is out.** SF11, the Meshtastic default, breaks the latency, the duty cycle and the battery life. Only SF7 fits at 869.5 MHz. SF8 would take about 13 s with three transmissions for each hop.
* **LoRa at 869.5 MHz is nearly full with 10 people.** It needs combined status messages, or status on the other band.
* **Energy does not decide.** All except SF11 are within the 0.35 W of HW-08, even with the receiver always on.

## Score

0 to 3 points for each criterion. Corner, straight, channel and battery are calculated. Rules, maturity and position are judgements, recorded in the configuration file.

| Criterion | Weight | Points |
|---|---|---|
| Corner | 3 | Environments, out of 3, with 100 m or more behind a severe corner and a person |
| Straight | 3 | Environments, out of 3, with 400 m or more and a person in the way (PER-10) |
| Channel | 2 | Channel time for 10 people: 3 up to 20 %, 2 up to 50 %, 1 up to 100 % |
| Rules | 2 | 3 clear, 2 one point to settle |
| Battery | 1 | 3 from 72 h, 2 from 24 h, 1 from 12 h |
| Maturity | 1 | 3 widely used with open software, 2 parts available and protocol to write, 1 young or closed |
| Position | 1 | 1 if the chip can measure distance |

| Technology | Corner | Straight | Channel | Rules | Battery | Maturity | Position | Weighted | Equal weights |
|---|---|---|---|---|---|---|---|---|---|
| **Dual band 869.5 MHz and 2.4 GHz** | 3 | 2 | 2 | 2 | 2 | 2 | 1 | **72 %** | 67 % |
| FSK 869.5 MHz | 2 | 0 | 3 | 3 | 3 | 2 | 0 | 59 % | 62 % |
| LoRa 2.4 GHz | 0 | 2 | 2 | 3 | 3 | 2 | 1 | 56 % | 62 % |
| LoRa 869.5 MHz | 3 | 0 | 1 | 2 | 3 | 3 | 0 | 54 % | 57 % |
| 802.15.4 2.4 GHz | 0 | 1 | 3 | 3 | 3 | 3 | 0 | 54 % | 62 % |
| Bluetooth coded | 0 | 1 | 3 | 3 | 3 | 2 | 0 | 51 % | 57 % |
| DECT NR+ | 0 | 2 | 3 | 2 | 2 | 1 | 0 | 49 % | 48 % |
| Wi-Fi HaLow | 0 | 0 | 3 | 2 | 3 | 1 | 0 | 36 % | 43 % |

**How stable is it?** With the weights, dual band is first in all three settings (72 %, 56 % with a 20 dB margin, 72 % with a mild corner). With equal weights it is first in the first setting, tied in the third, and second to 802.15.4 with a 20 dB margin (57 % against 62 %). The lead comes from the priority given to links, which follows the project rule that alerts come first.

## What this means for the 50 relays

PER-10 asks the network to survive the loss of any relay, so a link must also work over two intervals.

| Tunnel, straight, one person | Longest link, dual band | Spacing that survives a loss | Relays on 10 km |
|---|---|---|---|
| Smooth concrete | 1195 m | 597 m | 17 |
| Hard-rock mine, measured slope | 480 m | 240 m | 42 |
| Rough rock, calculated | 258 m | 129 m | 78 |

Corners add relays to all of these. **In rough rock, 50 relays on 10 km and the loss of any relay do not fit together in this calculation.** The rock model has an error of about a factor of 2, so the simulations must settle this before the requirement is changed.

## Limits

* **Not validated as a whole.** Only the tunnel loss was compared with measurements, in [band-comparison-001](band-comparison-001.md): within 7 % in concrete, wrong by about 2 in rock. The distances here have not been checked against a real link in a tunnel of this size.
* **Probably optimistic.** Cave rescue teams measure 40 m to 100 m between relays. Antennas are taken at the centre of the tunnel, while relays lie on the floor or a wall. In one mine this cut the range from 380 m to 120 m.
* **Assumed values:** 15 dB for a person, the same in all bands (measured indoors at 2.4 GHz: 10 dB for one person, 15 dB for two [34](../resources/technology-survey.md#sources)), 3 dB for losses in the device, dipole antennas, no interference. Overhead of non-LoRa packets, amplifier efficiency (40 %) and the 3.7 V supply of the nRF9151 are assumptions too.
* **1.9 GHz is interpolated** between measurements at 915 MHz and 2450 MHz, both for corners and for the measured mine.
* **Metal tunnels are not covered.**
* The link targets of the score were changed after an exploratory run, as noted in the plan. The position score of 2.4 GHz LoRa was lowered after the source on ranging errors was found.
