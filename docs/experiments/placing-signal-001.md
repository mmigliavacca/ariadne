# Experiment: when to tell the team to place a relay

* **Run:** `placing-signal-001` (commit b1dad75), 2026-12-27. Battery: `battery-003` to `battery-005` (commit 271fdd1)
* **Plan:** [placing-signal](../plans/placing-signal.md)
* **Used in:** [sensors and user experience](../plans/sensors-and-user-experience.md)
* **Kind of numbers:** simulated, LoRa at 2.4 GHz, 100 rock tunnels with 10 cm of roughness, 4 people. Battery life is calculated. Nothing is measured.

## Result

* **The device worn on the chest can call the place,** if it corrects for the body of the wearer. Measuring with a relay carried on the back is only a little better: it needs 5 % fewer relays.
* **Guided by what the devices hear, a team uses about 11 % more relays than with perfect knowledge.** With the limit proposed, 73 relays in the median tunnel instead of 64.
* **So 100 relays reach 8.8 km in 90 % of the tunnels, and not 9.6 km.** All earlier counts assume perfect knowledge. A lower limit gives back two thirds of the difference, for more walking.
* **The first spot is good in about half of the cases** (46 %), and one of the first three in 89 %. The team walks back 5 m on average. The time lost is 11 minutes over the whole route.
* **FUN-07 (10 s for each relay) is met for 61 % of the relays only.** In a long network a round lasts up to 6 s, so 10 s are enough for one try.
* **Almost every relay hears two others:** 0.2 % don't, in every case under 1 %.

## Limits compared

Average of the last 5 s, device on the chest. Relays for 10 km: median, and not exceeded in 90 % of the tunnels.

| Say *place* when the weaker of the two relays is below | Relays | Tunnels with 100 or fewer | Route with 100 relays in 90 % of the tunnels | Green at the first try | Time after the signal: median, 90 % | For the whole route |
|---|---|---|---|---|---|---|
| Perfect knowledge | 64 / 105 | 90 % | 9.6 km | | | |
| 4 dB | 68 / 109 | 87 % | 9.3 km | 31 % | 11 / 41 s | 17 min |
| **7 dB** | **73 / 118** | **84 %** | **8.8 km** | **46 %** | **7 / 24 s** | **11 min** |
| 10 dB | 76 / 119 | 79 % | 8.4 km | 59 % | 4 / 18 s | 8 min |
| 13 dB | 79 / 127 | 75 % | 8.2 km | 68 % | 4 / 15 s | 7 min |
| 16 dB | 84 / 133 | 72 % | 7.7 km | 76 % | 3 / 12 s | 7 min |

* **7 dB is the value proposed.** Below it relays are saved, but the walking and waiting grow quickly. Above it each step costs relays and saves little time. **4 dB** is the choice when relays may run out. The value can be set at the base before leaving.
* **Averaging for longer** (10 s or 20 s) saves relays too, but because the signal comes late: 5 % and 10 % fewer, with 19 and 33 minutes lost instead of 11. A lower limit does the same.
* **Chest or back,** with 7 dB and 5 s: 73 / 118 against 69 / 112 relays, 46 % against 35 % green at the first try.
* **"Get ready" comes 11 m before "place now"** in the median case, but in one case out of five the two come together, usually after a corner. The team can't count on it.
* The last person hears neither of the last two relays in 0.5 % of the rounds.

## Battery

`battery-003`: all sensors inside. `004`: gas detector apart. `005`: as 003, with siren and light of the alarm always on. Worst network for each device. Hours with a new cell at 20 °C / new in the cold / old in the cold.

| Device | Run | Power | Hours |
|---|---|---|---|
| Ordinary relay, 100 relays | all | 50 mW | 240 / 168 / 134 |
| Worst relay: 5 relays, 10 people | all | 70 mW | 171 / 120 / 96 |
| Worn device, gas sensors inside | 003 | 100 mW | 118 / 83 / 66 |
| Worn device, gas detector apart | 004 | 60 mW | 197 / 138 / 110 |
| Worn device, alarm always on | 005 | 346 mW | 34 / 24 / 19 |

| Part | Average power | Origin |
|---|---|---|
| Light of the relay, *working* flash | 0.7 mW | 20 mA at 3.3 V for 1 % of the time, from [`signals.json`](../../design/signals.json) |
| Other signals of the relay | 4 mW | Assumed |
| Accelerometer and gyroscope | 2.2 mW | 0.65 mA declared, at 3.3 V |
| Display | 0.2 mW | Declared, 175 µW |
| Front light | 6 mW | Assumed: 60 mW for a tenth of the time |
| Vibration, Bluetooth | 2 mW, 0.5 mW | Assumed |
| Gas sensors | 34 mW | As in [battery-and-collecting-001](battery-and-collecting-001.md#battery) |
| Siren | 176 mW | 12 V and 25 mA declared, half of the time, with a converter of 85 % |

## Limits

* **The fading is the worst case.** What the person hears while walking and what the relay hears on its stand are drawn apart. In a real tunnel they are partly alike, so the first spot should be good more often.
* A relay that is not green is only moved by whole steps of 5 m. A few centimetres may be enough to leave a fade.
* The correction for the body (13 dB on the chest, 5.5 dB on the back) is the true average of the model. A real one depends on the wearer and must be measured.
* How much a body blocks the signal is an assumption (7.5 dB). No slow curves, no bends of 45°, no interference.
* The walk stops while a relay is placed, and the relay is taken to be in the network when the next one is placed. With 5 to 6 rounds, or 36 s, and relays 100 m or more apart, this usually holds.

## Repeat

```
python3 simulation/placing.py simulation/placing.json OUTPUT_DIR
python3 simulation/battery.py simulation/battery_sensors_inside.json OUTPUT_DIR
python3 simulation/battery.py simulation/battery_gas_detector_apart.json OUTPUT_DIR
python3 simulation/battery.py simulation/battery_alarm_on.json OUTPUT_DIR
```

The first takes about 4 minutes on 4 cores, tunnels 0 to 99. Python 3.13.18, numpy 2.5.3. Raw data are in the shared files:

| File | Size, B | SHA-256 |
|---|---|---|
| `data/placing-signal-001/placing.json` | 54380187 | `303a5c15dc8dfc1dbfb329bbc12832bb590fd163344b8a363b612e900d38a04b` |
| `data/placing-signal-001/log.txt` | 5079 | `f2502822bae8e6cce424a659830df644387430c71951ebae546306b6a5acb6f2` |
| `data/battery-003/battery.json` | 11686 | `327d19bb4421cafc54946ca36c4a55bd6f791cb18b7140412155b9543cc34adb` |
| `data/battery-004/battery.json` | 11707 | `239aaf85d92ce933e9496708a43cb3ed4028f5b6e54abe3d73d02bc771cc2754` |
| `data/battery-005/battery.json` | 11693 | `8f72db7754fecd7bc2c4d1ee9de1a5a175472e83331529812e9582479453934a` |
