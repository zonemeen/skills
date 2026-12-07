---
name: dual-plan
description: >-
  Run a blind dual-brain architecture and implementation planning workflow
  combining the host agent and the local OpenAI Codex CLI (`codex exec`),
  followed by parallel adversarial cross-review and synthesis into a
  Master Plan with explicit trade-off decisions for user sign-off.
disable-model-invocation: true
---

# Dual Plan — Blind Dual-Brain Planning & Cross-Review (Antigravity + Codex)

Use this skill to design complex features, refactors, or architectures by having **Antigravity** and **OpenAI Codex CLI** independently produce plans without seeing each other's work, red-team each other's plans against the real codebase, and merge the strongest elements into a verified `MASTER_PLAN.md`.

When running in Claude Code, Claude takes the planning and review role labeled “Antigravity” below. Use Bash background tasks and normal permission handling for Codex, and ask clarification questions in chat. The named Antigravity tool parameters and Artifact UI are specific to that host.

**Hard Rule**: This skill is **planning-only**. Never modify repository source files during `/dual-plan`—wait for explicit user sign-off on the Master Plan before implementation begins.

---

## Stage 0: Align in Your Own Words & Freeze a Neutral Brief

1. **Lightweight factual scan (silent)**: Read only directly referenced files, entry points, or manifests needed to ground the problem in real repository facts. Stay strictly solution-agnostic—do **not** design or investigate a full architecture yet.
2. **Restate in your own words & wait for sign-off (default gate)**: Before writing `brief.md` or launching Stage 1, present a concise one-screen alignment check (in the user's language) with three parts:
   - **Goal & Success Criteria**: Restate what problem is being solved and what "done" looks like in plain language—never parrot the prompt verbatim and never propose an architecture or solution.
   - **Boundaries & Non-Goals**: State what must stay untouched, remain compatible, or stay out of scope.
   - **Exposed Assumptions**: Surface 1–3 implicit assumptions that would change the plan if wrong.
   Wait for a quick confirmation or correction in chat (use `ask_question` only for crisp discrete trade-offs). Skip pausing **only** if the user explicitly asks to proceed without confirmation or the run is non-interactive/single-turn; in that case, record the restated understanding and assumptions directly at the top of `brief.md`.
3. **Create a clean temp workspace** outside the Git repo (never pollute working tree):
   - Pick a short lowercase kebab-case `<slug>` (e.g., `auth-token-refresh`) and store all intermediate files in `/tmp/dual-plan/<slug>/`.
4. **Write `/tmp/dual-plan/<slug>/brief.md`** from the confirmed alignment, containing ONLY neutral, solution-agnostic context:
   - **Goal, Success Criteria & Working Assumptions**
   - **Hard Constraints & Non-goals**
   - **Workspace Root Path**
   - **Mandatory 5-Section Plan Schema** (both models must follow this exact structure so plans are directly comparable):
     1. `## 1. Assumptions & Non-goals`
     2. `## 2. Architecture, Data Flow & Exact File/Symbol Impact` (must cite verified real paths/symbols)
     3. `## 3. Key Trade-offs & Rejected Alternatives`
     4. `## 4. Failure Modes, Edge Cases & Risks` (concurrency, security, migration, rollback)
     5. `## 5. Step-by-Step Implementation & Verification Plan`
   - **Anti-Anchoring Rule**: Do **NOT** include Antigravity's own proposed design or hints in the alignment check or `brief.md`.

---

## Stage 1: Blind Parallel Plan Generation

Generate both plans **in parallel** so neither agent is anchored by the other and wall-clock time is minimized:

1. **Launch Codex first in the background** (`WaitMsBeforeAsync: 500`, `NotificationTimeoutSeconds: 300`; use a direct, prefix-matchable command with no `$VAR`, `$(...)`, or `&&`):
   ```bash
   codex exec -C <workspace_dir> --sandbox read-only --ephemeral -o /tmp/dual-plan/<slug>/plan-codex.md "Read /tmp/dual-plan/<slug>/brief.md and inspect this repository in read-only mode. Write your independent architecture and implementation plan following the exact 5-section schema in brief.md. Verify every file path and symbol against the codebase. Output only the complete Markdown plan."
   ```
   - Add `--skip-git-repo-check` if `<workspace_dir>` is not a Git repository; add `-m <model>` if the user requested a specific Codex model.
   - **Sandbox rule**: `codex` requires outbound network access and `~/.codex/` credentials. If the sandboxed run fails with network or permission errors, retry **only this `codex exec` command** with `BypassSandbox: true` keeping the exact same `toolSummary`.
2. **Simultaneously write Antigravity's blind plan**:
   - While Codex runs in the background, independently inspect the codebase and write Antigravity's own complete 5-section plan to `/tmp/dual-plan/<slug>/plan-agy.md`.
   - **Strict Blindness**: Do NOT read `plan-codex.md` until `plan-agy.md` is completely written.
3. **Wait reactively** (stop calling tools if Codex is still running; never poll in a loop) until Codex finishes and `/tmp/dual-plan/<slug>/plan-codex.md` is ready.

---

## Stage 2: Parallel Adversarial Cross-Review (Red-Teaming)

Once both `plan-agy.md` and `plan-codex.md` exist, run **adversarial red-team reviews in parallel** (explicitly discourage polite praise):

1. **Launch Codex to red-team `plan-agy.md`** in the background (`WaitMsBeforeAsync: 500`, `NotificationTimeoutSeconds: 240`):
   ```bash
   codex exec -C <workspace_dir> --sandbox read-only --ephemeral -o /tmp/dual-plan/<slug>/critique-by-codex.md "Act as a strict red-team software architect. Read /tmp/dual-plan/<slug>/brief.md, /tmp/dual-plan/<slug>/plan-agy.md, and /tmp/dual-plan/<slug>/plan-codex.md, and verify claims against the real repository. Output a concise Markdown critique of plan-agy.md with three sections: (1) Verified Factual Errors or Hallucinated Paths/Symbols, (2) Concrete Flaws (find at least 3 real issues: missed callers, edge cases, concurrency/security bugs, migration hazards, or over-engineering), and (3) Strengths Worth Adopting (1-2 parts where plan-agy.md is genuinely better than plan-codex.md)."
   ```
   *(Apply the same sandbox retry rule if needed.)*
2. **Simultaneously red-team `plan-codex.md` yourself**:
   - Read `/tmp/dual-plan/<slug>/plan-codex.md` and verify its cited files, symbols, call sites, and assumptions directly against the codebase.
   - Write `/tmp/dual-plan/<slug>/critique-by-agy.md` using the exact same three sections:
     1. Verified Factual Errors or Hallucinated Paths/Symbols
     2. Concrete Flaws (missed callers, edge cases, concurrency/security/performance hazards, over-engineering)
     3. Strengths Worth Adopting (1–2 areas where `plan-codex.md` beats `plan-agy.md`)
3. **Wait reactively** until `/tmp/dual-plan/<slug>/critique-by-codex.md` finishes.

---

## Stage 3: Synthesize `MASTER_PLAN.md` & Human Decision Gate

Read all 4 files (`plan-agy.md`, `plan-codex.md`, `critique-by-codex.md`, `critique-by-agy.md`), verify any disputed technical claim directly in the source code, and write `/tmp/dual-plan/<slug>/MASTER_PLAN.md` (if the user asks to persist it in the repo, copy to their requested path; for large plans you may also surface it as a user-facing Artifact with `RequestFeedback: true`).

Structure `MASTER_PLAN.md` with these sections:

1. **Executive Summary & Unified Architecture** — Clean, actionable final design with verified `file://` references.
2. **Best-of-Both Attribution & Caught Traps** — Short table showing:
   - What was adopted from **Antigravity** vs **Codex** (and why).
   - High-impact bugs, hallucinations, or missed callers caught during cross-review.
3. **Open Architectural Disagreements (Needs User Decision)** — **Never silently paper over genuine trade-offs.** If both approaches have valid opposing trade-offs (e.g., schema migration vs caching layer, strict refactor vs minimal patch), present Option A vs Option B clearly with pros, cons, and a recommendation.
4. **Phased Implementation & Verification Plan** — Ordered steps, exact verification commands, and optional execution split (e.g., UI/orchestration in Antigravity, isolated backend/algorithm tasks via `/codex-exec`, final gate via `/codex-review`).

### Final Hand-off to User

- Link to `/tmp/dual-plan/<slug>/MASTER_PLAN.md` (and note where the raw blind plans and critiques live in `/tmp/dual-plan/<slug>/` if the user wants to inspect them).
- If there are Open Architectural Disagreements, ask the user to decide (prefer `ask_question` when options are clean choices).
- Ask for explicit confirmation before starting implementation.
