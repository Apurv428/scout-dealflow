"""Second variant: worldwide risers, filtered to India-linked teams by commit time zone."""
import csv
import json
from concurrent.futures import ThreadPoolExecutor

from .clickhouse import query
from .history import DATA, ROOT
from .timezone import ist_share

DEPTH, SHARE = 500, 0.25
QUARTERS = [(y, q) for y in range(2019, 2027) for q in (1, 2, 3, 4) if (y, q) <= (2026, 1)]
MAIN_REPO = {"hasura": "hasura/graphql-engine", "rudderlabs": "rudderlabs/rudder-server", "chatwoot": "chatwoot/chatwoot",
             "appsmithorg": "appsmithorg/appsmith", "hoppscotch": "hoppscotch/hoppscotch", "ToolJet": "ToolJet/ToolJet",
             "SigNoz": "SigNoz/signoz", "makeplane": "makeplane/plane", "ComposioHQ": "ComposioHQ/composio",
             "Portkey-AI": "Portkey-AI/gateway", "openobserve": "openobserve/openobserve", "keploy": "keploy/keploy"}


def bounds(y, q):
    s = f"{y}-{3 * q - 2:02d}-01"
    e = f"{y + (q == 4)}-{1 if q == 4 else 3 * q + 1:02d}-01"
    return s, e


def risers(y, q):
    """Young repositories in order of new stars that quarter."""
    s, e = bounds(y, q)
    rows = query("select repo_name, sum(count) c from github.repo_events_per_day where event_type='WatchEvent' "
                 f"and created_at>='{s}' and created_at<'{e}' group by repo_name order by c desc, repo_name limit 4000")
    first = {}
    names = [r[0].replace("'", "") for r in rows]
    for i in range(0, len(names), 500):
        lst = ",".join(f"'{n}'" for n in names[i:i + 500])
        first |= dict(query("select repo_name, min(created_at) from github.repo_events_per_day where "
                            f"event_type='WatchEvent' and repo_name in ({lst}) group by repo_name"))
    cut = f"{int(e[:4]) - 2}-{e[5:]}"
    return [{"repo": n, "new_stars": int(c)} for n, c in rows if first.get(n, "0") >= cut]


def main():
    lists = {}
    for y, q in QUARTERS:
        lists[f"{y}Q{q}"] = risers(y, q)
        print(y, q, len(lists[f"{y}Q{q}"]), flush=True)
    low = {k: {r["repo"].lower(): i + 1 for i, r in enumerate(v)} for k, v in lists.items()}
    rows = []
    for r in csv.DictReader(open(DATA / "rounds.csv")):
        repo, hit = MAIN_REPO[r["github_org"]], None
        for y, q in QUARTERS:
            end = bounds(y, q)[1]
            rank = low[f"{y}Q{q}"].get(repo.lower())
            if rank and rank <= DEPTH and end <= r["announced"]:
                tz = ist_share(repo, end)
                if tz and tz["share"] >= SHARE:
                    lead = (int(r["announced"][:4]) - int(end[:4])) * 12 + int(r["announced"][5:7]) - int(end[5:7])
                    hit = {"quarter": f"{y}Q{q}", "world_rank": rank, "ist_share": tz["share"], "lead_months": lead}
                    break
        best = min((low[f"{y}Q{q}"].get(repo.lower(), 9999), f"{y}Q{q}") for y, q in QUARTERS if bounds(y, q)[1] <= r["announced"])
        rows.append({"company": r["company"], "announced": r["announced"], "best_rank_before": best,
                     "share_now": (ist_share(repo) or {}).get("share"), "caught": hit})
        print(rows[-1], flush=True)
    recent = [f"{y}Q{q}" for y, q in QUARTERS[-4:]]
    todo = sorted({r["repo"] for k in recent for r in lists[k][:DEPTH]})
    print("checking", len(todo), "recent projects", flush=True)
    with ThreadPoolExecutor(6) as ex:
        tz = dict(zip(todo, ex.map(ist_share, todo)))
    found = {k: v for k, v in tz.items() if v and v["share"] >= SHARE and v["commits"] >= 20}
    out = {"rows": rows, "caught": sum(bool(r["caught"]) for r in rows), "recent_quarters": recent,
           "recent_checked": len(todo), "recent_unreadable": sum(v is None for v in tz.values()),
           "recent_india_linked": dict(sorted(found.items(), key=lambda x: -x[1]["share"]))}
    (ROOT / "output" / "worldwide.json").write_text(json.dumps(out, indent=1))
    print("caught", out["caught"], "of", len(rows), "| recent India-linked", len(found), "of", len(todo),
          "| unreadable", out["recent_unreadable"])


if __name__ == "__main__":
    main()
