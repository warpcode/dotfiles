# Project Workflow Methodologies

## Evidence-Based Sources

- [2020 Scrum Guide](https://scrumguides.org/scrum-guide.html)
- [Kanban Guide and Open Guide, 2025 editions](https://kanbanguides.org/)
- [Atlassian: Kanban vs Scrum](https://www.atlassian.com/agile/kanban/kanban-vs-scrum)
- [Shape Up](https://basecamp.com/shapeup/)
- [DORA research](https://dora.dev/research/)

## Decision Table

| Method | Use when | Main controls | Cautions |
|---|---|---|---|
| Scrum | Work can be planned in fixed increments with regular inspection | Sprint goal, backlog, definition of done, retrospective | Do not add ceremonies without decisions or overload sprints |
| Kanban | Priorities are continuous or rapidly change | Visual workflow, WIP limits, flow metrics, explicit policies | A board is not the method; WIP and queues matter |
| Scrumban | Team needs Scrum cadence while flow is mixed | Scrum planning/review plus WIP-limited pull | Avoid hidden hybrid rules; name explicit policies |
| Shape Up | Team can commit bounded cycles to shaped bets | Appetite, shaped pitch, build cycle, cool-down | Not a default for operational support or highly uncertain work |
| Trunk/continuous delivery | Work is vertical and can be integrated/deployed safely | Small PRs, CI, feature flags, observability | Requires mature review and rollback practices |

## Kanban Flow Metrics

- **Lead time**: accepted request until outcome is delivered.
- **Cycle time**: work start until work completion.
- **Throughput**: completed items per period.
- **Work in progress**: active items at each stage.
- **Cumulative flow**: stage distribution over time.

Use distributions and trends, not only averages. Do not rank individuals or compare
teams with unlike work and definitions.

## Reporting and Estimation Cautions

- Velocity is a local planning aid, not productivity.
- Story points do not represent hours or staff performance.
- Cycle/lead-time targets need a defined start/end event.
- DORA's delivery metrics describe delivery outcomes; do not use them as proxies
  for individual performance.

## Recommendation Pattern

State: fit, constraints, proposed cadence, pull/WIP rules, status model,
Definition of Done, review/inspection event, and one improvement experiment.
