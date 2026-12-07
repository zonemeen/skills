# 90+ Computer Systems Design Rubric & Adaptable Specification Outline

Modeled after IEEE 1016 SDD, Google Design Docs, and Principal-level distributed systems architecture review standards.

---

## 1. Five-Dimension 100-Point Review Rubric

> **Weighting Principle**: Presentation (document structure and diagrams) is necessary but must never mask distributed-systems bugs or security holes. At least 50% of the score is governed by **correctness under concurrency/failure** and **verifiable security mechanics**.
>
> **Dual-Perspective Grading (When Organization Hard Constraints Apply)**: If the team enforces fixed constraints that diverge from universal RFC/database conventions (e.g., all-POST RPC with HTTP 200, no physical FKs, minimal-middleware constraints), grade the primary score *within* those constraints, and separately record the standard deviation plus mandatory compensating controls.

| Dimension | Max | 90+ Excellence Bar | Common Deductions |
| --- | :---: | --- | --- |
| **1. Architecture, Readability & 4+1 Views** | 20 | 1-page Executive Summary; clean target-state baseline (history/migrations in appendices); explicit SSOT and module boundaries; ADRs with *Alternatives + Evolution Triggers*; human-first **Progressive Disclosure** (happy path separated from edge cases, scannable tables, zero patch-scar prose); crisp diagrams matching prose | Bloated changelogs in main body; missing deployment/trust boundary view; decisions stated without alternatives or evolution triggers; happy path buried in 1% failure clauses; 300+ char table cells or defensive red-team jargon; diagrams contradicting prose |
| **2. Distributed Correctness, State Machines & Contracts** | 30 | Complete interface/event schemas (types, required flags, retryable error contracts, examples); full `Non-Terminal State × Mutating Op` coverage; `Retryable Error × Idempotency State` closure; short DB transactions (never wrapping slow external I/O); crash/timeout/orphan self-healing | Long DB tx across external I/O; cancel/stop racing with in-flight create; retryable errors deadlocking against idempotency records; TOCTOU between external reads and local locks; unrecoverable stuck states |
| **3. Security, Trust Boundaries & Mechanism Proof** | 20 | Every security claim passes the **Three-Part Proof** (state carrier, secret visibility & hop boundary, unauth/failed-path amplification bound); least-privilege RBAC/IAM; bypass-proof gateway auth + network isolation | Anti-replay claimed without a dedup store; secrets/tokens injected into untrusted execution env; proxy hops stripping source identity relied on by network policies; unauth/auth-deny paths performing unbounded sync DB writes |
| **4. Data Storage Modeling & Lifecycle Hygiene** | 15 | Storage model fits actual stack; Markdown table definitions match executable DDL (columns, indexes, CHECK constraints); hot queries use sargable indexed predicates; retention/TTL commitments match cleanup cadence; orphan blob/multipart debris handled | Table definitions contradicting DDL/missing declared indexes; non-sargable SQL range predicates; TTL shorter than cleanup interval causing stale-key false conflicts; unbounded append-only tables or orphaned multipart uploads |
| **5. Non-Functional Engineering, Micro-Execution Physics & Ops** | 15 | 6–12 month scale baseline + 1y/3y capacity math; SLO/SLA/RPO/RTO; workloads aligned with confirmed language concurrency model; clock-rollback & cross-system RPO failover handling; graceful shutdown aligned with sync timeouts; schema migration/rollback, tiered P1/P2 alerts, runbooks, fault-injection acceptance matrix | Heavy CPU/large-stream work on a single-threaded async event loop; missing rate limits/concurrency caps; single-replica `Recreate` contradicting release downtime claims; missing acceptance criteria or failure SOPs |

---

## 1.5 Four Universal Formal Proof Gates (Mandatory Whenever Applicable)

Before finalizing `spec.md`, prove these four domain-agnostic invariants wherever the system has matching properties (skip any gate that genuinely does not apply, e.g., pure stateless libraries):

1. **Full `Non-Terminal State × Mutating Operation` Matrix**: Enumerate every non-terminal state against every user/system write operation (especially `cancel`/`stop`/`delete`/`archive` arriving while `create`/`init`/`update` is still in flight and before external IDs are persisted). Verify no external resource ID can be dropped and no split-brain release can occur.
2. **`Retryable Error × Idempotency State` Closure**: For every error code marked `Retryable = Yes`, trace a client retry carrying the *same* idempotency key when the stored idempotency record is `{In-Progress, Succeeded, Failed, Expired-But-Uncleaned}`. Ensure retries never deadlock on a stale `FAILED` record, never replay stale snapshots that contradict live state, and cleanly handle expired rows prior to physical cleanup.
3. **Three-Part Security Mechanism Proof**: For every claimed security control (anti-replay, rate limiting, token/session revocation, tenant/domain isolation, gateway trust):
   - *State Carrier*: If stateful, name the exact backing store, TTL, and cleanup path (if no cache exists, either use a lightweight DB store with a tight window or narrow the security claim honestly).
   - *Secret & Identity Hop Boundary*: Trace where every token/key is generated, encrypted (including key management & rotation), verified, and whether untrusted code can read it (`env`, `/proc`, logs, shared memory) or whether an intermediate proxy/ingress strips source Pod/IP identity.
   - *Failure-Path Amplification Bound*: Prove that unauthenticated or auth-denied traffic cannot exhaust scarce stateful resources (DB connection pools, queues, downstream APIs) via synchronous writes or fan-out.
