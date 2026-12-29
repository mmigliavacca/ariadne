# Backlog

## For the simulations

Done in [mesh-simulation-001](experiments/mesh-simulation-001.md): antenna near the floor or a wall, people, the rock model with its error, the cave rescue distances, flooding over 50 relays.

* Slow curves. In a nickel mine they cut the 2.4 GHz reach from 380 m to 120 m.
* Narrow points along the route. The loss per metre grows quickly below 1.5 m at 868 MHz.
* Metal tunnels.
* Measure on a board the power of a relay and of a worn device. The driver of the display, vibration and Bluetooth are assumed so far, see [placing-signal-001](experiments/placing-signal-001.md#battery).
* Check in ns-3 a relay added during the work, and junctions.
* Statuses in the worst tunnels: fewer than 99 % arrive in their round (PER-06), see [hundred-relays-001](experiments/hundred-relays-001.md#statuses). Asking again does not help, see [statuses-001](experiments/statuses-001.md).
* Lengths of messages that adapt to the kit, up to 256 devices. Only if needed, see [decision 0007](decisions/0007-network-size.md).
* Run collecting and junctions again with 100 relays and the longer messages.
* With radio losses: more than one junction, a relay that enters the network, people who change relay, and the temporary head of a part cut off. So far only the logic is checked, in `simulation/test_node.py`.
* A person who follows 100 m behind while the relays are collected: the warning helps little, see [left-behind-001](experiments/left-behind-001.md).
* Measure how much a person blocks the signal in a narrow tunnel. It decides when a relay can be collected, and it is assumed so far.
* People who speak one after the other, with the relay only once at the end: less airtime and shorter rounds, see [relay-chain-006](experiments/relay-chain-006.md#a-further-step-not-simulated).
* Keep listening for longer after the expected start: it could make very bad clocks work, at the cost of battery.
* **Bends of 45°.** In a measured tunnel of 1.5 m × 1.5 m they cost up to 20 dB, and the simulator doesn't have them. See [rock-model-001](experiments/rock-model-001.md#check-in-a-measured-cave).
* The loss of a 90° corner at 2.4 GHz: measurements give 27 dB to 47 dB, calculations more. See [rock-model-001](experiments/rock-model-001.md#corners).
* Wet rock, and rock with other electrical values.
* Relays placed with a spare path only where relays are left over.
* A thin stand or hook that keeps the antenna 0.3 m from the wall without blocking a 1.5 m wide passage.

## To verify

* **How loud the siren is** 10 m away in a real tunnel. One sounder may be too weak in a wide one, see [section 8](plans/sensors-and-user-experience.md#sound).
* Bluetooth inside the worn device, next to the antenna of the mesh, in the same band.
* Which certified gas detectors give their readings by Bluetooth to other devices, and at what conditions. [Decision 0018](decisions/0018-gas-detector-apart.md) depends on it.
* Screen for a lost link with the gas detector.
* **The OLED under a head lamp,** with water and dust on the glass, and the wear of the points always lit. See [decision 0019](decisions/0019-oled-display.md).
* If people understand lights that run towards the exit, with relays 100 m apart.
* If FUN-07 should allow more than 10 s for each relay.
* Italian rules for a private LoRa mesh (notes 110B and 110F). Ask the ministry.
* **Interference at 2.4 GHz,** for example Wi-Fi at the entrance or devices carried by the team. With one band there is no second path, and it is not simulated.
* DECT NR+: licence exemption in Italy and the EU, and certification with EN 301 406-2 cited with restrictions.
* 2.4 GHz: when 20 dBm is allowed (EN 300 328).
* 865 MHz to 868 MHz at 500 mW: whether a relay is an access point.
* National restrictions in appendix 3 of ERC Recommendation 70-03, not readable with the tools used.
* Battery and category M1 for explosive atmospheres (IEC 60079-0 and 60079-11, to be bought).

## Ideas

* **Try the lights, sounds and screens** in the dark, with gloves and a head lamp, and fake data. No radio is needed. See [sensors and user experience](plans/sensors-and-user-experience.md).
* A relay that measures the water level, as a warning of a flood. Its report comes too rarely today, so it needs a faster way.
* **Measure how uneven the walls of a typical tunnel are,** with a string and a tape, or with a laser scanner. No radio is needed. The roughness decides how many relays are needed, see [rock-model-001](experiments/rock-model-001.md#useful-next-steps).
* **Measure links in a real rock tunnel** about 1.5 m wide with low-cost boards at 869.5 MHz and 2.4 GHz, with the antenna at 0.1 m and 0.3 m from the wall. No tunnel is available at the moment.
* Ask Sybet for the range and band of SpellCom.
