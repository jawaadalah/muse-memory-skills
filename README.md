<div align="center">

<img src="assets/logo.png?v=1" alt="muse-memory-skills logo" width="280">

# muse-memory-skills

Agent Skills for verified AI memory — provenance-first notes, a verification gate, and a deterministic vault linter.

![version](https://img.shields.io/badge/version-v1.0.0-0A1931?style=for-the-badge&labelColor=FF7A00)
![language](https://img.shields.io/badge/language-Python-0A1931?style=for-the-badge&labelColor=FF7A00)
![license](https://img.shields.io/badge/license-MIT-0A1931?style=for-the-badge&labelColor=FF7A00)
![by](https://img.shields.io/badge/by-Kontenlaris%20Studio-0A1931?style=for-the-badge&labelColor=FF7A00)

</div>

**Agent memory that has to show its sources.**

AI agents with long-term memory have a failure mode nobody puts on the
landing page: the memory itself goes wrong. A guess gets written down as a
fact. A fact that was true in March gets repeated in December. A
paraphrase gets a little stronger every time it is copied, until the
agent is confidently wrong — and because it came "from memory," nobody
checks.

`muse-memory-skills` is a small set of [Agent Skills](https://agentskills.io)
plus one deterministic validator, built to keep an agent's memory vault
honest:

- every claim carries **provenance**: source, source type, date verified,
  confidence, and status;
- claims pass a **verification gate** before they are stored or trusted;
- corrections **supersede** old claims instead of silently rewriting them;
- recall is a procedure — search, read the source, cite the origin — and
  "I don't have that" is a valid answer.

The note format is Obsidian Flavored Markdown, with Obsidian Bases and
JSON Canvas for audit views and relationship maps, so the vault stays
readable and editable in [Obsidian](https://obsidian.md) as plain files
you own.

## The 7 skills

| Skill | What it does |
|---|---|
| `memory-markdown` | Memory notes with mandatory provenance frontmatter. Wikilinks only to notes that exist; no source, no claim. |
| `memory-bases` | `.base` audit views over the vault: Active Claims, Needs Re-verification, Disputed, Superseded, Orphan Notes. |
| `memory-canvas` | `.canvas` relationship maps (people, goals, projects). Edges only for verified relationships; guesses must be red and labeled `unverified:`. |
| `memory-verify` | The gate. Five checks per claim — source opens, source says this, freshness, no collision, confidence matches source strength — with a PASS/FAIL verdict per claim. A FAIL claim may not be stored or repeated as fact. |
| `memory-recall` | Answering from memory: search first, read the original source, separate "was once said" from "is still true," cite origins, and say "I don't know" when the vault is silent. |
| `memory-capture` | Turn a source (web, document, chat, tool output) into a structured note. Quotes, paraphrase, and inference stay visibly separate; nothing is added that the source does not contain. |
| `memory-template` | Batch-render notes from structured JSON against a fixed claim schema. Schema validation first, safe filenames, dry-run before writing. |

## Layout

```
skills/           the 7 skills, each SKILL.md (+ references/ where useful)
tools/            memory_lint.py — deterministic vault validator (stdlib only)
                  muse_adapter.py — audit/export for Muse's own memory format
examples/         a small vault that passes the linter, plus a .base and a .canvas
examples-bad/     a small vault that must fail the linter (planted defects)
examples-muse/    mini fixtures in Muse's MEMORY.md bullet format (good, bad, and date-heuristic cases)
scripts/          selftest.py — package self-test
```

## Use with Muse and other skills-compatible agents

The skills follow the Agent Skills specification (`SKILL.md` with
`name` and `description` frontmatter), so they work with any agent that
supports the format.

- **Muse** — copy the folders under `skills/` into your Muse skills
  folder, or point your agent at this repository and ask it to install
  the skills from `skills/`.
- **Claude Code / Codex / OpenCode / Copilot and similar** — copy the
  folders under `skills/` into that agent's skills directory (for
  example `~/.claude/skills/`, `~/.agents/skills/`, or the equivalent
  for your tool).

No Obsidian app, account, or subscription is required: the vault is a
folder of plain Markdown, `.base`, and `.canvas` files. Obsidian is only
needed if you want to view the Bases and Canvas files rendered.

## Validate a vault

```sh
python3 tools/memory_lint.py examples/        # passes, exit 0
python3 tools/memory_lint.py examples-bad/    # fails, exit 1 — on purpose
python3 tools/memory_lint.py path/to/your/vault
```

The linter (Python 3, standard library only) checks every note for:

- complete provenance frontmatter;
- allowed `confidence`, `status`, and `source_type` values;
- `verified_at` that parses and is not in the future (judged against
  the Asia/Jakarta date); `verified_at` is required for every status
  except `stale`, which may omit it;
- active claims carrying a source, and superseded claims naming their
  replacement;
- wikilinks that resolve to a note in the vault;
- duplicate titles.

## Muse adapter

Muse's own memory does not use this package's frontmatter. It is a
curated `MEMORY.md` of bullet claims under `##` headings, plus one page
per person and group — but most bullets embed provenance markers in the
text itself: a date, and a reference (a URL, a file path, a numbered
ID, or a source phrase). `tools/muse_adapter.py` bridges the two
formats, standard library only:

```sh
# Read-only audit: how many claims carry a date / a reference,
# how many carry neither ("unprovenanced"), and which fast-decaying
# claims (prices, scores, status, schedules, versions) look stale.
python3 tools/muse_adapter.py audit ~/MEMORY.md ~/memory/people ~/memory/groups
python3 tools/muse_adapter.py audit ~/MEMORY.md --json

# Export MEMORY.md bullets as vault notes with provenance frontmatter
# that memory_lint.py accepts, so the lint gate applies to them too.
python3 tools/muse_adapter.py export ~/MEMORY.md ./exported-vault
python3 tools/memory_lint.py ./exported-vault
```

Export rules are deliberately conservative, and date selection is
contextual rather than "first date wins":

- **Every date in a bullet is a candidate**, classified by the ~40
  characters before it. A candidate whose context carries a deadline
  cue — Indonesian and English: *deadline, tenggat, jatuh tempo,
  s.d., sampai, hingga, sebelum, berakhir, ditutup, paling lambat,
  batas akhir/waktu, maksimal, kedaluwarsa, due date, until,
  expires* — is an end date or due date, not the day something
  happened or was verified, and is skipped as a `verified_at`.
- **Future dates are skipped too.** "Today" is always the date in
  **Asia/Jakarta** (the owner's timezone), in both the adapter and
  the linter — never the host machine's clock, so a claim written
  today in Jakarta is not misread as a future date by a machine
  still on yesterday's UTC date.
- The chosen `verified_at` is the **earliest candidate that is
  neither deadline-like nor in the future**, and the note body
  records the date exactly as written in the claim, plus every
  skipped date with its reason.
- The first reference becomes `source` (falling back to `MEMORY.md`
  itself), and confidence is `medium` only when a usable date and a
  reference are both present, otherwise `low`.
- **A claim with no usable date is exported as `status: stale`**,
  without an invented `verified_at`. That pairing is deliberate and
  the linter encodes the same rule: `verified_at` is required for
  `active`, `superseded`, and `disputed` notes, and may be omitted
  exactly when the status is `stale` — the honest label for "not
  verified on any known day".

Honest limit, same spirit as the rest of the package: the adapter
judges **markers in the text, not the truth of the claim**. A dated,
referenced claim can still be wrong; the audit tells you where
provenance is missing, not which memories to believe. Verifying
content is the `memory-verify` skill's job.

## Run the self-test

```sh
python3 scripts/selftest.py
```

It verifies the structure of all 7 skills, scans the package for banned
wording and off-palette logo colors, and runs the linter against both
example vaults, expecting success on `examples/` and failure on
`examples-bad/`.

## Honest limits

These skills are **instructions for an agent, plus a local validator** —
not a guarantee. A model can still make mistakes, misread a source, or
skip a step. What this package does is make those mistakes harder to
hide: every claim has to name where it came from, stale and disputed
claims are labeled instead of laundered into facts, and a deterministic
linter catches the structural failures (missing sources, dead links,
impossible dates, invented statuses) without asking the model whether it
feels confident.

## License

MIT — see [LICENSE](LICENSE).
