#!/usr/bin/env python3
"""Deterministic linter for a Muse memory vault.

Standard library only. Checks every .md note in a vault folder for:

  - frontmatter present and complete (title, source, source_type,
    verified_at, confidence, status)
  - confidence / status / source_type holding allowed values
  - verified_at parsing as a date and not lying in the future
  - active claims carrying a non-empty source
  - superseded claims naming their replacement (superseded_by)
  - wikilinks resolving to a note that exists in the vault
  - duplicate titles across the vault

The verified_at rule is status-dependent: verified_at is REQUIRED
for status active, superseded, and disputed -- a claim presented as
current or resolved must name the day it was verified. A note with
status stale may omit verified_at: stale is precisely the label for
"not verified on any known day" (for example a muse_adapter export
whose only dates were deadlines or future dates). When a stale note
does carry verified_at, it is still validated like any other date.

"Future" is judged against today's date in Asia/Jakarta (the vault
owner's timezone), not the host machine's clock, so a note verified
today in Jakarta is not flagged by a machine still on yesterday's
UTC date. Falls back to the host date when zoneinfo is unavailable.

Usage: python3 memory_lint.py <vault-dir>
Exit code: 0 = clean, 1 = errors found, 2 = usage / IO error.
"""

import re
import sys
from datetime import date, datetime
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # very old Python; fall back to host date
    ZoneInfo = None


def today_jakarta():
    """Today's date in Asia/Jakarta, matching muse_adapter.py."""
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo("Asia/Jakarta")).date()
        except Exception:
            pass
    return date.today()


REQUIRED_FIELDS = ["title", "source", "source_type", "verified_at",
                   "confidence", "status"]
# verified_at may be omitted only by notes with one of these statuses.
VERIFIED_AT_OPTIONAL_STATUSES = {"stale"}
CONFIDENCE_VALUES = {"high", "medium", "low"}
STATUS_VALUES = {"active", "superseded", "disputed", "stale"}
SOURCE_TYPES = {"user_statement", "document", "web", "chat",
                "tool_output", "observation"}
WIKILINK_RE = re.compile(r"\[\[([^\]]+)\]\]")


def parse_frontmatter(text):
    """Return (frontmatter dict, error string or None).

    Minimal YAML subset: top-level `key: value` pairs and simple
    `- item` lists under a key. Values may be quoted.
    """
    if not text.startswith("---"):
        return None, "missing frontmatter block"
    lines = text.splitlines()
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None, "frontmatter block is not closed"
    data = {}
    current_key = None
    for raw in lines[1:end]:
        line = raw.rstrip()
        if not line.strip():
            continue
        item = re.match(r"^\s+-\s+(.*)$", line)
        if item and current_key:
            value = item.group(1).strip().strip('"').strip("'")
            prev = data.get(current_key)
            if isinstance(prev, list):
                prev.append(value)
            elif prev in (None, ""):
                data[current_key] = [value]
            else:
                data[current_key] = [prev, value]
            continue
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if not m:
            return None, "unparsable frontmatter line: %r" % line
        current_key = m.group(1)
        value = m.group(2).strip()
        if value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            data[current_key] = [v.strip().strip('"').strip("'")
                                 for v in inner.split(",") if v.strip()] \
                if inner else []
        else:
            data[current_key] = value.strip('"').strip("'")
    return data, None


def parse_date(value):
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt).date()
        except (ValueError, TypeError):
            continue
    return None


def lint_vault(vault):
    files = sorted(vault.rglob("*.md"))
    errors = {}  # Path -> list of error strings
    stems = {}
    titles = {}

    parsed = {}
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        fm, err = parse_frontmatter(text)
        parsed[f] = (fm, text)
        errors[f] = []
        if err:
            errors[f].append(err)
            fm = {}
        title = (fm or {}).get("title") or f.stem
        if isinstance(title, list):
            title = title[0] if title else f.stem
        titles.setdefault(str(title).strip().lower(), []).append(f)
        stems[f.stem] = f

    resolvable = set(stems) | {t for t in
                                (str(k) for k in titles)}

    for f in files:
        fm, text = parsed[f]
        errs = errors[f]
        if fm is None:
            fm = {}
        # Required fields. verified_at is required for every status
        # except stale, where omitting it is the honest state (see
        # module docstring); status is read first for that reason.
        status = fm.get("status")
        for field in REQUIRED_FIELDS:
            if field == "verified_at" and status in \
                    VERIFIED_AT_OPTIONAL_STATUSES:
                continue
            value = fm.get(field)
            if value is None or (isinstance(value, str)
                                 and not value.strip()) or value == []:
                errs.append("missing or empty required field: %s" % field)
        # Enum checks (only when present, to avoid double-reporting)
        conf = fm.get("confidence")
        if conf and conf not in CONFIDENCE_VALUES:
            errs.append("invalid confidence: %r (allowed: %s)"
                        % (conf, ", ".join(sorted(CONFIDENCE_VALUES))))
        if status and status not in STATUS_VALUES:
            errs.append("invalid status: %r (allowed: %s)"
                        % (status, ", ".join(sorted(STATUS_VALUES))))
        stype = fm.get("source_type")
        if stype and stype not in SOURCE_TYPES:
            errs.append("invalid source_type: %r (allowed: %s)"
                        % (stype, ", ".join(sorted(SOURCE_TYPES))))
        # verified_at format and future check (Jakarta date, so a
        # note verified today in Jakarta is never "in the future"
        # for a host still on yesterday's UTC date)
        va = fm.get("verified_at")
        if va:
            d = parse_date(str(va))
            if d is None:
                errs.append("verified_at is not a valid date: %r" % va)
            elif d > today_jakarta():
                errs.append("verified_at is in the future: %s" % va)
        # Active claims must carry a source
        if status == "active":
            src = fm.get("source")
            if not src or (isinstance(src, str) and not src.strip()):
                errs.append("active claim without a source")
        # Superseded claims must name the replacement
        if status == "superseded" and not fm.get("superseded_by"):
            errs.append("superseded claim without superseded_by")
        # Wikilinks must resolve
        for m in WIKILINK_RE.finditer(text):
            target = m.group(1).split("|")[0].split("#")[0].strip()
            target = target.replace("\\", "")
            if not target:
                continue  # same-note heading link
            name = target[:-3] if target.lower().endswith(".md") else target
            if name not in resolvable and name.lower() not in \
                    {s.lower() for s in stems}:
                errs.append("unresolved wikilink: [[%s]]" % m.group(1))

    # Duplicate titles
    for title, owners in titles.items():
        if len(owners) > 1:
            for f in owners:
                errors[f].append(
                    "duplicate title %r shared by %d notes"
                    % (title, len(owners)))

    return files, errors


def main(argv):
    if len(argv) != 2:
        print("usage: memory_lint.py <vault-dir>", file=sys.stderr)
        return 2
    vault = Path(argv[1])
    if not vault.is_dir():
        print("error: not a directory: %s" % vault, file=sys.stderr)
        return 2
    files, errors = lint_vault(vault)
    total_errors = 0
    for f in files:
        rel = f.relative_to(vault)
        if errors[f]:
            total_errors += len(errors[f])
            print("FAIL %s" % rel)
            for e in errors[f]:
                print("  - %s" % e)
        else:
            print("OK   %s" % rel)
    print("---")
    print("%d file(s), %d error(s)" % (len(files), total_errors))
    return 1 if total_errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
