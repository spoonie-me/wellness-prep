#!/usr/bin/env python3
"""Wellness Prep MCP server.

The model points at chart lines. This code picks the checklist, copies the lines and writes both pages.
No model-written text reaches either page.
"""
import datetime as dt
import hashlib
import html
import json
import os
import re
import unicodedata
from pathlib import Path

import rules
import safe_files
from mcp_stdio import serve

ROOT = Path(os.environ.get("WELLNESS_PREP_DIR") or Path(__file__).parent / "demo" / "charts").expanduser()
PATIENT_START = "## From the patient"
PATIENT_END = "## End of patient section"
REGULATION = json.loads((Path(__file__).parent / "regulation.json").read_text(encoding="utf-8"))
MAX_CITED = 6
RULE_FILE = "rule-check.txt"
DOUBT = re.compile(r"\b(no|not|never|none|declined|declines|deferred|refused|refuses|denies|denied|missing|pending|"
                   r"without|negative|absent|lost|ruled out|n/a|off|stop|quit|ended|invalid|postponed?|defers?|declin\w*|blank|failed|fails|skipped|reschedul\w*|rejected|unavailable|outstanding|left|due|overdue|unknown|stopped|discontinued|incomplete|unable|cannot|cancelled|canceled|revoked|"
                   r"withdrawn|expired|mailed|sent|ordered|requested|offered|awaiting|if|to be|will|plan|planned|"
                   r"scheduled?|next|need|needs)\b|n't\b", re.I)
ISO_DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


def parse_date(text):
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        return None


def load_chart(name):
    """Header and lines. The visit type and date come from the chart header, never from the model."""
    raw = safe_files.read(ROOT, name).splitlines()
    header, lines, patient_lines, state = {}, {}, [], "before"
    for number, line in enumerate(raw, 1):
        text = "".join(c for c in line if unicodedata.category(c) != "Cf").strip()  # no invisible characters
        if not text:
            continue
        # Only these two "##" lines are allowed, so nothing slips onto the patient page by accident.
        if text.startswith("##"):
            if text == PATIENT_START and state == "before":
                state = "inside"
            elif text == PATIENT_END and state == "inside":
                state = "after"
            else:
                raise ValueError(f"{name} line {number}: the only allowed '##' lines are '{PATIENT_START}' "
                                 f"followed by '{PATIENT_END}'")
            continue
        if state == "inside" and re.match(r"^[\W_]*#", text):
            raise ValueError(f"{name} line {number}: no '#' lines inside the patient section. "
                             "Move notes outside it. Nothing was written")
        if state != "inside" and (text == "#" or text.startswith("# ")):  # a comment. "#1 problem" is a chart line
            continue
        match = re.match(r"(?i)^(visit type|visit date):\s*(.+)$", text)
        if match and state != "inside":
            field = match.group(1).lower()
            if field in header:
                raise ValueError(f"{name}: '{field}' appears twice")
            header[field] = match.group(2).strip().lower()
            continue
        lines[f"{name}:{number}"] = text
        if state == "inside":
            patient_lines.append(text)
    if state == "inside":
        raise ValueError(f"{name}: '{PATIENT_END}' is missing. Nothing was written")
    kind, date = header.get("visit type"), parse_date(header.get("visit date", ""))
    if kind not in rules.CHECKLISTS or not date:
        raise ValueError(f"{name}: needs 'Visit type: first' or 'Visit type: subsequent', "
                         "and 'Visit date: YYYY-MM-DD'")
    return kind, date, lines, patient_lines


def stem(name):
    return Path(name).stem + "-" + Path(name).suffix.lstrip(".")


def fingerprint(name):
    return hashlib.sha256(safe_files.read(ROOT, name).encode("utf-8")).hexdigest()[:16]


def prep_is_current(name):
    path = ROOT.resolve() / "out" / f"{stem(name)}-clinician.md"
    if path.is_symlink() or not path.is_file() or not path.with_name(f"{stem(name)}-patient.md").is_file():
        return False
    return f"chart-version {fingerprint(name)}" in path.read_text(encoding="utf-8", errors="replace")


def list_charts():
    return {"charts": [{"name": n, "prep_saved_for_this_version": prep_is_current(n)}
                       for n in safe_files.listing(ROOT)]}


def read_chart(name):
    try:
        kind, date, lines, _ = load_chart(name)
    except ValueError:
        remove_old_pages(name)  # a chart that no longer loads must not keep its old pages
        raise
    return {"chart": name, "visit_type": kind, "visit_date": date.isoformat(),
            "checklist": [{"element": e["id"], "label": e["label"]} for e in rules.CHECKLISTS[kind]],
            "lines": [{"id": k, "text": v} for k, v in lines.items()]}


def has_cue(text, cues):
    low = text.lower()
    return any(re.search(r"\b" + re.escape(c) + (r"\b" if len(c) <= 3 else ""), low) for c in cues)


