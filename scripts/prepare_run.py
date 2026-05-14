from __future__ import annotations

import argparse
import json
import os
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RUNS_DIR = ROOT / "runs"
RUN_STATE_TEMPLATE = ROOT / "templates" / "run_state.md"
MAX_DAILY_VERSIONS = 8
LOCK_STALE_SECONDS = 10 * 60

RUN_PROFILES = {
    "short": {
        "expected_duration": "2-3 hours",
        "targets": {
            "raw_links": "90-140",
            "serious_reads": "35-55",
            "source_cards": "18-28",
            "raw_ideas": "45-70",
            "filtered_candidates": "16-24",
            "related_works_per_candidate": "10+",
            "debated_ideas": "8-10",
            "final_ideas": "10-12",
            "deep_final_proposals": "5",
        },
    },
    "standard": {
        "expected_duration": "4-6 hours",
        "targets": {
            "raw_links": "120-220",
            "serious_reads": "50-80",
            "source_cards": "25-40",
            "raw_ideas": "60-90",
            "filtered_candidates": "20-30",
            "related_works_per_candidate": "12+",
            "debated_ideas": "10-12",
            "final_ideas": "12",
            "deep_final_proposals": "5",
        },
    },
    "scheduled": {
        "expected_duration": "2-3 hours",
        "targets": {
            "raw_links": "90-140",
            "serious_reads": "35-55",
            "source_cards": "18-28",
            "raw_ideas": "45-70",
            "filtered_candidates": "16-24",
            "related_works_per_candidate": "10+",
            "debated_ideas": "8-10",
            "final_ideas": "10-12",
            "deep_final_proposals": "5",
        },
    },
}

RUN_FILES = [
    "raw_links.md",
    "ideas.md",
    "ranked_ideas.md",
    "rejected_ideas.md",
    "main_doc.md",
    "main_doc_zh.md",
]

INITIAL_FILE_CONTENT = {
    "raw_links.md": (
        "# Raw Links\n\n"
        "Use one source per line. Mark serious reads with `[S]` or `[serious]`, "
        "time buckets with `[recent]`, `[mid]`, or `[older-classic]`, and source "
        "channels such as `[arxiv]`, `[acl]`, `[emnlp]`, `[iclr]`, `[neurips]`, "
        "or `[icml]`.\n"
    ),
    "ideas.md": (
        "# Raw Ideas\n\n"
        "Use headings like `## Idea 1: Title`. After broad generation, add an "
        "idea-specific hardening pass that names the naive version to avoid, "
        "the non-obvious core, and the eye-opening result.\n"
    ),
    "ranked_ideas.md": (
        "# Ranked Ideas\n\n"
        "Use `## Candidate N: Title` sections. Each filtered candidate should "
        "include a `### Closest Related Work` block with candidate-specific "
        "`- Work N:` entries and collision notes.\n"
    ),
    "rejected_ideas.md": (
        "# Rejected and Parked Ideas\n\n"
        "Record shallow, duplicate, parked, or rejected ideas so future runs do "
        "not rediscover the same weak forms.\n"
    ),
    "main_doc.md": (
        "# Main Research Radar Summary\n\n"
        "Write this only after source scanning, related-work checks, debates, "
        "and final ranking are complete. Follow `templates/main_doc_template.md`.\n"
    ),
    "main_doc_zh.md": (
        "# 中文研究雷达总结\n\n"
        "<!-- 只在 main_doc.md 完成后填写。这里应是中文重写版；技术术语、论文名、"
        "benchmark 名和方法名可以保留英文，但解释性正文应使用中文。 -->\n"
    ),
}

RUN_DIRS = [
    "source_cards",
    "debates",
]


def today_id() -> str:
    return datetime.now().strftime("%Y_%m_%d")


def display_date(date_id: str) -> str:
    return date_id.replace("_", "-")


def validate_date_id(date_id: str) -> None:
    try:
        datetime.strptime(date_id, "%Y_%m_%d")
    except ValueError as exc:
        raise SystemExit(f"date must use YYYY_MM_DD, got: {date_id}") from exc


