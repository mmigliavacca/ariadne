# Plan: two antennas side by side

Asked by the user on 2026-12-25: can the antennas for 869.5 MHz and 2.4 GHz work next to each other on the same relay?

## Questions

1. How much of the signal sent by one antenna enters the other receiver? Can it damage it, or make it deaf?
2. How much does each antenna change the pattern of the other? A null along the tunnel would cost range.
3. Is one antenna for both bands a better answer?

## Method

* **Antenna model:** NEC-2 through PyNEC, two shapes. *Whips*: two half-wave dipoles in parallel, with the same lower end. *Board*: two quarter-wave wires on a metal plate of 100 mm × 60 mm, the size of a relay.
* **Spacing:** 10 mm to 80 mm between the axes.
* **Coupling:** with 50 Ω at both ends, and with the best possible match at both ends. The second is an upper limit, because the impedance of a receiver outside its band is not known.
* **Pattern:** gain in the horizontal plane at the antenna's own band, against the same antenna alone. The other antenna ends in 50 Ω, or in a pure reactance, because a filter reflects what is outside its band. All reactances are tried and the worst one is kept.
* **Limits of the receivers:** datasheets of the chips and filters.
* **Checks:** impedance and gain of a half-wave dipole, and mutual impedance of two parallel ones at half a wavelength, against the textbook values.

## What settles the question

The antennas can live together if a common spacing (50 mm or less) keeps the signal at the other receiver under its limits, with at most one filter, and costs no more than 3 dB in the worst direction.

## Not covered

Plastic case, battery, cables, hand or wall near the antennas, and the real shape of the product. These need a prototype and a network analyser.
