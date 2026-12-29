"""Ask Your Data: questions in plain English, answered with SQL you can check."""

import streamlit as st

from askdata import samples
from askdata.assistant import DEFAULT_MODEL, Answer, AssistantError, ask
from askdata.database import MAX_ROWS
from askdata.schema import RULES, TABLES
from askdata.tables import chart_type, to_csv, to_frame

st.set_page_config(page_title="Ask Your Data", page_icon="💬", layout="wide")
st.title("Ask Your Data")
st.write("Ask a question about an online shop in plain English. See the answer, how it was worked out and the SQL behind it.")


def show_answer(answer: Answer, key: str) -> None:
    if answer.status != "answer":
        st.info(answer.message)
        return
    frame = to_frame(answer.result)
    st.write(answer.explanation)
    for assumption in answer.assumptions:
        st.caption(f"Assumption: {assumption}")

    if frame.empty:
        st.info("No rows match this question.")
    elif frame.shape == (1, 1):
        value = frame.iat[0, 0]
        label = frame.columns[0].replace("_", " ").capitalize()
        st.metric(label, f"{value:,}" if isinstance(value, (int, float)) else str(value))
    else:
        kind = chart_type(frame)
        x, y = frame.columns[:2]
        if kind == "line":
            st.line_chart(frame, x=x, y=y)
        elif kind == "bar":
            st.bar_chart(frame, x=x, y=y, horizontal=True, sort=False)
        st.dataframe(frame, hide_index=True)
    if answer.result.truncated:
        st.warning(f"Only the first {MAX_ROWS} rows are shown.")
    if not frame.empty:
        st.download_button("Download CSV", to_csv(frame), "answer.csv", "text/csv", key=f"csv-{key}")
    with st.expander("Show the SQL"):
        st.code(answer.sql, language="sql")
        if answer.corrected:
            st.caption("The first query failed, so the model corrected it using the database's error message.")


def ask_openai(question: str, api_key: str, model: str) -> Answer | None:
    import openai

    history = [(q, a.sql) for q, a in st.session_state["chat"] if a.sql]
    try:
        with st.spinner("Working on it"):
            return ask(openai.OpenAI(api_key=api_key, timeout=60), question, model, history)
    except AssistantError as exc:
        st.error(str(exc))
    except openai.AuthenticationError:
        st.error("OpenAI rejected this API key. Check it and try again.")
    except openai.RateLimitError:
        st.error("OpenAI's rate limit or your account's credit limit was reached.")
    except openai.NotFoundError:
        st.error(f"The model '{model}' is not available to this API key.")
    except openai.APIError as exc:
        st.error(f"OpenAI could not complete the request ({type(exc).__name__}).")
    return None


st.session_state.setdefault("chat", [])

with st.sidebar:
    mode = st.radio("Questions", ["Try the examples", "Ask my own"])
    if mode == "Ask my own":
        api_key = st.text_input("OpenAI API key", type="password")
        model = st.text_input("Model", DEFAULT_MODEL)
        st.caption(
            "Your key stays in this session and is not saved. OpenAI receives your questions and a "
            "description of the tables, but not the query results."
        )
        if st.button("Clear questions"):
            st.session_state["chat"] = []
    else:
        st.caption("These use SQL written by hand and run on the live database. No API key is needed.")
    with st.expander("What is in the data"):
        for table, info in TABLES.items():
            st.markdown(f"**{table}:** {info['about']}  \n{', '.join(info['columns'])}")
    with st.expander("How terms are defined"):
        st.markdown("\n".join(f"- {rule}" for rule in RULES))

if mode == "Try the examples":
    examples = {s["question"]: s for s in samples.load()}
    chosen = st.selectbox("Choose a question", list(examples))
    show_answer(samples.answer(examples[chosen]), "example")
else:
    for index, (question, answer) in enumerate(st.session_state["chat"]):
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            show_answer(answer, str(index))
    if not api_key:
        st.info("Enter your OpenAI API key in the sidebar to ask your own questions.")
    question = st.chat_input("For example: which channel brings in the most repeat customers?",
                             disabled=not (api_key and model), max_chars=500)
    if question:
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            answer = ask_openai(question, api_key, model)
            if answer:
                st.session_state["chat"].append((question, answer))
                show_answer(answer, "new")
