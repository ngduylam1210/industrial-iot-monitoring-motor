# Git publication — 2026-12-11

Owner requested publication to https://github.com/ngduylam1210/industrial-iot-monitoring-motor.

The project root had no Git repository. Prepare the local project snapshot on
`upload/project-20261211`, keeping the existing remote `main` history intact.
The root `.gitignore` excludes local environments, dependencies, credentials,
generated build/test output and the unrelated vendored tool checkout. Project
sources, original data, trained models, research artifacts and engineering
records remain in scope. Excluded files remain on disk.

Publication is BLOCKED in this session:

- Git initialization and staging succeeded (538 files, about 101.94 MiB).
  The credential-pattern scan found no matches and the largest staged file
  is about 6.05 MiB. Commit creation then failed with `Permission denied`
  when Git tried to create `.git/index.lock`; no commit was created.
- Git HTTPS access fails because the configured proxy at 127.0.0.1 is unavailable.
- The connected GitHub application reports `pull: true`, `push: false` for
  the destination repository; its default branch is `main` and it already
  contains data.

No firmware, data or model behavior is changed by this publication preparation.
Existing build/test evidence remains in `engineering/TEST_LOG.md`; no hardware
acceptance or backlog Done status is inferred from creating a Git snapshot.
The upload branch must be compared with the existing remote history before
integration into `main`. Do not force-push over the existing remote branch.

The final edits to this record and `project_state.yaml` were made after the
staging attempt; stage again before committing from a terminal with write access.
The whitespace check reports existing whitespace in the imported files; original
measurements and historical sources were preserved without formatting changes.
