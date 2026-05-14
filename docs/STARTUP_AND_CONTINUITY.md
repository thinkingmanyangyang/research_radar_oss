# Startup and Continuity

This document is the bootstrap protocol for a new agent window, a fresh clone,
or a resumed long research run.

## Source of Truth

Use these files in this order:

1. `AGENTS.md` - agent rules and permission boundary.
2. `README.md` - project overview and default run budget.
3. `docs/AGENT_PROMPTS.md` - copy-paste prompts for new agent windows.
4. `docs/OPERATING_MANUAL.md` - human-readable operating process.
5. `docs/SCHEDULED_RUNS.md` - versioned run directories and every-3-hours cadence.
6. `docs/CACHE_AND_RUN_CHECKS.md` - cache, deduplication, and run acceptance.
7. `workflows/research_run.md` - exact research run workflow.
8. `config/research_directions.yaml` - what topics to search.
9. `config/paper_preferences.yaml` - what kinds of ideas and papers to prefer.
10. `config/policy.md` - scoring, gates, compute classes, and debate roles.
11. `templates/` - required output shapes.

When files disagree, treat `AGENTS.md`, `workflows/research_run.md`, and
`config/` as higher priority than prose summaries.

## New Window Startup

Run this before research work or framework edits:

```text
cd <project-root>
python scripts/verify.py
python scripts/cache_tool.py init
git status --short
```

Then read:

```text
AGENTS.md
README.md
docs/STARTUP_AND_CONTINUITY.md
docs/AGENT_PROMPTS.md
docs/OPERATING_MANUAL.md
docs/SCHEDULED_RUNS.md
docs/CACHE_AND_RUN_CHECKS.md
workflows/research_run.md
config/research_directions.yaml
config/paper_preferences.yaml
config/policy.md
```

If `python scripts/verify.py` fails, fix the framework inconsistency before
starting or continuing a run.

## Fresh Clone Startup

A fresh clone contains the framework, not prior runtime research outputs.
`runs/` is ignored by Git by design.

Startup sequence:

```text
git status --short
python scripts/verify.py
python scripts/cache_tool.py init
```

If the framework verifies, start a new research run under:

```text
runs/YYYY_MM_DD/vN/
```

If continuing an older run in a different environment, the corresponding
ignored `runs/YYYY_MM_DD/vN/` artifact folder must also be available in that
environment.

## Starting a Research Run

Allocate this structure with `scripts/prepare_run.py`:

```text
runs/YYYY_MM_DD/vN/
  VERSION.json
  RUN_STATE.md
  raw_links.md
  source_cards/
  ideas.md
  ranked_ideas.md
  rejected_ideas.md
  debates/
  main_doc.md
  main_doc_zh.md
```

For scheduled runs:

```text
python scripts/scheduled_guard.py acquire --json
python scripts/prepare_run.py --scheduled --json
```

For manual runs:

```text
python scripts/prepare_run.py --json
```

For a 2-3 hour run:

```text
python scripts/prepare_run.py --profile short --json
```

`prepare_run.py` records the selected profile and target counts in
`VERSION.json`. `check_run.py` uses that profile automatically unless a
different `--profile` is passed.

Then use the returned `run_dir` and follow `workflows/research_run.md`.

## Continuing a Research Run

At the start of every resumed session:

1. Run `python scripts/verify.py`.
2. Run `python scripts/cache_tool.py init`.
3. Read `runs/YYYY_MM_DD/vN/RUN_STATE.md`.
4. Read `runs/YYYY_MM_DD/vN/main_doc.md` if it exists.
5. Check the current phase, open decisions, and next actions.
6. Continue from the next incomplete phase instead of restarting.

At the end of every long session:

1. Update `RUN_STATE.md`.
2. Update `main_doc.md` with the current best summary.
3. Leave clear next actions.
4. Do not commit `runs/` artifacts.

## Persistence Rule

Research runs should continue until the requested task is complete. Do not stop
after planning, partial scanning, or partial ranking. If a hard blocker,
context limit, tool limit, or user interruption forces a pause, leave a clean
handoff:

```text
runs/YYYY_MM_DD/vN/RUN_STATE.md
runs/YYYY_MM_DD/vN/main_doc.md
```

The handoff must state the current phase, completed artifacts, known gaps,
blockers, and exact next actions.

Chinese final version rule:

- Intermediate artifacts should be English by default.
- Complete the full workflow and `main_doc.md` first.
- Then create `runs/YYYY_MM_DD/vN/main_doc_zh.md` as the final Chinese version.

## Continuity Invariants

- Only operate inside this repository.
- Use `runs/YYYY_MM_DD/vN/` as the only runtime output location.
- Scheduled runs should allocate `v1` through `v8` with `python scripts/prepare_run.py --scheduled --json`.
- Scheduled Codex jobs should use `python scripts/scheduled_guard.py acquire --json` before allocation and release it at the end to avoid overlapping 3-hour triggers.
- Use ignored `cache/` for cross-run source and idea deduplication.
- Keep source scanning broad and final idea output preference-shaped.
- Search sources from 2016 onward by default, with recent work dominant and older classics included selectively.
- Treat repeated cache hits as importance signals, then search newer follow-ups or different-view sources.
- Mark serious reads in `raw_links.md` with `[S]` or `[serious]`.
- Mark required source channels in `raw_links.md`: `[arxiv]`, `[acl]`, `[emnlp]`, `[iclr]`, `[neurips]`, and `[icml]`; every completed standard run needs at least one of each.
- Run idea hardening before final ranking: top ideas need a non-obvious core and an eye-opening result, not just a useful detector/filter/gate.
- For 20-30 filtered candidates, check 12+ closest related works before debate.
- Debate 10-12 ideas with Proposer, Skeptic, Reviewer, Engineer, and Strategist.
- Final output should contain 12 main ideas unless the user requests otherwise.
- Final completed runs must include `main_doc.md` and `main_doc_zh.md`.
- Final completed runs must pass `python scripts/check_run.py runs/YYYY_MM_DD/vN`.
- Framework changes require `python scripts/verify.py` and a Git commit.
- Use `docs/AGENT_PROMPTS.md` as the canonical prompt source for new Codex or Claude Code windows.
