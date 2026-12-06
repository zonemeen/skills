#!/usr/bin/env python3
"""Optional, non-blocking Codex CLI red-team audit runner for tech-design-html Stage 2.5.

Zero third-party dependencies (Python 3 standard library only).
- `--check`: fast local preflight (verifies host is not Codex, `codex` CLI is installed,
  and credentials appear present). Never makes network calls.
- Run mode (`--spec <path>`): assembles `references/redteam-prompt.md` + optional frozen
  constraints + `spec.md`, invokes `codex exec --sandbox read-only --ephemeral` via stdin
  (avoiding shell quoting issues and cross-directory read issues), writes logs to `/tmp`,
  and emits a compact JSON summary to stdout. Any failure degrades gracefully without
  blocking downstream diagramming or HTML compilation.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

CODEX_HOST_ENV_KEYS = (
    "CODEX_THREAD_ID",
    "CODEX_SESSION_ID",
    "CODEX_SANDBOX",
    "CODEX_CI",
)


def detect_codex_host(explicit_host: str = "") -> tuple[bool, str]:
    if explicit_host.strip().lower() == "codex":
        return True, "explicit --host codex"
    for key in CODEX_HOST_ENV_KEYS:
        if os.environ.get(key):
            return True, f"env {key} is set"
    return False, ""


def find_codex_credentials() -> tuple[bool, str]:
    if os.environ.get("OPENAI_API_KEY"):
        return True, "OPENAI_API_KEY"
    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    auth_file = codex_home / "auth.json"
    try:
        if auth_file.is_file() and auth_file.stat().st_size > 2:
            return True, str(auth_file)
    except OSError:
        pass
    return False, ""


def preflight(explicit_host: str = "") -> dict:
    is_codex, host_reason = detect_codex_host(explicit_host)
    if is_codex:
        return {
            "ready": False,
            "status": "skip_codex_host",
            "reason": f"Current host is already Codex ({host_reason}); skipping redundant nested red-team.",
        }

    codex_bin = shutil.which("codex")
    if not codex_bin:
        return {
            "ready": False,
            "status": "skip_not_installed",
            "reason": "`codex` CLI not found in PATH; skipping optional red-team gate.",
        }

    has_creds, cred_src = find_codex_credentials()
    if not has_creds:
        return {
            "ready": False,
            "status": "skip_not_logged_in",
            "codex_path": codex_bin,
            "reason": "No Codex auth file (~/.codex/auth.json) or OPENAI_API_KEY found; skipping optional red-team gate.",
        }

    return {
        "ready": True,
        "status": "ready",
        "codex_path": codex_bin,
        "credential_source": cred_src,
    }


def is_inside_git_repo(directory: Path) -> bool:
    cur = directory.resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / ".git").exists():
            return True
    return False


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", text.strip()).strip("-").lower()
    return (cleaned[:32] or "spec")


def build_prompt_payload(
    prompt_template: str,
    spec_path: Path,
    spec_text: str,
    constraints_text: str = "",
    workspace_dir: Path | None = None,
) -> str:
    parts = [prompt_template.strip(), ""]

    parts.append("## Runtime Context")
    parts.append(f"- Specification file path: `{spec_path}`")
    if workspace_dir:
        parts.append(
            f"- Active workspace repository root: `{workspace_dir}` "
            "(read-only inspection enabled; verify cited file paths, symbols, and conventions against the real repo)."
        )
    else:
        parts.append(
            "- Active workspace repository: none (0-to-1 greenfield specification; do not invent local repository paths)."
        )
    parts.append("")

    if constraints_text.strip():
        parts.append("## Frozen Constraints & Scope Baseline (Binding)")
        parts.append(constraints_text.strip())
        parts.append("")

    parts.append("## Specification to Audit (`spec.md`)")
    parts.append("<<<SPEC_MD_BEGIN>>>")
    parts.append(spec_text.rstrip())
    parts.append("<<<SPEC_MD_END>>>")
    parts.append("")
    return "\n".join(parts)


def classify_failure(log_text: str) -> tuple[str, str]:
    lower = log_text.lower()
    if any(
        tok in lower
        for tok in (
            "operation not permitted",
            "eperm",
            "could not resolve",
            "dns",
            "failed to connect",
            "connection refused",
            "network",
            "sandbox",
            "auth.json",
        )
    ):
        return (
            "degraded_sandbox_or_network",
            "Codex CLI hit a network, sandbox, or ~/.codex/ permission error. "
            "Host may retry once with outbound network/sandbox bypass if supported, or degrade gracefully.",
        )
    if any(tok in lower for tok in ("unauthorized", "401", "login", "expired token", "invalid api key")):
        return (
            "degraded_auth_error",
            "Codex authentication failed; degrading gracefully to built-in host self-check.",
        )
    return (
        "degraded_error",
        "Codex CLI exited non-zero; degrading gracefully to built-in host self-check.",
    )


def summarize_report(report_text: str) -> dict:
    p0 = len(re.findall(r"\[P0\]", report_text))
    p1 = len(re.findall(r"\[P1\]", report_text))
    no_defects = "NO_BLOCKING_DEFECTS" in report_text
    has_findings_section = bool(re.search(r"^##\s+Findings", report_text, re.M))
    finding_ids = re.findall(r"###\s+\[(RT-\d+)\]", report_text)
    return {
        "no_blocking_defects": no_defects,
        "has_expected_structure": no_defects or has_findings_section or bool(finding_ids),
        "finding_count": len(finding_ids),
        "p0_count": p0,
        "p1_count": p1,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Optional non-blocking Codex CLI red-team audit runner for tech-design-html."
    )
    parser.add_argument("--check", action="store_true", help="Run fast local preflight check and exit.")
    parser.add_argument("--spec", help="Absolute path to spec.md to audit.")
    parser.add_argument("--output", help="Path to write Codex red-team report Markdown.")
    parser.add_argument("--constraints", help="Optional path to a file with frozen blueprint/constraints.")
    parser.add_argument("--constraints-text", default="", help="Optional inline frozen constraints summary.")
    parser.add_argument("--workspace", help="Optional active repository root for read-only verification.")
    parser.add_argument("--model", default="", help="Optional Codex model override (-m).")
    parser.add_argument("--timeout", type=int, default=300, help="Hard timeout in seconds (default: 300).")
    parser.add_argument("--slug", default="", help="Short run slug for temp log/output naming.")
    parser.add_argument("--host", default="", help="Optional explicit host name (e.g., codex, claude, antigravity).")
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs and print planned command without running Codex.")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on degraded/error states instead of graceful exit 0.")
    args = parser.parse_args()

    pf = preflight(args.host)
    if args.check:
        print(json.dumps(pf, ensure_ascii=False, indent=2))
        return 0

    if not args.spec:
        parser.error("--spec is required unless --check is set.")

    spec_path = Path(args.spec).expanduser().resolve()
    if not spec_path.is_file():
        res = {"status": "error_missing_spec", "reason": f"Spec file not found: {spec_path}"}
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1

    if not pf["ready"]:
        print(json.dumps(pf, ensure_ascii=False, indent=2))
        return 1 if args.strict else 0

    skill_root = Path(__file__).resolve().parent.parent
    prompt_file = skill_root / "references" / "redteam-prompt.md"
    if not prompt_file.is_file():
        res = {"status": "degraded_missing_prompt", "reason": f"Prompt template not found: {prompt_file}"}
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1 if args.strict else 0

    prompt_template = prompt_file.read_text(encoding="utf-8")
    spec_text = spec_path.read_text(encoding="utf-8")

    constraints_parts = []
    if args.constraints:
        cpath = Path(args.constraints).expanduser().resolve()
        if cpath.is_file():
            constraints_parts.append(cpath.read_text(encoding="utf-8"))
    if args.constraints_text.strip():
        constraints_parts.append(args.constraints_text.strip())
    constraints_text = "\n\n".join(constraints_parts)

    workspace_dir: Path | None = None
    if args.workspace:
        cand = Path(args.workspace).expanduser().resolve()
        if cand.is_dir():
            workspace_dir = cand

    cwd = workspace_dir if workspace_dir else spec_path.parent
    slug = slugify(args.slug or spec_path.parent.name or spec_path.stem)
    out_path = Path(args.output).expanduser().resolve() if args.output else Path(f"/tmp/tech-design-redteam-{slug}.md")
    log_path = Path(f"/tmp/tech-design-redteam-{slug}.log")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    payload = build_prompt_payload(
        prompt_template=prompt_template,
        spec_path=spec_path,
        spec_text=spec_text,
        constraints_text=constraints_text,
        workspace_dir=workspace_dir,
    )

    cmd = [
        pf["codex_path"],
        "exec",
        "-C",
        str(cwd),
        "--sandbox",
        "read-only",
        "--ephemeral",
        "-o",
        str(out_path),
    ]
    if not is_inside_git_repo(cwd):
        cmd.append("--skip-git-repo-check")
    if args.model.strip():
        cmd.extend(["-m", args.model.strip()])
    cmd.append("-")

    if args.dry_run:
        res = {
            "status": "dry_run",
            "cmd": cmd,
            "cwd": str(cwd),
            "output_path": str(out_path),
            "log_path": str(log_path),
            "payload_chars": len(payload),
            "timeout_sec": args.timeout,
        }
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    # Remove stale output file before running so we never mistake old content for new output
    if out_path.exists():
        try:
            out_path.unlink()
        except OSError:
            pass

    start = time.monotonic()
    try:
        with open(log_path, "w", encoding="utf-8") as log_f:
            proc = subprocess.run(
                cmd,
                input=payload,
                text=True,
                stdout=log_f,
                stderr=subprocess.STDOUT,
                timeout=args.timeout,
                check=False,
            )
    except subprocess.TimeoutExpired:
        elapsed = round(time.monotonic() - start, 1)
        res = {
            "status": "degraded_timeout",
            "elapsed_sec": elapsed,
            "timeout_sec": args.timeout,
            "log_path": str(log_path),
            "reason": f"Codex red-team timed out after {args.timeout}s; degrading gracefully to host self-check.",
        }
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1 if args.strict else 0
    except OSError as exc:
        res = {
            "status": "degraded_exec_error",
            "reason": f"Failed to execute codex CLI: {exc}",
            "log_path": str(log_path),
        }
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1 if args.strict else 0

    elapsed = round(time.monotonic() - start, 1)
    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else ""
    log_tail = "\n".join(log_text.splitlines()[-12:])

    if proc.returncode != 0:
        status, reason = classify_failure(log_text)
        res = {
            "status": status,
            "returncode": proc.returncode,
            "elapsed_sec": elapsed,
            "log_path": str(log_path),
            "log_tail": log_tail,
            "reason": reason,
        }
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1 if args.strict else 0

    if not out_path.is_file() or not out_path.read_text(encoding="utf-8", errors="replace").strip():
        res = {
            "status": "degraded_empty_output",
            "elapsed_sec": elapsed,
            "output_path": str(out_path),
            "log_path": str(log_path),
            "log_tail": log_tail,
            "reason": "Codex exited 0 but produced an empty report; degrading gracefully.",
        }
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1 if args.strict else 0

    report_text = out_path.read_text(encoding="utf-8", errors="replace")
    stats = summarize_report(report_text)
    res = {
        "status": "ok",
        "elapsed_sec": elapsed,
        "output_path": str(out_path),
        "log_path": str(log_path),
        **stats,
    }
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
