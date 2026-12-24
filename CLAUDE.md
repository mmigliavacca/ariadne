# Ariadne

Ariadne is a radio mesh that carries telemetry from a team moving through an underground tunnel, to monitor the team's status and report emergencies.

**Current phase:** requirements, evaluation of candidate technologies, and simulation. Do not choose final hardware or write firmware in this phase.

**Priority:** emergency alerts come first. When goals conflict, prefer the option that delivers an alert more reliably, and judge it on its worst cases, not its average.

## Research

* Define the requirements first, in `docs/requirements.md`. Give each one an ID, a value with its unit, a way to verify it, and its origin: stated by the user, taken from a source, or assumed.
* Never fill a gap silently. Mark assumptions as such, and ask the user to confirm the ones that could change the choice of technology.
* Explore the state of the art, open source projects and commercial solutions, and gather metrics.
* Say where each number comes from: measured, declared by the vendor, simulated or estimated. Keep the conditions it was obtained in, because a range measured outdoors says little about a tunnel.
* Ask the user if a resource can't be downloaded. Give the link and the reason it is needed, and continue with the work that doesn't depend on it.
* Perform preliminary analysis to select the most promising technical solutions. Score every candidate against the same requirements, and record why the others were rejected.
* Check every candidate against the radio rules of the country of use (band, power, duty cycle) and, if the tunnel may contain explosive gas or dust, the rules for equipment used there.

## Experiments

### Before a run

* Plan first. Write in `docs/plans/` the question, scenarios, parameters, metrics, and the result that would settle the question.
* Define metrics once, in `docs/metrics.md`, and use the same definitions everywhere. Start from delivery ratio, end-to-end latency, coverage, energy per node, and recovery time after a node is lost.

### Models

* Accurate simulations of RF signals and physical environment. Cover tunnel geometry, bends and junctions, wall material and moisture, bodies and vehicles in the way, antenna position, noise and interference.
* Go from simple to detailed: link budget, then tunnel propagation, then the whole network with moving and failing nodes.
* State the range in which each model is valid. Compare it with published tunnel measurements before using it to make a decision, and report the error. If no measurements exist, say that the model is not validated.

### Runs and results

* Fair comparisons between runs. Use the same scenarios, traffic, random seeds, antenna assumptions and legal power limits for every candidate. State any difference that can't be avoided.
* Results should be reproducible. One command with a committed configuration file regenerates a result, with pinned dependency versions and fixed seeds.
* Repeat random simulations with several seeds. Report the spread and the worst cases, not a single value.
* Traceable runs. Give each run an ID, and record its commit, configuration, seeds, tool versions, date and command. Don't use results from uncommitted code in a report.
* Recorded data. Never edit raw output; derive new files from it. Record failed and negative runs too.
* Large files stay out of git. Files over 1 MB go in the project's shared files, under `data/<run-id>/`. The repository keeps their path, size and SHA-256 checksum.

## Code

* Work on a branch and open a pull request. Only the user merges.
* Use SI units, and dB or dBm for levels. Put the unit in the name, as in `distance_m` or `tx_power_dbm`.
* Test simulation code against cases with a known answer, such as free-space path loss.

## Documentation

* Write everything in the project repositories in English: README, docs, notes, backlog, code, comments and commit messages. Talk to the user in the language they write in.
* Document thoroughly, for reuse. Cover the code, acquired resources, discussions and decisions, plans, and development phases.
* Fixed places. In the project repository, use:
  * `docs/requirements.md` for requirements and assumptions
  * `docs/metrics.md` for metric definitions
  * `docs/decisions/` for one short record per decision (context, options, choice, reason)
  * `docs/plans/` for plans and phases
  * `docs/resources/` for acquired resources
  * `docs/experiments/` for results, with the IDs of the runs behind them
  * `docs/backlog.md` for open work
* Provenance of resources. Record source, version, date and license for every external resource, and check that the license allows the intended use.
* Docs change with the code. A pull request that changes behavior updates the related documentation in the same pull request. If the documentation is in another repository, the two pull requests link to each other.

## Public repository

* This repository is public. Never commit credentials, personal data, or the location of a real team or site.
* Commit a paper, datasheet or dataset only if its license allows redistribution. Otherwise commit the link and a summary in your own words, and keep the file in the project's shared files.

## Prompt log

* Log user prompts, word for word and with their date, in a Markdown file. Replace any credentials with `[removed]`.
* Keep the log in the project's shared files (`/mnt/project-files/prompt-log/` in cloud threads), outside any repository, with one file per work thread. This keeps it when a cloud VM is deleted and avoids an accidental commit.
* Never commit this file to a repository.
