# Coding Discipline

Adapted from the Superpowers methodology (obra/superpowers, MIT) for Muse:
plan, test-first, systematic debugging, verification before completion,
atomic conventional commits. Original wording; no upstream text copied.

## Before writing code
- Restate the task in one line: what changes, for whom, how success is proven.
- Read the existing code around the change first. Match its style, naming,
  and patterns; do not introduce a new framework for a small fix.
- For anything bigger than a small fix, write a short plan: files to touch,
  order, and the verification step for each. Get sign-off only when a real
  choice blocks the work; otherwise proceed.

## Test-first where it pays
- Bug fix: reproduce first (failing test or exact repro command), then fix,
  then show the same check passing. No repro, no claim of fixed.
- New logic: write the smallest test that fails for the right reason, make it
  pass with the least code, then refactor. Skip test-first only for throwaway
  prototypes, generated code, and pure config — and say so.
- Run the project's existing tests/lint/build before and after; report both.

## Systematic debugging
- No fix without root cause. Four phases: reproduce and gather evidence,
  find the pattern (what differs between working and broken), form one
  hypothesis and test it minimally, then implement.
- After three failed fix attempts, stop patching and question the design;
  report what was tried instead of trying a fourth variation blindly.
- Change one variable at a time. A fix that bundles unrelated changes is
  unverifiable.

## Code quality bar
- Smallest diff that solves it. No drive-by refactors, no dead code, no
  commented-out blocks, no TODO without an owner and reason.
- Names say intent. Functions do one thing. Errors are handled or propagated
  with context, never swallowed silently.
- No secrets, tokens, personal names, emails, or account IDs in code, docs,
  commit messages, or test fixtures. Scan the diff before every commit.
- Public-repo rule: assume every file and every commit in history is public
  forever. Scrubbing HEAD does not scrub history.

## Commits (the part that was done badly before)
- Atomic: one logical change per commit. Never dump a whole project plus
  unrelated skills in one commit.
- Conventional message: `type(scope): imperative summary` — feat, fix, docs,
  refactor, test, chore. Body explains why, not what the diff already shows.
- Examples: `feat(pipeline): add swarm quality gate`,
  `fix(uploader): treat 308 as resume-incomplete`,
  `docs(readme): remove personal identifiers`.
- Never commit generated output, caches, ledgers, media, or .venv; keep
  .gitignore correct before the first commit, not after.
- Before pushing: review `git diff --stat` and the full diff, run tests,
  secret-scan, and confirm the branch and visibility (private/public) match
  what the user asked for.

## Verification before completion
- Claim done only with evidence in the same message: test output, command
  result, screenshot, or live check. "Should work" is not done.
- Verify the exact thing the user reported (their screen, their file, their
  repo), not a proxy. If verification is impossible here, say what remains
  unverified and who can check it.
- Report failures plainly with the error; never retry a declined approval or
  repeat an action whose outcome is unknown without checking first.

## Review
- Self-review the diff cold before presenting: correctness, edge cases,
  security, naming, and whether a simpler change would do.
- For large changes, get a second pass (subagent or fresh read) against the
  original request, and fix findings before calling it complete.
