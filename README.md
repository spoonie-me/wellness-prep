# Wellness Prep

**The chart stays. The rules come in.** Prepares US Medicare Annual Wellness Visits on your own machine. A local model points at chart lines. Plain code picks the checklist, copies the lines and writes two pages: a prep sheet for the clinician and a plain "before your visit" page for the patient. Neither page contains model-written text.

**A demo, not a medical or billing product. Made-up data only.**

## Install on a Dell GB10 (Linux)

> Status, 30 November 2026: the tests run. On a Dell GB10, a test script (not Portable Computer) drove an earlier or current build with the local model `qwen3-coder-next` from start to finish on the sample files. The Portable Computer steps below follow Perplexity's help pages and have NOT been run yet.

1. Install Portable Computer:

```bash
sudo curl -fsSL https://packages.perplexity.ai/perplexity.gpg -o /usr/share/keyrings/perplexity.gpg
echo "deb [signed-by=/usr/share/keyrings/perplexity.gpg] https://packages.perplexity.ai/deb stable main" | sudo tee /etc/apt/sources.list.d/perplexity.list
sudo apt-get update
sudo apt-get install perplexity
```

2. Open Perplexity, sign in, then in Settings > Local Inference download PPLX 27B or Qwen 27B. Select it under Local in the model menu.
3. Get this repo and run the tests. Tested with Python 3.9, 3.13 and 3.14. No packages to install.

```bash
git clone https://github.com/spoonie-me/wellness-prep.git
cd wellness-prep
python3 -m unittest discover -s tests
```

4. Settings > MCP servers > Add server > Local (stdio). Name: `wellness-prep`. Command: `/usr/bin/python3`. Argument: the full path to `server.py`.
   To use your own folder, set the environment variable `WELLNESS_PREP_DIR` to its full path.
5. Add the skill: upload `skill/wellness-prep/SKILL.md`.

## Try it without Portable Computer

```bash
python3 tools/smoke_test.py
```

It writes `visit-a-txt-clinician.md` and `visit-a-txt-patient.md` in `demo/charts/out/`, with nothing rejected. With a model, which lines get picked will differ.

## Run

Ask: `Prepare the wellness visits for all charts in the folder`

Optional, if you allow a search: `First check online whether the rule changed`

The two sample charts are invented. Pages are saved in `demo/charts/out/`. What the model picks differs between runs and models.

**Overnight:** Perplexity says Portable Computer can run scheduled tasks on the device. I have not set one up or tested it.

## Chart format

Plain UTF-8 text. Two header lines, `Visit type: first` or `Visit type: subsequent`, and `Visit date: YYYY-MM-DD`. One fact per line, starting with its date. Outside the patient section, a line starting with `# ` (hash and space) is a comment. Inside it, every other line is copied. If you put the end line too low, clinician notes above it will reach the patient page: check the patient page. Only text between `## From the patient` and `## End of patient section` is copied to the patient page, so put only the patient's own words there. Any other `##` line, any `#` line inside the patient section, or a missing end line, stops the run. Old pages for that chart are removed first. There is no EMR connection.

## How it works

- The visit type and date come from the chart header. Code chooses the checklist (14 rows for a first visit, 12 for a later one). Every row is always shown, with the official wording of that item under it, plus all the rule's definitions at the end.
- The official wording in `regulation.json` was extracted from the eCFR by `tools/make_regulation.py` (run from the repo folder with `python3 tools/make_regulation.py`. It needs a network connection. The demo does not).
- The model sends only item names and line ids. Code copies the lines word for word.
- Items the rule asks to be done at the visit show `DO AT THE VISIT`. Opioid review always shows `ASK AND CHECK`. No status ever says done or met.
- Cited lines get warnings for some words (such as no, not, deferred, ordered, cancelled, planned), a missing or old leading date, a second date, or no expected word. A line without a warning can still mean the opposite.
- The patient page is fixed text plus the lines from the patient section. 

## The rules

Short row labels are my paraphrases. The text under each row is the regulation. Source: https://www.ecfr.gov/current/title-42/section-410.15 (text current to 2026-11-25).

The optional online check asks one fixed question about the amendment date. Only a date can be recorded. Code does not verify it, so it can be wrong. A newer date shows a warning that stays until you delete `out/rule-check.txt`. It never changes the checklist.

## What it cannot do

- It cannot tell whether a requirement is met. A cited line only means the model thought the line was about that item.
- `NOTHING CITED` can mean the model missed it. Read the list of lines not cited.
- The word checks are simple and English only. A line without a warning can still be wrong or off topic.
- It does not check the content of the health risk assessment, depression screening, or any score.
- It does not cover elements added by national coverage determination, billing, codes or eligibility.

## What leaves the machine

"The chart stays" depends on you selecting a local model and declining cloud steps in Portable Computer. I have not verified what Portable Computer itself sends.

The tool makes no network calls. If you allow the rule check, Perplexity performs a search. The skill tells the model to send only the fixed question, before reading any chart. **The tool cannot enforce this.** Read Portable Computer's approval prompt and decline anything containing chart content.

Local MCP servers run outside Portable Computer's sandbox. This one reads `.txt` and `.md` files directly inside its folder, and writes only to `out/` there.

Built with AI coding help. Apache 2.0.
