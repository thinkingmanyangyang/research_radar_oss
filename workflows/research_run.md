# Research Run Workflow

This is the only workflow for v0.

## Goal

Find high-quality frontier research ideas under the policy in `config/policy.md`.

## Inputs

- Target direction.
- Date.
- Resource ceiling.
- Number of ideas wanted.

Concrete direction defaults are configured in `config/research_directions.yaml`.
Preferred idea and paper shapes are configured in `config/paper_preferences.yaml`.

## Startup

Before starting or resuming a run, follow:

```text
docs/STARTUP_AND_CONTINUITY.md
```

Initialize or reuse the ignored cache:

```text
python scripts/cache_tool.py init
```

Use `docs/CACHE_AND_RUN_CHECKS.md` for source deduplication, idea
deduplication, raw-link formatting, and completed-run acceptance checks.

Allocate a versioned run directory before writing artifacts:

```text
python scripts/prepare_run.py --json
```

For 2-3 hour runs, use:

```text
python scripts/prepare_run.py --profile short --json
```

For scheduled every-3-hours runs, use:

```text
python scripts/scheduled_guard.py acquire --json
python scripts/prepare_run.py --scheduled --json
```

Use the returned `run_dir` as `RUN_DIR` for every artifact below. Scheduled
runs write under `runs/YYYY_MM_DD/v1` through `runs/YYYY_MM_DD/v8`.
If the scheduled guard reports an active lock, skip that scheduled tick instead
of overlapping an in-progress run. Release the guard after the
completed-run check passes or after writing a clean handoff.

## Default Run Budget

Use these standard-profile defaults unless the user asks for a shorter or longer
run. If `VERSION.json` records `short` or `scheduled`, use that profile's target
counts instead.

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

## Completion Quality Gates

The run is not complete just because the quantities are met. Completion is an
external predicate checked by `scripts/check_run.py`.

The following patterns are invalid:

- source cards that reuse the same `Pain Point`, `Gap`, or `Inspiration Value`
  paragraph across many sources;
- raw ideas whose hardening pass repeats the same generic non-obvious-property
  sentence;
- related-work lists where every collision note says only that the work is
  "related to the setting" but does not isolate the current property;
- debates whose Proposer, Skeptic, Reviewer, Engineer, or Strategist comments
  are interchangeable across ideas;
- final proposal sections that reuse the same `Previous Approaches`,
  `Expected Benefits`, `Execution Plan`, or pseudocode;
- Chinese final docs that leave full English explanatory sentences in place.

Generated scripts may be used for formatting or counting, but do not use a
monolithic run-local artifact generator to invent or expand research content.
The content must come from the intermediate notes, source cards, related-work
checks, and debates.

## Step 1: Scan Sources

Use `config/source_list.yaml`.
Scan broadly before filtering: collect frontier, practical, painful, popular,
and surprising sources even when they do not yet match
`config/paper_preferences.yaml`. Preferences should not narrow the first search
too early.

Do not limit source search to the last one or two years. Use 2016 onward as the
default historical range, with recent work dominant and a smaller slice for
classic, conceptually surprising, or eye-opening older papers.

Record links in:

```text
RUN_DIR/raw_links.md
```

Initialize and maintain run state in:

```text
RUN_DIR/RUN_STATE.md
```

Use `templates/run_state.md`.

Prefer primary sources: papers, official reports, official blogs, project pages, repos, benchmark docs.

Before adding a source, check the cache with `scripts/cache_tool.py find-source`.
After selecting a useful source, add it with `scripts/cache_tool.py add-source`.
The source cache writes both a SQLite index and human-readable mirrors under
ignored `cache/`.

If a cached source is found again, reuse the cached result, record the repeated
encounter with `find-source --encounter` or `encounter-source`, and then search
for newer follow-ups, replications, critiques, repos, or adjacent sources.
Repeated discovery is an importance signal, but it should not replace fresh
coverage unless it adds a new angle.

On cache hit, read the returned `note_path` or run
`scripts/cache_tool.py show-source --url <url> --markdown` before deciding
whether deeper reading is still needed.

Use one raw-link line per source. Mark serious reads with `[S]` or `[serious]`
and mark time buckets with `[recent]`, `[mid]`, or `[older-classic]` so
`scripts/check_run.py` can count coverage and distribution.

Every standard run must include at least one useful source from each required
channel: `[arxiv]`, `[acl]`, `[emnlp]`, `[iclr]`, `[neurips]`, and `[icml]`.
Do not finish source scanning until all six channel tags appear in
`raw_links.md`.

## Step 2: Make Source Cards

Use `templates/source_card.md`.
Source cards may include heavy or non-preferred work if it reveals a useful
trend, pain point, failure mode, mechanism, or negative example.

Write cards under:

```text
RUN_DIR/source_cards/
```

Each card must extract:

- core claim;
- method or system;
- pain point;
- missing gap;
- low-code idea seeds.

Each card must be source-specific. Do not reuse the same pain point, gap, or
inspiration paragraph across many cards. If two cards have the same generic
paragraph, rewrite them until each card names the source's own mechanism,
failure mode, or unresolved gap.

Include the cache key, DOI, arXiv id, or normalized URL when available.

