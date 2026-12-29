"""Prepare results for display."""

import re

import pandas as pd

from .database import QueryResult

DATE = re.compile(r"\d{4}-\d{2}(-\d{2})?")


def to_frame(result: QueryResult) -> pd.DataFrame:
    # Two columns can share a name in SQL, but not in a table on screen.
    names: list[str] = []
    for column in result.columns:
        name, n = column, 2
        while name in names:
            name, n = f"{column}_{n}", n + 1
        names.append(name)
    return pd.DataFrame(result.rows, columns=names)


def chart_type(frame: pd.DataFrame) -> str | None:
    """Return "line", "bar" or None. Charts need one label column and one number column."""
    if frame.shape[1] != 2 or not 2 <= len(frame) <= 60:
        return None
    labels, values = frame.iloc[:, 0], frame.iloc[:, 1]
    if pd.api.types.is_numeric_dtype(labels) or not pd.api.types.is_numeric_dtype(values):
        return None
    if labels.isna().any() or labels.duplicated().any():
        return None
    return "line" if all(DATE.fullmatch(str(label)) for label in labels) else "bar"


def to_csv(frame: pd.DataFrame) -> bytes:
    """Stop spreadsheet apps from running text as a formula, and keep symbols readable in Excel."""
    def safe(value):
        return "'" + value if isinstance(value, str) and value.startswith(("=", "+", "-", "@")) else value

    return frame.map(safe).to_csv(index=False).encode("utf-8-sig")
