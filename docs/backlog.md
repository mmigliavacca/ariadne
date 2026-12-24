# Backlog

## For the simulations

Done in [mesh-simulation-001](experiments/mesh-simulation-001.md): antenna near the floor or a wall, people, the rock model with its error, the cave rescue distances, flooding over 50 relays.

* Slow curves. In a nickel mine they cut the 2.4 GHz reach from 380 m to 120 m.
* Narrow points along the route. The loss per metre grows quickly below 1.5 m at 868 MHz.
* Metal tunnels.
* Flooding with clock errors.
* A better rule for repeating alarms after a collision between two groups. With 75 relays, 10 people and 3 alarms, A with FSK misses PER-01 (11.6 s against 10 s).
* Relays placed with a spare path only where relays are left over.
* A thin stand or hook that keeps the antenna 0.3 m from the wall without blocking a 1.5 m wide passage.

## To verify

* Italian rules for a private LoRa mesh (notes 110B and 110F). Ask the ministry.
* DECT NR+: licence exemption in Italy and the EU, and certification with EN 301 406-2 cited with restrictions.
* 2.4 GHz: when 20 dBm is allowed (EN 300 328).
* 865 MHz to 868 MHz at 500 mW: whether a relay is an access point.
* National restrictions in appendix 3 of ERC Recommendation 70-03, not readable with the tools used.
* Battery and category M1 for explosive atmospheres (IEC 60079-0 and 60079-11, to be bought).

## Ideas

* **Measure links in a real rock tunnel** about 1.5 m wide with low-cost boards at 869.5 MHz and 2.4 GHz, with the antenna at 0.1 m and 0.3 m from the wall. This is the most useful next step: it replaces the largest uncertainty of the simulation.
* Ask Sybet for the range and band of SpellCom.
