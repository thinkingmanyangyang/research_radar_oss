# Operating Manual

This is the v0 operating manual. Keep the process stable and small.

## Operating Principle

Use the simplest workflow that preserves quality:

```text
sources -> source cards -> ideas -> ranking/debate -> main_doc
```

For new windows, fresh clones, or resumed runs, start with:

```text
docs/STARTUP_AND_CONTINUITY.md
```

For copy-paste prompts for agent windows, use:

```text
docs/AGENT_PROMPTS.md
```

Cache and completed-run acceptance rules live in:

```text
docs/CACHE_AND_RUN_CHECKS.md
```

Scheduled and versioned run directory rules live in:

```text
docs/SCHEDULED_RUNS.md
```

Do not add a new framework file or folder unless it removes repeated friction.

Permission boundary:

```text
Only operate inside this repository.
```

## 1. Choose Scope

Define:

- date;
- run version directory;
- target directions;
- resource ceiling;
- desired output size.

Example:

```text
Date: 2026-05-14
Direction: configured topic from config/research_directions.yaml
Resource ceiling: modest first signal preferred
Output: final ideas and one main doc
```

Allocate the run directory before writing artifacts:

```text
python scripts/prepare_run.py --json
```

For every-3-hours scheduled runs:

```text
python scripts/scheduled_guard.py acquire --json
python scripts/prepare_run.py --scheduled --json
```

Use the returned `run_dir`, which has the shape `runs/YYYY_MM_DD/vN/`.
If `scheduled_guard.py` reports an active lock, skip that tick instead of
overlapping another scheduled run. Release the guard after `check_run.py` passes
or after writing a clean handoff.

Concrete research directions live in:

```text
config/research_directions.yaml
```

Preferred idea and paper shapes live in:

```text
config/paper_preferences.yaml
```

Use the preference config to distinguish "what topic to study" from "what kind
of idea and paper to make".

Important phase split:

- source scanning is broad and exploratory;
- idea generation, ranking, debate, and final recommendations are preference-shaped.

Default standard run budget:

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
Parked ideas: 5-10
Rejected examples: 5
```

## 2. Build Source Set

Use `config/source_list.yaml`.
Collect broadly before filtering. Look for frontier, practical, painful, hot,
or surprising sources. Heavy papers can still be useful as inspiration,
contrast, or evidence of a pain point.

Use Google Search as a broad discovery entry point when helpful, especially for
finding project pages, code repositories, follow-ups, critiques, and close prior
art. Record the concrete primary source URL in `RUN_DIR/raw_links.md`, not the
Google results page.

Use 2016 onward as the default lower bound. Recent work should dominate, but
older classic or eye-opening papers can be valuable when their mechanism or
experimental style can be revived for the configured project.

Prefer primary sources:

- official technical reports;
- arXiv / conference papers;
- official technical blogs;
- project pages and repos;
- benchmark docs.

Record raw links in:

```text
RUN_DIR/raw_links.md
```

Before adding sources, check and update the ignored cache:

```text
python scripts/cache_tool.py init
python scripts/cache_tool.py find-source --url <url>
python scripts/cache_tool.py add-source --title "<title>" --url "<url>" --type paper
```

On cache hit, reuse the cached result, record the encounter, and search for
newer follow-ups or different-view sources:

```text
python scripts/cache_tool.py find-source --url <url> --encounter --run-id YYYY_MM_DD
python scripts/cache_tool.py show-source --url <url> --markdown
python scripts/cache_tool.py encounter-source --url <url> --run-id YYYY_MM_DD
```

Repeated discovery is a positive importance signal, not automatic trash. It
should not count as fresh coverage unless it adds a new angle.

Mark serious reads in `raw_links.md` with `[S]` or `[serious]`. Mark time
buckets with `[recent]`, `[mid]`, or `[older-classic]`. Mark source channels
with `[arxiv]`, `[acl]`, `[emnlp]`, `[iclr]`, `[neurips]`, or `[icml]`; each
standard run needs at least one useful source from all six.

Maintain run handoff state in:

```text
RUN_DIR/RUN_STATE.md
```

## 3. Convert Sources to Cards

Use `templates/source_card.md`.

Cards should extract gaps and idea seeds, not only summarize.

## 4. Generate and Filter Ideas

Use `templates/idea_card.md`.

Apply:

- `config/policy.md`
- `config/paper_preferences.yaml`

Before ranking, run an idea-hardening pass. Reject or reframe ideas that are
only simple monitors, filters, gates, or wrappers. A strong idea needs a
non-obvious system property, a surprising claim or figure, and a falsifiable
minimal experiment.

Use the idea cache before accepting or rejecting candidates:

```text
python scripts/cache_tool.py find-idea --title "<title>" --claim "<core claim>"
python scripts/cache_tool.py add-idea --title "<title>" --claim "<core claim>"
python scripts/cache_tool.py reject-idea --title "<title>" --claim "<core claim>" --reason "<reason>"
```

Write:

```text
RUN_DIR/ideas.md
RUN_DIR/ranked_ideas.md
RUN_DIR/rejected_ideas.md
```

## 5. Deep Related-Work Check

For each filtered candidate, check the profile-required closest related works
before debate. This is a collision and feasibility check, not a full survey.

Confirm:

- whether the idea is already done;
- whether the novelty boundary is defensible;
- whether the minimal experiment is realistic;
- which papers, repos, reports, or benchmarks a reviewer would compare against.

Update each idea card before selecting debate candidates.

Use `## Candidate N: <Title>` sections in `ranked_ideas.md`, and list related
works with `- Work N:` bullets.

## 6. Debate Strong Ideas

Use `templates/debate_summary.md`.

Required roles:

- Proposer
- Skeptic
- Reviewer
- Engineer
- Strategist

Debate the number of ideas required by the run profile.
Keep debates concise and decision-oriented.

## 7. Write Main Doc

Use `templates/main_doc_template.md`.

Primary final output:

```text
RUN_DIR/main_doc.md
```

The main doc should be complete enough that a human can understand the run
without opening every intermediate file.

For the top final ideas, include:

- evidence level;
- background and motivation;
- pain point solved;
- previous approaches;
- novelty boundary;
- proposed method;
- expected benefits;
- execution plan;
- baselines;
- metrics;
- expected first figure;
- evidence gaps / unknowns;
- core workflow or pseudocode.

If the sources do not support a field, write `Unknown / needs follow-up`.
Do not invent details.

For lower-ranked final ideas, write concise idea-specific notes covering the
reason to keep the idea, evidence level, closest collision risk, minimal
experiment, and why it is not in the top deep-dive set. Do not reuse the same
paragraph or pseudocode across ideas.

## 8. Write Chinese Final Version

After the full workflow is complete and `main_doc.md` is finished, use
`templates/main_doc_zh_template.md` to create:

```text
RUN_DIR/main_doc_zh.md
```

Intermediate artifacts should be English by default. The Chinese version is a
final delivery artifact, not a requirement for source cards, idea cards, debates,
or partial notes.

## 9. Verify Framework Changes

When changing the harness itself:

```text
python scripts/verify.py
```

When completing a research run:

```text
python scripts/check_run.py RUN_DIR
```

Research output files are ignored by Git; framework files should be committed.
