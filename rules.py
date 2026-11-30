"""Checklist for the US Medicare Annual Wellness Visit, from 42 CFR 410.15(a).

Source: eCFR, text current to 2026-11-25 when this file was written.
Newest amendment listed there: 90 FR 50007, 2025-11-05.
Labels are short paraphrases. Read the regulation itself before relying on any of them.
This is not billing advice and does not decide whether a visit meets the requirements.

kind:
  record  - look for it in the chart
  visit   - done during the visit; chart lines are background only
  verify  - never conclude from the chart that it does not apply
  optional - at someone's discretion under the regulation
cues: words of which at least one is expected in a cited line.
"""

SOURCE_URL = "https://www.ecfr.gov/current/title-42/section-410.15"
TEXT_CURRENT_TO = "2026-11-25"
NEWEST_AMENDMENT = "2025-11-05"


def item(key, paragraph, kind, label, *cues):
    return {"id": key, "paragraph": paragraph, "kind": kind, "label": label, "cues": cues}


HISTORY = ("history", "surgery", "surgical", "medication", "medicine", "supplement", "mother", "father",
           "sister", "brother", "daughter", "son", "family")
PROVIDERS = ("provider", "supplier", "dr", "doctor", "clinic", "pharmacy", "therapist", "cardiolog", "dentist")
MEASURES = ("weight", "height", "bmi", "waist", "blood pressure", "bp", "pulse", "kg", "lb")
COGNITION = ("cognit", "memory", "forget", "confus")
SUBSTANCE = ("alcohol", "drink", "tobacco", "smok", "drug", "substance", "cannabis", "vap")
OPIOID = ("opioid", "oxycodone", "hydrocodone", "tramadol", "morphine", "fentanyl", "codeine", "buprenorphine",
          "methadone", "hydromorphone", "oxymorphone", "tapentadol", "pain medicine", "prescription")

FIRST = [
    item("hra", "(i)", "record", "Health risk assessment: review it, give it if needed", "health risk assessment", "hra"),
    item("history", "(ii)", "record", "Medical and family history, medicines and supplements", *HISTORY),
    item("providers", "(iii)", "record", "List of current providers and suppliers", *PROVIDERS),
    item("measurements", "(iv)", "visit", "Height, weight, BMI (or waist), blood pressure", *MEASURES),
    item("cognition", "(v)", "visit", "Detection of any cognitive impairment", *COGNITION),
    item("depression", "(vi)", "visit", "Depression risk review", "depress", "mood", "phq"),
    item("function", "(vii)", "visit", "Function and safety: hearing, daily activities, falls, home safety",
         "hearing", "fall", "fell", "home safety", "bath", "dress", "walk", "stairs", "daily activ"),
    item("schedule", "(viii)(A)", "visit", "Written screening schedule for the next 5 to 10 years",
         "screening", "vaccin", "immuni", "schedule"),
    item("risks", "(viii)(B)", "visit", "List of risk factors and conditions, with treatment options",
         "risk", "condition", "problem list"),
    item("advice", "(ix)", "visit", "Personal health advice and referrals", "advice", "referr", "counsel"),
    item("acp", "(x)", "optional", "Advance care planning (patient's choice)",
         "advance care", "advance directive", "living will", "proxy"),
    item("opioids", "(xi)", "verify", "Review of any current opioid prescription", *OPIOID),
    item("substance", "(xii)", "visit", "Screening for possible substance use disorders", *SUBSTANCE),
    item("activity", "(xiii)", "optional", "Physical activity and nutrition risk assessment",
         "physical activity", "nutrition", "diet", "exercise"),
]

SUBSEQUENT = [
    item("hra", "(i)", "record", "Updated health risk assessment: review it", "health risk assessment", "hra"),
    item("history", "(ii)", "record", "Update of medical and family history", *HISTORY),
    item("providers", "(iii)", "record", "Update of current providers and suppliers", *PROVIDERS),
    item("measurements", "(iv)", "visit", "Weight (or waist) and blood pressure", *MEASURES),
    item("cognition", "(v)", "visit", "Detection of any cognitive impairment", *COGNITION),
    item("schedule", "(vi)(A)", "visit", "Update of the written screening schedule",
         "screening", "vaccin", "immuni", "schedule"),
    item("risks", "(vi)(B)", "visit", "Update of the risk factor and condition list",
         "risk", "condition", "problem list"),
    item("advice", "(vii)", "visit", "Personal health advice and referrals", "advice", "referr", "counsel"),
    item("acp", "(viii)", "optional", "Advance care planning (patient's choice)",
         "advance care", "advance directive", "living will", "proxy"),
    item("opioids", "(ix)", "verify", "Review of any current opioid prescription", *OPIOID),
    item("substance", "(x)", "visit", "Screening for possible substance use disorders", *SUBSTANCE),
    item("activity", "(xi)", "optional", "Physical activity and nutrition risk assessment",
         "physical activity", "nutrition", "diet", "exercise"),
]

CHECKLISTS = {"first": FIRST, "subsequent": SUBSEQUENT}
NCD_NOTE = "The regulation also allows further elements added by national coverage determination. Not checked here."

# Fixed wording. The patient page never contains chart findings or model text.
PATIENT_PREP = [
    "A health form. Ask the clinic if you should fill it in first.",
    "All your medicines and supplements, also for pain. Bring the boxes or a list.",
    "Your allergies.",
    "Your health problems, operations and hospital stays.",
    "Health problems of your parents, brothers, sisters and children.",
    "Names of your other doctors, clinics and pharmacies.",
    "What has become harder. Hearing, washing, dressing, walking, falls, things at home.",
    "Only if you wish: what care you would want in the future.",
]

# The only question this tool asks Perplexity to search. It holds no patient data.
RULE_QUESTION = ("What is the date of the newest amendment to 42 CFR 410.15, Medicare Annual Wellness Visit? "
                 "Use ecfr.gov or federalregister.gov.")
