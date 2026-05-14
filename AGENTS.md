# Agent Working Rules

Research Radar is a compact harness for repeatable research idea mining.

Read this file when an AI agent is operating inside the repository.

## Session Start

1. Run `python scripts/verify.py`.
2. Run `python scripts/cache_tool.py init`.
3. Read `README.md`.
4. Read `workflows/research_run.md` before any research run.
5. Read `config/research_directions.yaml`, `config/paper_preferences.yaml`,
   `config/source_list.yaml`, and `config/policy.md`.
6. Use `docs/AGENT_PROMPTS.md` when the user wants a copy-paste startup prompt.

## Scope Boundary

- Work only inside this project repository.
- Do not read or write files outside this repository unless the user explicitly
  asks for a separate project-level operation.
- Runtime research outputs belong in ignored versioned run folders under
  `runs/YYYY_MM_DD/vN/`.
- Cross-run cache files belong in ignored `cache/`.
- Do not commit or track `runs/`, `cache/`, or `sources/raw/`.

## Research Run Rules

Every research run must:

1. Allocate a run directory with `scripts/prepare_run.py`.
2. Use that run directory for every artifact.
3. Follow `workflows/research_run.md`.
4. Keep intermediate artifacts English by default.
5. Write `main_doc.md` before `main_doc_zh.md`.
6. End with:

```text
runs/YYYY_MM_DD/vN/main_doc.md
runs/YYYY_MM_DD/vN/main_doc_zh.md
```

Completed research runs should pass:

```text
python scripts/check_run.py runs/YYYY_MM_DD/vN
```

## Persistence Rules

- Do not stop a research run before the requested task is complete unless a hard
  blocker prevents progress.
- If a pause is unavoidable, update `runs/YYYY_MM_DD/vN/RUN_STATE.md` with the
  current phase, completed work, blockers, and next actions.
- On resume, continue from `RUN_STATE.md`; do not restart completed phases.

## Quality Rules

`check_run.py` is a quality gate, not only a quantity counter. It rejects:

- repeated source-card paragraphs;
- generic idea hardening;
- interchangeable debate roles;
- repeated final-proposal text;
- excessive English in `main_doc_zh.md`;
- run-local scripts that batch-generate research substance.

## Framework Change Rules

When changing the framework itself:

1. Keep edits small and easy to explain.
2. Update docs only where the user-facing behavior changes.
3. Run `python scripts/verify.py`.
4. Report the verification result.
