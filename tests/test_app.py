"""Runs the real Streamlit page. Skipped if Streamlit is not installed."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from askdata import samples  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.mark.parametrize("question", [s["question"] for s in samples.load()])
def test_examples(question):
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.selectbox[0].set_value(question).run()
    assert not app.exception


def test_own_questions_need_a_key():
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.sidebar.radio[0].set_value("Ask my own").run()
    assert not app.exception
    assert app.chat_input[0].disabled
