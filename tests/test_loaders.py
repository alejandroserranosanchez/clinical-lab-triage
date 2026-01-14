import io

import pytest

from triage_app.io.loaders import LabDataError, load_lab_csv


def test_loader_accepts_valid_csv():
    csv = """test_name,value,unit,ref_low,ref_high
CRP,12.0,mg/L,0.0,5.0
WBC,7.2,10^9/L,4.0,11.0
"""
    file_obj = io.StringIO(csv)
    df = load_lab_csv(file_obj)
    assert len(df) == 2
    assert set(df.columns) >= {"test_name", "value", "unit", "ref_low", "ref_high"}


def test_loader_rejects_missing_columns():
    csv = """test_name,value
CRP,12.0
"""
    file_obj = io.StringIO(csv)
    with pytest.raises(LabDataError):
        load_lab_csv(file_obj)
