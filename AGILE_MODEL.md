# Why this process is not plain Web Scrum

## Core Scrum mapping

| Scrum concept | This project |
|---|---|
| Product Goal | Stable and trustworthy V1 motor monitoring edge system |
| Product Backlog | `backlog.yaml` |
| Sprint Backlog | `roadmap/SPRINT.md` |
| Increment | Tested hardware+firmware slice, not just source code |
| Definition of Done | `roadmap/DEFINITION_OF_DONE.md` |
| Sprint Review | Demonstrate the verified behavior/evidence |
| Retrospective | Keep/Stop/Start + process changes |

## Embedded adaptation

Hardware has physical lead times, measurement uncertainty, and integration risks. Therefore use engineering gates inside Sprints:

1. Audit
2. Implement
3. Bench test
4. Integrate
5. Measure
6. Evidence

For uncertain technical questions, create a short discovery task before implementation instead of guessing.

## AI operating model

Human:
- owns product scope, hardware changes, safety decisions, acceptance.

AI:
- reads project state
- analyzes
- proposes implementation
- edits within constraints
- runs tests/tools when available
- records evidence and status

Neither side treats an unverified assumption as a fact.
