"""
A small rule-based FAQ bot for students asking about the placement drive.

Deliberately NOT an LLM call -- this is a transparent, testable keyword/intent
matcher, which makes both of the following easy to demonstrate:

  1. Same intent, two phrasings -- a plain-English question and a Tamil-English
     ("Tanglish") mixed phrasing both route to the SAME intent and answer.
  2. Honest refusal -- if nothing matches confidently, the bot says so and
     points the student to the placement office instead of guessing.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional

from models import Company, Student

OFFICE_MESSAGE = (
    "I'm not confident about that one -- please check with the placement "
    "office directly so you get the correct answer."
)


def _normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[?!.,]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _find_company(query: str, companies: List[Company]) -> Optional[Company]:
    q = query.lower()
    for c in companies:
        if c.name.lower() in q:
            return c
    return None


# Each intent lists English keywords AND Tanglish (Tamil-English mixed)
# keywords/particles that should trigger the same intent. "ku" (to/for),
# "eppo" (when), "enna" (what) are common Tamil postpositions/question
# words that show up mid-sentence in mixed speech.
INTENTS = {
    "deadline": {
        "keywords": [
            "deadline", "last date", "closing date", "due date", "when is",
            "eppo", "mudivu thethi", "mudivu naal", "last naal",
        ],
    },
    "ctc": {
        "keywords": [
            "ctc", "package", "salary", "lpa", "pay", "sambalam",
        ],
    },
    "company_count": {
        "keywords": [
            "how many companies", "total companies", "companies visiting",
            "eth companies", "evlo companies",
        ],
    },
}


def answer_query(query: str, companies: List[Company], students: List[Student]) -> Dict:
    norm = _normalize(query)
    company = _find_company(norm, companies)

    matched_intent = None
    for intent, cfg in INTENTS.items():
        if any(kw in norm for kw in cfg["keywords"]):
            matched_intent = intent
            break

    # --- Change 2: refuse politely instead of guessing -----------------
    if matched_intent is None:
        return {
            "intent": None,
            "answer": OFFICE_MESSAGE,
            "confident": False,
        }

    # --- Change 1: mixed Tamil-English phrasing routes to the same
    # answer as the plain-English phrasing, as long as a company is named.
    if matched_intent == "deadline":
        if company:
            return {
                "intent": "deadline",
                "answer": f"The application deadline for {company.name} is {company.deadline}.",
                "confident": True,
            }
        return {
            "intent": "deadline",
            "answer": "Which company's deadline do you want to know? Please mention the company name.",
            "confident": False,
        }

    if matched_intent == "ctc":
        if company:
            return {
                "intent": "ctc",
                "answer": f"{company.name} is offering {company.ctc} LPA for the {company.role} role.",
                "confident": True,
            }
        return {
            "intent": "ctc",
            "answer": "Which company's package are you asking about? Please mention the company name.",
            "confident": False,
        }

    if matched_intent == "company_count":
        return {
            "intent": "company_count",
            "answer": f"There are {len(companies)} companies currently on the register.",
            "confident": True,
        }

    return {"intent": None, "answer": OFFICE_MESSAGE, "confident": False}