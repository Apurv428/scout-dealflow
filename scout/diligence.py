"""Evidence pack for one project: attention (stars, Hacker News) next to use (downloads, issues, who writes the code)."""
import datetime as dt
import json
import sys
import urllib.parse
from collections import Counter

from .clickhouse import query
from .live import get, hn_points
from .history import ROOT
from .timezone import BOT, commit_log


def concentration(log, since):
    """Share of recent human commits by the most active author. Only the share is kept, not who it is."""
    c = Counter()
    for line in log.splitlines():
        day, _, author = line.split("|", 2)
        if day >= since and not BOT.search(author):
            c[author] += 1
    n = sum(c.values())
    return {"commits_90d": n, "authors_90d": len(c), "top_author_share": round(max(c.values()) / n, 2) if n else None}


def pypi(package, months=6):
    start = (dt.date.today().replace(day=1) - dt.timedelta(days=31 * months)).replace(day=1)
    return {str(m): int(c) for m, c in query(
        "select toYYYYMM(date) m, sum(count) from pypi.pypi_downloads_per_day where "
        f"project='{package}' and date>='{start}' and date<toStartOfMonth(today()) group by m order by m")}


def pack(repo, package=None, docker=None):
    r = get("https://api.github.com/search/repositories?" + urllib.parse.urlencode({"q": "repo:" + repo}))["items"][0]
    counts = {t: get("https://api.github.com/search/issues?" + urllib.parse.urlencode(
        {"q": f"repo:{repo} type:{t}", "per_page": 1}))["total_count"] for t in ("issue", "pr")}
    since = str(dt.date.today() - dt.timedelta(days=90))
    out = {"repo": repo, "as_of": str(dt.date.today()), "created": r["created_at"][:10], "stars": r["stargazers_count"],
           "forks": r["forks_count"], "license": (r["license"] or {}).get("spdx_id"), "issues": counts["issue"],
           "pull_requests": counts["pr"], "hn_points": hn_points(repo), **concentration(commit_log(repo) or "", since)}
    if package:
        out["pypi_monthly"] = pypi(package)
    if docker:
        out["docker_pulls"] = get(f"https://hub.docker.com/v2/repositories/{docker}")["pull_count"]
    return out


if __name__ == "__main__":
    p = pack(*sys.argv[1:4])
    path = ROOT / "output" / "evidence" / (p["repo"].replace("/", "__") + ".json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(p, indent=1))
    print(json.dumps(p, indent=1))
