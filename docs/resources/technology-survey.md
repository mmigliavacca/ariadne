# Technology survey

State of the art, open source projects, commercial products and components that could serve Ariadne, compared with the [requirements](../requirements.md). Consulted on 2026-12-24. The calculation that follows is in [technology-screening-001](../experiments/technology-screening-001.md).

Most sources were read through a tool that extracts text, and some only in part. **Check the original document before a hardware or legal decision.** No copy is kept here. Numbers in square brackets refer to the [sources](#sources).

## Main findings

1. **No product found meets the requirements.** Mine and robot mesh nodes are too heavy, too power-hungry or meant for 50 m spacing.
2. **The closest precedent is cave rescue.** Teams in Europe and the US already drop LoRa relays of 160 g to 180 g, one of them powered by one 18650 cell. This confirms the concept.
3. **Their measured spacing is a warning.** It is 40 m to 100 m between relays, against the 200 m that 50 relays on 10 km require. Caves are narrower and more winding than our tunnels, but the simulations must explain this gap.
4. **Relay position matters as much as the band.** In a mine, the same 2.4 GHz radio reached 380 m on a tripod in the middle of the tunnel, 180 m on the wall and 120 m on the floor [6].

## Field experience

| System | Radio | Conditions | Result | Type |
|---|---|---|---|---|
| Vangelis, cave rescue, UK [1] | LoRa, about 868 MHz | Human-sized cave passage | 40 m across two 90° bends, 70 m to 120 m in two easier sites, 10 m to 15 m in crawls 0.5 m high | Measured |
| Flamingo, cave rescue, US [1] | LoRa, band not stated | Caves, up to 16 hops | 40 m to 100 m between nodes. Under 2 min over 16 hops. Under 160 g, one 18650 cell | Measured. Battery of 10 to 14 days: estimated |
| Meshocan, cave rescue, Spain [1] | LoRa, 868 MHz | Caves | Relay of 180 g, about 40 €. The report calls mesh use stable up to 7 hops and unreliable beyond 15 | Declared by the team |
| Railway tunnel, Switzerland [2] | LoRa, 868 MHz, SF12, 16 dBm e.i.r.p. | 8 m × 6 m, 2400 m long | Received along the whole tunnel. 30 dB to 40 dB lost into side passages | Measured |
| Potash mine, Germany [3] | LoRa, 868 MHz, SF7, 14 dBm | Wide rooms, no line of sight | Packet loss under 15 % beyond 1000 m | Measured |
| Road tunnel, Italy [4] | 802.15.4, 2.4 GHz | Nodes 60 m apart | 99.98 % delivered in a sparse network of 8 nodes | Measured |
| Two road tunnels [5] | 802.15.4, 2.4 GHz, -1 dBm | One is 10 m × 8 m | 96.7 % delivered on a 120 m link | Measured |
| Nickel mine, Australia [6] | ZigBee, 2.4 GHz, 3 dBm | Section not stated | Straight: 380 m on the axis, 180 m on the wall, 120 m on the floor. Curved: 120 m | Measured |
| Zinc mine, Australia [7] | ZigBee, 2.4 GHz | Section not stated | About 100 m straight, 70 m curved | Measured |
| Team CoSTAR, DARPA challenge [8] | Silvus radios, band not stated | Caves and mines, robots | Up to 13 relays dropped. Effective range of 68 m to 173 m | Measured |

Tunnels wider than ours lose much less per metre, so [2], [3], [4] and [5] are optimistic for the reference tunnel. No measurement was found for a tunnel of 1.5 m × 2.0 m. The closest is the concrete tunnel of 1.8 m × 2.4 m in the [requirements sources](requirements-sources.md) [1].

## Commercial systems

Values declared by the vendors, except the CERBERUS node, which is described by its team.

| System | What it is | Useful figures | Why it does not fit |
|---|---|---|---|
| Sybet BatNode [9] | Battery mesh node for mines, voice and data. Version for explosive atmospheres available | 500 g, 5 days, IP67, spacing about 50 m, up to 100 nodes | 4 times the mass, and 200 nodes for 10 km |
| Sybet SpellCom [10], [11] | Cave rescue mesh, voice and data | MiniNode 250 g, 2.5 days active. Band and range not published | Twice the mass. Worth asking the vendor for range data |
| IWT Sentinel mine rescue [12] | Portable mesh nodes approved for US mines | 40 h battery | Band, range and mass not published. No European approval stated |
| Rajant DX2 [13] | Wi-Fi mesh radio | 123 g without battery, 2.8 W idle | 8 times the power limit of HW-08 |
| CERBERUS dropped node [14] | DX2 radio with battery and antenna | 245 g, 2 h battery | Battery life 12 times too short |
| Meshmerize [15] | Wi-Fi mesh software for tunnel building | 2 to 7 Mbit/s and 6 ms to 23 ms average over 3 hops | Needs access points with external power |

## Open source projects

| Project | License | Useful for Ariadne | Limits |
|---|---|---|---|
| Meshtastic [16], [17] | GPL-3.0 | Mature LoRa firmware and many boards. Good for early range tests | At most 7 hops. Default setting takes 0.5 s of airtime for each hop |
| MeshCore [17] | MIT, some paid extras | Up to 64 hops, fixed relays with a known path | Not designed for relays that are lost or collected |
| Vangelis, Flamingo [1] | Not checked | Tools to place relays by signal quality, relay hardware | Measured latency of several seconds for each hop |
| Opener [18] | Apache-2.0 | DECT NR+ driver | No networking yet, by its author's own account |

None of them can be used as it is: 50 hops in 10 s with an acknowledged alarm needs a protocol with scheduled transmissions. The best model found is synchronous flooding, in which all relays repeat a message in the same time slot, so the alarm does not depend on a chosen path. BlueFlood [19] reports 99.9 % delivery with it over Bluetooth radios in two buildings. No measurement was found over 50 hops, or for 50 LoRa relays.

## Rejected on published figures

| Technology | Reason |
|---|---|
| 169 MHz and 433 MHz radio | A narrow tunnel blocks long waves. At 455 MHz the concrete tunnel of similar size loses 56 dB to 78 dB every 100 m. No usable data was found at 169 MHz, but the trend is worse |
| Wi-Fi mesh and military-style mesh radios | Power: 2.8 W idle for the lightest one found, against 0.35 W |
| 5 GHz Wi-Fi, 5.8 GHz | Corners: 75 dB lost at one 90° corner with horizontal transmitter, 40 dB with vertical antennas. 25 mW limit in the short-range device rules |
| Radio through the rock (Nicola, Cavelink, QDX-M) [11] | Reaches 600 m to 1 km, not 10 km, with large antennas and very low data rate. Could serve as a separate emergency link in shallow tunnels |
| Cable (telephone wire, leaky feeder) | Must be laid for 10 km and one break cuts off everyone beyond it. Flamingo uses wire segments to cross hard spots, which remains a useful option |
| Optical fibre | As above, and it can't be collected easily. It is the lightest option though: 10 km of bare fibre weighs 0.95 kg with its spool [20], against 6 kg of relays. **In reserve** as an optional backbone |

## Components for the candidates

Declared by the manufacturers. Sensitivity is not measured under the same conditions by all of them (packet or bit errors, from 1 % to 10 %), which can shift a comparison by a few dB.

| Candidate | Example chip | Sensitivity used | Transmit power | Receiving current |
|---|---|---|---|---|
| LoRa 868 MHz, SF7, 250 kHz | Semtech SX1262 [21] | -121 dBm | 22 dBm, more with an amplifier | 5.3 mA |
| FSK 868 MHz, 50 kbit/s | TI CC1352P7 [22] | -110 dBm | 20 dBm | 5.4 mA |
| Wi-Fi HaLow, 1 MHz | Morse Micro MM8108 [23] | -107 dBm | 25.5 dBm, above the legal limit | 20 mA |
| DECT NR+, 1.9 GHz | Nordic nRF9151 [24], [25] | -103 dBm | 19 dBm | 47 mA |
| LoRa 2.4 GHz, SF7, 1625 kHz | Semtech SX1280 [26] | -108 dBm | 12.5 dBm | 8.2 mA |
| 802.15.4, 2.4 GHz | TI CC1352P7 [22] | -99 dBm | 20 dBm | 7.1 mA |
| Bluetooth coded, 125 kbit/s | TI CC1352P7 [22] | -104 dBm | 20 dBm | 7.1 mA |

* The Semtech LR2021 [27] covers both sub-GHz and 2.4 GHz with LoRa, FSK and 802.15.4-type signals, up to 22 dBm and 12 dBm. It is the natural chip for a dual-band relay. It has one radio, so listening to both bands at once needs two chips.
* For LoRa at 2.4 GHz with 812 kHz, -111 dBm is derived from the value at 1625 kHz, because half the bandwidth gains 3 dB.
* The SX1280 can also measure distance. Raw errors averaged 60 m to 144 m outdoors with reflections [28], so this does not meet FUN-09 (60 m) by itself.

## Rules for the bands

Limits from Implementing Decision (EU) 2025/105, listed in the requirements. Rows not yet there:

| Band | Limit | Consequence |
|---|---|---|
| 865 MHz to 868 MHz, four channels for data networks | 500 mW e.r.p. with automatic power control, 200 kHz. Duty cycle 10 % for access points, 2.5 % for the rest | Extra sub-GHz channels at full power. Whether a relay counts as an access point must be checked |
| 863 MHz to 868 MHz, wideband data (HaLow) | 25 mW e.r.p. Duty cycle 10 % for access points, 2.8 % for the rest | 13 dB less power than 869.4 MHz to 869.65 MHz |
| 1880 MHz to 1900 MHz, DECT | 250 mW, up to 26 dBm e.i.r.p. with an omnidirectional antenna [29] | No duty cycle in the sources read, no licence |

* **LoRa in Italy.** The national plan has two notes for the same bands. Note 110B allows free use for non-specific short-range devices. Note 110F requires a general authorisation for LPWAN systems [30]. A site of Italian LoRa users reads them in the same way and refers doubts to the ministry [31]. This stays open. It does not concern FSK or 2.4 GHz.
* **DECT NR+.** Two points to check. The CEPT licence exemption [29] and the Italian free use (note 143) [30] name DECT and not the newer NR+. The European standard EN 301 406-2 is cited with restrictions [32], so certification may need a notified body.
* **2.4 GHz.** Up to 10 dBm there is no access rule. The screening uses 10 mW for each MHz for wider signals. Up to 20 dBm is possible with frequency hopping, which could add 8 dB to 10 dB. This must be checked against EN 300 328.
* **Explosive gas.** IEC 60079-0 sets a threshold of 6 W radiated in mines (group I) and 2 W for the most dangerous gases (group IIC) [33]. All candidates radiate under 1 W, so the band does not decide this. The battery does: category M1 with a lithium cell needs its own study. A second-hand source, to be checked in the standard.

## Sources

All free to read. "Not stated" means that no reuse license was found, so only facts and our own words are used.

| # | Source | Date or version | License |
|---|---|---|---|
| 1 | European Cave Rescue Association, [Meshtastic report](https://caverescue.eu/wp-content/uploads/2026/03/ECRA-Communications-Meshtastic-1.00.pdf) | 1.00, 26 March 2026 | Not stated |
| 2 | Meier et al., [Measurement of 868 MHz LoRa radio propagation in a tunnel](https://irf.fhnw.ch/handle/11654/55552) | January 2026 | CC BY 4.0 |
| 3 | Theissen et al., [LoRa in potash mines](https://pmc.ncbi.nlm.nih.gov/articles/PMC12197270/), Sensors 25(12):3594 | June 2025 | CC BY 4.0 |
| 4 | [Adaptive lighting in a road tunnel](https://es-static.fbk.eu/people/murphy/Papers/ipsn2011.pdf), IPSN | 2011 | Not stated |
| 5 | Mottola et al., [Not all wireless sensor networks are created equal](https://es-static.fbk.eu/people/murphy/Papers/tosn10.pdf), ACM TOSN | 2010 | Not stated |
| 6 | Curtin University, [ZigBee in an underground nickel mine](https://espace.curtin.edu.au/bitstream/20.500.11937/60892/2/259086.pdf) | Tests of November 2014 | Not stated |
| 7 | Moridi, [PhD thesis, Curtin University](https://espace.curtin.edu.au/bitstream/20.500.11937/51695/1/Moridi%20M%202017.pdf) | June 2016 | Not stated |
| 8 | [ACHORD, Team CoSTAR](https://arxiv.org/pdf/2206.02245) | 2022 | Not checked |
| 9 | [Sybet BatNode](https://sybet.eu/batnode/) | 2026 | Vendor page |
| 10 | [Sybet SpellCom](https://sybet.eu/systems/spellcom/) | 2026 | Vendor page |
| 11 | European Cave Rescue Association, [Communications catalogue](https://caverescue.eu/wp-content/uploads/2026/03/ECRA-Communications-Catalogue-1.60.pdf) | 1.60, March 2026 | Not stated |
| 12 | [IWT mine rescue](https://iwtwireless.com/mining/mine-rescue) | 2026 | Vendor page |
| 13 | [Rajant DX2](https://rajant.com/wp-content/uploads/2021/08/Rajant_SpecSheet_DX2.pdf) | 2021 | Vendor datasheet |
| 14 | [Team CERBERUS, technical overview](https://arxiv.org/pdf/2207.04914) | 2022 | Not checked |
| 15 | [Meshmerize tunnel blueprint](https://meshmerize.net/wp-content/uploads/2024/04/2024-tunnel-blueprint-solution-design-3.pdf) | April 2024 | Vendor document |
| 16 | [Meshtastic radio settings](https://meshtastic.org/docs/overview/radio-settings) | 2026 | Not checked |
| 17 | [Meshtastic and MeshCore compared](https://d-central.tech/meshtastic-vs-meshcore/), a third party | 2026 | Not stated. Check the licenses in the repositories before reuse |
| 18 | [State of the Opener stack](https://codium.fr/en/news/opener-dect-nr-plus-stack-status/) | 3 November 2026 | Not stated |
| 19 | [BlueFlood](https://arxiv.org/pdf/2002.12906) | 2020 | Not checked |
| 20 | [Fibre spool, 10 km](https://www.getfpv.com/fiber-optic-canister-v2-10km.html) | 2026 | Vendor page |
| 21 | [SX1261/2 datasheet](https://files.waveshare.com/wiki/SX1262-XXXM-LoRaWAN-GNSS-HAT/DS_SX1261-2_V1.2.pdf), copy on a reseller's site | 1.2, June 2019 | Vendor datasheet |
| 22 | [CC1352P7 datasheet](https://www.ti.com/lit/gpn/cc1352p7) | SWRS251A | Vendor datasheet |
| 23 | [MM8108-MF15457 datasheet](https://docs.morsemicro.com/datasheets/mm8108-mf15457-data-sheet) | 2026 | Vendor datasheet |
| 24 | [nRF9151, DECT NR+](https://docs.nordicsemi.com/bundle/ps_nrf9151/page/dect.html) | 2026 | Vendor datasheet |
| 25 | [nRF9151, DECT NR+ current](https://docs.nordicsemi.com/r/bundle/ps_nrf9151/page/_tmp/alta.nrf9151/autodita/application.current/parameters.id_current_dect_nr.html) | 2026 | Vendor datasheet |
| 26 | [SX1280 datasheet](https://www.mouser.com/datasheet/2/761/DS_SX1280-1_V2.2-1511144.pdf) | 2.2 | Vendor datasheet |
| 27 | [LR20xx datasheet](https://lv.mouser.com/pdfDocs/63293790LR20xxDatasheet_V2_2.pdf) | 2.2, August 2026 | Vendor datasheet |
| 28 | Wolf et al., [Benchmark of SX1280 ranging](https://hal.archives-ouvertes.fr/hal-02350545/file/Wolf_2019_WPNC2019_Benchmark_SX1280_Cronen.pdf) | 2019 | Not stated |
| 29 | CEPT, [ERC Decision (98)22](https://docdb.cept.org/download/4449) | Amended 8 March 2024 | Not stated |
| 30 | Italy, [notes to the national frequency plan](https://www.mimit.gov.it/images/stories/digitale/05-Note.pdf), ministry site | Date not found in the text read | Public law |
| 31 | [LoRa Sardegna, rules](https://www.lorasardegna.it/risorse/normativa/) | 2026 | Not stated. Not legal advice |
| 32 | European Commission, [Implementing Decision (EU) 2025/893](https://eur-lex.europa.eu/eli/dec_impl/2025/893/oj) | 2025 | Public law |
| 33 | Control Global, [Intrinsic safety for wireless systems](https://www.controlglobal.com/articles/2019/how-to-ensure-intrinsic-safety-for-wireless-systems) | 2019 | Not stated |
| 34 | Januszkiewicz, [Human body shadowing at 2.4 GHz](https://pmc.ncbi.nlm.nih.gov/articles/PMC6211019/), Sensors | 2018 | CC BY 4.0 |
| 35 | Skyworks, [SKY66423-11 datasheet](https://datasheets.ibselectronics.com/SKY66423-11EK2-Skyworks-Solutions-datasheet-141892805.pdf), copy on a reseller's site. Amplifier for 860 MHz to 930 MHz: 27 dBm with 280 mA at 3.3 V (measured at 915 MHz), 5 mA when receiving | Read 2026-12-24 | Vendor datasheet |
| 36 | NevadaNano, [MPS flammable gas sensor datasheet](https://cdn.shopify.com/s/files/1/0019/5952/files/SM-DS-0003-22-MPS-Flammable-Gas-Sensor-Datasheet.pdf): 29 mW on average | SM-DS-0003-22 | Vendor datasheet |
| 37 | Nordic, [nRF52840 key features](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/keyfeatures_html5.html): 52 µA/MHz running, so 3.3 mA at 64 MHz | Read 2026-12-24 | Vendor datasheet |

Corner losses are from source [13] of the requirements sources, read again for this work.

Not available: the full datasheet tables of the LR2021 and nRF54L15, the national restrictions in appendix 3 of ERC Recommendation 70-03, and the text of IEC 60079-0, which has to be bought.
