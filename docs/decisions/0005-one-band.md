# 0005: one band, LoRa at 2.4 GHz

* **Status:** the user decided on 2026-12-25 to exclude the dual band unless strictly necessary. That it is not necessary, and which band stays, follows from the simulations below. On 2026-12-26 the user confirmed LoRa at 2.4 GHz alone.
* **Evidence:** [rock-model-001](../experiments/rock-model-001.md), [relay-chain-007](../experiments/relay-chain-007.md), [battery-and-collecting-001](../experiments/battery-and-collecting-001.md), [collecting-radio-001](../experiments/collecting-radio-001.md)

## Context

The proposal so far was FSK at 869.5 MHz and LoRa at 2.4 GHz together, on every message. The user finds it impractical: two antennas side by side, which may disturb each other, and half the battery life. The question is whether one band is enough.

## Options

Simulated in rock with 10 cm of roughness, up to 75 relays, unless stated. Battery life is calculated.

| | Both bands | **LoRa 2.4 GHz** | FSK 869.5 MHz | DECT NR+ 1.9 GHz |
|---|---|---|---|---|
| Relays for 10 km, median / 90 % of the tunnels, smooth concrete | 26 / 28 | 27 / 28 | 76 / 84 | 32 / 35 |
| The same, rock with 7.5 cm | 46 / 66 | 46 / 67 | 100 / 173 | 52 / 75 |
| The same, rock with 10 cm | 62 / 93 | 64 / 100 | 116 / 208 | 66 / 103 |
| The same, rock with 15 cm | 104 / 181 | 118 / 206 | 162 / over 300 | 126 / 238 |
| Route reached with 75 relays in 90 % of the tunnels, rock with 10 / 12.5 / 15 cm | 8.0 / 5.7 / 4.2 km | **7.7 / 5.3 / 3.7 km** | Not looked up | Not looked up |
| Alarms, 10 people, 3 at once, one relay lost, 99 % within | 6.3 s | 6.4 s | 4.5 s | Not simulated with this protocol |
| Battery of an ordinary relay, new cell | 118 h | 238 h | 162 h | Not calculated. Its receiver takes about 6 times the current of LoRa |
| Antennas | 2, or one made for both bands | 1 | 1 | 1 |
| Limit on the time on air | Yes, on 869.5 MHz | None at 10 dBm | Yes | None found |

## Choice

**LoRa at 2.4 GHz alone, at 10 dBm.** Both bands are not strictly necessary: one meets the same requirements with almost the same relays, up to walls with 10 cm of roughness.

FSK at 869.5 MHz alone is out because it needs almost twice the relays or more, except in wide tunnels. DECT NR+ stays in reserve.

## What it brings

* One antenna, one radio, no power amplifier, and twice the battery life.
* **No wait between rounds.** The 8 % rule was only for 869.5 MHz.

## What it costs

* **No second path.** If 2.4 GHz is disturbed or blocked, nothing else is left. One corner measured in a coal mine costs 47 dB at 2.4 GHz, and calculations give more than the measurements in another site.
* 10 % to 14 % more relays in rock rougher than 10 cm, and 6 % to 8 % more with 5 corners per km. With 75 relays the route is 0.3 km to 0.5 km shorter than the one of [decision 0003](0003-shorter-route-in-rougher-rock.md).
* Collecting is slightly less reliable: the relay stays dark in 1.6 % of the cases with 4 people, and in 0.8 % if the team gathers next to it. See [collecting-radio-001](../experiments/collecting-radio-001.md#lora-alone).

With 10 people a lost status takes 40 s to be replaced, over the 30 s of PER-05. This is not a cost of the choice: with both bands the round has the same length.

**About the two antennas:** they could work side by side, with 50 mm between them and a filter, or as one antenna for both bands. See [two-antennas-001](../experiments/two-antennas-001.md), simulated. So they are not the reason of this choice: the battery life and the second radio are.

## What could change this

* Measurements in a real tunnel, above all around corners.
* Interference at 2.4 GHz in the places where the system is used. It is not simulated.
