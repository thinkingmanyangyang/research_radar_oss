# Research Policy

This is the compact policy for the open-source template. Keep it short and
enforceable.

## Project Boundary

Agents may operate inside this repository.

The only hard boundary is:

```text
Do not operate outside the current project repository.
```

## Target Ideas

Prefer ideas that are:

- related to the configured research directions;
- connected to a real pain point;
- testable with a small first experiment;
- built around a non-obvious mechanism, property, or failure mode;
- able to produce at least one useful figure, failure case, or causal result;
- clear about closest related work;
- explicit about uncertainty and limitations;
- able to grow into follow-up work without requiring a large platform first.

## Compute Classes

| Class | Meaning | Policy |
|---|---|---|
| C0 | Literature, taxonomy, protocol, no experiment | Prefer |
| C1 | CPU / small scripts | Prefer |
| C2 | Consumer GPU / cheap single GPU | Prefer |
| C3 | Single accelerator-class GPU | Accept |
| C4 | Small multi-GPU run | Accept for strong ideas |
| C5 | Larger multi-GPU run | Park unless the first signal is already strong |
| C6 | Private infrastructure or very large run | Park |

## Score

Use 0-10 scores.

| Dimension | Weight |
|---|---:|
| Pain Point | 0.15 |
| Novelty | 0.20 |
| Depth / Non-Obvious Insight | 0.20 |
| Feasibility | 0.15 |
| Low-Code / Fast Experiment | 0.10 |
| Follow-Up Potential | 0.15 |
| Direction Fit | 0.05 |

Hard gates:

- novelty below 6: reject or reframe;
- depth / non-obvious insight below 7: reject or reframe;
- pain point below 6: reject;
- no closest related work: not ready;
- no minimal experiment: not ready;
- no evidence plan: not ready;
- generic wrapper with no deeper mechanism: reject or reframe;
- C6 compute: park.

## Simple States

Use only these states in v0:

- `RAW`
- `KEEP`
- `DEBATE`
- `TOP_IDEA`
- `PARK`
- `REJECT`

## Debate Roles

For top candidates, run five short roles:

- Proposer: strongest version.
- Skeptic: attack novelty, feasibility, practical utility, and obviousness.
- Reviewer: rejection risk and paper-level contribution.
- Engineer: code, data, and compute.
- Strategist: follow-up potential and reusable insight.

The debate output should be short and decision-oriented.
