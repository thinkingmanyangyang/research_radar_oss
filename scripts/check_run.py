from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


MINIMUMS = {
    "raw_links": 120,
    "serious_reads": 50,
    "source_cards": 25,
    "raw_ideas": 60,
    "filtered_candidates": 20,
    "related_works_per_candidate": 12,
    "debated_ideas": 10,
    "final_ideas": 12,
    "deep_final_proposals": 5,
    "older_classic_sources": 5,
    "cjk_chars": 1000,
}

RUN_PROFILES = {
    "short": {
        "expected_duration": "2-3 hours",
        "minimums": {
            "raw_links": 90,
            "serious_reads": 35,
            "source_cards": 18,
            "raw_ideas": 45,
            "filtered_candidates": 16,
            "related_works_per_candidate": 10,
            "debated_ideas": 8,
            "final_ideas": 10,
            "deep_final_proposals": 5,
            "older_classic_sources": 3,
            "cjk_chars": 800,
        },
    },
    "standard": {
        "expected_duration": "4-6 hours",
        "minimums": MINIMUMS,
    },
    "scheduled": {
        "expected_duration": "2-3 hours",
        "minimums": {
            "raw_links": 90,
            "serious_reads": 35,
            "source_cards": 18,
            "raw_ideas": 45,
            "filtered_candidates": 16,
            "related_works_per_candidate": 10,
            "debated_ideas": 8,
            "final_ideas": 10,
            "deep_final_proposals": 5,
            "older_classic_sources": 3,
            "cjk_chars": 800,
        },
    },
}

REQUIRED_ARTIFACTS = [
    "VERSION.json",
    "RUN_STATE.md",
    "raw_links.md",
    "source_cards",
    "ideas.md",
    "ranked_ideas.md",
    "rejected_ideas.md",
    "debates",
    "main_doc.md",
    "main_doc_zh.md",
]

PROPOSAL_HEADERS = [
    "Background and Motivation",
    "Pain Point Solved",
    "Previous Approaches",
    "Proposed Method",
    "Expected Benefits",
    "Execution Plan",
    "Core Workflow / Pseudocode",
]

DEEP_PROPOSAL_EXTRA_HEADERS = [
    "Evidence Level",
    "Novelty Boundary",
    "Baselines",
    "Metrics",
    "Expected First Figure",
    "Evidence Gaps / Unknowns",
]

BRIEF_PROPOSAL_HEADERS = [
    "Evidence Level",
]

URL_RE = re.compile(r"https?://[^\s)>\]]+")
RAW_IDEA_RE = re.compile(r"^#{1,4}\s+(?:Raw\s+)?Idea\s+\d+\b", re.IGNORECASE | re.MULTILINE)
CANDIDATE_RE = re.compile(r"^#{1,4}\s+(?:Candidate|Idea)\s+\d+\b", re.IGNORECASE | re.MULTILINE)
DEBATE_RE = re.compile(r"^#{1,4}\s+(?:Debate|Idea)\s+\d+\b", re.IGNORECASE | re.MULTILINE)
FINAL_IDEA_RE = re.compile(r"^###\s+\d+\.\s+\S", re.MULTILINE)
WORK_RE = re.compile(r"^\s*-\s*Work\s+\d+\s*:", re.IGNORECASE | re.MULTILINE)
TABLE_RANK_ROW_RE = re.compile(r"^\|\s*\d+\s*\|", re.MULTILINE)
SERIOUS_MARKERS = ("[s]", "[serious]", "serious read", "serious_read", "read: serious")
TIME_BUCKETS = ("recent", "mid", "older-classic")
REQUIRED_SOURCE_CHANNELS = {
    "arxiv": ("[arxiv]", "channel: arxiv", "source: arxiv"),
    "acl": ("[acl]", "channel: acl", "source: acl"),
    "emnlp": ("[emnlp]", "channel: emnlp", "source: emnlp"),
    "iclr": ("[iclr]", "channel: iclr", "source: iclr"),
    "neurips": ("[neurips]", "[nips]", "channel: neurips", "source: neurips"),
    "icml": ("[icml]", "channel: icml", "source: icml"),
}
VERSION_RE = re.compile(r"^v([1-9]\d*)$")
DATE_DIR_RE = re.compile(r"^\d{4}_\d{2}_\d{2}$")
GENERIC_RELATED_WORK_PHRASES = (
    "related to the setting, but it does not isolate",
    "does not isolate this candidate's core property as a local falsifiable test",
    "closest work supplies the benchmark and motivating failure",
)
MAIN_DOC_SIMILARITY_LIMITS = {
    "Background and Motivation": 0.92,
    "Previous Approaches": 0.82,
    "Expected Benefits": 0.82,
    "Execution Plan": 0.82,
}
CHINESE_MAX_ASCII_TO_CJK_RATIO = 1.6


