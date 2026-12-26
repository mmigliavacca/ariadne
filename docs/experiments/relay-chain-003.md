# Experiment: clock errors in the scheduled relay chain

* **Run:** `relay-chain-006` (commit 37ccac5), 2026-12-24
* **Plan:** [relay-chain-simulation](../plans/relay-chain-simulation.md), section "Addition: clock errors"
* **Follows:** [relay-chain-002](relay-chain-002.md)
* **Kind of numbers:** simulated, in rock with 10 cm of roughness and one relay lost. The rock model has never been measured in a tunnel this narrow. It comes from PR 5, not merged when the run was made.

## Result

* **Ordinary ±20 ppm crystals are enough,** if every node sets its clock from the messages it hears.
* **The pause between two turns should be 2 ms, not 1 ms.** No messages overlapped among 36.6 million. It makes a round 5 % longer: 3.9 s instead of 3.7 s with 75 relays and 10 people.

## Numbers

2.4 GHz LoRa. The dual band gives almost the same results.

| Clocks | Pause | Overlaps per 100 000 messages, over the three scenarios | 10 people, 3 alarms: 99th percentile / maximum |
|---|---|---|---|
| Perfect | 1 ms | 0 | 6.0 s / 12.2 s |
| 40 ppm, 15 µs at each hop | 1 ms | 3.6 to 12 | 6.0 s / 12.2 s |
| 40 ppm, 15 µs at each hop | **2 ms** | **0** | 6.2 s / 12.8 s |
| 100 ppm, 50 µs (stress) | 1 ms | 284 to 765 | 12.2 s / 3 alarms of 8988 not delivered in 30 s |
| 100 ppm, 50 µs (stress) | 2 ms | 15 to 51 | 7.3 s / 14.6 s |

* **Expected clocks.** All alarms with a path arrive within 30 s with either pause, so PER-01 and PER-02 are met. With 1 ms the overlaps are above the limit of 1 in 100 000 set in the plan.
* **Links 10 dB worse.** With a pause of 2 ms the 99th percentile is 8.0 s, against 7.6 s with perfect clocks and 1 ms.
* **Stress.** With a pause of 2 ms this simulation still meets the requirements. **That was wrong:** the check in ns-3 also counts messages missed by listening at the wrong moment, and gives a 99th percentile of 17 s. Clocks up to 80 ppm are fine there too, see [relay-chain-004](relay-chain-004.md).
* **Listening.** A node must start listening 1.3 ms before the expected message, the largest offset seen with expected clocks and a pause of 2 ms. This costs battery, and is not in the energy estimate yet.
* **Lost relay.** Longer rounds bring the report from 14 s to at most 16 s, calculated as four rounds of 3.91 s.
* The maximum of 12 s also appears with perfect clocks. It differs from the 9.8 s of run 002 because four rounds come before the alarm here, and change the random draws.

## Limits

* The timestamp error of 15 µs is cited for LoRa in another paper, not measured by us. The 0.3 ms to switch from receiving to sending are assumed. Both must be measured on boards.
* Two parts of a cut network that join again, each with its own time, are not simulated.
* An overlap loses both messages everywhere. Real radios would do better. Messages missed by listening too late are not counted, which matters only for very bad clocks.
* Interference is not included.

## Data

| File | Size | SHA-256 |
|---|---|---|
| `data/relay-chain-006/clocks.json` | 6693795 B | `c46392fb22312515ad6b2c1955eb76e4971d1fee3c328161ea92d481224302cf` |
| `data/relay-chain-006/summary.txt` | 5681 B | `5c0a07237ec4a7438a8d8b9ccd879948eaa6f18047031f1c983794d3dbb2d364` |

Files are in the project's shared files.

## Reproduce

```
pip install -r simulation/requirements.txt
python3 simulation/run_chain.py simulation/relay_chain_clocks.json OUTPUT_DIR --steps clocks
```

About 10 minutes on 4 cores.
