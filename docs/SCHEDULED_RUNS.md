# Scheduled Runs

This project supports scheduled research runs by allocating versioned run
directories. It does not create an external OS, Codex, or Claude scheduler by
itself.

## Directory Contract

Every run writes into a version subdirectory under the current date:

```text
runs/YYYY_MM_DD/
  v1/
  v2/
  v3/
  v4/
  v5/
  v6/
  v7/
  v8/
```

For a 3-hour cadence, a day has at most 8 scheduled runs. Scheduled runs use
the `scheduled` profile by default, which targets 2-3 hours. Results must not
be written directly into `runs/YYYY_MM_DD/`.

## Allocate a Run Directory

Before a scheduled or manual run starts, allocate a run directory:

```text
python scripts/prepare_run.py --scheduled --json
```

The script returns:

```json
{
  "date": "YYYY_MM_DD",
  "version": "v1",
  "run_dir": "D:/.../runs/YYYY_MM_DD/v1",
  "profile": "scheduled",
  "expected_duration": "2-3 hours",
  "created": true,
  "scheduled": true,
  "interval_hours": 3,
  "max_versions": 8
}
```

Use the returned `run_dir` as the only output directory for that run.

Manual test allocation:

```text
python scripts/prepare_run.py --json
```

Dry run:

```text
python scripts/prepare_run.py --dry-run --json
```

## Bug Guards

`prepare_run.py` protects against common scheduled-run bugs:

- automatic version increment from `v1` to `v8`;
- no overwrite of an existing version directory;
- atomic allocation lock at `runs/YYYY_MM_DD/.version.lock`;
- stale allocation lock cleanup;
- initialized artifacts in every version directory;
- `VERSION.json` manifest written into each run directory;
- hard failure after `v8` to avoid silently mixing more than 8 runs in one day.

Initialized Markdown artifacts contain lightweight format hints only. They are
not completed research content, and `scripts/check_run.py` remains the
acceptance gate.

The lock only protects version allocation. It does not lock the whole research
run, because each version directory is independent.

For an external scheduler such as Codex cron, also use the whole-run guard:

```text
python scripts/scheduled_guard.py acquire --json
```

If it returns `status: locked`, skip this scheduled tick instead of starting a
second research run. This prevents a 3-hour trigger from overlapping a previous
run and competing for cache, web, or source-budget state.

Release the guard after `scripts/check_run.py` passes or after a clean handoff
has been written:

```text
python scripts/scheduled_guard.py release --json
```

The guard writes `runs/.scheduled_run.lock`, which is ignored by Git. It treats
locks older than 8 hours as stale by default.

## Scheduled Runner Contract

An external scheduler that runs every 3 hours should perform this bootstrap:

```text
python scripts/scheduled_guard.py acquire --json
python scripts/verify.py
python scripts/cache_tool.py init
python scripts/prepare_run.py --scheduled --json
```

Then it should pass the returned `run_dir` to the agent prompt and require all
research artifacts to be written under that directory.

After the run completes:

```text
python scripts/check_run.py runs/YYYY_MM_DD/vN
python scripts/scheduled_guard.py release --json
```

If a run is interrupted, resume from that exact version directory. Do not create
a new version for a resume unless it is a new scheduled run.
