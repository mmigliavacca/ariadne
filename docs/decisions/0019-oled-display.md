# 0019: the worn device has an OLED display

* **Status:** the user chose an OLED on 2026-12-29. Size and way of use below are proposed
* **Details:** [sensors and user experience, section 7](../plans/sensors-and-user-experience.md#7-the-displays-of-the-team). Numbers in brackets are in [sensors and indicators](../resources/sensors-and-indicators.md)

## Context

The first proposal was a reflective display with a front light, for its low power and because a head lamp makes it brighter. The user prefers an OLED, because it is much easier to see in the dark.

## Options

| | Gain | Cost |
|---|---|---|
| Reflective, 2.7 inch, 400 × 240 [4], [5] | 0.2 mW, always readable under a lamp, -20 °C | Without a lamp it needs its front light. No colours |
| Simple OLED of one colour, 2.4 to 2.8 inch [27], [28] | -40 °C, 40 000 h or more to half brightness | 128 × 64 or 256 × 64 points: only a few words. 60 cd/m² to 100 cd/m², too little under a head lamp. 400 mW to 450 mW with half of the points on |
| **Colour OLED (AMOLED), 2.4 inch, 600 × 450** [24], [25] | 800 cd/m², colours like the lights of the relays, room for all the words. A dive computer used for technical diving has a display of the same size and points [26] | More power, wear of the points always lit, from -20 °C, 17 % narrower than the reflective one |

## Choice

The colour OLED, used in this way:

* **Dark background.** Only words and one coloured band are lit, 6 % to 44 % of a white screen. In a dark room light words on black are also read a little faster than the opposite [29].
* **Same colours as the relays:** blue *take it*, amber *wait*, red *danger*, green *good*. The words say it too.
* **On when needed.** It lights up when the device is lifted, a button is pressed or a warning comes. *Always on, dim* is a setting.
* **Brightness follows the light around,** with a light sensor. In the centre of a cap lamp beam 100 cd/m² is not enough: the contrast falls to 2, and it is 8.6 at 800 cd/m².

## Consequences

* The battery still lasts 194 h, or 108 h with an old cell in the cold. Always on and dim, 117 h and 66 h ([runs](../experiments/placing-signal-001.md#oled-display)).
* One case misses the 12 h of HW-01: display at full brightness, siren and light on without a pause, with an old cell in the cold, 11 h.
* Points always lit wear out. The maker declares 5 % of loss after 290 h of full white [24]. On when needed, this is hundreds of missions.
* With a dead battery there is nothing to read. The reflective display would have been dark too, without its controller.
* HW-07 asks for more than one supplier. Two sellers have been found, perhaps of the same panel.
