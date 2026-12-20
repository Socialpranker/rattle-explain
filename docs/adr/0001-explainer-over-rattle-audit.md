# 0001. Our own explainer repository on top of rattle-audit

Decided on 19 December 2026, after research into what people need around Rattle (run `rattle-oss-needs`).

rattle-explain reads the JSON of two existing programs from rattle-audit and writes a table for the pull request, in English or Russian: which function promises got weaker, and which wrong function bodies the proofs still accept. rattle-audit compares the contracts and runs the mutations; our code only sorts the findings, explains them from a fixed template and wraps everything in a GitHub Action. No language model runs in CI, so the same input always gives the same table. A plain-language retelling of the table exists only in the Claude Code skill, and the skill marks it as unchecked.

## Why

The existing tools can already find a weakened contract and a surviving mutant, but their output is written for the author of the Rattle code. A reviewer who does not read AnTT cannot tell from it what to check first. So we build a layer that puts the most dangerous findings on top (a body of zeros, a body that returns its input) and moves swaps of `<` and `<=` into a separate "probably no difference" section.

A repository of our own gives us our own releases, README and a count of users, which tells us whether the tool is needed. If we sent the same code to rattle-audit as a pull request, the decision to merge it and the timing would belong to another author.

## What we rejected

A pull request to rattle-audit, because the release and the timing would depend on one outside person, and we could not measure demand for a separate product.

Our own contract analyzer from scratch, because rattle-audit already does this, and a copy would give the reviewer nothing new.

An explanation written by a model inside CI, because a model's answer cannot be repeated and checked, and the table in a pull request must be the same for the same input.

Supporting Verus together with Rattle from the start, because it doubles the work before a single person has used the first version.

## What it costs

We depend on the JSON format of rattle-audit at commit `1ea67c1` and on setup-rattle at commit `12b6a8f`. A new version of either can break parsing, so both are pinned by full hash, and we update them by hand after running the three reference pull requests.

Mutations run only on x86-64 Linux and need Rattle installed, so our check.yml gives this job 90 minutes. The reference run on GitHub's runner took 6 minutes, 4.5 of them for mutants. On an arm64 Mac Rattle skips proofs, so the skill does not show mutations there.

## When to revisit

If by 26 January 2027 nobody outside the project has used the Action or the skill (an issue, a star with a question, a mention, a fork that uses it), we stop rattle-explain and go back to the idea of the same explainer for Verus.
