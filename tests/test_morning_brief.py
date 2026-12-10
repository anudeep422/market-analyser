import pandas as pd
import morning_brief as MB

RSS = """<rss><channel>
<item><title>Sensex, Nifty fall as Fed hike hits IT stocks - Some Paper</title><source>Some Paper</source>
<link>https://x/1</link><pubDate>Thu, 10 Dec 2026 04:00:00 GMT</pubDate></item>
<item><title>Asian markets rally after Wall Street rebound - Wire</title><source>Wire</source>
<link>https://x/2</link><pubDate>Thu, 10 Dec 2026 05:00:00 GMT</pubDate></item>
<item><title>Asian markets rally after Wall Street rebound - Wire</title><source>Wire</source>
<link>https://x/3</link><pubDate>Thu, 10 Dec 2026 05:00:00 GMT</pubDate></item>
</channel></rss>"""


def test_tag():
    assert MB.tag("Nifty crashes as Fed signals rate hike")[0] == "negative"
    assert MB.tag("Sensex rallies on FII buying")[0] == "positive"
    assert MB.tag("RBI policy meeting today")[0] == "neutral"


def test_parse_feed_strips_source_dedupes_and_sorts():
    r = MB.parse_feed(RSS)
    assert [x["title"] for x in r] == ["Asian markets rally after Wall Street rebound",
                                       "Sensex, Nifty fall as Fed hike hits IT stocks"]
    assert r[0]["mood"] == "positive" and r[1]["mood"] == "negative" and r[0]["time"] == "10 Dec 10:30"


def test_nifty_levels():
    idx = pd.bdate_range("2026-08-01", periods=80)
    d = pd.DataFrame({"Open": 100.0, "High": 101.0, "Low": 99.0, "Close": 100.0}, index=idx)
    d.iloc[-1] = [100, 102, 98, 101]
    lv = MB.nifty_levels(d)
    assert lv["pivot"] == 100.33 and lv["r1"] == 102.67 and lv["s1"] == 98.67
    assert lv["cpr_low"] <= lv["pivot"] <= lv["cpr_high"] and lv["cpr_pct"] is not None


def test_mood_summary():
    cues = [{"effect": "negative"}] * 4
    assert MB.mood_summary(cues, {"India": []})["label"] == "negative"
    assert MB.mood_summary([], {"India": []})["label"] == "mixed"
