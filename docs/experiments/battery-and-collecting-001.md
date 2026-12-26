# Experiment: battery life with one cell, and time to collect a relay

* **Runs:** `battery-001` (commit fcb2159), `collecting-001` (commit fcb2159, before a correction) and `collecting-002` (commit 0292d9e), 2026-12-24
* **Plan:** [battery-and-collecting](../plans/battery-and-collecting.md)
* **Kind of numbers:** battery life is calculated from datasheets and assumptions. Collecting is simulated as logic with random losses, without radio propagation. Nothing is measured.

> **Collecting is superseded** by [collecting-radio-001](collecting-radio-001.md) (2026-12-25), which uses the radio signal and corrects the rule for "collect me". The battery results hold.

## Result

* **One 18650 cell is enough.** In the worst case a relay lasts 32 h (HW-02 asks 24 h) and a worn device 29 h (HW-01 asks 12 h), with an old cell in the cold, both bands, and radios that listen all the time.
* **The next relay knows it is the last in 5 s to 7 s** with 60 to 75 relays, and within 12 s in 99 % of cases. The team needs about two minutes to walk 130 m.
* **The protocol had a gap, now corrected.** A relay with the team next to it never became the last one.

## Battery

Hours with a new cell at 20 °C (11.9 Wh) / new in the cold (8.33 Wh) / old in the cold (6.66 Wh). The radios listen all the time.

| Node | Both bands | FSK 869.5 MHz | LoRa 2.4 GHz |
|---|---|---|---|
| Ordinary relay, 75 relays | 118 / 82 / 66 h (101 mW) | 162 / 113 / 91 h (73 mW) | 238 / 166 / 133 h (50 mW) |
| Relay with 10 people attached, 75 relays | 74 / 52 / 41 h (161 mW) | 77 / 54 / 43 h (154 mW) | 222 / 155 / 124 h (54 mW) |
| **Worst relay:** 5 relays and the whole team on the last one | **56 / 39 / 32 h** (211 mW) | 69 / 48 / 39 h (172 mW) | 171 / 120 / 96 h (70 mW) |
| **Worst worn device:** 5 relays, 4 people | **52 / 37 / 29 h** (227 mW) | 61 / 43 / 34 h (194 mW) | 73 / 51 / 41 h (163 mW) |

* **HW-08 holds:** 0.21 W at most, against 0.35 W.
* **Listening only when needed** (later found to lose alarms, see [listening-001](listening-001.md)), in the turns of the nodes one or two steps away and in the free turn, brings an ordinary relay with both bands from 101 mW to 34 mW: 349 / 245 / 196 h. The worst relay gains little, because it is transmitting or listening to its people most of the time.
* A relay has the team attached for a part of the mission only, so its average is closer to the first row.
* **In a worn device the sensors, the display and the alarm use about half of the energy or more.** Most of these values are assumed.

| Value | Used | Origin |
|---|---|---|
| Cell | 11.9 Wh minimum | Declared, [requirements source 16](../resources/requirements-sources.md) |
| Usable in the cold | 70 % | Assumed. In the chart of the same datasheet, at -20 °C, about 2500 mAh come out before 3.0 V. That is about 8.4 Wh, or 70 % |
| Old cell | 80 % of a new one | Assumed. The datasheet shows 81 % after about 450 cycles at 4 A |
| LoRa 2.4 GHz | 27 mW receiving, 79 mW sending | Declared, SX1280 [26] |
| FSK 869.5 MHz | 18 mW receiving | Declared, CC1352P7 [22] |
| Amplifier at 869.5 MHz | 16.5 mW receiving, and 1.25 W for the whole transmitter while sending | 5 mA and 280 mA (0.92 W) at 3.3 V declared for the SKY66423-11 [35]. The rest, for the radio chip, is assumed |
| Controller | 10 mW, always running | Declared for the nRF52840 [37], 3.3 mA |
| Voltage converter | 85 % efficiency | Assumed |
| Lights of a relay | 5 mW on average | Assumed |
| Gas sensors | 34 mW | 29 mW declared for the flammable gas sensor [36]. The other gases are assumed |
| Heart rate, oxygen, movement | 15 mW | Assumed |
| Display, light and sound of the alarm | 50 mW on average | Assumed. A loud alarm for hours would use more |

Numbers in brackets are from the [technology survey](../resources/technology-survey.md#sources).

## Collecting

A network of 75 relays is collected from the far end, with the whole team next to the last relay. The button is pressed at a random time of the round. Time from the button until the next relay knows it is the last. Median / 99th percentile / maximum, 4 people unless stated.

| Relays left | LoRa, or both bands | FSK 869.5 MHz |
|---|---|---|
| 61 to 75 | 6.8 / 11.5 / 15.6 s | 4.7 / 8.0 / 10.8 s |
| 31 to 60 | 4.5 / 8.9 / 10.3 s | 3.1 / 6.2 / 7.1 s |
| 11 to 30 | 2.2 / 4.5 / 7.0 s | 1.9 / 3.2 / 4.8 s |
| 2 to 10 | 0.9 / 1.5 / 2.3 s | 1.9 / 2.3 / 3.1 s |
| 61 to 75, 10 people | 7.3 / 12.1 / 15.7 s | 5.1 / 8.5 / 10.9 s |
| 61 to 75, no message lost | 6.5 / 8.3 / 8.4 s | 4.5 / 5.8 / 5.9 s |
| 61 to 75, **30 % of the messages lost** | 21.5 / 112 / 130 s | 15 / 78 / 90 s |

One message in ten is lost at random on every link, unless stated. Every relay was collected in every run.

* **How it splits.** Up to a round to reach the entrance, and less than a round for the announcement to come back.
* **On arrival,** if the team hears the relay before well only then, "collect me" takes another 1.4 s with 4 people and 4.9 s with 10 (median, LoRa), 11 s at most.
* **With today's changes only,** first moving the people and then removing the relay, the signal took 26 s to 28 s with LoRa and 18 s to 20 s with FSK, up to 41 s.
* **The correction.** In `collecting-001` a request was passed back only in the round it arrived. With 30 % of the messages lost, the 99th percentile was 185 s. Passing it back for 3 rounds brings it to 112 s, and changes nothing else.
* **With 30 % lost on every link** and 61 or more relays, the signal may come after the team has arrived. A network placed with the required margin should be far from this.

## Limits

* The losses are independent. Real ones come in bursts, and a body between two nodes lasts longer than a round.
* Whether people hear the relay before well, next to the last one, depends on the margin left when placing. Here it is taken for granted. If they don't, the relay does not signal, which is the safe side.
* A line of relays only. Junctions are checked in the tests, not in time.
* The dual band was not run. Its turns last as long as those of LoRa, and it loses fewer messages, so its times should not be worse.
* The lights and the button are assumptions, with no design behind them.

## Repeat

```
python3 simulation/battery.py simulation/battery.json OUTPUT_DIR
python3 simulation/collecting.py simulation/collecting.json OUTPUT_DIR
```

The second takes 4 minutes on 4 cores. Run 001 is the same command at commit fcb2159. Raw data are in the shared files:

| File | Size | SHA-256 |
|---|---|---|
| `data/battery-001/battery.json` | 28659 B | `1c490ad7e54b046c6082f0640b1a8f414bfc5bee6730072dd3ada43a9089f71f` |
| `data/collecting-001/collecting.json` | 3996162 B | `38bffdde332e104cd6916732f4bc3e17a710d35fd09c86fc4012a40973bf6003` |
| `data/collecting-002/collecting.json` | 3995982 B | `d8052945aa7373508c2264bb00facab96c229bd3915a09706bcdf3272693f491` |