@dataclass
class Check:
    name: str
    target: str
    actual: str
    passed: bool
    detail: str = ""


def read_text(path: Path) -> str:
    if not path.exists() or path.is_dir():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def strip_code_fences(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.DOTALL)


def strip_html_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)


def strip_markdown_tables_and_headings(text: str) -> str:
    kept: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            kept.append(line)
            continue
        if stripped.startswith("#") or stripped.startswith("|"):
            continue
        if re.match(r"^\s*\|?[-: ]+\|", stripped):
            continue
        kept.append(line)
    return "\n".join(kept)


def strip_language_noise(text: str) -> str:
    text = strip_code_fences(text)
    text = strip_html_comments(text)
    text = strip_markdown_tables_and_headings(text)
    text = re.sub(r"https?://\S+", "", text)
    return text


def read_version_manifest(run_dir: Path) -> dict:
    path = run_dir / "VERSION.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def resolve_profile(run_dir: Path, requested: str) -> tuple[str, dict[str, int], str]:
    if requested == "auto":
        manifest_profile = read_version_manifest(run_dir).get("profile")
        profile = manifest_profile if isinstance(manifest_profile, str) else "standard"
        if profile not in RUN_PROFILES:
            profile = "standard"
    else:
        profile = requested
    profile_data = RUN_PROFILES[profile]
    return profile, dict(profile_data["minimums"]), str(profile_data["expected_duration"])


def repeated_long_lines(text: str, min_len: int = 90, min_count: int = 5) -> list[tuple[int, str]]:
    lines: list[str] = []
    for line in text.splitlines():
        normalized = normalize_text(line)
        if len(normalized) < min_len:
            continue
        if normalized.startswith(("#", "|---")):
            continue
        lines.append(normalized)
    counts = Counter(lines)
    return sorted(
        [(count, line) for line, count in counts.items() if count >= min_count],
        reverse=True,
    )


def extract_heading_content(text: str, heading: str) -> str:
    match = re.search(rf"^{re.escape(heading)}\s*$", text, flags=re.MULTILINE)
    if not match:
        return ""
    start = match.end()
    next_heading = re.search(r"^#{1,6}\s+", text[start:], flags=re.MULTILINE)
    end = start + next_heading.start() if next_heading else len(text)
    return text[start:end].strip()


def average_similarity(values: list[str]) -> tuple[float, float]:
    pairs: list[float] = []
    for left in range(len(values)):
        for right in range(left + 1, len(values)):
            pairs.append(difflib.SequenceMatcher(None, values[left], values[right]).ratio())
    if not pairs:
        return 0.0, 0.0
    return sum(pairs) / len(pairs), max(pairs)


def normalize_url(url: str) -> str:
    return url.rstrip(".,;").split("#", 1)[0]


def count_unique_urls(text: str) -> int:
    return len({normalize_url(match.group(0)) for match in URL_RE.finditer(text)})


def count_serious_reads(raw_links_text: str) -> int:
    count = 0
    for line in raw_links_text.splitlines():
        lowered = line.lower()
        if URL_RE.search(line) and any(marker in lowered for marker in SERIOUS_MARKERS):
            count += 1
    return count


def count_time_buckets(raw_links_text: str) -> dict[str, int]:
    counts = {bucket: 0 for bucket in TIME_BUCKETS}
    for line in raw_links_text.splitlines():
        if not URL_RE.search(line):
            continue
        lowered = line.lower()
        if "[recent]" in lowered or "bucket: recent" in lowered or "year bucket: recent" in lowered:
            counts["recent"] += 1
        elif "[mid]" in lowered or "bucket: mid" in lowered or "year bucket: mid" in lowered:
            counts["mid"] += 1
        elif (
            "[older-classic]" in lowered
            or "[older]" in lowered
            or "bucket: older-classic" in lowered
            or "year bucket: older-classic" in lowered
        ):
            counts["older-classic"] += 1
    return counts


