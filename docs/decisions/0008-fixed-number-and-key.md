# 0008: fixed number and key for each device

* **Status:** proposed on 2026-12-26 after a question of the user, who accepted it the same day
* **Details:** [mesh-protocol, section 12](../plans/mesh-protocol.md#12-security). Checked by reasoning, not simulated

## Context

The first proposal paired every device with the entrance before each mission, to give it a number and a key. The user asked whether both can be fixed. A device may be broken or lost, so nothing may depend on which ones are there.

## Options

| | Gain | Cost |
|---|---|---|
| Paired before each mission | A stolen key opens one mission only | Work before every mission, and one more thing to forget in an emergency |
| **Fixed, written when the kit is prepared** | Switch on and go. A missing device changes nothing | A stolen key opens every later mission, until the kit is written again |

## Choice

Fixed. Two additions make it safe:

1. **A new key for each mission, worked out by the devices.** The entrance makes a random mission value of 16 B, and the key of the mission comes from the fixed key and this value. Otherwise the second mission would use the same key and the same round numbers again, which breaks the encryption.
2. **A device asks before it believes.** When it is switched on, it sends a random number. A device already in the mission answers with the mission value and that number. A recording of an old mission can't do it.

## What was checked

| Case | What happens |
|---|---|
| A device is broken, lost or left at home | Its number stays unused. The order of the relays comes only from placing |
| Switched on late, or deep in the tunnel | It asks in the free turn, and any member nearby answers. About 2 rounds, 9 s with 75 relays |
| Somebody replays an old mission | The random number does not match, and the key of the mission is another one |
| The entrance restarts during a mission | It listens and asks first, like any device. It takes up the same mission, and skips to round numbers never used |
| It restarts and hears nobody | It resumes the mission saved in its memory. A new mission starts only when somebody asks for it |
| The entrance is replaced with a spare | The spare has number 0 and the same fixed key. It asks and joins. If an entrance is already working, it refuses to start |
| A device is replaced after a fault | The new one is written with the number of the old one, which must not be used again |
| A device is stolen | The kit gets a new key by cable or contact. During a mission, the entrance removes the number from the map, but whoever can read the key can still listen |

SEC-02 asks that a lost or stolen device can be removed without collecting the others. For a lost one this holds. For a stolen one it holds only until somebody reads its key.

## What could change this

Kits lent to other teams, or a real risk that somebody attacks the system on purpose. Then pairing before each mission is safer.
