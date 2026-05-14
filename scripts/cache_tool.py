from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = ROOT / "cache"
SOURCE_DB = CACHE_DIR / "research_cache.sqlite3"
SOURCE_JSONL = CACHE_DIR / "source_index.jsonl"
SOURCE_MD = CACHE_DIR / "source_index.md"
SOURCE_ENCOUNTERS_JSONL = CACHE_DIR / "source_encounters.jsonl"
SOURCE_ENCOUNTERS_MD = CACHE_DIR / "source_encounters.md"
SOURCE_NOTES_DIR = CACHE_DIR / "source_notes"
IDEA_JSONL = CACHE_DIR / "idea_index.jsonl"
REJECTED_JSONL = CACHE_DIR / "rejected_ideas.jsonl"

TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "ref", "fbclid", "gclid"}
WORD_RE = re.compile(r"[a-z0-9]+")
ARXIV_URL_RE = re.compile(
    r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5})(?:v\d+)?(?:\.pdf)?",
    re.IGNORECASE,
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ensure_cache() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    SOURCE_NOTES_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(SOURCE_DB) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sources (
                source_key TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                url TEXT,
                normalized_url TEXT,
                source_type TEXT,
                doi TEXT,
                arxiv_id TEXT,
                date TEXT,
                tags TEXT,
                notes TEXT,
                summary TEXT,
                gap TEXT,
                idea_seeds TEXT,
                created_at TEXT NOT NULL,
                first_seen_at TEXT,
                last_seen_at TEXT,
                seen_count INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        ensure_source_columns(conn)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_sources_url ON sources(normalized_url)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_sources_doi ON sources(doi)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_sources_arxiv ON sources(arxiv_id)")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS source_encounters (
                encounter_id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_key TEXT NOT NULL,
                run_id TEXT,
                query TEXT,
                context TEXT,
                seen_at TEXT NOT NULL,
                FOREIGN KEY(source_key) REFERENCES sources(source_key)
            )
            """
        )
    if not SOURCE_MD.exists():
        SOURCE_MD.write_text(
            "# Source Index\n\n"
            "| Created | Key | Type | Title | URL | DOI | arXiv | Tags | Notes |\n"
            "|---|---|---|---|---|---|---|---|---|\n",
            encoding="utf-8",
        )
    if not SOURCE_ENCOUNTERS_MD.exists():
        SOURCE_ENCOUNTERS_MD.write_text(
            "# Source Encounters\n\n"
            "| Seen At | Key | Run | Query | Context |\n"
            "|---|---|---|---|---|\n",
            encoding="utf-8",
        )
    for path in (SOURCE_JSONL, SOURCE_ENCOUNTERS_JSONL, IDEA_JSONL, REJECTED_JSONL):
        path.touch(exist_ok=True)


def ensure_source_columns(conn: sqlite3.Connection) -> None:
    columns = {row[1] for row in conn.execute("PRAGMA table_info(sources)").fetchall()}
    if "first_seen_at" not in columns:
        conn.execute("ALTER TABLE sources ADD COLUMN first_seen_at TEXT")
    if "last_seen_at" not in columns:
        conn.execute("ALTER TABLE sources ADD COLUMN last_seen_at TEXT")
    if "seen_count" not in columns:
        conn.execute("ALTER TABLE sources ADD COLUMN seen_count INTEGER NOT NULL DEFAULT 1")
    if "summary" not in columns:
        conn.execute("ALTER TABLE sources ADD COLUMN summary TEXT")
    if "gap" not in columns:
        conn.execute("ALTER TABLE sources ADD COLUMN gap TEXT")
    if "idea_seeds" not in columns:
        conn.execute("ALTER TABLE sources ADD COLUMN idea_seeds TEXT")
    conn.execute("UPDATE sources SET first_seen_at = created_at WHERE first_seen_at IS NULL")
    conn.execute("UPDATE sources SET last_seen_at = created_at WHERE last_seen_at IS NULL")


def normalize_url(url: str | None) -> str:
    if not url:
        return ""
    parts = urlsplit(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.lower() not in TRACKING_PARAMS])
    path = parts.path.rstrip("/") or parts.path
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, query, ""))


def normalize_doi(doi: str | None) -> str:
    if not doi:
        return ""
    value = doi.strip().lower()
    value = value.removeprefix("https://doi.org/")
    value = value.removeprefix("http://doi.org/")
    value = value.removeprefix("doi:")
    return value.strip()


def normalize_arxiv(arxiv_id: str | None) -> str:
    if not arxiv_id:
        return ""
    value = arxiv_id.strip().lower()
    value = value.removeprefix("arxiv:")
    value = value.removeprefix("https://arxiv.org/abs/")
    return value


def arxiv_from_url(url: str | None) -> str:
    if not url:
        return ""
    match = ARXIV_URL_RE.search(url.strip())
    return match.group(1).lower() if match else ""


def normalize_text(text: str) -> str:
    return " ".join(WORD_RE.findall(text.lower()))


def short_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def safe_filename(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", value)[:120]


def source_note_path(source_key_value: str) -> Path:
    return SOURCE_NOTES_DIR / f"{safe_filename(source_key_value)}.md"


def source_key_candidates(title: str, url: str = "", doi: str = "", arxiv_id: str = "") -> list[str]:
    normalized_doi = normalize_doi(doi)
    normalized_arxiv = normalize_arxiv(arxiv_id) or arxiv_from_url(url)
    normalized_url = normalize_url(url)
    candidates: list[str] = []
    if normalized_doi:
        candidates.append(f"doi:{normalized_doi}")
    if normalized_arxiv:
        candidates.append(f"arxiv:{normalized_arxiv}")
    if normalized_url:
        candidates.append(f"url:{short_hash(normalized_url)}")
    if normalize_text(title):
        candidates.append(f"title:{short_hash(normalize_text(title))}")
    if not candidates:
        candidates.append("title:" + short_hash(""))
    return list(dict.fromkeys(candidates))


def source_key(title: str, url: str = "", doi: str = "", arxiv_id: str = "") -> str:
    return source_key_candidates(title, url, doi, arxiv_id)[0]


def idea_key(title: str, claim: str) -> str:
    return short_hash(normalize_text(f"{title} {claim}"))


def append_jsonl(path: Path, record: dict) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def escape_md(value: str | None) -> str:
    if not value:
        return ""
    return value.replace("|", "\\|").replace("\n", " ").strip()


def append_source_md(record: dict) -> None:
    row = [
        record.get("created_at", ""),
        record.get("source_key", ""),
        record.get("source_type", ""),
        record.get("title", ""),
        record.get("url", ""),
        record.get("doi", ""),
        record.get("arxiv_id", ""),
        record.get("tags", ""),
        record.get("notes", ""),
    ]
    with SOURCE_MD.open("a", encoding="utf-8") as handle:
        handle.write("| " + " | ".join(escape_md(str(item)) for item in row) + " |\n")


def all_source_records(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        """
        SELECT source_key, title, url, source_type, doi, arxiv_id, tags, notes,
               seen_count, first_seen_at, last_seen_at, date, summary, gap, idea_seeds
        FROM sources
        ORDER BY first_seen_at ASC, source_key ASC
        """
    ).fetchall()
    return [row_to_source_record(row) for row in rows]


def rewrite_source_mirrors(conn: sqlite3.Connection) -> None:
    records = all_source_records(conn)
    SOURCE_JSONL.write_text(
        "".join(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n" for record in records),
        encoding="utf-8",
    )
    SOURCE_MD.write_text(
        "# Source Index\n\n"
        "| Created | Key | Type | Title | URL | DOI | arXiv | Tags | Notes |\n"
        "|---|---|---|---|---|---|---|---|---|\n",
        encoding="utf-8",
    )
    for record in records:
        append_source_md(
            {
                "created_at": record.get("first_seen_at") or "",
                "source_key": record.get("source_key") or "",
                "source_type": record.get("source_type") or "",
                "title": record.get("title") or "",
                "url": record.get("url") or "",
                "doi": record.get("doi") or "",
                "arxiv_id": record.get("arxiv_id") or "",
                "tags": record.get("tags") or "",
                "notes": record.get("notes") or "",
            }
        )


def source_note_markdown(record: dict, encounters: list[dict] | None = None) -> str:
    encounters = encounters or []
    encounter_lines = "\n".join(
        f"- {item.get('seen_at', '')} | run={item.get('run_id', '')} | query={item.get('query', '')} | {item.get('context', '')}"
        for item in encounters[-20:]
    )
    return (
        f"# Cached Source: {record.get('title', '')}\n\n"
        "## Metadata\n\n"
        f"- Cache key: {record.get('source_key', '')}\n"
        f"- Type: {record.get('source_type', '')}\n"
        f"- URL: {record.get('url', '')}\n"
        f"- DOI: {record.get('doi', '')}\n"
        f"- arXiv ID: {record.get('arxiv_id', '')}\n"
        f"- Date: {record.get('date', '')}\n"
        f"- Tags: {record.get('tags', '')}\n"
        f"- First seen: {record.get('first_seen_at', '')}\n"
        f"- Last seen: {record.get('last_seen_at', '')}\n"
        f"- Seen count: {record.get('seen_count', '')}\n\n"
        "## Cached Summary\n\n"
        f"{record.get('summary', '') or record.get('notes', '') or 'No cached summary yet.'}\n\n"
        "## Cached Gap / Reuse Notes\n\n"
        f"{record.get('gap', '') or 'No cached gap notes yet.'}\n\n"
        "## Cached Idea Seeds\n\n"
        f"{record.get('idea_seeds', '') or 'No cached idea seeds yet.'}\n\n"
        "## Encounter History\n\n"
        f"{encounter_lines or 'No repeated encounters recorded yet.'}\n"
    )


def write_source_note(record: dict, conn: sqlite3.Connection | None = None) -> Path:
    encounters: list[dict] = []
    if conn is not None:
        rows = conn.execute(
            """
            SELECT source_key, run_id, query, context, seen_at
            FROM source_encounters
            WHERE source_key = ?
            ORDER BY encounter_id ASC
            """,
            (record["source_key"],),
        ).fetchall()
        encounters = [
            {"source_key": row[0], "run_id": row[1], "query": row[2], "context": row[3], "seen_at": row[4]}
            for row in rows
        ]
    path = source_note_path(record["source_key"])
    path.write_text(source_note_markdown(record, encounters), encoding="utf-8")
    return path


def append_encounter_mirrors(record: dict) -> None:
    append_jsonl(SOURCE_ENCOUNTERS_JSONL, record)
    row = [
        record.get("seen_at", ""),
        record.get("source_key", ""),
        record.get("run_id", ""),
        record.get("query", ""),
        record.get("context", ""),
    ]
    with SOURCE_ENCOUNTERS_MD.open("a", encoding="utf-8") as handle:
        handle.write("| " + " | ".join(escape_md(str(item)) for item in row) + " |\n")


def record_source_encounter(
    conn: sqlite3.Connection,
    source_key_value: str,
    run_id: str = "",
    query: str = "",
    context: str = "",
) -> dict:
    seen_at = now_iso()
    conn.execute(
        "UPDATE sources SET seen_count = COALESCE(seen_count, 0) + 1, last_seen_at = ? WHERE source_key = ?",
        (seen_at, source_key_value),
    )
    conn.execute(
        """
        INSERT INTO source_encounters (source_key, run_id, query, context, seen_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (source_key_value, run_id, query, context, seen_at),
    )
    return {
        "source_key": source_key_value,
        "run_id": run_id,
        "query": query,
        "context": context,
        "seen_at": seen_at,
    }


