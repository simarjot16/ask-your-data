"""Measure how often the model gets the right answer.

    export OPENAI_API_KEY=...
    python -m evaluation.run

Each question makes one or two paid API calls. Answers are judged by the numbers they return,
not by how the SQL is written.
"""

import argparse
import json
from itertools import permutations
from pathlib import Path

from askdata.assistant import DEFAULT_MODEL, AssistantError, ask
from askdata.database import QueryResult, run_query

QUESTIONS = json.loads((Path(__file__).parent / "questions.json").read_text(encoding="utf-8"))


def _cell(value):
    return round(float(value), 1) if isinstance(value, (int, float)) else str(value).strip().casefold()


def same_result(expected: QueryResult, actual: QueryResult) -> bool:
    """True if the expected columns appear in the answer, in any order and under any name."""
    width = len(expected.columns)
    if len(expected.rows) != len(actual.rows) or not width <= len(actual.columns) <= 6:
        return False
    target = sorted((tuple(map(_cell, row)) for row in expected.rows), key=repr)
    rows = [tuple(map(_cell, row)) for row in actual.rows]
    return any(
        sorted((tuple(row[i] for i in order) for row in rows), key=repr) == target
        for order in permutations(range(len(actual.columns)), width)
    )


def main() -> None:
    import openai

    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=DEFAULT_MODEL)
    model = parser.parse_args().model
    client = openai.OpenAI(timeout=60)

    correct = 0
    for item in QUESTIONS:
        try:
            answer = ask(client, item["question"], model)
            passed = answer.status == item["status"]
            if passed and item["status"] == "answer":
                passed = same_result(run_query(item["sql"]), answer.result)
            detail = answer.sql or f"{answer.status}: {answer.message}"
        except AssistantError as exc:
            passed, detail = False, str(exc)
        correct += passed
        print(f"{'PASS' if passed else 'FAIL'}  {item['question']}")
        if not passed:
            print(f"      expected {item['status']}, got: {detail}\n")
    print(f"\n{correct} of {len(QUESTIONS)} correct with {model}")


if __name__ == "__main__":
    main()
