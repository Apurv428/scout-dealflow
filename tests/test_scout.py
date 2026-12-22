import csv
import datetime as dt
import json

from scout import backtest as b
from scout.diligence import concentration
from scout.history import DATA, ROOT
from scout.live import looks_like_product, windows
from scout.timezone import parse
from scout.triage import check, triage
from scout.worldwide import bounds


def test_backtest_cannot_see_the_future():
    t = b.midx("2024-03")
    past = {"a/x": {t - 1: (150, 2), t: (50, 1)}}
    future = {"a/x": {**past["a/x"], t + 1: (99999, 500)}}
    assert b.candidates(past, t) == b.candidates(future, t)


def test_filters():
    t = b.midx("2024-03")
    assert not b.candidates({"a/x": {t: (99, 5)}}, t)              # too few stars
    assert not b.candidates({"a/x": {t: (500, 0)}}, t)             # no activity
    assert not b.candidates({"a/x": {t - 24: (500, 1), t: (1, 1)}}, t)  # too old
    assert b.candidates({"a/x": {t - 23: (500, 1), t: (1, 1)}}, t)


def test_month_index_roundtrip():
    assert b.label(b.midx("2024-12")) == "2024-12" and b.midx("2025-01") - b.midx("2024-12") == 1


def test_timezone_ignores_bots_and_later_commits():
    log = "2024-01-02|+0530|A <a@x>\n2024-01-03|+0000|dependabot[bot] <d@x>\n2024-09-01|-0700|B <b@x>"
    assert dict(parse(log, "2024-06-30")) == {"+0530": 1}
    assert sum(parse(log).values()) == 2


def test_quarter_bounds():
    assert bounds(2025, 4) == ("2025-10-01", "2026-01-01") and bounds(2026, 1) == ("2026-01-01", "2026-04-01")


def test_windows_do_not_overlap():
    w = list(windows(dt.date(2026, 12, 22), 18))
    assert len(w) == 18 and all(a[0] > c[1] for a, c in zip(w, w[1:]))


def test_lists_and_courses_are_dropped():
    r = {"name": "awesome-x", "description": "curated list", "topics": [], "language": "Python"}
    assert not looks_like_product(r) and looks_like_product({**r, "name": "db", "description": "graph database"})


def test_triage_rejects_invented_numbers():
    ev = json.dumps({"repo": "a/x", "stars": "6446"})
    ok = '{"label":"company","reason":"6446 stars and a homepage","question":"Who pays?"}'
    assert check(ok, ev)["label"] == "company"
    assert check(ok.replace("6446 stars", "$2M ARR"), ev) is None and check("no json", ev) is None
    assert triage([{"repo": "a/x"}], ask=lambda p: ok)[0]["label"] == "unclear"


def test_concentration():
    c = concentration("2026-12-01|+0530|A\n2026-12-01|+0530|A\n2026-12-02|+0530|B\n2020-01-01|+0530|C", "2026-10-01")
    assert c == {"commits_90d": 3, "authors_90d": 2, "top_author_share": 0.67}


def test_published_results_match_the_outcome_list():
    w = json.loads((ROOT / "output" / "worldwide.json").read_text())
    rounds = list(csv.DictReader(open(DATA / "rounds.csv")))
    assert [r["company"] for r in w["rows"]] == [r["company"] for r in rounds]
    assert w["caught"] == sum(bool(r["caught"]) for r in w["rows"])
    assert all(r["caught"]["lead_months"] > 0 for r in w["rows"] if r["caught"])