def line_notes(text, element, visit_date):
    notes = []
    if not has_cue(text, element["cues"]):
        notes.append("no expected word for this item")
    if DOUBT.search(text.replace("\u2019", "'")):
        notes.append("says no/not/due/planned or similar")
    dates = [d for d in map(parse_date, ISO_DATE.findall(text)) if d]
    leading = parse_date(text[:10])
    if not leading:
        notes.append("does not start with a date")
    elif (visit_date - leading).days > 365:
        notes.append("more than a year old")
    elif leading > visit_date:
        notes.append("dated after the visit")
    if len(set(dates)) > 1:
        notes.append("more than one date")
    return notes


def status_for(element, cited):
    flagged = any(notes for _, _, notes in cited)
    if element["kind"] == "visit":
        return "DO AT THE VISIT"
    if element["kind"] == "verify":
        return "ASK AND CHECK"
    if not cited:
        return "OPTIONAL, nothing cited" if element["kind"] == "optional" else "NOTHING CITED"
    return "LINES CITED, CHECK. Some have warnings" if flagged else "LINE CITED, CHECK IT"


def escape(text):
    """Print text as text: no links, images, HTML, strike-through or rules can come alive."""
    safe = re.sub(r"([\\`*_\[\]!|#~=])", r"\\\1", html.escape(str(text), quote=False))
    safe = re.sub(r"(?i)\bwww\.", "www&#8203;.", safe.replace("://", ":&#8203;//"))
    return re.sub(r"^([-+>])", r"\\\1", safe)


def reported_date():
    path = ROOT.resolve() / "out" / RULE_FILE
    if path.is_symlink() or not path.is_file():
        return None, None
    parts = path.read_text(encoding="utf-8", errors="replace").split()
    if len(parts) != 2 or not parse_date(parts[0]) or not parse_date(parts[1]):
        return None, None
    return parts[0], parts[1]


def rule_banner():
    base = (f"Checklist from 42 CFR 410.15, text current to {rules.TEXT_CURRENT_TO} "
            f"(newest amendment {rules.NEWEST_AMENDMENT}).")
    page = f" Official page: {rules.SOURCE_URL}"
    date, checked = reported_date()
    if not date:
        return base + " No online rule check recorded." + page
    warning = ""
    if date > rules.NEWEST_AMENDMENT:
        warning = " **THE RULE MAY HAVE CHANGED. Check the official page before using this checklist.**"
    elif date < rules.NEWEST_AMENDMENT:
        warning = " The reported date is OLDER than the one built in, so this check is not reliable."
    return (f"{base} Online check on {checked}: the AI model reported newest amendment {date}. "
            f"Code did not verify this.{warning}{page}")


def render_clinician(name, kind, date, lines, findings):
    out = [f"# Wellness visit prep: {escape(name)}", "",
           f"{kind.title()} annual wellness visit, {date.isoformat()} (type and date from the chart header).",
           f"chart-version {fingerprint(name)}", "",
           "> An AI model picked chart lines for each item. Code copied them word for word. A cited line does NOT "
           "mean the item is done or met. 'Nothing cited' does NOT mean it is missing from the chart. "
           "Not billing advice, not a medical record, no diagnosis.", "", "> " + rule_banner(), ""]
    for element in rules.CHECKLISTS[kind]:
        cited = findings[element["id"]]
        out += [f"## {element['paragraph']} {element['label']}", "", f"**{status_for(element, cited)}**", "",
                f"Rule text: {REGULATION[kind][element['paragraph']]}", ""]
        for line_id, text, notes in cited:
            note = f" _({'; '.join(notes)})_" if notes else ""
            out.append(f"- {escape(text)} `[{line_id.replace('`', '')}]`{note}")
        out.append("")
    out += [rules.NCD_NOTE, "", "## Definitions in the rule (official wording)", ""]
    for definition in REGULATION["definitions"]:
        out += [definition.replace("\n", "\n\n"), ""]
    if kind == "subsequent":
        out += ["## First-visit wording this visit refers back to (official wording)", ""]
        for paragraph in ("(viii)(A)", "(viii)(B)", "(ix)"):
            out += [REGULATION["first"][paragraph], ""]
    out += ["## Chart lines not cited anywhere", ""]
    used = {line_id for cited in findings.values() for line_id, _, _ in cited}
    out += [f"- {escape(v)} `[{k.replace('`', '')}]`" for k, v in lines.items() if k not in used] or ["- none"]
    return "\n".join(out) + "\n"


def render_patient(date, patient_lines):
    spoken = f"{date:%A}, {date:%B} {date.day}, {date.year}"
    out = ["# Before your wellness visit", "", f"Visit date: {spoken}", "",
           "If you feel very ill, do not wait for this visit. Call your doctor. In an emergency, call 911.", "",
           "This visit is for planning how to stay well. Think about these, or bring them:", ""]
    out += [f"- {text}" for text in rules.PATIENT_PREP]
    out += ["", "They may ask about your mood, your memory, alcohol and drugs.", "",
            "## What you wrote for the visit", "", "No one may have read this yet.", ""]
    out += [f"- {escape(t)}" for t in patient_lines] or ["- Nothing yet. Write down your questions and bring them."]
    return "\n".join(out) + "\n"


