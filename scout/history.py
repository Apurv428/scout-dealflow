"""Monthly stars and pull-request/issue activity per repository, from the public GitHub event archive."""
import csv
import json
import pathlib
from concurrent.futures import ThreadPoolExecutor

from .clickhouse import query

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def orgs():
    uni = json.loads((DATA / "universe.json").read_text())
    labels = [r["github_org"] for r in csv.DictReader(open(DATA / "rounds.csv"))]
    return uni, labels


def fetch(batch, min_stars=100):
    where = " or ".join(f"startsWith(repo_name,'{o}/')" for o in batch)
    names = [r[0] for r in query(
        f"select repo_name from github.repo_events_per_day where event_type='WatchEvent' and ({where}) "
        f"group by repo_name having sum(count)>={min_stars}")]
    if not names:
        return []
    lst = ",".join("'" + n.replace("'", "") + "'" for n in names)
    out = []
    for i in range(0, len(names), 60):
        lst = ",".join("'" + n.replace("'", "") + "'" for n in names[i:i + 60])
        out += query(
            "select repo_name, toStartOfMonth(created_at) m, sumIf(count,event_type='WatchEvent') s, "
            "sumIf(count,event_type in ('PullRequestEvent','IssuesEvent')) a, "
            "minIf(created_at,event_type='WatchEvent') f from github.repo_events_per_day "
            f"where repo_name in ({lst}) and event_type in ('WatchEvent','PullRequestEvent','IssuesEvent') "
            "group by 1,2 order by 1,2 limit 10000")
    return out


def main():
    uni, labels = orgs()
    names = sorted(set(uni) | set(labels))
    batches = [names[i:i + 40] for i in range(0, len(names), 40)]
    with ThreadPoolExecutor(4) as ex:
        rows = [r for part in ex.map(fetch, batches) for r in part]
    with open(DATA / "history.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["repo", "month", "stars", "activity", "first_star_in_month"])
        w.writerows(rows)
    print(len(rows), "repo-months,", len({r[0] for r in rows}), "repositories,",
          len({r[0].split("/")[0] for r in rows}), "organisations")


if __name__ == "__main__":
    main()
