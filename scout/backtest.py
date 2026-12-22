"""Point-in-time backtest of the watchlist rule. See docs/PRE_REGISTRATION.md, written before this ran."""
import csv
import datetime as dt
import json
from collections import defaultdict

from .history import DATA, ROOT, orgs

MAX_AGE, MIN_STARS, TOP = 24, 100, 10


def midx(d):
    return int(d[:4]) * 12 + int(d[5:7]) - 1


def label(i):
    return f"{i // 12}-{i % 12 + 1:02d}"


def load(path=None):
    repos = defaultdict(dict)
    for r in csv.DictReader(open(path or DATA / "history.csv")):
        repos[r["repo"]][midx(r["month"])] = (int(r["stars"]), int(r["activity"]))
    return repos


def candidates(repos, t):
    """Repositories eligible at the end of month t, using only months up to and including t."""
    out = []
    for name, m in repos.items():
        starred = [k for k, v in m.items() if v[0] > 0 and k <= t]
        if not starred:
            continue
        first = min(starred)
        age = t - first + 1
        total = sum(m[k][0] for k in starred)
        active = sum(m.get(k, (0, 0))[1] for k in range(t - 2, t + 1))
        if age > MAX_AGE or total < MIN_STARS or active < 1:
            continue
        recent = sum(m.get(k, (0, 0))[0] for k in range(t - 2, t + 1))
        out.append({"repo": name, "velocity": total / age, "total": total, "recent": recent})
    return out


def run(repos, universe, start, end, key="velocity", top=TOP):
    """First month each organisation reaches the top list."""
    uni = {u.lower() for u in universe}
    pool = {k: v for k, v in repos.items() if k.split("/")[0].lower() in uni}
    first, best = {}, {}
    for t in range(start, end + 1):
        for rank, c in enumerate(sorted(candidates(pool, t), key=lambda c: (-c[key], c["repo"]))[:top], 1):
            org = c["repo"].split("/")[0]
            first.setdefault(org, {"month": t, "rank": rank, "repo": c["repo"], "stars": c["total"]})
            best[org] = min(best.get(org, 99), rank)
    for o in first:
        first[o]["best_rank"] = best[o]
    return first


def evaluate(repos, universe, rounds, key="velocity", top=TOP):
    flags = run(repos, universe, midx("2018-01"), midx("2026-05"), key, top)
    low = {k.lower(): v for k, v in flags.items()}
    rows = []
    for r in rounds:
        f = low.get(r["github_org"].lower())
        lead = midx(r["announced"]) - f["month"] if f else None
        rows.append({"company": r["company"], "round": r["round"], "announced": r["announced"],
                     "flagged": label(f["month"]) if f else None, "lead_months": lead,
                     "stars_at_flag": f["stars"] if f else None, "early": bool(f and lead > 0)})
    return {"flagged_orgs": len(flags), "rows": rows, "early": sum(r["early"] for r in rows)}, flags


def main():
    repos = load()
    uni, labels = orgs()
    rounds = list(csv.DictReader(open(DATA / "rounds.csv")))
    in_uni = [r["company"] for r in rounds if r["github_org"].lower() in {u.lower() for u in uni}]
    out = {"located_in_universe": in_uni, "run_on": dt.date.today().isoformat()}
    for name, universe in (("location_only", uni), ("location_plus_outcomes", set(uni) | set(labels))):
        out[name] = {}
        for key in ("velocity", "total", "recent"):
            res, flags = evaluate(repos, universe, rounds, key)
            out[name][key] = res
            if key == "velocity":
                out[name]["all_flags"] = {o: label(f["month"]) for o, f in sorted(flags.items(), key=lambda x: x[1]["month"])}
    (ROOT / "output" / "backtest.json").write_text(json.dumps(out, indent=1))
    print("in universe:", len(in_uni), in_uni)
    for n in ("location_only", "location_plus_outcomes"):
        for key in ("velocity", "total", "recent"):
            r = out[n][key]
            print(n, key, "early", r["early"], "of", len(rounds), "| orgs flagged", r["flagged_orgs"])
    for r in out["location_plus_outcomes"]["velocity"]["rows"]:
        print(r)
    print(out["location_only"]["all_flags"])


if __name__ == "__main__":
    main()
