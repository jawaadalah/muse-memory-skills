#!/usr/bin/env python3
"""Adapter between Muse's own memory format and this package's vault.

Muse stores curated memory as Markdown bullet lists: claims are the
``- `` bullets under ``##`` headings in ``MEMORY.md``, and one page per
person or group under ``memory/people/`` and ``memory/groups/``. Those
bullets rarely carry the package's provenance frontmatter, but most of
them embed provenance markers in the text itself: a date ("3 Des 2026",
"2026-12-02") and/or a reference (a URL, a file path, a numbered ID, or
an explicit source phrase such as "perintah user").

Two modes, standard library only:

  audit   Read-only. Score every claim in the given files or folders
          for a date marker and a source reference. A claim with
          neither is "unprovenanced". Fast-decaying claims (prices,
          scores, status, schedules, versions) whose date is older
          than the stale window are flagged as stale suspects.

  export  Convert the bullets of a MEMORY.md-style file into vault
          notes with provenance frontmatter that tools/memory_lint.py
          accepts. Dates are extracted WITH context (see below); the
          chosen date becomes verified_at; the first reference found
          becomes source (or "MEMORY.md" itself when none is found).
          Confidence is "medium" when a usable date and a reference
          are both present, "low" otherwise. Nothing is invented: a
          claim with no usable date is exported with status "stale"
          and WITHOUT a verified_at value, with the skipped dates and
          the reasons recorded as warnings in the note body. The
          linter accepts a missing verified_at exactly for status
          "stale", so an undated claim stays visible and flagged
          instead of quietly fabricating provenance.

Date selection is contextual, not "first date wins". Every date
candidate in a bullet is classified by the ~40 characters before it:
a candidate whose context looks like a deadline (Indonesian/English
cues such as "deadline", "tenggat", "jatuh tempo", "s.d.", "sampai",
"hingga", "sebelum", "berakhir", "ditutup", "paling lambat",
"maksimal", "due date", "until") is a future obligation, not the day
something happened or was verified. Candidates after "today" are
also rejected as verification dates. "Today" is always the date in
Asia/Jakarta -- the owner's timezone -- never the host machine's
clock, so a claim written today in Jakarta is never misread as a
future date by a machine still on yesterday's UTC date. The chosen
verified_at is the earliest candidate that is neither deadline-like
nor in the future.

Honest limit: the adapter judges markers in the text, not whether the
claim is actually true. A dated, referenced claim can still be wrong;
that is what the memory-verify skill is for.

Usage:
  python3 muse_adapter.py audit <file-or-dir> [more...] [--json]
  python3 muse_adapter.py export <MEMORY.md> <output-dir>

Exit codes: audit 0 = ran (see counts), 2 = usage / IO error;
export 0 = done, 2 = usage / IO error.
"""

import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # very old Python; fall back to host date
    ZoneInfo = None


def today_jakarta():
    """Today's date in Asia/Jakarta (the owner's timezone).

    All future/stale judgements in this adapter use this date, never
    the host machine's local date: a VM running on UTC is still on
    yesterday while Jakarta is already on today, which previously
    made same-day claims look like future dates.
    """
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo("Asia/Jakarta")).date()
        except Exception:
            pass
    return date.today()

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "mei": 5, "may": 5,
    "jun": 6, "jul": 7, "agu": 8, "aug": 8, "sep": 9, "okt": 10,
    "oct": 10, "nov": 11, "des": 12, "dec": 12,
}

DATE_TEXT_RE = re.compile(
    r"\b(\d{1,2})\s+"
    r"(Jan(?:uari)?|Feb(?:ruari)?|Mar(?:et)?|Apr(?:il)?|Mei|May|"
    r"Jun(?:i)?|Jul(?:i)?|Agu(?:stus)?|Aug(?:ust)?|Sep(?:tember)?|"
    r"Okt(?:ober)?|Oct(?:ober)?|Nov(?:ember)?|Des(?:ember)?|"
    r"Dec(?:ember)?)\s+(\d{4})\b",
    re.IGNORECASE)
DATE_ISO_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")

URL_RE = re.compile(r"https?://[^\s)\]]+")
PATH_RE = re.compile(
    r"(?:~/[^\s)\]]+|[\w./-]*workspace/[^\s)\]]+|[\w./-]+\."
    r"(?:md|py|json|txt|csv|base|canvas|zip)\b)")
