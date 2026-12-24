# Measurements used by the mesh simulation

Consulted on 2026-12-24 for [mesh-simulation-001](../experiments/mesh-simulation-001.md) and [rock-model-001](../experiments/rock-model-001.md). Read online through a tool that extracts the text, some only in part. **Check the original before a hardware decision.** No copy is kept here.

## Used in the model

| # | Source | License | Used for |
|---|---|---|---|
| 1 | Zhou et al., RF Propagation in Mines and Tunnels, source [1] of the [requirements sources](requirements-sources.md) | Not checked | Slope in concrete (check) and in four mines (fit) |
| 2 | Jacksha, Zhou, [RF propagation around corners](https://pmc.ncbi.nlm.nih.gov/articles/PMC5472338/), 2016 | Not stated | Corner loss with the transmitter 70 m or 90 m away, and 10 m away. **Read wrong at first:** its table has three polarisations for each of four frequencies. Vertical antennas: 47 dB, 40 dB, 30 dB at 915 MHz and 28 dB, 47 dB, 27 dB at 2450 MHz |
| 3 | Zhou et al., [Attenuation along a concrete mine tunnel](https://stacks.cdc.gov/view/cdc/228001/cdc_228001_DS1.pdf) | Not checked | Wall values: relative permittivity 8.9, conductivity 0.15 S/m. Equivalent height of 2.35 m |
| 4 | [Measurement of RF propagation in tunnels](https://stacks.cdc.gov/view/cdc/228000/cdc_228000_DS1.pdf) and [Zhou, Jacksha, 2017](https://stacks.cdc.gov/view/cdc/228386/cdc_228386_DS1.pdf) | Not checked | Form of the mode and image-ray sums |
| 5 | Branch, [915 MHz LoRa in a gold mine](https://pmc.ncbi.nlm.nih.gov/articles/PMC9699343/), 2022 | CC BY 4.0 | Fading: 4.5 dB standard deviation |
| 6 | [2.4 GHz channel in an underground mine](https://www.wirelesslab.ca/File/pdf_files/journals/J012.pdf), IEEE Transactions on Wireless Communications 4(5), 2005 | Not stated | Fading: 6.13 dB standard deviation around the mean line (unit not stated in the text read), very rough walls |
| 7 | Boutin et al., [Radio wave characterization in mine tunnels](https://www.academia.edu/21931782/Radio_Wave_Characterization_and_Modeling_in_Underground_Mine_Tunnels) | Not stated | Rapid changes: Rice with line of sight, Rayleigh without |
| 8 | Januszkiewicz, [Human body shadowing at 2.4 GHz](https://pmc.ncbi.nlm.nih.gov/articles/PMC6211019/), 2018 | CC BY 4.0 | Check of the loss behind a person: 10 dB for one, 15 dB for two, median, indoors |
| 9 | [The impact of the physical layer on concurrent transmissions](https://arxiv.org/pdf/2005.13816.pdf), 2020 | Not checked | Copies of the same message disturb each other within 3 dB. 802.15.4 works with 3 simultaneous transmitters and drops with 4 |
| 10 | Liao et al., [Multi-hop LoRa with concurrent transmission](https://doaj.org/article/16e78e0ad04b4cc7a020e707ddac8bab), IEEE Access, 2017 | Not checked, only the abstract was read | LoRa receivers tolerate simultaneous copies |

## Used to check the result

| Source | Measured | Compared with |
|---|---|---|
| Nickel mine, source [6] of the [technology survey](technology-survey.md) | 380 m on the axis, 180 m on the wall, 120 m on the floor. 3 dBm, limit near -80 dBm | Effect of the antenna position |
| Cave rescue teams, source [1] of the survey | 40 m across two sharp bends, 120 m in a wide passage without direct sight, 10 m to 15 m in crawls 0.5 m high | Links in narrow passages |

[Antennas near the wall](https://ishmii.org/wp-content/uploads/2012/09/388.pdf) and [the Aldwych tunnel](https://www.cl.cam.ac.uk/research/dtg/archived/files/publications/public/yw264/Modified%202D%20Finite-Difference%20Time-Domain%20Technique%20for%20Tunnel%20Path%20Loss%20Prediction.pdf) agree in words that a radio on the wall reaches less far, but give the values only in figures.

## Found for the rock model

| Source | License | Content |
|---|---|---|
| [Geometric Simplifications of Natural Caves](https://www.mdpi.com/2079-9292/10/23/2914), Electronics 10(23), 2914, 2021 | CC BY 4.0 | Loss at 1.3 GHz, 2.3 GHz and 5.8 GHz in a tunnel 1.5 m × 1.5 m and in a cave 0.6 m × 2.1 m. **The closest measurements to our size.** The complete paper was read. The values of figure 2 are in `simulation/cave.json`, used to check the rock model |
| [Water 12(12), 3492](https://www.mdpi.com/2073-4441/12/12/3492), 2020 | Not checked: page not opened | Laser scans of a blasted tunnel: roughness peaks at a length of 3.5 m |
| NIST Technical Note 1546 | Not checked | Radio in the Hazel-Atlas mine, tunnels 1.9 m to 2.6 m. Not used: the loss for each distance was not found in the text read |

## Not available

* Rak and Pechac, [UHF propagation in caves and subterranean galleries](https://www.researchgate.net/publication/3019111_UHF_Propagation_in_Caves_and_Subterranean_Galleries), IEEE, 2007. The page can't be opened from the cloud environment. **It is the most useful missing paper**, because it measured passages closer to our size.
* The complete paper of Liao et al. [10], to check how many LoRa relays can repeat a message together.
* No measurement was found for a tunnel of 1.5 m × 2.0 m in rock, for flooding over 50 hops, or for people in a narrow tunnel.
