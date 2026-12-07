#!/usr/bin/env python3
"""Zero-dependency GitHub ground-truth prober for tech-presearch.

Fetches verified repository metadata (latest release/tag, release date, license,
stars, open issues, last push date, maintenance pulse, and optional top open
issues) using `gh` CLI when authenticated, falling back seamlessly to the
public GitHub REST API via Python stdlib.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

USER_AGENT = "tech-presearch-probe/1.0"
REPO_RE = re.compile(
    r"^(?:https?://github\.com/)?([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?$"
)


def normalize_repo(raw: str) -> str:
    m = REPO_RE.match(raw.strip())
    if not m:
        raise ValueError(f"Invalid GitHub repo specifier: {raw!r} (expected owner/repo or GitHub URL)")
    return m.group(1)


def gh_available() -> bool:
    if not shutil.which("gh"):
        return False
    try:
        proc = subprocess.run(
            ["gh", "auth", "status"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )
        return proc.returncode == 0
    except Exception:
        return False


def _curl_get(url: str, headers: dict[str, str], timeout: int) -> tuple[int, Any]:
    if not shutil.which("curl"):
        return 0, {"message": "curl not available for TLS fallback"}
    cmd = ["curl", "-sS", "--max-time", str(timeout), "-w", "\n%{http_code}"]
    for k, v in headers.items():
        cmd.extend(["-H", f"{k}: {v}"])
    cmd.append(url)
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return 0, {"message": f"curl failed ({proc.returncode}): {proc.stderr.strip()}"}
    body, _, code_str = proc.stdout.rpartition("\n")
    try:
        code = int(code_str.strip())
    except ValueError:
        return 0, {"message": f"Unexpected curl status: {code_str!r}"}
    try:
        parsed = json.loads(body) if body.strip() else {}
    except Exception:
        parsed = {"message": body.strip()}
    return code, parsed


def github_get(path: str, use_gh: bool, timeout: int = 15) -> tuple[int, Any]:
    if use_gh:
        proc = subprocess.run(
            ["gh", "api", "-H", "Accept: application/vnd.github+json", path],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode == 0:
            return 200, json.loads(proc.stdout)
        # Inspect stderr for 404 vs auth/rate limit
        err_text = (proc.stderr or proc.stdout).strip()
        if "404" in err_text or "Not Found" in err_text:
            return 404, {"message": err_text}
        # Fall back to direct HTTP if gh failed unexpectedly

    url = f"https://api.github.com/{path.lstrip('/')}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body)
        except Exception:
            parsed = {"message": body or str(e)}
        return e.code, parsed
    except urllib.error.URLError as e:
        # On macOS python.org installs without certifi or proxy TLS quirks, fall back to system curl (uses Keychain TLS verification)
        if "SSL" in str(e.reason) or "CERTIFICATE" in str(e.reason):
            return _curl_get(url, headers, timeout)
        return 0, {"message": f"Network error: {e.reason}"}


def parse_iso_date(iso_str: str | None) -> str | None:
    if not iso_str:
        return None
    return iso_str[:10]


def days_since(iso_str: str | None, today: dt.date) -> int | None:
    if not iso_str:
        return None
    try:
        d = dt.date.fromisoformat(iso_str[:10])
        return (today - d).days
    except ValueError:
        return None


def classify_pulse(archived: bool, days: int | None) -> str:
    if archived:
        return "ARCHIVED"
    if days is None:
        return "UNKNOWN"
    if days <= 30:
        return "ACTIVE (<=30d)"
    if days <= 90:
        return "MAINTAINED (<=90d)"
    if days <= 365:
        return "SLOW (91-365d)"
    return "STALE (>365d)"


def probe_single_repo(repo: str, issues_limit: int, issue_sort: str, use_gh: bool, today: dt.date) -> dict[str, Any]:
    result: dict[str, Any] = {
        "repo": repo,
        "probed_at": today.isoformat(),
        "transport": "gh-cli" if use_gh else "github-rest",
        "ok": False,
    }

    status, data = github_get(f"repos/{repo}", use_gh)
    if status != 200 or not isinstance(data, dict):
        result["error"] = f"HTTP {status}: {data.get('message', 'Unknown error') if isinstance(data, dict) else data}"
        return result

    license_info = data.get("license") or {}
    license_spdx = license_info.get("spdx_id") if isinstance(license_info, dict) else None
    pushed_at = data.get("pushed_at")
    push_age = days_since(pushed_at, today)
    archived = bool(data.get("archived", False))

    # Fetch latest release, falling back to latest tag
    latest_release: dict[str, Any] = {
        "source": "none",
        "tag": None,
        "published_date": None,
        "url": None,
    }
    rel_status, rel_data = github_get(f"repos/{repo}/releases/latest", use_gh)
    if rel_status == 200 and isinstance(rel_data, dict):
        latest_release = {
            "source": "release",
            "tag": rel_data.get("tag_name"),
            "published_date": parse_iso_date(rel_data.get("published_at") or rel_data.get("created_at")),
            "url": rel_data.get("html_url"),
        }
    else:
        tag_status, tag_data = github_get(f"repos/{repo}/tags?per_page=1", use_gh)
        if tag_status == 200 and isinstance(tag_data, list) and tag_data:
            tag_name = tag_data[0].get("name")
            commit_sha = (tag_data[0].get("commit") or {}).get("sha")
            tag_date = None
            if commit_sha:
                c_status, c_data = github_get(f"repos/{repo}/commits/{commit_sha}", use_gh)
                if c_status == 200 and isinstance(c_data, dict):
                    commit_obj = (c_data.get("commit") or {})
                    tag_date = parse_iso_date(
                        (commit_obj.get("committer") or {}).get("date")
                        or (commit_obj.get("author") or {}).get("date")
                    )
            latest_release = {
                "source": "tag",
                "tag": tag_name,
                "published_date": tag_date,
                "url": f"https://github.com/{data['full_name']}/releases/tag/{urllib.parse.quote(str(tag_name))}",
            }

    issues_out: list[dict[str, Any]] = []
    if issues_limit > 0:
        # Fetch extra items because GitHub /issues includes PRs
        per_page = min(100, max(issues_limit * 3, 15))
        q = urllib.parse.urlencode(
            {"state": "open", "sort": issue_sort, "direction": "desc", "per_page": per_page}
        )
        i_status, i_data = github_get(f"repos/{repo}/issues?{q}", use_gh)
        if i_status == 200 and isinstance(i_data, list):
            for item in i_data:
                if "pull_request" in item:
                    continue
                issues_out.append(
                    {
                        "number": item.get("number"),
                        "title": item.get("title"),
                        "comments": item.get("comments", 0),
                        "created_date": parse_iso_date(item.get("created_at")),
                        "updated_date": parse_iso_date(item.get("updated_at")),
                        "labels": [lbl.get("name") for lbl in item.get("labels", []) if isinstance(lbl, dict)],
                        "url": item.get("html_url"),
                    }
                )
                if len(issues_out) >= issues_limit:
                    break

    full_name = data.get("full_name", repo)
    result.update(
        {
            "ok": True,
            "full_name": full_name,
            "html_url": data.get("html_url", f"https://github.com/{full_name}"),
            "homepage": data.get("homepage") or None,
            "description": data.get("description") or "",
            "language": data.get("language"),
            "default_branch": data.get("default_branch"),
            "archived": archived,
            "license": license_spdx or "NONE",
            "stars": data.get("stargazers_count", 0),
            "forks": data.get("forks_count", 0),
            "open_issues_and_prs": data.get("open_issues_count", 0),
            "pushed_date": parse_iso_date(pushed_at),
            "days_since_push": push_age,
            "maintenance_pulse": classify_pulse(archived, push_age),
            "latest_release": latest_release,
            "deepwiki_url": f"https://deepwiki.com/{full_name}",
            "top_open_issues": issues_out,
        }
    )
    return result


def render_markdown(results: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    lines.append("## GitHub Ground-Truth Probe")
    lines.append("")
    lines.append("| Repo | Latest Release (Date) | License | Stars | Open Issues+PRs | Last Push | Pulse |")
    lines.append("| --- | --- | --- | ---: | ---: | --- | --- |")
    for r in results:
        if not r.get("ok"):
            lines.append(f"| `{r['repo']}` | ERROR | — | — | — | — | {r.get('error', 'Failed')} |")
            continue
        rel = r["latest_release"]
        if rel["tag"]:
            rel_str = f"`{rel['tag']}` ({rel['published_date'] or 'unknown'}, {rel['source']})"
        else:
            rel_str = "None (no release/tag)"
        lines.append(
            f"| [{r['full_name']}]({r['html_url']}) | {rel_str} | {r['license']} | "
            f"{r['stars']:,} | {r['open_issues_and_prs']:,} | {r['pushed_date'] or 'unknown'} | {r['maintenance_pulse']} |"
        )

    for r in results:
        if not r.get("ok"):
            continue
        issues = r.get("top_open_issues") or []
        if issues:
            lines.append("")
            lines.append(f"### Top Open Issues — `{r['full_name']}`")
            for issue in issues:
                lbls = f" [{', '.join(issue['labels'])}]" if issue["labels"] else ""
                lines.append(
                    f"- [#{issue['number']}]({issue['url']}) {issue['title']}{lbls} "
                    f"(comments: {issue['comments']}, updated: {issue['updated_date']})"
                )

    lines.append("")
    lines.append("### Ready-to-Cite Primary Sources (T1)")
    for idx, r in enumerate(results, start=1):
        if not r.get("ok"):
            continue
        rel = r["latest_release"]
        ver = rel["tag"] or f"default:{r['default_branch']}"
        lines.append(
            f"- `[S{idx}]` | T1 | GitHub Repo / Releases | `{ver}` (probed {r['probed_at']}) | {r['html_url']}"
        )
        if r.get("homepage"):
            lines.append(f"  - Official Homepage: {r['homepage']}")
        lines.append(f"  - DeepWiki Index: {r['deepwiki_url']}")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch verified GitHub repo metadata, release tags, licenses, and open issues."
    )
    parser.add_argument("repos", nargs="+", help="One or more GitHub repos (owner/repo or full URL)")
    parser.add_argument("--issues", type=int, default=0, help="Number of top open issues to fetch per repo (default: 0)")
    parser.add_argument(
        "--issue-sort",
        choices=["comments", "updated", "created"],
        default="comments",
        help="Sort order for open issues (default: comments)",
    )
    parser.add_argument("--format", choices=["json", "markdown"], default="json", help="Output format (default: json)")
    parser.add_argument("--no-gh", action="store_true", help="Skip gh CLI and use direct GitHub REST API")
    args = parser.parse_args(argv)

    use_gh = (not args.no_gh) and gh_available()
    today = dt.date.today()

    results: list[dict[str, Any]] = []
    any_error = False
    for raw in args.repos:
        try:
            repo = normalize_repo(raw)
        except ValueError as e:
            results.append({"repo": raw, "probed_at": today.isoformat(), "ok": False, "error": str(e)})
            any_error = True
            continue
        res = probe_single_repo(repo, args.issues, args.issue_sort, use_gh, today)
        if not res.get("ok"):
            any_error = True
        results.append(res)

    if args.format == "markdown":
        print(render_markdown(results))
    else:
        print(json.dumps(results, indent=2, ensure_ascii=False))

    return 1 if any_error else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