def ensure_inside_root(path: Path, label: str) -> None:
    try:
        path.relative_to(ROOT)
    except ValueError as exc:
        raise SystemExit(f"{label} must stay inside the current project repository: {path}") from exc


def version_name(version: int) -> str:
    return f"v{version}"


def version_number(path: Path) -> int | None:
    name = path.name.lower()
    if not name.startswith("v"):
        return None
    suffix = name[1:]
    if not suffix.isdigit():
        return None
    value = int(suffix)
    if value < 1:
        return None
    return value


def existing_versions(day_dir: Path) -> set[int]:
    if not day_dir.exists():
        return set()
    values: set[int] = set()
    for child in day_dir.iterdir():
        if child.is_dir():
            value = version_number(child)
            if value is not None:
                values.add(value)
    return values


def next_version(day_dir: Path, max_versions: int) -> int:
    used = existing_versions(day_dir)
    for value in range(1, max_versions + 1):
        if value not in used:
            return value
    raise SystemExit(f"no free version slots under {day_dir}; expected v1..v{max_versions}")


def lock_is_stale(lock_path: Path) -> bool:
    try:
        age = time.time() - lock_path.stat().st_mtime
    except FileNotFoundError:
        return False
    return age > LOCK_STALE_SECONDS


@contextmanager
def allocation_lock(day_dir: Path):
    day_dir.mkdir(parents=True, exist_ok=True)
    lock_path = day_dir / ".version.lock"
    lock_fd: int | None = None
    for _ in range(60):
        try:
            lock_fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_RDWR)
            os.write(lock_fd, f"pid={os.getpid()} created_at={datetime.now().isoformat()}\n".encode("utf-8"))
            break
        except FileExistsError:
            if lock_is_stale(lock_path):
                try:
                    lock_path.unlink()
                    continue
                except FileNotFoundError:
                    continue
            time.sleep(1)
    if lock_fd is None:
        raise SystemExit(f"could not acquire version allocation lock: {lock_path}")
    try:
        yield
    finally:
        os.close(lock_fd)
        try:
            lock_path.unlink()
        except FileNotFoundError:
            pass


def resolve_profile(profile: str | None, scheduled: bool) -> str:
    if profile:
        return profile
    return "scheduled" if scheduled else "standard"


def apply_profile_to_state(state_text: str, profile_data: dict) -> str:
    targets = profile_data["targets"]
    replacements = {
        "| Scan time | 4-6 hours |": f"| Scan time | {profile_data['expected_duration']} |",
        "| Raw links | 120-220 |": f"| Raw links | {targets['raw_links']} |",
        "| Serious reads | 50-80 |": f"| Serious reads | {targets['serious_reads']} |",
        "| Source cards | 25-40 |": f"| Source cards | {targets['source_cards']} |",
        "| Raw ideas | 60-90 |": f"| Raw ideas | {targets['raw_ideas']} |",
        "| Filtered candidates | 20-30 |": f"| Filtered candidates | {targets['filtered_candidates']} |",
        "| Related works per candidate | 12+ |": (
            f"| Related works per candidate | {targets['related_works_per_candidate']} |"
        ),
        "| Debated ideas | 10-12 |": f"| Debated ideas | {targets['debated_ideas']} |",
        "| Final ideas | 12 |": f"| Final ideas | {targets['final_ideas']} |",
    }
    for old, new in replacements.items():
        state_text = state_text.replace(old, new)
    return state_text


