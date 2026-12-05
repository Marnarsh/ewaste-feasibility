# Implementation plan

1. Establish charter, persistent guidance and requirements.
2. Build SQLite schema, typed registers, links, dependency graph, state machine and approval controls.
3. Add bounded dispatch/import/recovery workflow, native specialist definitions and isolated mock execution.
4. Build local dashboard with all registers, controlled edits, exports and report generation.
5. Test integrity, lifecycle, evidence, approvals, spending, deduplication, recovery and dashboard startup.
6. Run three bounded native research streams covering the 15 requested topics; ingest structured findings and request independent review.
7. Publish a preliminary report, limitations, approval drafts and prioritized follow-on backlog.

Implementation uses Python standard-library SQLite with one writer API and Streamlit for local presentation. No external orchestration service, mail sender or purchasing integration. JSON packet/result boundary permits native Codex execution and reproducible offline mock tests.
