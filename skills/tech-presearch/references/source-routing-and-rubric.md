# Source Routing, Credibility Tiers & Anti-Hallucination Rubric

This reference defines the exact source hierarchy, tool routing ladder, and verification rules enforced by `tech-presearch` and mechanically checked by `scripts/lint_research.py`.

---

## 1. Source Credibility Tiers (`T1` / `T2` / `T3`)

Every entry in the **Sources & Evidence Registry** MUST declare one tier:

| Tier | Definition | Allowed Evidence Types | Proof Power |
| --- | --- | --- | --- |
| **`T1` (Primary)** | Authoritative ground truth directly from the maintainer, specification, source code, or local execution | Official documentation / API spec / RFC / CHANGELOG / Release notes; GitHub repository metadata & source code (`probe_repo.py`, `gh`, `DeepWiki`, `git`); official GitHub Issues/PRs from maintainers; official pricing/license pages; local PoC / benchmark command output (`local:`) | **Can establish `VERIFIED` status** for technical claims, versions, licenses, APIs, and constraints |
| **`T2` (Corroborated Engineering)** | First-hand engineering experience or observable production code outside official docs | Production code usage via `mcp.grep.app` / GitHub code search; reproducible user bug reports & workarounds in GitHub Issues/Discussions; independent engineering postmortems with concrete metrics/repros; official maintainer comments on HN/Reddit | **Can establish pitfalls, adoption patterns, and production friction**; must pair with `T1` for API/version/limit claims |
| **`T3` (Secondary)** | Summarized, commentary, or marketing content without primary artifacts | General tech blogs, "Top 10" comparison listicles, vendor comparison landing pages (about competitors), aggregator summaries, unverified forum opinions | **Hypothesis generation ONLY** — NEVER sufficient alone to mark a claim `VERIFIED` or fill a decisive Comparison Matrix row |

### Primary-Source Floor Rules
- Every report must cite at least one `T1` primary source, and `T3` secondary sources must never outnumber `T1` sources (`T1 / (T1 + T3) >= 50%`, enforced by `lint_research.py`; citing additional `T2` GitHub issues or production code never penalizes the ratio).
- No candidate row in the **Weighted Comparison Matrix** may rely exclusively on `T3` sources; either cite `T1`/`T2` evidence or explicitly tag the unverified cell `[UNVERIFIED]`.
- Vendor comparison tables published by Candidate A about Candidate B are always **`T3`** for Candidate B's claims—verify Candidate B from Candidate B's own `T1` docs/source.

---

## 2. Tool Routing Ladder (Graceful Degradation)

Use the highest-fidelity tool available in the current host environment. Never fail just because an optional MCP is absent—degrade cleanly down the ladder:

| Research Need | Priority 1 (Zero-Key / Free Specialist) | Priority 2 (Built-in / CLI Fallback) | Priority 3 (Optional Paid MCP Enhancement) |
| --- | --- | --- | --- |
| **Repo health, latest version, license, open issues** | `python3 <skill-dir>/scripts/probe_repo.py` (`gh` CLI -> GitHub REST API) | `gh repo view`, `gh release list`, `gh issue list` | — |
| **Version-exact library/SDK docs** | `Context7` MCP or `ctx7` CLI | Host WebSearch scoped to official domain + full-page WebFetch | `Firecrawl` (for JS-heavy multi-page doc sites) |
| **Internal architecture & source verification** | `DeepWiki MCP` (`https://mcp.deepwiki.com/mcp`) | `gh api` / raw GitHub file fetch / shallow `git clone --depth 1` | — |
| **Real-world production usage patterns** | `Vercel Grep MCP` (`https://mcp.grep.app`) | `gh search code` | `Exa` semantic code/post search |
| **Recent pitfalls, migration pain, sentiment** | `gh search issues` + WebSearch (`site:github.com`, `site:news.ycombinator.com`, `site:reddit.com`) | Built-in WebSearch + full-page WebFetch | `Tavily` / `Exa` deep search; `last30days` if installed |
| **Local compatibility & runtime reality** | Read local manifests (`package.json`, `go.mod`, `pyproject.toml`, etc.) | Minimal isolated PoC/Spike script in `/tmp` | — |

### Anti-Snippet Rule
Never extract hard technical limits (concurrency caps, memory ceilings, licensing clauses, breaking changes) from a search-engine preview snippet alone. Open the underlying page/file/release note or run `probe_repo.py` to read the primary text.

---

## 3. Claim Ledger & Uncertainty Discipline

Every claim that could change the technical decision (performance/latency numbers, feature support, license compatibility, maintenance health, pricing/quotas, platform support, breaking changes) MUST be logged in `## Claim Ledger` with one of three statuses:

- **`VERIFIED`**: Backed by at least one `T1` source (or `T2` for community/pitfall claims where no official statement exists), with exact `[S<n>]` IDs and version/date scope noted.
- **`CONFLICTING`**: Two credible sources disagree (e.g., official docs claim support for X, but an open maintainer-confirmed GitHub issue shows X is broken in `v2.4`). Cite **both** `[S<n>]` entries and note the practical impact.
- **`UNVERIFIED`**: Not confirmable within the current research budget (paywalled, closed-source, undocumented, or unbenchmarked). State what experiment or spike would resolve it. **Never smooth over `[UNVERIFIED]` with confident prose.**

---

## 4. Mandatory Devil's Advocate Checklist

Before finalizing the recommendation, actively try to **falsify** the leading candidate across five angles:
1. **Maintenance & Bus Factor**: Last release age, open bug backlog, single-maintainer risk, or recent license change (e.g., MIT -> BSL/SSPL/AGPL).
2. **Hidden Operational Cost**: Sidecar/daemon requirements, memory footprint, cold-start latency, native binary/CGO build friction, or upgrade cadence.
3. **Ecosystem & Lock-In**: Proprietary formats, cloud-only features disguised as open source, or painful exit path.
4. **Known Production Failure Modes**: Top recent GitHub issues with high reactions (`+1`/comments), memory leaks, concurrency edge cases, or breaking-change history.
5. **Scale / Constraint Cliff**: The exact workload threshold (QPS, payload size, repo size, team size) at which the chosen option stops being optimal — translate directly into **Revisit Triggers**.

---

## 5. Subagent Return Contract (for `standard` / `deep` Fan-Out)

When delegating candidate research or pitfall hunting to parallel subagents, require each subagent to return:
1. **Verified Facts** (bullet list, each with exact `[URL / command]`, `Tier`, `Version`, and `Date`).
2. **Counter-Evidence & Top Pitfalls** (at least 2 concrete risks/issues with links, or explicit statement that none were found after searching `<queries>`).
3. **Unverified Gaps** (explicit list of evaluation axes that could not be verified from primary sources).
4. **No Final Decision** — the coordinator synthesizes the cross-candidate trade-off matrix after collecting all subagent evidence.
