---
name: rattle-explain
description: Explains what a Rattle crate's contracts actually promise, and which wrong code they still allow, in plain words for a reader who does not read formal specs. Use when someone asks whether a Rattle contract says what it should, what a rattle-audit or rattle-mutate report means, or wants a pull-request check for weakened Rattle contracts. Not for writing Rattle proofs.
---

# rattle-explain

A Rattle proof shows that code meets its contract. It cannot show that the contract asks for the right thing. This skill helps a person check the contract itself, using two unofficial tools by other authors: `rattle-audit` (lists contracts, compares them across commits) and `rattle-mutate` (breaks the code on purpose and keeps the wrong versions that still prove). The script `rattle_explain.py` next to this file turns their JSON into a table with one plain sentence per finding.

## What you have to work with

- `rattle_explain.py` next to this file. Run it, do not reimplement it: the sentences are fixed templates so that the same input always gives the same text.
- rattle-audit at commit `1ea67c1834baa6639c92830d75514056e64783e3` (https://github.com/dhruvildarji/rattle-audit). If the user has no copy, ask before downloading it, then fetch exactly that commit (`git init DIR && git -C DIR fetch --depth 1 https://github.com/dhruvildarji/rattle-audit <commit> && git -C DIR checkout FETCH_HEAD`) and run the tools as `sh DIR/rattle-audit` and `sh DIR/rattle-mutate`. `rattle-audit` needs only Python 3.10. `rattle-mutate` needs Bazel and a Rattle compiler, which runs only on x86-64 Linux; on macOS arm64 Rattle skips proofs, so mutation results from a Mac are not valid.

## Steps

1. Find the crate: a folder with `src/lib.rt` or `src/main.rt`.
2. To review a change, run `rattle-audit CRATE --against <base commit> --json > audit.json`. To read a whole crate with no change to compare, run `rattle-audit CRATE --full` instead and show its text: `rattle_explain.py` reads only the comparison, and refuses the other JSON.
3. If Bazel and the Rattle compiler are present (check with `rattle --version` and `uname -m` = `x86_64`), run `rattle-mutate CRATE --json > mutate.json`; limit it with `--function <path>` for a large crate, since each mutant can take minutes. Otherwise skip this step and say that mutation did not run and why.
   If either tool exits with status 2 or prints an error instead of JSON, show the error and stop: a table built from partial output would look complete when it is not.
4. Run `python3 "${CLAUDE_SKILL_DIR}/rattle_explain.py" report --audit audit.json [--mutate mutate.json] --crate CRATE --lang <en|ru>` and show the table as it is.
5. If the user asks what a contract means in words, retell it yourself, and mark every such sentence with "model retelling, not checked by any tool" (in Russian: «пересказ модели, инструментом не проверен»). The table rows are checked by the tools; your retelling is not, and the reader must be able to tell them apart.

## Reading the table

- Rows under "check these" come first for a reason: a body that does no work (returns a constant, gives an argument back, fills a list with zeros) and still proves means the contract barely constrains the function.
- "Probably no difference" holds boundary swaps such as `<` to `<=`. Tell the user to confirm that both branches agree at the boundary; do not call them safe.
- Every survivor is a trial run with the crate's own proofs. A survivor is confirmed only by building the crate with the same change. A refused mutant does not prove the contract is strong.

## Setting up the pull-request check

Give the user this workflow and point out that the action fails the check only when a promise got weaker or changed (with `strict: "true"`). For a repository other people depend on, tell them to replace `v1.1.0` with the full commit hash of that tag, because a tag can be moved and a hash cannot.

```yaml
on: pull_request
permissions:
  contents: read
  pull-requests: write   # lets the action post the table as a comment
jobs:
  contracts:
    runs-on: ubuntu-24.04
    timeout-minutes: 90
    steps:
      - uses: actions/checkout@v5
        with:
          fetch-depth: 0
      - uses: Socialpranker/rattle-explain@v1.1.0
        with:
          path: path/to/crate
          lang: en
          mutate: "true"   # needs a MODULE.bazel with bazel_dep(name = "rattle") and a .bazelversion of 9.3.1
```

## Limits to state when they apply

- The tools read text and can miss what macros or `cfg` hide; they are not for hostile code.
- No finding does not mean the contract is right.
- The project is unofficial and not affiliated with Anthropic.
