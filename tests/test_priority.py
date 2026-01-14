import pandas as pd

from triage_app.engine.priority import add_priority_score


def test_priority_score_exists_and_is_bounded():
    df = pd.DataFrame(
        [
            {"test_name": "CRP", "value": 12.0, "unit": "mg/L", "ref_low": 0.0, "ref_high": 5.0, "flag": "HIGH", "pct_outside": 50.0},
            {"test_name": "WBC", "value": 7.0, "unit": "10^9/L", "ref_low": 4.0, "ref_high": 11.0, "flag": "NORMAL", "pct_outside": 0.0},
        ]
    )
    out = add_priority_score(df)
    assert "priority" in out.columns
    assert (out["priority"] >= 0).all()
    assert (out["priority"] <= 100).all()
    assert out.loc[0, "priority"] > out.loc[1, "priority"]
