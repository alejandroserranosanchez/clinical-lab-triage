# src/triage_app/io/loaders.py

from __future__ import annotations

from typing import Iterable

import pandas as pd


REQUIRED_COLUMNS: tuple[str, ...] = ("test_name", "value", "unit", "ref_low", "ref_high")


class LabDataError(ValueError):
    """Raised when uploaded lab data is missing required columns or is malformed."""


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    # Trim whitespace and standardize column names
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df


def _ensure_required_columns(df: pd.DataFrame, required: Iterable[str]) -> None:
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise LabDataError(
            f"Missing required columns: {missing}. "
            f"Expected columns: {list(required)}"
        )


def _coerce_numeric(df: pd.DataFrame, cols: Iterable[str]) -> pd.DataFrame:
    df = df.copy()
    for c in cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def load_lab_csv(file_obj) -> pd.DataFrame:
    """
    Load a lab panel CSV into a validated DataFrame.

    Expected columns (case-insensitive):
      - test_name (string)
      - value (numeric)
      - unit (string)
      - ref_low (numeric)
      - ref_high (numeric)
    """
    try:
        df = pd.read_csv(file_obj)
    except Exception as e:
        raise LabDataError(f"Could not read CSV: {e}") from e

    df = _normalize_columns(df)
    _ensure_required_columns(df, REQUIRED_COLUMNS)

    # Clean strings
    df["test_name"] = df["test_name"].astype(str).str.strip()
    df["unit"] = df["unit"].astype(str).str.strip()

    # Convert numeric columns; invalid numbers become NaN
    df = _coerce_numeric(df, cols=("value", "ref_low", "ref_high"))

    # Basic sanity checks
    if df["test_name"].eq("").any():
        raise LabDataError("Some rows have empty test_name.")
    if df[["value", "ref_low", "ref_high"]].isna().any().any():
        bad_rows = df[df[["value", "ref_low", "ref_high"]].isna().any(axis=1)]
        raise LabDataError(
            "Some rows have non-numeric or missing value/ref_low/ref_high. "
            f"Fix these rows:\n{bad_rows.to_string(index=False)}"
        )
    if (df["ref_low"] > df["ref_high"]).any():
        bad_rows = df[df["ref_low"] > df["ref_high"]]
        raise LabDataError(
            "Some rows have ref_low > ref_high. "
            f"Fix these rows:\n{bad_rows.to_string(index=False)}"
        )

    return df
