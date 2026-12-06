import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_public_switch_disables_owner_login_and_storage(monkeypatch):
    monkeypatch.setenv("TT_PUBLIC", "1")
    import paytm
    import public_mode
    import store
    for m in (public_mode, paytm, store):
        importlib.reload(m)
    assert public_mode.PUBLIC
    assert paytm.configured() is False and store.configured() is False
    assert public_mode.say("BUY") == "Bullish setup" and public_mode.say("Strong Sell") == "Strongly bearish"
    assert public_mode.page_label("🚦 Can I buy this?") == "🚦 Stock checklist"
    monkeypatch.delenv("TT_PUBLIC")
    importlib.reload(public_mode)
    assert public_mode.say("BUY") == "BUY" and public_mode.page_label("⭐ Pro signals") == "⭐ Pro signals"
