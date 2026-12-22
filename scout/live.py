"""Live watchlist: young, fast-rising projects worldwide whose commits point to a team in India.

Star counts come from GitHub's search API, because the public event archive has been thinning out since mid-2026.
"""
import csv
import datetime as dt
import json
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from .history import DATA, ROOT
from .timezone import ist_share

MONTHS, PER_MONTH, SHARE, MIN_COMMITS = 18, 80, 0.25, 50
NOT_PRODUCT = re.compile(r"\bawesome\b|curated|roadmap|interview|tutorial|course|cheat ?sheet|learn(ing)? |guide\b|"
                         r"dotfiles|collection of|list of|prompts?\b.*(collection|library)|handbook|wallpaper", re.I)


def get(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "scout", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(10 * (k + 1))


def windows(today, months=MONTHS):
    y, m = today.year, today.month
    for _ in range(months):
        start = dt.date(y, m, 1)
        end = min(today, (start + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1))
        yield start, end
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)


def search(today):
    out = []
    for start, end in windows(today):
        q = f"created:{start}..{end} stars:>=100 fork:false archived:false"
        d = get("https://api.github.com/search/repositories?" + urllib.parse.urlencode(
            {"q": q, "sort": "stars", "order": "desc", "per_page": PER_MONTH}))
        out += d["items"]
        time.sleep(2.2)
    return out


def looks_like_product(r):
    text = " ".join([r["name"], r["description"] or "", " ".join(r.get("topics") or [])])
    return bool(r["language"]) and not NOT_PRODUCT.search(text)


def hn_points(repo):
    d = get("https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode(
        {"query": f"github.com/{repo}", "restrictSearchableAttributes": "url", "tags": "story", "hitsPerPage": 20}))
    return sum(h.get("points") or 0 for h in d["hits"])


def score(r, tz, today):
    age = max(1.0, (today - dt.date.fromisoformat(r["created_at"][:10])).days / 30.4)
    return {"repo": r["full_name"], "owner_type": r["owner"]["type"], "created": r["created_at"][:10],
            "stars": r["stargazers_count"], "stars_per_month": round(r["stargazers_count"] / age),
            "forks": r["forks_count"], "language": r["language"], "ist_share": tz["share"], "commits": tz["commits"],
            "homepage": r["homepage"] or "", "description": (r["description"] or "").strip()[:200]}


def main():
    today = dt.date.today()
    found = [r for r in search(today) if looks_like_product(r)]
    fresh = [r for r in found if (today - dt.date.fromisoformat(r["pushed_at"][:10])).days <= 30]
    print(len(found), "product-like,", len(fresh), "active in the last 30 days", flush=True)
    with ThreadPoolExecutor(6) as ex:
        tz = list(ex.map(lambda r: ist_share(r["full_name"]), fresh))
    rows = [score(r, z, today) for r, z in zip(fresh, tz) if z and z["share"] >= SHARE and z["commits"] >= MIN_COMMITS]
    rows.sort(key=lambda r: -r["stars_per_month"])
    prev = {r["repo"] for r in csv.DictReader(open(DATA / "watchlist.csv"))} if (DATA / "watchlist.csv").exists() else set()
    for r in rows:
        r["hn_points"] = hn_points(r["repo"])
        r["new"] = "yes" if prev and r["repo"] not in prev else ""
    if not rows:
        raise SystemExit("no rows: refusing to overwrite the watchlist")
    with open(DATA / "watchlist.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    md = [f"# Watchlist, {today}", "", f"{len(fresh)} active young projects checked worldwide; {len(rows)} look India-linked.", "",
          "| # | Project | Stars | Stars/month | +05:30 commits | HN points | New | What it is |", "|--|--|--|--|--|--|--|--|"]
    for i, r in enumerate(rows, 1):
        desc = r["description"].replace("|", "/")
        md.append(f"| {i} | [{r['repo']}](https://github.com/{r['repo']}) | {r['stars']:,} | {r['stars_per_month']:,} | "
                  f"{r['ist_share']:.0%} | {r['hn_points']} | {r['new']} | {desc} |")
    (ROOT / "output" / "watchlist.md").write_text("\n".join(md) + "\n")
    print(len(rows), "on the watchlist;", sum(z is None for z in tz), "unreadable")


if __name__ == "__main__":
    main()
