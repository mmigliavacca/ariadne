# rock-model-001, rock-model-002 and mesh-simulation-004: rough rock in a narrow tunnel

**Result.** The number of relays depends mainly on one quantity that was not in the first model: how uneven the walls are. With relays 0.3 m from the wall and a spare path, 75 relays cover 10 km in 90 % of the simulated tunnels up to a roughness of about 8 cm RMS. At 10 cm they do so in 72 %, at 15 cm in 15 %. 2.4 GHz alone needs almost the same relays as the dual-band radio up to 10 cm.

![Relays needed against roughness](images/rock-relays.png)

RMS roughness is the standard deviation of the position of the wall around its mean line. With 8 cm, most of the wall is within ±16 cm of the mean. **It can be measured with a tape or a laser scanner, without radios.**

Everything here is simulated, except where a measurement is named. **No radio measurement was found for a rough rock tunnel of 1.5 m × 2.0 m**, so the absolute numbers remain estimates. The model does agree with the loss measured in a rough cave 0.6 m wide, see [below](#check-in-a-measured-cave).

## Answers to the questions of the plan

### 1. Why a narrow tunnel is worse

A rough wall turns part of the wave towards steeper directions, which the rock absorbs. In a narrow tunnel the wave hits the walls more often and more steeply, so the same roughness costs much more.

![Loss against roughness](images/rock-loss.png)

At 10 cm the loss at 2.4 GHz is 11.0 dB every 100 m in a tunnel of 1.5 m × 2.0 m, 2.8 dB in one of 3.0 m × 2.55 m, and 0.3 dB in one of 6 m × 5 m.

### 2. The roughness that explains the four mines

One value of roughness and one correlation length for each mine, fitted at 915 MHz and 2450 MHz with both polarisations:

| Mine ([NIOSH](https://stacks.cdc.gov/view/cdc/228212)) | Section | Fitted RMS | As a share of the height | Error | What the source says about the walls |
|---|---|---|---|---|---|
| Hard rock | 3.0 m × 2.55 m | 21 cm | 8 % | 1.5 dB | Rough rock, section varies by about ±0.5 m |
| Experimental coal mine | 3.1 m × 2.05 m | 14 cm | 7 % | 0.6 dB | Significant roughness on all walls |
| Eastern coal mine | 6.1 m × 1.85 m | 14 cm | 8 % | 1.5 dB | Up to 0.3 m of variation |
| Western coal mine | 6.1 m × 2.4 m | 20 cm | 8 % | 1.0 dB | Up to 0.3 m of variation |

* The error is on the slope in dB, as 10 log10(model / measured).
* **The hard rock value is believable. Those of the coal mines are probably high**, since 0.3 m of total variation suggests less. The fit also has to explain side openings, metal mesh and rails, which the model leaves out.
* The loss at 455 MHz was not used in the fit. The model gives 0.77 to 1.55 times the measured value.
* **Each mine predicted from the other three:** typical error 2.2 dB at 915 MHz (factor 1.7) and 1.0 dB at 2450 MHz (factor 1.3). The first model had 2.6 dB and 1.2 dB. The improvement is small, but the new model has a physical reason to hold in a smaller tunnel, and the first one did not.

### 3. The loss at 1.5 m × 2.0 m

Vertical antennas, dB every 100 m:

| Walls | 869.5 MHz | 1.9 GHz | 2.4 GHz |
|---|---|---|---|
| Smooth | 26.7 | 5.5 | 3.3 |
| 5 cm RMS | 30 | 7.6 | 5.4 |
| 7.5 cm | 34 | 10 | 7.8 |
| **10 cm, reference** | **40** | **14** | **11** |
| 12.5 cm | 48 | 19 | 17 |
| 15 cm | 57 | 28 | 24 |
| First model | 42 | 12 | 10 |

The first model was equivalent to walls of 9 cm to 10 cm. The roughness of a tunnel 1.5 m wide is **assumed**: the mines give 14 cm to 21 cm in larger sections, or 7 % to 8 % of the height. The same share of 1.5 m is 11 cm. A lined or bored water channel is smoother.

Horizontal antennas lose more at every roughness simulated up to 15 cm.

### 4. Relays and radio

Relays for 10 km, median / enough for 90 % of 100 tunnels. Relays 0.3 m from the wall, each hears the two before it, one corner for each km. The limit in rough rock is 75.

| Scenario | A, FSK 869.5 + LoRa 2.4 | B, FSK 869.5 | C, DECT NR+ | D, LoRa 2.4 |
|---|---|---|---|---|
| Concrete | **26 / 28** | 76 / 84 | **32 / 35** | **27 / 28** |
| Rock, 3 cm | **29 / 38** | 80 / 133 | **36 / 45** | **30 / 38** |
| Rock, 5 cm | **35 / 47** | 86 / 147 | **41 / 54** | **35 / 48** |
| Rock, 7.5 cm | **46 / 66** | 100 / 173 | **52 / 75** | **46 / 67** |
| **Rock, 10 cm, reference** | 62 / 93 | 116 / 208 | 66 / 103 | 64 / 100 |
| Rock, 12.5 cm | 81 / 131 | 137 / 251 | 93 / 159 | 90 / 144 |
| Rock, 15 cm | 104 / 181 | 162 / over 300 | 126 / 238 | 118 / 206 |
| 10 cm, no corners | 46 / 82 | 100 / 159 | 51 / 88 | 48 / 83 |
| 10 cm, 5 corners for each km | 96 / 127 | 140 / 194 | 104 / 135 | 104 / 135 |
| 10 cm, relays 0.1 m from the wall | 78 / 117 | 138 / 246 | 82 / 128 | 80 / 122 |
| 10 cm, relays on the floor | 82 / 128 | 125 / 224 | 87 / 135 | 92 / 141 |
| 10 cm, 2.4 GHz at 20 dBm | 54 / 85 | as above | as above | 54 / 87 |
| 10 cm, hears only one relay | **31 / 46** | 58 / 103 | **33 / 50** | **32 / 50** |
| 15 cm, hears only one relay | 51 / 90 | 80 / 156 | 63 / 118 | 58 / 102 |
| Mine 3.0 m × 2.55 m, 19 cm | **38 / 54** | 63 / 110 | **44 / 66** | **40 / 57** |
| Mine 6 m × 5 m, 19 cm | **18 / 20** | **20 / 28** | **19 / 22** | **19 / 21** |
| First rock model, with the corrected corners | 54 / 77 | 116 / 295 | 58 / 80 | 56 / 77 |

Bold candidates fit in 75 relays in 90 % of the tunnels. A with LoRa at 869.5 MHz needs from 0 to 6 relays fewer than A with FSK.

* **2.4 GHz alone (D) is now a real alternative.** Up to 10 cm it needs 0 to 7 relays more than A, with one band, one antenna and half the power of the relay (217 h of battery against 120 h). A needs 9 % to 12 % fewer in rougher rock, 6 % to 8 % fewer with many corners, and keeps a second independent path. Of the three sites with measured corners, one stops 2.4 GHz completely.
* **A remained the proposal** at the time of this report (D was chosen later, see [decision 0005](../decisions/0005-one-band.md)), because alarms are judged on the worst cases. The gain is smaller than the first report said for wide tunnels: there A and D now need almost the same relays.
* **869.5 MHz alone still doesn't fit**, except in wide tunnels.
* **0.3 m from the wall still helps:** 20 % fewer relays than at 0.1 m, against 28 % in the first model. A rough wall strengthens the field close to it, by 3 dB to 4 dB for each antenna.

Alarms at 10 cm, up to 75 relays, one relay lost, 99th percentile of the latency:

| Case | A, FSK + 2.4 | C, DECT NR+ | D, LoRa 2.4 |
|---|---|---|---|
| 4 people | 1.9 s | 1.2 s | 1.9 s |
| 4 people, links 10 dB worse later | 4.2 s | 2.5 s | 4.3 s |
| 10 people, 3 alarms | **14.4 s** | 9.1 s | **14.5 s** |

With 4 people, every alarm that had a path arrived within 30 s. If all links get 10 dB worse after placing, 3.7 % of the alarms with A and 3.4 % with D have no path. Bold misses the 10 s of PER-01, as before, and there 0.02 % (A) and 0.03 % (D) of the alarms with a path also took longer than 30 s. The repetition rule is still to be improved.

### 5. Sionna RT

* **Smooth straight tunnel: accurate.** It matches the same rays computed by hand within 0.2 dB at 40 m and 80 m, in both bands. The hand calculation agrees with the mode theory, and that agrees with the measured concrete tunnel within 11 %. Two conditions: antennas off the axis, and enough bounces. With both antennas exactly on the axis it is wrong by up to 9 dB.
* **Rough walls: not usable.** It has a scattering coefficient that removes the same share of power at any angle, and no height of the roughness. It can be tuned to one tunnel and one frequency, but doesn't predict another.
* **Corners:** see below.

## Corners

**The first simulations used wrong corner losses.** The table of [Jacksha and Zhou, 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC5472338/), source [13] of the technology survey, has three polarisations for each of four frequencies. Its header was read wrong, and the values taken as 915 MHz and 2450 MHz are those at 5.8 GHz. For vertical antennas, transmitter 70 m or 90 m before the corner:

| Site | 915 MHz, used before | 915 MHz, right | 2450 MHz, used before | 2450 MHz, right |
|---|---|---|---|---|
| Grand Coulee, 1.8 m × 2.4 m, side 1.5 m × 2.1 m | 40 dB | 47 dB | 56 dB | 28 dB |
| Coal mine, 2.7 m wide | 33 dB | 40 dB | 33 dB | 47 dB |
| Western mine, 5.7 m wide | 32 dB | 30 dB | 38 dB | 27 dB |

At 10 m from the corner, Grand Coulee gives 44 dB at 915 MHz and 36 dB at 2450 MHz. The table was read as text, so check it in the original before a hardware decision.

**The effect on the relays is small**, because the team places a relay in the junction: with the first rock model A with FSK goes from 53 / 75 to 54 / 77 and D from 55 / 76 to 56 / 77.

Two independent calculations for the junction of Grand Coulee, vertical antennas:

| Method | 915 MHz | 2450 MHz |
|---|---|---|
| Measured | 47 dB | 28 dB |
| Sionna RT, 70 m before the corner, 8 m to 35 m after it | 38 dB to 53 dB | 39 dB to 50 dB |
| openEMS, seen from above, transmitter 10 m to 100 m before the corner, and lowest mode alone | 47 dB to 55 dB | 61 dB to 85 dB |

* At 915 MHz the three agree.
* At 2450 MHz both calculations lose more than the measurement. openEMS is an upper limit: a real wave also carries steeper parts, which turn more easily. **How well 2.4 GHz turns a corner remains uncertain.** The simulator uses the measured values, 27 dB to 47 dB. If the calculations are right, D would lose more than A.

## How the fast model was checked

A full-wave simulation of kilometres of tunnel is not possible, so a fast model follows the wave between two rough walls (`simulation/rough_slab.py`). The loss of the tunnel is the sum of side walls and of floor with ceiling. It was compared with openEMS on the same walls:

| Case, rough walls | Comparisons | Fast model against openEMS |
|---|---|---|
| Side walls, 869.5 MHz, correlation 0.3 m and 0.6 m | 8 | 6 % to 17 % lower |
| Side walls, 2.44 GHz | 4 | 2 % lower to 22 % higher |
| Floor and ceiling, 869.5 MHz, correlation 0.3 m and 0.6 m | 8 | 20 % lower to 10 % higher |
| Floor and ceiling, 2.44 GHz | 4 | 9 % lower to 8 % higher |
| Complete tunnel 1.5 m × 2.0 m, 869.5 MHz, 10 cm | 2 | 6 % lower and 8 % higher (openEMS: 41 dB and 31 dB every 100 m) |
| Either pair of walls, 869.5 MHz, correlation 0.15 m | 4 | 24 % lower to 23 % higher |

* The plan accepted the fast model if it stayed within 20 %. **That is met in 25 of the 26 comparisons with a correlation of 0.3 m or more**, and the other is 22 % high. It isn't met with shorter, sharper bumps of 0.15 m, where the errors of the two pairs of walls have opposite signs. The relay counts use 0.6 m. On this basis the model is accepted for 0.3 m or more, not for 0.15 m.
* Smooth walls agree within 7 %, except floor and ceiling at 2.44 GHz: openEMS gives 2.1 dB every 100 m where theory gives 2.6 dB, and a finer grid doesn't change it. The simulated section is a few metres long, so the difference is only about 0.05 dB in the simulation. The cause was not established.
* At 2.44 GHz a complete tunnel needs too much memory, so there the sum of the two pairs of walls is not checked. Roughness above 15 cm is not checked either.

## Check in a measured cave

Run `rock-model-002`. [Novak and others, 2021](https://doi.org/10.3390/electronics10232914) measured the loss in Skirwith Cave, 0.6 m wide and 2.1 m high on average, with vertical antennas over 41 m. They estimate the roughness at around 100 mm. Nothing in the model was fitted to this cave, and the correlation of 0.6 m is the one already used for the relay counts. Slope beyond 10 m, dB per **metre**:

| | 1.3 GHz | 2.3 GHz | 5.8 GHz |
|---|---|---|---|
| **Measured** | **1.99 ± 0.07** | **1.47 ± 0.10** | **1.00 ± 0.09** |
| **Rock model, 10 cm RMS, correlation 0.6 m** | **2.10** | **1.47** | **0.98** |
| Rock model, 10 cm, correlation 0.3 m | 3.09 | 2.18 | 1.45 |
| Rock model, 10 cm, correlation 1.2 m | 1.32 | 0.93 | 0.59 |
| Rock model, 7 cm, correlation 0.6 m | 1.23 | 0.74 | 0.44 |
| Smooth walls | 0.45 | 0.14 | 0.02 |
| First rock model | 0.70 | 0.26 | 0.16 |

* **The rock model agrees within 6 % in all three bands**, and roughness explains most of the loss. The first model gives about 3 to 6 times too little.
* The match is better than the inputs deserve. The correlation of the cave walls is unknown, and between 0.3 m and 1.2 m it changes the result by up to about 55 %. The source doesn't say whether 100 mm is an RMS value. The cave also winds a little and changes section, which the model leaves out.
* It is one cave, and the values were seen shortly before the plan of this check was written. It supports the model, but it doesn't prove it at 1.5 m.
* The model was also compared with openEMS at this width, 0.6 m, at 1.3 GHz and 2.3 GHz with 5 cm and 10 cm: from 8 % lower to 4 % higher in 12 comparisons.

**Gentle bends cost a lot too.** In the same paper, the KMC Roof Tunnel (1.5 m × 1.5 m, almost smooth) has a bend of 45° at 8 m and one at 21 m. The mean loss grows by 16 dB to 20 dB across the first, and by 0 dB to 11 dB across the second, including 4 m of distance. The simulator has only 90° corners, so a winding tunnel needs more relays than calculated here.

## How far to trust it

* The roughness of the user's tunnels is unknown, and it changes the relay count by a factor of 3 between 5 cm and 15 cm. **This is now the largest uncertainty.**
* Each simulated tunnel gets its own roughness, spread by 22 % around the nominal one as among the four mines, and an error of 1.5 dB at 869.5 MHz and 1.0 dB at the higher bands on the slope.
* Real rock is not a Gaussian surface. In a blasted tunnel of about 30 m², laser scans show a peak at 3.5 m, the length of one blast, and less roughness at shorter lengths ([Water, 2020](https://www.mdpi.com/2073-4441/12/12/3492)). Between 0.3 m and 1.2 m of correlation, the loss changes by about 15 % at 10 cm.
* The rock has permittivity 8.9 and conductivity 0.15 S/m, as measured in concrete. Other rocks and wet walls were not simulated.
* Not included: slow curves and bends of less than 90°, narrow points beyond the random ones, metal, clock errors.

## Useful next steps

1. **Measure the roughness of a typical tunnel.** Distance from a stretched string to the wall every 25 cm over 10 m, on both sides at two heights. The standard deviation is the number to compare with the chart. A phone with a laser scanner also works.
2. **Add bends of 45° to the simulator,** starting from the measurements in the KMC Roof Tunnel.

## Runs

Everything ran on 2026-12-24 from committed code, on 4 CPU cores. The checks are part of `rock-model-001`. The commands are run from the root of the repository, and [simulation tools](../resources/simulation-tools.md) explains how to install openEMS and Sionna RT.

| Content | Commit | Command | Seeds | Output |
|---|---|---|---|---|
| Fit to the mines and loss at 1.5 m × 2.0 m | 2dc9856 | `python3 simulation/rock.py simulation/rock.json OUT` | In `rock.json` | `fit.txt`, `tables.json` |
| Loss table for the mesh | b558400 | `python3 simulation/rock.py simulation/rock.json simulation/rock_loss.json --table` | In `rock.json` | `mesh-table.txt`, `simulation/rock_loss.json` |
| Fast model against openEMS | 07667e5 | `python3 simulation/validate_rough.py simulation/validate_rough.json OUT` | 0, and 1 where there are two | `full-wave.txt`, `full-wave.json` |
| Corner with openEMS | 632cb38 | `python3 simulation/corner.py 915 1.8 1.5`, then with `2450` | None | `corner-full-wave.txt` |
| Corner and straight tunnel with Sionna RT | 632cb38 | `python3 simulation/ray_tracing.py corner MHZ BOUNCES SAMPLES DISTANCE`, with the values printed in the output, then `ray_tracing.py straight` | Default of Sionna RT, 42 | `ray-tracing.txt` |
| Comparison with the cave | 07b0906 | `python3 simulation/cave.py simulation/cave.json OUT` | 0 to 7 | `rock-model-002/cave.txt`, `cave.json` |
| Fast model against openEMS at 0.6 m | 07b0906 | `python3 simulation/validate_rough.py simulation/validate_cave.json OUT` | 0 to 3 | `rock-model-002/full-wave.txt`, `full-wave.json` |
| `mesh-simulation-004` | 45a40f0 | `python3 simulation/run.py simulation/mesh_rock_model.json OUT` | Tunnels 0 to 99 for placing, 0 to 29 for the network | `mesh-simulation-004/` |

* Times: about 11 minutes for the mesh, 23 for the comparison with openEMS.
* Tools: Python 3.13.18, numpy 2.5.5 (the simulator pins 2.5.3), openEMS and Sionna RT as in [simulation tools](../resources/simulation-tools.md), matplotlib 3.11.2 for the charts.
* Charts: `python3 simulation/plot_rock.py placement.json docs/experiments/images`.
* Tests: `python3 -m pytest simulation analysis`, 53 passed.
* The corner outputs carry no run record. Their commit was noted when the runs started.

Raw output, in the shared files under `data/`:

| File | Bytes | SHA-256 |
|---|---|---|
| `rock-model-001/corner-full-wave.txt` | 189 | `7d41fd67820237a7a91b73fd0c73bc2b7d22ad9fb0713618d98be1e1a8cc47ae` |
| `rock-model-001/fit.txt` | 2738 | `c36107ee42e417aedbadb50af8452c461defa819fd6f1407735432e3d7af6a2a` |
| `rock-model-001/full-wave.json` | 9893 | `c7f546744effc5f62bf3c015f4277270e330c2b3dc93c8aa75716537705f67b0` |
| `rock-model-001/full-wave.txt` | 4901 | `f673e3d2f93ff2e36bbf68107f7ca107e0e7f220f24b6745e869890e61089584` |
| `rock-model-001/mesh-table.txt` | 4122 | `5494e280702695f6c6cf430e006fa553ab40cd6e49da190616b786f0ec00862a` |
| `rock-model-001/ray-tracing.txt` | 2146 | `be380c16b50e6ac35ce244c28af1f1b40c1d19393de42ab4f0ddacf08f556c85` |
| `rock-model-001/tables.json` | 181093 | `52fc5f9dfce04144536d5bff2e78e6132f661ffebf2aee6f45418a7b1f338bf8` |
| `mesh-simulation-004/links.json` | 9173 | `f2109571feba231a3936811a7c2a2d0e92c5d321a009d21402f4997ee19addde` |
| `mesh-simulation-004/network.json` | 3827982 | `abc18ecec89fbb878cf837087c6c713e25e60c2d1cf5269302cd53804f71a5ea` |
| `mesh-simulation-004/output.txt` | 25870 | `fbe560510ff5b90e48073258a1c2ec588fc1972a920c9e9efef6be29b6a8640e` |
| `mesh-simulation-004/placement.json` | 3573707 | `065078f5117c8446ab77bf6905599873ba204a6d4b68210deab850b85e1dc856` |
| `rock-model-002/cave.json` | 1183 | `3f51558bc127930ace9eafb221b401a3c5ff6f2a00eabffc78168916b861efd5` |
| `rock-model-002/cave.txt` | 1201 | `517e8d91b4374285d2c5a7ec073e34a533546777fa634fab1186968239ec8cda` |
| `rock-model-002/full-wave.json` | 3440 | `71c97cb5ec9d88d01f14af00006ffc9ba108356e850936d9bcd823801e2f0d3d` |
| `rock-model-002/full-wave.txt` | 1800 | `600622b87499999c3640e95008468887d83fcefedff040f3be174ad52e2394ee` |

The values measured in the caves are in `simulation/cave.json`, read from the vector drawing of figure 2 of the paper (CC BY 4.0) and rounded to 0.1 dB.
