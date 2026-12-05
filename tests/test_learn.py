import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import learn as L  # noqa: E402


def test_term_of_the_day_changes_daily_and_cycles():
    d = date(2026, 12, 6)
    a = L.term_of_the_day(d)
    assert a == L.term_of_the_day(d)                     # same all day
    assert a[0] != L.term_of_the_day(d + timedelta(days=1))[0]
    seen = {L.term_of_the_day(d + timedelta(days=k))[0] for k in range(len(L.TERMS))}
    assert len(seen) == len(L.TERMS)                     # every term appears in one cycle
    assert 1 <= a[3] <= a[4] == len(L.TERMS)


def test_terms_have_text_and_results_rows_run():
    assert all(t and m for t, m, _ in L.TERMS)
    assert isinstance(L.results_rows(), list)
