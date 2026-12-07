---
name: tech-presearch
description: >-
  Conduct primary-source-verified technical pre-research and technology
  selection (comparing open-source libraries, frameworks, architectures,
  feasibility, licensing, and real-world pitfalls). Enforces date/version
  anchoring, tiered source routing (official docs, GitHub releases/source/issues),
  a verifiable Claim Ledger, devil's-advocate risk analysis, and deterministic
  anti-hallucination linting. Use when the user asks to research, evaluate,
  compare, or pre-study technical solutions or libraries. Do NOT use for quick
  single-API syntax questions or general non-technical Q&A.
disable-model-invocation: true
---

# Tech Presearch — Primary-Source-Verified Technical Research & Selection

Produce evidence-backed technical pre-research and architecture/library selection reports where **every critical claim is anchored to a dated primary source or explicitly marked `[UNVERIFIED]`**.

**Language Rule**: Always write interview questions, the research charter, the report, and the final reply in the **user's language** (Chinese if the user writes in Chinese, English if the user writes in English).

Use the host agent's native question, web search, web fetch, subagent, and MCP tools. If a question tool is unavailable, ask in chat.

---

## Core Anti-Hallucination Iron Rules (Non-Negotiable)

1. **Zero Parametric Guessing on Volatile Facts**: Never cite version numbers, release dates, benchmarks, API signatures, pricing, rate limits, licenses, or maintenance status from training memory. Verify live or mark `[UNVERIFIED]`.
2. **Primary-Source-First Routing (T1 > T2 > T3)**: Follow the source tier definitions and tool routing ladder in [source-routing-and-rubric.md](./references/source-routing-and-rubric.md). Secondary blogs/listicles (`T3`) may generate hypotheses but **never** stand alone as proof for any matrix cell or `VERIFIED` claim.
3. **Date & Version Anchor**: Record the exact verification date (`YYYY-MM-DD`), latest stable release tag/date, recent maintenance pulse, and license for every candidate.
4. **Claim Ledger & Explicit Uncertainty**: Every decisive claim must appear in the `Claim Ledger` with a status (`VERIFIED`, `CONFLICTING`, or `UNVERIFIED`) and citation IDs (`[S1]`, `[S2]`, ...). If two sources disagree, record both and mark `CONFLICTING`—never silently average or pick one.
5. **No Fence-Sitting**: End with a clear recommendation mapped to the stated constraints, explicit rejection reasons for non-chosen options, devil's-advocate pitfalls, and concrete revisit triggers.

---

## Depth Tiers

Select the lightest tier that fits the request (upgrade only if the user asks or major ambiguity surfaces):

| Tier                       | When to Use                                                                   | Scope Gate                                                                      | Retrieval Strategy                                                                | Deliverable                                                                                                      |
| -------------------------- | ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| **`quick`**                | 1–2 known candidates, narrow feasibility or version/pitfall check             | Skip charter pause unless constraints are ambiguous                             | Direct `probe_repo.py` + official docs/issues lookup                              | Concise report (`research.md` or inline) + `lint_research.py`                                                    |
| **`standard`** _(default)_ | 2–5 candidates, library/framework/architecture selection                      | One-screen restatement & Charter sign-off (+ 1–2 questions only if needed)      | Parallel candidate & pitfall investigation across T1/T2 sources                   | Full `research.md` following [report-template.md](./references/report-template.md) + `lint_research.py --strict` |
| **`deep`**                 | High-stakes architectural bet, unclear candidate landscape, or > 4 candidates | Full constraint alignment + restatement & Charter sign-off                      | Broad landscape scan -> parallel deep-dive subagents -> adversarial pitfall audit | Full `research.md` + optional minimal PoC/Spike verification + `lint_research.py --strict`                       |

---

## Stage 1: Context Inspection, Alignment & Research Charter

1. **Inspect local context first (silent)**: If an active workspace exists, read manifests (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `pom.xml`, `Dockerfile`, lockfiles) and directly referenced files to observe the real language, runtime versions, existing dependencies, and deployment style. Never ask the user for facts observable in the repo.
2. **Clarify only unresolved decision constraints**: For `standard` or `deep` mode, if crisp discrete constraints that could flip the recommendation are missing (target runtime/language, license restriction, self-hosted vs managed/budget, scale/latency ceiling, or must-have feature), ask **one question at a time** (at most 2–3 questions, recommended option first).
3. **Restate in your own words & freeze the Research Charter (default gate for `standard` and `deep`)**: Before launching retrieval or subagents, present a concise one-screen Charter in plain language—never parrot the prompt verbatim and never pre-judge candidates before checking primary sources:
   - **Decision Problem & Success Criteria** (what real choice is being made, plus **Depth Tier**)
   - **Boundaries, Dealbreakers & Non-Goals** (hard constraints and what is explicitly out of scope)
   - **Exposed Assumptions** (1–3 implicit premises that would flip the pick if wrong)
   - **Candidate Set & Evaluation Axes** (initial candidates + whether landscape discovery may add dark horses; 4–6 weighted criteria tied to constraints)
   Wait for a quick confirmation or correction in chat before entering Stage 2. Skip pausing **only** for `quick` mode (unless constraints are ambiguous), when the user explicitly asks to proceed without confirmation, or in a non-interactive single-turn run; when skipped, record the restated decision problem and assumptions in the `research.md` metadata header.

---

## Stage 2: Primary-Source Retrieval & Triangulation

