# mesh-simulation-001 to 003: how the mesh performs

> **Correction, 2026-12-24.** The corner losses used here (see `corner_loss_db` in `simulation/mesh.json`) were read from the wrong columns of source [13]: they were measured at 5.8 GHz. With vertical antennas the source gives 47 dB, 40 dB and 30 dB at 915 MHz, and 28 dB, 47 dB and 27 dB at 2450 MHz, in three sites. The comparison at corners is therefore wrong, and it was too favourable to 869.5 MHz. The new counts, also with a better model of rough rock, are in [rock-model-001](rock-model-001.md).

**Result.** In smooth concrete, 50 relays cover 10 km and survive the loss of any relay, with dual band, 2.4 GHz LoRa or DECT NR+. In rough rock no candidate does it: the best one needs 71 relays in the median tunnel and 105 to cover 90 % of the tunnels. 869.5 MHz alone doesn't fit any scenario. Keeping the relay 0.3 m away from the wall saves about a quarter of the relays, more than any change of radio among A, C and D.

![Relays needed for 10 km](images/mesh-simulation-relays.png)

Everything here is simulated. The loss in concrete agrees with measurements within about 11 % at 915 MHz and 2450 MHz. In rock the typical error is a factor of 1.8 at 915 MHz and 1.3 at 2450 MHz, and it is included in the spread of the results. **No measurement exists for a rock tunnel of this size**, so the relay counts in rock are estimates.

## Recommendation