## Step 3: Generate Ideas

Use `templates/idea_card.md`.
Use `config/paper_preferences.yaml` while generating ideas, not only while
ranking them. This is where the process switches from broad source collection
to preference-shaped idea generation.

Before filtering, run an idea-hardening pass. For every promising raw idea,
write the naive version to avoid, then upgrade it into a deeper version with:

- a non-obvious system property or latent capability;
- a surprising claim, figure, or failure case;
- a mechanism that is more than a generic monitor/filter/router/controller;
- a minimal experiment that could falsify the surprising claim;
- a clear reason why existing work would not already imply the result.

The hardening pass must be idea-specific. Do not paste the same list of
"causal sensitivity / invariance / phase boundary" properties onto every idea.
Name the single property that actually belongs to that idea, and reject the idea
if that property cannot be made specific.

Write ideas under:

```text
RUN_DIR/ideas.md
```

Generate more than needed, then filter hard.
Reject or reframe shallow engineering ideas before ranking.

Before accepting a candidate, check `scripts/cache_tool.py find-idea`. After
ranking, add live ideas with `add-idea` and shallow or duplicated ideas with
`reject-idea`.

## Step 4: Filter and Rank

Apply `config/policy.md`.
Apply `config/paper_preferences.yaml` to prefer lightweight, plug-in mechanisms,
local first signals, latent capability diagnostics, and reusable research lines
over heavy framework rewrites.

Depth gate: candidates with no non-obvious insight, no surprising test, or only
"add a detector/score/gate" as the contribution are not ready for debate.

Write:

```text
RUN_DIR/ranked_ideas.md
RUN_DIR/rejected_ideas.md
```

Use `## Candidate N: <Title>` sections in `ranked_ideas.md`. Each filtered
candidate should carry its closest-related-work list so the completed-run
checker can validate depth.

## Step 5: Deep Related-Work Check

For each of the 20-30 filtered candidates, find at least 12 closest related
works before debate. This is not a full survey; it is a collision and feasibility
check.
For `short` and `scheduled` profiles, use the filtered-candidate and
related-work counts recorded in `VERSION.json`.

Confirm:

- whether the idea is already done;
- whether the novelty boundary is defensible;
- whether the minimal experiment is realistic;
- which exact papers, repos, or reports a reviewer would compare against.

For each `- Work N:` item, include a short collision note that says what the
work actually did and what exact boundary remains. A generic note such as
"related to the setting but does not isolate this property" does not count.

Update the idea cards before debate.

Keep the related-work list in each `ranked_ideas.md` candidate section using
`- Work 1:` through at least `- Work 12:`.

## Step 6: Debate Top Ideas

Use `templates/debate_summary.md`.

Only debate 10-12 ideas that passed the filter and related-work check.
For `short` and `scheduled` profiles, use the debate count recorded in
`VERSION.json`.
The debate must include idea-specific objections. A debate that can be reused
unchanged for another idea is not a valid debate.

## Step 7: Write Main Doc

Use `templates/main_doc_template.md`.

Primary final output:

```text
RUN_DIR/main_doc.md
```

The main doc is the one file the user should read to understand the run.

Write full proposal-style explanations for the top 5 final ideas. For ideas
ranked 6-12, write concise but still idea-specific notes. This keeps the final
report deep where it matters and reduces template filling.

For each top 5 idea, include:

- evidence level;
- background and motivation;
- pain point solved;
- previous approaches and why they are insufficient;
- novelty boundary;
- proposed method;
- expected benefits;
- execution plan;
- baselines;
- metrics;
- expected first figure;
- evidence gaps or unknowns;
- core workflow or pseudocode.

For ideas 6-12, include:

- evidence level;
- one-paragraph rationale;
- closest collision risk;
- minimal experiment;
- why it is not in the top 5 deep-dive set.

Do not reuse the same previous-approaches paragraph, expected-benefits
paragraph, execution plan, or pseudocode across ideas.
The added final-report fields must come from source cards, ranked ideas,
related-work notes, or debates. If the run artifacts do not support a field,
write `Unknown / needs follow-up` and state the missing evidence instead of
inventing details.

## Step 8: Write Chinese Final Version

Only after the full research workflow and `main_doc.md` are complete, create a
Chinese final version.

Use `templates/main_doc_zh_template.md`.

Intermediate artifacts should be English by default. Do not translate source
cards, idea cards, debates, or partial notes unless the user explicitly asks.

Chinese final output:

```text
RUN_DIR/main_doc_zh.md
```

The Chinese final version is a Chinese rewrite, not a partial translation.
Technical terms, paper names, benchmark names, method names, and metrics may
remain in English, but explanatory sentences must be Chinese. Full English
motivation, pain-point, method, or benefit sentences are invalid.

## Completion

For framework changes, run:

```text
python scripts/verify.py
```

For research runs, make sure both final outputs exist:

```text
RUN_DIR/main_doc.md
RUN_DIR/main_doc_zh.md
```

Then run:

```text
python scripts/check_run.py RUN_DIR
```

`main_doc.md` should include sources, top ideas, rejected ideas, and next
actions. `main_doc_zh.md` should be written after all results are complete.
