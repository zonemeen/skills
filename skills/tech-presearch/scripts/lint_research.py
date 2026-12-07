#!/usr/bin/env python3
"""Deterministic anti-hallucination and structure linter for tech-presearch reports.

Zero external dependencies (Python 3 stdlib only). Supports English and Chinese
section headings, metadata labels, and Claim Ledger status tokens.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

CITATION_TOKEN_RE = re.compile(r"\[S(\d+)\]")
MULTI_CITATION_RE = re.compile(r"\[(S\d+(?:\s*,\s*S\d+)+)\]")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
DATE_RE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
LOCATOR_RE = re.compile(
    r"(https?://\S+|github:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+|gh:\S+|file://\S+|local:\S+|/[^\s|]+)",
    re.IGNORECASE,
)
UNVERIFIED_RE = re.compile(r"(\[UNVERIFIED\]|\[未查证\]|\[未验证\]|\bUNVERIFIED\b|未查证)", re.IGNORECASE)

PLACEHOLDER_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("literal_date_placeholder", re.compile(r"\bYYYY-MM-DD\b")),
    ("literal_version_placeholder", re.compile(r"\bvX\.Y(?:\.Z)?\b|\bvA\.B(?:\.C)?\b")),
    ("template_candidate", re.compile(r"<Candidate\s+[A-Z]>|<Research Title>|<Axis\s+\d+", re.IGNORECASE)),
    ("todo_tbd", re.compile(r"\b(?:TODO|TBD|FIXME|PLACEHOLDER)\b")),
    ("example_domain", re.compile(r"https?://(?:www\.)?example\.(?:com|org|net)\b", re.IGNORECASE)),
]

VERIFIED_STATUSES = {"verified", "已核验", "已验证"}
CONFLICTING_STATUSES = {"conflicting", "conflict", "存在冲突", "冲突"}
UNVERIFIED_STATUSES = {"unverified", "未查证", "未验证", "待验证"}
ALL_STATUSES = VERIFIED_STATUSES | CONFLICTING_STATUSES | UNVERIFIED_STATUSES


@dataclass
class Finding:
    severity: str  # ERROR | WARN
    code: str
    message: str
    line: int | None = None


@dataclass
class Section:
    title: str
    level: int
    start_line: int  # 1-based
    end_line: int  # 1-based inclusive
    lines: list[str]


@dataclass
class SourceEntry:
    sid: str  # e.g., "S1"
    tier: str  # T1 | T2 | T3 | ""
    source_type: str
    version_date: str
    locator: str
    line: int


def strip_fenced_code_blocks(lines: list[str]) -> list[tuple[int, str]]:
    """Return (1-based line_no, text) excluding fenced code blocks."""
    out: list[tuple[int, str]] = []
    in_fence = False
    fence_marker = ""
    for idx, line in enumerate(lines, start=1):
        stripped = line.lstrip()
        if not in_fence and (stripped.startswith("```") or stripped.startswith("~~~")):
            in_fence = True
            fence_marker = stripped[:3]
            continue
        if in_fence:
            if stripped.startswith(fence_marker):
                in_fence = False
                fence_marker = ""
            continue
        out.append((idx, line))
    return out


def parse_sections(lines: list[str]) -> list[Section]:
    non_code = strip_fenced_code_blocks(lines)
    headings: list[tuple[int, int, str]] = []
    for line_no, text in non_code:
        m = HEADING_RE.match(text)
        if m:
            level = len(m.group(1))
            if level >= 2:
                headings.append((line_no, level, m.group(2).strip()))

    sections: list[Section] = []
    total = len(lines)
    for idx, (start_line, level, title) in enumerate(headings):
        end_line = total
        for next_line, next_level, _ in headings[idx + 1 :]:
            if next_level <= level:
                end_line = next_line - 1
                break
        sections.append(
            Section(
                title=title,
                level=level,
                start_line=start_line,
                end_line=end_line,
                lines=lines[start_line - 1 : end_line],
            )
        )
    return sections


def split_md_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def is_separator_row(cells: list[str]) -> bool:
    if not cells:
        return False
    return all(bool(re.match(r"^:?-{2,}:?$", c.replace(" ", ""))) for c in cells)


def extract_markdown_tables(section: Section) -> list[list[tuple[int, list[str]]]]:
    """Extract tables as lists of (1-based line_no, cells), skipping separator rows."""
    tables: list[list[tuple[int, list[str]]]] = []
    current: list[tuple[int, list[str]]] = []
    in_fence = False
    for offset, raw in enumerate(section.lines):
        line_no = section.start_line + offset
        s = raw.strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            if current:
                tables.append(current)
                current = []
            continue
        if in_fence:
            continue
        if "|" in s and (s.startswith("|") or s.count("|") >= 2):
            cells = split_md_row(s)
            if is_separator_row(cells):
                continue
            current.append((line_no, cells))
        else:
            if current:
                tables.append(current)
                current = []
    if current:
        tables.append(current)
    return tables


def extract_citations(text: str) -> list[str]:
    ids: list[str] = []
    for m in CITATION_TOKEN_RE.finditer(text):
        ids.append(f"S{m.group(1)}")
    for m in MULTI_CITATION_RE.finditer(text):
        for part in m.group(1).split(","):
            part = part.strip()
            if part not in ids:
                ids.append(part)
    # preserve order, unique
    seen: set[str] = set()
    uniq: list[str] = []
    for item in ids:
        if item not in seen:
            seen.add(item)
            uniq.append(item)
    return uniq


def find_section(sections: list[Section], patterns: Iterable[str]) -> Section | None:
    compiled = [re.compile(p, re.IGNORECASE) for p in patterns]
    for sec in sections:
        if any(p.search(sec.title) for p in compiled):
            return sec
    return None


def parse_metadata(lines: list[str]) -> dict[str, tuple[int, str]]:
    """Parse top metadata bullets before the first ## heading."""
    meta: dict[str, tuple[int, str]] = {}
    for line_no, text in strip_fenced_code_blocks(lines):
        if HEADING_RE.match(text) and text.lstrip().startswith("##"):
            break
        m = re.match(r"^\s*[-*]\s+\*{0,2}([^:*：]+?)\*{0,2}\s*[:：]\s*(.+?)\s*$", text)
        if m:
            key = m.group(1).strip().lower()
            val = m.group(2).strip()
            meta[key] = (line_no, val)
    return meta


