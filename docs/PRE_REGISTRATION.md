# Test plan, fixed before any result was computed

**Question.** Would a simple rule have put India-built open-source companies on a watchlist before their funding round was announced?

**Universe.** GitHub organisations whose public location is India or one of 16 Indian cities, with at least 5 followers. Pulled once, in December 2026.

**Rule (primary).** On the last day of each month, take repositories that
- got their first star no more than 24 months earlier,
- have at least 100 stars in the archive,
- had at least one pull request or issue in the previous 90 days.

Rank them by average stars per month since the first star (minimum age one month). An organisation is flagged the first month any of its repositories is in the **top 10**.

**Comparison rules.** (a) total stars to date, (b) stars in the last 90 days. Same filters, same top 10.

**Outcomes.** `data/rounds.csv`: open-source companies with Indian founders or teams, and the first round after the repository launched for which a dated public source was found. The list was fixed first and is not a complete list of such rounds.

**What is reported.**
1. How many of these companies the location-based universe contains at all.
2. How many were flagged before the round, and by how many months.
3. How many organisations were flagged in total, so the noise is visible.

Nothing in the rule changes after the results are seen. Any later variant is reported as a later variant.

---

# Second variant, written after seeing the first result

The first variant showed that ranking was not the problem: all 12 companies would have reached the top 10. Location was: only 2 of the 12 list India on GitHub. So the second variant drops stated location.

**Rule.** At each quarter end from 2019 Q1 to 2026 Q1, take the repositories with the most new stars **worldwide** that quarter, keep those that got their first star no more than 24 months earlier, and look at the first **500**. A project counts as India-linked if at least **25%** of its human-authored commits up to that date carry the **+05:30** time zone.

The 25% threshold was set after checking five repositories (Composio, OpenObserve, Plane, Langfuse, Budibase) and before running the 12 companies through the test.

**What is reported.** How many of the 12 are caught before their round, and how many India-linked projects the funnel returns in total for the most recent four quarters (every one of the 500 checked), which shows the workload.
