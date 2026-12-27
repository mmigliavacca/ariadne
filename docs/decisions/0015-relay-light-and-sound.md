# 0015: the relay has a light, a buzzer and an accelerometer, and no display

* **Status:** proposed on 2026-12-27, waits for the user
* **Details:** [sensors and user experience, section 2](../plans/sensors-and-user-experience.md#2-the-relay)

## Context

The user asked which sensors and signals the relay needs: IMU, three-colour light, buzzer, perhaps a display. It must weigh 120 g or less, survive under water, and be used with gloves in the dark.

## Options

| | Gain | Cost |
|---|---|---|
| Light only | The simplest | Nobody notices it without looking. It can't tell that it has been moved |
| **Light, buzzer, button, accelerometer** | Understood without a screen. It protests if it is taken too early (FUN-10) | Eleven signals to tell apart, by colour, rhythm and sound |
| The same with a display | Words instead of signals | A window to seal, weight, a part that breaks, on up to 100 relays. The worn device already shows the words |
| The same with a gyroscope | None: the relay stands still | Hundreds of times the current of the accelerometer |

## Choice

The second. The number, a reflective band and an arrow to the exit are printed.
