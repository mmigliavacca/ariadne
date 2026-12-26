# Experiment: the scheduled relay chain with its final messages

* **Runs:** `relay-chain-016` (commit aa9c725), `relay-chain-017` (commit 65d7b92) and `relay-chain-018` (commit d3dd3db), 2026-12-24
* **Plan:** [final-messages](../plans/final-messages.md)
* **Follows:** [relay-chain-006](relay-chain-006.md)
* **Kind of numbers:** simulated, in rock with 10 cm of roughness, 30 tunnels, up to 75 relays. The rock model has never been measured in a tunnel this narrow.

## Result

* **Alarms meet the requirements.** With 10 people, 3 alarms and one relay lost, 99 % arrive within 6.4 s with LoRa and 4.5 s with FSK. All those with a path arrive within 13.1 s.
* **Statuses meet PER-06 on average, not in the worst tunnels.** This is new: earlier runs did not look at it.
* **The airtime results hold.** The 8 % rule keeps every node at 8 % or less, and the slowest alarms do not change.
* **ns-3 and OMNeT++ agree** with `chain.py`, within the limits set in the plans.

## Alarms

Clocks of ±40 ppm between two nodes, 15 µs of timestamp error, a pause of 2 ms, one relay lost. Median / 99th percentile / maximum.

| Scenario | Both bands | FSK 869.5 MHz | LoRa 2.4 GHz |
|---|---|---|---|
| 4 people, 1 alarm | 3.2 / 5.7 / 8.6 s | 2.8 / 4.1 / 6.3 s | 3.3 / 5.7 / 8.6 s |
| 10 people, 3 alarms | 3.5 / 6.3 / 10.1 s | 2.9 / 4.5 / 6.9 s | 3.6 / 6.4 / 13.0 s |
| 10 people, 3 alarms, links 10 dB worse | 3.6 / 8.8 / 13.5 s | 3.0 / 6.6 s / 99.86 % in 30 s | 3.6 / 8.9 s / 99.99 % in 30 s |
| Longest round, 10 people | 4.0 s | 2.8 s | 4.0 s |

* No messages overlapped among 61 million.
* With links 10 dB worse than when the relays were placed, FSK delivers 99.86 % within 30 s, under the 99.9 % of PER-02.
* The three radios do not reach equally far, and 75 relays are the most in every case. This table does not choose the radio.

## Statuses

Share of the statuses that reach the entrance in the round they are due. Average of all tunnels / worst tunnel / tunnels under 99 %, out of 30.

| Scenario | Both bands | FSK 869.5 MHz | LoRa 2.4 GHz |
|---|---|---|---|
| 4 people, one relay lost | 99.0 % / 90.0 % / 7 | 99.5 % / 96.4 % / 7 | 99.2 % / 90.0 % / 6 |
| 10 people | 99.7 % / 96.8 % / 4 | 99.8 % / 98.0 % / 3 | 99.6 % / 96.8 % / 5 |
| 10 people, one relay lost | 99.2 % / 96.8 % / 7 | 99.6 % / 97.8 % / 6 | 99.1 % / 96.6 % / 8 |
| 10 people, links 10 dB worse | 95.9 % / 74.1 % / 13 | 97.9 % / 77.3 % / 11 | 95.8 % / 72.6 % / 18 |

* The simulation follows the presence bit of each person. The status travels in the same messages, so it arrives in the same cases. During an alarm it can lose its place to the person in alarm, which is not counted here.
* The 90.0 % comes from one tunnel where 75 relays are not enough: in the alarm runs, 6 % of the people there have no path. Without it the lowest is 98.4 % with LoRa and 4 people, and 97.4 % with 10. In most of the other low tunnels everybody has a path, so these are real losses.
* With 4 people a lost status comes again after 7 s with LoRa, so PER-05 still holds. With 10 people it comes after 20 s, and 40 s pass between two.
* PER-07, contact lost, uses presence, which is refreshed in every round.

## Airtime

The busiest node transmits for 44 % of the time at most without a wait, and 8.0 % with the 8 % rule. For all the simulated networks of 0 to 40 relays, the highest 99th percentile and maximum of the alarm latency:

