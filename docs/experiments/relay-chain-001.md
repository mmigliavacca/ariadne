# Experiment: the scheduled relay chain with radio losses

* **Runs:** `relay-chain-001` (commit d4aef32, first rule, kept as a failed attempt), `relay-chain-002` (commit c51b774), `relay-chain-003` (commit 9d2e9aa, every relay working)
* **Date:** 2026-12-24
* **Plan:** [relay-chain-simulation](../plans/relay-chain-simulation.md)
* **Kind of numbers:** simulated. The rock model has a typical error of a factor of 1.7 at 915 MHz and 1.3 at 2450 MHz, and no measurement exists for a rock tunnel this small.

**The results rest on work that was not merged when they were made:** PR 4 (simulator) and PR 5 (rock model, corrected corner losses).

## Result

**The chain is confirmed as the base of the protocol.** With one relay lost, every alarm that had a path arrived within 30 s: 89 482 alarms over 5 radios, 4 scenarios and 30 tunnels each. With 10 people and 3 alarms at once it meets the 10 s of PER-01 with every radio, and flooding misses it with three radios out of five. With 4 people flooding is two to three times faster.

**A lost relay is always found.** With three silent rounds it is reported within 14 s with 75 relays. The target for false reports is not met: 0.5 to 1.4 per 8 h instead of 0.1.

## Alarms

Rock with 10 cm of roughness, one relay lost, up to 75 relays, 30 tunnels. Time from the alarm to the entrance, 99th percentile / maximum:

| Radio | 4 people, chain | 4 people, flooding | 10 people and 3 alarms, chain | 10 people and 3 alarms, flooding |
|---|---|---|---|---|
| A, FSK 869.5 MHz + LoRa 2.4 GHz | 5.4 s / 10.8 s | 1.9 s / 4.1 s | 5.9 s / 9.4 s | **14.4 s / not delivered** |
| B, FSK 869.5 MHz | 3.7 s / 5.7 s | 1.3 s / 2.5 s | 4.1 s / 6.3 s | **11.3 s / 24.9 s** |
| C, DECT NR+ 1.9 GHz | 2.3 s / 3.8 s | 1.2 s / 1.2 s | 2.5 s / 3.5 s | 9.1 s / 19.1 s |
| D, LoRa 2.4 GHz | 5.4 s / 8.5 s | 1.9 s / 4.5 s | 6.0 s / 9.8 s | **14.5 s / not delivered** |
| D, 802.15.4 2.4 GHz | 0.9 s / 1.5 s | 0.3 s / 1.5 s | 1.0 s / 1.6 s | 2.6 s / 5.2 s |

* **Links 10 dB worse after placement:** all alarms with a path arrive. The 99th percentile is 7.7 s with D LoRa and 6.6 s with A, the maximum 11.9 s. Up to 5.5 % of the alarms have no path at all.
* **Concrete:** 2.5 s at the 99th percentile with D LoRa, with 27 relays in the median tunnel.
* **Goal of 2 s in PER-01:** only 802.15.4 meets it in rock. The chain with LoRa does not.
* **Receipt to the sender (PER-04):** within 17.5 s in every trial, against the 30 s allowed.
* **Status:** one status from each of the 4 people reaches the entrance in 99.4 % to 99.6 % of the rounds with every relay working, and 99.0 % to 99.2 % with one lost. A round lasts 3.4 s with LoRa, so it can be repeated within the 30 s of PER-05.
* Alarms without a path are left out, as defined in [metrics](../metrics.md): 518 of 90 000, of which 418 with links 10 dB worse.

The radios differ in how far they reach with 75 relays, see [rock-model-001](rock-model-001.md). B and 802.15.4 are fast but stop earlier, so this table does not choose the radio.

## The first rule lost alarms

Run 001 lost up to 0.9 % of the alarms with 10 people, and 16 % in the worst tunnel. When a relay is lost and several people stand between two others, the only path can go through a person whose turn comes later than that of the next node. News from the entrance then arrives one round old, and the node beyond stayed silent for good. A node may now send with news of the last three rounds instead of two. The logic test shows that two nodes still never send together while the map changes, and that a fourth round would break it.

## Relays not online

False reports per 8 h while the team stands at the far end, and time from a real loss to the report at the entrance (99th percentile), with 4 people:

| Silent rounds | False, A | False, D LoRa | False with links 10 dB worse, A / D LoRa | Real loss reported |
|---|---|---|---|---|
| 1 | 18 | 8.5 | 235 / 220 | 6.9 s |
| 2 | 3.3 | 1.5 | 67 / 57 | 10.3 s |
| **3** | **1.4** | **0.5** | 41 / 34 | **13.7 s** |
| 6 | 0.4 | 0.1 | 18 / 13 | 24.0 s |

* **Where they come from.** With normal links, 28 of 30 tunnels (A) and 29 of 30 (D LoRa) had no false report at three rounds. In the others the silent relays are the last one or two, with the whole team standing between them and the rest. They work, but they are connected only through the people.
* The false reports with links 10 dB worse were not traced one by one.
* Two consecutive relays lost are both reported, in every trial, within the same time.
* Each line covers 30 missions of 8 h, in only 30 tunnels, so rates below about 0.1 can't be told from zero.

**Proposed rule:** three silent rounds. If the relay is one of the last two and people stand before it, say "check the last relay" instead of "offline". Tested later in [relay-chain-002](relay-chain-002.md), which meets the target with a more precise rule.

## Differences and limits

* The chain and flooding use the same tunnels, relays, losses, bodies and alarms. Rounds last longer than floods, and short-term fading is drawn at every turn for links with people.
* **Bends of less than 90° are not included.** Measurements show that a 45° bend can cost up to 20 dB. The scenario with links 10 dB worse covers only part of that.
* Junctions were checked only as logic, not with radio losses.
* Clock errors, interference and people walking past relays far from the team are not included.
* The team stands still in each trial.

## Data

| File | Size | SHA-256 |
|---|---|---|
| `data/relay-chain-001/alarms.json` | 8014139 B | `0b24f15f4df01fc927b27623fb7d94472ab2e008b1f1dd79a9c307cd49b8283b` |
| `data/relay-chain-002/alarms.json` | 8017726 B | `68d5a52235a5322b7c4ebb8b41154228d1a91ac3dc74b33f7ef49a38b288ac7e` |
| `data/relay-chain-002/presence.json` | 806173 B | `9f196f6fc6bf1333114d0c3aa7d1e87ac1d38f1a321b94201e95a5c4f1f1ef60` |
| `data/relay-chain-003/presence.json` | 33698 B | `52a49c522049d1b3bd27bd43c7a2d6eb1d0d33dec57a0501b32109d58b987244` |

Files are in the project's shared files. The run 003 summary was printed again with `--read` after a fix to the summary; its data was not changed.

## Reproduce

```
pip install -r simulation/requirements.txt
python3 simulation/run_chain.py simulation/relay_chain.json OUTPUT_DIR
python3 simulation/run_chain.py simulation/relay_chain_healthy.json OUTPUT_DIR --steps presence
```

About 13 and 7 minutes on 4 cores. Run 001 needs commit d4aef32.
