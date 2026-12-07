#!/usr/bin/env python3
"""Deterministic static specification linter for tech-design-html (Stage 2 / 2.5 gate).

Zero third-party dependencies (Python 3 standard library only).
Performs domain-agnostic structural and cross-chapter consistency checks on any
Markdown technical design specification (`spec.md`):
  1. Markdown table schema definitions <-> executable SQL DDL (columns & indexes)
  2. Enum summary table <-> SQL CHECK constraints & API enum field references
  3. Error code dictionary <-> explicit error-code references in prose/tables
  4. Non-sargable SQL range predicates (e.g., NOW() + INTERVAL * column)
  5. Data retention/TTL commitments <-> explicit cleanup worker / ILM ownership
  6. Document hygiene (unclosed code fences, leftover TODO/TBD, optional diagram links)
  7. Human-first readability & scannability (overlong prose blocks, overlong table cells,
     and defensive exclamation tone)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path


COMMON_NON_ENUM_TOKENS = {
    "API", "HTTP", "HTTPS", "JSON", "JSONB", "YAML", "HTML", "UTF", "UTC", "ISO",
    "URL", "URI", "UUID", "ID", "UID", "IP", "TCP", "UDP", "TLS", "MTLS", "DNS",
    "SQL", "DDL", "DML", "DB", "PG", "PK", "FK", "UK", "IDX", "TTL", "SLO", "SLA",
    "RPO", "RTO", "QPS", "TPS", "CPU", "RAM", "GPU", "SSD", "IO", "IOPS", "OOM",
    "RBAC", "IAM", "SSO", "OIDC", "ACL", "HMAC", "SHA", "AES", "GCM", "JWT", "STS",
    "K8S", "PVC", "PV", "CSI", "RWO", "RWX", "ROX", "CNI", "CRD", "ENV", "CLI",
    "SDK", "RPC", "GRPC", "REST", "POST", "GET", "PUT", "DELETE", "PATCH", "HEAD",
    "NULL", "TRUE", "FALSE", "NONE", "NOT", "AND", "OR", "IN", "ON", "AS", "BY",
    "DESC", "ASC", "LIMIT", "WHERE", "SELECT", "INSERT", "UPDATE", "CREATE", "DROP",
    "TABLE", "INDEX", "UNIQUE", "CHECK", "DEFAULT", "PRIMARY", "KEY", "BIGINT",
    "INTEGER", "INT", "SMALLINT", "VARCHAR", "TEXT", "BOOLEAN", "TIMESTAMPTZ",
    "TIMESTAMP", "DATE", "TIME", "NOW", "INTERVAL", "MIN", "MAX", "AVG", "SUM",
    "COUNT", "SSOT", "ADR", "SOP", "AC", "TC", "RT", "ILM", "WAL", "MVCC", "ACID",
    "TOCTOU", "SPOF", "DOS", "DDOS", "PII", "CVE", "KMS", "DAG", "MQ", "KV",
    "MIB", "GIB", "TIB", "MB", "GB", "TB", "KB", "MS", "SEC", "EACCES", "EPERM",
    "EOF", "STDOUT", "STDERR", "POD", "JOB", "CRD", "S3", "ETAG", "MD5", "SHA256",
    "APP", "ADMIN", "SYSTEM", "OPS", "SERVICE", "USER", "SRE", "DBA", "UI", "API_KEY",
    "X_API_KEY", "BEARER", "CONTENT_TYPE", "AUTHORIZATION", "NONCE", "SIGN",
    "P0", "P1", "P2", "P3", "V1", "V2", "OK", "NG", "NA", "TBD", "TODO",
}


@dataclass
class Finding:
    severity: str  # "ERROR" | "WARN"
    rule: str
    location: str
    message: str


@dataclass
class Section:
    level: int
    title: str
    line_no: int
    body_lines: list[tuple[int, str]]


@dataclass
class MdTable:
    section_title: str
    start_line: int
    headers: list[str]
    rows: list[tuple[int, list[str]]]


def strip_md_inline(text: str) -> str:
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    return text.strip()


def parse_markdown_structure(lines: list[str]) -> tuple[list[Section], list[dict], list[Finding]]:
    """Split markdown into sections and fenced code blocks while checking fence hygiene."""
    sections: list[Section] = []
    code_blocks: list[dict] = []
    hygiene_findings: list[Finding] = []

    current_section = Section(level=0, title="Document Root", line_no=1, body_lines=[])
    sections.append(current_section)

    in_fence = False
    fence_lang = ""
    fence_start = 0
    fence_lines: list[str] = []

    for idx, line in enumerate(lines, start=1):
        fence_match = re.match(r"^\s*```([A-Za-z0-9_+-]*)\s*$", line)
        if fence_match:
            if not in_fence:
                in_fence = True
                fence_lang = fence_match.group(1).lower()
                fence_start = idx
                fence_lines = []
            else:
                code_blocks.append(
                    {
                        "lang": fence_lang,
                        "start_line": fence_start,
                        "end_line": idx,
                        "section": current_section.title,
                        "content": "\n".join(fence_lines),
                    }
                )
                in_fence = False
                fence_lang = ""
                fence_lines = []
            continue

        if in_fence:
            fence_lines.append(line)
            continue

        hdr_match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if hdr_match:
            current_section = Section(
                level=len(hdr_match.group(1)),
                title=strip_md_inline(hdr_match.group(2)),
                line_no=idx,
                body_lines=[],
            )
            sections.append(current_section)
        else:
            current_section.body_lines.append((idx, line))

    if in_fence:
        hygiene_findings.append(
            Finding(
                severity="ERROR",
                rule="unclosed_code_fence",
                location=f"L{fence_start}",
                message=f"Unclosed fenced code block starting at line {fence_start} (lang='{fence_lang}').",
            )
        )

    return sections, code_blocks, hygiene_findings


def extract_md_tables(sections: list[Section]) -> list[MdTable]:
    tables: list[MdTable] = []
    for sec in sections:
        blines = sec.body_lines
        i = 0
        while i + 1 < len(blines):
            ln, line = blines[i]
            _, next_line = blines[i + 1]
            if (
                "|" in line
                and re.match(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$", next_line)
            ):
                headers = [strip_md_inline(c) for c in split_pipe_row(line)]
                rows: list[tuple[int, list[str]]] = []
                j = i + 2
                while j < len(blines) and "|" in blines[j][1] and blines[j][1].strip():
                    r_ln, r_line = blines[j]
                    cells = split_pipe_row(r_line)
                    if len(cells) >= 2:
                        rows.append((r_ln, cells))
                    j += 1
                tables.append(MdTable(section_title=sec.title, start_line=ln, headers=headers, rows=rows))
                i = j
            else:
                i += 1
    return tables


def split_pipe_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    # Split on unescaped pipes
    parts = re.split(r"(?<!\\)\|", s)
    return [p.replace("\\|", "|").strip() for p in parts]


def strip_sql_comments(sql: str) -> str:
    sql = re.sub(r"--[^\n]*", "", sql)
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.S)
    return sql


def split_top_level_commas(text: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    in_sq = False
    for ch in text:
        if ch == "'" and (not buf or buf[-1] != "\\"):
            in_sq = not in_sq
            buf.append(ch)
        elif not in_sq:
            if ch == "(":
                depth += 1
                buf.append(ch)
            elif ch == ")":
                depth = max(0, depth - 1)
                buf.append(ch)
            elif ch == "," and depth == 0:
                parts.append("".join(buf).strip())
                buf = []
            else:
                buf.append(ch)
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def parse_sql_ddl(code_blocks: list[dict]) -> dict:
    """Parse CREATE TABLE, CREATE INDEX, and CHECK (... IN (...)) from SQL code blocks."""
    tables: dict[str, dict] = {}
    indexes_by_table: dict[str, set[str]] = {}
    unique_indexed_by_table: dict[str, set[str]] = {}
    check_enums: list[dict] = []

    sql_blocks = [
        b for b in code_blocks if b["lang"] in ("sql", "postgresql", "postgres", "psql", "mysql", "ddl")
    ]
    for blk in sql_blocks:
        cleaned = strip_sql_comments(blk["content"])

        # 1. CREATE TABLE
        for m in re.finditer(
            r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(?:[A-Za-z0-9_\"`]+\.)?[\"`]?([A-Za-z_][A-Za-z0-9_]*)[\"`]?\s*\(",
            cleaned,
            flags=re.I,
        ):
            tbl = m.group(1).lower()
            start_pos = m.end()
            depth = 1
            in_sq = False
            pos = start_pos
            while pos < len(cleaned) and depth > 0:
                ch = cleaned[pos]
                if ch == "'":
                    in_sq = not in_sq
                elif not in_sq:
                    if ch == "(":
                        depth += 1
                    elif ch == ")":
                        depth -= 1
                pos += 1
            body = cleaned[start_pos : pos - 1]
            cols: list[str] = []
            inline_indexed: set[str] = set()
            inline_unique: set[str] = set()

            for item in split_top_level_commas(body):
                if not item:
                    continue
                upper_item = item.upper().lstrip()
                if upper_item.startswith(("CONSTRAINT ", "PRIMARY ", "UNIQUE ", "CHECK ", "FOREIGN ", "INDEX ", "KEY ")):
                    pk_m = re.search(r"(?:PRIMARY\s+KEY|UNIQUE)\s*\(([^)]+)\)", item, flags=re.I)
                    if pk_m:
                        for c in pk_m.group(1).split(","):
                            cn = re.sub(r"[\"`\s].*$", "", c.strip()).lower()
                            if cn:
                                inline_indexed.add(cn)
                                inline_unique.add(cn)
                    chk_m = re.search(
                        r"CHECK\s*\(\s*[\"`]?([A-Za-z_][A-Za-z0-9_]*)[\"`]?\s+IN\s*\(([^)]+)\)",
                        item,
                        flags=re.I,
                    )
                    if chk_m:
                        col_name = chk_m.group(1).lower()
                        vals = re.findall(r"'([A-Z][A-Z0-9_]{1,})'", chk_m.group(2))
                        if len(vals) >= 2:
                            check_enums.append(
                                {
                                    "table": tbl,
                                    "column": col_name,
                                    "values": set(vals),
                                    "line": blk["start_line"],
                                }
                            )
                    continue

                col_m = re.match(r"[\"`]?([A-Za-z_][A-Za-z0-9_]*)[\"`]?\s+", item)
                if col_m:
                    cn = col_m.group(1).lower()
                    cols.append(cn)
                    if re.search(r"\bPRIMARY\s+KEY\b", item, flags=re.I):
                        inline_indexed.add(cn)
                        inline_unique.add(cn)
                    if re.search(r"\bUNIQUE\b", item, flags=re.I):
                        inline_indexed.add(cn)
                        inline_unique.add(cn)
                    chk_m = re.search(
                        r"CHECK\s*\(\s*[\"`]?([A-Za-z_][A-Za-z0-9_]*)[\"`]?\s+IN\s*\(([^)]+)\)",
                        item,
                        flags=re.I,
                    )
                    if chk_m:
                        vals = re.findall(r"'([A-Z][A-Z0-9_]{1,})'", chk_m.group(2))
                        if len(vals) >= 2:
                            check_enums.append(
                                {
                                    "table": tbl,
                                    "column": chk_m.group(1).lower(),
                                    "values": set(vals),
                                    "line": blk["start_line"],
                                }
                            )

            tables[tbl] = {
                "columns": cols,
                "line": blk["start_line"],
            }
            indexes_by_table.setdefault(tbl, set()).update(inline_indexed)
            unique_indexed_by_table.setdefault(tbl, set()).update(inline_unique)

        # 2. CREATE [UNIQUE] INDEX
        for m in re.finditer(
            r"CREATE\s+(UNIQUE\s+)?INDEX\s+(?:CONCURRENTLY\s+)?(?:IF\s+NOT\s+EXISTS\s+)?"
            r"[\"`]?[A-Za-z_][A-Za-z0-9_]*[\"`]?\s+ON\s+(?:[A-Za-z0-9_\"`]+\.)?[\"`]?([A-Za-z_][A-Za-z0-9_]*)[\"`]?"
            r"(?:\s+USING\s+[A-Za-z0-9_]+)?\s*\(([^)]+)\)",
            cleaned,
            flags=re.I,
        ):
            is_unique = bool(m.group(1))
            tbl = m.group(2).lower()
            cols_raw = m.group(3)
            for col_expr in split_top_level_commas(cols_raw):
                # Strip ASC/DESC/NULLS/expression wrappers cleanly
                tokens = re.findall(r"\b([a-z_][a-z0-9_]*)\b", col_expr.lower())
                for tok in tokens:
                    if tok not in ("asc", "desc", "nulls", "first", "last", "lower", "upper", "coalesce"):
                        indexes_by_table.setdefault(tbl, set()).add(tok)
                        if is_unique:
                            unique_indexed_by_table.setdefault(tbl, set()).add(tok)
                        break

    return {
        "tables": tables,
        "indexes_by_table": indexes_by_table,
        "unique_indexed_by_table": unique_indexed_by_table,
        "check_enums": check_enums,
    }


def check_ddl_vs_md_tables(md_tables: list[MdTable], ddl: dict) -> list[Finding]:
    findings: list[Finding] = []
    sql_tables = ddl["tables"]
    if not sql_tables:
        return findings

    for tbl_md in md_tables:
        # Match heading to a SQL table name
        matched_sql_tbl = None
        sec_lower = tbl_md.section_title.lower()
        for tname in sorted(sql_tables.keys(), key=len, reverse=True):
            if re.search(rf"(?<![a-z0-9_]){re.escape(tname)}(?![a-z0-9_])", sec_lower):
                matched_sql_tbl = tname
                break
        if not matched_sql_tbl:
            continue

        # Identify column-name column and key/constraint column
        col_idx = None
        key_idx = None
        for i, h in enumerate(tbl_md.headers):
            hl = h.lower()
            if col_idx is None and re.search(r"^(列名|字段名?|column|field)", hl):
                col_idx = i
            if key_idx is None and re.search(r"(键|约束|索引|key|index|constraint)", hl):
                key_idx = i
        if col_idx is None:
            continue

        md_cols: list[tuple[int, str, str]] = []
        for r_ln, cells in tbl_md.rows:
            if col_idx >= len(cells):
                continue
            cname = strip_md_inline(cells[col_idx]).strip().lower()
            if not re.match(r"^[a-z_][a-z0-9_]*$", cname):
                continue
            ktext = strip_md_inline(cells[key_idx]) if (key_idx is not None and key_idx < len(cells)) else ""
            md_cols.append((r_ln, cname, ktext))

        if not md_cols:
            continue

        ddl_cols = set(sql_tables[matched_sql_tbl]["columns"])
        md_col_set = {c for _, c, _ in md_cols}
        ddl_idx_cols = ddl["indexes_by_table"].get(matched_sql_tbl, set())
        ddl_uk_cols = ddl["unique_indexed_by_table"].get(matched_sql_tbl, set())

        # Missing/extra columns
        for r_ln, cname, ktext in md_cols:
            if cname not in ddl_cols:
                findings.append(
                    Finding(
                        severity="ERROR",
                        rule="ddl_column_missing",
                        location=f"L{r_ln} ({matched_sql_tbl}.{cname})",
                        message=f"Column `{cname}` is documented in Markdown table `{matched_sql_tbl}` but missing from SQL `CREATE TABLE {matched_sql_tbl}`.",
                    )
                )
            # Check declared IDX / UK markers against DDL indexes
            has_idx_mark = bool(re.search(r"\b(IDX|INDEX)\b", ktext, flags=re.I))
            has_uk_mark = bool(re.search(r"\b(UK\d*|UNIQUE|PARTIAL\s+UK)\b", ktext, flags=re.I))
            if has_idx_mark and cname not in ddl_idx_cols:
                findings.append(
                    Finding(
                        severity="ERROR",
                        rule="ddl_index_missing",
                        location=f"L{r_ln} ({matched_sql_tbl}.{cname})",
                        message=f"Column `{matched_sql_tbl}.{cname}` is marked `{ktext}` in Markdown table definition, but no matching index exists in SQL DDL.",
                    )
                )
            if has_uk_mark and cname not in ddl_uk_cols:
                findings.append(
                    Finding(
                        severity="ERROR",
                        rule="ddl_unique_index_missing",
                        location=f"L{r_ln} ({matched_sql_tbl}.{cname})",
                        message=f"Column `{matched_sql_tbl}.{cname}` is marked unique (`{ktext}`) in Markdown table definition, but no matching UNIQUE index/constraint exists in SQL DDL.",
                    )
                )

        for ddl_c in sorted(ddl_cols - md_col_set):
            findings.append(
                Finding(
                    severity="WARN",
                    rule="md_column_undocumented",
                    location=f"L{sql_tables[matched_sql_tbl]['line']} ({matched_sql_tbl}.{ddl_c})",
                    message=f"Column `{ddl_c}` exists in SQL `CREATE TABLE {matched_sql_tbl}` but is missing from the Markdown table definition.",
                )
            )

    return findings


def check_enums(md_tables: list[MdTable], ddl: dict) -> list[Finding]:
    findings: list[Finding] = []
    declared_enums: set[str] = set()
    enum_groups: list[tuple[str, set[str]]] = []

    for tbl in md_tables:
        if re.search(r"(枚举|enum)", tbl.section_title, flags=re.I):
            for _, cells in tbl.rows:
                if len(cells) < 2:
                    continue
                group_label = strip_md_inline(cells[0])
                val_text = cells[1]
                tokens = set(re.findall(r"`([A-Z][A-Z0-9_]{2,})`", val_text))
                if not tokens:
                    tokens = {
                        t for t in re.findall(r"\b([A-Z][A-Z0-9_]{2,})\b", strip_md_inline(val_text))
                        if t not in COMMON_NON_ENUM_TOKENS
                    }
                if tokens:
                    declared_enums.update(tokens)
                    enum_groups.append((group_label, tokens))

    if not declared_enums:
        return findings

    # 1. Cross-check SQL CHECK (... IN (...)) against Enum Summary table
    for chk in ddl["check_enums"]:
        missing_vals = sorted(v for v in chk["values"] if v not in declared_enums)
        if missing_vals:
            vals_str = ", ".join(f"`{v}`" for v in missing_vals)
            findings.append(
                Finding(
                    severity="WARN",
                    rule="enum_missing_from_summary",
                    location=f"L{chk['line']} ({chk['table']}.{chk['column']})",
                    message=f"SQL CHECK constraint value(s) {vals_str} on `{chk['table']}.{chk['column']}` are not listed in the Enum Summary table.",
                )
            )

    # 2. Cross-check API parameter/response tables for enum-typed fields
    enum_field_re = re.compile(
        r"^(status|[a-z0-9_]*_status|action|event_type|[a-z0-9_]*_mode|trigger_source|actor_type)$",
        flags=re.I,
    )
    for tbl in md_tables:
        if re.search(r"(枚举|enum)", tbl.section_title, flags=re.I):
            continue
        field_idx = None
        desc_idx = None
        for i, h in enumerate(tbl.headers):
            hl = h.lower()
            if field_idx is None and re.search(r"^(字段|参数|field|param|name)", hl):
                field_idx = i
            if desc_idx is None and re.search(r"(说明|约束|描述|description|notes|constraint)", hl):
                desc_idx = i
        if field_idx is None or desc_idx is None:
            continue

        for r_ln, cells in tbl.rows:
            if max(field_idx, desc_idx) >= len(cells):
                continue
            fname = strip_md_inline(cells[field_idx]).strip().lower()
            if not enum_field_re.match(fname):
                continue
            desc_raw = cells[desc_idx]
            backticked = re.findall(r"`([A-Z][A-Z0-9_]{2,})`", desc_raw)
            if not backticked:
                continue
            # Only enforce when the row clearly lists enum values (at least one known enum present)
            if not any(tok in declared_enums for tok in backticked):
                continue
            for tok in backticked:
                if tok in declared_enums or tok in COMMON_NON_ENUM_TOKENS:
                    continue
                findings.append(
                    Finding(
                        severity="ERROR",
                        rule="undeclared_enum_in_contract",
                        location=f"L{r_ln} ({tbl.section_title} -> {fname})",
                        message=f"Enum value `{tok}` referenced in field `{fname}` is not declared in the Enum Summary table.",
                    )
                )

    return findings


def check_error_codes(md_tables: list[MdTable], sections: list[Section]) -> list[Finding]:
    findings: list[Finding] = []
    declared_codes: set[str] = set()
    retryable_codes: set[str] = set()
    err_table_line = 0

    for tbl in md_tables:
        hdrs_joined = " ".join(h.lower() for h in tbl.headers)
        if not (
            re.search(r"(错误码|error\s*code)", tbl.section_title, flags=re.I)
            or ("code" in hdrs_joined and re.search(r"(可重试|retry)", hdrs_joined))
        ):
            continue
        code_idx = 0
        retry_idx = None
        for i, h in enumerate(tbl.headers):
            hl = h.lower()
            if re.search(r"(^code$|错误码)", hl):
                code_idx = i
            if re.search(r"(可重试|retry)", hl):
                retry_idx = i
        err_table_line = tbl.start_line
        for _, cells in tbl.rows:
            if code_idx >= len(cells):
                continue
            cval = strip_md_inline(cells[code_idx]).strip()
            if re.match(r"^[0-9]{1,6}$", cval) or re.match(r"^[A-Z][A-Z0-9_]{2,}$", cval):
                declared_codes.add(cval)
                if retry_idx is not None and retry_idx < len(cells):
                    rval = strip_md_inline(cells[retry_idx]).lower()
                    if any(tok in rval for tok in ("是", "yes", "true", "条件重试", "retry")):
                        retryable_codes.add(cval)

    if not declared_codes:
        return findings

    # Determine numeric code digit lengths used (excluding "0" / standard 3-digit HTTP codes)
    numeric_lengths = {len(c) for c in declared_codes if c.isdigit() and len(c) >= 4}
    if numeric_lengths:
        len_min, len_max = min(numeric_lengths), max(numeric_lengths)
        ref_pattern = re.compile(
            rf"(?:code\s*=\s*|返回\s*`?|返\s*`?|抛\s*`?|报\s*`?|错误码\s*`?|error\s*code\s*`?)"
            rf"([1-9][0-9]{{{len_min - 1},{len_max - 1}}})(?![0-9])",
            flags=re.I,
        )
        seen_missing: set[str] = set()
        for sec in sections:
            for ln, line in sec.body_lines:
                for m in ref_pattern.finditer(line):
                    code = m.group(1)
                    if code not in declared_codes and code not in seen_missing:
                        seen_missing.add(code)
                        findings.append(
                            Finding(
                                severity="ERROR",
                                rule="undeclared_error_code",
                                location=f"L{ln} ({sec.title})",
                                message=f"Business error code `{code}` is referenced in prose/table but not defined in the Error Code table (L{err_table_line}).",
                            )
                        )

    # Verify idempotency semantics exist if retryable codes are declared
    if retryable_codes:
        full_text = "\n".join(line for sec in sections for _, line in sec.body_lines)
        if not re.search(r"(idempotenc|幂等)", full_text, flags=re.I):
            findings.append(
                Finding(
                    severity="WARN",
                    rule="retryable_without_idempotency",
                    location=f"L{err_table_line}",
                    message="Error code table marks codes as retryable, but no idempotency handling strategy is documented.",
                )
            )

    return findings


def check_sql_sargability(code_blocks: list[dict]) -> list[Finding]:
    findings: list[Finding] = []
    # Detect column-on-column expressions inside NOW() +/- INTERVAL range predicates
    non_sargable_re = re.compile(
        r"\b([a-z_][a-z0-9_]*)\s*(?:<=|>=|<|>)\s*(?:NOW\(\)|CURRENT_TIMESTAMP)\s*[+-]\s*"
        r"(?:INTERVAL\s*'[^']+'\s*\*\s*([a-z_][a-z0-9_]*)|([a-z_][a-z0-9_]*)\s*\*\s*INTERVAL)",
        flags=re.I,
    )
    for blk in code_blocks:
        if blk["lang"] not in ("sql", "postgresql", "postgres", "psql", "mysql"):
            continue
        for offset, line in enumerate(blk["content"].splitlines(), start=1):
            m = non_sargable_re.search(line)
            if m:
                col1 = m.group(1)
                col2 = m.group(2) or m.group(3)
                findings.append(
                    Finding(
                        severity="WARN",
                        rule="sql_non_sargable_predicate",
                        location=f"L{blk['start_line'] + offset} ({blk['section']})",
                        message=(
                            f"Range predicate `{col1} <= NOW() +/- INTERVAL * {col2}` compares two columns per row "
                            "and cannot use an index range scan efficiently; consider storing an indexed computed column (e.g., `next_renew_at`)."
                        ),
                    )
                )
    return findings


def check_retention_ownership(md_tables: list[MdTable], sections: list[Section]) -> list[Finding]:
    findings: list[Finding] = []
    db_retention_mentions: list[tuple[int, str]] = []

    for tbl in md_tables:
        if not re.search(r"(表清单|存储对象|table\s*inventory|storage)", tbl.section_title, flags=re.I):
            continue
        for r_ln, cells in tbl.rows:
            row_txt = " ".join(strip_md_inline(c) for c in cells)
            if re.search(r"(保留\s*\d+\s*(天|小时|月|年)|retain\s+\d+\s*(day|hour|month|year)|24\s*小时|180\s*天)", row_txt, flags=re.I):
                # Ignore pure object-storage ILM rows
                if not re.search(r"\b(ILM|MinIO|S3|Bucket)\b", row_txt, flags=re.I):
                    db_retention_mentions.append((r_ln, strip_md_inline(cells[0]) if cells else "table"))

    if not db_retention_mentions:
        return findings

    # Check if any active architecture/deployment/workflow section names a V1 cleanup worker or CronJob
    # (exclude future evolution/roadmap sections so V2.0 plans don't mask missing V1 cleanup ownership)
    active_lines = [
        line
        for sec in sections
        if not re.search(r"(演进|路线|evolution|roadmap|future)", sec.title, flags=re.I)
        for _, line in sec.body_lines
        if not re.search(r"(演进|下一阶段|V2\.0|升级为.*分区)", line, flags=re.I)
    ]
    active_text = "\n".join(active_lines)
    has_named_cleanup_worker = bool(
        re.search(
            r"(`?[a-z0-9_]*(cleanup|retention|purge|prune|gc|expire)[a-z0-9_]*(_worker|_loop|_job|_cron)`?|"
            r"\b(CronJob|pg_cron|TTL\s+index)\b)",
            active_text,
            flags=re.I,
        )
    )
    if not has_named_cleanup_worker:
        first_ln = db_retention_mentions[0][0]
        findings.append(
            Finding(
                severity="WARN",
                rule="retention_without_owning_worker",
                location=f"L{first_ln}",
                message=(
                    f"Found {len(db_retention_mentions)} DB retention/cleanup policy commitment(s) in storage inventory, "
                    "but no named cleanup worker, CronJob, or partition-drop mechanism is defined in the architecture."
                ),
            )
        )

    return findings


def check_hygiene(sections: list[Section], spec_path: Path, check_diagrams: bool) -> list[Finding]:
    findings: list[Finding] = []
    placeholder_re = re.compile(r"\b(TODO|TBD|FIXME|XXX)\b")
    img_re = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")

    for sec in sections:
        for ln, line in sec.body_lines:
            pm = placeholder_re.search(line)
            if pm:
                findings.append(
                    Finding(
                        severity="WARN",
                        rule="leftover_placeholder",
                        location=f"L{ln} ({sec.title})",
                        message=f"Found unresolved placeholder `{pm.group(1)}` in specification.",
                    )
                )
            if check_diagrams:
                for im in img_re.finditer(line):
                    rel = im.group(1).strip()
                    if rel.startswith(("http://", "https://", "data:")):
                        continue
                    target = (spec_path.parent / rel).resolve()
                    if not target.is_file():
                        findings.append(
                            Finding(
                                severity="ERROR",
                                rule="missing_diagram_file",
                                location=f"L{ln} ({sec.title})",
                                message=f"Referenced diagram/image `{rel}` does not exist at `{target}`.",
                            )
                        )
    return findings


def clean_for_readability(text: str) -> str:
    """Normalize prose/cell text for fair human-reading length measurement."""
    # Replace markdown links [label](url) with label only
    s = re.sub(r"!?\[([^\]]*)\]\([^)]+\)", r"\1", text)
    # Remove HTML line breaks / formatting tags
    s = re.sub(r"</?br\s*/?>", " ", s, flags=re.I)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def is_cjk_heavy(text: str) -> bool:
    return len(re.findall(r"[\u4e00-\u9fff]", text)) >= 15


def check_readability(sections: list[Section], md_tables: list[MdTable]) -> list[Finding]:
    """Check progressive-disclosure readability: overlong prose, overlong cells, defensive tone."""
    findings: list[Finding] = []
    # 1. Overlong prose paragraphs / bullets & defensive exclamation marks
    for sec in sections:
        for ln, raw_line in sec.body_lines:
            stripped = raw_line.strip()
            if (
                not stripped
                or stripped.startswith("|")
                or stripped.startswith("![")
                or stripped.startswith("---")
                or re.match(r"^\|?\s*:?-{2,}:?", stripped)
            ):
                continue

            cleaned = clean_for_readability(stripped)
            limit = 260 if is_cjk_heavy(cleaned) else 520
            if len(cleaned) > limit:
                findings.append(
                    Finding(
                        severity="WARN",
                        rule="overlong_prose_block",
                        location=f"L{ln} ({sec.title})",
                        message=(
                            f"Single prose/bullet block is {len(cleaned)} chars (recommended <= {limit}); "
                            "split happy path from edge-case mechanics or break into short sub-bullets."
                        ),
                    )
                )

            # Check for defensive exclamation marks outside inline code and images
            no_code = re.sub(r"`[^`]*`", "", stripped)
            no_img = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", no_code)
            no_ops = re.sub(r"!=|!\s*important", "", no_img, flags=re.I)
            if "！" in no_ops or re.search(r"!(?=\s|$|[)\"'\u3000-\u303f\uff00-\uffef])", no_ops):
                findings.append(
                    Finding(
                        severity="WARN",
                        rule="defensive_exclamation",
                        location=f"L{ln} ({sec.title})",
                        message="Found exclamation mark (`!`/`！`) in technical prose; rewrite in calm, matter-of-fact engineering tone.",
                    )
                )

    # 2. Overlong Markdown table cells & defensive exclamation marks inside cells
    for tbl in md_tables:
        for r_ln, cells in tbl.rows:
            for c_idx, raw_cell in enumerate(cells):
                cleaned = clean_for_readability(raw_cell)
                limit = 180 if is_cjk_heavy(cleaned) else 320
                col_hdr = tbl.headers[c_idx] if c_idx < len(tbl.headers) else f"col#{c_idx + 1}"
                if len(cleaned) > limit:
                    findings.append(
                        Finding(
                            severity="WARN",
                            rule="overlong_table_cell",
                            location=f"L{r_ln} ({tbl.section_title} -> {col_hdr})",
                            message=(
                                f"Table cell is {len(cleaned)} chars (recommended <= {limit}); "
                                "summarize the decision in the table and move multi-step details to a sub-section."
                            ),
                        )
                    )
                no_code = re.sub(r"`[^`]*`", "", raw_cell)
                no_ops = re.sub(r"!=|!\s*important", "", no_code, flags=re.I)
                if "！" in no_ops or re.search(r"!(?=\s|$|[)\"'\u3000-\u303f\uff00-\uffef])", no_ops):
                    findings.append(
                        Finding(
                            severity="WARN",
                            rule="defensive_exclamation",
                            location=f"L{r_ln} ({tbl.section_title} -> {col_hdr})",
                            message="Found exclamation mark (`!`/`！`) in table cell; rewrite in calm engineering tone.",
                        )
                    )

    return findings


def lint_spec(spec_path: Path, check_diagrams: bool = False) -> list[Finding]:
    text = spec_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    sections, code_blocks, findings = parse_markdown_structure(lines)
    md_tables = extract_md_tables(sections)
    ddl = parse_sql_ddl(code_blocks)

    findings.extend(check_ddl_vs_md_tables(md_tables, ddl))
    findings.extend(check_enums(md_tables, ddl))
    findings.extend(check_error_codes(md_tables, sections))
    findings.extend(check_sql_sargability(code_blocks))
    findings.extend(check_retention_ownership(md_tables, sections))
    findings.extend(check_hygiene(sections, spec_path, check_diagrams=check_diagrams))
    findings.extend(check_readability(sections, md_tables))
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic static linter for tech-design-html spec.md.")
    parser.add_argument("spec", help="Path to spec.md to lint.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output instead of human-readable report.")
    parser.add_argument("--check-diagrams", action="store_true", help="Also verify local referenced diagram files exist.")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if any ERROR finding is detected.")
    args = parser.parse_args()

    spec_path = Path(args.spec).expanduser().resolve()
    if not spec_path.is_file():
        err = {"status": "error", "reason": f"Spec file not found: {spec_path}"}
        print(json.dumps(err, ensure_ascii=False, indent=2) if args.json else err["reason"], file=sys.stderr)
        return 2

    findings = lint_spec(spec_path, check_diagrams=args.check_diagrams)
    errors = [f for f in findings if f.severity == "ERROR"]
    warns = [f for f in findings if f.severity == "WARN"]

    if args.json:
        payload = {
            "spec": str(spec_path),
            "status": "fail" if errors else ("warn" if warns else "pass"),
            "error_count": len(errors),
            "warn_count": len(warns),
            "findings": [asdict(f) for f in findings],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"Spec Lint Report: {spec_path.name} (ERROR: {len(errors)}, WARN: {len(warns)})")
        if not findings:
            print("  PASS — zero deterministic inconsistencies detected.")
        for f in findings:
            print(f"  [{f.severity}] ({f.rule}) {f.location}: {f.message}")

    if args.strict and errors:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
