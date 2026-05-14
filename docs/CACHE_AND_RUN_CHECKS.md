# Cache and Run Checks

This project keeps the framework in Git and keeps growing research artifacts
out of Git. The cache is also ignored by Git.

## Cache Directory

Runtime cache lives under:

```text
cache/
```

Initialize it with:

```text
python scripts/cache_tool.py init
```

The cache contains:

```text
cache/research_cache.sqlite3
cache/source_index.jsonl
cache/source_index.md
cache/source_encounters.jsonl
cache/source_encounters.md
cache/source_notes/
cache/idea_index.jsonl
cache/rejected_ideas.jsonl
```

`research_cache.sqlite3` is the fast machine index for papers, blogs, reports,
repos, benchmarks, and other sources. `source_index.md` and
`source_index.jsonl` are the human-readable and portable mirrors.
`source_encounters.md` and `source_encounters.jsonl` record repeated discovery
events across runs. `source_notes/` stores one Markdown note per cached source
so repeated resources can be read quickly without starting from scratch.

Idea caches stay JSONL in v0:

- `idea_index.jsonl` records active or accepted idea fingerprints.
- `rejected_ideas.jsonl` records shallow, duplicated, or parked idea
  fingerprints so later runs do not rediscover them.

## Source Cache Policy

Before adding a source to `RUN_DIR/raw_links.md`, check the cache:

```text
python scripts/cache_tool.py find-source --url <url>
python scripts/cache_tool.py find-source --doi <doi>
python scripts/cache_tool.py find-source --arxiv-id <arxiv_id>
```

If a source is already cached, do not simply discard it. Read the cached result,
record the encounter, and then search for newer follow-ups or different-view
sources:

```text
python scripts/cache_tool.py find-source --url <url> --encounter --run-id YYYY_MM_DD --query "<query>"
python scripts/cache_tool.py show-source --url <url> --markdown
python scripts/cache_tool.py encounter-source --url <url> --run-id YYYY_MM_DD --context "found again via lab blog"
```

A repeated hit is an importance signal. It may mean the source is central,
classic, or widely reused. It should influence prioritization, but repeated
links do not count as fresh coverage unless they add a new angle, implementation,
critique, replication, or update.

After selecting a useful source, add it:

```text
python scripts/cache_tool.py add-source \
  --title "<title>" \
  --url "<url>" \
  --type paper \
  --doi "<doi>" \
  --arxiv-id "<arxiv_id>" \
  --tags "memory,safety" \
  --summary "cached source summary" \
  --gap "what remains weak or open" \
  --idea-seeds "seed ideas inspired by this source" \
  --notes "why this source matters"
```

The source cache key prefers DOI, then arXiv id, then normalized URL, then
title fingerprint. arXiv ids are also extracted from `arxiv.org/abs/...` and
`arxiv.org/pdf/...` URLs, so looking up the same paper by URL or arXiv id should
hit the same cached source when possible. Tracking query parameters and URL
fragments are ignored.

Duplicate `add-source` calls update `seen_count` and `last_seen_at` instead of
creating a second source row.

When cached source metadata is updated, the SQLite index remains authoritative
and the Markdown / JSONL source mirrors are rewritten from it. This keeps the
human-readable copy aligned with the machine index.

When a cache hit occurs, use the returned `note_path` or `show-source` output to
reuse the cached summary, gap, and idea seeds. Then spend the saved time on
searching for updates, replications, critiques, repos, or adjacent papers.

## Time Range Policy

Source search should not be limited to the last one or two years. Use 2016 as
the default lower bound, while keeping recent work dominant.

Default distribution:

- 55-65% recent sources from the last 18 months;
- 20-30% mid-range sources from roughly 18 months to 4 years old;
- 10-20% older sources from 2016 to 4 years ago.

Older papers should pass a stricter gate:

- conceptually strong, classic, or eye-opening;
- useful for reviving an idea under modern LLM, agent, RL, multimodal, safety,
  memory, skill, or distillation settings;
- not merely a weaker old baseline.

When an older source is included, the source card should explain what changes
under modern models, tools, datasets, or evaluation protocols.

## Idea Cache Policy

Before accepting or rejecting a candidate idea, check:

```text
python scripts/cache_tool.py find-idea \
  --title "<idea title>" \
  --claim "<normalized core claim>"
```

After ranking, add live ideas:

```text
python scripts/cache_tool.py add-idea \
  --title "<idea title>" \
  --claim "<normalized core claim>" \
  --direction "memory"
```