def check_time_distribution(raw_link_count: int, bucket_counts: dict[str, int], minimums: dict[str, int]) -> tuple[bool, str]:
    recent = bucket_counts["recent"]
    mid = bucket_counts["mid"]
    older = bucket_counts["older-classic"]
    bucketed = recent + mid + older
    if raw_link_count == 0:
        return False, "no raw links"
    enough_bucketed = bucketed >= int(raw_link_count * 0.8)
    recent_dominates = recent >= mid >= older
    older_min = minimums.get("older_classic_sources", 5)
    older_present = older >= older_min
    passed = enough_bucketed and recent_dominates and older_present
    detail = f"recent={recent}, mid={mid}, older-classic={older}, bucketed={bucketed}/{raw_link_count}, older_min={older_min}"
    return passed, detail


def count_source_channels(raw_links_text: str) -> dict[str, int]:
    counts = {channel: 0 for channel in REQUIRED_SOURCE_CHANNELS}
    for line in raw_links_text.splitlines():
        if not URL_RE.search(line):
            continue
        lowered = line.lower()
        for channel, markers in REQUIRED_SOURCE_CHANNELS.items():
            if any(marker in lowered for marker in markers):
                counts[channel] += 1
    return counts


def check_required_channels(channel_counts: dict[str, int]) -> tuple[bool, str]:
    missing = [channel for channel, count in channel_counts.items() if count < 1]
    detail = ", ".join(f"{channel}={channel_counts[channel]}" for channel in REQUIRED_SOURCE_CHANNELS)
    return not missing, detail if not missing else f"missing {', '.join(missing)}; {detail}"


def count_markdown_files(path: Path) -> int:
    if not path.exists() or not path.is_dir():
        return 0
    return len([p for p in path.glob("*.md") if p.name.lower() != "readme.md"])


def count_ranked_table_rows(text: str) -> int:
    return len(TABLE_RANK_ROW_RE.findall(text))


def split_candidate_sections(text: str) -> list[str]:
    matches = list(CANDIDATE_RE.finditer(text))
    sections: list[str] = []
    for index, match in enumerate(matches):
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        sections.append(text[start:end])
    return sections


def check_related_work_sections(ranked_text: str, candidate_count: int, minimums: dict[str, int]) -> tuple[bool, str]:
    sections = split_candidate_sections(ranked_text)
    if not sections:
        return False, "ranked_ideas.md needs Candidate N sections with Work 1..12 entries"
    required = min(candidate_count, minimums["filtered_candidates"])
    if len(sections) < required:
        return False, f"only {len(sections)} Candidate N sections for {required} required candidates"
    weak = []
    for index, section in enumerate(sections[:required], start=1):
        work_count = len(WORK_RE.findall(section))
        if work_count < minimums["related_works_per_candidate"]:
            weak.append(f"candidate {index}: {work_count}")
    if weak:
        return False, "; ".join(weak[:10])
    return True, f"{required} candidate sections checked"


def extract_section(text: str, start_heading: str, next_heading: str) -> str:
    start = text.find(start_heading)
    if start == -1:
        return ""
    next_match = re.search(
        rf"^{re.escape(next_heading)}",
        text[start + len(start_heading) :],
        flags=re.MULTILINE,
    )
    end = start + len(start_heading) + next_match.start() if next_match else len(text)
    return text[start:end]


UNKNOWN_MARKERS = (
    "unknown / needs follow-up",
    "unknown/needs follow-up",
    "needs follow-up",
)


def has_non_placeholder_content(section: str, header: str, allow_unknown: bool = False, min_len: int = 40) -> bool:
    content = strip_code_fences(proposal_subsection(section, header))
    lowered = content.lower()
    if allow_unknown and any(marker in lowered for marker in UNKNOWN_MARKERS):
        return True
    if not content or len(content) < min_len:
        return False
    placeholder_patterns = (
        r"<\s*rank\s*>",
        r"<\s*idea name\s*>",
        r"<\s*what\b[^>]*>",
        r"<\s*why\b[^>]*>",
        r"<\s*core implementation[^>]*>",
    )
    if any(re.search(pattern, lowered, flags=re.IGNORECASE) for pattern in placeholder_patterns):
        return False
    if "todo" in lowered or "tbd" in lowered:
        return False
    return True


