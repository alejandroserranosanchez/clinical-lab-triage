
from __future__ import annotations

from dataclasses import dataclass
import pandas as pd


@dataclass(frozen=True)
class QualityIssue:
    level: str  # "info" | "warning" | "error"
    message: str


def run_quality_checks(df: pd.DataFrame) -> list[QualityIssue]:
    issues: list[QualityIssue] = []

    # Missing core fields (should mostly be blocked by loaders, but double-check)
    for col in ["test_name", "value", "unit", "ref_low", "ref_high"]:
        if col in df.columns and df[col].isna().any():
            issues.append(QualityIssue("warning", f"Missing values detected in column '{col}'."))

    # Duplicate test names (very common in exports)
    if "test_name" in df.columns:
        dupes = df["test_name"].astype(str).str.strip().duplicated(keep=False)
        if dupes.any():
            dup_names = sorted(set(df.loc[dupes, "test_name"].astype(str).str.strip().tolist()))
            issues.append(
                QualityIssue(
                    "warning",
                    f"Duplicate test_name entries detected: {', '.join(dup_names)}. "
                    "The app may use the first match when extracting pattern values."
                )
            )

    # ref_low > ref_high (data error)
    if {"ref_low", "ref_high"}.issubset(df.columns):
        bad_ref = df["ref_low"] > df["ref_high"]
        if bad_ref.any():
            issues.append(
                QualityIssue(
                    "error",
                    "Some rows have ref_low > ref_high. Reference ranges are invalid; results may be unreliable."
                )
            )

    # Zero-width ranges (ref_low == ref_high) – not always fatal, but suspicious
    if {"ref_low", "ref_high"}.issubset(df.columns):
        zero_width = (df["ref_high"] - df["ref_low"]) == 0
        if zero_width.any():
            issues.append(
                QualityIssue(
                    "info",
                    "Some rows have ref_low == ref_high (zero-width reference interval). "
                    "pct_outside is protected, but the source data may be incorrect."
                )
            )

    # Missing/blank units
    if "unit" in df.columns:
        blank_unit = df["unit"].astype(str).str.strip().eq("")
        if blank_unit.any():
            issues.append(QualityIssue("warning", "Some rows have missing/blank units."))

    return issues
