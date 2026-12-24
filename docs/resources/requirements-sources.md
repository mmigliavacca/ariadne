# Sources for the requirements and the first calculations

All sources were consulted on 2026-12-24. They were read online through a tool that extracts and summarises the text, because the cloud environment could not download the original files. **Check the values in the original documents before using them for a hardware decision.** No copy is kept in this repository.

| # | Source | Version or date | License or access | Used for |
|---|---|---|---|---|
| 1 | Zhou, Plass, Jacksha, Waynert, [RF Propagation in Mines and Tunnels](https://stacks.cdc.gov/view/cdc/228212), IEEE Antennas and Propagation Magazine, DOI 10.1109/MAP.2015.2453881 | August 2015 | Free to read at CDC, reuse terms not checked | Tunnel sizes, measured attenuation |
| 2 | Branch, [Measurements and Models of 915 MHz LoRa Radio Propagation in an Underground Gold Mine](https://pmc.ncbi.nlm.nih.gov/articles/PMC9699343/), Sensors 22(22):8653 | 9 November 2022 | CC BY 4.0 | Tunnel sizes, measured range |
| 3 | Kallianiotis et al., [Evacuation in an Underground Space](https://mdpi.com/2412-3811/7/4/57), Infrastructures 7(4):57 | 14 April 2022 | CC BY | Walking speed, measured and cited |
| 4 | MSHA (US), [Program Policy Letter P14-V-01](https://www.msha.gov/p14-v-01), communication and tracking in underground coal mines | 27 March 2014 | Public web page, reuse terms not checked | Position, battery life, redundancy. Guidance for US coal mines, not binding here |
| 5 | NIST (US), [Technical Note 1937](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.1937.pdf), tests of firefighter radio alarms for NFPA 1982 | Not recorded | Free to read, reuse terms not checked | 30 s limit for a radio alarm, 30 s without movement |
| 6 | DGUV (Germany), [Regel 112-139](https://vorschriften.bgn-branchenwissen.de/daten/dguv/112_139/3.htm), personal emergency signal systems, table 5 | Not recorded | Free to read, reuse terms not checked | Maximum reaction times. The text does not say whether radio transmission is included |
| 7 | European Commission, [Implementing Decision (EU) 2025/105](https://eur-lex.europa.eu/eli/dec_impl/2025/105/oj), short-range devices, replaces the annex of Decision 2006/771/EC | 22 January 2025 | Public law | Band, power and duty cycle limits |
| 8 | CEPT, [ERC Recommendation 70-03](https://docdb.cept.org/download/4635) | February 2025 | Free to read, reuse terms not checked | Cross-check of [7] |
| 9 | Italy, [notes to the national frequency plan](https://www.aeranticorallo.it/wp-content/uploads/2022/09/PNRF_Note.pdf), notes 110B and 110F | Official Gazette 214, 13 September 2022 | Public law, copy on a third-party site | Italian conditions for 862 MHz to 870 MHz |
| 10 | European Union, [Directive 2014/34/EU, Annex I](https://legislation.gov.uk/eudr/2014/34/annex/I?view=plain) | 2014 | Public law, UK copy | Equipment categories for explosive atmospheres |
| 11 | Italy, [Presidential Decree 320 of 20 March 1956](https://www.normativasicurezzalavoro.it/d-p-r-20-marzo-1956-n-320-norme-per-la-prevenzione-degli-infortuni-e-ligiene-del-lavoro-in-sotterraneo/), articles 11, 71, 73 and 79 | 1956, later changes not checked | Public law, copy on a third-party site | Explosion-proof equipment, signalling to the outside |
| 12 | European Union, [Regulation (EU) 2016/679, Article 9](https://gdpr-info.eu/art-9/) | 2016 | Public law | Health data is a special category (Article 9(1)) |
| 13 | Jacksha, Zhou, [Measurement of RF propagation around corners in underground mines and tunnels](https://pmc.ncbi.nlm.nih.gov/articles/PMC5472338/), Transactions of SME 340(1) | 2016 | Free to read, no reuse license stated | Measured corner loss |
| 14 | Emslie, Lagace, Strong, [Theory of the Propagation of UHF Radio Waves in Coal Mine Tunnels](https://minesafety.wv.gov/PDFs/Additional%20Information%20Table/Theory.pdf), IEEE Transactions on Antennas and Propagation 23 | 1975 | Free to read, reuse terms not checked | Tunnel loss formulas, antenna loss (table IV) |
| 15 | European Commission, [Delegated Regulation (EU) 2026/339](https://eur-lex.europa.eu/eli/reg_del/2026/339/oj/eng) | 16 February 2026 | Public law | Replaces the cybersecurity rules of Regulation (EU) 2022/30, which apply from 1 August 2025 to 10 December 2027, with Regulation (EU) 2024/2847 |
| 16 | Molicel, [INR18650M35A datasheet](https://cdn.shopify.com/s/files/1/1820/0269/files/INR18650M35A-V3-80096.pdf), copy on a reseller's site | V3 | Free to read, reuse terms not checked | Example cell: 48 g maximum, 11.9 Wh minimum. Declared by the vendor |

## Measured values for the next phases

**Attenuation along straight tunnels [1].** Slope far from the transmitter, in dB per 100 m, for vertical / horizontal polarisation. Antennas were 1.22 m high on the centre line. The first 10 m to 50 m lose more than this. The authors warn that the 5800 MHz values may be inaccurate.

| Site | Width × height (m) | 455 MHz | 915 MHz | 2450 MHz | 5800 MHz |
|---|---|---|---|---|---|
| Concrete tunnel | 1.8 × 2.4 | 56.48 / 77.83 | 14.16 / 25.06 | 2.03 / 3.67 | 1.86 / 1.49 |
| Experimental coal mine | 2.2–4.0 × 1.8–2.3 | 67.32 / 35.22 | 22.61 / 12.1 | 7.42 / 7.81 | not available |
| Hard-rock mine | 3.0 × 2.4–2.7 | 50.7 / 55.7 | 28.45 / 26.8 | 6.44 / 5.21 | 3.56 / 2.18 |
| Eastern coal mine | 6.1 × 1.7–2.0 | 107.79 / 16.37 | 19.9 / 8.15 | 12.25 / 8.48 | 10.65 / 6.26 |
| Western coal mine | 6.1 × 2.1–2.7 | 51.49 / 12.16 | 11.62 / 6.86 | 6.91 / 5.04 | 4.42 / 4.34 |

In these straight tunnels, lower frequencies lose more per metre, the opposite of open space. After a 90° corner all frequencies fell close to the noise of the instrument, with a softer drop at 455 MHz and 915 MHz. The best band therefore depends on the tunnel's size and bends.

**LoRa at 915 MHz [2].** With 20 dBm in a tunnel about 5 m wide and 4 m high, the signal was received along the whole 240 m in line of sight. Around a junction 240 m from the transmitter, it was lost after about 60 m. The walls were covered with steel mesh and sprayed concrete, which may help propagation.

## Checked and not used

* Commission Implementing Decision (EU) 2026/2770 concerns harmonised standards for radio equipment. Its annex does not change the band limits in [7].
* The full text of NFPA 1982 (2018) has to be bought. The free preview does not include the radio alarm limits.