def proposal_subsection(section: str, header: str) -> str:
    marker = f"#### {header}"
    start = section.find(marker)
    if start == -1:
        return ""
    content_start = start + len(marker)
    next_header = section.find("#### ", content_start)
    next_idea = section.find("\n### ", content_start)
    candidates = [pos for pos in (next_header, next_idea) if pos != -1]
    content_end = min(candidates) if candidates else len(section)
    return section[content_start:content_end].strip()


def check_final_proposals(main_doc_text: str, minimums: dict[str, int]) -> tuple[bool, str]:
    proposal_block = extract_section(
        main_doc_text,
        "## 6. Full Proposal Notes for Final Ideas",
        "## 7.",
    )
    if not proposal_block:
        return False, "missing final proposal section"
    idea_matches = list(FINAL_IDEA_RE.finditer(proposal_block))
    if len(idea_matches) < minimums["final_ideas"]:
        return False, f"only {len(idea_matches)} final proposal sections"
    missing = []
    deep_required = minimums["deep_final_proposals"]
    for index, match in enumerate(idea_matches[:deep_required], start=1):
        end = idea_matches[index].start() if index < len(idea_matches) else len(proposal_block)
        idea_section = proposal_block[match.start() : end]
        for header in PROPOSAL_HEADERS:
            if not has_non_placeholder_content(idea_section, header):
                missing.append(f"idea {index}: {header}")
        for header in DEEP_PROPOSAL_EXTRA_HEADERS:
            if not has_non_placeholder_content(idea_section, header, allow_unknown=True, min_len=1):
                missing.append(f"idea {index}: {header}")
    if missing:
        return False, "; ".join(missing[:10])

    weak_briefs = []
    for index, match in enumerate(
        idea_matches[deep_required:],
        start=deep_required + 1,
    ):
        match_index = index - 1
        end = idea_matches[match_index + 1].start() if match_index + 1 < len(idea_matches) else len(proposal_block)
        idea_section = proposal_block[match.start() : end]
        for header in BRIEF_PROPOSAL_HEADERS:
            if not has_non_placeholder_content(idea_section, header, allow_unknown=True, min_len=1):
                weak_briefs.append(f"idea {index}: missing {header}")
        clean_len = len(normalize_text(strip_code_fences(idea_section)))
        if clean_len < 250:
            weak_briefs.append(f"idea {index}: {clean_len} chars")
    if weak_briefs:
        return False, "brief final idea notes too thin: " + "; ".join(weak_briefs[:10])
    return True, f"{deep_required} deep proposals and {minimums['final_ideas']} final sections checked"


