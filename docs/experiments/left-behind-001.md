# Experiment: a warning for people left behind while collecting

* **Run:** `left-behind-001` (commit 00e6064), 2026-12-26
* **Plan:** [left-behind](../plans/left-behind.md)
* **Follows:** [collecting-radio-001](collecting-radio-001.md)
* **Kind of numbers:** simulated, LoRa at 2.4 GHz, 30 rock tunnels with 10 cm of roughness, one relay in eight, 245 legs for each row. A leg is the walk from one relay to the next. The rock model and the loss through a body have never been measured in a tunnel this narrow.

## Result

* **It helps a lot when somebody stops.** The time without a path falls from 8.7 % to 2.3 %, and the longest gap from 238 s to 73 s.
* **It helps little when somebody follows 100 m behind:** from 3.2 % to 2.7 %. The plan asked for half. The link is lost all at once, at a corner, so the warning comes with the loss or after it in most cases.
* **A team that stays together is almost never stopped** with 4 people: 0.6 s for each leg on average. With 10 people it is 6.2 s, over the 5 s of the plan.
* **15 dB is the value proposed** for the strong link. With 10 dB more people are lost, with 20 dB there are more false warnings and little gain.

So the warning is worth having, but it does not replace walking together.

## Numbers

*Lost:* legs in which the last person has no path for more than 10 s. *Held:* seconds in which the team stands still, average of all legs / 95th percentile.

| Case | Strong link | Lost | Time without a path | Longest gap | Legs with a warning | Held |
|---|---|---|---|---|---|---|
| Stops | No warning | 16.7 % | 8.7 % | 238 s | | |
| | 10 dB | 6.9 % | 2.8 % | 73 s | 42 % | 24 / 61 s |
| | **15 dB** | 5.7 % | 2.3 % | 73 s | 47 % | 28 / 62 s |
| | 20 dB | 4.9 % | 2.3 % | 73 s | 52 % | 31 / 62 s |
| Half speed | No warning | 3.3 % | 0.5 % | 44 s | | |
| | **15 dB** | 3.3 % | 0.8 % | 57 s | 13 % | 2 / 19 s |
| 100 m behind | No warning | 13.5 % | 3.2 % | 111 s | | |
| | 10 dB | 12.2 % | 2.7 % | 101 s | 16 % | 8 / 57 s |
| | **15 dB** | 10.6 % | 2.7 % | 101 s | 16 % | 10 / 77 s |
| | 20 dB | 10.2 % | 2.5 % | 72 s | 22 % | 11 / 88 s |
| Together, 4 people | No warning | 3.3 % | 0.5 % | 24 s | | |
| | **15 dB** | 3.3 % | 0.8 % | 41 s | 8 % | 0.6 / 4 s |
| Together, 10 people | No warning | 3.7 % | 1.3 % | 66 s | | |
| | **15 dB** | 3.7 % | 2.2 % | 77 s | 15 % | 6 / 54 s |

* **A cost.** When the team is together, the time without a path grows a little with the warning, because the team sometimes stops in a place with a poor link.
* **Before or after.** When somebody stops, the warning comes before the first loss in 21 % of the lost legs, with 17 s of notice in the median. For somebody 100 m behind it is 38 %, with 6 s.
* Without the warning, a person who stops loses the path for 289 s in the worst leg, all gaps together. With it, 73 s.

## Limits

* How people react is assumed: 5 s to stop, those behind close up, and those ahead go back after 3 rounds of silence.
* The run used the messages of 48 B and 99 B. With those of [hundred-relays-001](hundred-relays-001.md) a round is about 1/9 longer, and the reaction with it.
* Two earlier versions of the rule could stop the team for good, in a place with no link or around a corner. The [plan](../plans/left-behind.md) says how that was fixed.

## Repeat

```
python3 simulation/left_behind.py simulation/left_behind.json OUTPUT_DIR
```

It takes 19 minutes on 4 cores, shared with other runs for a part of the time.

| File | Size | SHA-256 |
|---|---|---|
| `data/left-behind-001/left_behind.json` | 1941895 B | `2912125adc24153dd095e6d5300e43352967bf3441dc021b832e1a6c036ee2ca` |
