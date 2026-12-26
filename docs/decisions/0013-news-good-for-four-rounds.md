# 0013: news of the entrance is good for 4 rounds

* **Status:** chosen by Claude on 2026-12-26 while the user is away. One value in the protocol
* **Details:** [news-age-001](../experiments/news-age-001.md)

## Context

A node with old news must be silent, or it could speak with a map that has changed. With a limit of 3 rounds, a person linked to the entrance only through teammates who speak later could stay silent for good, although they had a path. Their alarm never arrived.

## Options

| Limit | Alarms with a path never arrived | Slowest 99th percentile of a walking team, at the far end | Each change of the map takes |
|---|---|---|---|
| 3 rounds | 3 of 34 020 | 9.2 s | 2 rounds of announcements |
| **4 rounds** | None | 9.9 s | 3 |
| 5 rounds | None | 11.4 s, over PER-01 | 4 |
| 6 rounds | None | 12.3 s, over PER-01 | 5 |

## Choice

4 rounds. An alarm that never arrives is worse than one that arrives 0.7 s later. The two bits for the age of the news in the header already hold it.
