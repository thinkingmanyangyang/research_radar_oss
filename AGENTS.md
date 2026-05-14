# Agent Working Rules

This repository is a compact harness for repeatable research idea mining.

Design intent: keep the workflow small, stable, easy to learn, and easy to
iterate.

## Start Every Session

1. Read `README.md`.
2. Run `python scripts/verify.py`.
3. Run `python scripts/cache_tool.py init`.
4. Read `docs/STARTUP_AND_CONTINUITY.md`.
5. Read `docs/SCHEDULED_RUNS.md`.
6. Read `docs/CACHE_AND_RUN_CHECKS.md`.
7. Read `docs/AGENT_PROMPTS.md` when starting from a copied prompt.
8. Read `docs/OPERATING_MANUAL.md`.
9. Read `progress.md`.
10. Read `feature_list.json`.
11. If running a research task, follow `workflows/research_run.md`.
12. Use `config/research_directions.yaml` for concrete research directions.
13. Use `config/paper_preferences.yaml` for preferred idea and paper shapes.
14. Before reporting framework changes as complete, run `python scripts/verify.py`.

## Scope Boundary

- Work only inside this project repository.
- Runtime research outputs belong in ignored versioned run folders under `runs/YYYY_MM_DD/vN/`.
- Cross-run cache files belong in ignored `cache/`.
- Framework files, templates, policies, workflows, scripts, and docs should be tracked by Git.
- Per-run continuity state belongs in `runs/YYYY_MM_DD/vN/RUN_STATE.md` and is ignored by Git.

## Permissions

Within this repository, agents may:

- read and write framework files;
- create runtime run folders;
- search the web for research sources when the task requests source scanning;
- create source cards, idea cards, debates, rankings, and main docs;
- use `scripts/cache_tool.py` for source and idea deduplication;
- use `scripts/scheduled_guard.py` to prevent overlapping scheduled runs;
- use `python scripts/prepare_run.py --scheduled --json` to allocate scheduled run directories;
- use `scripts/check_run.py` to validate completed run artifacts;
- revise workflow, policy, templates, and docs when doing so improves the harness;
- run verification scripts and non-destructive local commands.

Do not operate on files outside this repository.

## Completion Rules

- Update `progress.md` for framework changes.
- Add durable lessons to `lessons.md` when useful.
- Run `python scripts/verify.py`.
- Summarize verification evidence in the final response.

## Persistence Rules

- Do not stop a research run before the requested task is complete unless a hard blocker prevents progress.
- If a pause is unavoidable, first update `runs/YYYY_MM_DD/vN/RUN_STATE.md` with the current phase, completed work, blockers, and next actions.
- Keep `runs/YYYY_MM_DD/vN/main_doc.md` usable as the latest human-readable summary throughout long runs.
- On resume, continue from `RUN_STATE.md`; do not restart completed phases.

## Research Run Rule

Every research run must end with:

```text
runs/YYYY_MM_DD/vN/main_doc.md
runs/YYYY_MM_DD/vN/main_doc_zh.md
```

Before delivery, completed research runs should pass:

```text
python scripts/check_run.py runs/YYYY_MM_DD/vN
```

`check_run.py` is a quality gate, not only a quantity counter. It rejects
repeated source-card paragraphs, generic idea hardening, interchangeable debate
roles, repeated final-proposal text, excessive English in `main_doc_zh.md`, and
run-local scripts that batch-generate research content.

Intermediate artifacts should be English by default. Create `main_doc_zh.md`
only after the full workflow and `main_doc.md` are complete.
