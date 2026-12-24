# Ariadne

## Research

* Define the requirements
* Explore the state of the art, open source projects, commercial solutions and gather metrics
* Ask the user if a resource can't be downloaded
* Perform preliminary analysis to select most promising technical solutions

## Experiments

* Plan first
* Accurate simulations of RF signals and physical environment
* Fair comparisons between runs, results should be reproducibile
* Traceable runs
* Recorded data
* Large files stay out of git

## Documentation

* Write everything in the project repositories in English: README, docs, notes, backlog, code, comments and commit messages.
* Document thoroughly, for reuse. Cover the code, acquired resources, discussions and decisions, plans, and development phases.
* Log user prompts in a local Markdown file. Never commit this file to a repository.
* Fixed places. In the project repository, use docs/decisions/ for one short record per decision (context, options, choice, reason), docs/plans/ for plans and phases, docs/resources/ for acquired resources and docs/experiments/ for results.
* Provenance of resources. Record source, version, date and license for every external resource, and check that the license allows the intended use.
* Location of the prompt log. Keep the log in the project's shared files, outside any repository, with one file per work thread. This keeps it when a cloud VM is deleted and avoids an accidental commit.
* Docs change with the code. A pull request that changes behavior updates the related documentation. If that documentation is in the project repository, the two pull requests link to each other.
