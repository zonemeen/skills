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
- **Mode A (0-to-1 Co-Design)**: From a rough idea, PRD, or codebase, run a high-leverage decision-tree interview and freeze a one-screen Architecture Blueprint before authoring the full specification, contracts, data models, capacity estimates, security controls, and runbooks.
- **Mode B (Review & Upgrade Existing Draft)**: Diagnose architectural and contract gaps at the depth requested. For a full upgrade, score the draft and refactor it into a clean 90+ baseline specification.

---

## Stage 1: Mode Detection, Alignment & Blueprint Freeze

### Mode A — 0-to-1 Design
Follow [zero-to-one-guide.md](./references/zero-to-one-guide.md) strictly:
1. **Explore context first**: Read any user-supplied PRD/docs. If an active workspace codebase exists, inspect its real tech stack, layout, API conventions, and storage patterns (never invent nonexistent symbols; never ask what is already observable).
2. **High-leverage decision-tree interview**: Use `ask_question` **one question at a time** (putting the `(Recommended)` option first), covering only unresolved dimensions: scope & ownership, 6–12 month scale & data lifecycle, **service implementation language & framework**, storage/protocol hard constraints, SSOT/sync-vs-async/consistency, and security/deployment boundaries (typically 3–5 questions). **Hard rule: if the implementation language/framework is unspecified and cannot be inferred from an active codebase, you MUST ask explicitly—never silently assume Go, Java, Python, or Node.js.**
3. **Blueprint Freeze Gate (mandatory)**: Before writing the full specification or drawing diagrams, present a concise one-screen **Architecture Blueprint Confirmation** (scope/ownership/scale, confirmed language & framework, architecture/SSOT/lifecycle, planned contracts, storage model, ADRs, planned diagrams) and wait for user sign-off or tweaks to prevent costly rework. If the host is not Codex, run `python3 "<skill-directory>/scripts/codex_redteam.py" --check` once; when `"ready": true`, append a one-line notice to the blueprint stating that a read-only Codex red-team audit will run automatically after `spec.md` is drafted (~1–2 min; the user may say "skip red-team" to opt out).

### Mode B — Review & Upgrade an Existing Draft
For a **brief diagnostic review**, use the [rubric](./references/spec-rubric-and-outline.md) internally. Give one short bullet per consequential finding, with up to three sentences covering the conflict, one recommended fix, and one check that would expose a violation. Match the check to the scope of the guarantee (e.g., check every request when the deadline applies to every request). Include scores only on request. For a review-only request, stop after the findings.

**Full review or upgrade**

1. **Score & diagnose first**: Grade the draft using the 5-dimension 100-point rubric in [spec-rubric-and-outline.md](./references/spec-rubric-and-outline.md), summarizing score, strengths, and concrete flaws (race conditions, contract mismatches, missing capacity math, missing ADRs, security gaps).
2. **Align upgrade scope**: When an upgrade is requested, use `ask_question` one question at a time to confirm any unstated upgrade boundaries (target audience, expected scale, fix depth, historical-baggage cleanup policy). Before writing the upgraded `spec.md`, run `codex_redteam.py --check` (on non-Codex hosts) and note that Stage 2.5 red-team review will run automatically unless the user opts out.

---

## Stage 2: Author the Complete 90+ Markdown Source (`spec.md`)

Follow the adaptable outline in [spec-rubric-and-outline.md](./references/spec-rubric-and-outline.md) and enforce these quality gates:

1. **Clean Baseline**: Present only the current target state in the main body. Move milestone changelogs, deprecated IDs, and incremental migration scripts (when applicable) into appendices.
2. **One-Page Executive Summary (Chapter 0)**: Summarize system positioning, core constraints, scale baseline, key trade-offs, and evolution triggers so reviewers grasp the architecture in 30 seconds.
3. **Four Mandatory 90+ Pillars (tailored to system shape; never fabricate unused layers)**:
   - **Physical Deployment & Network Trust Boundary View**: Zone topology diagram + connectivity matrix + least-privilege access/RBAC.
   - **Architecture Decision Records (ADRs)**: Every major choice must include *Context -> Alternatives Comparison Table -> Chosen Option & Rationale -> Evolution Trigger*.
   - **Quantitative Capacity Planning & SLO/SLA**: Throughput/QPS, compute/connection pool budgets, 1-year and 3-year storage projections, P95/P99 latency targets, availability, and RPO/RTO.
   - **Security Threat Analysis & Compensating Controls + Release/Rollback & Incident Runbook**: If phased trade-offs simplify auth or secret management, explicitly document compensating controls and next-phase triggers.
