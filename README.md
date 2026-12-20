# rattle-explain

[![check](https://github.com/Socialpranker/rattle-explain/actions/workflows/check.yml/badge.svg)](https://github.com/Socialpranker/rattle-explain/actions/workflows/check.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
![Unofficial](https://img.shields.io/badge/status-unofficial-lightgrey.svg)

A Rattle proof checks that the code does what its contract says. rattle-explain checks the contract: on every pull request it posts a table of the wrong code your contracts would still accept, in words a reviewer can read without knowing AnTT.

Rattle is the dependently typed language Anthropic released on 17 December 2026. Its `requires` and `ensures` clauses are proved at build time, so a function whose contract asks for too little passes the build with a wrong body. rattle-explain finds those functions.

Unofficial. Not affiliated with Anthropic.

[![The comment rattle-explain left on a pull request that removed a contract](docs/comment.png)](https://github.com/Socialpranker/rattle-explain-demo/pull/1)

This is the comment on [a real pull request](https://github.com/Socialpranker/rattle-explain-demo/pull/1) in the [demo repository](https://github.com/Socialpranker/rattle-explain-demo). The change removed the contract of `push`, and the proof still passed. To try the check on your own crate, press **Use this template** there.

## What a reviewer sees

The demo crate from rattle-audit has a `sort` whose contract only says the result is sorted. On GitHub's runner, rattle-explain replaced the body with code that fills the list with zeros, rebuilt the crate, and the proof still went through:

| Function | Contract | What it means |
|---|---|---|
| `sort` | `ensures { specs.Sorted items.new }` | `sort` may fill the list with zeros, and the contract still holds. |
| `cap` | `ensures { elim result [ Some LIMIT ↦ ⊤ \| _ ↦ ⊥ ] }` | `cap` may give back `Some(n)` without computing anything, and the contract still holds. |
| `contains` | `ensures { items.now ≡ items.now }` | `contains` may ignore its input: the body `false` meets the contract too. |

The first row is from that run; the other two come from the test crate in `tests/fixtures/shop`. A list of zeros is sorted, so the fix is in the contract: it also has to say that the result is a permutation of the input.

Rows go from the mistakes that matter most (a body that does no work) to the least (an operator or a number off by one). Swaps of `<` and `<=` get their own section, "probably no difference", because they often change nothing. When a pull request weakens a contract, for example drops an `ensures` clause, the table starts with that and the check fails.

## How it works

```mermaid
flowchart LR
  PR[pull request] --> A[rattle-audit --against base]
  PR --> M[rattle-mutate on the touched functions]
  A --> E[rattle_explain.py]
  M --> E
  E --> S[comment on the pull request]
```

Both tools on the left come from [rattle-audit](https://github.com/dhruvildarji/rattle-audit) by dhruvildarji. `rattle-audit` compares the contracts of the base commit and the pull request, and counts moving code, renaming a clause, reordering and editing comments as no change. `rattle-mutate` breaks each touched function in small ways (the body returns zeros, `<` becomes `<=`, a statement is dropped) and rebuilds; a broken version that still proves is a gap in the contract. rattle-explain sorts what they find and explains each finding with a fixed sentence in English or Russian. No language model runs in CI, so the same input always gives the same table.

## Use it in a workflow

Rattle builds only on x86-64 Linux, so use an `ubuntu` runner.

```yaml
on: pull_request
permissions:
  contents: read
  pull-requests: write
jobs:
  explain:
    runs-on: ubuntu-24.04
    timeout-minutes: 90
    steps:
      - uses: actions/checkout@v5
        with:
          fetch-depth: 0
      - uses: Socialpranker/rattle-explain@v1.1.1
        with:
          path: crates/shop
          lang: en
```

For a supply chain you control, replace `v1.1.1` with the full commit hash shown on the release page: a tag can be moved, a hash cannot.

The crate needs `MODULE.bazel` with `bazel_dep(name = "rattle")`, a `.bazelversion` of 9.3.1 and BUILD rules from `@rattle//bazel:rules.bzl`. Rattle itself is installed by [setup-rattle](https://github.com/CS21B043/setup-rattle). On GitHub's own runners the action first deletes preinstalled toolchains (.NET, Android, Haskell, CodeQL) to make room for Rattle; on a self-hosted runner it leaves the disk alone. The reference run took 6 minutes, 4.5 of them for mutants.

| Input | Default | Meaning |
|---|---|---|
| `path` | `.` | Crate folder |
| `against` | base of the pull request | Commit to compare with |
| `lang` | `en` | `en` or `ru` |
| `mutate` | `true` | `false` skips the Rattle install and the mutants, so only the contract comparison runs, in seconds |
| `target` | empty | Bazel target for `rattle-mutate`, when the crate has more than one |
| `timeout` | `300` | Seconds per mutant |
| `strict` | `true` | Fail the job when rattle-audit marks a contract as weaker or changed |
| `comment` | `true` | Post the table as a comment on the pull request and update that comment on every push |

The output `result` is `passed`, `review` or `error`. The table goes to the job summary and, on a pull request, to one comment that the action keeps up to date. The comment needs `pull-requests: write`. On a pull request from a fork GitHub gives the job a read-only token, so there the action warns and leaves the table in the job summary.

### Badge

If your repository runs the check, you can say so in its README:

```markdown
[![contracts: rattle-explain](https://img.shields.io/badge/contracts-rattle--explain-6f42c1)](https://github.com/Socialpranker/rattle-explain)
```

[![contracts: rattle-explain](https://img.shields.io/badge/contracts-rattle--explain-6f42c1)](https://github.com/Socialpranker/rattle-explain)

## Use it from Claude Code

Install it as a plugin, in one line inside Claude Code (version 2.1.275 or later):

```
/plugin install rattle-explain --marketplace Socialpranker/rattle-explain
```

Or copy the skill by hand:

```bash
git clone https://github.com/Socialpranker/rattle-explain
cp -rL rattle-explain/skills/rattle-explain ~/.claude/skills/
```

Then ask Claude whether a Rattle contract says what it should. The skill runs the same script on your machine and can retell the table in plain words; that retelling comes from the model, so the skill marks it as unchecked. On an arm64 Mac Rattle skips proofs, and the skill does not report mutants there.

## Verify

```bash
python3 -m unittest discover tests
```

The tests run the script on fixed JSON in `tests/fixtures`. The workflow in `.github/workflows/check.yml` runs three reference pull requests on a real Rattle: a dropped `ensures` clause that must fail, a reorder that must pass, and the demo `sort` that proves with a body of zeros.

## Limits

rattle-audit and rattle-mutate are pinned at commit `1ea67c1` and were written against Rattle commit `3237c1496`; a newer Rattle may change their output. Renaming a function shows up as one function removed and one added. A surviving mutant points at a gap in the contract and does not prove the code is wrong. An empty table does not prove the contract is right either. Rattle is a research release that Anthropic does not maintain.

## License

Apache 2.0. The design decision behind this repository is in [docs/adr/0001-explainer-over-rattle-audit.md](docs/adr/0001-explainer-over-rattle-audit.md).