def lint_report(path: Path, strict: bool = False) -> tuple[list[Finding], dict[str, object]]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    findings: list[Finding] = []
    sections = parse_sections(lines)
    non_code = strip_fenced_code_blocks(lines)

    # 1. Placeholder leaks outside code fences
    for line_no, line in non_code:
        for code, pat in PLACEHOLDER_PATTERNS:
            if pat.search(line):
                findings.append(
                    Finding("ERROR", f"PLACEHOLDER_{code.upper()}", f"Unresolved template placeholder detected: {line.strip()[:100]}", line_no)
                )

    # 2. Metadata header checks
    meta = parse_metadata(lines)

    def get_meta(keys: list[str]) -> tuple[int, str] | None:
        for k, v in meta.items():
            if any(alias in k for alias in keys):
                return v
        return None

    date_entry = get_meta(["verification date", "verified", "核验日期", "验证日期", "调研日期"])
    if not date_entry:
        findings.append(Finding("ERROR", "META_MISSING_DATE", "Missing metadata field: Verification Date (YYYY-MM-DD)."))
    elif not DATE_RE.search(date_entry[1]):
        findings.append(
            Finding("ERROR", "META_INVALID_DATE", f"Verification Date must include an ISO date YYYY-MM-DD (got: {date_entry[1]!r}).", date_entry[0])
        )

    question_entry = get_meta(["decision question", "research question", "决策问题", "调研问题", "预研问题"])
    if not question_entry or len(question_entry[1].strip()) < 4:
        findings.append(Finding("ERROR", "META_MISSING_QUESTION", "Missing metadata field: Decision Question."))

    depth_tier = "standard"
    depth_entry = get_meta(["depth tier", "depth", "调研深度", "预研深度"])
    if not depth_entry:
        findings.append(Finding("ERROR" if strict else "WARN", "META_MISSING_DEPTH", "Missing metadata field: Depth Tier (quick | standard | deep)."))
    else:
        raw_depth = depth_entry[1].lower()
        if "quick" in raw_depth or "快速" in raw_depth:
            depth_tier = "quick"
        elif "deep" in raw_depth or "深度" in raw_depth:
            depth_tier = "deep"
        elif "standard" in raw_depth or "标准" in raw_depth:
            depth_tier = "standard"
        else:
            findings.append(
                Finding("ERROR", "META_INVALID_DEPTH", f"Depth Tier must be quick, standard, or deep (got: {depth_entry[1]!r}).", depth_entry[0])
            )

    # 3. Mandatory sections
    rec_sec = find_section(
        sections,
        [r"executive\s+recommendation", r"recommendation", r"tl;dr", r"核心结论", r"选型建议", r"推荐方案", r"执行摘要"],
    )
    if not rec_sec:
        findings.append(Finding("ERROR", "SECTION_MISSING_RECOMMENDATION", "Missing Executive Recommendation / Conclusion section."))
    else:
        rec_text = "\n".join(rec_sec.lines)
        if not re.search(r"(revisit|trigger|复审|切换条件|触发条件|重评)", rec_text, re.IGNORECASE):
            findings.append(
                Finding("ERROR" if strict else "WARN", "RECOMMENDATION_NO_REVISIT_TRIGGER", "Executive Recommendation lacks explicit Revisit Triggers.", rec_sec.start_line)
            )

    matrix_sec = find_section(
        sections,
        [r"comparison\s+matrix", r"weighted\s+comparison", r"evaluation\s+matrix", r"对比矩阵", r"横向对比", r"方案对比"],
    )
    if not matrix_sec:
        sev = "WARN" if depth_tier == "quick" else "ERROR"
        findings.append(Finding(sev, "SECTION_MISSING_MATRIX", "Missing Weighted Comparison Matrix section."))

    pitfall_sec = find_section(
        sections,
        [r"failure\s+modes", r"pitfalls?", r"devil'?s\s+advocate", r"risks?\s*(?:&|and)\s*pitfalls", r"踩坑", r"失效模式", r"反面论证", r"风险与限制"],
    )
    if not pitfall_sec:
        findings.append(Finding("ERROR", "SECTION_MISSING_PITFALLS", "Missing Failure Modes & Pitfalls (Devil's Advocate) section."))

    ledger_sec = find_section(
        sections,
        [r"claim\s+ledger", r"evidence\s+ledger", r"主张账本", r"事实账本", r"核验账本", r"核验清单"],
    )
    if not ledger_sec:
        findings.append(Finding("ERROR", "SECTION_MISSING_CLAIM_LEDGER", "Missing Claim Ledger section."))

    sources_sec = find_section(
        sections,
        [r"sources?\s*(?:&|and)\s*evidence", r"evidence\s+registry", r"sources?\s+registry", r"^sources?$", r"信源", r"证据登记", r"参考来源"],
    )
    if not sources_sec:
        findings.append(Finding("ERROR", "SECTION_MISSING_SOURCES", "Missing Sources & Evidence Registry section."))

    # 4. Parse Sources & Evidence Registry
    registry: dict[str, SourceEntry] = {}
    if sources_sec:
        tables = extract_markdown_tables(sources_sec)
        if not tables:
            findings.append(Finding("ERROR", "SOURCES_NO_TABLE", "Sources & Evidence Registry must contain a Markdown table.", sources_sec.start_line))
        else:
            table = tables[0]
            if len(table) < 2:
                findings.append(Finding("ERROR", "SOURCES_EMPTY", "Sources & Evidence Registry table has no entries.", sources_sec.start_line))
            else:
                header = [c.lower() for c in table[0][1]]

                def col_idx(candidates: list[str], default: int) -> int:
                    for i, h in enumerate(header):
                        if any(tok in h for tok in candidates):
                            return i
                    return default

                id_col = col_idx(["id", "编号"], 0)
                tier_col = col_idx(["tier", "等级", "层级", "可信"], 1)
                type_col = col_idx(["type", "类型"], 2)
                ver_col = col_idx(["version", "date", "版本", "日期"], 3)
                loc_col = col_idx(["locator", "url", "link", "来源", "链接", "路径"], len(header) - 1)

                for line_no, cells in table[1:]:
                    if len(cells) < 3:
                        findings.append(Finding("ERROR", "SOURCE_MALFORMED_ROW", f"Malformed source row with {len(cells)} columns.", line_no))
                        continue
                    raw_id = cells[id_col] if id_col < len(cells) else ""
                    m_id = re.search(r"S(\d+)", raw_id)
                    if not m_id:
                        findings.append(Finding("ERROR", "SOURCE_INVALID_ID", f"Invalid source ID {raw_id!r} (expected [S1], [S2], ...).", line_no))
                        continue
                    sid = f"S{m_id.group(1)}"
                    if sid in registry:
                        findings.append(Finding("ERROR", "SOURCE_DUPLICATE_ID", f"Duplicate source ID [{sid}] in registry.", line_no))
                        continue

                    raw_tier = (cells[tier_col] if tier_col < len(cells) else "").upper()
                    m_tier = re.search(r"\b(T[123])\b", raw_tier)
                    tier = m_tier.group(1) if m_tier else ""
                    if not tier:
                        findings.append(
                            Finding("ERROR", "SOURCE_INVALID_TIER", f"Source [{sid}] has invalid tier {raw_tier!r} (must be T1, T2, or T3).", line_no)
                        )

                    locator = cells[loc_col] if loc_col < len(cells) else ""
                    if not LOCATOR_RE.search(locator):
                        findings.append(
                            Finding("ERROR", "SOURCE_INVALID_LOCATOR", f"Source [{sid}] lacks a verifiable locator (URL, github:, file://, or local:).", line_no)
                        )

                    registry[sid] = SourceEntry(
                        sid=sid,
                        tier=tier,
                        source_type=cells[type_col] if type_col < len(cells) else "",
                        version_date=cells[ver_col] if ver_col < len(cells) else "",
                        locator=locator,
                        line=line_no,
                    )

    # 5. Cross-reference citations across the document (excluding the Sources section itself)
    cited_ids: set[str] = set()
    dangling_seen: set[str] = set()
    sources_range = (sources_sec.start_line, sources_sec.end_line) if sources_sec else (-1, -1)

    for line_no, line in non_code:
        if sources_range[0] <= line_no <= sources_range[1]:
            continue
        for sid in extract_citations(line):
            cited_ids.add(sid)
            if sid not in registry and sid not in dangling_seen:
                dangling_seen.add(sid)
                findings.append(
                    Finding("ERROR", "CITATION_DANGLING", f"Citation [{sid}] is referenced in the report but missing from Sources Registry.", line_no)
                )

    for sid, entry in registry.items():
        if sid not in cited_ids:
            findings.append(
                Finding("ERROR" if strict else "WARN", "SOURCE_ORPHAN", f"Source [{sid}] is listed in Sources Registry but never cited in the report.", entry.line)
            )

    # 6. Primary-source (T1) ratio floor (T2 engineering issues/code do not penalize T1; T3 blogs must not outnumber T1)
    cited_registered = [registry[sid] for sid in cited_ids if sid in registry]
    t1_count = sum(1 for e in cited_registered if e.tier == "T1")
    t3_count = sum(1 for e in cited_registered if e.tier == "T3")
    t1_ratio = (t1_count / len(cited_registered)) if cited_registered else 0.0
    t1_vs_t3_ratio = (t1_count / (t1_count + t3_count)) if (t1_count + t3_count) else 0.0
    if cited_registered:
        if t1_count == 0:
            findings.append(Finding("ERROR", "NO_PRIMARY_SOURCES", "Zero T1 primary sources cited. At least one T1 source is mandatory."))
        elif t3_count > 0 and t1_vs_t3_ratio < 0.5:
            findings.append(
                Finding(
                    "ERROR" if strict else "WARN",
                    "LOW_T1_RATIO",
                    f"Secondary T3 sources ({t3_count}) outnumber primary T1 sources ({t1_count}); T1/(T1+T3) is {t1_vs_t3_ratio:.0%} (< 50% floor).",
                )
            )

    # 7. Claim Ledger integrity
    claim_count = 0
    if ledger_sec:
        tables = extract_markdown_tables(ledger_sec)
        if not tables or len(tables[0]) < 2:
            findings.append(Finding("ERROR", "LEDGER_EMPTY", "Claim Ledger must contain a Markdown table with at least 1 claim row.", ledger_sec.start_line))
        else:
            table = tables[0]
            header = [c.lower() for c in table[0][1]]

            def l_col(candidates: list[str], default: int) -> int:
                for i, h in enumerate(header):
                    if any(tok in h for tok in candidates):
                        return i
                return default

            id_col = l_col(["claim id", "id", "编号"], 0)
            status_col = l_col(["status", "状态", "结论"], 2)
            ev_col = l_col(["evidence", "source", "citation", "证据", "来源", "引用"], 3)
            note_col = l_col(["note", "说明", "备注", "verification"], len(header) - 1)

            for line_no, cells in table[1:]:
                claim_count += 1
                cid = cells[id_col] if id_col < len(cells) else f"row@{line_no}"
                raw_status = (cells[status_col] if status_col < len(cells) else "").strip()
                norm_status = re.sub(r"[`*\[\]]", "", raw_status).strip().lower()
                if norm_status not in ALL_STATUSES:
                    findings.append(
                        Finding(
                            "ERROR",
                            "LEDGER_INVALID_STATUS",
                            f"Claim {cid} has invalid status {raw_status!r} (expected VERIFIED, CONFLICTING, or UNVERIFIED).",
                            line_no,
                        )
                    )
                    continue

                ev_text = cells[ev_col] if ev_col < len(cells) else ""
                row_cites = extract_citations(ev_text)
                note_text = (cells[note_col] if note_col < len(cells) else "").strip()

                if norm_status in VERIFIED_STATUSES:
                    if not row_cites:
                        findings.append(
                            Finding("ERROR", "VERIFIED_CLAIM_UNCITED", f"VERIFIED claim {cid} has no [S<n>] citation in Evidence column.", line_no)
                        )
                    else:
                        tiers = {registry[s].tier for s in row_cites if s in registry}
                        if tiers and tiers == {"T3"}:
                            findings.append(
                                Finding("ERROR", "VERIFIED_CLAIM_T3_ONLY", f"VERIFIED claim {cid} relies solely on T3 secondary source(s): {row_cites}.", line_no)
                            )
                elif norm_status in CONFLICTING_STATUSES:
                    if len(row_cites) < 2:
                        findings.append(
                            Finding(
                                "ERROR" if strict else "WARN",
                                "CONFLICTING_CLAIM_SINGLE_SOURCE",
                                f"CONFLICTING claim {cid} should cite at least 2 sources showing the conflict (found {len(row_cites)}).",
                                line_no,
                            )
                        )
                elif norm_status in UNVERIFIED_STATUSES:
                    if not note_text or note_text in {"-", "—", "N/A"}:
                        findings.append(
                            Finding("WARN", "UNVERIFIED_CLAIM_NO_NOTE", f"UNVERIFIED claim {cid} should explain what is missing or what spike resolves it.", line_no)
                        )

            if depth_tier in {"standard", "deep"} and claim_count < 3:
                findings.append(
                    Finding("WARN", "LEDGER_SPARSE", f"Claim Ledger has only {claim_count} row(s) for depth tier '{depth_tier}' (recommended >= 3).", ledger_sec.start_line)
                )

    # 8. Comparison Matrix evidence gate
    if matrix_sec:
        tables = extract_markdown_tables(matrix_sec)
        if not tables or len(tables[0]) < 2:
            findings.append(Finding("ERROR", "MATRIX_EMPTY", "Comparison Matrix section must contain a Markdown table with data rows.", matrix_sec.start_line))
        else:
            for line_no, cells in tables[0][1:]:
                row_text = " ".join(cells[1:]) if len(cells) > 1 else " ".join(cells)
                row_cites = extract_citations(row_text)
                has_unverified = bool(UNVERIFIED_RE.search(row_text))
                if not row_cites and not has_unverified:
                    findings.append(
                        Finding(
                            "ERROR" if strict else "WARN",
                            "MATRIX_ROW_UNCITED",
                            f"Comparison Matrix row '{cells[0][:40]}' has neither [S<n>] citations nor [UNVERIFIED] marker.",
                            line_no,
                        )
                    )
                elif row_cites and not has_unverified:
                    tiers = {registry[s].tier for s in row_cites if s in registry}
                    if tiers and tiers == {"T3"}:
                        findings.append(
                            Finding(
                                "ERROR",
                                "MATRIX_ROW_T3_ONLY",
                                f"Comparison Matrix row '{cells[0][:40]}' cites only T3 secondary source(s) without T1/T2 corroboration or [UNVERIFIED].",
                                line_no,
                            )
                        )

    error_count = sum(1 for f in findings if f.severity == "ERROR")
    warn_count = sum(1 for f in findings if f.severity == "WARN")
    summary = {
        "file": str(path),
        "strict": strict,
        "depth_tier": depth_tier,
        "sources_registered": len(registry),
        "sources_cited": len(cited_registered),
        "t1_cited": t1_count,
        "t1_ratio": round(t1_ratio, 3),
        "claims_checked": claim_count,
        "errors": error_count,
        "warnings": warn_count,
        "passed": error_count == 0,
    }
    return findings, summary


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Validate a tech-presearch Markdown report against anti-hallucination and structure gates."
    )
    parser.add_argument("report", type=Path, help="Path to the research Markdown report")
    parser.add_argument("--strict", action="store_true", help="Enforce strict thresholds (orphan sources, T1 >= 50%%, matrix citations)")
    parser.add_argument("--fail-on-warn", action="store_true", help="Exit non-zero if any WARN is present")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    if not args.report.is_file():
        print(f"ERROR: Report file not found: {args.report}", file=sys.stderr)
        return 2

    findings, summary = lint_report(args.report, strict=args.strict)

    if args.json:
        print(json.dumps({"summary": summary, "findings": [asdict(f) for f in findings]}, indent=2, ensure_ascii=False))
    else:
        status = "PASS" if summary["passed"] else "FAIL"
        print(
            f"[{status}] {args.report.name} — ERROR: {summary['errors']}, WARN: {summary['warnings']} "
            f"(Sources: {summary['sources_cited']}/{summary['sources_registered']} cited, "
            f"T1: {summary['t1_cited']} [{summary['t1_ratio']:.0%}], Claims: {summary['claims_checked']})"
        )
        for f in findings:
            loc = f"L{f.line}" if f.line else "-"
            print(f"  {f.severity:<5} [{f.code}] ({loc}) {f.message}")

    if summary["errors"] > 0:
        return 1
    if args.fail_on_warn and summary["warnings"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
