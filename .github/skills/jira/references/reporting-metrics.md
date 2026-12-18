# Jira Reporting Metrics & Analytical Caveats

Definitions and interpretation boundaries for metrics computed by `scripts/jira/metrics.py` and aggregated by `@scripts/report_rollup.py`.

---

## Metric Definitions

- **`current_status_duration_seconds` / `_formatted`**: Elapsed work time since the issue entered its current status.
- **`lead_time_seconds`**: Interval from issue `created` timestamp to its first transition into a `Done`-category status. Lead time alone is not a velocity forecast.
- **`cycle_time_seconds`**: Interval from first transition into an `In Progress`-category status to first `Done`-category transition.
- **`rework_count` & `status_visit_counts`**: Counts repeated visits to any status (`sum(max(0, visits - 1))`). Describe as **repeat status visits** — they do not prove rework, poor quality, or individual fault without reviewing transition evidence.

## Analytical Caveats

1. **Work Calendar Assumption**: Wrapper duration metrics use a fixed **Monday–Friday 09:00–17:30 UTC (8.5 hours/day)** calendar without holidays or project-specific calendars. Always state this basis when presenting durations.
2. **Status Category Dependence**: `lead_time`, `cycle_time`, and `category_counts` depend on `get_status_map()`. If `gaps[]` contains `status_map_error` or `status_map_missing`, treat category metrics as unverified and report the gap.
3. **Complete Coverage Requirement**: Only compute completion percentages, repeat visit totals, or workload summaries across complete result sets (`isLast: true` or `--all-pages` with zero pagination gaps). If partial, state exact bounds and missing counts.
4. **Fact vs. Interpretation**: Separate Jira-recorded facts (timestamps, transition authors, comments) from speculation. Never rank developers by issue counts or durations alone.