4. **Micro-Execution Physics & Cross-System Drift**:
   - *Runtime Concurrency Fit*: Match foreground/background workloads to the confirmed language/runtime model (e.g., never run unbounded CPU hashing or multi-hundred-MB streaming directly on a single-threaded async event loop serving low-latency RPCs; offload or cap concurrency).
   - *Query & Cleanup Mechanics*: Verify frequent worker scans use sargable indexed predicates (avoid column-on-column expressions inside indexed range filters) and every declared retention/TTL period has an explicit owning cleanup mechanism whose cadence does not break uniqueness semantics.
   - *Time & Failover Physics*: Specify clock-rollback handling for time-ordered IDs (e.g., Snowflake), incomplete-upload/orphan debris cleanup for object storage, and reconciliation behavior if the primary DB fails over losing its declared RPO window after an irreversible external create/delete.

---

## 1.6 Human-First Readability & Progressive Disclosure Standards

Architectural rigor must never come at the expense of human comprehension. A technical specification serves reviewers (5-minute scan), integrators (10-minute contract lookup), and implementers (deep edge-case mechanics) simultaneously via **Progressive Disclosure**:

1. **Separate Happy Path from Edge-Case Mechanics**: Every core workflow MUST present **(a) Normal Flow (3–5 short plain-language steps, ≤ 2 sentences each, zero inline SQL or rare failure clauses)** first so any reader grasps the architecture in 30 seconds, followed by **(b) Failure, Concurrency & Recovery Mechanics** in a dedicated sub-section or concise breakdown.
2. **One-Sentence Mental Model Before Implementation Fields**: Before introducing any multi-column coordination primitive (reservation slots, dispatch states, fencing tokens, lock ladders), state **what problem it solves and how it works in 1 plain-language sentence**, then show the exact fields/SQL.
3. **Zero Patch-Scar Prose**: Never graft red-team fixes onto existing sentences with stacked parentheses, semicolons, exclamation marks (`!`/`！`), or defensive slogans ("physically impossible!", "strictly forbidden!"). Absorb every accepted fix into calm, matter-of-fact engineering prose and generalize overly specific test fixtures into clear invariants.
4. **Scannable Paragraphs & Tables**: Keep single prose paragraphs/bullets concise (`≤ 260` CJK chars / `≤ 520` Latin chars) and table cells scannable (`≤ 180` CJK chars / `≤ 320` Latin chars). Tables are for side-by-side comparison—move multi-step procedures out of table cells into sub-sections or fenced blocks.

---

## 2. Adaptable 90+ Technical Specification Outline

> **Tailoring Rule**: Sections marked *(as needed)* apply only when the system actually requires them. **Never fabricate SQL tables, config centers, leader election, or legacy migration appendices just to pad chapters.**

### Document Metadata Table
Document Name, Baseline Version, Date, Status, Target Audience, Reference Docs *(if any)*, Core Tech Stack & Component Versions.

### 0. Executive Summary
- 3–5 bold bullet takeaways (system positioning, scale baseline, architectural philosophy).
- 5–8 row quick-reference decision table (positioning, SSOT, core paths, concurrency/consistency, key boundaries, evolution triggers).

### 1. Overview & Scope Boundaries
- **1.1 Background & Pain Points**: Concrete engineering problems to solve.
- **1.2 Goals & Scope Boundaries**: Explicit `In Scope` vs `Out of Scope` table to block scope creep.
- **1.3 Glossary**: Shared definitions for domain entities, states, and external components.

### 2. System Architecture & Architecture Decision Records (ADRs)
- **2.1 Layered Architecture & Responsibilities**: Figure 1 (System Architecture) + component responsibility/boundary table.
- **2.2 Physical Deployment & Network Trust Boundaries**: Figure 2 (Deployment & Trust Zones) + deployment/scaling/process model + least-privilege RBAC/permissions + cross-zone network connectivity matrix *(include leader election, graceful-shutdown timing math, and ID generation with clock-rollback handling if applicable)*.
- **2.3 Architecture Decision Records (ADR-01 .. ADR-N)**: Each ADR follows *Context -> Alternatives Comparison Table -> Chosen Option & Rationale -> Evolution Trigger*.
- **2.4 Configuration & Secret Management**: Key configuration inventory (strictly separating non-sensitive config vs secrets, including any data-at-rest encryption keys), loading/hot-reload mechanism, key rotation, and outage degradation behavior *(as needed)*.

