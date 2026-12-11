# Embedded Scrum + AI Agent Project Workflow

Project: Industrial Equipment Monitoring and Machine Learning-Based Anomaly Detection System

This structure is designed for a solo embedded/IoT project using VS Code and/or Google Antigravity. Markdown is for human readability; YAML is used where structured state must be machine-readable.

## Source of truth

- `backlog.yaml`: authoritative task/backlog database.
- `roadmap/SPRINT.md`: active Sprint only.
- `roadmap/ROADMAP.md`: milestone-level view.
- `engineering/DECISIONS.md`: architectural decisions and rationale.
- `engineering/RISKS.md`: open risks and blockers.
- `engineering/TEST_LOG.md`: verification evidence.
- `archive/DONE.md`: historical completed work; do not delete it.
- `AGENTS.md`: persistent instructions for AI agents.

## Workflow

1. Refine backlog.
2. Select one Sprint Goal.
3. Pull only a small WIP set into Sprint Backlog.
4. Implement the smallest testable increment.
5. Verify on hardware whenever hardware is involved.
6. Record evidence.
7. Mark Done only when Definition of Done is satisfied.
8. Close Sprint with review + retrospective.
