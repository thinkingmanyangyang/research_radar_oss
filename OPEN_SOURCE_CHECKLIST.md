# Open-Source Checklist

Before publishing this repository:

- choose and add a license;
- replace example directions in `config/research_directions.yaml`;
- replace example preferences in `config/paper_preferences.yaml` if needed;
- review `config/source_list.yaml` for project-specific source channels;
- run `python scripts/verify.py`;
- confirm no `runs/`, `cache/`, or `sources/raw/` artifacts are tracked;
- decide whether Chinese final output support should remain enabled for your audience.

This template intentionally excludes private run history, cache contents, and
project-specific research preferences.
