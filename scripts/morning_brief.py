"""Save the morning briefing to reports/morning_brief.json (run by .github/workflows/brief.yml)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import morning_brief as MB  # noqa: E402

if __name__ == "__main__":
    b = MB.build()
    out = ROOT / "reports" / "morning_brief.json"
    out.write_text(json.dumps(b, indent=2, ensure_ascii=False))
    print(json.dumps({k: b[k] for k in ("made_at", "nifty", "mood")}, indent=2))
    print("cues", len(b["cues"]), "news", {k: len(v) for k, v in b["news"].items()})