Follow the full tool-routing ladder in [source-routing-and-rubric.md](./references/source-routing-and-rubric.md). Apply tools in priority order based on what is available in the host:

1. **Deterministic GitHub Ground Truth (always run for open-source candidates)**:
   Replace `<skill-directory>` with the absolute directory containing this `SKILL.md` (`${CLAUDE_SKILL_DIR}` in Claude Code):
   ```bash
   python3 "<skill-directory>/scripts/probe_repo.py" owner/repo1 owner/repo2 --issues 5 --format markdown
   ```
   This uses `gh` CLI when authenticated and falls back to the public GitHub REST API (zero pip dependencies) to fetch verified release tags, release dates, licenses, maintenance pulse, and recent open issues.
2. **Version-Exact Official Docs & Source Architecture**:
   - **API / Version Docs (`T1`)**: Prefer `Context7` (`resolve-library-id` / `get-library-docs` or `ctx7` CLI) or official docs via WebFetch/WebSearch. Never rely on search snippets alone—open and read the primary page.
   - **Architecture & Implementation (`T1`)**: Prefer `DeepWiki MCP` (`read_wiki_structure`, `ask_wiki_question`), `gh api`, or direct repo inspection to verify whether a claimed capability actually exists in code.
   - **Real Production Usage (`T2`)**: Prefer `Vercel Grep MCP` (`mcp.grep.app`) or GitHub code search to verify real-world patterns and undocumented edge cases.
3. **Real-World Pitfalls & Breaking Changes (`T1`/`T2`)**:
   - Check GitHub Releases/CHANGELOG for recent breaking changes, `gh search issues` (or web search scoped to `github.com/<owner>/<repo>/issues`) for recurring bugs/limitations, and recent developer discussions (HN, Reddit, official RFCs/postmortems) to filter out SEO fluff.
4. **Parallel Fan-Out (`standard` / `deep`)**:
   - When the host supports subagents and there are >= 3 candidates, dispatch parallel read-only subagents: one per candidate (or pair) for T1 docs/repo facts, plus one dedicated **Pitfalls & Counter-Evidence** investigator actively searching for reasons _not_ to adopt each candidate.
   - Require every subagent to return structured evidence with exact URLs, dates, and version tags—never unsourced prose.

---

## Stage 3: Synthesis & Report Authoring

Author the report (save to a user-specified path, `<workspace>/docs/research/<slug>.md`, or a scratch file when no workspace is active) following [report-template.md](./references/report-template.md):

1. **Metadata Header**: Decision Question, Verification Date (`YYYY-MM-DD`), Depth Tier, Scope/Constraints.
2. **Executive Recommendation (TL;DR)**: Clear pick, why it wins under the stated constraints, why each runner-up was rejected, and concrete **Revisit Triggers**.
3. **Candidate Landscape & Version Pulse Table**: Latest release tag & date, license, maintenance pulse (last push / activity), and primary repo/docs link (`[S<n>]`).
4. **Weighted Comparison Matrix**: Every cell backed by `[S<n>]` (with at least one `T1` source per candidate row) or explicitly marked `[UNVERIFIED]`.
5. **Deep-Dive & Devil's Advocate Pitfalls**: Dedicated **"Failure Modes & Pitfalls"** subsection for the recommended option and key runner-ups—covering real GitHub issues, migration/operational traps, lock-in, and scaling ceilings.
6. **Claim Ledger**: Table of all decisive factual claims with `Claim ID`, `Claim`, `Status` (`VERIFIED` / `CONFLICTING` / `UNVERIFIED`), `Evidence` (`[S<n>]`), and `Verification Note`.
7. **Sources & Evidence Registry**: Numbered `[S1]`, `[S2]`, ... table with `Tier` (`T1`/`T2`/`T3`), `Type`, `Date/Version`, and exact verifiable locator (URL, `github:owner/repo`, or local file path).
8. **Optional Minimal Verification Spike** _(only when requested or in `deep` mode when a critical claim cannot be resolved by docs/source alone)_: Run a minimal local reproduction/PoC and record exact command, version, and observed result as a `T1` source.

---

## Stage 4: Deterministic Anti-Hallucination Lint Gate (Mandatory)

Before presenting the final report to the user, run the bundled zero-dependency validator [lint_research.py](./scripts/lint_research.py):

```bash
python3 "<skill-directory>/scripts/lint_research.py" <absolute-path-to-research.md> --strict
```

The linter mechanically blocks delivery on:

- Missing/placeholder metadata (`YYYY-MM-DD` date, depth tier, decision question)
- Dangling `[S<n>]` citations or unreferenced orphan registry entries
- Invalid or missing source tiers (`T1`/`T2`/`T3`) or unverifiable source locators
- `VERIFIED` claims missing citations, zero `T1` primary sources, or `T3` secondary blogs outnumbering `T1` sources (`T1 / (T1 + T3) < 50%`)
- Candidate comparison rows backed only by `T3` secondary sources without `T1` verification or `[UNVERIFIED]`
- Missing mandatory sections (`Executive Recommendation`, `Comparison Matrix`, `Failure Modes & Pitfalls`, `Claim Ledger`, `Sources & Evidence Registry`) or leaked `TODO`/`TBD` placeholders

Fix every `ERROR` (and resolve or consciously document every `WARN`), re-run `lint_research.py --strict` until `ERROR: 0`, and include the verification summary plus clickable links to the report in the final reply.