1. **Radio: A, with FSK instead of LoRa at 869.5 MHz, and LoRa at 2.4 GHz.** It needs almost the same relays as with LoRa on both bands, is 3 times faster, and avoids the open question on LoRa rules in Italy.
2. **Simpler alternative: D, 2.4 GHz LoRa alone.** In narrow tunnels it needs the same relays as A in the median tunnel. A pays off in wide tunnels (33 relays against 51), in the worst narrow tunnels, and as a second independent path.
3. **Mechanics matter more than the chip.** Design the relay so that its antenna stands away from the wall.
4. **In rough rock the limit is now 75 relays**, chosen by the user after these results. It covers 90 % of the simulated tunnels, only if the antenna is 0.3 m from the wall. See [the choice](#the-choice-in-rough-rock).

## Answers to the questions of the plan

### 1. How many relays

Relays for 10 km, median / not exceeded in 90 % of 100 tunnels. The limit is 50. Every relay hears the two before it, unless stated.

| Scenario | A, LoRa + 2.4 | A, FSK + 2.4 | B, LoRa | B, FSK | C, DECT NR+ | D, LoRa 2.4 | D, 802.15.4 |
|---|---|---|---|---|---|---|---|
| Concrete, 1.5 m × 2.0 m | **37 / 40** | **38 / 40** | 82 / 90 | 96 / 106 | **45 / 48** | **38 / 41** | 48 / 52 |
| **Reference: rock, 1.5 m × 2.0 m** | 71 / 105 | 74 / 107 | 126 / over 300 | 148 / over 300 | 80 / 114 | 78 / 110 | 99 / 143 |
| Rock, 3.0 m × 2.55 m | 48 / 70 | 50 / 73 | 67 / 164 | 78 / 198 | 54 / 74 | 57 / 77 | 70 / 100 |
| Rock, 6 m × 5 m | **28 / 45** | **33 / 50** | 28 / 56 | 33 / 69 | 45 / 60 | 51 / 68 | 64 / 89 |
| Reference, no corners | 62 / 87 | 62 / 88 | 121 / 203 | 143 / 245 | 67 / 98 | 64 / 94 | 84 / 125 |
| Reference, 5 corners per km | 110 / 139 | 118 / 144 | 148 / 264 | 174 / over 300 | 124 / 157 | 124 / 154 | 148 / 191 |
| Relays on the floor | 71 / 104 | 74 / 108 | 108 / 276 | 124 / over 300 | 76 / 108 | 82 / 116 | 115 / 164 |
| Relays 0.3 m from the wall | 52 / 75 | 53 / 75 | 101 / 258 | 116 / 295 | 57 / 79 | 55 / 76 | 66 / 93 |
| Relays in the centre, ideal | 42 / 59 | 42 / 59 | 87 / 219 | 96 / 246 | 44 / 63 | 44 / 60 | 50 / 69 |
| 2.4 GHz at 20 dBm | 60 / 87 | 60 / 87 | as above | as above | as above | 61 / 88 | 81 / 116 |
| 0.3 m from the wall and 20 dBm | 45 / 63 | 45 / 64 | 101 / 258 | 116 / 295 | 57 / 79 | 46 / 64 | 57 / 79 |
| Hears only one relay | 35 / 51 | 36 / 53 | 62 / 161 | 73 / 192 | 40 / 56 | 38 / 53 | 48 / 69 |
| **0.3 m from the wall, hears only one** | **26 / 36** | **26 / 37** | 50 / 128 | 58 / 147 | **28 / 39** | **27 / 37** | **32 / 45** |

Bold candidates fit: 50 relays or fewer in 90 % of the tunnels. "Reference" is 1 corner for each km and relays 0.1 m from the wall, 1.5 m high.

* **Surviving a loss doubles the relays.** This holds for every candidate.
* **Placing margin** of 6 dB, 10 dB and 15 dB gives 66, 71 and 80 relays with A (median).
* **Coverage** with a person's body in the way is 99.95 % or more in every tunnel, up to the last relay.

### 2. Corners

Average reach in metres with a corner in the middle of the link, relays on the wall in rock, 10 dB of margin. The three columns are the three measured sites.

| Radio | No corner | Grand Coulee tunnel, the closest in size | Coal mine | Western mine |
|---|---|---|---|---|
| 869.5 MHz LoRa | 165 | 80 | 90 | 90 |
| 869.5 MHz FSK | 135 | 60 | 65 | 70 |
| 1.9 GHz DECT NR+ | 250 | 40 | 80 | 70 |
| 2.4 GHz LoRa | 260 | 30 | 75 | 65 |

869.5 MHz crosses corners better, but the total changes little, because the team places a relay in the junction. Going from no corner to 5 for each km adds 48 relays to A with LoRa and 60 to D with LoRa.

### 3. People

In the 1.5 m tunnel one person costs 4 dB to 6 dB (median) and up to 11 dB in 10 % of the positions. Four people in a line cost 19 dB to 24 dB. The three bands are close. This is less than the 15 dB assumed in the first screening. The simulation uses 7.5 dB for each person, because the method gives about 2 dB less than the 10 dB measured indoors.

People matter less than expected because relays behind the team have nobody between them, and people relay each other's messages. **The last person in line must place the relay**, otherwise the others block the test signal.

### 4. Cave rescue distances

They don't contradict the model. It gives 35 m to 45 m with a corner every 20 m in passages 0.8 m to 1.0 m wide, and 90 m to 125 m without corners, against 40 m and 120 m measured. The passages are narrower, which matters a lot at 868 MHz, and have more bends.

They do warn about narrow points: at 868 MHz the loss per metre in rock grows from 42 dB to 106 dB every 100 m when the width goes from 1.5 m to 0.8 m.

### 5. Alarms

3000 alarms for each case, 9000 with 10 people. The network has the 50 relays placed before, with the team at its far end. Latency in seconds, 99th percentile.

| Case | A, LoRa + 2.4 | A, FSK + 2.4 | B, LoRa | B, FSK | C, DECT NR+ | D, LoRa 2.4 | D, 802.15.4 |
|---|---|---|---|---|---|---|---|
| Reference | 4.0 | 1.3 | 4.1 | 0.9 | 0.8 | 1.3 | 0.2 |
| Reference, one relay lost | 4.1 | 1.3 | 4.1 | 0.9 | 0.8 | 1.3 | 0.2 |
| All links 10 dB worse later | 8.4 | 2.7 | 8.8 | 1.8 | 1.6 | 2.8 | 0.5 |
| 10 people, 3 alarms, one relay lost | **30.1** | **10.2** | **over 30** | 7.6 | 6.5 | **10.2** | 2.1 |

Bold misses the 10 s of PER-01.

* **With a spare path, every alarm that had a path arrived** within 30 s, also with one relay lost. When all links get 10 dB worse, up to 4 % of the alarms have no path. The exception is LoRa at 869.5 MHz with 10 people and 3 alarms: 98.9 % with A and 97.8 % with B.
* **LoRa at 869.5 MHz is too slow for 10 people.** Serving everybody once takes 31 s, against the 30 s allowed. With 4 people it takes 14 s.
* **Without a spare path, one lost relay cuts the team off** in 97 % to 99 % of the cases. If the links also get 10 dB worse later, only 79 % to 97 % of all alarms arrive.
* **The slowest cases come from collisions** between two groups 500 m apart. A better rule for repeated messages could bring A with FSK and D with LoRa back under 10 s.
* Relay battery life with 10 people: 69 h for A with LoRa, 120 h with FSK, 45 h for C, 217 h for D with LoRa. All meet 24 h.

## The choice in rough rock

With A, FSK and relays 0.3 m from the wall:

| Option | Consequence |
|---|---|
| Keep 50 relays and the spare path | The network covers 9300 m in the median tunnel, 6500 m or more in 90 % of the tunnels |
| Keep the spare path, allow 75 relays | 90 % of the tunnels are covered. 9 kg in total at 120 g each, 4.5 kg per person in a team of 2, above the 3 kg of HW-04 |
| Keep 50 relays, spare path only where relays are left over | 10 km in every simulated tunnel (42 relays at most). A lost relay can cut the team off where there is no spare |

**The user chose up to 75 relays** on 2026-12-24, see [decision 0002](../decisions/0002-relay-limit-in-rough-rock.md).

### Alarms with 75 relays

Run 003 repeats the network step with up to 75 relays, 0.3 m from the wall, and one relay lost. Latency in seconds, 99th percentile.

| Case | A, LoRa + 2.4 | A, FSK + 2.4 | B, LoRa | B, FSK | C, DECT NR+ | D, LoRa 2.4 | D, 802.15.4 |
|---|---|---|---|---|---|---|---|
| 4 people | 5.5 | 1.8 | 5.9 | 1.3 | 1.1 | 1.8 | 0.3 |
| 4 people, links 10 dB worse later | **10.8** | 3.5 | **12.8** | 2.6 | 2.1 | 3.5 | 0.7 |
| 10 people, 3 alarms | **over 30** | **11.6** | **over 30** | 9.7 | 8.1 | **13.2** | 2.7 |

* With 4 people the longer chain is not a problem for A with FSK. All alarms with a path arrive.
* With 10 people and 3 alarms at the same time, A with FSK delivers all of them within 30 s, but the 99th percentile is 11.6 s against the 10 s of PER-01. The rule for repeating alarms after a collision has to improve.
* If all links get 10 dB worse and one relay is lost, 2.6 % of the alarms with A and FSK have no path.

## How far to trust it

Checks made with `simulation/validate.py`:

| Part | Compared with | Result |
|---|---|---|
| Straight tunnel, slope | Measured concrete tunnel, 1.8 m × 2.4 m | 915 MHz: 4 % and 11 % too high. 2450 MHz: within 2 %. 455 MHz: up to 46 % too high, not used |
| Straight tunnel, antenna position | A second calculation with image rays | Within 2.5 dB from 80 m on, with one case at 5.1 dB. Up to 6 dB at 20 m to 40 m |
| Rock | Four mines, each left out of the fit in turn | Typical error 2.6 dB on the slope in dB (factor 1.8) at 915 MHz, 1.2 dB (factor 1.3) at 2450 MHz. Worst: 0.36 and 2.27 times the measured value |
| Relay position | Nickel mine at 2.4 GHz: 380 m centre, 180 m wall, 120 m floor | 295 m, 150 m, 70 m for an assumed section of 5 m × 5 m. Same order, shorter by 17 % to 42 % |
| People | Indoors at 2.4 GHz: 10 dB | 8 dB with antennas 2 m from the body |

Main assumptions, not measured:

* **The rock model is stretched** to a section smaller than the mines it was fitted on.
* The error of the rock model is drawn separately for 869.5 MHz and for the higher bands. This helps the dual-band relay, because one band can make up for the other.
* Fading is independent every 5 m and doesn't change after the relay is placed. The device checks the signal at the final position.
* **Synchronous flooding works over 50 hops**, with 3 dB lost when two copies have similar power. No test of this length was found, for LoRa, FSK or DECT NR+. Clock errors are not simulated.
* DECT NR+ at 1.9 GHz uses values between those at 915 MHz and 2450 MHz.
* The corner losses at 2450 MHz were probably measured with horizontal antennas, and ours are vertical.
* Not included: metal tunnels, slow curves, narrow points, interference, water over the antenna. In the curved nickel mine tunnel the 2.4 GHz reach fell from 380 m to 120 m, so curves can add relays.

**The most useful next step is a measurement**: loss at 869.5 MHz and 2.4 GHz along 200 m of a real rock tunnel about 1.5 m wide, with the antenna at 0.1 m and 0.3 m from the wall. Two pairs of cheap radio boards are enough, and the result would replace the largest uncertainty.

## Runs

| | mesh-simulation-001 | mesh-simulation-002 |
|---|---|---|
| Content | Validation, links, placing, network | Links and placing, with the coverage fix and two more scenarios |
| Date | 2026-12-24 | 2026-12-24 |
| Commit | 7ffe515 | a966399 |
| Command | `python3 simulation/validate.py simulation/validation.json`, then `python3 simulation/run.py simulation/mesh.json OUT --steps links,placement`, then the same with `--steps network` | `python3 simulation/run.py simulation/mesh.json OUT --steps links,placement` |
| Seeds | Tunnels 0 to 99 for placing, 0 to 29 for the network, 100 trials each | Tunnels 0 to 99 |
| Tools | Python 3.13.18, numpy 2.5.3. Chart: matplotlib 3.11.2 | Same |
| Later run | `mesh-simulation-003`: commit 02ccd00, 2026-12-24, `python3 simulation/run.py simulation/mesh_75_relays.json OUT --steps network`, tunnels 0 to 29, 100 trials each, about 2 minutes | |
| Time | About 12 minutes on 4 cores | About 7 minutes |

The relay counts and distances of the scenarios present in both runs are identical. The coverage values of run 001 are wrong in wide or smooth tunnels and are not used. The chart comes from run 002: `python3 simulation/plot.py placement.json docs/experiments/images/mesh-simulation-relays.png`. Tests: `python3 -m pytest simulation analysis`.

Raw output, in the shared files under `data/`:

| File | Bytes | SHA-256 |
|---|---|---|
| `mesh-simulation-001/links.json` | 8039 | `8c538d91e477f3a65d673020fc59ea29c3ed592a9c18ea8c447c3546e60c1fb9` |
| `mesh-simulation-001/network.json` | 8896225 | `4a8ea126123d323996e86c6fef502a882a277bab23a565e3fb82930d2f6c4069` |
| `mesh-simulation-001/network.txt` | 7596 | `f1df79e1a61cececb8fda6018f146811f6d2f2f47b1a9e9f5977a797cd3470bd` |
| `mesh-simulation-001/placement.json` | 2497304 | `f58bce4b171daa11d5bd2f6f870214363ccfb5332f06c33bfa5a733f992d176c` |
| `mesh-simulation-001/placement.txt` | 17842 | `b124a518d07545c661ce9b45ecd20eb7fca66d68e7f06cf8f1452ed05d212c86` |
| `mesh-simulation-001/validation.txt` | 2496 | `b62c2a108636da5b67d43fa47525f50dba4451369f4a9f0ef5ea573dbb3f5ab1` |
| `mesh-simulation-002/links.json` | 8039 | `0898baabce24dba85cef2fb7a76d7da6648cdd00746b78549c519a2e7208311a` |
| `mesh-simulation-002/placement.json` | 2860829 | `831f6d1ef7384025c5b80f26104ecf0fd97325a0cbcf0d15ccf99eb476c5aafd` |
| `mesh-simulation-002/placement.txt` | 19472 | `654740a21b033a68f246338c1bd3684df2f3a0e5f86a503251cdf0f9a33f0acd` |
| `mesh-simulation-003/network.json` | 3838351 | `5c438d606c3d10a9a11959d51f81a4de1e28c7d82e68ce55a99a17c36c821931` |
| `mesh-simulation-003/network.txt` | 2873 | `2dada97364d63d02756ce1cae0180f96f1c56b242c3d4b109014d24c0851423f` |
