# Provenance Field Guide

Provenance answers four questions about every claim: *where did this come
from, what kind of source is it, when was it last checked, and how much
should it be trusted right now?*

## source_type values

| Value | Meaning | Typical strength |
|---|---|---|
| `user_statement` | The user said it directly | High for preferences and facts about themselves |
| `document` | A file, record, or document that can be re-opened | High when primary, medium when secondary |
| `web` | A public web page | Medium; pages change, so freshness matters |
| `chat` | A conversation with a third party | Medium; the speaker may be wrong |
| `tool_output` | Output of a tool, API, or check run by the agent | High for what the tool measured, at that moment |
| `observation` | The agent directly observed it in provided media or data | Medium; perception can err |

## confidence grading

- `high` — primary source, recent, unambiguous, and uncontradicted.
- `medium` — secondary source, or primary but aging, or partly ambiguous.
- `low` — single weak signal, hearsay, or inference. Low-confidence claims
  must be labeled as such wherever they are used, and must never be the
  sole basis for an irreversible action.

## Status lifecycle

```
active ──replaced──> superseded   (terminal; keep the note, link the replacement)
active ──conflict──> disputed     (until one source wins on evidence)
active ──aged──────> stale        (verified_at too old for its kind of claim)
stale  ──rechecked─> active       (only after memory-verify passes again)
```

- `active` — believed true now, source on file.
- `superseded` — replaced by a newer claim. Requires `superseded_by`.
- `disputed` — two sources conflict. Both must be linked from the note.
- `stale` — not known false, but too old to trust without re-checking.
  Staleness windows are claim-dependent: prices and schedules go stale in
  days; a person's name does not.