def add_source(args: argparse.Namespace) -> int:
    ensure_cache()
    key_candidates = source_key_candidates(args.title, args.url, args.doi, args.arxiv_id)
    key = key_candidates[0]
    created_at = now_iso()
    record = {
        "source_key": key,
        "title": args.title,
        "url": args.url or "",
        "normalized_url": normalize_url(args.url),
        "source_type": args.type or "",
        "doi": normalize_doi(args.doi),
        "arxiv_id": normalize_arxiv(args.arxiv_id) or arxiv_from_url(args.url),
        "date": args.date or "",
        "tags": args.tags or "",
        "notes": args.notes or "",
        "summary": args.summary or "",
        "gap": args.gap or "",
        "idea_seeds": args.idea_seeds or "",
        "created_at": created_at,
        "first_seen_at": created_at,
        "last_seen_at": created_at,
        "seen_count": 1,
    }
    with sqlite3.connect(SOURCE_DB) as conn:
        exists = fetch_first_source_record(conn, key_candidates)
        if exists:
            key = exists["source_key"]
            conn.execute(
                """
                UPDATE sources
                SET notes = CASE WHEN ? != '' THEN ? ELSE notes END,
                    summary = CASE WHEN ? != '' THEN ? ELSE summary END,
                    gap = CASE WHEN ? != '' THEN ? ELSE gap END,
                    idea_seeds = CASE WHEN ? != '' THEN ? ELSE idea_seeds END,
                    tags = CASE WHEN ? != '' THEN ? ELSE tags END
                WHERE source_key = ?
                """,
                (
                    record["notes"],
                    record["notes"],
                    record["summary"],
                    record["summary"],
                    record["gap"],
                    record["gap"],
                    record["idea_seeds"],
                    record["idea_seeds"],
                    record["tags"],
                    record["tags"],
                    key,
                ),
            )
            encounter = record_source_encounter(conn, key, args.run_id or "", args.query or "", args.context or "duplicate add-source")
            append_encounter_mirrors(encounter)
            updated = conn.execute(
                """
                SELECT source_key, title, url, seen_count, last_seen_at, source_type,
                       doi, arxiv_id, date, tags, notes, summary, gap, idea_seeds,
                       first_seen_at
                FROM sources WHERE source_key = ?
                """,
                (key,),
            ).fetchone()
            updated_record = {
                "source_key": updated[0],
                "title": updated[1],
                "url": updated[2],
                "seen_count": updated[3],
                "last_seen_at": updated[4],
                "source_type": updated[5],
                "doi": updated[6],
                "arxiv_id": updated[7],
                "date": updated[8],
                "tags": updated[9],
                "notes": updated[10],
                "summary": updated[11],
                "gap": updated[12],
                "idea_seeds": updated[13],
                "first_seen_at": updated[14],
            }
            note_path = write_source_note(updated_record, conn)
            rewrite_source_mirrors(conn)
            print(
                json.dumps(
                    {
                        "status": "duplicate",
                        "source_key": updated_record["source_key"],
                        "title": updated_record["title"],
                        "url": updated_record["url"],
                        "seen_count": updated_record["seen_count"],
                        "last_seen_at": updated_record["last_seen_at"],
                        "note_path": str(note_path),
                        "action": "reuse cached result, then search for newer or different-view sources",
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        conn.execute(
            """
            INSERT INTO sources (
                source_key, title, url, normalized_url, source_type, doi, arxiv_id,
                date, tags, notes, summary, gap, idea_seeds,
                created_at, first_seen_at, last_seen_at, seen_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["source_key"],
                record["title"],
                record["url"],
                record["normalized_url"],
                record["source_type"],
                record["doi"],
                record["arxiv_id"],
                record["date"],
                record["tags"],
                record["notes"],
                record["summary"],
                record["gap"],
                record["idea_seeds"],
                record["created_at"],
                record["first_seen_at"],
                record["last_seen_at"],
                record["seen_count"],
            ),
        )
        note_path = write_source_note(record, conn)
        rewrite_source_mirrors(conn)
    print(json.dumps({"status": "added", "source_key": key, "note_path": str(note_path)}, ensure_ascii=False))
    return 0


def row_to_source_record(row: tuple) -> dict:
    return {
        "source_key": row[0],
        "title": row[1],
        "url": row[2],
        "source_type": row[3],
        "doi": row[4],
        "arxiv_id": row[5],
        "tags": row[6],
        "notes": row[7],
        "seen_count": row[8],
        "first_seen_at": row[9],
        "last_seen_at": row[10],
        "date": row[11],
        "summary": row[12],
        "gap": row[13],
        "idea_seeds": row[14],
    }


def fetch_source_record(conn: sqlite3.Connection, key: str) -> dict | None:
    row = conn.execute(
        """
        SELECT source_key, title, url, source_type, doi, arxiv_id, tags, notes,
               seen_count, first_seen_at, last_seen_at, date, summary, gap, idea_seeds
        FROM sources WHERE source_key = ?
        """,
        (key,),
    ).fetchone()
    return row_to_source_record(row) if row else None


def fetch_first_source_record(conn: sqlite3.Connection, keys: list[str]) -> dict | None:
    for key in keys:
        record = fetch_source_record(conn, key)
        if record:
            return record
    return None


def find_source(args: argparse.Namespace) -> int:
    ensure_cache()
    keys = source_key_candidates(args.title or "", args.url or "", args.doi or "", args.arxiv_id or "")
    with sqlite3.connect(SOURCE_DB) as conn:
        record = fetch_first_source_record(conn, keys)
        if record and args.encounter:
            encounter = record_source_encounter(conn, record["source_key"], args.run_id or "", args.query or "", args.context or "cache hit")
            append_encounter_mirrors(encounter)
            record = fetch_source_record(conn, record["source_key"])
            rewrite_source_mirrors(conn)
        if record:
            note_path = write_source_note(record, conn)
    if not record:
        print(json.dumps({"status": "miss", "source_key": keys[0], "candidate_keys": keys}, ensure_ascii=False))
        return 1
    result = {
        "status": "hit",
        "source_key": record["source_key"],
        "title": record["title"],
        "url": record["url"],
        "source_type": record["source_type"],
        "doi": record["doi"],
        "arxiv_id": record["arxiv_id"],
        "tags": record["tags"],
        "notes": record["notes"],
        "summary": record["summary"],
        "gap": record["gap"],
        "idea_seeds": record["idea_seeds"],
        "seen_count": record["seen_count"],
        "first_seen_at": record["first_seen_at"],
        "last_seen_at": record["last_seen_at"],
        "note_path": str(note_path),
        "action": "reuse cached result, but still search newer follow-ups and different-view sources",
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0


def show_source(args: argparse.Namespace) -> int:
    ensure_cache()
    keys = source_key_candidates(args.title or "", args.url or "", args.doi or "", args.arxiv_id or "")
    with sqlite3.connect(SOURCE_DB) as conn:
        record = fetch_first_source_record(conn, keys)
        if not record:
            print(json.dumps({"status": "miss", "source_key": keys[0], "candidate_keys": keys}, ensure_ascii=False))
            return 1
        note_path = write_source_note(record, conn)
    if args.markdown:
        print(note_path.read_text(encoding="utf-8"))
    else:
        result = dict(record)
        result["status"] = "hit"
        result["note_path"] = str(note_path)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def encounter_source(args: argparse.Namespace) -> int:
    ensure_cache()
    keys = source_key_candidates(args.title or "", args.url or "", args.doi or "", args.arxiv_id or "")
    with sqlite3.connect(SOURCE_DB) as conn:
        record = fetch_first_source_record(conn, keys)
        if not record:
            print(json.dumps({"status": "miss", "source_key": keys[0], "candidate_keys": keys, "action": "add-source first"}, ensure_ascii=False))
            return 1
        encounter = record_source_encounter(conn, record["source_key"], args.run_id or "", args.query or "", args.context or "encounter")
        append_encounter_mirrors(encounter)
        record = fetch_source_record(conn, record["source_key"])
        note_path = write_source_note(record, conn)
        rewrite_source_mirrors(conn)
    print(
        json.dumps(
            {
                "status": "encountered",
                "source_key": record["source_key"],
                "title": record["title"],
                "url": record["url"],
                "seen_count": record["seen_count"],
                "last_seen_at": record["last_seen_at"],
                "note_path": str(note_path),
                "action": "treat repeated discovery as importance signal and search adjacent/update sources",
            },
            ensure_ascii=False,
        )
    )
    return 0


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    records = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return records


def add_idea_record(path: Path, args: argparse.Namespace, status: str) -> int:
    ensure_cache()
    key = idea_key(args.title, args.claim)
    for existing_path in (IDEA_JSONL, REJECTED_JSONL):
        for record in read_jsonl(existing_path):
            if record.get("idea_key") == key:
                print(json.dumps({"status": "duplicate", "idea_key": key, "cache": existing_path.name}, ensure_ascii=False))
                return 0
    record = {
        "idea_key": key,
        "title": args.title,
        "normalized_claim": normalize_text(args.claim),
        "claim": args.claim,
        "direction": args.direction or "",
        "status": status,
        "reason": getattr(args, "reason", "") or "",
        "notes": args.notes or "",
        "created_at": now_iso(),
    }
    append_jsonl(path, record)
    print(json.dumps({"status": "added", "idea_key": key, "cache": path.name}, ensure_ascii=False))
    return 0


def find_idea(args: argparse.Namespace) -> int:
    ensure_cache()
    key = idea_key(args.title, args.claim)
    hits = []
    for path in (IDEA_JSONL, REJECTED_JSONL):
        for record in read_jsonl(path):
            if record.get("idea_key") == key:
                found = dict(record)
                found["cache"] = path.name
                hits.append(found)
    if not hits:
        print(json.dumps({"status": "miss", "idea_key": key}, ensure_ascii=False))
        return 1
    print(json.dumps({"status": "hit", "idea_key": key, "hits": hits}, ensure_ascii=False))
    return 0


def stats(_: argparse.Namespace) -> int:
    ensure_cache()
    with sqlite3.connect(SOURCE_DB) as conn:
        source_count = conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
        encounter_count = conn.execute("SELECT COUNT(*) FROM source_encounters").fetchone()[0]
        repeated_sources = conn.execute("SELECT COUNT(*) FROM sources WHERE seen_count > 1").fetchone()[0]
    result = {
        "sources": source_count,
        "source_encounters": encounter_count,
        "repeated_sources": repeated_sources,
        "ideas": len(read_jsonl(IDEA_JSONL)),
        "rejected_ideas": len(read_jsonl(REJECTED_JSONL)),
        "cache_dir": str(CACHE_DIR),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage ignored Research Radar source and idea caches.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create cache files and source SQLite database.")
    init_parser.set_defaults(func=lambda args: (ensure_cache(), print(f"cache initialized: {CACHE_DIR}"), 0)[2])

    add_source_parser = subparsers.add_parser("add-source", help="Add a source to the SQLite cache and document mirrors.")
    add_source_parser.add_argument("--title", required=True)
    add_source_parser.add_argument("--url", default="")
    add_source_parser.add_argument("--type", default="")
    add_source_parser.add_argument("--doi", default="")
    add_source_parser.add_argument("--arxiv-id", default="")
    add_source_parser.add_argument("--date", default="")
    add_source_parser.add_argument("--tags", default="")
    add_source_parser.add_argument("--notes", default="")
    add_source_parser.add_argument("--summary", default="")
    add_source_parser.add_argument("--gap", default="")
    add_source_parser.add_argument("--idea-seeds", default="")
    add_source_parser.add_argument("--run-id", default="")
    add_source_parser.add_argument("--query", default="")
    add_source_parser.add_argument("--context", default="")
    add_source_parser.set_defaults(func=add_source)

    find_source_parser = subparsers.add_parser("find-source", help="Find a cached source by DOI, arXiv id, URL, or title.")
    find_source_parser.add_argument("--title", default="")
    find_source_parser.add_argument("--url", default="")
    find_source_parser.add_argument("--doi", default="")
    find_source_parser.add_argument("--arxiv-id", default="")
    find_source_parser.add_argument("--encounter", action="store_true", help="Record this cache hit as a repeated encounter.")
    find_source_parser.add_argument("--run-id", default="")
    find_source_parser.add_argument("--query", default="")
    find_source_parser.add_argument("--context", default="")
    find_source_parser.set_defaults(func=find_source)

    show_source_parser = subparsers.add_parser("show-source", help="Read cached source metadata and note document.")
    show_source_parser.add_argument("--title", default="")
    show_source_parser.add_argument("--url", default="")
    show_source_parser.add_argument("--doi", default="")
    show_source_parser.add_argument("--arxiv-id", default="")
    show_source_parser.add_argument("--markdown", action="store_true", help="Print the cached Markdown note.")
    show_source_parser.set_defaults(func=show_source)

    encounter_parser = subparsers.add_parser("encounter-source", help="Record that a cached source was seen again.")
    encounter_parser.add_argument("--title", default="")
    encounter_parser.add_argument("--url", default="")
    encounter_parser.add_argument("--doi", default="")
    encounter_parser.add_argument("--arxiv-id", default="")
    encounter_parser.add_argument("--run-id", default="")
    encounter_parser.add_argument("--query", default="")
    encounter_parser.add_argument("--context", default="")
    encounter_parser.set_defaults(func=encounter_source)

    add_idea_parser = subparsers.add_parser("add-idea", help="Add an accepted or live idea fingerprint to idea_index.jsonl.")
    add_idea_parser.add_argument("--title", required=True)
    add_idea_parser.add_argument("--claim", required=True)
    add_idea_parser.add_argument("--direction", default="")
    add_idea_parser.add_argument("--notes", default="")
    add_idea_parser.set_defaults(func=lambda args: add_idea_record(IDEA_JSONL, args, "active"))

    reject_parser = subparsers.add_parser("reject-idea", help="Add a rejected idea fingerprint to rejected_ideas.jsonl.")
    reject_parser.add_argument("--title", required=True)
    reject_parser.add_argument("--claim", required=True)
    reject_parser.add_argument("--reason", default="")
    reject_parser.add_argument("--direction", default="")
    reject_parser.add_argument("--notes", default="")
    reject_parser.set_defaults(func=lambda args: add_idea_record(REJECTED_JSONL, args, "rejected"))

    find_idea_parser = subparsers.add_parser("find-idea", help="Find an idea fingerprint in idea or rejected caches.")
    find_idea_parser.add_argument("--title", required=True)
    find_idea_parser.add_argument("--claim", required=True)
    find_idea_parser.set_defaults(func=find_idea)

    stats_parser = subparsers.add_parser("stats", help="Show cache counts.")
    stats_parser.set_defaults(func=stats)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
