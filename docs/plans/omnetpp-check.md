# Plan: check the scheduled relay chain in OMNeT++

Runs `relay-chain-012` and `relay-chain-013`. Written on 2026-12-24, before the recorded runs. It repeats the [ns-3 check](ns3-check.md) with a second network simulator.

## Why now

The ns-3 check left OMNeT++ out, because its license is free only for noncommercial use. Martino stated on 2026-12-24 that Ariadne is not a commercial project today, and asked for the comparison. If that changes, OMNeT++ needs a paid license (OMNEST) from then on. ns-3 stays usable in both cases.

## Question

Do OMNeT++, with the INET and FLoRa radio models, give the same results as `simulation/chain.py` and ns-3?

## What is shared, and what is not

| Part | Source |
|---|---|
| Tunnels, relays, losses of every link, people, lost relay, time of the alarm | The same files as for ns-3, exported from our simulator, so **not** checked here |
| Short-term fading and share of messages lost near the sensitivity | Same formulas, other random draws |
| Rules of a node: turns, clock, messages in bytes, listening | Written a third time, as an OMNeT++ module. The author is the same as for ns-3, so a wrong reading of the rules could be in both |
| Half-duplex radio, propagation delay, rule for overlapping messages | INET 4.6.0 and FLoRa 1.3.2, not changed |
| Airtime, messages under the sensitivity | Replaced in our module: see below |

FLoRa computes the airtime of every message as if it carried 20 bytes, whatever its size. Our messages have 48 B and 93 B, so its transmitter is replaced by one that uses the real size. Its receiver also starts receiving messages that are too weak to be noticed, so ours refuses them at once.

FLoRa decides on overlaps in its own way: a message survives if it is at least 1 dB stronger than the other one, or if the other one ends during its first two preamble symbols. The rule of the ns-3 module is different.

## Steps

The scenarios, tunnels, trials and clocks are those of the ns-3 runs. `simulation/check_network.py` gives the same files to ns-3 and to OMNeT++ in the same run, so the three simulators are compared on the same alarms.

1. **Run 012**: exact check, alarms and reports, as in run 007.
2. **Run 013**: clocks at their limit, to see whether both simulators fail at the same point: 60 and 80 ppm (run 011), 100 ppm with 50 µs (run 010), 400 ppm (control, run 009), and links 10 dB worse.

## What settles it

* Exact check: the same turn for every alarm. Any difference is explained, and fixed on the wrong side.
* Alarms: the medians within 0.2 s and the 99th percentiles within 1 s of `chain.py`, and the same alarms delivered in 30 s, apart from single cases.
* Reports: the counts of false reports within two standard deviations of a Poisson count.
* Clocks at their limit: compared with ns-3, because `chain.py` ignores the listening window. 60 and 80 ppm meet PER-01, 100 ppm with 50 µs doesn't, and 400 ppm loses alarms.

## Not covered

A wrong model of the tunnel would give the same wrong result in all three. Only measurements can check that.
