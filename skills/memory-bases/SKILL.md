---
name: memory-bases
description: Create and edit Obsidian Bases (.base files) that audit an agent memory vault — active claims, claims needing re-verification, disputed and superseded claims, and orphan notes. Use when building database-like audit views over memory notes and their provenance frontmatter.
---

# Memory Bases

A memory vault drifts: claims age, get replaced, or lose their links. A
`.base` file turns the provenance frontmatter written by `memory-markdown`
into audit views, so drift is visible instead of silent.

Base files are valid YAML with a `.base` extension. Structure:
global `filters`, then `formulas`, `properties`, `summaries`, `views`.

## The five audit views

Every memory vault should carry one base with these views
(full file in [references/VIEWS.md](references/VIEWS.md)):

1. **Active Claims** — `status == "active"`, sorted by `verified_at`.
2. **Needs Re-verification** — active claims whose `verified_at` is older
   than the vault's freshness window (default 30 days), computed with a
   formula (see the Duration trap below).
3. **Disputed** — `status == "disputed"`. These need a human or a stronger
   source, never a silent winner.
4. **Superseded** — `status == "superseded"`, with `superseded_by` shown so
   the replacement chain is auditable.
5. **Orphan Notes** — notes no other note links to. Approximate in Bases
   (see caveats); `tools/memory_lint.py` and link checks are the strict
   version.

## Schema essentials

```yaml
filters:
  and:
    - 'status == "active"'
formulas:
  days_since_verified: 'if(verified_at, (today() - date(verified_at)).days, "")'
properties:
  note.status:
    displayName: "Status"
  formula.days_since_verified:
    displayName: "Days Since Verified"
views:
  - type: table
    name: "Active Claims"
    order:
      - file.name
      - status
      - confidence
      - verified_at
```

- Filters are a recursive tree with exactly ONE key per node: `and`, `or`,
  or `not`. Operators: `==`, `!=`, `>`, `<`, `>=`, `<=`, `&&`, `||`, `!`.
- Three property kinds: note properties (frontmatter), file properties
  (`file.name`, `file.mtime`, `file.links`, ...), formula properties
  (`formula.<name>` — the name must be defined under `formulas:`).

## Traps inherited from Bases (each one fails silently)

1. **Duration is not a number.** Subtracting two dates returns a Duration.
   It does NOT support `.round()` directly. Always take `.days` (or
   `.hours`) first, then apply number functions:
   `(today() - date(verified_at)).days` — correct;
   `(today() - date(verified_at)).round(0)` — error.
2. **Guard nulls.** A note may lack the property. Wrap date math:
   `if(verified_at, (today() - date(verified_at)).days, "")`.
3. **`properties:` needs the `note.` prefix.** Writing a bare `status:`
   there is ignored and the column header falls back to the raw name.
   In `order`, `filters`, `groupBy`, and `sort`, bare names are fine.
4. **Sort direction is exactly `ASC` or `DESC`, uppercase.** Any other
   value is silently ignored — the view looks sorted when it is not.
5. **YAML quoting.** A formula containing double quotes must be wrapped in
   single quotes: `'if(done, "Yes", "No")'`. Strings containing `:`, `#`,
   `{`, `}`, or other YAML specials must be quoted.
6. **`file.backlinks` is slow and does not refresh** in large vaults. The
   Orphan view uses it because there is no cheaper inbound-link test in
   Bases; treat its results as leads to confirm, not verdicts. Prefer
   reversing the lookup with `file.links` where the view allows it.
7. **Undefined formulas fail quietly.** Every `formula.X` used in `order`
   or `properties` must exist under `formulas:`.

## Workflow

1. Confirm the vault's notes carry the provenance frontmatter from
   `memory-markdown`; a base over unprovenanced notes audits nothing.
2. Write the `.base` file (start from references/VIEWS.md).
3. Validate the YAML by eye against the traps above.
4. Open it in Obsidian (Bases must be enabled under Settings → Core
   plugins) and confirm each view renders and counts look sane.
5. Embed it in an index note with `![[Memory Views.base]]` or a specific
   view with `![[Memory Views.base#Disputed]]`.
