# Wellness Prep

**The chart stays. The rules come in.** Prepares US Medicare Annual Wellness Visits on your own machine. A local model points at chart lines. Plain code picks the checklist, copies the lines and writes two pages: a prep sheet for the clinician and a plain "before your visit" page for the patient. Neither page contains model-written text.

**A demo, not a medical or billing product. Made-up data only.**

## Install on Linux

> Status, 2 December 2026: the tests pass on a Mac. No Portable Computer run of Wellness Prep has happened yet. On the author's Dell GB10 (Ubuntu 26.04.1) the app said on-device models were unavailable because GPU memory capacity could not be determined, so no local model could run there. The steps below follow Perplexity's help pages and have NOT been run.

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
5. Skill: upload `skill/wellness-prep/SKILL.md` if your app has a Skills page (Perplexity's help pages do not describe one).

## Install on Windows (Dell Pro Max 16 Plus)

> Status, 2 December 2026: the tests pass on a Mac. Not yet run on Windows and not yet run in Portable Computer. This section will say what happened once the author has done a run.

1. In the Perplexity app, sign in, then in Settings > Local Inference download PPLX 27B. When the card shows Ready, pick PPLX 27B under Local in the model menu. Local tools are used only in Local mode.
2. Install Python 3 from python.org, or with `winget install -e --id Python.Python.3.13`. Open a new PowerShell window afterwards.
3. Get this repo (Git, or GitHub's Download ZIP), open PowerShell in its folder and run the tests:

```powershell
python -m unittest discover -s tests
```

4. Find the full path to Python (the app needs a full path, it does not search PATH):

```powershell
python -c "import sys; print(sys.executable)"
```

5. Menu > Settings > MCP servers > Add server > Local (stdio). Name: `wellness-prep`. Command: the path from step 4. Argument: the full path to `server.py`. Press Test, then Add.
6. Skills: Perplexity's help pages do not describe adding a `SKILL.md`. If your app has a Skills page, upload `skill/wellness-prep/SKILL.md`. Without it, the prompt below does the job.

## Try it without Portable Computer

On Windows use `python` in place of `python3`.

```bash
python3 tools/smoke_test.py
```

It writes `visit-a-txt-clinician.md` and `visit-a-txt-patient.md` in `demo/charts/out/`, with nothing rejected. With a model, which lines get picked will differ.

## Run

Before each run, stop any old server process so Portable Computer starts a fresh one. On Windows: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`, then `Stop-Process -Id <its id>`.

In a new Local chat with PPLX 27B, ask: `Use only the Wellness Prep tools to prepare the wellness visits for all charts in the folder. Do not search the web. Do not write or add any text to the pages. Tell me which charts were prepared, the counts, and where the pages are.`

Optional online rule check, only if you allow a search (it leaves the machine, see below): `First check online whether the rule changed`

The two sample charts are invented. Pages are saved in `demo/charts/out/`. What the model picks differs between runs and models.

**Overnight:** Perplexity says Portable Computer can run scheduled tasks on the device. I have not set one up or tested it.

## Chart format

Plain UTF-8 text. Two header lines, `Visit type: first` or `Visit type: subsequent`, and `Visit date: YYYY-MM-DD`. One fact per line, starting with its date. Outside the patient section, a line starting with `# ` (hash and space) is a comment. Inside it, every other line is copied. If you put the end line too low, clinician notes above it will reach the patient page: check the patient page. Only text between `## From the patient` and `## End of patient section` is copied to the patient page, so put only the patient's own words there. Any other `##` line, any `#` line inside the patient section, or a missing end line, stops the run. Old pages for that chart are removed first. There is no EMR connection.

## How it works

- The visit type and date come from the chart header. Code chooses the checklist (14 rows for a first visit, 12 for a later one). Every row is always shown, with the official wording of that item under it, plus all the rule's definitions at the end.
- The official wording in `regulation.json` was extracted from the eCFR by `tools/make_regulation.py` (run from the repo folder with `python3 tools/make_regulation.py`. It needs a network connection. The demo does not).
- The model sends only item names and line ids. Code copies the lines word for word.
- Items the rule asks to be done at the visit show `DO AT THE VISIT`. Opioid review always shows `ASK AND CHECK`. No status ever says done or met.
- Cited lines get warnings for some words (such as no, not, deferred, ordered, cancelled, planned), a missing, old or future leading date, a second date, or no expected word. A line without a warning can still mean the opposite.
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

The tool makes no network calls. The run prompt above does not use the rule check. If you allow it anyway, Perplexity performs a cloud search with one fixed question and that question holds no chart content. The skill tells the model to send only the fixed question, before reading any chart. **The tool cannot enforce this.** Read Portable Computer's approval prompt and decline anything containing chart content.

Local MCP servers run outside Portable Computer's sandbox. This one reads `.txt` and `.md` files directly inside its folder, and writes only to `out/` there.

Built with AI coding help. Apache 2.0.