ID_RE = re.compile(r"(?:#\d{3,}\b|\bID\s+#?\d+\b|\bID\s+#\d+\b)")
SOURCE_PHRASES = [
    "perintah user", "keputusan user", "pilihan user", "user bilang",
    "user memilih", "user perintahkan", "dinyatakan user",
    "stated by the owner", "stated by the user",
    "terverifikasi", "bukti yang ada", "tercatat melalui",
    "tercatat dari", "sumber:",
]

FAST_DECAY_WORDS = [
    "harga", "price", "skor", "score", "status", "stok", "stock",
    "jadwal", "schedule", "versi", "version", "ranking", "peringkat",
    "availability", "tersedia", "promo", "deadline", "tenggat",
]
STALE_WINDOW_DAYS = 30

BULLET_RE = re.compile(r"^\s*[-*]\s+(.*\S)\s*$")
HEADING_RE = re.compile(r"^##\s+(.*\S)\s*$")


# Cues that mark a date as a deadline / end date rather than the day
# something happened or was verified. Matched against the ~40
# characters immediately before the date, on word boundaries so that
# e.g. "disampaikan" does not trip "sampai" and "by the owner on ..."
# does not trip a deadline reading.
DEADLINE_CONTEXT_PATTERNS = [
    re.compile(p, re.IGNORECASE) for p in [
        r"(?<![A-Za-z])deadline(?![A-Za-z])",
        r"(?<![A-Za-z])tenggat(?![A-Za-z])",
        r"(?<![A-Za-z])jatuh\s+tempo(?![A-Za-z])",
        r"s\.d\.",
        r"(?<![A-Za-z])s/d(?![A-Za-z])",
        r"(?<![A-Za-z])sampai\s+dengan(?![A-Za-z])",
        r"(?<![A-Za-z])sampai(?![A-Za-z])",
        r"(?<![A-Za-z])hingga(?![A-Za-z])",
        r"(?<![A-Za-z])sebelum(?![A-Za-z])",
        r"(?<![A-Za-z])berakhir(?![A-Za-z])",
        r"(?<![A-Za-z])ditutup(?![A-Za-z])",
        r"(?<![A-Za-z])tutup(?![A-Za-z])",
        r"(?<![A-Za-z])paling\s+lambat(?![A-Za-z])",
        r"(?<![A-Za-z])batas\s+(akhir|waktu)(?![A-Za-z])",
        r"(?<![A-Za-z])maksimal(?![A-Za-z])",
        r"(?<![A-Za-z])kedaluwarsa(?![A-Za-z])",
        r"(?<![A-Za-z])due\s+date(?![A-Za-z])",
        r"(?<![A-Za-z])valid\s+until(?![A-Za-z])",
        r"(?<![A-Za-z])until(?![A-Za-z])",
        r"(?<![A-Za-z])expires(?![A-Za-z])",
        r"(?<![A-Za-z])expiry(?![A-Za-z])",
    ]
]
CONTEXT_WINDOW = 40


def find_date_candidates(text):
    """All parseable dates in the text, each with its classification.

    Returns a list, in text order, of dicts:
      date          datetime.date
      text          the date exactly as written
      deadline_like True when the preceding context carries a
                    deadline cue (see DEADLINE_CONTEXT_PATTERNS)
      future        True when the date is after today in Asia/Jakarta
    """
    raw = []
    for m in DATE_ISO_RE.finditer(text):
        try:
            raw.append((m.start(), m.group(0),
                        date(int(m.group(1)), int(m.group(2)),
                             int(m.group(3)))))
        except ValueError:
            continue
    for m in DATE_TEXT_RE.finditer(text):
        month = MONTHS.get(m.group(2).lower()[:3])
        if not month:
            continue
        try:
            raw.append((m.start(), m.group(0),
                        date(int(m.group(3)), month,
                             int(m.group(1)))))
        except ValueError:
            continue
    raw.sort(key=lambda item: item[0])
    today = today_jakarta()
    candidates = []
    seen = set()
    for start, written, d in raw:
        if (start, d) in seen:
            continue
        seen.add((start, d))
        context = text[max(0, start - CONTEXT_WINDOW):start].lower()
        candidates.append({
            "date": d,
            "text": written,
            "deadline_like": any(p.search(context)
                                 for p in DEADLINE_CONTEXT_PATTERNS),
            "future": d > today,
        })
    return candidates


