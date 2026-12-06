#!/usr/bin/env python3
"""Self-test for the muse-memory-skills package. Standard library only.

Checks:
  1. All 7 skills exist with a SKILL.md whose frontmatter name matches
     its folder, a non-empty description, and <= 350 lines.
  2. Required package files exist (README, LICENSE, .gitignore, logo,
     lint tool).
  3. No banned wording appears in any public material.
  4. The logo contains no orange.
  5. memory_lint passes the good example vault (exit 0) and fails the
     bad example vault (exit non-zero).
  6. The Muse adapter audits its fixtures (unprovenanced and stale
     claims caught) and its export passes the linter.
  7. The adapter's date heuristics: an event date wins over a
     deadline date, a deadline-only claim exports as stale without a
     verified_at (and still passes lint), and a claim dated today in
     Asia/Jakarta is never treated as a future date.
  8. Publish branding: assets/logo.png exists and is a valid
     512x512 PNG, and the README header references it.

Exit code: 0 = all checks pass, 1 = at least one check failed.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ["memory-markdown", "memory-bases", "memory-canvas",
          "memory-verify", "memory-recall", "memory-capture",
          "memory-template"]
# Built in pieces so this checker does not trip its own scan.
BANNED_STEM = "evo" + "lv"
TEXT_SUFFIXES = {".md", ".py", ".svg", ".txt", ".base", ".canvas",
                 ".json", ".yml", ".yaml"}

results = []


def check(label, ok, detail=""):
    results.append((label, ok, detail))
    print("%s %s%s" % ("PASS" if ok else "FAIL", label,
                       (" — " + detail) if detail else ""))


def frontmatter(text):
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    data = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if m:
            data[m.group(1)] = m.group(2).strip()
    return data


# 1. Skill structure
for name in SKILLS:
    skill_md = ROOT / "skills" / name / "SKILL.md"
    if not skill_md.is_file():
        check("skill %s exists" % name, False, "SKILL.md missing")
        continue
    text = skill_md.read_text(encoding="utf-8")
    fm = frontmatter(text)
    lines = text.count("\n") + 1
    check("skill %s frontmatter name" % name,
          fm.get("name") == name, "name=%r" % fm.get("name"))
    check("skill %s description" % name,
          bool(fm.get("description")),
          "%d chars" % len(fm.get("description", "")))
    check("skill %s size" % name, lines <= 350, "%d lines" % lines)

# 2. Required files
for rel in ["README.md", "LICENSE", ".gitignore", "logo.svg",
            "tools/memory_lint.py", "tools/muse_adapter.py"]:
    check("package file %s" % rel, (ROOT / rel).is_file())

# 3. Banned wording scan over all public material in the package
offenders = []
for path in sorted(ROOT.rglob("*")):
    if path.is_file() and (path.suffix in TEXT_SUFFIXES
                           or path.name in ("LICENSE", ".gitignore")):
        try:
            content = path.read_text(encoding="utf-8", errors="strict")
        except (UnicodeDecodeError, ValueError):
            continue
        if BANNED_STEM in content.lower():
            offenders.append(str(path.relative_to(ROOT)))
check("no banned wording in public material", not offenders,
      ("found in: " + ", ".join(offenders)) if offenders else "clean")

# 4. Logo color rule
logo = (ROOT / "logo.svg").read_text(encoding="utf-8").lower()
check("logo has no orange", "orange" not in logo and "#ffa500" not in logo
      and "#ff8c00" not in logo and "#ff7f50" not in logo)
blue_hexes = re.findall(r"#(?:2563eb|1d4ed8|3b82f6|60a5fa|93c5fd|"
                        r"1e3a8a|1e40af|dbeafe|eff6ff)", logo)
check("logo is blue-dominant", len(blue_hexes) >= 4,
      "%d blue fills/strokes" % len(blue_hexes))

# 5. Example vaults and the lint tool
good = sorted((ROOT / "examples").glob("*.md"))
bad = sorted((ROOT / "examples-bad").glob("*.md"))
check("good example vault size", len(good) >= 4, "%d notes" % len(good))
check("bad example vault size", len(bad) >= 2, "%d notes" % len(bad))

lint = ROOT / "tools" / "memory_lint.py"
run_good = subprocess.run([sys.executable, str(lint),
                           str(ROOT / "examples")],
                          capture_output=True, text=True)
check("lint passes examples/", run_good.returncode == 0,
      "exit %d" % run_good.returncode)
run_bad = subprocess.run([sys.executable, str(lint),
                          str(ROOT / "examples-bad")],
                         capture_output=True, text=True)
check("lint fails examples-bad/", run_bad.returncode != 0,
      "exit %d" % run_bad.returncode)

# 6. Muse adapter: fixtures, audit thresholds, export -> lint
import json
import tempfile

adapter = ROOT / "tools" / "muse_adapter.py"
for rel in ["examples-muse/good/MEMORY.md",
            "examples-muse/bad/MEMORY.md"]:
    check("package file %s" % rel, (ROOT / rel).is_file())


def adapter_audit(path):
    run = subprocess.run([sys.executable, str(adapter), "audit",
                          str(path), "--json"],
                         capture_output=True, text=True)
    if run.returncode != 0:
        return None
    return json.loads(run.stdout)["summary"]


good_summary = adapter_audit(ROOT / "examples-muse" / "good")
check("adapter audit good Muse fixture",
      good_summary is not None and good_summary["claims"] >= 3
      and good_summary["unprovenanced"] == 0,
      json.dumps(good_summary) if good_summary else "audit failed")
bad_summary = adapter_audit(ROOT / "examples-muse" / "bad")
check("adapter audit bad Muse fixture: unprovenanced caught",
      bad_summary is not None and bad_summary["unprovenanced"] >= 2,
      json.dumps(bad_summary) if bad_summary else "audit failed")
check("adapter audit bad Muse fixture: stale caught",
      bad_summary is not None and bad_summary["stale_suspects"] >= 1,
      "%d stale suspect(s)" % (bad_summary or {}).get(
          "stale_suspects", -1))

with tempfile.TemporaryDirectory() as tmp:
    run_export = subprocess.run(
        [sys.executable, str(adapter), "export",
         str(ROOT / "examples-muse" / "good" / "MEMORY.md"), tmp],
        capture_output=True, text=True)
    run_lint = subprocess.run([sys.executable, str(lint), tmp],
                              capture_output=True, text=True)
    check("adapter export of Muse fixture passes lint",
          run_export.returncode == 0 and run_lint.returncode == 0,
          "export exit %d, lint exit %d"
          % (run_export.returncode, run_lint.returncode))

# 7. Adapter date heuristics: contextual selection, deadline dates,
#    and the Asia/Jakarta "today" rule
from datetime import datetime

try:
    from zoneinfo import ZoneInfo
    JAKARTA_TODAY = datetime.now(ZoneInfo("Asia/Jakarta")).date()
except Exception:
    from datetime import date as _date
    JAKARTA_TODAY = _date.today()

check("package file examples-muse/dates/MEMORY.md",
      (ROOT / "examples-muse" / "dates" / "MEMORY.md").is_file())

dates_summary_run = subprocess.run(
    [sys.executable, str(adapter), "audit",
     str(ROOT / "examples-muse" / "dates"), "--json"],
    capture_output=True, text=True)
dates_claims = []
if dates_summary_run.returncode == 0:
    dates_claims = json.loads(dates_summary_run.stdout)["claims"]
check("adapter dates fixture: event date chosen over deadline",
      len(dates_claims) == 2
      and dates_claims[0]["date"] == "2026-11-20",
      "chosen=%r" % (dates_claims[0]["date"] if dates_claims
                      else None))
check("adapter dates fixture: deadline-only claim has no usable date",
      len(dates_claims) == 2 and dates_claims[1]["has_date"]
      and dates_claims[1]["date"] is None,
      "has_date=%r, date=%r" % (
          dates_claims[1]["has_date"] if len(dates_claims) > 1
          else None,
          dates_claims[1]["date"] if len(dates_claims) > 1 else None))


def read_export_notes(folder):
    notes = {}
    for path in sorted(Path(folder).glob("*.md")):
        notes[path.name] = path.read_text(encoding="utf-8")
    return notes


with tempfile.TemporaryDirectory() as tmp:
    run_export = subprocess.run(
        [sys.executable, str(adapter), "export",
         str(ROOT / "examples-muse" / "dates" / "MEMORY.md"), tmp],
        capture_output=True, text=True)
    notes = read_export_notes(tmp)
    event_note = next((t for t in notes.values()
                       if "Laporan kuartal" in t), "")
    deadline_note = next((t for t in notes.values()
                          if "Pendaftaran program" in t), "")
    check("adapter dates export: event note verified on event date",
          "verified_at: 2026-11-20" in event_note
          and "status: active" in event_note,
          "export exit %d" % run_export.returncode)
    check("adapter dates export: deadline-only note is stale, "
          "undated, and warns",
          bool(deadline_note) and "status: stale" in deadline_note
          and "verified_at:" not in deadline_note
          and "Skipped date" in deadline_note
          and "deadline-like" in deadline_note,
          "export exit %d" % run_export.returncode)
    run_lint = subprocess.run([sys.executable, str(lint), tmp],
                              capture_output=True, text=True)
    check("adapter dates export passes lint (stale may omit "
          "verified_at)", run_lint.returncode == 0,
          "lint exit %d" % run_lint.returncode)

# A claim dated today in Asia/Jakarta must not be read as a future
# date, whatever the host machine's clock says. The date is generated
# at test time, never hardcoded.
MONTH_ABBR_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul",
                 "Agu", "Sep", "Okt", "Nov", "Des"]
today_written = "%d %s %d" % (JAKARTA_TODAY.day,
                              MONTH_ABBR_ID[JAKARTA_TODAY.month - 1],
                              JAKARTA_TODAY.year)
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp) / "MEMORY.md"
    src.write_text(
        "# MEMORY.md\n\n## Facts\n"
        "- Catatan ini dibuat pada %s, perintah user.\n"
        % today_written, encoding="utf-8")
    out = Path(tmp) / "out"
    run_export = subprocess.run(
        [sys.executable, str(adapter), "export", str(src), str(out)],
        capture_output=True, text=True)
    notes = read_export_notes(out)
    only = next(iter(notes.values()), "")
    run_lint = subprocess.run([sys.executable, str(lint), str(out)],
                              capture_output=True, text=True)
    check("adapter: today in Asia/Jakarta is not a future date",
          run_export.returncode == 0
          and ("verified_at: %s" % JAKARTA_TODAY.isoformat()) in only
          and "status: active" in only
          and run_lint.returncode == 0,
          "today=%s, lint exit %d"
          % (JAKARTA_TODAY.isoformat(), run_lint.returncode))

# 8. Publish branding: PNG logo asset + branded README header
import struct

logo_png = ROOT / "assets" / "logo.png"
check("package file assets/logo.png", logo_png.is_file())
png_ok = False
png_detail = "missing"
if logo_png.is_file():
    png_data = logo_png.read_bytes()
    if png_data[:8] == b"\x89PNG\r\n\x1a\n" and len(png_data) > 24:
        png_w, png_h = struct.unpack(">II", png_data[16:24])
        png_ok = (png_w, png_h) == (512, 512)
        png_detail = "%dx%d, %d bytes" % (png_w, png_h, len(png_data))
    else:
        png_detail = "not a PNG"
check("assets/logo.png is a valid 512x512 PNG", png_ok, png_detail)
readme_text = (ROOT / "README.md").read_text(encoding="utf-8")
check("README header uses assets/logo.png",
      "assets/logo.png?v=1" in readme_text)

passed = sum(1 for _, ok, _ in results if ok)
failed = len(results) - passed
print("---")
print("selftest: %d passed, %d failed, %d total"
      % (passed, failed, len(results)))
sys.exit(0 if failed == 0 else 1)
