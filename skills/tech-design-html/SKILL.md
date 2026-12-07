---
name: tech-design-html
description: >-
  Draft a 0-to-1 engineering technical design specification or review and upgrade
  an existing draft to a 90+ computer-systems architecture standard, then compile
  it into a polished, offline single-file interactive HTML document with inline
  vector SVG diagrams. Manual slash-command invocation only (/tech-design-html).
disable-model-invocation: true
---

# Tech Design HTML — 90+ Systems Design Specification & Single-File HTML Builder

Author or upgrade an engineering technical design specification to a **90+ computer-systems architecture standard** and compile it into a **zero-CDN, offline, single-file interactive HTML document with lossless inline vector SVG diagrams**.

**Language Rule**: Always author the interview questions, architecture blueprint, technical specification, diagram labels, and final reply in the **user's language** (e.g., Chinese if the user writes in Chinese, English if the user writes in English).

Use the host agent's question and image-viewing tools for `ask_question` and `read_file`. If a question tool is unavailable, ask in chat.

Supports two operating modes:
- **Mode A (0-to-1 Co-Design)**: From a rough idea, PRD, or codebase, run a high-leverage decision-tree interview, surface constraint tensions, and freeze a one-screen Architecture Blueprint before authoring the full specification, contracts, data models, capacity estimates, security controls, and runbooks.
- **Mode B (Review & Upgrade Existing Draft)**: Diagnose architectural and contract gaps at the depth requested. For a full upgrade, score the draft and refactor it into a clean 90+ baseline specification.

---

## Stage 1: Mode Detection, Alignment & Blueprint Freeze

### Mode A — 0-to-1 Design
Follow [zero-to-one-guide.md](./references/zero-to-one-guide.md) strictly:
1. **Explore context first**: Read any user-supplied PRD/docs. If an active workspace codebase exists, inspect its real tech stack, layout, API conventions, and storage patterns (never invent nonexistent symbols; never ask what is already observable).
2. **High-leverage decision-tree interview**: Use `ask_question` **one question at a time** (putting the `(Recommended)` option first), covering only unresolved dimensions: scope & ownership, 6–12 month scale & data lifecycle, **service implementation language & framework**, storage/protocol hard constraints, SSOT/sync-vs-async/consistency, and security/deployment boundaries (typically 3–5 questions). **Hard rule: if the implementation language/framework is unspecified and cannot be inferred from an active codebase, you MUST ask explicitly—never silently assume Go, Java, Python, or Node.js.**
3. **Constraint Tension Check & Blueprint Freeze Gate (mandatory)**: Before writing the full specification or drawing diagrams, run the Constraint Tension Check (Section 2.5 of `zero-to-one-guide.md`) and present a concise one-screen **Architecture Blueprint Confirmation** (including `Key Constraint Tensions & Mitigations`) for user sign-off. If the host is not Codex, run `python3 "<skill-directory>/scripts/codex_redteam.py" --check` once; when `"ready": true`, append a one-line notice to the blueprint stating that a read-only Codex red-team audit (plus automatic Round-2 regression check if structural fixes are applied) will run after `spec.md` is drafted (~1–3 min; the user may say "skip red-team" to opt out).

### Mode B — Review & Upgrade an Existing Draft
For a **brief diagnostic review**, use the [rubric](./references/spec-rubric-and-outline.md) internally. Give one short bullet per consequential finding, with up to three sentences covering the conflict, one recommended fix, and one check that would expose a violation. Match the check to the scope of the guarantee (e.g., check every request when the deadline applies to every request). Include scores only on request. For a review-only request, stop after the findings.

**Full review or upgrade**

1. **Score & diagnose first**: Grade the draft using the recalibrated 5-dimension 100-point rubric in [spec-rubric-and-outline.md](./references/spec-rubric-and-outline.md) (applying dual-perspective grading when organization hard constraints exist), summarizing score, strengths, and concrete flaws.
2. **Align upgrade scope**: When an upgrade is requested, use `ask_question` one question at a time to confirm any unstated upgrade boundaries (target audience, expected scale, fix depth, historical-baggage cleanup policy). Before writing the upgraded `spec.md`, run `codex_redteam.py --check` (on non-Codex hosts) and note that Stage 2.5 red-team review will run automatically unless the user opts out.

---

## Stage 2: Author the Complete 90+ Markdown Source (`spec.md`)

Follow the adaptable outline and **Four Universal Formal Proof Gates** in [spec-rubric-and-outline.md](./references/spec-rubric-and-outline.md), enforcing these quality gates:

