# Sensors, signals and displays

* **Status:** proposal of 2026-12-27, updated on 2026-12-29 with an OLED display, to be discussed with the user. [Section 9](#9-choices) lists the choices.
* **Sources:** numbers in brackets are in [sensors and indicators](../resources/sensors-and-indicators.md).
* **Drawings:** made by [`draw.py`](../../design/draw.py), with the real pixels of the display. The light signals are data, in [`signals.json`](../../design/signals.json).

## 1. In short

* **The relay speaks with light and sound, not with a display.** One three-colour light, a small buzzer, one button, an accelerometer.
* **The worn device speaks to the body first:** vibration, then sound, then light. The display gives the details. Nothing important is only on the display, because hands are busy, water is on the glass and nobody looks at a screen while walking.
* **The device says when to place, the relay says where.** The worn device calls *place a relay*. The relay turns green where it hears the last two relays well.
* **Blue means "take me".** Only the last relay, only with everybody there, and only after the team has started the way back.
* **Signal quality is shown as what it means:** how many relays are heard well (two, one, none) and the seconds a message takes to reach the entrance.

## 2. The relay

| Part | Choice | Why | Average power |
|---|---|---|---|
| Accelerometer | **Yes** | It knows that somebody has moved, dropped or taken the relay, and if its antenna is upright. Below 1 µA [1] | 0.01 mW |
| Gyroscope | No | The relay stands still. It would add nothing | |
| Three-colour light | **Yes, visible from both sides of the tunnel** | Read from far, in the dark, with gloves. Part of 0.4 cd to 1.6 cd [7] | 0.7 mW with the *working* flash |
| Buzzer | **Yes, a small one,** 84 dB at 10 cm [10] | Tells the person who has just put it down, without looking. Finds a relay in the dark | Under 4 mW, assumed |
| Button | **One, large** | On, and *I am taking you* | |
| Display | No | Its few messages fit in a light. A display costs a window to seal, weight and a part that breaks. The worn device shows the details | |
| Reflective band, number and arrow | **Yes, printed** | No power. A head lamp makes the band visible. The number is the one on the display. The arrow is placed pointing to the exit, and works with a dead battery | |
| Gas and water level | Not now | The report of a relay comes every 10 minutes with 100 relays, too slow for an alarm. See the [backlog](../backlog.md) | |

### Light and sound

![Light signals of the relay](images/relay-lights.png)

In order of importance: the first that applies is shown.

| Signal | Light | Sound | When |
|---|---|---|---|
| Evacuation: this way out | Green, once a second, running towards the exit | One tick for each flash | The order is in every message |
| Put me back | Red, fast | Fast beeps until it is still again | Moved while somebody needs it |
| Somebody near me is in alarm | Red, once a second | Two beeps every 5 s | A person who comes after this relay in the map has an alarm |
| Listening, wait | White, slow | None | Just switched on, or moved to another spot |
| **Good place, leave me here** | **Green, steady** | Two rising notes | It hears the last two relays with 10 dB of margin. Steady until it is in the network |
| Not here, go back a few steps | Amber, fast | One low note | It does not |
| **Take me** | **Blue, two flashes a second** | A chirp when somebody is near | See [section 6](#6-coming-back) |
| Wait, somebody is missing | Amber, slow | None | On the way back it is the last relay, but the team is not all here |
| Taken, still in use | Blue, a short flash every 2.5 s | Two falling notes when it switches off | The team carries it on until nobody needs it |
| No contact with the entrance, or battery low | Amber, two short flashes every 5 s | None | |
| Working | Green, a short flash every 5 s | None | Shows the way back too |

* **Colours** follow the common meaning: red danger, amber attention, green safe, blue *do this* [15].
* **Every signal has its own rhythm,** so it can be read by somebody who doesn't see colours, and a test checks it. No light flashes more than three times a second.
* **The evacuation light runs towards the exit.** Relays share the time of the network to much less than a millisecond, and each knows its place in the map, so each one flashes a quarter of a second after the one beyond it. This takes no bytes. Green at 1 Hz was among the best in a virtual tunnel [22]. **Not known:** if people understand the direction with relays 100 m apart, around corners, or in smoke. The printed arrow and the display say it too.

## 3. The worn device

Worn high on the chest, hanging from a strap. The display is drawn upside down, so that it reads upright when the wearer tips the device up to look at it. Where to wear it is an assumption.

| Sensor | Choice | Why |
|---|---|---|
| Accelerometer and gyroscope | **Yes** | No movement, falls, steps for the position between two relays. 0.65 mA [2] |
| Air temperature | **Yes** | Away from the body and from the electronics, or it measures the wearer |
| Pressure | **To try** on the first boards | A few µA [3]. It can confirm a fall and follow slopes, but fans and doors in a mine also change the pressure |
| Heart rate | **Chest strap or arm band, by Bluetooth** | An open standard [12]. Watches were wrong by 12 % to 24 % [18]. Optional for each person |
| Oxygen in the blood | **No** | Single readings are off by 6 % to 8 % even sitting still [19]. Walking in the cold is worse. It frees one byte of the [status](mesh-protocol.md#status-of-one-person-24-b) |
| Gas | **A certified detector apart, by Bluetooth** | Chosen by the user, [0018](../decisions/0018-gas-detector-apart.md). See below |

| Signal | Choice | Why |
|---|---|---|
| Vibration | **Yes, strong** | The only one that works in noise, in the dark and with a helmet |
| Siren | **Yes, 95 dB at 30 cm** [8], [9] | For SAF-03, see [section 8](#8-checks) |
| Light | **Red and white, on the top edge** | Seen by the others. Three colours as on the relay |
| Display | **2.4 inch colour OLED, 600 × 450** [24], [25] | Chosen by the user, [0019](../decisions/0019-oled-display.md): it gives its own light, so it is easy to see in the dark. It needs a light sensor, to stay readable under a head lamp |
| Buttons | **Three, usable with gloves:** SOS, OK, NEXT | SOS is red, recessed, held for 1 s. OK confirms and silences. NEXT changes page |

### Gas: three ways

| | Gain | Cost |
|---|---|---|
| **A certified detector apart, linked by Bluetooth** | It alarms by itself even if our device is off. Somebody else certifies, calibrates and repairs it. Models for mines exist [11]. Our battery lasts 1.7 times as long | About 220 g more, one more thing to charge every 12 h, and the maker must give access to the data |
| Sensors inside our device | One object, one battery | Calibration, sensors that expire, and a certificate for measuring gas of our own. Our device must then sit within about 20 cm of the mouth [17] |
| No gas readings for now | The simplest | The entrance doesn't see the gas. The wearer has to press SOS |

The user chose the first on 2026-12-27, [decision 0018](../decisions/0018-gas-detector-apart.md). If the link with the detector is lost, the gas line of the display must say so, and never show old values as current. That screen is still to be drawn.

## 4. What each person feels, hears and sees

In order of importance. A stronger signal silences the weaker ones.

| | Event | Vibration | Sound | Light | Who |
|---|---|---|---|---|---|
| 1 | Evacuation | Without a pause | Siren, two tones, until OK | Red and white | All |
| 2 | Alarm of a teammate | Three long, every 5 s | Siren in bursts until OK | Red | All the others |
| 2 | Own alarm sent | One long | Siren, can be silenced | Red | The person |
| 2 | **Own alarm received at the entrance** | Two short | Two rising notes | Green for 3 s | The person |
| 3 | No movement, about to raise the alarm | Growing for 15 s | Growing | Red | The person, who presses OK or moves |
| 4 | A relay taken too early, or somebody left behind | Two long, every 3 s | Beeps | Amber | Whole team |
| 4 | No contact with the entrance | Two long, once a minute | Low note | Amber | The person |
| 5 | **Place a relay now** | Three short, every 5 s until the relay is green | Two beeps | Blue | Who places |
| 6 | Get ready | One short | None | None | Who places |
| 6 | Take the relay | One short | None | Blue | Whole team |

**Who places** is one person, the last in line, because the others would stand between them and the last relay. The role is chosen on the display and can be handed over. The other devices show that a relay is being placed, but stay quiet.

## 5. Going in: when to place a relay

1. **Go on.** The device measures the last two relays in each round, and corrects for the body of the wearer. A bar on the display fills up towards *place*.
2. **Get ready.** 6 dB before the limit. The person takes out the next relay and presses its button, so that it is already listening when it reaches the wall.
3. **Place now.** The weaker of the last two relays has fallen below 7 dB, on average over 5 s. The device calls until the relay is green.
4. **The relay decides the spot.** It listens for one round, 6 s at most. Green: leave it. Amber: go back a few steps, towards the exit, and hold it still again. It never says *go farther*, because the bar already did.
5. **If no spot turns green,** as just after a corner, the relay goes next to the last one. The next relay then hears both of them around the corner.
6. **Walk on.** The relay enters the network by itself in 5 to 6 rounds. If it doesn't within 60 s, the device of the person who placed it says so.

Simulated in 100 rock tunnels ([placing-signal-001](../experiments/placing-signal-001.md)):

| | Perfect knowledge | Proposed, 7 dB | To save relays, 4 dB |
|---|---|---|---|
| Relays for 10 km: median / 90 % of the tunnels | 64 / 105 | 73 / 118 | 68 / 109 |
| Route with 100 relays in 90 % of the tunnels | 9.6 km | 8.8 km | 9.3 km |
| Green at the first try / within three | | 46 % / 89 % | 31 % / 74 % |
| Time lost over the whole route, median | | 11 min | 17 min |

The device on the chest is good enough to call the place. At corners the signal falls at once, so *get ready* and *place now* come together in one case out of five. **FUN-07 asks for 10 s for each relay: 61 % are within it.** A round lasts up to 6 s, so there is time for one try only.

## 6. Coming back

A relay shows blue when all of this holds:

* The team has started the **way back**: somebody has chosen it on the display, or the entrance has.
* No relay online comes after it, and the whole team is linked to it, as in the [protocol](mesh-protocol.md#collecting).
* There is no evacuation and no alarm. Then relays stay where they are: time and links matter more than equipment.

| Case | Relay | Display |
|---|---|---|
| It can be taken | Blue, two flashes, and a chirp | *Take relay 17, then relay 9* |
| Somebody is missing | Amber, slow | *Wait, P3 missing* |
| Any other relay | Green, a short flash | The next one to reach |
| Taken while it is needed | Red, fast, with beeps | *Put relay 9 back* on every device |
| Taken at the right moment | Blue, a short flash, until it switches off | *40 left* |

**A fault in the rule of today.** The protocol lets the last relay say *collect me* whenever the team is near, so it would do it on the way in too, just after being placed. The code in [`node.py`](../../simulation/node.py) does it: a relay that has just entered is ready to be collected until the map puts the people after it, and again while they are close. It harms nobody, but a signal that is wrong on the way in will not be trusted on the way back. Hence the switch *way back*.

## 7. The displays of the team

The top line is always there: relays heard well, seconds to the entrance, own battery.

| Quality | Meaning | What to do |
|---|---|---|
| ●● GOOD | Two relays heard with 10 dB of margin. One can be lost without cutting the person off | Nothing |
| ●○ WEAK | One relay, or only through teammates | Messages arrive. Stay close to the others |
| ○○ NO LINK | No news from the entrance for 4 rounds | Go back towards the relay shown. After 90 s it becomes an alarm (PER-07) |

A change shows after two rounds, so that the word doesn't flicker. Decibels are only on a service page.

### On an OLED

* **Dark background,** only the words and one coloured band are lit. It saves power and doesn't dazzle.
* **The colours are those of the relays:** blue *take it*, amber *wait*, red *danger*, green *good*. White is *place a relay*. The words always say it too.
* **On when the device is lifted, a button is pressed or a warning comes.** *Always on, dim* is a setting, and the battery allows it.
* **The brightness follows the light around.** A certified cap lamp gives at least 1500 lx at 1 m [30], so about 6000 lx at half a metre. There, with the 5.5 % reflected by the panel [25], the contrast is 2.0 at 100 cd/m², 3.9 at 300 cd/m² and 8.6 at 800 cd/m² (calculated, worst case). In the dark 100 cd/m² is plenty.

### Going in

![Screens while walking in](images/screens-walking-in.png)

### Coming back

![Screens while coming back](images/screens-coming-back.png)

### Emergencies

![Screens in an emergency](images/screens-emergency.png)

* **Only what the device knows.** Presence, map and alarms of everybody are in every message. The statuses of the others travel towards the entrance, so somebody farther in may not hear them: then the screen says *ALARM P3, near relay 9* without the kind of alarm. Heart rate and gas of the others are only at the entrance, also because they are health data (SEC-01).
* **Distances are in relays,** not in metres, because the map has no metres.
* **Sizes.** Capitals of what matters are 4 mm to 6 mm high, the smallest text about 2 mm. A test fails if a text does not fit.
* **Order of the pages:** a warning takes the whole screen and leaves with OK. NEXT goes through walking, team and own data.
* **With 10 people** the team page scrolls, with whoever is missing or in alarm first.

## 8. Checks

### Battery

Calculated with [`battery.py`](../../simulation/battery.py) from the parts above, LoRa at 2.4 GHz, always listening. Worst network for each device. Runs `battery-004` and `battery-006` to `008`, see [placing-signal-001](../experiments/placing-signal-001.md#oled-display).

| Device | New cell, 20 °C | Old cell, cold | Required |
|---|---|---|---|
| Relay | 171 h | 96 h | 24 h (HW-02) |
| Worn, display on when needed | 194 h | 108 h | 12 h (HW-01) |
| Worn, display always on and dim | 117 h | 66 h | 12 h |
| Worn, display at full brightness, siren and light on from the first minute to the last | 21 h | **11 h** | 12 h |

The last row is an extreme case, and with an old cell in the cold it falls one hour short. When needed means a tenth of the time at 300 cd/m², which is assumed, like the power of the driver of the display (30 mW), vibration and Bluetooth. The reflective display of the first proposal gave 197 h and 110 h.

### Sound

SAF-03 asks for an alarm heard at 10 m in 80 dB(A) of noise. For a tone, ISO 7731 asks for 13 dB more than the noise in its band [14], which is about 81 dB ([`alarm_level.py`](../../analysis/alarm_level.py), noise spread evenly over the bands).

| At 10 m | In the open | Tunnel of 1.5 m × 2 m, at most | 6 m × 5 m, at most |
|---|---|---|---|
| Sounder, 95 dB at 30 cm | 65 dB | 88 dB | 78 dB |
| Buzzer of the relay, 84 dB at 10 cm | 44 dB | 67 dB | 57 dB |
| Firefighter alarm, 95 dB at 3 m [16] | 85 dB | 108 dB | 98 dB |

So one sounder **may be enough in a narrow tunnel and is not in a wide one.** The tunnel values are an upper limit, because the walls are taken as perfect mirrors. This has to be measured. The radio carries the alarm to the others in any case, and vibration does not depend on noise.

### Interference

The Bluetooth of the strap and of the gas detector is in the same band as the mesh. The radio resists a tone 60 dB to 81 dB stronger [13], and Bluetooth can avoid the channels of the mesh, so it should work. The Bluetooth transmitter *inside* the worn device, a few centimetres from the antenna of the mesh, is the doubt. To be tested on the first boards.

## 9. Choices

| | Proposed | State |
|---|---|---|
| Gas | Certified detector apart, by Bluetooth | **Accepted by the user** on 2026-12-27, [0018](../decisions/0018-gas-detector-apart.md) |
| Display | Colour OLED, dark background, on when needed | **OLED chosen by the user** on 2026-12-29. The rest is proposed, [0019](../decisions/0019-oled-display.md) |
| Relay | Light, buzzer, button, accelerometer. No display | Proposed, [0015](../decisions/0015-relay-light-and-sound.md) |
| Placing | The worn device says when, the relay says where | Proposed, [0016](../decisions/0016-when-to-place-a-relay.md) |
| Way back | A switch, and blue only then | Proposed, [0017](../decisions/0017-way-back-switch.md) |
| Heart rate by strap, no blood oxygen | As in [section 3](#3-the-worn-device) | Proposed |

### Changes to the protocol

None makes a message longer. They are not in the specification yet, and will be added once accepted.

| Change | Where |
|---|---|
| *Way back* on or off | A free bit of the flags in the header, set by the entrance. A person asks for it with a new kind of change of the map |
| No *collect me* on the way in, during an evacuation, or with an alarm | Rule of the relay |
| Relay moved | The top bit of the battery byte in its report, and the report goes first |
| Oxygen in the blood | Its byte becomes free |

## 10. Not covered

* The screen at the entrance, which shows everything: people, relays, history. The next step after this one.
* Shape of the case, stand of the relay, and how relays are carried.
* Languages: the words are few, so that they can be translated.
* Nobody has tried any of this. **A cheap test needs no radio:** a light, a buzzer and a screen with fake data, in the dark, with gloves.
