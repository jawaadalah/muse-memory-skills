---
name: memory-verify
description: The verification gate for agent memory. Run before any claim is stored as a memory fact or used as one — checks the source exists and opens, the check is fresh, the claim does not collide with other active claims, and confidence matches source strength. Use whenever a claim is about to be saved, trusted, or repeated from memory.
---

# Memory Verify

This is the gate. A claim does not become memory — and memory does not get
used as fact — until it passes here. Verification is a procedure, not a
feeling: run the checks, record the result per claim, and let FAIL mean
FAIL.

## When to run

- Before writing a new memory note (`memory-markdown`).
- Before changing a note's status back to `active`.
- Before answering from a stored claim that is old, disputed, or load-
  bearing for a decision (pair with `memory-recall`).
- After any bulk import or batch render (`memory-template`).

## The five checks, per claim

1. **Source exists and opens.** Follow the `source` field to the actual
   artifact — file, page, message, record. If it cannot be opened, the
   claim is unverified no matter how familiar it feels. A summary of a
   source is not the source.
2. **The source says this.** Read the relevant part, not just the title.
   The claim must be present in the source, in substance. Watch for the
   classic drift: source says "planned", claim says "done"; source says
   "one person said", claim says "it is known".
3. **Freshness.** Compare `verified_at` (or today, if checking now)
   against how fast this kind of claim decays:
   - prices, schedules, availability, versions: days
   - roles, project status, addresses: weeks to months
   - names, birthdays, settled history: effectively stable
   A claim past its window is `stale`, not false — mark it, re-check it,
   do not use it as current fact meanwhile.
4. **No collision.** Search the vault for other `active` claims about the
   same subject. If two active claims cannot both be true, neither may
   stay quietly active: mark the weaker one `disputed` (or `superseded`
   if the newer source plainly replaces it) and link them.
5. **Confidence matches source strength.**
   - `high` requires a primary source, checked directly, uncontradicted.
   - `medium` fits secondary sources, older checks, or partial ambiguity.
   - `low` is the ceiling for hearsay, single weak signals, and
     inference. Inference never grades above `low`.

## Verdicts

Report one verdict per claim, in this shape:

```
PASS  <claim> — source opened (<source>), checked <date>, no collision, confidence <level>
FAIL  <claim> — <which check failed and why>
```

Rules that follow from the verdict:

- A FAIL claim MUST NOT be written as a fact, stored with `status:
  active`, or repeated to the user as fact. It may be stored as
  `disputed` or `stale` with the failure recorded, or dropped.
- A PASS is scoped: it covers the claim as worded, from that source, on
  that date. Rewording the claim more strongly voids the PASS.
- Partial credit does not exist. "Probably true" is a FAIL with a note,
  or a PASS at a lower confidence — pick one and record why.

## Common failure modes this gate exists to catch

- **Familiarity masquerading as verification.** The claim appears in
  three of your own notes — because you wrote all three from the first
  unverified one. Copies are not sources.
- **Stale truth.** It was true when checked; the world moved.
- **Telephone drift.** Each paraphrase strengthened the claim a little.
  Compare against the source wording, not the last paraphrase.
- **Silent collision.** Two notes, two different answers, both `active`.
- **Confidence inflation.** A `low` claim repeated often starts feeling
  `high`. Confidence changes only when source strength changes.

## Recording the result

On PASS, set `verified_at` to the date of this check and the graded
`confidence`. On FAIL, record the failing check in the note body under
`## Verification` so the next reader does not have to rediscover it.
