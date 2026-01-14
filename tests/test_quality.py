import pandas as pd

from triage_app.engine.quality import run_quality_checks


def test_quality_checks_detect_duplicate_test_names():
    df = pd.DataFrame(
        [
            {"test_name": "CRP", "value": 10.0, "unit": "mg/L", "ref_low": 0.0, "ref_high": 5.0},
            {"test_name": "CRP", "value": 12.0, "unit": "mg/L", "ref_low": 0.0, "ref_high": 5.0},
        ]
    )
    issues = run_quality_checks(df)
    assert any("Duplicate test_name" in i.message for i in issues)


def test_quality_checks_detect_invalid_reference_range():
    df = pd.DataFrame(
        [
            {"test_name": "X", "value": 1.0, "unit": "u", "ref_low": 10.0, "ref_high": 5.0},
        ]
    )
    issues = run_quality_checks(df)
    assert any(i.level == "error" for i in issues)
