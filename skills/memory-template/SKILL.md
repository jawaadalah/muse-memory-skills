---
name: memory-template
description: Render memory notes in batch from structured JSON data that follows the fixed claim schema — validate the schema before rendering, use safe filenames, and dry-run first. Use when generating many memory notes from data, or turning captured structured data into notes.
---

# Memory Template

Batch rendering is how a vault gains a hundred notes in a minute — and
how it gains a hundred identical mistakes in the same minute. This skill
keeps batch generation honest: fixed schema, validation before rendering,
dry-run before writing.

The pattern is the capture-to-template pipeline: structured data in
(typically produced by `memory-capture`), uniform provenance-carrying
notes out.

## The claim schema

Every data record MUST have these fields, matching the frontmatter
contract of `memory-markdown`:

```json
{
  "title": "Owner Language Preference",
  "source": "chat with owner, 2026-12-06",
  "source_type": "user_statement",
  "verified_at": "2026-12-06",
  "confidence": "high",
  "status": "active",
  "tags": ["memory", "preference"],
  "body": "The owner works and communicates in Indonesian (WIB)."
}
```

Field rules (full reference in
[references/CLAIM_SCHEMA.md](references/CLAIM_SCHEMA.md)):

- `source_type` ∈ `user_statement | document | web | chat | tool_output |
  observation`
- `confidence` ∈ `high | medium | low`
- `status` ∈ `active | superseded | disputed | stale`
- `verified_at` is `YYYY-MM-DD` and not in the future
- `status: superseded` records also require `superseded_by`
- `body` is required; a record without a body is a claim without content

## Procedure

1. **Validate the whole batch against the schema first.** One invalid
   record stops the batch. Report which records failed and why; never
   silently skip or repair them — a repaired source field is a fabricated
   source field.
2. **Dry-run.** List the output filename for every record and check:
   - filenames are safe: derived from the title with a `safe_name`-style
     transform (letters, numbers, spaces to single spaces or hyphens;
     no path separators, no leading dots, no characters illegal on
     common filesystems);
   - no two records produce the same filename;
   - no output file would overwrite an existing note (overwriting
     requires an explicit decision per file, never a batch default).
3. **Render** each record into the standard note shape: frontmatter from
   the record's provenance fields, then `# <title>`, then the body.
   Rendering must not alter values — no reformatting dates, no
   "normalizing" confidence upward, no dropping fields the template does
   not display.
4. **Verify the output.** Run `tools/memory_lint.py` over the target
   folder. Then spot-check: open two or three rendered notes and compare
   them against their records field by field.
5. **Report counts honestly**: records in, notes written, records
   rejected — with the rejection reasons. "Rendered 50 notes" when 48
   were written and 2 rejected is a false report.

## What batch rendering must never do

- Invent a `source` for records that lack one. Missing provenance is a
  rejection, not a default value.
- Stamp every record with today's `verified_at` unless every source was
  actually checked today. The date belongs to the check, not the render.
- Mark records `active` by default when the data does not say. Status
  comes from the data or from `memory-verify`, not from the template.
