from __future__ import annotations

import json
import py_compile
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = [
    "AGENTS.md",
    "README.md",
    "feature_list.json",
    "progress.md",
    "lessons.md",
    ".gitignore",
    "docs/AGENT_PROMPTS.md",
    "docs/OPERATING_MANUAL.md",
    "docs/STARTUP_AND_CONTINUITY.md",
    "docs/SCHEDULED_RUNS.md",
    "docs/CACHE_AND_RUN_CHECKS.md",
    "sources/README.md",
    "config/source_list.yaml",
    "config/research_directions.yaml",
    "config/paper_preferences.yaml",
    "config/policy.md",
    "workflows/research_run.md",
    "templates/source_card.md",
    "templates/run_state.md",
    "templates/idea_card.md",
    "templates/debate_summary.md",
    "templates/main_doc_template.md",
    "templates/main_doc_zh_template.md",
    "scripts/prepare_run.py",
    "scripts/scheduled_guard.py",
    "scripts/check_run.py",
    "scripts/cache_tool.py",
]

REQUIRED_GITIGNORE_PATTERNS = [
    "/cache/",
    "/runs/",
    "/sources/raw/",
]

PYTHON_SCRIPTS = [
    "scripts/verify.py",
    "scripts/prepare_run.py",
    "scripts/scheduled_guard.py",
    "scripts/check_run.py",
    "scripts/cache_tool.py",
]

LEGACY_RUNTIME_DIRS = [
    "archive",
    "debates",
    "dossiers",
    "evals",
    "idea_bank",
    "intake",
    "main_docs",
]

STALE_RUNTIME_REFERENCES = [
    "intake/YYYY_MM_DD",
    "intake/",
    "main_docs/",
    "idea_bank/",
    "dossiers/",
    "runs/YYYY_MM_DD/RUN_STATE.md",
    "runs/YYYY_MM_DD/main_doc.md",
    "runs/YYYY_MM_DD/main_doc_zh.md",
    "runs/YYYY_MM_DD/raw_links.md",
    "runs/<YYYY_MM_DD>/RUN_STATE.md",
    "runs/<YYYY_MM_DD>/main_doc.md",
    "runs/<YYYY_MM_DD>/main_doc_zh.md",
]

MOJIBAKE_TOKENS = (
    "娴ｇ姷",
    "閻",
    "閸",
    "鐟",
    "閺",
    "涔",
    "顕",
    "鈧",
    "\ufffd",
)

REQUIRED_CONTENT_PATTERNS = {
    "README.md": [
        "config/research_directions.yaml",
        "config/paper_preferences.yaml",
        "docs/STARTUP_AND_CONTINUITY.md",
        "docs/AGENT_PROMPTS.md",
        "runs/YYYY_MM_DD/vN/",
        "scripts/check_run.py",
        "scripts/cache_tool.py",
        "Choose and add a license before publishing.",
    ],
    "AGENTS.md": [
        "Work only inside this project repository.",
        "python scripts/verify.py",
        "runs/YYYY_MM_DD/vN/RUN_STATE.md",
        "python scripts/check_run.py runs/YYYY_MM_DD/vN",
        "Do not stop a research run before the requested task is complete",
    ],
    "docs/AGENT_PROMPTS.md": [
        "Start a New Short Research Run",
        "Start a New Standard Research Run",
        "Start a Scheduled Research Run",
        "Resume an Existing Research Run",
        "Framework Health Check Only",
        "Google Search",
        "show-source --url <url> --markdown",
        "2016 onward",
        "[older-classic]",
        "RUN_DIR/main_doc.md",
        "RUN_DIR/main_doc_zh.md",
        "Chinese final version must be a Chinese rewrite",
    ],
    "docs/OPERATING_MANUAL.md": [
        "sources -> source cards -> ideas -> ranking/debate -> main_doc",
        "config/research_directions.yaml",
        "config/paper_preferences.yaml",
        "Google Search",
        "2016 onward",
        "RUN_DIR/main_doc_zh.md",
        "Unknown / needs follow-up",
        "python scripts/check_run.py RUN_DIR",
    ],
    "workflows/research_run.md": [
        "python scripts/cache_tool.py init",
        "RUN_DIR/RUN_STATE.md",
        "idea-hardening pass",
        "2016 onward",
        "[arxiv]",
        "[acl]",
        "[emnlp]",
        "[iclr]",
        "[neurips]",
        "[icml]",
        "Closest related work per candidate: 12+",
        "Chinese final version is a Chinese rewrite",
        "python scripts/check_run.py RUN_DIR",
    ],
    "config/source_list.yaml": [
        "required_run_channels",
        "Google Search",
        "channel_tag: acl",
        "channel_tag: emnlp",
        "channel_tag: iclr",
        "channel_tag: neurips",
        "channel_tag: icml",
    ],
    "config/research_directions.yaml": [
        "active_directions",
        "example_llm_systems",
        "parking_lot",
    ],
    "config/paper_preferences.yaml": [
        "wide_scan_narrow_output",
        "top_preferences",
        "reject_fast_if",
        "decision_checklist",
    ],
    "templates/main_doc_template.md": [
        "Use this deep structure for ranks 1-5.",
        "Evidence Level",
        "Novelty Boundary",
        "Baselines",
        "Metrics",
        "Expected First Figure",
        "Evidence Gaps / Unknowns",
    ],
    "templates/main_doc_zh_template.md": [
        "中文最终版必须是中文重写",
        "证据充分度",
        "新颖性边界",
        "预期第一张图",
        "证据缺口 / 未确定事项",
    ],
    "scripts/check_run.py": [
        "CHECK_RUN PASSED",
        "final proposal fields",
        "Chinese final rewrite quality",
    ],
}


