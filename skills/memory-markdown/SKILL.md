---
name: memory-markdown
description: Write agent memory notes in Obsidian Flavored Markdown with mandatory provenance frontmatter (source, source_type, verified_at, confidence, status). Use when creating or editing memory notes, claims, facts about people, goals, projects, or preferences in a memory vault.
---

# Memory Markdown

Memory notes are Obsidian Flavored Markdown files with one job: every claim in
them must be traceable to a source. A memory note without provenance is not a
fact — it is a rumor the agent told itself.

This skill covers only the memory-specific rules. Standard Markdown and
Obsidian syntax (headings, lists, callouts, embeds) are assumed knowledge.

## Mandatory frontmatter

Every memory note MUST start with this frontmatter. No field may be omitted
or left empty.

```yaml
---
title: Owner Language Preference
source: "chat with owner, 2026-12-06"
source_type: user_statement
verified_at: 2026-12-06
confidence: high
status: active
tags:
  - memory
  - preference
---
```

| Field | Allowed values / format |
|---|---|
| `title` | Human-readable title, unique across the vault |
| `source` | Where the claim came from, specific enough to re-open: a file path, URL, chat date, document name, or tool output id |
| `source_type` | `user_statement`, `document`, `web`, `chat`, `tool_output`, `observation` |
| `verified_at` | Date the source was last checked, `YYYY-MM-DD`, never in the future |
| `confidence` | `high`, `medium`, or `low` (see `memory-verify` for how to grade) |
| `status` | `active`, `superseded`, `disputed`, or `stale` |

Optional fields: `aliases`, `superseded_by` (required when status is
`superseded`), `related` (list of quoted wikilinks).

## Hard rules

1. **No source, no claim.** If you cannot name a source you could re-open,
   do not write the claim as a fact. Either capture the source first
   (see `memory-capture`) or leave the claim out.
2. **Wikilinks only to notes that exist.** Links resolve by file name, not
   by alias. Before writing `[[Some Note]]`, confirm a file with that name
   exists in the vault. A bare `[[Alias]]` does not resolve; write
   `[[Note Name|Alias]]`.
3. **Quote wikilinks in YAML.** In frontmatter, a link value must be quoted
   (`related: "[[Other Note]]"`); unquoted, YAML reads it as a nested list.
4. **Escape pipes in tables.** Inside a Markdown table, write
   `[[Note\|Alias]]` so the pipe is not read as a cell delimiter.
5. **Corrections are supersessions, not silent edits.** When a claim turns
   out to be wrong or replaced:
   - set `status: superseded` on the old note,
   - add `superseded_by: "[[Replacement Note]]"`,
   - keep the old text readable below a `## Superseded` heading.
   Never quietly rewrite history: a later reader must be able to see what
   was believed, when, and what replaced it.
6. **Disagreement is a status, not a deletion.** If two sources conflict,
   mark the note `disputed` and link both sources. Do not pick a winner
   silently.
7. **One claim family per note.** A note holds one topic. Unrelated claims
   get their own notes so each can carry its own source and confidence.
8. **Dates are checkable.** `verified_at` is the date you actually opened
   the source, not the date you wrote the note from memory of it.

## Body structure

```markdown
# Owner Language Preference

The owner works and communicates in Indonesian (WIB). Source: chat with
owner, 2026-12-06.

## Evidence

> Short quote or exact excerpt from the source, when one exists.

## Notes

- Anything inferred — not stated — is labeled (inference).
```

Keep the body in three layers, in this order of trust: the claim, the
evidence for it, and clearly labeled inference. Never blend them.

## Workflow

1. Capture or locate the source (`memory-capture`).
2. Run the claim through `memory-verify`. Only PASS claims become `active`.
3. Write the note with full frontmatter.
4. Link it from, and to, existing related notes that actually exist.
5. Run `tools/memory_lint.py` on the vault. Fix every error before using
   the note as memory.

See [references/PROVENANCE.md](references/PROVENANCE.md) for the provenance
field guide and status lifecycle.
