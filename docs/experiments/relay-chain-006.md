# Experiment: airtime of each node at 869.5 MHz

* **Date:** 2026-12-24
* **Plan:** [airtime-limit](../plans/airtime-limit.md)
* **Run:** `relay-chain-015`, commit 9f7b0b0. Run `relay-chain-014` had a wrong pause and is not used.
* **Kind of numbers:** airtimes and shares are calculated, latencies are simulated. FSK 869.5 MHz at 50 kbit/s, alone or with LoRa 2.4 GHz. Rock with 10 cm of roughness, 30 tunnels, 291 696 alarms with a path for each rule.

## Result

* **The protocol as it was breaks the 10 % limit in short networks.** With rounds in a row, the busiest node transmits for up to 44 % of the time. Long networks are fine, because a round takes longer: with 75 relays and the team far away, the relay nearest to the entrance transmits for 1.1 % of the time.
* **A wait worked out from the map solves it.** No node goes over 8 %, in any network, and all alarms arrive within the limits of PER-01 and PER-02.
* **A fixed minimum of 3 s for each round is slower and not always enough.** With 75 relays, 10 people and 3 side branches at the first relay it reaches 8.6 %: legal, but over our own target.

## Busiest node, calculated

Everybody is after the same node, which is the worst case.

| Network | Busiest node | FSK alone: no wait | Both bands: no wait | 3 s | 8 % airtime: time between rounds |
|---|---|---|---|---|---|
| No relays, 4 people | Entrance | **43 %** | **30 %** | 2.7 % | 1.0 s |
| No relays, 10 people | Entrance | **44 %** | **31 %** | 6.2 % | 2.3 s |
| 1 relay, 10 people | Relay | **41 %** | **29 %** | 6.2 % | 2.3 s |
| 5 relays, 4 people | First relay | **28 %** | **20 %** | 3.3 % | 1.2 s |
| 5 relays, 10 people | First relay | **35 %** | **25 %** | 6.8 % | 2.6 s |
| 20 relays, 10 people | First relay | **19 %** | **14 %** | 6.8 % | 2.6 s |
| 75 relays, nobody near | First relay | 1.1 % | 0.8 % | 0.9 % / 0.8 % | No wait: 2.4 s / 3.4 s |
| 75 relays, 10 people | First relay | 7.4 % | 5.1 % | 6.8 % / 5.1 % | No wait: 2.8 s / 4.0 s |
| 75 relays, 10 people, 3 side branches | First relay | 9.0 % | 6.3 % | 8.6 % / 6.3 % | 3.2 s / No wait: 4.1 s |

Where two values are given, the first is for FSK alone and the second for both bands. Bold is over the legal limit of 10 %. With both bands the round is longer, because LoRa is the slower one, so the share at 869.5 MHz is lower.

The same holds for any relay with many people after it, not only for the first.

## Alarms, simulated

0 to 40 relays, 4 people, or 10 people with 3 alarms, with and without a lost relay, all together. Median / 99th percentile / maximum.

| Rule | Largest share | FSK alone: latency | Both bands: latency |
|---|---|---|---|
| No wait | 44 % | 0.5 / 2.5 / 4.3 s | 0.7 / 3.6 / 6.3 s |
| 3 s | 6.2 % | 1.8 / 4.0 / 9.1 s | 2.0 / 4.7 / 14.3 s |
| 8 % airtime | 8.0 % | 0.9 / 2.5 / 4.3 s | 1.1 / 3.6 / 6.3 s |

All the alarms with a path arrive within 30 s with every rule. With the 8 % rule the confirmation reaches the sender within 9.4 s at most, with 3 s within 20.3 s.

The wait costs nothing in the worst cases, because those are long networks, which don't wait. With 4 people and up to 20 relays, the 99th percentile stays at 2.1 s or less with the 8 % rule, close to the goal of 2 s, and between 3.0 s and 6.0 s with 3 s.

## Limits

* Perfect clocks, and no messages outside the turns.
* A longer time between rounds saves battery in short networks. The 3 s rule saves more. Not calculated here: a full charge must last with the longest network, which doesn't wait with either rule.
* The rule is a proposal, to be confirmed by the user.

## A further step, not simulated

A relay now sends after each person in turn. If people without anyone after them spoke one after the other, and the relay only once at the end, the first relay with 10 people would send 3 messages instead of 12. The wait would be shorter and long rounds too, by about 0.2 s with FSK and 0.3 s with LoRa. The relay would have fewer chances to hear and repeat.

## Repeating it

```
python3 simulation/run_chain.py simulation/relay_chain_airtime.json OUTPUT_DIR --steps airtime
```

It takes about 6 minutes on 4 cores. Raw data are in the shared files, `data/relay-chain-015/`: `airtime.json` (33244088 bytes, SHA-256 `ba282906221b2a77159f6b3ad5d3721cc25c3bce0cd5a9d6065a2e3f2432958d`).
