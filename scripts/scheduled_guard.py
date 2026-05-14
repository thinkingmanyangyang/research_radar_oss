from __future__ import annotations

import argparse
import json
import os
import socket
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNS_DIR = ROOT / "runs"
LOCK_PATH = RUNS_DIR / ".scheduled_run.lock"
DEFAULT_STALE_HOURS = 8.0


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def read_lock() -> dict:
    try:
        return json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        return {"raw": LOCK_PATH.read_text(encoding="utf-8", errors="replace")}


def lock_age_seconds(lock_data: dict) -> float | None:
    acquired_at = parse_timestamp(lock_data.get("acquired_at"))
    if acquired_at is None:
        return None
    return max(0.0, (now_utc() - acquired_at).total_seconds())


def is_stale(lock_data: dict, stale_hours: float) -> bool:
    age = lock_age_seconds(lock_data)
    if age is None:
        try:
            age = max(0.0, time.time() - LOCK_PATH.stat().st_mtime)
        except FileNotFoundError:
            return False
    return age > stale_hours * 60 * 60


def print_json(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))


def acquire(args: argparse.Namespace) -> int:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    existing = read_lock()
    if existing and not is_stale(existing, args.stale_hours):
        print_json(
            {
                "status": "locked",
                "action": "skip_scheduled_run",
                "lock_path": str(LOCK_PATH),
                "lock": existing,
                "age_seconds": lock_age_seconds(existing),
                "reason": "another scheduled research run appears active",
            }
        )
        return 1
    if existing:
        try:
            LOCK_PATH.unlink()
        except FileNotFoundError:
            pass

    token = uuid.uuid4().hex
    payload = {
        "token": token,
        "status": "active",
        "acquired_at": now_utc().isoformat(),
        "stale_after_hours": args.stale_hours,
        "pid": os.getpid(),
        "host": socket.gethostname(),
        "cwd": str(ROOT),
        "note": "Guards the whole scheduled research run; prepare_run.py separately guards version allocation.",
    }
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    try:
        fd = os.open(str(LOCK_PATH), flags)
    except FileExistsError:
        print_json(
            {
                "status": "locked",
                "action": "skip_scheduled_run",
                "lock_path": str(LOCK_PATH),
                "lock": read_lock(),
                "reason": "lock appeared during acquisition",
            }
        )
        return 1
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print_json({"status": "acquired", "lock_path": str(LOCK_PATH), "token": token})
    return 0


def release(args: argparse.Namespace) -> int:
    lock = read_lock()
    if not lock:
        print_json({"status": "absent", "lock_path": str(LOCK_PATH)})
        return 0
    if args.token and lock.get("token") != args.token:
        print_json(
            {
                "status": "token_mismatch",
                "lock_path": str(LOCK_PATH),
                "expected": lock.get("token"),
                "provided": args.token,
            }
        )
        return 1
    try:
        LOCK_PATH.unlink()
    except FileNotFoundError:
        pass
    print_json({"status": "released", "lock_path": str(LOCK_PATH)})
    return 0


def status(_: argparse.Namespace) -> int:
    lock = read_lock()
    if not lock:
        print_json({"status": "absent", "lock_path": str(LOCK_PATH)})
        return 0
    print_json({"status": "locked", "lock_path": str(LOCK_PATH), "age_seconds": lock_age_seconds(lock), "lock": lock})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Guard whole scheduled Research Radar runs from overlap.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    acquire_parser = subparsers.add_parser("acquire", help="Acquire the whole-run scheduled lock.")
    acquire_parser.add_argument("--stale-hours", type=float, default=DEFAULT_STALE_HOURS)
    acquire_parser.add_argument("--json", action="store_true", help="Reserved for symmetry; output is always JSON.")
    acquire_parser.set_defaults(func=acquire)

    release_parser = subparsers.add_parser("release", help="Release the whole-run scheduled lock.")
    release_parser.add_argument("--token", default="", help="Optional token returned by acquire.")
    release_parser.add_argument("--json", action="store_true", help="Reserved for symmetry; output is always JSON.")
    release_parser.set_defaults(func=release)

    status_parser = subparsers.add_parser("status", help="Show the current scheduled lock state.")
    status_parser.add_argument("--json", action="store_true", help="Reserved for symmetry; output is always JSON.")
    status_parser.set_defaults(func=status)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "stale_hours", DEFAULT_STALE_HOURS) <= 0:
        raise SystemExit("--stale-hours must be positive")
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
