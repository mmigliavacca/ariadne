# 0018: gas is measured by a certified detector apart

* **Status:** accepted by the user on 2026-12-27
* **Details:** [sensors and user experience, section 3](../plans/sensors-and-user-experience.md#gas-three-ways)

## Context

Explosive or toxic gas is uncommon on the route but can't be excluded (SAF-01), and the status of a person includes gas readings (FUN-05). Measuring gas for safety needs calibration, sensors replaced when they expire, and a certificate.

## Options

| | Gain | Cost |
|---|---|---|
| **A certified detector apart, linked by Bluetooth** | It alarms by itself even if our device is off. Its maker certifies the measurement. Our battery lasts 1.7 times as long | About 220 g more, one more thing to charge every 12 h, and the maker must give access to the data |
| Sensors inside our device | One object, one battery | Calibration, expiry and certificate are ours. The device must sit within about 20 cm of the mouth |
| No gas readings for now | The simplest | The entrance doesn't see the gas |

## Choice

The certified detector apart. The worn device has no gas sensors. It reads the detector by Bluetooth, shows the values and sends them in the status and the alarms, whose format doesn't change.

## Consequences

* The detector is not part of the 300 g of the worn device (HW-03).
* Its certificate doesn't cover our devices. Where explosive gas is possible, SAF-01 still applies to the worn device and to the relays.
* If the link with the detector is lost, the display must say so and never show old values as current.
* Still to find: a detector whose readings other devices may use. If there is none, this decision has to be looked at again.