### 3. External Interfaces & Contracts
- **3.1 Protocol Conventions**: Protocol style (HTTP/REST, JSON-RPC, gRPC, MQ events, SDK, or CLI), encoding, naming, timestamp/pagination/64-bit ID rules, request size & rate-limit guardrails, auth boundary (with explicit state carrier for any anti-replay/nonce claim).
- **3.2 Common Data Structures**: Standard response envelope, pagination payload, or event envelope.
- **3.3 Contract Inventory**: Grouped strictly by actual business modules or caller roles (**never hardcode an OpenAPI/Admin split unless real roles require it**), listing ID, name, protocol/path, read/write, sync/async, and idempotency.
- **3.4 Detailed Contract Definitions**: Path/topic, purpose, touched storage/dependencies, request & response field tables, business rules, and realistic request/response examples.
- **3.5 Error Codes & Caller Handling Contract**: `code | Meaning | Retryable | Recommended Caller Action` (cross-checked against idempotency states).

### 4. Core Workflows, State Machines & Concurrency Control
- **4.1 Finite State Machine *(required when stateful lifecycles exist)***: State diagram + invariants + full `Non-Terminal State × Mutating Operation` interaction matrix + terminal/failure determination + stuck intermediate-state self-healing rules.
- **4.2 .. 4.N Core End-to-End Flows**: Sequence diagram + numbered steps + strict DB-transaction vs external-I/O boundaries, timeout/retry/error branches + key config/mapping snippets.
- **External State Sync & Reconciliation *(as needed when integrating external runtimes or third-party state sources)***: Monotonic/timestamp anti-regression guard, creation grace period, bidirectional orphan detection, stuck-state recovery, and DB RPO failover divergence handling.
- **Concurrency, Idempotency & Retry Matrix**: Covers concurrent writes, duplicate submissions, `Retryable Error × Idempotency State` behavior, ambiguous timeouts, and background worker deduplication *(as needed)*.

### 5. Data Storage & Modeling *(Tailor to Actual Storage Stack)*
- **Relational DB systems**:
  - **5.1 E-R Diagram & Entity Relationships** (cardinality & FK/logical-FK conventions);
  - **5.2 Storage & Table Inventory** (mutable vs append-only, explicit retention & owning cleanup job);
  - **5.3 Schema, Indexing & Locking Standards** (primary keys, timestamp/boolean/JSON conventions, soft vs hard delete, sargable indexes, unique indexes, lock-ordering & advisory-lock namespaces);
  - **5.4 Detailed Table Definitions** (column/type/nullable/default/key/notes + indexes & constraints — must match Appendix DDL 1:1);
  - **5.5 Core Enums Summary** (single authoritative enum list referenced identically across APIs, prose, and SQL `CHECK` constraints).
- **NoSQL / Cache / Vector DB / Object Storage / Stateless systems**: Replace cleanly with key/document/index schemas, TTL & eviction policies, object path conventions (including incomplete-multipart / orphan cleanup rules), or core in-memory data structures. **Never invent artificial SQL tables.**

### 6. Non-Functional Design, Capacity Planning & Operations Runbook
- **6.1 Scale Assumptions, Quantitative Capacity Math & Evolution Triggers**:
  - 6–12 month baseline & peak-headroom table;
  - Throughput, compute/runtime-model/connection-pool budget, and 1-year / 3-year storage projections;
  - Evolution trigger table (*metric threshold -> next-stage architecture*).
- **6.2 Service Level Objectives (SLO / SLA)**: Availability, P95/P99 latencies, data freshness/consistency *(as needed)*, RPO / RTO (including cross-system failover impact).
- **6.3 Security Architecture, Threat Analysis & Compensating Controls**: `Risk Area | Threat Scenario | Mandatory Controls (State Carrier / Visibility Boundary / Amplification Bound) | Next-Phase Evolution`.
- **6.4 High Availability & Fault Degradation Matrix**: Blast radius, degradation behavior, backpressure/rate-limiting, and self-recovery for every external dependency failure.
- **6.5 Observability**: Structured logs/audits (with PII/secret redaction & auth-deny sampling/rate bounds), core business & system metrics (including background worker liveness), tiered P1/P2 alerting rules.
- **6.6 Release, Rollback & Incident Runbook**: Go-Live checklist + backward-compatible DB migration & rollout/rollback strategy + 4–6 concrete failure SOPs.

### 7. Verification Criteria, Risk Register & Open Items
- **7.1 Functional, Concurrency & Fault-Injection Acceptance Matrix** (including boundary values, concurrent races, crash-between-steps, and security bypass probes).
- **7.2 Risk Register** (risk, probability/impact, mitigation).
- **7.3 Decisions Closed, Remaining Open Items & Roadmap**.

### Appendices *(Include Only What Applies)*
- **V1.0 Greenfield Systems**: Optional full executable DDL (1:1 aligned with Section 5.4), config samples, or protocol schemas; **omit deprecated-ID and migration appendices when there is no prior version**.
- **V2.0+ Refactor / Upgrade Baselines**: Appendix A for deprecated interface notes & milestone changelog; Appendix B for incremental upgrade/migration scripts.
