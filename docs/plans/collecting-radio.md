# Plan: collecting the relays with the radio signal of the tunnel

Runs `collecting-radio-*`. Written on 2026-12-25, before the runs. The rule chosen in the end was added after the first run, see [collecting-radio-001](../experiments/collecting-radio-001.md).

## Why

[battery-and-collecting-001](../experiments/battery-and-collecting-001.md) lost messages at random, 10 % or 30 % on every link. The user asked to look deeper into this limit. Two things are missing: how many messages are really lost on a link, and whether the people standing at the last relay hear the relay before it, which was taken for granted.

## Questions

1. How many messages are lost between relays placed with the rule of the project (10 dB of margin on the next relay and on the one after)?
2. How long does a team wait, on arrival at a relay, before it can take it?
3. How often is somebody left without a path while a relay is collected?

## Model

Everything comes from `mesh.py`: 30 random rock tunnels with 10 cm of roughness, 1 corner every km, relays placed by the rule, up to 75. For each message, the margin of the link plus fast fading gives the probability of losing it. Between fixed relays the fading changes at every round, with a person at one end it changes at every message.

* **The team walks out at 1 m/s,** 8 m from one person to the next. Slow fading and the shadow of the bodies are drawn again every round while it walks, and stay the same while it stands. So a bad place stays bad.
* **Bodies.** Everybody faces the entrance, so the wearer blocks the links with the nodes behind. People also block those who follow them. A second case has everybody facing the other way.
* **The relay just taken** is on the back of the first person, still on, with the antenna at the height of a worn device.
* Nodes decide alone with `node.py`.

## Two ways to collect

| | Wait | Carry it on |
|---|---|---|
| The relay shows "collect me" | When it is the last and everybody hears another relay well | When it is the last and everybody is close to it |
| It leaves the network | When the button is pressed | By itself, on the way, once everybody hears another relay well |

"Well" is a margin of 10 dB or more, measured by the worn device. 3 dB and 6 dB are tried too.

## Cases

Both bands, FSK at 869.5 MHz and LoRa at 2.4 GHz. For each: 4 people, 10 people, links 10 dB worse than when the relays were placed, one relay lost, everybody facing away from the entrance. In every tunnel one relay in eight is collected, each time from a network in steady state.

## What settles it

The way with the shorter waits in the worst cases, if it doesn't leave people without a path for longer. A wait over 60 s counts as blocked.

## LoRa alone (added on 2026-12-25)

The user prefers to exclude the dual band unless it is strictly necessary. With LoRa at 2.4 GHz alone the last relay stayed dark in 1.6 % of the cases with 4 people and 6.5 % with 10, with 20 dB asked for a strong link. Run `collecting-radio-003` tries 15 dB and 10 dB. A lower value is accepted if the relay stays dark less often, and nobody is without a path for longer.

Run `collecting-radio-005` asks whether the cases left are solved by gathering: people 2 m apart instead of 8 m, with 10 dB for a strong link. It uses the same tunnels, so the dark cases can be compared one by one. Run `collecting-radio-004` was meant for this and is void: the distance was set for each case, where the code doesn't read it, so people stayed 8 m apart.
