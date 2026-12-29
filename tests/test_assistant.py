import json
from types import SimpleNamespace

import pandas as pd
import pytest

from askdata import samples
from askdata.assistant import AssistantError, ask
from askdata.database import QueryResult, run_query
from askdata.tables import chart_type, to_csv, to_frame
from evaluation.run import QUESTIONS, same_result


def reply(status="answer", sql="SELECT COUNT(*) AS orders FROM orders", message=None):
    return json.dumps({"status": status, "sql": sql, "explanation": "Counts orders.", "assumptions": [], "message": message})


def fake_client(*contents, finish_reason="stop", refusal=None):
    calls, queue = [], list(contents)

    def create(**kwargs):
        calls.append(json.loads(json.dumps(kwargs)))
        message = SimpleNamespace(content=queue.pop(0), refusal=refusal)
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=finish_reason)])

    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)), calls=calls)


def test_answer():
    answer = ask(fake_client(reply()), "How many orders?")
    assert answer.result.columns == ["orders"] and not answer.corrected


def test_failed_query_is_corrected_once():
    client = fake_client(reply(sql="SELECT wrong FROM orders"), reply())
    assert ask(client, "How many orders?").corrected
    assert "no such column: wrong" in client.calls[1]["messages"][-1]["content"]


def test_gives_up_after_two_failures():
    client = fake_client(reply(sql="DROP TABLE orders"), reply(sql="DROP TABLE orders"))
    with pytest.raises(AssistantError, match="Only SELECT"):
        ask(client, "Delete everything")
    assert len(client.calls) == 2


def test_clarifying_question_runs_no_sql():
    answer = ask(fake_client(reply("clarify", None, "Best by revenue or by orders?")), "Best customers?")
    assert answer.status == "clarify" and answer.result is None and "revenue" in answer.message


def test_follow_ups_send_earlier_sql_but_no_results():
    client = fake_client(reply())
    ask(client, "And last year?", history=[("Orders by country?", "SELECT 1")])
    sent = client.calls[0]["messages"]
    assert [m["role"] for m in sent] == ["system", "user", "assistant", "user"]
    assert "SELECT 1" in sent[2]["content"]


@pytest.mark.parametrize("client", [
    fake_client("not json"), fake_client(None), fake_client(reply(), finish_reason="length"), fake_client(reply(), refusal="no"),
])
def test_bad_replies_raise_clear_errors(client):
    with pytest.raises(AssistantError):
        ask(client, "How many orders?")


def test_every_example_runs():
    loaded = samples.load()
    assert len(loaded) >= 5
    for sample in loaded:
        assert samples.answer(sample).result.rows


def test_every_expected_answer_runs():
    for item in QUESTIONS:
        if item["status"] == "answer":
            assert run_query(item["sql"]).rows, item["question"]


def test_result_comparison():
    expected = QueryResult(["a", "b"], [("x", 1.0), ("y", 2.0)], False)
    assert same_result(expected, QueryResult(["n", "extra", "k"], [(2, 0, "Y"), (1, 0, "X")], False))
    assert not same_result(expected, QueryResult(["a", "b"], [("x", 2.0), ("y", 1.0)], False))
    assert not same_result(expected, QueryResult(["a", "b"], [("x", 1.0)], False))


def test_display_helpers():
    months = pd.DataFrame({"m": ["2026-01", "2026-02"], "v": [1, 2]})
    assert chart_type(months) == "line"
    assert chart_type(months.assign(m=["a", "b"])) == "bar"
    assert chart_type(months.assign(m=[1, 2])) is None
    assert list(to_frame(QueryResult(["n", "n"], [(1, 2)], False)).columns) == ["n", "n_2"]
    assert b"'=1+1" in to_csv(pd.DataFrame({"a": ["=1+1"]}))
