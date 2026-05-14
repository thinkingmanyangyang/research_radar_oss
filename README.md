# Research Radar

Research Radar is a compact harness for running repeatable research-idea scans.
It keeps the control plane small: configuration, workflow, templates, runtime
allocation, cache helpers, and quality checks.

Runtime outputs are ignored by Git. The tracked project should remain a clean
framework that any agent can read and execute.

## Design Philosophy

- one entry point for agents;
- one workflow;
- compact policy and configuration;
- readable Markdown artifacts;
- ignored runtime output and cache files;
- validation scripts for framework and completed runs;
- scheduled-run helpers for external automation.

Avoid adding framework layers unless they remove repeated operational friction.

## Configure Before Use

Edit these files for your project:

```text
config/research_directions.yaml
config/paper_preferences.yaml
config/source_list.yaml
config/policy.md
```

The shipped values are neutral examples. They are not meant to encode a private
research agenda.

## Start Here

1. Read `AGENTS.md`.
2. Run `python scripts/verify.py`.
3. Run `python scripts/cache_tool.py init`.
4. Read `docs/STARTUP_AND_CONTINUITY.md`.
5. Read `docs/SCHEDULED_RUNS.md`.
6. Read `docs/CACHE_AND_RUN_CHECKS.md`.
7. Use `docs/AGENT_PROMPTS.md` when starting a new agent window.
8. Read `docs/OPERATING_MANUAL.md`.
9. Follow `workflows/research_run.md`.
10. Allocate a versioned run directory with `python scripts/prepare_run.py --json`.

## Run Profiles

```text
python scripts/prepare_run.py --profile short --json
python scripts/prepare_run.py --profile standard --json
python scripts/prepare_run.py --scheduled --json
```

`short` and scheduled runs target 2-3 hours. `standard` targets 4-6 hours.
`VERSION.json` records the selected profile and target counts, and
`scripts/check_run.py` reads that profile by default.

## Default Standard Run

```text
Scan time: 4-6 hours
Raw links: 120-220
Serious reads: 50-80
Source cards: 25-40
Raw ideas: 60-90
Filtered candidates: 20-30
Closest related work per candidate: 12+
Debated ideas: 10-12
Final ideas: 12
Deep proposal ideas: top 5
Parked ideas: 5-10
Rejected examples: 5
```

## Runtime Output

Generated content goes under:

```text
runs/YYYY_MM_DD/vN/
```

Example:

```text
runs/2026_05_14/
  v1/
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

`runs/`, `cache/`, and `sources/raw/` are ignored by Git.

## Scheduled Runs

For an external every-3-hours scheduler, allocate each run before work starts:

```text
python scripts/scheduled_guard.py acquire --json
python scripts/prepare_run.py --scheduled --json
```

This creates the next version under the current day, from `v1` through `v8`.
Use the returned `run_dir` for all outputs.

Release the guard after the completed-run check or after writing a clean handoff:

```text
python scripts/scheduled_guard.py release --json
```

## Cache and Completed-Run Checks

Initialize ignored cache files:

```text
python scripts/cache_tool.py init
```

Completed runs should pass:

```text
python scripts/check_run.py runs/YYYY_MM_DD/vN
```

`scripts/verify.py` checks framework consistency. `scripts/check_run.py` checks
whether a specific run reached the profile quantities, kept artifacts specific,
avoided repeated proposal templates, produced a real Chinese final rewrite, and
filled the required deep fields for the top final ideas.

## Open-Source Note

Choose and add a license before publishing. This template intentionally does not
pick a license for you. Use `OPEN_SOURCE_CHECKLIST.md` before publishing.
