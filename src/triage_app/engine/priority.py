
from __future__ import annotations

import pandas as pd


# Simple weights (MVP). Later we can tune or make configurable.
FLAG_WEIGHT = {"NORMAL": 0, "LOW": 12, "HIGH": 12}

# Optional: extra points for certain tests (clinical-ish importance)
TEST_IMPORTANCE = {
    "CRP": 8,
    "WBC": 8,
    "Neutrophils": 6,
    "Hemoglobin": 8,
    "Ferritin": 6,
    "Creatinine": 6,
    "AST": 4,
    "ALT": 4,
    "Platelets": 4,
}

def add_priority_score(df_flagged: pd.DataFrame) -> pd.DataFrame:
    """
    Adds a 'priority' score (0-100-ish) to help rank review urgency.
    This is not medical advice; it is a heuristic for demo purposes.
    """
    out = df_flagged.copy()

    # Base from flag
    out["priority"] = out["flag"].map(FLAG_WEIGHT).fillna(0).astype(float)

    # Increase with magnitude of deviation (abs pct_outside)
    # cap to keep scores stable
    magnitude = out["pct_outside"].abs().clip(0, 200)  # cap extreme outliers
    out["priority"] += (magnitude / 200.0) * 40.0  # up to +40

    # Add importance bump for certain tests
    imp = out["test_name"].map(TEST_IMPORTANCE).fillna(0).astype(float)
    out["priority"] += imp

    # Keep it within 0–100
    out["priority"] = out["priority"].clip(0, 100).round(1)

    return out
