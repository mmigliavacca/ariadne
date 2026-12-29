# Sources for sensors, lights, sounds and displays

All read on 2026-12-27, and 24 to 30 on 2026-12-29, through a tool that extracts the text of a page. **Check the values in the original documents before buying or designing.** No copy is kept in this repository. Reuse terms were not checked unless stated. Products are examples that show what is possible, not a choice.

## Parts

| # | Source | Used for | Kind |
|---|---|---|---|
| 1 | ST, [LIS2DW12](https://www.st.com/en/mems-and-sensors/lis2dw12.html) accelerometer | Under 1 µA in low power, -40 °C to 85 °C, detects movement, fall and orientation by itself | Declared |
| 2 | ST, [LSM6DSV16X](https://www.st.com/en/mems-and-sensors/lsm6dsv16x.html) accelerometer and gyroscope | 0.65 mA at full performance, counts steps by itself | Declared |
| 3 | Bosch, [BMP390](https://bosch-sensortec.com/products/environmental-sensors/pressure-sensors/bmp390) pressure sensor | ±3 Pa relative, about 25 cm of height, 3.2 µA at 1 Hz | Declared |
| 4 | Sharp, [LS027B7DH01A](https://ae.exshinetech.com/datasheets/19/LS027B7DH01A.pdf) memory display, copy on a reseller's site | 400 × 240, 58.8 mm × 35.3 mm, -20 °C to 70 °C, 50 µW still and 175 µW while changing, reflectance 17.5 % | Declared |
| 5 | Azumo, [the same display with a front light](https://www.azumotech.com/products/2-7-monochrome-display-13290-03/) | It exists as a module. The current of the light is not on the page | Declared |
| 6 | Waveshare, [2.7 inch e-paper](https://files.waveshare.com/upload/7/7b/2.7inch-e-paper-b-v2-specification.pdf), three-colour version | 0 °C to 40 °C, 17 s for each image | Declared. Black and white versions are faster, not checked |
| 7 | Cree, [CLV6A-FKB](https://www.mouser.com/datasheet/2/90/CLV6AFKB-474183.pdf) three-colour LED | At 20 mA 0.7 cd red, 1.6 cd green, 0.4 cd blue, IPX8 | Declared |
| 8 | PUI Audio, [LAI-3330-PR-WP](https://www.digikey.com.au/en/products/detail/pui-audio-inc/LAI-3330-PR-WP/26460930) sounder | 95 dB at 30 cm, 3 kHz, 12 V, 25 mA | Declared |
| 9 | Same Sky, [waterproof buzzers](https://www.sameskydevices.com/waterproof-buzzers) | IP68 sounders of 26 mm and 33 mm reach 95 dB at 30 cm | Declared |
| 10 | Murata, [PKLCS1212E4001-R1](https://www.digikey.com/en/products/detail/murata-electronics/PKLCS1212E4001-R1/1219314) buzzer | 84 dB at 10 cm with 1.5 V | Title of the seller's page |
| 11 | Dräger, [X-am 2800](https://www.draeger.com/en_uk/Products/X-am-2800) gas detector, and its [data sheet](https://www.gospodarkamorska.pl/files/company-files/326/Detektor_wielogazowy_X-am_2800.pdf) | Up to four gases, 220 g to 250 g, IP68, 12 h with Bluetooth, over 90 dB at 30 cm. The product page gives ATEX I M1, the data sheet only II 1G. Bluetooth towards other systems needs an optional licence | Declared |
| 12 | Polar, [H10](https://support.polar.com/e_manuals/h10-heart-rate-sensor/polar-h10-user-manual-english/technical-specifications.htm) heart rate strap | Standard Bluetooth heart rate service, 400 h, -10 °C to 50 °C | Declared |
| 13 | Semtech, [SX1280 datasheet](https://www.mouser.com/datasheet/2/761/DS_SX1280-1_V2.2-1511144.pdf), V2.2 | Resists a tone 60 dB stronger at 1 MHz and 81 dB at 10 MHz (SF12) | Declared. Not given for SF7 |
| 24 | DisplayModule, [2.4 inch AMOLED, 450 × 600](https://www.displaymodule.com/products/2-4-inch450x600-amoled-dmgxo0024s9na) | 36.7 mm × 49.1 mm, 800 cd/m², 72.2 mA with all points white, -20 °C to 80 °C, 5 % of loss after 290 h of full white at 800 cd/m² | Declared |
| 25 | Tailor Pixels, [TOH240XVT-01](https://tailorpixels.com/wp-content/uploads/2024/03/TOH240XVT-01.pdf), and [TOQ206XVT-01](https://tailorpixels.com/wp-content/uploads/2026/01/TOQ206XVT-01-2.06-inch-AMOLED-410x502-SPI%EF%BC%8CQSPI%EF%BC%8CMIPI.pdf) of 2.06 inch | The first has the same size, points and values as 24, and reflects 5.5 % at most. The second takes 239 mW at 600 cd/m² and 0.68 mW in standby, from +3.3 V and -3.3 V | Declared |
| 26 | Shearwater, [dive computers](https://shearwater.com/pages/compare-dive-computers) | Perdix 3: AMOLED of 2.4 inch, 450 × 600. 40 h with one alkaline AA cell | Declared, brightness not given |
| 27 | [MCOB128064T1V-YP](https://docs.rs-online.com/e7d9/A700000014077614.pdf), OLED of one colour, 128 × 64 | 100 cd/m², 135 mA at 3 V with half of the points on, -40 °C to 80 °C, 50 000 h to half brightness | Declared |
| 28 | Newhaven, [2.8 inch OLED, 256 × 64](https://www.mouser.com/datasheet/2/291/NHD_2_8_25664UCY2-243421.pdf) | 80 cd/m², 150 mA at 3 V with half of the points on, -40 °C to 85 °C, 40 000 h or more to half brightness | Declared |

## Standards and guidance

| # | Source | Used for | Read |
|---|---|---|---|
| 14 | [ISO 7731:2003](https://cdn.standards.iteh.ai/samples/33590/23420e332c4c49c781f090ab4d915518/ISO-7731-2003.pdf), sound signals of danger | At least 65 dB(A), and one of: 15 dB over the noise in dB(A), 10 dB over the masked threshold in an octave, 13 dB in a third of an octave. A visual signal too over 100 dB(A) | Free sample only |
| 15 | [IEC 60073:2002](https://webstore.iec.ch/publication/587), colours of indicators | Meaning of the colours: red danger, yellow abnormal, green safe, blue mandatory action. Two flashing speeds | Not read: from a [manufacturer's summary](https://viox.com/iec-60073-color-code-push-button-indicator/). To be bought before certification |
| 16 | NFPA 1982, [proposed amendment](https://docinfofiles.nfpa.org/files/AboutTheCodes/1982/1982_F2012_FAE-AAC_CC_Log1247tiaballot_10-16.pdf), and NIST, [Technical Note 1641](https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1641.pdf) | Firefighter alarms: 95 dB(A) at 3 m, 2 kHz to 4 kHz. Lying on the device takes away 10 dB to 19 dB | US documents, as a comparison |
| 17 | ISHN, [gas detectors in the breathing zone](https://www.ishn.com/articles/111776-wearing-portable-gas-detectors-place-detectors-in-the-breathing-zone) | Worn within about 15 cm to 23 cm of nose and mouth: collar or chest pocket. Light, vibration and sound | Trade magazine quoting OSHA |
| 30 | IEC 60079-35-2:2011, [caplights for mines](https://cdn.standards.iteh.ai/samples/18113/590b23b247be458caca89f096ebe70aa/IEC-60079-35-2-2011.pdf) | At least 1500 lx at 1 m at the end of the working time | Free sample only |

## Studies

| # | Source | Result | Conditions |
|---|---|---|---|
| 18 | Gielen et al., [Accuracy of Optical Heart Rate Measurements for 10 Commercial Wearables](https://pmc.ncbi.nlm.nih.gov/articles/PMC12912460/), JMIR Formative Research 2026;10:e85186, CC BY 4.0 | Median errors of 12 % to 24 % for the two watches read here. Several watches do worse with short walks and stops | Measured, 45 adults, 10 °C to 36 °C, against a chest strap |
| 19 | [Apple Watch Series 6 against a medical oximeter](https://pmc.ncbi.nlm.nih.gov/articles/PMC9554125) | Single oxygen readings differ by up to 6 % to 8 %. Movement not tested | Measured, 24 volunteers sitting still |
| 20 | Liu et al., [Automatic and Robust Breadcrumb System Deployment](https://www.cs.virginia.edu/~stankovic/psfiles/MobiSys_FF.pdf) for firefighters | Signal strength, averaged, is the best measure for when to drop a relay. Keeps **two** good links. The relay on the floor hears 5 dB to 10 dB less than the device on the waist. At corners relays were dropped too early | Measured in buildings, 2.4 GHz sensor nodes |
| 21 | NIST, [breadcrumb relays](https://www.nist.gov/node/403816), 2008 | The software tells the responder to put down the next relay before the signal is lost | Demonstrated at 900 MHz and 2.4 GHz, no figures on the page |
| 22 | [Flashing lights at tunnel exits](https://link.springer.com/article/10.1007/s10694-015-0462-5), Fire Technology | Green or white better than blue, 1 Hz and 4 Hz better than 0.25 Hz | Virtual reality, 96 people |
| 23 | NIOSH, [cap lamps and lasers in smoke](https://stacks.cdc.gov/view/cdc/228099) | Green reflective tags are the easiest to see, but only from about 2 m | Measured, white theatre smoke |
| 29 | Rempel et al., [Display Considerations for Improved Night Vision Performance](https://web.uvic.ca/~agrempel/night_display.pdf) | In the dark, light words on black were read in 2.71 s and black on light in 3.08 s. People preferred more than about 5 cd/m². Red did not slow reading | Measured, 5 people, 23 inch monitor, less than 0.1 lx |

## Not found

* The power of the driver of the AMOLED alone, and how long the panel lasts at low brightness.
* The current of the front light of the display, and a black and white e-paper of this size that works below 0 °C.
* Any study of lights that run along widely spaced points, as proposed for the evacuation.
* The Bluetooth format of a certified gas detector, free to use.