4. **Zero-Shortcut Engineering Contracts**: Fully specify all external interfaces/events/CLIs (fields, types, required flags, error codes with retryability & caller actions, realistic examples), actual data storage models (relational tables / NoSQL / cache / object storage / in-memory structures as appropriate), state machines, and concurrency/idempotency matrices.

**Pre-Diagram Consistency Self-Check (3 Universal Red Lines — run before Stage 3)**:
- **Cross-Chapter Consistency**: Verify that all numbers (timeouts, deployment/graceful-shutdown windows, retention periods), auth header names, and background job/cron inventories match across every chapter. Every periodic cleanup or archival job mentioned in Capacity/Data sections must have an explicit owning worker/scheduler.
- **Collision-Safe Retry Naming**: Whenever an async retry path creates uniquely named external resources (e.g., K8s Jobs, cloud tasks, external order/job IDs), include a retry-attempt suffix (e.g., `-r{retry}`) or explicitly delete the prior resource first to prevent `AlreadyExists` collisions.
- **Bypass-Proof Gateway Trust Headers**: Whenever a design relies on trusted headers forwarded by an upstream gateway as auth or a compensating control, pair dynamic signature/mTLS verification with network-layer isolation blocking direct bypass to the service port (never rely solely on a spoofable static constant header).

---

## Stage 2.5: Optional Codex Red-Team Gate (Non-Codex Hosts Only)

Runs strictly **after** Stage 2 (`spec.md` + self-check) and **before** Stage 3 (SVG diagrams) so any structural or contract fixes land before diagramming. **Skip silently** when: (a) the current host is Codex, (b) the user opted out, (c) running a Mode B brief diagnostic review, or (d) `codex_redteam.py --check` reported `"ready": false`.

1. **Run the read-only red-team audit** using the bundled stdlib runner [codex_redteam.py](./scripts/codex_redteam.py) (which loads [redteam-prompt.md](./references/redteam-prompt.md) and pipes `spec.md` + frozen constraints via `stdin` to `codex exec --sandbox read-only --ephemeral`):
   ```bash
   python3 "<skill-directory>/scripts/codex_redteam.py" \
     --spec <absolute-path-to-spec.md> \
     --constraints-text "<concise summary of frozen scope, scale, and hard constraints>" \
     --timeout 300
   ```
   *(Pass `--workspace <repo-root>` when an active codebase exists. Allow enough wait/notification time for up to 300s. In sandboxed hosts, if the JSON result reports `degraded_sandbox_or_network`, retry once with outbound network access if permitted; on any other `degraded_*` or `skip_*` status, record a short warning and continue straight to Stage 3—never block HTML compilation.)*
2. **Three-Way Adjudication** (read `output_path` from the JSON summary; preserve readable, plain-language prose throughout):
   - **`in_scope_fix` (unambiguous real defects)**: Fix directly in `spec.md` using clear, human-readable explanations, tables, and DDL updates (never paste terse red-team jargon verbatim). Re-check the 3 Pre-Diagram Red Lines if numbers, headers, or jobs changed.
   - **`scale_exceeded` / over-engineering**: Reject for V1 implementation, and record the rejected option + evolution trigger in the relevant ADR so reviewers see it was intentionally weighed.
   - **`premise_change` (breaks frozen scope/assumptions, e.g., modifying external images or changing sync/async contracts)**: Only for genuine scope-breaking trade-offs, pause and ask **1 concise `ask_question`** for user sign-off before revising `spec.md` and entering Stage 3.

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

1. Verify the generated `.html`:
   - Confirm zero external CDN `http(s)` links in `src`/`href` (100% offline).
   - Confirm all expected `<svg>` diagrams are inlined with isolated IDs, zero raw `<br>` or broken Markdown leaks, and all planned chapters/tables/contracts are present.
2. Deliver a concise summary with clickable `file://` links; if Stage 2.5 ran, include a compact **Red-Team Adoption & Rejection Table** (listing adopted fixes, rejected over-engineering moved to ADRs, or any degraded-skip warning); offer to open the `.html` in the browser if helpful.
