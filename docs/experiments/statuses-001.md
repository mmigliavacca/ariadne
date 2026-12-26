# Experiment: how often the statuses arrive with 10 people

* **Runs:** `statuses-001` and `hundred-relays-003` (commit bc6f52b), 2026-12-26
* **Plan:** [statuses](../plans/statuses.md)
* **Follows:** [hundred-relays-001](hundred-relays-001.md)
* **Kind of numbers:** simulated, LoRa at 2.4 GHz, 30 rock tunnels, up to 100 relays. The rock model has never been measured in a tunnel this narrow.

## Result

* **Asking again for the lost statuses makes things worse.** It was the first idea, and it is rejected.
* **Three shorter statuses in each message, in turn, work better.** With 100 relays and 10 people a status comes every 24 s at most instead of 29 s. Intervals longer than the 30 s of PER-05 are 0.08 % of all, and 0.72 % in the worst tunnel.
* **The price is small.** The message back grows from 112 B to 120 B, and 99 % of alarms arrive within 9.2 s instead of 8.8 s, against 10 s of PER-01.
* **With links 10 dB weaker the limit of alarms is broken,** as before: 11.6 s instead of 11.1 s.
* **PER-06 is not solved.** The share of statuses that arrive in their round depends on the links, and does not change. It stays under 99 % in some tunnels.

## Statuses

Share of time with a status older than 30 s / 99th percentile of the interval between two.

| Option | Longest round, 10 people | 10 cm, relay lost | The same, links 10 dB worse | 15 cm, relay lost |
|---|---|---|---|---|
| 2 of 32 B, in turn (before) | 5.73 s | 0.26 % / 28.7 s | 2.36 % / 46.6 s | 0.88 % / 28.7 s |
| 2 of 32 B, named by the entrance | 5.73 s | 3.64 % / 45.9 s | 7.94 % / 63.1 s | 5.57 % / 51.6 s |
| **3 of 24 B, in turn (chosen)** | 5.92 s | **0.19 % / 23.7 s** | **1.38 % / 33.2 s** | **0.72 % / 23.7 s** |
| 3 of 24 B, 2 in turn and 1 named | 6.02 s | 0.21 % / 30.1 s | 1.38 % / 30.1 s | 0.80 % / 30.1 s |
| 3 of 24 B, 1 in turn and 2 named | 6.02 s | 1.05 % / 30.1 s | 2.88 % / 41.9 s | 2.01 % / 36.1 s |
| 3 of 24 B, named | 6.02 s | 1.58 % / 30.1 s | 4.42 % / 40.9 s | 2.43 % / 36.1 s |
| 4 of 24 B, 3 in turn and 1 named | 6.59 s | 0.20 % / 19.8 s | 1.20 % / 27.4 s | 0.70 % / 26.1 s |

With 4 people nothing changes: 0.13 % before and after.

**Why asking again does not help.** Beyond a lost relay the names arrive a round late, so the places are given to the wrong people. And losses come in groups: who has just lost a status is likely to lose the next one too.

**Why not four.** It is a little better with weak links, but each round is 11 % longer and so is every alarm.

## Alarms

Clocks of ±40 ppm between two nodes, 15 µs of timestamp error.

| Scenario | Median / 99 % / slowest | Within 30 s | Longest round |
|---|---|---|---|
| 10 cm, 4 people, 1 alarm, relay lost | 4.0 / 8.4 / 10.3 s | 100 % | 5.5 s |
| 10 cm, 10 people, 3 alarms, relay lost | 4.4 / 9.2 / 15.2 s | 100 % | 5.9 s |
| 10 cm, 10 people, 3 alarms, links 10 dB worse | 4.5 / 11.6 / 39.2 s | 99.98 % | 5.9 s |
| 15 cm, 10 people, 3 alarms, relay lost | 5.9 / 9.6 s / 6 alarms of 8994 never arrived | 99.93 % | 5.9 s |

No messages overlapped among 24 million.

## What was not run again

The placement, the measured time to the entrance and the battery life were computed with 112 B. The round is 3 % longer now, so the times shown to the people should grow by about as much. Battery life changes by less than 2 h.

## Data

`data/statuses-001/` and `data/hundred-relays-003/` in the project's shared files.

| File | Size, B | SHA-256 |
|---|---|---|
| `statuses-001/log.txt` | 4462 | `8425dcf76ec9b0fc34ca0d442cb79fe46d2bc9107bdda6bc7acf9a45ee11cea3` |
| `statuses-001/statuses.json` | 21416507 | `e9ede3e600656bd60d96453e9dbd19d7a1ba7a2405b93844cc98362ddbb976e6` |
| `hundred-relays-003/clocks.json` | 1074429 | `918bfc1828617451f9d4cf865e9876e3caffe4fdaa0dacbe588c358c363356b1` |
| `hundred-relays-003/log.txt` | 1082 | `33aa39b0f43a50590878283272df23985bb5a4ac7ce7fe1b55be05d770cacbbc` |