def check_source_card_specificity(source_cards_dir: Path) -> tuple[bool, str]:
    if not source_cards_dir.exists() or not source_cards_dir.is_dir():
        return False, "source_cards directory missing"
    paths = sorted(p for p in source_cards_dir.glob("*.md") if p.name.lower() != "readme.md")
    if not paths:
        return False, "no source cards"

    headings = ["## Pain Point", "## Gap", "## Inspiration Value"]
    repeated: list[str] = []
    missing: list[str] = []
    all_sections: list[str] = []
    repeat_limit = max(3, len(paths) // 3)

    for heading in headings:
        values: list[str] = []
        for path in paths:
            content = normalize_text(strip_code_fences(extract_heading_content(read_text(path), heading)))
            if len(content) < 50:
                missing.append(f"{path.name}: {heading}")
                continue
            values.append(content)
            all_sections.append(content)
        counts = Counter(values)
        for value, count in counts.items():
            if count > repeat_limit:
                repeated.append(f"{heading} repeated {count}x: {value[:90]}")

    repeated_lines = repeated_long_lines("\n".join(all_sections), min_len=100, min_count=repeat_limit + 1)
    if missing:
        return False, "missing or thin source-card fields: " + "; ".join(missing[:10])
    if repeated:
        return False, "source cards reuse source-specific fields: " + "; ".join(repeated[:5])
    if repeated_lines:
        count, line = repeated_lines[0]
        return False, f"source cards repeat long line {count}x: {line[:120]}"
    return True, f"{len(paths)} source cards checked for repeated pain/gap/inspiration"


def check_idea_hardening_specificity(ideas_text: str) -> tuple[bool, str]:
    raw_idea_count = len(RAW_IDEA_RE.findall(ideas_text))
    if raw_idea_count == 0:
        return False, "no raw idea headings"
    repeat_limit = max(6, min(12, raw_idea_count // 6))
    repeated = repeated_long_lines(ideas_text, min_len=100, min_count=repeat_limit)
    if repeated:
        count, line = repeated[0]
        return False, f"idea hardening repeats a long line {count}x: {line[:120]}"

    labels = ("naive version", "hardened core", "eye-opening result", "novelty boundary")
    labeled_lines = []
    for line in ideas_text.splitlines():
        lowered = line.lower()
        if any(label in lowered for label in labels):
            labeled_lines.append(normalize_text(line))
    repeated_labeled = [
        (count, line)
        for line, count in Counter(labeled_lines).items()
        if len(line) >= 80 and count >= max(4, repeat_limit // 2)
    ]
    if repeated_labeled:
        count, line = sorted(repeated_labeled, reverse=True)[0]
        return False, f"idea hardening label repeats {count}x: {line[:120]}"
    return True, f"{raw_idea_count} raw ideas checked for generic hardening reuse"


def check_related_work_specificity(ranked_text: str, candidate_count: int, minimums: dict[str, int]) -> tuple[bool, str]:
    lowered = ranked_text.lower()
    phrase_hits = [
        f"{phrase!r}={lowered.count(phrase)}"
        for phrase in GENERIC_RELATED_WORK_PHRASES
        if phrase in lowered
    ]
    if phrase_hits:
        return False, "generic related-work collision language found: " + ", ".join(phrase_hits)

    sections = split_candidate_sections(ranked_text)
    required = min(candidate_count, minimums["filtered_candidates"], len(sections))
    if required == 0:
        return False, "no candidate sections"

    all_work_lines: list[str] = []
    thin_candidates: list[str] = []
    for index, section in enumerate(sections[:required], start=1):
        work_lines = [
            normalize_text(line)
            for line in section.splitlines()
            if WORK_RE.match(line)
        ]
        all_work_lines.extend(work_lines)
        unique_tail_count = len({re.sub(r"^\s*-\s*Work\s+\d+\s*:\s*", "", line, flags=re.IGNORECASE) for line in work_lines})
        if len(work_lines) >= minimums["related_works_per_candidate"] and unique_tail_count < 8:
            thin_candidates.append(f"candidate {index}: {unique_tail_count} unique related-work notes")

    repeated = [
        (count, line)
        for line, count in Counter(all_work_lines).items()
        if len(line) >= 110 and count >= 3
    ]
    if thin_candidates:
        return False, "; ".join(thin_candidates[:10])
    if repeated:
        count, line = sorted(repeated, reverse=True)[0]
        return False, f"related work line repeats {count}x: {line[:120]}"
    return True, f"{required} candidate related-work sections checked for generic collision notes"


def check_debate_specificity(debates_dir: Path) -> tuple[bool, str]:
    if not debates_dir.exists() or not debates_dir.is_dir():
        return False, "debates directory missing"
    paths = sorted(p for p in debates_dir.glob("*.md") if p.name.lower() != "readme.md")
    if not paths:
        return False, "no debate files"
    texts = [read_text(path) for path in paths]
    repeated = repeated_long_lines("\n".join(texts), min_len=100, min_count=max(4, len(paths) // 2))
    if repeated:
        count, line = repeated[0]
        return False, f"debates repeat a long line {count}x: {line[:120]}"

    skeptic_views = [
        normalize_text(strip_code_fences(extract_heading_content(text, "## Skeptic View")))
        for text in texts
    ]
    skeptic_views = [view for view in skeptic_views if len(view) >= 80]
    if len(skeptic_views) >= 5:
        avg, max_score = average_similarity(skeptic_views)
        if avg > 0.82 or max_score > 0.96:
            return False, f"Skeptic views are too interchangeable: avg={avg:.3f}, max={max_score:.3f}"
    return True, f"{len(paths)} debates checked for role-template reuse"


def check_main_doc_specificity(main_doc_text: str, minimums: dict[str, int]) -> tuple[bool, str]:
    proposal_block = extract_section(
        main_doc_text,
        "## 6. Full Proposal Notes for Final Ideas",
        "## 7.",
    )
    if not proposal_block:
        return False, "missing final proposal section"

    repeated = repeated_long_lines(proposal_block, min_len=110, min_count=4)
    if repeated:
        count, line = repeated[0]
        return False, f"final proposals repeat a long line {count}x: {line[:120]}"

    idea_matches = list(FINAL_IDEA_RE.finditer(proposal_block))
    idea_sections = []
    for index, match in enumerate(idea_matches):
        end = idea_matches[index + 1].start() if index + 1 < len(idea_matches) else len(proposal_block)
        idea_sections.append(proposal_block[match.start() : end])

    for header, limit in MAIN_DOC_SIMILARITY_LIMITS.items():
        values = [
            normalize_text(strip_code_fences(proposal_subsection(section, header)))
            for section in idea_sections
        ]
        values = [value for value in values if len(value) >= 80]
        if len(values) < minimums["deep_final_proposals"]:
            continue
        repeated_values = [(count, value) for value, count in Counter(values).items() if count >= 3]
        if repeated_values:
            count, value = sorted(repeated_values, reverse=True)[0]
            return False, f"{header} repeats {count}x: {value[:120]}"
        avg, max_score = average_similarity(values[: minimums["deep_final_proposals"]])
        if avg > limit:
            return False, f"{header} sections too similar across deep proposals: avg={avg:.3f}, max={max_score:.3f}"
    return True, f"{len(idea_sections)} final proposal sections checked for template reuse"


def check_chinese_doc_quality(zh_text: str, minimums: dict[str, int]) -> tuple[bool, str]:
    text = strip_language_noise(zh_text)
    cjk_count = len(re.findall(r"[\u4e00-\u9fff]", text))
    ascii_count = len(re.findall(r"[A-Za-z]", text))
    cjk_min = minimums.get("cjk_chars", 1000)
    if cjk_count < cjk_min:
        return False, f"Chinese final is too short or not Chinese enough: cjk={cjk_count}"
    ratio = ascii_count / max(cjk_count, 1)
    english_lines: list[str] = []
    for line in text.splitlines():
        stripped = normalize_text(line)
        if not stripped or stripped.startswith(("- Debate", "- Work")):
            continue
        line_ascii = len(re.findall(r"[A-Za-z]", stripped))
        line_cjk = len(re.findall(r"[\u4e00-\u9fff]", stripped))
        if len(stripped) > 100 and line_ascii > 80 and line_cjk < 20:
            english_lines.append(stripped[:120])
    english_sentences = re.findall(r"\b[A-Z][A-Za-z0-9][A-Za-z0-9 ,;:'\"()\-/]{90,}[.!?]", text)
    if ratio > 4.0:
        return False, f"too much English in Chinese final: ascii/cjk={ratio:.2f}"
    if ratio > CHINESE_MAX_ASCII_TO_CJK_RATIO and len(english_lines) > 1:
        return False, f"too much English prose in Chinese final: ascii/cjk={ratio:.2f}, long English lines={len(english_lines)}"
    if len(english_lines) > 3:
        return False, f"too many full English explanatory lines: {len(english_lines)}"
    if len(english_sentences) > 5:
        return False, f"too many long English sentences in Chinese final: {len(english_sentences)}"
    return True, f"cjk={cjk_count}, ascii/cjk={ratio:.2f}, long English lines={len(english_lines)}"


def check_no_monolithic_generator(run_dir: Path) -> tuple[bool, str]:
    generator = run_dir / "generate_artifacts.py"
    if generator.exists():
        return False, "run-local generate_artifacts.py found; research content must be written in artifacts, not batch-generated"
    return True, "no run-local monolithic artifact generator"


def check_no_placeholders(path: Path) -> tuple[bool, str]:
    text = strip_code_fences(read_text(path))
    lowered = text.lower()
    bad_tokens = ["<rank>", "<idea name>", "<core implementation", "<what ", "<why ", "todo", "tbd"]
    found = [token for token in bad_tokens if token in lowered]
    if found:
        return False, "placeholder tokens found: " + ", ".join(found)
    if len(text.strip()) < 500:
        return False, "file is too short"
    return True, "non-empty and no obvious placeholders"


def check_version_manifest(run_dir: Path) -> tuple[bool, str]:
    path = run_dir / "VERSION.json"
    if not path.exists():
        return False, "VERSION.json is missing"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return False, f"invalid JSON: {exc}"

    version = data.get("version")
    if version != run_dir.name or not isinstance(version, str) or not VERSION_RE.match(version):
        return False, f"version={version!r}, expected {run_dir.name!r}"

    date_value = data.get("date")
    parent_name = run_dir.parent.name
    if DATE_DIR_RE.match(parent_name) and date_value != parent_name:
        return False, f"date={date_value!r}, expected {parent_name!r}"

    manifest_run_dir = data.get("run_dir")
    if not isinstance(manifest_run_dir, str) or not manifest_run_dir:
        return False, "run_dir is missing"
    if Path(manifest_run_dir).resolve() != run_dir:
        return False, f"run_dir={manifest_run_dir!r} does not match checked directory"

    profile = data.get("profile", "standard")
    if profile not in RUN_PROFILES:
        return False, f"profile={profile!r} is not one of {', '.join(RUN_PROFILES)}"

    return True, f"{date_value}/{version}, profile={profile}"


def make_checks(run_dir: Path, profile_name: str, minimums: dict[str, int], expected_duration: str) -> list[Check]:
    raw_links = read_text(run_dir / "raw_links.md")
    ideas = read_text(run_dir / "ideas.md")
    ranked = read_text(run_dir / "ranked_ideas.md")
    main_doc = read_text(run_dir / "main_doc.md")
    zh_doc = read_text(run_dir / "main_doc_zh.md")
    debates_dir = run_dir / "debates"

    raw_link_count = count_unique_urls(raw_links)
    serious_count = count_serious_reads(raw_links)
    bucket_counts = count_time_buckets(raw_links)
    time_split_ok, time_split_detail = check_time_distribution(raw_link_count, bucket_counts, minimums)
    channel_counts = count_source_channels(raw_links)
    channels_ok, channels_detail = check_required_channels(channel_counts)
    source_card_count = count_markdown_files(run_dir / "source_cards")
    raw_idea_count = len(RAW_IDEA_RE.findall(ideas))
    candidate_count = max(len(split_candidate_sections(ranked)), count_ranked_table_rows(ranked))
    debate_count = max(count_markdown_files(debates_dir), len(DEBATE_RE.findall("\n".join(read_text(p) for p in debates_dir.glob("*.md")) if debates_dir.exists() else "")))
    final_idea_count = len(FINAL_IDEA_RE.findall(main_doc))

    related_ok, related_detail = check_related_work_sections(ranked, min(candidate_count, minimums["filtered_candidates"]), minimums)
    related_specific_ok, related_specific_detail = check_related_work_specificity(
        ranked,
        min(candidate_count, minimums["filtered_candidates"]),
        minimums,
    )
    proposals_ok, proposals_detail = check_final_proposals(main_doc, minimums)
    source_specific_ok, source_specific_detail = check_source_card_specificity(run_dir / "source_cards")
    ideas_specific_ok, ideas_specific_detail = check_idea_hardening_specificity(ideas)
    debate_specific_ok, debate_specific_detail = check_debate_specificity(debates_dir)
    main_specific_ok, main_specific_detail = check_main_doc_specificity(main_doc, minimums)
    zh_quality_ok, zh_quality_detail = check_chinese_doc_quality(zh_doc, minimums)
    generator_ok, generator_detail = check_no_monolithic_generator(run_dir)
    main_doc_ok, main_doc_detail = check_no_placeholders(run_dir / "main_doc.md")
    zh_doc_ok, zh_doc_detail = check_no_placeholders(run_dir / "main_doc_zh.md")
    version_ok, version_detail = check_version_manifest(run_dir)

    checks = [
        Check("run profile", "resolved", profile_name, True, expected_duration),
        Check("raw links", f">={minimums['raw_links']}", str(raw_link_count), raw_link_count >= minimums["raw_links"]),
        Check("serious reads", f">={minimums['serious_reads']} marked [S] or [serious]", str(serious_count), serious_count >= minimums["serious_reads"]),
        Check("source time split", f"bucketed 2016+ split with recent >= mid >= older-classic and older>={minimums.get('older_classic_sources', 5)}", time_split_detail, time_split_ok),
        Check("required source channels", ">=1 each from arxiv, acl, emnlp, iclr, neurips, icml", channels_detail, channels_ok),
        Check("source cards", f">={minimums['source_cards']}", str(source_card_count), source_card_count >= minimums["source_cards"]),
        Check("source card specificity", "source-specific pain/gap/inspiration, no repeated paragraphs", source_specific_detail, source_specific_ok),
        Check("raw ideas", f">={minimums['raw_ideas']} Idea N headings", str(raw_idea_count), raw_idea_count >= minimums["raw_ideas"]),
        Check("idea hardening specificity", "no generic repeated hardening language", ideas_specific_detail, ideas_specific_ok),
        Check("filtered candidates", f">={minimums['filtered_candidates']} Candidate N sections or table rows", str(candidate_count), candidate_count >= minimums["filtered_candidates"]),
        Check("related work depth", f">={minimums['related_works_per_candidate']} works per filtered candidate", related_detail, related_ok),
        Check("related work specificity", "candidate-specific collision notes, no generic repeated phrase", related_specific_detail, related_specific_ok),
        Check("debated ideas", f">={minimums['debated_ideas']} debate files or headings", str(debate_count), debate_count >= minimums["debated_ideas"]),
        Check("debate specificity", "role comments are idea-specific, not interchangeable", debate_specific_detail, debate_specific_ok),
        Check("final ideas", f">={minimums['final_ideas']} final proposal sections", str(final_idea_count), final_idea_count >= minimums["final_ideas"]),
        Check("main_doc.md quality", "filled final doc", main_doc_detail, main_doc_ok),
        Check("main_doc_zh.md quality", "filled Chinese final doc", zh_doc_detail, zh_doc_ok),
        Check("final proposal fields", "required fields filled for top 5 deep proposals and brief notes for 6-12", proposals_detail, proposals_ok),
        Check("main doc anti-template", "final proposals are not repeated template expansions", main_specific_detail, main_specific_ok),
        Check("Chinese final rewrite quality", "Chinese rewrite, technical English allowed but full English prose limited", zh_quality_detail, zh_quality_ok),
        Check("no monolithic artifact generator", "no run-local script that batch-generates research content", generator_detail, generator_ok),
        Check("VERSION.json manifest", "date/version/run_dir match checked directory", version_detail, version_ok),
    ]

    artifact_checks = []
    for artifact in REQUIRED_ARTIFACTS:
        path = run_dir / artifact
        exists = path.exists()
        artifact_checks.append(Check(f"artifact {artifact}", "exists", "yes" if exists else "no", exists))

    return artifact_checks + checks


def print_report(run_dir: Path, checks: list[Check]) -> None:
    print(f"Run check: {run_dir}")
    print("")
    for check in checks:
        status = "PASS" if check.passed else "FAIL"
        detail = f" - {check.detail}" if check.detail else ""
        print(f"[{status}] {check.name}: target {check.target}, actual {check.actual}{detail}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a completed Research Radar run.")
    parser.add_argument("run_dir", help="Path such as runs/YYYY_MM_DD/v1")
    parser.add_argument(
        "--profile",
        choices=["auto", *RUN_PROFILES.keys()],
        default="auto",
        help="Run target profile. auto reads VERSION.json and falls back to standard.",
    )
    args = parser.parse_args(argv)

    run_dir = Path(args.run_dir).resolve()
    if not run_dir.exists() or not run_dir.is_dir():
        print(f"CHECK_RUN FAILED: run directory does not exist: {run_dir}", file=sys.stderr)
        return 2

    profile_name, minimums, expected_duration = resolve_profile(run_dir, args.profile)
    checks = make_checks(run_dir, profile_name, minimums, expected_duration)
    print_report(run_dir, checks)
    failed = [check for check in checks if not check.passed]
    if failed:
        print("")
        print(f"CHECK_RUN FAILED: {len(failed)} checks failed", file=sys.stderr)
        return 1
    print("")
    print("CHECK_RUN PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
