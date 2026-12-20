# Write a Technical Ticket

1. Load `@references/ticket-writing.md`.
2. Confirm the ticket type, beneficiary, and desired observable outcome.
3. Capture context, in-scope boundaries, explicit non-goals, constraints, and upstream `depends_on` edges (separate from parent containment).
4. Write deterministic acceptance criteria using Given/When/Then covering at least one happy path and one edge or failure case.
5. Add bug reproduction, migration, rollback, observability, or spike time-box/learning-question details only when relevant.
6. Specify concrete verification commands or evidence locations.
7. Mark unknown owners, dates, environments, and decisions explicitly as `[UNKNOWN]` or `[VERIFY]`.
8. Render `@templates/ticket.md` and list assumptions and open questions.