| Rule | FSK alone | Both bands |
|---|---|---|
| No wait | 2.7 / 4.2 s | 3.9 / 6.3 s |
| 3 s | 4.2 / 8.3 s | 6.0 / 13.0 s |
| 8 % airtime | 2.7 / 4.2 s | 3.9 / 6.3 s |

## Check in ns-3 and OMNeT++

LoRa 2.4 GHz, 30 tunnels, 20 trials each, 48 B and 99 B, one relay lost.

| Check | `chain.py` | ns-3 | OMNeT++ |
|---|---|---|---|
| No fading, perfect clocks: alarms in the same turn | 2400 of 2400, after the fix below | 2400 of 2400, run 018 | 2400 of 2400 with ns-3, run 017 |
| 10 people, 3 alarms: median / 99 % / maximum | 3.61 / 6.37 / 10.10 s | 3.59 / 6.43 / 10.10 s | 3.60 / 6.47 / 10.10 s |
| 4 people: median / 99 % / maximum | 3.21 / 5.74 / 8.32 s | 3.21 / 5.80 / 8.56 s | 3.21 / 5.67 / 8.30 s |
| Reports about working relays, links 10 dB worse | 47 | 48 | 47 |

All the alarms arrive within 30 s in each. No messages overlapped.

**An error found by this check.** In run 017 only 1930 alarms out of 2400 arrived in the same turn as in `chain.py`, while ns-3 and OMNeT++ agreed on all. With the final messages the length of a round depends on the map of each trial, and `chain.py` gave all the trials of a tunnel the longest one. Fixed in commit d3dd3db: the exact check, repeated with ns-3 in run 018, gives 2400 of 2400. In runs 016 and 017 some rounds of `chain.py` are therefore too long, by one or two times 11 ms in the trials checked. The alarm times above are slightly high, by hundredths of a second, and were not simulated again.

## Limits

* One tunnel without junctions. The new rules for a part cut off, a new relay and people who change relay are checked only in logic, by `simulation/test_node.py`.
* Bends of less than 90° and interference are not included.

## Repeating it

```
python3 simulation/run_chain.py simulation/relay_chain_final.json OUTPUT_DIR --steps clocks,presence,airtime
python3 simulation/check_network.py simulation/relay_chain_final_check.json OUTPUT_DIR --ns3 NS3_DIR --omnetpp BUILD_DIR
```

They take 27 and 37 minutes on 4 cores. Run 018 uses `relay_chain_final_exact.json` with ns-3 only, and takes 2 minutes. Raw data are in the shared files:

| File | Size | SHA-256 |
|---|---|---|
| `data/relay-chain-016/airtime.json` | 49698368 B | `36298d8bbef1886d4c47ff4517175945946f8898a674509ad707ed4ce862d1d3` |
| `data/relay-chain-016/clocks.json` | 2349122 B | `f8b18a4ea4c01f2dbb5d214e3757edb5fbf5278d94ca73786c1c4d919e0e70ce` |
| `data/relay-chain-016/presence.json` | 1523634 B | `5ab9b1c4933e2443f9c22f69a0152babf81f5ea4d502b8e55b60a991c0cab531` |
| `data/relay-chain-016/summary.txt` | 43590 B | `ae166c339edb8d72b9bf6fca45c8cb53ece3112e84d738aa52203b149a59f712` |
| `data/relay-chain-017/log.txt` | 5496 B | `ffe9f0db18dbeedc9d11bd6bf0f8fcbbe06e51c9e9997e7fb876d2b4379400f1` |
| `data/relay-chain-017/network_check.json` | 402101 B | `688135cd8ff8eeb6fffd7dc60fd836c388b1e42abfc741793bea23edb1601ee2` |
| `data/relay-chain-018/log.txt` | 1495 B | `64286a300e90eed04e54233548bf1590d7aa365b858e59af370a7c2edb0b0d52` |
| `data/relay-chain-018/network_check.json` | 150490 B | `cb070d6f68729cd3a29d984c59180a0af0f76d831c4cb0af88b92643a0442180` |