After rejecting shallow or duplicate ideas, add them:

```text
python scripts/cache_tool.py reject-idea \
  --title "<idea title>" \
  --claim "<normalized core claim>" \
  --reason "too close to prior work / too shallow / too heavy"
```

The idea cache is a lightweight fingerprint guard. It does not replace human
novelty analysis or closest-related-work checks.

## Raw Link Format

Use one line per source. Mark serious reads with `[S]` or `[serious]` so
`check_run.py` can count them. Also mark the time bucket with `[recent]`,
`[mid]`, or `[older-classic]`. Mark source channels with tags such as
`[arxiv]`, `[acl]`, `[emnlp]`, `[iclr]`, `[neurips]`, or `[icml]`.

```text
- [S] [recent] [arxiv] [Paper title](https://arxiv.org/abs/0000.00000) - paper - tags: memory,safety
- [S] [recent] [acl] [ACL paper](https://aclanthology.org/2025.acl-long.1/) - paper - tags: agent
- [S] [recent] [emnlp] [EMNLP paper](https://aclanthology.org/2025.emnlp-main.1/) - paper - tags: rag
- [S] [recent] [iclr] [ICLR paper](https://openreview.net/forum?id=example) - paper - tags: rl
- [S] [recent] [neurips] [NeurIPS paper](https://proceedings.neurips.cc/) - paper - tags: safety
- [S] [recent] [icml] [ICML paper](https://proceedings.mlr.press/) - paper - tags: distillation
- [S] [older-classic] [Classic paper](https://example.org/classic) - paper - tags: search,reasoning
```

Every completed standard run must include at least one useful source from each
of these channels:

- arXiv;
- ACL;
- EMNLP;
- ICLR;
- NeurIPS;
- ICML.

For short or scheduled profiles, use the same source-channel rule but the
quantity gates come from `RUN_DIR/VERSION.json`.

## Ranked Idea Format

Use `## Idea N: <Title>` headings in `ideas.md` so raw idea count can be
checked.

For run-level checking, `ranked_ideas.md` should use candidate sections:

```text
## Candidate 1: <Title>

### Closest Related Work

- Work 1: <citation and collision note>
- Work 2: <citation and collision note>
...
- Work 12: <citation and collision note>
```

Every filtered candidate should have at least 12 closest related works before
debate.

## Completed Run Check

At the end of a run, after both final docs exist, run:

```text
python scripts/check_run.py runs/YYYY_MM_DD/vN
```

`check_run.py` uses `--profile auto` by default. It reads `VERSION.json` and
falls back to the standard profile only when no profile is recorded. Use an
explicit profile only when deliberately overriding the run manifest:

```text
python scripts/check_run.py runs/YYYY_MM_DD/vN --profile short
python scripts/check_run.py runs/YYYY_MM_DD/vN --profile standard
```

The script checks:

- required artifacts exist;
- raw links are at least 120;
- serious reads marked in `raw_links.md` are at least 50;
- source time buckets are marked, recent sources dominate, and at least a small
  older-classic slice exists;
- required source channels include at least one arXiv, ACL, EMNLP, ICLR,
  NeurIPS, and ICML source;
- source cards are at least 25;
- source-card pain points, gaps, and inspiration notes are source-specific and
  not repeated paragraphs;
- raw ideas are at least 60;
- the idea-hardening pass does not reuse generic detector/filter/controller
  language across many ideas;
- filtered candidates are at least 20;
- each checked candidate has at least 12 closest related works;
- closest-related-work notes use candidate-specific collision analysis instead
  of one repeated novelty-boundary sentence;
- debated ideas are at least 10;
- five-role debate notes are idea-specific and not interchangeable role
  templates;
- final proposal sections are at least 12;
- the top 5 final ideas include the required motivation, pain point, prior work,
  method, benefits, execution plan, and pseudocode fields;
- final ideas ranked 6-12 include concise but non-empty idea-specific notes;
- final proposal sections do not reuse the same background, prior-work,
  benefits, execution-plan, or pseudocode language;
- `main_doc_zh.md` is a real Chinese rewrite: technical terms may stay English,
  but full English explanatory paragraphs are rejected;
- run-local monolithic artifact generators such as `generate_artifacts.py` are
  rejected because they hide research thinking behind template expansion;
- final docs are not empty or obvious template placeholders.

This is an acceptance gate for completed research runs. It is intentionally
stricter than `scripts/verify.py`, which only checks the framework.
