# band-comparison-001: 868 MHz or 2.4 GHz in a narrow tunnel

> **Correction, 2026-12-24.** The corner losses used here (40 dB at 915 MHz, 56 dB at 2450 MHz, and 33 dB in the milder corner) were read from the wrong columns of source [13]: they were measured at 5.8 GHz. With vertical antennas the source gives 47 dB, 40 dB and 30 dB at 915 MHz, and 28 dB, 47 dB and 27 dB at 2450 MHz, in three sites. The comparison at corners is therefore wrong, and it was too favourable to 869.5 MHz. The other results don't use these values. See [rock-model-001](rock-model-001.md#corners).

**Result.** In a straight tunnel 1.5 m wide and 2.0 m high, 2450 MHz loses much less per metre than 869.5 MHz, but starts at a disadvantage. With the power allowed in Europe, the two are equal at about 160 m to 200 m, or 230 m to 290 m with one 90° corner. Below that distance 869.5 MHz is better, above it 2450 MHz is. Both bands go on to the simulations.

| Run | Value |
|---|---|
| Plan | [band-comparison](../plans/band-comparison.md) |
| Date | 2026-12-24 |
| Commit | 6b43769 |
| Command | `python3 analysis/tunnel_loss.py analysis/band_comparison.json` |
| Tools | Python 3.13.18, no other packages. Tests: `python3 -m pytest analysis`, pytest 9.1.1 |
| Seeds | None, the calculation has no random part |
| Type of result | Calculated. Corner loss: measured |

## Why the bands behave differently

1. **A tunnel is a waveguide, not open space.** The wave bounces along the walls, and at each bounce some power enters the rock or concrete. The loss per metre grows with the square of the wavelength and falls with the cube of the tunnel's width and height. The wavelength is 34 cm at 869.5 MHz and 12 cm at 2450 MHz, so flat walls absorb 8 times more, in dB, at 869.5 MHz. In a 1.5 m wide tunnel this effect is strong.
2. **Antennas favour the lower band.** A small antenna couples less power into the tunnel at 2450 MHz. For the two antennas of a link, the loss is 52 dB against 34 dB, so 18 dB more.
3. **The rules favour the lower band.** 500 mW e.r.p. at 869.4 MHz to 869.65 MHz is about 29 dBm e.i.r.p. The general limit at 2.4 GHz is 10 dBm e.i.r.p., so 19 dB less. Wideband systems may use up to 20 dBm, with density limits.
4. **Corners favour the lower band.** In a tunnel of similar size (1.8 m × 2.4 m, side tunnel 1.5 m × 2.1 m), one 90° corner cost 40 dB at 915 MHz and 56 dB at 2450 MHz [13]. In a second mine the two bands lost the same, 33 dB. Polarisation was not the same for the two bands.
5. **Uneven walls favour the lower band.** Walls that are not parallel spread the beam, and this grows with frequency.

Points 2 to 5 are mostly fixed costs. Point 1 grows with every metre, so it wins on long links.

## Results

Vertical antennas, which suit a tunnel that is taller than it is wide. Total loss of the link in a straight tunnel:

| Distance | Smooth concrete, 869.5 MHz | Smooth concrete, 2450 MHz | Rough rock, 869.5 MHz | Rough rock, 2450 MHz |
|---|---|---|---|---|
| Loss per 100 m | 25.9 dB | 3.3 dB | 33.5 dB | 15.3 dB |
| 100 m | 60 dB | 55 dB | 67 dB | 67 dB |
| 200 m | 85 dB | 58 dB | 101 dB | 82 dB |
| 400 m | 137 dB | 65 dB | 168 dB | 113 dB |
| 1000 m | 292 dB | 84 dB | 369 dB | 205 dB |

Distance beyond which 2450 MHz is better:

| Condition | Smooth concrete | Rough rock |
|---|---|---|
| Same transmitted power | 80 m | 99 m |
| Power limits of the two bands | 164 m | 204 m |
| Power limits and one 90° corner | 235 m | 292 m |

Horizontal antennas lose more in both bands, and halve these distances.

## Check against measurements

Loss in dB per 100 m, vertical / horizontal, against the measured slopes in [1]:

| Tunnel | Frequency | Calculated | Measured |
|---|---|---|---|
| Concrete, 1.8 m × 2.35 m | 915 MHz | 14.2 / 26.6 | 14.2 / 25.1 |
| Concrete, 1.8 m × 2.35 m | 2450 MHz | 2.0 / 3.7 | 2.0 / 3.7 |
| Hard rock, 3.0 m × 2.55 m | 915 MHz | 14.0 / 11.0 | 28.4 / 26.8 |
| Hard rock, 3.0 m × 2.55 m | 2450 MHz | 12.2 / 11.8 | 6.4 / 5.2 |

* **Smooth concrete:** within 7 % in both bands, so the model can be used there.
* **Rough rock:** wrong by a factor of about 2, with the values assumed for roughness (0.1 m) and tilt (1°). It is too optimistic for 915 MHz and too pessimistic for 2450 MHz, so the real advantage of 2450 MHz may start earlier. The rock columns are only an indication.

## Limits

* Only the lowest mode, and only far from the antennas. The values at 50 m to 100 m are the least reliable.
* The formulas are those of Emslie et al. [14]. The source's equations were not readable in the extracted text, so they were written from general knowledge and checked against its table IV (within 0.2 dB) and the measured slopes.
* Not included: people in the tunnel, antennas close to a wall, water, metal, fading, receiver sensitivity and interference. People matter more here, because they fill much of a 1.5 m wide tunnel.
* Metal tunnels are not covered: walls lose much less there, and the comparison can change.
