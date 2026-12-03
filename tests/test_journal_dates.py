"""Regression: the daily scan crashed on pandas 3 when journal.csv already held entry dates
("Invalid value '2026-11-26' for dtype 'str'")."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pro as P  # noqa: E402
from scripts import pro_research as R  # noqa: E402

CSV = """Symbol,Setup,Signal date,Score,Plan entry,Plan stop,Plan target,Status,Entry date,Entry price,Stop (live),Target (live),Exit date,Exit price,Last price,Net %,R,Days
INDIGO,Breakout,2026-11-25,62.0,5720.0,5419.59,6320.82,Open,2026-11-26,5700.0,5399.59,6300.82,,,5625.0,-1.31,-0.25,1.0
"""


def test_update_journal_with_existing_entry_dates(tmp_path, monkeypatch):
    (tmp_path / "journal.csv").write_text(CSV)
    monkeypatch.setattr(R, "JOURNAL", tmp_path / "journal.csv")
    monkeypatch.setattr(R, "REPORTS", tmp_path)
    idx = pd.bdate_range("2026-10-01", "2026-12-02")
    c = 5600 * (1 + np.linspace(0, 0.02, len(idx)))
    df = pd.DataFrame({"Open": c, "High": c * 1.01, "Low": c * 0.99, "Close": c, "Volume": 1e6}, index=idx)
    R.update_journal([], {"INDIGO.NS": df}, P.ProParams())
    j = pd.read_csv(tmp_path / "journal.csv")
    assert len(j) == 1 and j.loc[0, "Entry date"].startswith("2026-11-26")
    assert (tmp_path / "journal_summary.json").exists()
