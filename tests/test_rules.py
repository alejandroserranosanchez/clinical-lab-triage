import pandas as pd

from triage_app.engine.rules import add_out_of_range_flags


def test_add_out_of_range_flags_sets_flag_correctly():
    df = pd.DataFrame(
        [
            {"test_name": "A", "value": 5.0, "unit": "u", "ref_low": 1.0, "ref_high": 10.0},
            {"test_name": "B", "value": 0.5, "unit": "u", "ref_low": 1.0, "ref_high": 10.0},
            {"test_name": "C", "value": 15.0, "unit": "u", "ref_low": 1.0, "ref_high": 10.0},
        ]
    )
    out = add_out_of_range_flags(df)

    assert out.loc[0, "flag"] == "NORMAL"
    assert out.loc[1, "flag"] == "LOW"
    assert out.loc[2, "flag"] == "HIGH"
    assert "delta" in out.columns
    assert "pct_outside" in out.columns


def test_pct_outside_does_not_crash_when_ref_low_equals_ref_high():
    df = pd.DataFrame(
        [
            {"test_name": "A", "value": 10.0, "unit": "u", "ref_low": 5.0, "ref_high": 5.0},
            {"test_name": "B", "value": 4.0, "unit": "u", "ref_low": 5.0, "ref_high": 5.0},
        ]
    )
    out = add_out_of_range_flags(df)
    assert out["pct_outside"].isna().sum() == 0  # no NaNs from divide-by-zero
