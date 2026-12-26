# Experiment: how old the news of a node may be

* **Plan:** [news-age](../plans/news-age.md)
* **Runs:** `news-age-001` to `news-age-005`, 2026-12-26, see [the list](#runs)
* **Command:** `python3 simulation/news_age.py simulation/news_age.json OUT`
* **Kind of result:** simulated, standing in 30 rock tunnels and walking in the same tunnels. Nothing here was measured

## Result

* **With news good for 3 rounds, a person with a path can stay silent for good, alarm included.** In rock of 15 cm of roughness 3 alarms of 6000 never arrived, and 13 people were silent for at least half of the time.
* **News good for 4 rounds solves it.** All the 34 020 alarms with a path arrive within 30 s, in all seven cases.
* **5 or 6 rounds are too many.** They bring nothing more, and changes of the map take so long that alarms of a walking team go over the 10 s of PER-01.
* **The cost of 4 rounds** is one more round for each change of the map (6 s with 100 relays), and for a part cut off to start on its own.

## Why it happens

The news goes from the entrance to the far end in one round, because every node speaks after the one before it. When the only link passes through somebody whose turn comes later, the news waits for the next round. Bodies that block the last relays cause this: the people behind them hear the entrance only through teammates, one after the other. Each step against the order of the turns makes the news one round older. With a limit of 3 rounds only two such steps are allowed, with 4 rounds three.

The limit can't be removed. A change of the map is announced for one round less than the limit, so that a node that heard no announcement is already silent when the change applies. Otherwise it would speak in the turn of somebody else.

## Standing still

Every person presses the alarm in the round in which the relays stop. 20 trials in each tunnel.

| Case | Alarms with a path | Never arrived: 3 / **4** / 5 / 6 rounds | 99 % of the alarms: 3 / **4** rounds | Longest: 3 / **4** rounds |
|---|---|---|---|---|
| 10 people, no relay lost | 6000 | 0 / **0** / 0 / 0 | 9.1 / **9.1 s** | 18.0 / **15.0 s** |
| 4 people, a relay lost | 2400 | 0 / **0** / 0 / 0 | 8.4 / **8.4 s** | 14.1 / **14.1 s** |
| 10 people, a relay lost | 5985 | 0 / **0** / 0 / 0 | 9.1 / **9.1 s** | 20.2 / **13.5 s** |
| The same, links 10 dB worse | 5685 | 0 / **0** / 0 / 0 | 10.5 / **10.4 s** | 18.6 / **18.6 s** |
| The same, 15 cm of roughness | 6000 | 3 / **0** / 0 / 0 | 9.5 / **9.5 s** | never / **14.5 s** |
| The same, two relays in a row lost | 1965 | 0 / **0** / 0 / 0 | 10.0 / **10.0 s** | 15.5 / **15.5 s** |
| The same, clocks of 80 ppm | 5985 | 0 / **0** / 0 / 0 | 9.1 / **9.1 s** | 20.2 / **20.2 s** |

**Clocks.** A node that speaks with older news has a clock set longer ago. In the first six cases, with ordinary crystals, 1 message of 17 million overlapped another with 4 rounds, and none with 3. With 80 ppm, beyond ordinary crystals, 42 of 2.8 million against 29.

## Walking

99 % of the alarms at the far end of the route.

| Case | 3 rounds | **4 rounds** | 5 rounds | 6 rounds |
|---|---|---|---|---|
| Placing, 10 people | 8.9 s | **9.0 s** | 9.4 s | 10.8 s |
| Placing, 4 people | 8.3 s | **9.1 s** | 10.3 s | 11.4 s |
| A relay lost | 8.9 s | **9.0 s** | 9.5 s | 11.2 s |
| The last relay lost | 9.2 s | **9.4 s** | 11.4 s | 12.3 s |
| Links 10 dB worse | 9.2 s | **9.9 s** | 10.4 s | 11.3 s |
| Walking in along relays | 9.0 s | **9.2 s** | 9.4 s | 9.7 s |
| Walking out | 9.0 s | **9.0 s** | 8.9 s | 8.9 s |
| Walking out, a relay lost | 8.9 s | **8.9 s** | 8.9 s | 8.9 s |

With 4 rounds every alarm of a walking team arrives within 30 s, the longest in 21.6 s. In the moments when the map is behind for the person who presses, 99 % arrive within 8.4 to 10.2 s, against 8.0 to 9.5 s with 3 rounds. In three cases this is just over 10 s. These moments are up to 10 % of the time, and all alarms together stay at 8.1 s or less.

## Collecting

The wait for the signal *collect me* does not get longer, because a relay acts on an announcement without waiting for the change to apply. With 61 to 75 relays and 10 % of the messages lost, 99 % of the signals come within 10.0 s with 4 people and 10.8 s with 10 (10.0 s and 12.7 s before). The relay taken stays on for longer: 17.2 s and 19.8 s instead of 14.9 s and 16.8 s.

## In ns-3

With the new value, 10 people, 3 alarms and a relay lost, up to 100 relays:

* Without fading, all 1798 alarms arrive in the same turn in ns-3 and in our simulator.
* With fading, every alarm with a path arrives within 30 s in both, also with links 10 dB worse (1729) and with 15 cm of roughness (1797). With news good for 3 rounds each simulator had one or two that did not ([hundred-relays-ns3-001](hundred-relays-ns3-001.md)).

Run 003 differs in 2 alarms of 1798. ns-3 still took the people in the order in which they were added to the map, and not by number. Run 005 repeats it with the order corrected. The program for OMNeT++ has the new value too, but was not built or run again ([decision 0010](../decisions/0010-one-network-simulator.md)).

## A part cut off

The logic checks of `test_turns.py` and `test_node.py` pass with the new value: 100 random networks cut and repaired, with one temporary head for each part. The part now starts on its own after 5 rounds instead of 4: 30 s instead of 24 s with 100 relays. Until then an alarm raised there does not reach the teammates in the same part.

## Limits

* Somebody four steps against the order of the turns would still be silent. None was found in 34 020 cases.
* Alarms are one bit for each person in this model, as in the messages. The status of somebody in alarm has less room when many press together.
* How much a body blocks the signal is an assumption (7.5 dB for each person). It decides how often this happens.

## Runs

| Run | Commit | What |
|---|---|---|
| `news-age-001` | 81598d7 | Standing still, 3 to 6 rounds |
| `news-age-002` | 81598d7 | Walking, 3 to 6 rounds |
| `news-age-003` | bcff6c1 | ns-3 with 4 rounds, with people in another order |
| `news-age-004` | bcff6c1 | Collecting with 4 rounds |
| `news-age-005` | 110c0f8 | ns-3 with 4 rounds |

## Data

| File | Size, B | SHA-256 |
|---|---|---|
| `data/news-age-001/log.txt` | 4127 | `6bed88e5e2c8ac87bce377c47f8647184a20269648e06936f09844f1ed41c833` |
| `data/news-age-001/news_age.json` | 7111433 | `fba67ef4337bcbe588cb1aba19c4667e3f8fb878cef7b21960776d88dde60122` |
| `data/news-age-002/moving_team.json` | 68656812 | `3da55d6f7ca184389ab38989735fa9d5d4e44cbea3824b067157132acb4bf322` |
| `data/news-age-002/summary.txt` | 6510 | `36b683753d0aec4a940368b6df4e59e98eea204da30da9f6c6712a1c4cd4f912` |
| `data/news-age-003/log.txt` | 2774 | `02a2b4851175320e74ce3eb578a163960e354dc57dba329e44a97b61f0ad5d53` |
| `data/news-age-003/network_check.json` | 367484 | `da5d00f2643ae232ca27a1ab74d3762c593d28b63325a55eb847229d4249c02f` |
| `data/news-age-004/collecting.json` | 997984 | `80e2ed89a1e1586afefda58bf9875fb89d338505a9052d8a501d872c4884e926` |
| `data/news-age-004/log.txt` | 1963 | `acd0a25a7fb097483ee3aa1ca95fd4e805467fec7f6fc669fbe22e14f3b69beb` |
| `data/news-age-005/log.txt` | 2775 | `c7e6a272173a42e0a0c442646696712243b086e5817cdec2fd2d02fa53067a1b` |
| `data/news-age-005/network_check.json` | 367450 | `f56ea30767764ac0e4fba6e1de15ab1e5e483653c0928cb1cdcd3e40ef84eae8` |

Files are in the project's shared files.
