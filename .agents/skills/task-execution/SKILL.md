---
name: task-execution
description: Execute one embedded project backlog item using audit, implementation, verification, and evidence updates. Use for implementation work from backlog.yaml.
---

# Task Execution Protocol

1. Read `AGENTS.md`, `project_state.yaml`, `backlog.yaml`, active Sprint, and relevant engineering records.
2. Identify the exact backlog ID and acceptance criteria.
3. Inspect all affected code/configuration before editing.
4. State assumptions and verification requirements.
5. Implement the smallest change that satisfies the task.
6. Build and run the narrowest relevant test first.
7. For hardware tasks, record measured evidence in `engineering/TEST_LOG.md`.
8. Update `backlog.yaml` status only after evidence exists.
9. Update `RISKS.md` and `DECISIONS.md` if the task changes a risk or architecture decision.
10. Prepare a Git commit message containing the task ID.

Never rewrite the whole project for a local defect unless the backlog item explicitly authorizes it.
