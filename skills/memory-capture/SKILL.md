---
name: memory-capture
description: Capture a source (web page, document, chat, tool output) into a structured memory note — extracting only facts present in the source, keeping quotes, paraphrase, and inference visibly separate, and adding nothing the source does not contain. Use when turning new material into memory.
---

# Memory Capture

Capture is the front door of memory, and the easiest place to contaminate
it. The rule of this skill is subtraction: a captured note may contain
less than the source, never more.

## Procedure

1. **Fix the source first.** Before extracting anything, record what the
   source is: URL, file path, document title, chat and date, or tool and
   run. If the source cannot be re-opened later, say so in the note —
   that caps confidence at `medium` at best.
2. **Extract, do not summarize from impression.** Work from the source
   text itself, in front of you. Pull out the facts that are actually
   present: names, dates, numbers, decisions, stated preferences.
3. **Keep three layers visibly separate.**
   - **Quote** — exact words, in quotation marks or a blockquote, copied
     character for character. Never "improve" a quote.
   - **Paraphrase** — the source's content in your words. It must not be
     stronger, more specific, or more certain than the original.
     "Might ship in June" paraphrased as "ships in June" is a capture
     error, not a style choice.
   - **Inference** — anything you conclude beyond the text. Allowed, but
     only under an explicit label: `(inference)` inline or an
     `## Inference` section. Inference is graded `low` confidence until
     independently verified.
4. **Add nothing.** No filling in dates that "must" be right, no
   completing names, no importing facts from other notes into this one.
   If two sources are combined, the note names both and each claim keeps
   its own attribution.
5. **Write the note** in the `memory-markdown` format with full
   provenance frontmatter: this source, today's date as `verified_at`,
   and a confidence grade honest about the source's strength.
6. **Verify before filing.** Run the new claims through `memory-verify`,
   then run `tools/memory_lint.py`. A captured note that fails lint does
   not enter the vault as `active`.

## Source-specific notes

- **Web pages** — strip navigation, ads, and boilerplate; keep the
  substantive text. Record the URL and the capture date; pages change.
- **Documents** — record file name and, when it matters, page or section,
  so the fact can be found again in seconds.
- **Chats** — record who said what. A claim in a chat is evidence that
  the person said it; it is weaker evidence that it is true. Grade
  accordingly, and attribute: "per Amina, in the 2026-12-05 chat, ...".
- **Tool output** — record the tool, the command or query in substance,
  and the run date. Tool output proves what the tool measured then, not
  what is true now.

## Anti-patterns

- Capturing your own previous summary instead of the source (drift
  compounds; always go back to the original).
- Merging a quote and your gloss into one sentence without marking which
  is which.
- Dropping hedges: "reportedly", "about", "plans to" are facts about the
  claim's certainty and must survive capture.
- Capturing everything. A memory vault is not a transcript archive;
  capture what future-you would otherwise get wrong.
