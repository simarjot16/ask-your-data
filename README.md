# Ask Your Data

Ask a database questions in plain English. See the answer, how it was worked out and the SQL behind it.

It works as a web app, and as an MCP server that lets AI apps such as Claude query the same data safely.

## What it does

- Answers questions with a chart, a table and a plain explanation
- Uses one agreed definition for terms such as revenue and return rate
- Asks when a question is unclear, and says so when the data has no answer
- Corrects its own SQL once if the database rejects it
- Handles follow-up questions
- Never sends query results to OpenAI in the web app

## Try it

Use Python 3.12.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

**Try the examples** needs no API key. It uses SQL written by hand, run on the live database. **Ask my own** needs an OpenAI API key, entered in the sidebar. The key stays in your session and is not saved.

## How it stays safe

The app does not trust the SQL a model writes, or rely on the prompt to keep it safe. SQLite enforces the rules in `askdata/database.py`:

| Risk | Protection |
|---|---|
| Changing or deleting data | The file opens read-only, and only SELECT is allowed |
| Reading personal data | Customer emails are blocked, including inside subqueries |
| Slow queries | Stopped after 5 seconds |
| Very large results | Limited to 500 rows |
| Risky functions | Only functions on an approved list can run |

## Use it from an AI app

`mcp_server.py` offers two read-only tools, `describe_database` and `run_query`. Add this to your MCP client's settings, with your own paths:

```json
{
  "mcpServers": {
    "ask-your-data": {
      "command": "/path/to/ask-your-data/.venv/bin/python",
      "args": ["/path/to/ask-your-data/mcp_server.py"]
    }
  }
}
```

The AI app you connect does see the query results.

## Check the accuracy

`evaluation/questions.json` holds 20 questions: 15 with known answers and 5 the app should decline or ask about. Answers are judged by the numbers they return, not by how the SQL is written.

```bash
export OPENAI_API_KEY=...
python -m evaluation.run
```

This makes about 20 paid API calls.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests use a stand-in for OpenAI, so they cost nothing to run.

## The data

The shop, its customers and its sales are fictional. `scripts/make_database.py` creates the same database every time.

## Limitations

- A query can run and still answer the wrong question. Check the explanation and SQL before relying on a number.
- It is built for one SQLite database. Another database needs its own table descriptions, business rules and access controls. On a server database, use a read-only account.
- Names are visible in results. Only emails are blocked.