def choose_verified_date(candidates):
    """The candidate usable as verified_at, or None.

    The earliest candidate (in text order) that is neither
    deadline-like nor in the future.
    """
    for c in candidates:
        if not c["deadline_like"] and not c["future"]:
            return c
    return None


def find_date(text):
    """The date usable as a verification date in the text, or None.

    Contextual: deadline-like and future candidates are skipped, so
    this is NOT simply the first date written in the text.
    """
    chosen = choose_verified_date(find_date_candidates(text))
    return chosen["date"] if chosen else None


def find_reference(text):
    """First source reference in the text, as a string, or None."""
    found = []
    m = URL_RE.search(text)
    if m:
        found.append((m.start(), m.group(0).rstrip(".,;")))
    m = PATH_RE.search(text)
    if m:
        found.append((m.start(), m.group(0).rstrip(".,;")))
    m = ID_RE.search(text)
    if m:
        found.append((m.start(), m.group(0)))
    low = text.lower()
    for phrase in SOURCE_PHRASES:
        i = low.find(phrase)
        if i != -1:
            found.append((i, phrase))
    if not found:
        return None
    found.sort(key=lambda item: item[0])
    return found[0][1]


def is_fast_decay(text):
    low = text.lower()
    return any(word in low for word in FAST_DECAY_WORDS)


def extract_claims(text, source_name):
    """Bullets under ## headings = claims. Returns list of dicts."""
    claims = []
    section = None
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        h = HEADING_RE.match(line)
        if h:
            section = h.group(1).strip()
            continue
        if line.startswith("# "):
            section = None
            continue
        if section is None:
            continue
        b = BULLET_RE.match(line)
        if b:
            body = b.group(1).strip()
            candidates = find_date_candidates(body)
            chosen = choose_verified_date(candidates)
            d = chosen["date"] if chosen else None
            ref = find_reference(body)
            claims.append({
                "file": source_name,
                "section": section,
                "text": body,
                "has_date": bool(candidates),
                "date": d.isoformat() if d else None,
                "date_text": chosen["text"] if chosen else None,
                "date_candidates": [
                    {"date": c["date"].isoformat(), "text": c["text"],
                     "deadline_like": c["deadline_like"],
                     "future": c["future"]} for c in candidates],
                "has_reference": ref is not None,
                "reference": ref,
                "unprovenanced": not candidates and ref is None,
                "stale_suspect": bool(
                    d and is_fast_decay(body)
                    and (today_jakarta() - d).days
                    > STALE_WINDOW_DAYS),
            })
    return claims


def collect_files(paths):
    files = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            files.extend(sorted(p.rglob("*.md")))
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError("not a file or directory: %s" % raw)
    return files


def audit_paths(paths):
    files = collect_files(paths)
    claims = []
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        claims.extend(extract_claims(text, str(f)))
    summary = {
        "files": len(files),
        "claims": len(claims),
        "with_date": sum(1 for c in claims if c["has_date"]),
        "with_reference": sum(1 for c in claims if c["has_reference"]),
        "unprovenanced": sum(1 for c in claims if c["unprovenanced"]),
        "stale_suspects": sum(1 for c in claims if c["stale_suspect"]),
    }
    return summary, claims


def slugify(text, fallback):
    words = re.sub(r"[^A-Za-z0-9 ]+", " ", text).split()
    slug = " ".join(words[:8]).strip()
    return slug or fallback


