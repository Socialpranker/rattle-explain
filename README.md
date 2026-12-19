# rattle-explain

rattle-explain posts a short table on a pull request to a Rattle crate. The table says which contracts the change weakened and which mistakes the proofs would still let through. Rattle is the dependently typed language Anthropic released on 17 December 2026; its `requires` and `ensures` clauses are proved at build time.

Unofficial. Not affiliated with Anthropic.

The tool reads the JSON of two programs from [rattle-audit](https://github.com/dhruvildarji/rattle-audit) by dhruvildarji, and turns it into a table a reviewer can read without knowing AnTT:

- `rattle-audit --against BASE` compares the contracts of the base commit and the pull request. Moving code, renaming a clause, reordering and editing comments count as no change.
- `rattle-mutate` breaks each function the pull request touched in small ways (the body returns zeros, `<` becomes `<=`, a statement is dropped) and rebuilds. A broken version that still proves means the contract does not forbid that mistake.

## What the table looks like

Part of the report for the fixture crate in `tests/fixtures/shop`:

| Function | Contract | What it means |
|---|---|---|
| `sort` | `ensures { specs.Sorted items.new }` | `sort` may fill the list with zeros, and the contract still holds. |
| `cap` | `ensures { elim result [ Some LIMIT ↦ ⊤ \| _ ↦ ⊥ ] }` | `cap` may give back `Some(n)` without computing anything, and the contract still holds. |
| `contains` | `ensures { items.now ≡ items.now }` | `contains` may ignore its input: the body `false` meets the contract too. |


Rows go from the mistakes a reviewer would care about most (the body returns zeros or echoes its input) to the least (an operator or a number off by one). Swaps of `<` and `<=` sit in their own section, because they often change nothing. Mutation results are labelled as a trial run, since the build is plain `bazel build` and the verdict belongs to Rattle's own CI.

## Use it in a workflow

The runner must be x86-64 Linux: Rattle builds nowhere else. Pin every action by its full commit.

```yaml
on: pull_request
permissions:
  contents: read
jobs:
  explain:
    runs-on: ubuntu-24.04
    timeout-minutes: 90
    steps:
      - uses: actions/checkout@v5
        with:
          fetch-depth: 0
      - uses: <owner>/rattle-explain@<full commit>
        with:
          path: crates/shop
          lang: en
```

The crate needs `MODULE.bazel` with `bazel_dep(name = "rattle")`, a `.bazelversion` of 9.3.1 and BUILD rules from `@rattle//bazel:rules.bzl`. Rattle itself is installed by [setup-rattle](https://github.com/CS21B043/setup-rattle), pinned in `action.yml`.

| Input | Default | Meaning |
|---|---|---|
| `path` | `.` | Crate folder |
| `against` | base of the pull request | Commit to compare with |
| `lang` | `en` | `en` or `ru` |
| `mutate` | `true` | `false` skips the Rattle install and the mutation run, so only the contract comparison runs |
| `target` | empty | Bazel target for `rattle-mutate`, when the crate has more than one |
| `timeout` | `300` | Seconds per mutant |
| `strict` | `true` | Fail the job when rattle-audit marks a contract as weaker or changed |

The output `result` is `passed`, `review` or `error`. The table goes to the job summary.

## Use it from Claude Code

```bash
cp -rL skills/rattle-explain ~/.claude/skills/
```

The skill runs the same script on your machine and can retell the table in plain words. That retelling comes from the model, so the skill marks it as unchecked. On an arm64 Mac Rattle skips proofs, and the skill refuses to report mutation results there.

## Verify

```bash
python3 -m unittest discover tests
```

The tests run the script on fixed JSON in `tests/fixtures`. The workflow in `.github/workflows/check.yml` runs three reference pull requests against `examples/`: a weakened contract, a reorder that must pass, and a crate whose sort proves with a body of zeros.

## Limits

rattle-audit and rattle-mutate are pinned at commit `1ea67c1` and were written against Rattle commit `3237c1496`; a newer Rattle may change their output. Renaming a function shows up as one function removed and one added. A surviving mutant points at a gap in the contract, and it does not prove the code is wrong. Rattle is a research release that Anthropic does not maintain.

## License

Apache 2.0.