def remove_old_pages(chart):
    if chart not in safe_files.listing(ROOT):
        return
    out = ROOT.resolve() / "out"
    if out.is_dir() and not out.is_symlink():
        for page in ("patient", "clinician"):
            path = out / f"{stem(chart)}-{page}.md"
            if path.is_file() or path.is_symlink():
                path.unlink()


def submit_prep(chart, findings):
    remove_old_pages(chart)
    kind, date, lines, patient_lines = load_chart(chart)
    elements = {e["id"]: e for e in rules.CHECKLISTS[kind]}
    if not isinstance(findings, list) or not all(isinstance(f, dict) for f in findings):
        raise ValueError("findings must be a list of {element, sources}")
    picked = {key: [] for key in elements}
    rejected = []
    for finding in findings:
        key, sources = finding.get("element"), finding.get("sources")
        if not isinstance(key, str) or key not in elements:
            rejected.append({"element": str(key), "why": f"not an item for a {kind} visit"})
            continue
        if not isinstance(sources, list):
            rejected.append({"element": key, "why": "sources must be a list of line ids"})
            continue
        for source in sources:
            if not isinstance(source, str) or source not in lines:
                rejected.append({"element": key, "why": f"line does not exist in this chart: {source}. Ids look like {next(iter(lines), chart + ':1')}"})
            elif source not in [s for s, _, _ in picked[key]]:
                if len(picked[key]) >= MAX_CITED:
                    rejected.append({"element": key, "why": f"more than {MAX_CITED} lines"})
                    break
                picked[key].append((source, lines[source], line_notes(lines[source], elements[key], date)))
    safe_files.write_output(ROOT, f"{stem(chart)}-patient.md", render_patient(date, patient_lines))
    clinician = safe_files.write_output(ROOT, f"{stem(chart)}-clinician.md",
                                        render_clinician(chart, kind, date, lines, picked))
    counts = {}
    for key, element in elements.items():
        status = status_for(element, picked[key])
        counts[status] = counts.get(status, 0) + 1
    return {"saved_in": str(clinician.parent), "counts": counts,
            "nothing_cited": [k for k, e in elements.items()
                              if e["kind"] in ("record", "optional") and not picked[k]],
            "rejected": rejected}


def rule_check_question():
    return {"search_exactly_this": rules.RULE_QUESTION,
            "built_in_newest_amendment": rules.NEWEST_AMENDMENT}


def record_rule_check(newest_amendment_date):
    """Save the date the model reports. Only a date is accepted, so no model text can reach a page.
    A newer date is never replaced by an older one, so a warning stays until someone deletes the file."""
    date = parse_date(str(newest_amendment_date))
    today = dt.date.today()
    if not date or date > today or date.isoformat() != str(newest_amendment_date):
        raise ValueError("newest_amendment_date must be a past date as YYYY-MM-DD")
    previous, previous_checked = reported_date()
    keep = max(filter(None, [previous, date.isoformat()]))
    checked = previous_checked if previous == keep and keep != date.isoformat() else today.isoformat()
    safe_files.write_output(ROOT, RULE_FILE, f"{keep} {checked}\n")
    return {"recorded": keep, "rule_may_have_changed": keep > rules.NEWEST_AMENDMENT}


def obj(properties, required):
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


STRING = {"type": "string"}
FINDING = obj({"element": STRING, "sources": {"type": "array", "items": STRING}}, ["element", "sources"])
TOOLS = {
    "list_charts": {"fn": list_charts, "schema": obj({}, []),
                    "description": "List the charts in the folder and which already have a saved prep."},
    "read_chart": {"fn": read_chart, "schema": obj({"name": STRING}, ["name"]),
                   "description": "Read one chart: visit type, checklist for that type, and numbered lines."},
    "submit_prep": {
        "fn": submit_prep, "schema": obj({"chart": STRING, "findings": {"type": "array", "items": FINDING}},
                                         ["chart", "findings"]),
        "description": "For each checklist element, give the ids of the chart lines about it. Ids only, no text. "
                       "The code writes the clinician page and the patient page. Each call replaces them, so always send the complete list."},
    "rule_check_question": {"fn": rule_check_question, "schema": obj({}, []),
                            "description": "The one fixed question to search online to see if the rule changed."},
    "record_rule_check": {
        "fn": record_rule_check,
        "schema": obj({"newest_amendment_date": STRING}, ["newest_amendment_date"]),
        "description": "Record the newest amendment date found by that search."},
}

if __name__ == "__main__":
    serve("wellness-prep", TOOLS)