def initialize_run_dir(
    run_dir: Path,
    date_id: str,
    version: int,
    scheduled: bool,
    interval_hours: int,
    profile: str,
) -> None:
    profile_data = RUN_PROFILES[profile]
    run_dir.mkdir(parents=False, exist_ok=False)
    for dirname in RUN_DIRS:
        (run_dir / dirname).mkdir()
    for filename in RUN_FILES:
        (run_dir / filename).write_text(INITIAL_FILE_CONTENT.get(filename, ""), encoding="utf-8")

    state_text = RUN_STATE_TEMPLATE.read_text(encoding="utf-8")
    state_text = state_text.replace("YYYY-MM-DD", display_date(date_id))
    state_text = state_text.replace("- Date:", f"- Date: {display_date(date_id)}")
    state_text = state_text.replace("- Version:", f"- Version: {version_name(version)}")
    state_text = state_text.replace("- Run directory:", f"- Run directory: {run_dir}")
    state_text = state_text.replace("- Desired output:", f"- Desired output: {profile} profile")
    state_text = state_text.replace("- Run profile:", f"- Run profile: {profile}")
    state_text = apply_profile_to_state(state_text, profile_data)
    (run_dir / "RUN_STATE.md").write_text(state_text, encoding="utf-8")

    manifest = {
        "date": date_id,
        "version": version_name(version),
        "run_dir": str(run_dir),
        "profile": profile,
        "expected_duration": profile_data["expected_duration"],
        "targets": profile_data["targets"],
        "scheduled": scheduled,
        "scheduled_interval_hours": interval_hours,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "status": "allocated",
    }
    (run_dir / "VERSION.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def allocate_run(args: argparse.Namespace) -> dict:
    date_id = args.date or today_id()
    validate_date_id(date_id)
    profile = resolve_profile(args.profile, args.scheduled)
    profile_data = RUN_PROFILES[profile]
    if args.runs_dir:
        requested_runs_dir = Path(args.runs_dir)
        runs_dir = requested_runs_dir.resolve() if requested_runs_dir.is_absolute() else (ROOT / requested_runs_dir).resolve()
    else:
        runs_dir = DEFAULT_RUNS_DIR
    ensure_inside_root(runs_dir, "--runs-dir")
    day_dir = runs_dir / date_id

    if args.dry_run:
        version = next_version(day_dir, args.max_versions)
        run_dir = day_dir / version_name(version)
        return {
            "date": date_id,
            "version": version_name(version),
            "run_dir": str(run_dir),
            "profile": profile,
            "expected_duration": profile_data["expected_duration"],
            "targets": profile_data["targets"],
            "created": False,
            "scheduled": args.scheduled,
            "interval_hours": args.interval_hours,
            "max_versions": args.max_versions,
        }

    with allocation_lock(day_dir):
        version = next_version(day_dir, args.max_versions)
        run_dir = day_dir / version_name(version)
        initialize_run_dir(run_dir, date_id, version, args.scheduled, args.interval_hours, profile)
        created = True

    return {
        "date": date_id,
        "version": version_name(version),
        "run_dir": str(run_dir),
        "profile": profile,
        "expected_duration": profile_data["expected_duration"],
        "targets": profile_data["targets"],
        "created": created,
        "scheduled": args.scheduled,
        "interval_hours": args.interval_hours,
        "max_versions": args.max_versions,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Allocate a versioned Research Radar run directory.")
    parser.add_argument("--date", help="Date folder in YYYY_MM_DD format. Defaults to today.")
    parser.add_argument("--runs-dir", help="Base runs directory. Defaults to ./runs.")
    parser.add_argument("--max-versions", type=int, default=MAX_DAILY_VERSIONS, help="Maximum versions per day.")
    parser.add_argument("--interval-hours", type=int, default=3, help="Scheduled run interval in hours.")
    parser.add_argument("--scheduled", action="store_true", help="Mark the allocated run as scheduled.")
    parser.add_argument("--profile", choices=RUN_PROFILES.keys(), help="Run target profile. Defaults to scheduled for scheduled runs, otherwise standard.")
    parser.add_argument("--dry-run", action="store_true", help="Print the next run directory without creating it.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.max_versions < 1:
        raise SystemExit("--max-versions must be >= 1")
    result = allocate_run(args)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        status = "created" if result["created"] else "would create"
        print(f"{status}: {result['run_dir']}")
        print(f"version: {result['version']}")
        print(f"profile: {result['profile']} ({result['expected_duration']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
