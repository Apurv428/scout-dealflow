# Scout: finding India-built startups before they announce a round

Scout looks at the fastest-rising young projects on GitHub worldwide and keeps the ones built from India. It does not rely on where a company *says* it is.

| | Stated location | Commit time zone |
|---|---|---|
| Funded companies caught before their round | 2 of 12 | **10 of 12** |
| Median lead over the announcement | | **19 months** (6 to 33) |

## What I learned

**Ranking is easy. Knowing who is Indian is hard.** I expected scoring to be the problem. In the first test all 12 companies would have reached the top 10 on star growth, and so they would have on two cruder rankings too. But only 2 of the 12 list India on GitHub. Composio, Plane and OpenObserve were invisible to a location search.

**Commits give it away.** Every git commit records the author's time zone, and +05:30 is almost only India (and Sri Lanka). At least 25% of commits in +05:30 is the whole filter.

**Attention is not use.** Dograh has 6,446 stars and rival Bolna has 865. Bolna's Python package had about 43,700 downloads in November 2026, Dograh's about 430. Packages are only one way to install either product, but a watchlist sorted by stars should start the questions, not end them.

## How it works

1. `scout.live` takes the most-starred projects created in each of the last 18 months and drops lists, courses and anything inactive for 30 days.
2. `scout.timezone` downloads commit metadata only (no files) and measures the +05:30 share.
3. The result is [`output/watchlist.md`](output/watchlist.md). On 22 December 2026: 994 projects checked, 60 kept.
4. `scout.diligence` puts attention next to use for one project: stars, downloads, issues, and how much of the work rests on one person.
5. `scout.mcp_server` lets Claude or Cursor query all of this.
6. `scout.triage` (optional, needs an API key) has Claude sort companies from hobby projects. An answer that quotes a number not in the evidence is rejected.

A GitHub Action refreshes the watchlist every Monday.

```bash
pip install -r requirements.txt
python -m pytest
python -m scout.live                                   # today's watchlist, about 10 minutes
python -m scout.diligence bolna-ai/bolna bolna         # evidence for one project
python -m scout.history && python -m scout.backtest    # first test (stated location)
python -m scout.worldwide                              # second test (time zone), about 20 minutes
```

## How far to trust the backtest

- The first test plan was committed before any result: see [`docs/PRE_REGISTRATION.md`](docs/PRE_REGISTRATION.md). The time-zone test was designed after seeing the first result, and its 25% threshold was set after looking at five projects, three of which are among the 12 companies.
- The 12 are all companies that raised. The test shows how many winners are caught, not how many flagged projects go on to raise.
- The workload is real: over four quarters, 73 of 1,333 projects passed, including course material and side projects.
- Some of the 12 had raised a smaller, earlier round. The dates are the first rounds I could source, listed in `data/rounds.csv`.
- **The two misses.** Composio's public history was rewritten and now starts in 2025, so the early evidence is gone. Keploy never rose above 1,351st worldwide in a quarter.
- Time zone says where people work, not who they are. Large companies with Indian teams (NVIDIA, Cloudflare) also show up.
- This only sees companies that build in the open. It is blind to most semiconductor, defence, energy and space startups.
- The public star archive thins out sharply from mid-2026, so the live list uses GitHub's own counts.

Only project-level totals are stored. No names or emails of contributors are kept.

Data: [ClickHouse public datasets](https://sql.clickhouse.com) (GitHub Archive, PyPI), GitHub search, Hacker News search, Docker Hub.
