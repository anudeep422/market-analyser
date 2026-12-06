"""Public mode: the same app, shared publicly without the owner's broker login or private storage.

Start it with `streamlit run public_app.py` (or set TT_PUBLIC=1). In public mode:
  * the Paytm Money login and the GitHub-saved journal/rules are switched off (even if secrets exist);
  * buy/sell instructions are shown as neutral readings ("Bullish setup", "All checks pass") with the tested
    results, so visitors make their own decisions — education, not advice;
  * an education-only notice is shown on every page.
"""

from __future__ import annotations

import os

PUBLIC = os.environ.get("TT_PUBLIC") == "1"

# display wording only — the app's logic keeps using the original values
WORDS = {
    "Strong Buy": "Strongly bullish", "Buy": "Bullish", "Sell": "Bearish", "Strong Sell": "Strongly bearish",
    "BUY": "Bullish setup", "SELL": "Bearish setup",
    "BUY OK": "ALL CHECKS PASS", "WAIT": "NOT YET", "DON'T BUY": "CHECKS FAIL",
    "NO PRO SETUP": "NO PRO SETUP TODAY", "NO TRADE": "NO SETUP",
    "Buy around": "Reference price",
}
PAGES = {
    "🚦 Can I buy this?": "🚦 Stock checklist",
    "⭐ Pro signals": "⭐ Pro setups",
    "Buy / Sell signals": "📍 Setup signals",
    "📈 Momentum portfolio": "📈 Momentum research",
}
NOTICE = ("**Education and research only — not investment advice.** Readings show what tested rules see; "
          "they are not recommendations to buy or sell. The author is not a SEBI-registered adviser.")


def say(text: str) -> str:
    """Public wording for a label (unchanged in private mode)."""
    return WORDS.get(text, text) if PUBLIC else text


def page_label(name: str) -> str:
    return PAGES.get(name, name) if PUBLIC else name
