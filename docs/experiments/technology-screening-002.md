# technology-screening-002: the 868.0 MHz to 868.6 MHz band

> **Correction, 2026-12-24.** The corner losses used here (40 dB at 915 MHz, 56 dB at 2450 MHz, and 33 dB in the milder corner) were read from the wrong columns of source [13]: they were measured at 5.8 GHz. With vertical antennas the source gives 47 dB, 40 dB and 30 dB at 915 MHz, and 28 dB, 47 dB and 27 dB at 2450 MHz, in three sites. The comparison at corners is therefore wrong, and it was too favourable to 869.5 MHz. The other results don't use these values. See [rock-model-001](rock-model-001.md#corners).

**Result.** With 25 mW, this band reaches 40 m to 50 m less than 869.5 MHz with 500 mW. Its 1 % duty cycle also excludes LoRa SF7, even with 4 people, unless status messages are combined or the radio listens before transmitting. FSK fits with 4 people.

Same method, assumptions and limits as [technology-screening-001](technology-screening-001.md), with two settings added. All earlier values are unchanged.

| Run | Value |
|---|---|
| Date | 2026-12-24 |
| Commit | 3d14ffa |
| Command | `python3 analysis/link_budget.py analysis/technology_screening.json` |
| Tools | Python 3.13.18, no other packages |
| Seeds | None, the calculation has no random part |
| Raw output | Shared files, `data/technology-screening-002/output.txt`, 10622 B, SHA-256 `b315bf3c928a3d0c667bc0d7315c2dd44fcad0f4ec58e6bbcb7025cb9dc1fecb` |
| Type of result | Calculated |

Distances in m, fade margin of 10 dB, for smooth concrete / rough rock / slope measured in a hard-rock mine:

| Technology | Straight, one person | Severe corner and one person | Relay duty cycle, 4 / 10 people | Limit |
|---|---|---|---|---|
| LoRa SF7, 868.3 MHz, 25 mW | 283 / 218 / 212 | 132 / 102 / 85 | 2.0 % / 4.9 % | 1 % |
| LoRa SF7, 869.5 MHz, 500 mW | 334 / 258 / 255 | 182 / 141 / 127 | 2.0 % / 4.9 % | 10 % |
| FSK, 868.3 MHz, 25 mW | 240 / 186 / 176 | 89 / 69 / 49 | 0.4 % / 1.0 % | 1 % |
| FSK, 869.5 MHz, 500 mW | 291 / 225 / 219 | 140 / 108 / 91 | 0.4 % / 1.0 % | 10 % |

* RAD-03 keeps 20 % of the limit for alarms, so 0.8 % is left for status. FSK with 10 people does not fit without combining messages.
* The advantage of this band is simpler hardware: no power amplifier.
* The open question on LPWAN systems in Italy concerns this band too.
