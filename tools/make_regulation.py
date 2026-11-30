"""Builds regulation.json from the official eCFR text, so no rule wording is typed by hand."""
import html, json, re, urllib.request, gzip
url = "https://www.ecfr.gov/api/versioner/v1/full/2026-11-25/title-42.xml?part=410&section=410.15"
raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "regulation-check", "Accept-Encoding": "gzip"}), timeout=60).read()
xml = (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode()
text = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</(P|HEAD|CITA|FP)>", "\n", xml)))
lines = [l.strip() for l in text.splitlines() if l.strip()]
HEADS = {"first": "First annual wellness visit providing", "subsequent": "Subsequent annual wellness visit providing"}
def block(start):
    i = next(n for n, l in enumerate(lines) if l.startswith(start) and "means" in l)
    out = [lines[i]]
    for l in lines[i + 1:]:
        if not re.match(r"^\([ivxlA-F]+\)", l):
            break
        out.append(l)
    return out
def elements(start):
    result, roman = {}, None
    for l in block(start)[1:]:
        m = re.match(r"^\(([A-F])\)", l)
        if m:
            result[f"({roman})({m.group(1)})"] = result[f"({roman})"] + " " + l
        else:
            roman = re.match(r"^\(([ivxl]+)\)", l).group(1)
            result[f"({roman})"] = l
    return result
definitions = []
for name in ["Health risk assessment means", "Review of the individual's functional ability", "Detection of any cognitive impairment", "Cognitive impairment", "A review of any current opioid prescriptions"]:
    try:
        definitions.append("\n".join(block(name)))
    except StopIteration:
        pass
first_i = next(n for n, l in enumerate(lines) if l.startswith("(a)"))
last = next((n for n, l in enumerate(lines) if n > first_i and l.startswith("(b)")), len(lines))
skip = set(block(HEADS["first"])) | set(block(HEADS["subsequent"]))
definitions = ["\n".join(l for l in lines[first_i:last] if l not in skip)]
data = {"url": url, "first": elements(HEADS["first"]), "subsequent": elements(HEADS["subsequent"]), "definitions": definitions}
json.dump(data, open("regulation.json", "w"), ensure_ascii=False, indent=1)
print({k: len(data[k]) for k in ("first", "subsequent", "definitions")})
print("\n".join(d.split("\n")[0][:110] for d in definitions))
print("\n".join(l[:110] for l in lines if "opioid" in l.lower() or "cognitive impairment" in l.lower() and "means" in l))