1. **Clean Baseline**: Present only the current target state in the main body. Move milestone changelogs, deprecated IDs, and incremental migration scripts (when applicable) into appendices.
2. **One-Page Executive Summary (Chapter 0)**: Summarize system positioning, core constraints, scale baseline, key trade-offs, and evolution triggers so reviewers grasp the architecture in 30 seconds.
3. **Four Mandatory 90+ Pillars (tailored to system shape; never fabricate unused layers)**:
   - **Physical Deployment & Network Trust Boundary View**: Zone topology diagram + connectivity matrix + least-privilege access/RBAC + graceful-shutdown timing math.
   - **Architecture Decision Records (ADRs)**: Every major choice must include *Context -> Alternatives Comparison Table -> Chosen Option & Rationale -> Evolution Trigger*.
   - **Quantitative Capacity Planning, Micro-Execution Physics & SLO/SLA**: Throughput/QPS, compute/runtime-model/connection-pool budgets, 1-year and 3-year storage projections, P95/P99 latency targets, availability, and RPO/RTO.
   - **Security Mechanism Proof + Release/Rollback & Incident Runbook**: Every security control must satisfy the Three-Part Proof (state carrier, secret visibility & hop boundary, failure-path amplification bound); include backward-compatible migration/rollback plans and concrete failure SOPs.
4. **Zero-Shortcut Engineering Contracts & Formal Proof Gates**: Fully specify all external interfaces/events/CLIs (fields, types, required flags, retryable error codes, realistic examples), actual data storage models, and—whenever stateful or distributed—prove: (a) full `Non-Terminal State × Mutating Operation` coverage, (b) `Retryable Error × Idempotency State` closure, (c) Three-Part Security Proof, and (d) Micro-Execution Physics & Cross-System Drift alignment.
5. **Human-First Progressive Disclosure (Section 1.6 of `spec-rubric-and-outline.md`)**: Present each core workflow as **(a) Happy Path (3–5 short plain-language steps, ≤ 2 sentences each, zero inline SQL/edge-case clutter)** first, followed by **(b) Failure, Concurrency & Recovery Mechanics** in a separate sub-section. Open every complex coordination primitive with a 1-sentence plain-language mental model before listing fields or SQL; keep paragraphs and table cells scannable.

**Deterministic Pre-Red-Team Lint Gate (Mandatory — run before Stage 2.5 / Stage 3)**:
Run the bundled static validator [lint_spec.py](./scripts/lint_spec.py) to mechanically catch schema-vs-DDL drift, undeclared enums/error codes, non-sargable SQL range predicates, unowned retention commitments, and fence/placeholder bugs:
```bash
python3 "<skill-directory>/scripts/lint_spec.py" <absolute-path-to-spec.md> --strict
```
Fix all `ERROR` findings and resolve (or consciously verify) all `WARN` findings before proceeding. Also verify the 3 architectural red lines:
- **Collision-Safe Retry Naming**: Async retry paths that create uniquely named external resources must include a retry-attempt suffix (e.g., `-r{retry}`) or explicitly delete the prior resource first.
- **Bypass-Proof Gateway Trust Headers**: Any upstream gateway trust header must pair dynamic cryptographic verification/mTLS with network-layer isolation blocking direct port bypass.
- **End-to-End Secret & Amplification Hygiene**: Never expose control/auth secrets into untrusted execution environments (`env`/`/proc`/logs), and never let unauthenticated/auth-denied paths perform unbounded synchronous writes to scarce DB pools.

---

## Stage 2.5: Convergent Codex Red-Team Gate (Non-Codex Hosts Only, Max 2 Rounds)

Runs strictly **after** Stage 2 (`spec.md` + `lint_spec.py` pass) and **before** Stage 3 (SVG diagrams) so any structural or contract fixes land before diagramming. **Skip silently** when: (a) the current host is Codex, (b) the user opted out, (c) running a Mode B brief diagnostic review, or (d) `codex_redteam.py --check` reported `"ready": false`.

1. **Round 1 — Full Audit (`--mode full`)** using the bundled stdlib runner [codex_redteam.py](./scripts/codex_redteam.py) (which loads the Six Universal Failure Operators from [redteam-prompt.md](./references/redteam-prompt.md) and pipes `spec.md` + frozen constraints via `stdin` to `codex exec --sandbox read-only --ephemeral`):
   ```bash
   cp <absolute-path-to-spec.md> /tmp/tech-design-baseline-<slug>.md
   python3 "<skill-directory>/scripts/codex_redteam.py" \
     --mode full \
     --spec <absolute-path-to-spec.md> \
     --constraints-text "<concise summary of frozen scope, scale, and hard constraints>" \
     --timeout 300
   ```
   *(Pass `--workspace <repo-root>` when an active codebase exists. Allow enough wait/notification time for up to 300s. In sandboxed hosts, if the JSON result reports `degraded_sandbox_or_network`, retry once with outbound network access if permitted; on any other `degraded_*` or `skip_*` status, record a short warning and continue straight to Stage 3—never block HTML compilation.)*
2. **Three-Way Adjudication** (read `output_path` from the JSON summary; preserve readable, plain-language prose throughout):
   - **`in_scope_fix` (unambiguous real defects)**: Fix directly in `spec.md` using clear, human-readable explanations, tables, and DDL updates (never paste terse red-team jargon verbatim).
   - **`scale_exceeded` / over-engineering**: Reject for V1 implementation, and record the rejected option + evolution trigger in the relevant ADR so reviewers see it was intentionally weighed.
   - **`premise_change` (breaks frozen scope/assumptions)**: Only for genuine scope-breaking trade-offs, pause and ask **1 concise `ask_question`** for user sign-off before revising `spec.md`.