def export_memory(md_path, outdir):
    md_path = Path(md_path)
    outdir = Path(outdir)
    text = md_path.read_text(encoding="utf-8", errors="replace")
    claims = extract_claims(text, str(md_path))
    outdir.mkdir(parents=True, exist_ok=True)
    used_titles = set()
    written = []
    no_date = 0
    for i, claim in enumerate(claims, 1):
        title = slugify(claim["text"], "Claim %d" % i)
        title = title[:70].strip()
        base_title = title
        n = 2
        while title.lower() in used_titles:
            title = "%s %d" % (base_title, n)
            n += 1
        used_titles.add(title.lower())
        d = claim["date"]
        if d is None:
            no_date += 1
        # A claim with no usable verification date is NOT exported as
        # active: it has not been verified on any known day. Status
        # "stale" is the honest label, and the linter accepts a
        # missing verified_at exactly for that status.
        status = "active" if d else "stale"
        confidence = "medium" if (d and claim["has_reference"]) \
            else "low"
        source = claim["reference"] or md_path.name
        fm = ["---",
              "title: %s" % title,
              'source: "%s"' % str(source).replace('"', "'"),
              "source_type: document"]
        if d:
            fm.append("verified_at: %s" % d)
        fm += ["confidence: %s" % confidence,
               "status: %s" % status,
               "tags:",
               "  - muse-memory-export",
               "---"]
        body = ["", "# %s" % title, "", claim["text"], "",
                "## Provenance", "",
                "- Exported from %s by tools/muse_adapter.py."
                % md_path.name,
                "- Section: %s" % claim["section"]]
        if d:
            body.append("- verified_at taken from the date as "
                        "written in the claim: \"%s\"."
                        % claim["date_text"])
        for cand in claim["date_candidates"]:
            if cand["date"] == d:
                continue
            reasons = []
            if cand["deadline_like"]:
                reasons.append("deadline-like context (an end date "
                               "or due date, not a verification date)")
            if cand["future"]:
                reasons.append("future date (after today in "
                               "Asia/Jakarta)")
            if not reasons:
                continue  # a later, ordinary date; the chosen one won
            body.append("- Skipped date \"%s\" (%s): %s."
                        % (cand["text"], cand["date"],
                           "; ".join(reasons)))
        if not claim["has_date"]:
            body.append("- WARNING: no date marker could be parsed "
                        "from the original claim; verified_at is "
                        "intentionally left unset rather than "
                        "invented, and the note is exported as "
                        "status stale.")
        elif d is None:
            body.append("- WARNING: every date in the original claim "
                        "was skipped (see above); verified_at is "
                        "intentionally left unset rather than "
                        "invented, and the note is exported as "
                        "status stale.")
        if not claim["has_reference"]:
            body.append("- WARNING: no source reference was found in "
                        "the original claim; source falls back to the "
                        "exported file itself.")
        fname = re.sub(r"[^A-Za-z0-9]+", "-", title).strip("-") + ".md"
        (outdir / fname).write_text("\n".join(fm + body) + "\n",
                                    encoding="utf-8")
        written.append(fname)
    return {"claims": len(claims), "written": len(written),
            "without_date": no_date,
            "with_verified_at": len(claims) - no_date,
            "files": written}


def main(argv):
    if len(argv) < 2 or argv[1] not in ("audit", "export"):
        print(__doc__.split("Usage:")[1].strip() if "Usage:" in __doc__
              else "usage: muse_adapter.py audit|export ...",
              file=sys.stderr)
        return 2
    mode = argv[1]
    args = [a for a in argv[2:] if a != "--json"]
    as_json = "--json" in argv
    try:
        if mode == "audit":
            if not args:
                print("error: audit needs at least one path",
                      file=sys.stderr)
                return 2
            summary, claims = audit_paths(args)
            if as_json:
                print(json.dumps({"summary": summary, "claims": claims},
                                 ensure_ascii=False, indent=1))
            else:
                for c in claims:
                    flags = []
                    if not c["has_date"]:
                        flags.append("no-date")
                    elif not c["date"]:
                        flags.append("no-usable-date")
                    if not c["has_reference"]:
                        flags.append("no-reference")
                    if c["stale_suspect"]:
                        flags.append("STALE-SUSPECT")
                    print("%s :: %s :: %s%s"
                          % (c["file"], c["section"],
                             c["text"][:90],
                             (" [" + ", ".join(flags) + "]")
                             if flags else ""))
                print("---")
                print("%(files)d file(s), %(claims)d claim(s), "
                      "%(with_date)d with date, %(with_reference)d "
                      "with reference, %(unprovenanced)d "
                      "unprovenanced, %(stale_suspects)d stale "
                      "suspect(s)" % summary)
            return 0
        # export
        if len(args) != 2:
            print("error: export needs <MEMORY.md> <output-dir>",
                  file=sys.stderr)
            return 2
        result = export_memory(args[0], args[1])
        print("exported %(written)d note(s) from %(claims)d claim(s); "
              "%(with_verified_at)d with a verified_at chosen from "
              "an event date, %(without_date)d without a usable date "
              "(exported as status stale)" % result)
        return 0
    except (FileNotFoundError, OSError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
