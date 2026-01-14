# src/triage_app/engine/patterns.py

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pandas as pd


# ---- Clinical thresholds (explicit "magic numbers") ----
HEMOGLOBIN_ANEMIA_THRESHOLD = 12.0
MCV_MICROCYTIC_THRESHOLD = 80.0
FERRITIN_LOW_THRESHOLD = 20.0

CRP_ELEVATED_THRESHOLD = 5.0
CRP_HIGH_THRESHOLD = 50.0
WBC_ELEVATED_THRESHOLD = 11.0
NEUTROPHIL_HIGH_THRESHOLD = 75.0

PLATELET_HIGH_THRESHOLD = 400.0
CREATININE_ELEVATED_THRESHOLD = 1.2
AST_ELEVATED_THRESHOLD = 40.0
ALT_ELEVATED_THRESHOLD = 56.0


@dataclass(frozen=True)
class PatternFinding:
    code: str
    title: str
    severity: str  # "low" | "moderate" | "high"
    rationale: str


def _val(df: pd.DataFrame, name: str) -> Optional[float]:
    """Extract value for a test name (case-insensitive, whitespace-tolerant)."""
    m = df["test_name"].astype(str).str.lower().str.strip() == name.lower().strip()
    if not m.any():
        return None
    matches = df.loc[m, "value"]
    return float(matches.iloc[0])


def detect_patterns(df_flagged: pd.DataFrame) -> list[PatternFinding]:
    findings: list[PatternFinding] = []

    hb = _val(df_flagged, "Hemoglobin")
    mcv = _val(df_flagged, "MCV")
    ferritin = _val(df_flagged, "Ferritin")

    wbc = _val(df_flagged, "WBC")
    neut = _val(df_flagged, "Neutrophils")
    crp = _val(df_flagged, "CRP")

    platelets = _val(df_flagged, "Platelets")
    creat = _val(df_flagged, "Creatinine")
    ast = _val(df_flagged, "AST")
    alt = _val(df_flagged, "ALT")

    # Pattern 1: Microcytic anemia pattern (conservative wording; non-diagnostic)
    if (
        hb is not None
        and mcv is not None
        and hb < HEMOGLOBIN_ANEMIA_THRESHOLD
        and mcv < MCV_MICROCYTIC_THRESHOLD
    ):
        if ferritin is not None and ferritin < FERRITIN_LOW_THRESHOLD:
            findings.append(
                PatternFinding(
                    code="anemia_microcytic_low_ferritin",
                    title="Microcytic anemia pattern with low ferritin",
                    severity="moderate",
                    rationale=(
                        "Low hemoglobin + low MCV + low ferritin suggests an iron-deficiency–like pattern "
                        "(confirm clinically)."
                    ),
                )
            )
        else:
            findings.append(
                PatternFinding(
                    code="anemia_microcytic",
                    title="Microcytic anemia pattern",
                    severity="moderate",
                    rationale="Low hemoglobin + low MCV suggests a microcytic anemia pattern (cause requires clinical correlation).",
                )
            )

    # Pattern 2: Inflammatory/infectious signal (CRP + leukocytosis)
    if (
        crp is not None
        and wbc is not None
        and crp > CRP_ELEVATED_THRESHOLD
        and wbc > WBC_ELEVATED_THRESHOLD
    ):
        sev = "moderate" if crp < CRP_HIGH_THRESHOLD else "high"
        findings.append(
            PatternFinding(
                code="inflammation_crp_wbc",
                title="Inflammatory pattern (CRP elevation with leukocytosis)",
                severity=sev,
                rationale="Elevated CRP with elevated WBC can reflect an inflammatory or infectious process; correlate with symptoms.",
            )
        )
    elif crp is not None and crp > CRP_ELEVATED_THRESHOLD:
        findings.append(
            PatternFinding(
                code="crp_elevated",
                title="CRP elevation",
                severity="low",
                rationale="CRP is above range; interpret in clinical context.",
            )
        )

    # Pattern 3: Neutrophil predominance (often supportive, not diagnostic)
    if neut is not None and neut > NEUTROPHIL_HIGH_THRESHOLD:
        findings.append(
            PatternFinding(
                code="neutrophilia",
                title="Neutrophil predominance",
                severity="low",
                rationale="Neutrophils are elevated; this can accompany inflammatory/infectious processes.",
            )
        )

    # Pattern 4: Thrombocytosis
    if platelets is not None and platelets > PLATELET_HIGH_THRESHOLD:
        findings.append(
            PatternFinding(
                code="thrombocytosis",
                title="Platelet elevation (thrombocytosis)",
                severity="low",
                rationale="Platelets are above range; can be reactive (e.g., inflammation/iron deficiency).",
            )
        )

    # Pattern 5: Mild renal deviation
    if creat is not None and creat > CREATININE_ELEVATED_THRESHOLD:
        findings.append(
            PatternFinding(
                code="creatinine_elevated",
                title="Mild creatinine elevation",
                severity="low",
                rationale="Creatinine is mildly elevated; depends on baseline, hydration, age, and muscle mass.",
            )
        )

    # Pattern 6: Mild transaminitis
    if (ast is not None and ast > AST_ELEVATED_THRESHOLD) or (
        alt is not None and alt > ALT_ELEVATED_THRESHOLD
    ):
        findings.append(
            PatternFinding(
                code="mild_transaminitis",
                title="Mild liver enzyme elevation",
                severity="low",
                rationale="AST/ALT mild elevation is nonspecific; correlate with meds, alcohol, exercise, and repeat if appropriate.",
            )
        )

    return findings
