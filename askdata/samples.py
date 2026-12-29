"""Example questions with SQL written by hand, so the app runs without an API key."""

import json
from pathlib import Path

from .assistant import Answer
from .database import run_query

QUESTIONS = Path(__file__).resolve().parent.parent / "evaluation" / "questions.json"


def load() -> list[dict]:
    return [q for q in json.loads(QUESTIONS.read_text(encoding="utf-8")) if q.get("explanation")]


def answer(sample: dict) -> Answer:
    return Answer("answer", sample["sql"], sample["explanation"], result=run_query(sample["sql"]))
