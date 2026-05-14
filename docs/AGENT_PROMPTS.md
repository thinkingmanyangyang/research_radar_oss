# Agent Prompts

Copy one of these prompts into a new agent window.

## Start a New Short Research Run

Use this when the desired runtime is about 2-3 hours:

```text
You are taking over this Research Radar project.

Working directory: <absolute path to this repository>

Hard requirements:
1. Operate only inside this repository.
2. Run `python scripts/verify.py`. If it fails, fix framework consistency before continuing.
3. Run `python scripts/cache_tool.py init`.
4. Run `python scripts/prepare_run.py --profile short --json`; use the returned RUN_DIR as the only runtime output directory. It must be `runs/YYYY_MM_DD/vN/`.
5. Read AGENTS.md, README.md, docs/STARTUP_AND_CONTINUITY.md, docs/SCHEDULED_RUNS.md, docs/CACHE_AND_RUN_CHECKS.md, docs/OPERATING_MANUAL.md, workflows/research_run.md, config/source_list.yaml, config/research_directions.yaml, config/paper_preferences.yaml, and config/policy.md.
6. Strictly follow workflows/research_run.md.
7. Execute the profile recorded in RUN_DIR/VERSION.json.
8. Scan broadly across sources from 2016 onward. Use Google Search only as a discovery entry point, then record the concrete primary source URL in raw_links.md. Required source tags must include [arxiv], [acl], [emnlp], [iclr], [neurips], and [icml]. Include a small [older-classic] slice.
9. Use cache hits for efficiency, not for narrowing diversity. Use `show-source --url <url> --markdown` when a source is cached, record repeated encounters, and continue searching for newer or adjacent sources.
10. Generate broadly, but filter and rank according to config/paper_preferences.yaml and config/policy.md.
11. Run an idea-hardening pass. Keep only ideas with a non-obvious mechanism or system property, an eye-opening result, a defensible novelty boundary, and a falsifiable minimal experiment.
12. Complete RUN_DIR/main_doc.md first in English. Only after the whole workflow is complete, write RUN_DIR/main_doc_zh.md as a Chinese final rewrite.
13. Deep final ideas must include evidence level, background/motivation, pain point, previous approaches, novelty boundary, proposed method, benefits, execution plan, baselines, metrics, expected first figure, evidence gaps / unknowns, and core implementation or pseudocode workflow. Use `Unknown / needs follow-up` instead of inventing unsupported details.
14. The Chinese final version must be a Chinese rewrite. Technical names may remain English, but explanatory prose should be Chinese.
15. Do not use a run-local script such as `generate_artifacts.py` to batch-generate research content. Scripts may help count, format, or validate, but the research substance must live directly in the artifacts.
16. Run `python scripts/check_run.py RUN_DIR`. If it fails, fix artifacts until it passes or write a clean handoff in RUN_STATE.md.
```

## Start a New Standard Research Run

```text
You are taking over this Research Radar project for a standard research run.

Working directory: <absolute path to this repository>

Run `python scripts/verify.py`, then `python scripts/cache_tool.py init`, then `python scripts/prepare_run.py --profile standard --json`. Use the returned RUN_DIR under `runs/YYYY_MM_DD/vN/`.

Follow workflows/research_run.md exactly. Execute the standard profile: 4-6 hours, 120-220 raw links, 50-80 serious reads, 25-40 source cards, 60-90 raw ideas, 20-30 filtered candidates, 12+ closest related works per candidate, 10-12 debated ideas, and 12 final ideas.

Use Google Search as a discovery entry point, but record the concrete primary source URL. Cover 2016 onward sources with required tags [arxiv], [acl], [emnlp], [iclr], [neurips], [icml], and [older-classic]. Use cache commands including `show-source --url <url> --markdown`. Run an idea-hardening pass. Final deep ideas must include evidence level, novelty boundary, baselines, metrics, expected first figure, evidence gaps / unknowns, and core implementation or pseudocode workflow.

Finish with `python scripts/check_run.py RUN_DIR`.
```

## Start a Scheduled Research Run

Use this prompt for an externally scheduled run. The project does not create the
external scheduler.

```text
You are taking over this Research Radar project for one scheduled research run.

Working directory: <absolute path to this repository>

1. Operate only inside this repository.
2. Run `python scripts/scheduled_guard.py acquire --json`. If locked, report the skipped tick and stop.
3. Run `python scripts/verify.py`.
4. Run `python scripts/cache_tool.py init`.
5. Run `python scripts/prepare_run.py --scheduled --json`; use the returned RUN_DIR under `runs/YYYY_MM_DD/vN/`.
6. Follow docs/SCHEDULED_RUNS.md, docs/CACHE_AND_RUN_CHECKS.md, and workflows/research_run.md.
7. Scheduled defaults to the 2-3 hour profile. Respect RUN_DIR/VERSION.json targets and validate with `python scripts/check_run.py RUN_DIR`.
8. After completion or clean handoff, run `python scripts/scheduled_guard.py release --json`.
```

## Resume an Existing Research Run

```text
You are resuming an existing Research Radar run.

Working directory: <absolute path to this repository>
Target RUN_DIR: <runs/YYYY_MM_DD/vN/>

1. Operate only inside this repository.
2. Run `python scripts/verify.py`.
3. Run `python scripts/cache_tool.py init`.
4. Read RUN_DIR/VERSION.json and RUN_DIR/RUN_STATE.md.
5. Continue from the next incomplete phase. Do not restart completed work.
6. Preserve the profile target recorded in VERSION.json.
7. Intermediate artifacts should stay English. Generate or update main_doc_zh.md only after main_doc.md is complete.
8. Finish with `python scripts/check_run.py RUN_DIR`.
```

## Framework Health Check Only

```text
You are only checking whether this Research Radar project can run stably. Do not start a new research run.

Working directory: <absolute path to this repository>

1. Run `python scripts/verify.py`.
2. Run `git status --short`.
3. Check for stale runtime references, missing templates, missing startup protocol, Python compile errors, duplicated workflows, Chinese template encoding damage, and check_run quality-gate gaps.
4. If there are problems, fix only framework files inside this repository.
5. Run `python scripts/verify.py` again.
6. Briefly report problems, fixes, and verify result.
```
