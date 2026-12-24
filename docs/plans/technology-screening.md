# Plan: first screening of radio technologies

* **Question.** Which radio technologies are worth simulating in detail, given the [requirements](../requirements.md)?
* **First gate.** Reject what fails a requirement by a wide margin on published figures alone: mass, power, legality, relay spacing. See the [survey](../resources/technology-survey.md).
* **Then calculate**, for every remaining candidate and with the same assumptions:
  * usable distance in the reference tunnel (1.5 m × 2.0 m), in smooth concrete, in rough rock, and with the slope measured in a hard-rock mine
  * four cases: clear, one person in the way, one 90° corner, corner and person
  * airtime, latency over 50 hops, channel use for teams of 4 and 10, relay duty cycle and battery life
* **Radiated power.** The legal limit in the EU, or what the chip can give when that is lower.
* **Score.** 0 to 3 points for each criterion, with weights that put link reliability first, then again with equal weights. The points follow the rules in the [report](../experiments/technology-screening-001.md).
* **What settles it.** A candidate goes on if it leads the ranking under all assumptions, or if it is the best on a criterion that the leader does badly on. The rest is rejected or kept in reserve, with the reason.
* **Not covered.** Moving people, protocols, interference and node failures. These belong to the network simulations.

The link targets used in the score (100 m with a corner and a person, 400 m straight with a person) were set after an exploratory run, which showed that no candidate reaches 200 m with a corner and a person.
