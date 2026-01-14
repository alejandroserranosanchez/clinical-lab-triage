from __future__ import annotations

from typing import List

import pandas as pd

from triage_app.engine.patterns import detect_patterns


DISCLAIMER = (
    "Decision-support summary only. Not a medical diagnosis. "
    "A licensed clinician must interpret results in full clinical context."
)


def generate_summary(df_flagged: pd.DataFrame) -> str:
    abnormal = df_flagged[df_flagged["flag"] != "NORMAL"].copy()
    abnormal = abnormal.sort_values(by=["flag", "pct_outside"], ascending=[True, False])

    lines: List[str] = []
    lines.append("Key findings:")
    if abnormal.empty:
        lines.append("- No out-of-range values detected based on provided reference intervals.")
    else:
        for _, r in abnormal.iterrows():
            lines.append(
                f"- {r['test_name']}: {r['value']} {r['unit']} "
                f"({r['flag']}; ref {r['ref_low']}–{r['ref_high']})"
            )

    patterns = detect_patterns(df_flagged)
    lines.append("")
    lines.append("Detected patterns (non-diagnostic):")
    if not patterns:
        lines.append("- No specific patterns detected from available inputs.")
    else:
        for p in patterns:
            lines.append(f"- {p.title} [{p.severity}] — {p.rationale}")

    lines.append("")
    lines.append("Note:")
    lines.append(f"- {DISCLAIMER}")

    return "\n".join(lines)