3. **Post-Patch Deterministic Lint**: Re-run `lint_spec.py <spec.md> --strict` after applying Round-1 edits to guarantee zero mechanical regressions.
4. **Round 2 — Conditional Patch Regression Audit (`--mode diff`, Hard Cap = 2 Rounds Total)**:
   Whenever Round 1 applied any `in_scope_fix` touching **state machines, concurrency/locks, security/auth, or async/destructive workflows**, run one targeted regression pass to catch secondary bugs introduced by the Round-1 patches:
   ```bash
   python3 "<skill-directory>/scripts/codex_redteam.py" \
     --mode diff \
     --baseline-spec /tmp/tech-design-baseline-<slug>.md \
     --prior-report <round1-output-path> \
     --spec <absolute-path-to-spec.md> \
     --constraints-text "<same frozen constraints>" \
     --timeout 240
   ```
   Apply any valid `in_scope_fix` from Round 2, then run Step 5 before entering Stage 3 (never loop past 2 red-team rounds).
5. **Post-Red-Team De-Jargon & Readability Pass (Mandatory before Stage 3)**:
   Red-team patches frequently leave behind stacked parentheticals, defensive exclamation marks, bloated table cells, and happy paths buried under 1% failure clauses. Before diagramming:
   - Run `python3 "<skill-directory>/scripts/lint_spec.py" <absolute-path-to-spec.md> --strict` and review all readability warnings (`overlong_prose_block`, `overlong_table_cell`, `defensive_exclamation`).
   - Refactor patched sections cleanly **without weakening any proven invariant or contract**: restore Happy-Path / Edge-Case separation, lead complex mechanisms with a 1-sentence plain-language mental model, replace defensive slogans/exclamation marks with calm engineering prose, and move multi-step prose out of table cells into sub-sections.
   - Re-run `lint_spec.py <spec.md> --strict` to confirm `ERROR: 0` and clean readability warnings before moving to Stage 3.

---

## Stage 3: Generate Unified Vector SVG Diagrams

Follow [svg-diagram-guidelines.md](./references/svg-diagram-guidelines.md) to generate crisp, palette-consistent `.svg` diagrams via a Python script into a sibling `diagrams/` directory (covering only the views relevant to the system: architecture, deployment & trust boundary, state machine, core sequences, data/E-R model, pipeline), and reference them in `spec.md` using standard Markdown (e.g., `![Figure 1: System Architecture](diagrams/fig01_architecture.svg)`).

**Mandatory Visual Verification**:
- If `rsvg-convert` is installed locally, render complex diagrams (architecture, deployment topology, E-R) to temporary PNGs and inspect them with `read_file` to verify zero text overlaps, zero arrow-through-label collisions, and zero clipping before HTML compilation.

---

## Stage 4: Compile to Offline Single-File Interactive HTML

Run the bundled [md_to_html.py](./scripts/md_to_html.py) with Python 3 and Pandoc. Replace `<skill-directory>` with the absolute directory containing this `SKILL.md`. In Claude Code, `${CLAUDE_SKILL_DIR}` resolves to that directory.

```bash
python3 "<skill-directory>/scripts/md_to_html.py" \
  --input <absolute-path-to-spec.md> \
  --output <absolute-path-to-output.html> \
  --title "<Document Title>" \
  --subtitle "<Document Subtitle>" \
  --version "<Baseline Version, e.g., V1.0 BASELINE>" \
  --pills "<Comma-separated header badges>"
```

The script handles: Pandoc Markdown-to-HTML compilation -> automatic lossless inline `<svg>` embedding with per-diagram ID namespacing (or Base64 embedding for `.png`) -> sticky ScrollSpy sidebar TOC with search filter, light/dark theme toggle, click-to-zoom diagram lightbox, code copy buttons, live filter bars for large tables (>= 8 rows), auto-localized UI (`zh`/`en`, overridable via `--lang`), and `@media print` PDF export styling.

---

## Stage 5: Automated QA & Delivery

1. Verify `spec.md` and the generated `.html`:
   - Run `python3 "<skill-directory>/scripts/lint_spec.py" <absolute-path-to-spec.md> --check-diagrams --strict` and confirm `ERROR: 0`.
   - Confirm zero external CDN `http(s)` links in `src`/`href` (100% offline).
   - Confirm all expected `<svg>` diagrams are inlined with isolated IDs, zero raw `<br>` or broken Markdown leaks, and all planned chapters/tables/contracts are present.
2. Deliver a concise summary with clickable `file://` links, including the `lint_spec.py` verification status; if Stage 2.5 ran, include a compact **Red-Team Adoption & Rejection Table** (covering Round 1 and Round 2 regression findings, rejected over-engineering moved to ADRs, or any degraded-skip warning); offer to open the `.html` in the browser if helpful.
