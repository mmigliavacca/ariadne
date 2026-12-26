# Experiment: two antennas side by side

* **Run:** `two-antennas-001` (commit 8022c05), 2026-12-25
* **Plan:** [two-antennas](../plans/two-antennas.md)
* **Kind of numbers:** antennas simulated with NEC-2, limits of chips and filters declared by the vendors. Nothing was measured.

## Result

**Yes, the two antennas can live together, with two conditions:** 50 mm or more between them, and a small 2.4 GHz filter in front of that receiver.

* **They don't make each other deaf.** The protocol sends the same message on both bands together, and nobody else is sending. So a relay never listens on one band while it sends on the other.
* **The signal of 869.5 MHz could damage the other receiver** without a filter. One ceramic part of 2 mm solves this.
* **2.4 GHz is the one that suffers.** The longer antenna shades it in some directions. 869.5 MHz loses at most 0.9 dB.
* **One antenna for both bands is the better answer** if two bands were ever needed: no shading, and no space for a second one. It costs 1 dB to 2 dB, about the same as the filter.
* **The decision doesn't change.** The antennas were not the obstacle. The second band still halves the battery life, and it is not needed ([decision 0005](../decisions/0005-one-band.md)).

## Signal entering the other receiver

At the other antenna, in dBm. *Usual*: 50 Ω at both ends. *Upper limit*: the best match physically possible at both ends, because the impedance of a receiver outside its band is not published.

| Spacing | Sends 869.5 MHz at 27 dBm, usual / upper limit | Sends 2.4 GHz at 10 dBm, usual / upper limit |
|---|---|---|
| 10 mm, whips | -3.7 / 24.3 | -5.3 / 0.4 |
| 50 mm, whips | -6.9 / 20.3 | -10.8 / -6.1 |
| 10 mm, relay board | 3.1 / 25.7 | 0.3 / 3.2 |
| 50 mm, relay board | 3.2 / 22.1 | -15.1 / -11.7 |
| 80 mm, relay board | 5.5 / 22.2 | -16.1 / -12.4 |

| Limit | Value |
|---|---|
| Damage, 2.4 GHz input of CC1352P7 [1] | 5 dBm |
| Damage, SX1280 [2] and SX1262 [3] | 10 dBm. In use, 0 dBm |
| 2.4 GHz receiver disturbed by a signal between 30 MHz and 2000 MHz, CC1352P7 [1] | -10 dBm. Bluetooth, with a wanted signal of -67 dBm. No value was found for LoRa |

* On a board, distance does not help at 869.5 MHz: the whole plate is part of the antenna.
* A 2.4 GHz filter takes away at least 40 dB at 824 MHz to 960 MHz, and costs up to 2 dB in its band [4]. The upper limit of 25.7 dBm becomes -14 dBm, and the usual 3 dBm becomes -37 dBm.
* In the other direction no filter is needed against damage.
* The third harmonic of 869.5 MHz is 2608.5 MHz, outside 2400 MHz to 2483.5 MHz. It must still stay under the legal limit for emissions: TI warns about it when both outputs share one antenna [5].

## Shading

Largest loss in one horizontal direction, against the same antenna alone. *Good* and *bad* depend on what the filter of the other antenna reflects, which can be chosen in the design.

| Spacing | 2.4 GHz, whips: 50 Ω / good / bad | 2.4 GHz, board: 50 Ω / good / bad |
|---|---|---|
| 10 mm | 1.1 / 0.5 / 9.9 dB | 3.1 / 0.3 / 22.1 dB |
| 20 mm | 1.6 / 1.0 / 9.1 dB | 3.1 / 0.8 / 6.4 dB |
| 30 mm | 1.8 / 1.1 / 8.1 dB | 3.0 / 1.1 / 4.3 dB |
| 50 mm | 1.2 / 0.6 / 5.4 dB | 1.7 / 0.8 / 2.5 dB |
| 80 mm | 0.6 / 0.1 / 2.5 dB | 0.7 / 0.3 / 1.7 dB |

At 50 mm the bad case of the whips misses the 3 dB of the plan, so the filter side has to be designed and measured, not left to chance.

## One antenna for both bands

* Diplexer, which splits the bands: 0.6 dB lost at 863 MHz to 960 MHz, 1.3 dB at 2.4 GHz. It keeps 44 dB between them, 35 dB at least [6].
* Antennas exist. One surface-mounted family declares more than 63 % efficiency for the 868 MHz version, and more than 49 % and 43 % for the version with both bands [7]. That is about 1 dB less at 868 MHz.

## Limits

* Not included: case, battery, cables, a wall or a hand near the antennas, and the real shape of the product.
* The wires are ideal. Small chip antennas couple through the board in their own way.
* In a tunnel the shaded direction matters only if it points along the tunnel. This was not simulated.
* A person's device next to a relay was not studied.

## Checks

Against known answers, in `simulation/test_antennas.py`: gain of a half-wave dipole (2.15 dBi), own and mutual impedance of two dipoles half a wavelength apart, and two antennas 10 wavelengths apart against free space (0.2 dB).

## Repeat

```
python3 -m venv nec && nec/bin/pip install -r simulation/requirements-antennas.txt
nec/bin/python simulation/antennas.py simulation/antennas.json OUTPUT_DIR
```

20 seconds on 4 cores. Raw data in the shared files:

| File | Size | SHA-256 |
|---|---|---|
| `data/two-antennas-001/antennas.json` | 15933 B | `22a1da128ca339c07b0f99b457f2ac2aeb5f376189284b3aedc2200898ee1349` |
| `data/two-antennas-001/log.txt` | 4446 B | `d98b7f1420b2a8759391d186408d63f8e82c58595c085c4f2d7e36d680ed5c9b` |

## Sources

All are documents of the vendors, linked and not copied. Read on 2026-12-25.

1. [CC1352P7 datasheet](https://www.ti.com/lit/gpn/cc1352p7), SWRS251A, November 2021
2. [SX1280 datasheet](https://www.mouser.com/datasheet/2/761/DS_SX1280-1_V2.2-1511144.pdf), 2.2
3. [SX1261/2 datasheet](https://files.waveshare.com/wiki/SX1262-XXXM-LoRaWAN-GNSS-HAT/DS_SX1261-2_V1.2.pdf), 1.2, June 2019
4. [2450BP14G0100 filter](https://johansontechnology.com/docs/1019/2450BP14G0100_KdTLakJ.pdf), 2.3, October 2017
5. [Integrated filter balun for CC1352](https://ti.com/lit/pdf/SWRA629), SWRA629A, 2019, section 3.3
6. [0900DP15A2450001 diplexer](https://www.johansontechnology.com/docs/4822/Diplexer-0900DP15A2450001E.pdf)
7. [PRO-OB-471 antennas](https://www.farnell.com/datasheets/3707503.pdf)
