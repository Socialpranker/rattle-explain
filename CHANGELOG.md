# Changelog

## v1.1.1 (2026-12-20)

- The action description is shorter than 125 characters, which GitHub Marketplace requires for a listing. Nothing else changed.

## v1.1.0 (2026-12-20)

- The report now also goes to a comment on the pull request, and the action updates that comment on every push instead of adding a new one. It needs `pull-requests: write`; without it, or on a pull request from a fork, the action warns and the report stays in the job summary. Turn it off with `comment: "false"`.
- Names in the comment cannot notify people: every `@` from the crate is written so that GitHub does not treat it as a mention.
- The skill installs as a Claude Code plugin with `/plugin install rattle-explain --marketplace Socialpranker/rattle-explain`.
- A [demo repository](https://github.com/Socialpranker/rattle-explain-demo) with an open pull request that shows the comment, usable as a template.
- A badge for repositories that run the check, and branding for the GitHub Marketplace.

## v1.0.0 (2026-12-20)

First public version.

- A composite GitHub Action that compares the contracts of a Rattle crate with the base of the pull request and writes a table to the job summary: which promises got weaker, changed or stronger.
- With `mutate: "true"` it breaks every function the pull request touched and lists the broken versions that the existing proofs still accept, sorted so that bodies that do no work come first.
- English and Russian templates, chosen with `lang`. The text is fixed, and no language model runs in CI.
- A Claude Code skill that explains the same output in a conversation.
- Text that comes from the crate (function names, contract text, warnings) is escaped before it goes into the summary, so a name cannot break the table or inject HTML.
- If the action cannot tell which functions the change touched, it says so in the summary and warns, instead of reporting that nothing was touched.
- On GitHub's own runners the action frees disk space before installing Rattle, because the default runner image could not hold the swap file and the Rattle sources at once.

Pinned dependencies: rattle-audit at `1ea67c1834baa6639c92830d75514056e64783e3`, setup-rattle at `12b6a8f410b6f1ac0ed2be0d442db5b492d58d8e`.
