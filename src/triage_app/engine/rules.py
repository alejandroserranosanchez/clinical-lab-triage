# src/triage_app/engine/rules.py

from __future__ import annotations

import pandas as pd


def add_out_of_range_flags(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add flag/delta/pct_outside columns to a lab panel dataframe.

    flag:
      - "LOW" if value < ref_low
      - "HIGH" if value > ref_high
      - "NORMAL" otherwise

    delta: value - midpoint(ref_low, ref_high)

    pct_outside:
      - How far outside the reference interval the value is,
        expressed as a percentage of the interval width.
      - Protected against division-by-zero when ref_low == ref_high.
    """
    out = df.copy()

    low = out["value"] < out["ref_low"]
    high = out["value"] > out["ref_high"]

    out["flag"] = "NORMAL"
    out.loc[low, "flag"] = "LOW"
    out.loc[high, "flag"] = "HIGH"

    midpoint = (out["ref_low"] + out["ref_high"]) / 2.0
    out["delta"] = out["value"] - midpoint

    # Default pct_outside
    out["pct_outside"] = 0.0

    # Reference interval width (protect against ref_low == ref_high)
    range_width = out["ref_high"] - out["ref_low"]
    safe_range = range_width.replace(0, 1)  # avoids division by zero

    # For LOW values: how far below ref_low, relative to interval width
    out.loc[low, "pct_outside"] = (
        (out.loc[low, "value"] - out.loc[low, "ref_low"]) / safe_range.loc[low] * 100.0
    )

    # For HIGH values: how far above ref_high, relative to interval width
    out.loc[high, "pct_outside"] = (
        (out.loc[high, "value"] - out.loc[high, "ref_high"]) / safe_range.loc[high] * 100.0
    )

    return out
