# Research Radar

Research Radar is a lightweight harness for running repeatable research-idea
scans with an AI agent. It is designed for projects where you want broad source
discovery, strict idea filtering, related-work checks, debate-style review, and
a final readable research memo.

The repository tracks the framework. Generated research outputs, caches, PDFs,
and large artifacts are ignored by Git.

## What It Does

Research Radar gives an agent a stable loop:

```text
configure topics -> scan sources -> write source cards -> generate ideas
-> check related work -> debate candidates -> write final docs -> validate run
```

It is useful when you want:

- a repeatable process for finding research ideas;
- source coverage across papers, reports, repositories, benchmarks, and docs;
- explicit novelty and feasibility checks before promoting an idea;
- Markdown artifacts that humans can inspect;
- cache-based deduplication across repeated runs;
- a quality gate that catches shallow, repeated, or template-filled outputs.

It is not a paper-writing autopilot. It helps structure research exploration;
the final judgment still belongs to the human researcher.

## Requirements

- Python 3.10 or newer.
- Git.
- An AI coding/research agent that can read files, edit Markdown, run Python
  scripts, and search the web when source scanning is requested.

The bundled scripts use the Python standard library only.

## Quickstart

Clone or copy the project, then run:

```text
python scripts/verify.py
python scripts/cache_tool.py init
```

Edit the core configuration:

```text
config/research_directions.yaml   # what topics to search
config/paper_preferences.yaml     # what kinds of ideas to prefer
config/source_list.yaml           # where to search
config/policy.md                  # scoring, gates, compute classes, debate roles
```

Allocate a run directory:

```text
python scripts/prepare_run.py --profile short --json
```

The command returns a path like:

```text
runs/YYYY_MM_DD/v1/
```

Give that run directory to your agent and tell it to follow
`workflows/research_run.md`.

At the end of the run, validate the result:

```text
python scripts/check_run.py runs/YYYY_MM_DD/v1
```

## The Minimal Agent Prompt

Paste this into a new agent window after configuring the project:

```text
You are running Research Radar.

Working directory: <absolute path to this repository>

1. Operate only inside this repository.
2. Run `python scripts/verify.py`.
3. Run `python scripts/cache_tool.py init`.
4. Run `python scripts/prepare_run.py --profile short --json` and use the returned RUN_DIR for every output.
5. Read AGENTS.md, README.md, workflows/research_run.md, config/research_directions.yaml, config/paper_preferences.yaml, config/source_list.yaml, and config/policy.md.
6. Follow workflows/research_run.md exactly.
7. Keep intermediate artifacts in English.
8. Write RUN_DIR/main_doc.md first.
9. Only after the English workflow is complete, write RUN_DIR/main_doc_zh.md as a Chinese final rewrite.
10. Finish with `python scripts/check_run.py RUN_DIR`.
```

More detailed prompts live in `docs/AGENT_PROMPTS.md`.

## Run Profiles

Use a short run for a first trial:

```text
python scripts/prepare_run.py --profile short --json
```

Use a standard run when you want deeper coverage:

```text
python scripts/prepare_run.py --profile standard --json
```

Use scheduled allocation when an external scheduler starts a run every few
hours:

```text
python scripts/scheduled_guard.py acquire --json
python scripts/prepare_run.py --scheduled --json
```

Default profile targets:

| Profile | Duration | Raw links | Serious reads | Source cards | Raw ideas | Candidates | Related work | Debates | Final ideas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| short | 2-3h | 90-140 | 35-55 | 18-28 | 45-70 | 16-24 | 10+ each | 8-10 | 10-12 |
| standard | 4-6h | 120-220 | 50-80 | 25-40 | 60-90 | 20-30 | 12+ each | 10-12 | 12 |
| scheduled | 2-3h | 90-140 | 35-55 | 18-28 | 45-70 | 16-24 | 10+ each | 8-10 | 10-12 |

`VERSION.json` records the selected profile. `scripts/check_run.py` reads it
automatically.

## Output Structure

Each run writes to a versioned folder:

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

`main_doc.md` is the primary English report. `main_doc_zh.md` is the final
Chinese rewrite, generated only after the full English workflow is complete.

## Project Layout

```text
AGENTS.md                     agent execution rules
README.md                     first-time user guide
config/                       topics, preferences, sources, policy
workflows/research_run.md     the canonical run workflow
templates/                    artifact templates
docs/                         reference docs and longer prompts
scripts/verify.py             framework consistency check
scripts/prepare_run.py        versioned run allocator
scripts/cache_tool.py         ignored source and idea cache
scripts/check_run.py          completed-run quality gate
scripts/scheduled_guard.py    whole-run lock for external schedulers
```

Reference docs:

- `docs/STARTUP_AND_CONTINUITY.md`: startup, resume, and handoff protocol.
- `docs/AGENT_PROMPTS.md`: longer copy-paste prompts.
- `docs/OPERATING_MANUAL.md`: detailed operating process.
- `docs/CACHE_AND_RUN_CHECKS.md`: cache and completed-run acceptance details.
- `docs/SCHEDULED_RUNS.md`: scheduled-run allocation and locking.

## Cache

Initialize cache files with:

```text
python scripts/cache_tool.py init
```

The cache lives under ignored `cache/` and stores:

- a SQLite source index;
- Markdown and JSONL source mirrors;
- repeated source encounters;
- source notes;
- idea fingerprints;
- rejected idea fingerprints.

Cache hits should improve efficiency without narrowing diversity. A repeated
source can be important, but the run should still search for newer follow-ups,
critiques, implementations, or adjacent work.

## Quality Checks

Use:

```text
python scripts/verify.py
```

to check the framework.

Use:

```text
python scripts/check_run.py runs/YYYY_MM_DD/vN
```

to check a completed run. The run checker validates artifact presence, profile
counts, source tags, related-work depth, final proposal fields, repeated text,
Chinese final quality, and hidden batch-generation shortcuts.

## Source Control

Tracked:

- framework docs;
- scripts;
- templates;
- config examples.

Ignored:

- `runs/`;
- `cache/`;
- `sources/raw/`;
- PDFs, archives, datasets, checkpoints, and other large artifacts.

## Open-Source Note

Choose and add a license before publishing. This template intentionally does not
pick a license for you. Use `OPEN_SOURCE_CHECKLIST.md` before publishing.
