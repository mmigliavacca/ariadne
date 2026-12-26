# Plan: statuses with 10 people

## Question

With 100 relays and 10 people each status comes every 29 s, against 30 s of PER-05. One lost status breaks the limit ([hundred-relays-001](../experiments/hundred-relays-001.md#statuses)). Which is better: the entrance asks again for the missing ones, or everybody sends more often?

## What is compared

* **In turn:** the people send in a fixed order, some in each round. No bytes.
* **Named:** in each message the entrance names who sends in the next round: those whose last status is the oldest. A lost status is so asked for again. 1 B to 2 B in each message. People not heard in the round before come last.
* **Shorter statuses,** 24 B instead of 32 B, so that three fit where there were two. The time and the sequence number go, because the round in the header gives both. The temperature takes 1 B, and one free byte is left.

## Runs

* `statuses-001`: `statuses.py simulation/statuses.json OUT`. 30 tunnels, 10 trials of 50 rounds each after 10 to start, one relay lost. The same draws for each option.
* `hundred-relays-003`: `run_chain.py simulation/three_statuses.json OUT --steps clocks`. The alarms, with the message back at 120 B.

A status travels in the same messages as the presence of the person, so it arrives in the same cases. Alarms, which take the place of a status, are not in the first run.

## What settles the question

The option with the smallest share of time with a status older than 30 s, if alarms stay within PER-01. Between two that are close, the simpler one.
