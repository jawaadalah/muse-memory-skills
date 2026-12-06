---
name: memory-recall
description: Recall discipline for answering from agent memory — search first, read the original source, separate "was once said" from "is still true", cite where each claim came from, and say "I don't know" instead of filling gaps. Use before answering any question from stored memory.
---

# Memory Recall

Memory is a lead, not an answer. This skill governs the trip from "I think
I have something on that" to an answer the user can trust — including the
answer "I don't have that."

## Procedure

1. **Search before speaking.** Search the memory vault for the subject
   (titles, tags, wikilinks, full text). Never answer from a general
   impression of what the vault probably contains.
2. **Read the note, then read its source.** Open the matching note and
   check its `status` and `confidence` first. For anything load-bearing,
   follow `source` and read the original artifact. A note is a claim
   about a source; the source is the evidence.
3. **Separate three kinds of statement.**
   - *Was once said / recorded* — true of the record, regardless of the
     world: "Your note from March says the deadline was June."
   - *Is still true* — requires the claim to be `active`, fresh enough
     for its kind, and uncontradicted (run `memory-verify` if unsure).
   - *I infer* — your reasoning from the above. Label it as inference,
     every time.
   Most memory errors are category errors: reporting the first kind as if
   it were the second.
4. **Respect status.** Never present a `superseded`, `disputed`, or
   `stale` claim as current fact. If the useful answer depends on one,
   say so and say which status it carries: "The only note on this is
   marked disputed — source A says X, source B says Y."
5. **Cite the origin.** When you use a claim, name where it came from in
   the answer: the note and its source ("per the project brief, checked
   2026-11-20"). Citations let the user catch the one bad link in the
   chain.
6. **Mind the confidence.** `low` claims are reported as low. Do not let
   fluent phrasing launder a weak claim into a strong-sounding answer.

## When nothing is found

Say so, plainly: "I don't have that in memory." Then stop.

- Do not reconstruct a plausible answer from related notes and present it
  as the missing fact. A reconstruction offered openly as a guess, and
  labeled as one, is the most that is allowed.
- Do not treat absence as negation: "no note about X" does not mean X is
  false. It means the vault is silent.
- Offer the productive next step when one exists: where the fact could be
  captured from (`memory-capture`), or ask the user — the user is a
  source too, and asking beats inventing.

## When sources collide

Present the collision, do not resolve it by confidence of tone:

- Name both claims, both sources, both dates.
- State which is marked `disputed` or `superseded`, if either is.
- If asked to pick, apply `memory-verify` check 4 and 5 in the open, and
  show the reasoning. If the evidence does not separate them, the honest
  answer is that it does not.

## Quick self-check before answering

- Did I actually search, or am I remembering my own summary?
- Is the claim active, fresh, and graded — or am I borrowing certainty?
- Could the user trace every fact in my answer back to a source I named?
- If the vault had nothing, did I say exactly that?