def fail(message: str) -> None:
    raise SystemExit(f"VERIFY FAILED: {message}")


def iter_stable_text_files() -> list[Path]:
    ignored_parts = {".git", "runs", "cache", "__pycache__"}
    return [
        path
        for path in ROOT.rglob("*")
        if path.is_file()
        and not (ignored_parts & set(path.parts))
        and path.suffix.lower() in {".md", ".yaml", ".yml", ".json", ".py"}
    ]


def check_required_files() -> None:
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).exists():
            fail(f"missing required file: {rel}")


def check_feature_list() -> None:
    path = ROOT / "feature_list.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"feature_list.json is not valid JSON: {exc}")
    features = data.get("features")
    if not isinstance(features, list) or not features:
        fail("feature_list.json must contain a non-empty features list")
    seen: set[str] = set()
    for feature in features:
        if not isinstance(feature, dict):
            fail("each feature must be a JSON object")
        feature_id = feature.get("id")
        if not feature_id:
            fail("feature missing id")
        if feature_id in seen:
            fail(f"duplicate feature id: {feature_id}")
        seen.add(feature_id)
        if not isinstance(feature.get("acceptance"), list) or not feature["acceptance"]:
            fail(f"feature {feature_id} needs acceptance criteria")
        if "passes" not in feature:
            fail(f"feature {feature_id} missing passes")


def check_gitignore() -> None:
    text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for pattern in REQUIRED_GITIGNORE_PATTERNS:
        if pattern not in text:
            fail(f".gitignore missing pattern: {pattern}")


def check_no_legacy_runtime_dirs() -> None:
    existing = [name for name in LEGACY_RUNTIME_DIRS if (ROOT / name).exists()]
    if existing:
        fail("legacy top-level runtime dirs should not exist: " + ", ".join(existing))


def check_no_stale_runtime_references() -> None:
    bad: list[str] = []
    for path in iter_stable_text_files():
        if path == ROOT / "scripts" / "verify.py":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for pattern in STALE_RUNTIME_REFERENCES:
            if pattern in text:
                bad.append(f"{path.relative_to(ROOT)} contains {pattern}")
    if bad:
        fail("stale runtime path references found: " + "; ".join(bad[:10]))


def check_no_mojibake_in_stable_files() -> None:
    bad: list[str] = []
    for path in iter_stable_text_files():
        if path == ROOT / "scripts" / "verify.py":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        hits = [token for token in MOJIBAKE_TOKENS if token in text]
        if "\ufffd" in hits or len(hits) >= 2:
            bad.append(f"{path.relative_to(ROOT)} has mojibake markers: {', '.join(hits[:5])}")
    if bad:
        fail("probable encoding corruption found: " + "; ".join(bad[:10]))


def check_required_content_patterns() -> None:
    for rel, patterns in REQUIRED_CONTENT_PATTERNS.items():
        path = ROOT / rel
        text = path.read_text(encoding="utf-8")
        for pattern in patterns:
            if pattern not in text:
                fail(f"{rel} missing required content: {pattern}")


def check_no_tracked_runtime_outputs() -> None:
    if not (ROOT / ".git").exists():
        return
    result = subprocess.run(
        ["git", "ls-files"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        fail(f"git ls-files failed: {result.stderr.strip()}")
    tracked = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    bad = [
        path
        for path in tracked
        if path.startswith("runs/") or path.startswith("cache/") or path.startswith("sources/raw/")
    ]
    if bad:
        fail("runtime outputs or caches are tracked by git: " + ", ".join(bad[:10]))


def check_python_scripts_compile() -> None:
    for rel in PYTHON_SCRIPTS:
        try:
            py_compile.compile(str(ROOT / rel), doraise=True)
        except py_compile.PyCompileError as exc:
            fail(f"{rel} does not compile: {exc.msg}")


def main() -> int:
    check_required_files()
    check_feature_list()
    check_gitignore()
    check_no_legacy_runtime_dirs()
    check_no_stale_runtime_references()
    check_no_mojibake_in_stable_files()
    check_required_content_patterns()
    check_no_tracked_runtime_outputs()
    check_python_scripts_compile()
    print("OK: Research Radar open-source template verification passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
