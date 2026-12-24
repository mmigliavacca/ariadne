# Plan: 868 MHz or 2.4 GHz in a narrow tunnel

* **Question.** In a tunnel 1.5 m wide and 2.0 m high, from what distance does 2450 MHz lose less than 869.5 MHz, and does this survive the allowed power limits, rough rock and a 90° corner?
* **Method.** Closed formulas for a tunnel seen as a waveguide with lossy walls: loss per metre, wall roughness, wall tilt, and loss at the antennas. Corner loss is taken from measurements. No random part, so no seeds.
* **Check first.** Compare the formulas with the measured tunnels in [sources](../resources/requirements-sources.md) [1], and report the error.
* **Scenarios.** Smooth concrete and rough rock, both polarisations.
* **Metrics.** Total loss in dB at each distance, and the distance where the two bands are equal.
* **What settles it.** If the equal point is far below the relay spacing, 2450 MHz is preferred for range. If it is close to the spacing, both bands go on to the simulations.
