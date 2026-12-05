# 90+ Computer Systems Design Rubric & Adaptable Specification Outline

Modeled after IEEE 1016 SDD, Google Design Docs, and tier-1 architecture review standards.

---

## 1. Five-Dimension 100-Point Review Rubric

| Dimension | Max | 90+ Excellence Bar | Common Deductions |
| --- | --- | --- | --- |
| **1. Structure & Baseline Cleanliness** | 20 | Includes 1-page Executive Summary; clear hierarchy; main body states only the target baseline, with history/migrations (if any) in appendices | Bloated revision logs upfront; unexplained skipped IDs; legacy compatibility notes or ad-hoc migration SQL mixed into main chapters |
| **2. Systems Abstraction & Trade-Offs (ADR)** | 20 | Clear module boundaries, explicit data ownership/SSOT, rigorous state transitions; key choices backed by *Alternatives Comparison + Evolution Triggers* | States conclusions without explaining why B was rejected; lacks trade-off reasoning for storage, concurrency, async boundaries, or middleware |
| **3. Contract Precision & Logical Consistency** | 20 | Complete interface/event schemas, types, required flags, error codes (with retry guidance), realistic examples, storage indexes/constraints, and race-free flows | Long DB transactions wrapping slow external I/O; missing idempotency on timeouts; unrecoverable stuck states; cross-chapter contradictions |
| **4. Non-Functional Design & Quantitative Math** | 20 | Explicit 6–12 month scale assumptions, throughput/resource/1–3 year storage math, SLO/SLA, threat analysis & compensating controls, rollout/rollback & incident runbooks | Zero quantitative estimates; hand-waved security gaps without compensating controls; no failure SOPs |
| **5. Modeling & 4+1 View Completeness** | 20 | Covers relevant views (logical architecture, physical deployment & trust boundaries, state machines, core sequences, data relationships) with crisp, overlap-free diagrams | Missing deployment/network trust boundary view; diagrams contradict prose terminology or field names |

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
- **2.2 Physical Deployment & Network Trust Boundaries**: Figure 2 (Deployment & Trust Zones) + deployment/scaling model + least-privilege RBAC/permissions + cross-zone network connectivity matrix *(include leader election / ID generation if applicable)*.
- **2.3 Architecture Decision Records (ADR-01 .. ADR-N)**: Each ADR follows *Context -> Alternatives Comparison Table -> Chosen Option & Rationale -> Evolution Trigger*.
- **2.4 Configuration & Secret Management**: Key configuration inventory (separating non-sensitive config vs secrets), loading/hot-reload mechanism (env vars / ConfigMap / dedicated config center), and outage degradation behavior *(as needed)*.

### 3. External Interfaces & Contracts
- **3.1 Protocol Conventions**: Protocol style (HTTP/REST, JSON-RPC, gRPC, MQ events, SDK, or CLI), encoding, naming, timestamp/pagination/64-bit ID rules, auth boundary.
- **3.2 Common Data Structures**: Standard response envelope, pagination payload, or event envelope.
- **3.3 Contract Inventory**: Grouped strictly by actual business modules or caller roles (**never hardcode an OpenAPI/Admin split unless real roles require it**), listing ID, name, protocol/path, read/write, sync/async, and idempotency.
- **3.4 Detailed Contract Definitions**: Path/topic, purpose, touched storage/dependencies, request & response field tables, business rules, and realistic request/response examples.
- **3.5 Error Codes & Caller Handling Contract**: `code | Meaning | Retryable | Recommended Caller Action`.

### 4. Core Workflows & Concurrency Control
- **4.1 Finite State Machine *(required when stateful lifecycles exist)***: State diagram + terminal/failure determination + stuck intermediate-state self-healing rules.
- **4.2 .. 4.N Core End-to-End Flows**: Sequence diagram + numbered steps + sync/async boundaries, timeout/retry/error branches + key config/mapping snippets.
- **External State Sync & Reconciliation *(as needed when integrating external runtimes or third-party state sources)***: Monotonic/timestamp anti-regression guard, creation grace period, stuck-state recovery.
- **Concurrency & Idempotency Matrix**: Covers concurrent writes, duplicate submissions, ambiguous timeouts, and background worker deduplication *(as needed)*.

### 5. Data Storage & Modeling *(Tailor to Actual Storage Stack)*
- **Relational DB systems**:
  - **5.1 E-R Diagram & Entity Relationships** (cardinality & FK/logical-FK conventions);
  - **5.2 Table Inventory** (mutable vs append-only);
  - **5.3 Schema & Indexing Standards** (primary keys, timestamp/boolean/JSON conventions, soft vs hard delete, unique indexes, locking);
  - **5.4 Detailed Table Definitions** (column/type/nullable/default/key/notes + indexes & constraints);
  - **5.5 Core Enums Summary**.
- **NoSQL / Cache / Vector DB / Object Storage / Stateless systems**: Replace cleanly with key/document/index schemas, TTL & eviction policies, object path conventions, or core in-memory data structures. **Never invent artificial SQL tables.**

### 6. Non-Functional Design, Capacity Planning & Operations Runbook
- **6.1 Scale Assumptions, Quantitative Capacity Math & Evolution Triggers**:
  - 6–12 month baseline & peak-headroom table;
  - Throughput, compute/connection-pool budget, and 1-year / 3-year storage projections;
  - Evolution trigger table (*metric threshold -> next-stage architecture*).
- **6.2 Service Level Objectives (SLO / SLA)**: Availability, P95/P99 latencies, data freshness/consistency *(as needed)*, RPO / RTO.
- **6.3 Security Architecture, Threat Analysis & Compensating Controls**: `Risk Area | Threat Scenario | Mandatory Current Compensating Controls | Next-Phase Security Evolution`.
- **6.4 High Availability & Fault Degradation Matrix**: Blast radius, degradation behavior, and self-recovery for every external dependency failure.
- **6.5 Observability**: Structured logs/audits, core business & system metrics, tiered P1/P2 alerting rules.
- **6.6 Release, Rollback & Incident Runbook**: Go-Live checklist + rollout/rollback strategy + 4–6 concrete failure SOPs.

### 7. Verification Criteria, Risk Register & Open Items
- **7.1 Functional & Fault-Injection Acceptance Matrix** (including boundary values and failure injection).
- **7.2 Risk Register** (risk, probability/impact, mitigation).
- **7.3 Decisions Closed, Remaining Open Items & Roadmap**.

### Appendices *(Include Only What Applies)*
- **V1.0 Greenfield Systems**: Optional full DDL, config samples, or protocol schemas; **omit deprecated-ID and migration appendices when there is no prior version**.
- **V2.0+ Refactor / Upgrade Baselines**: Appendix A for deprecated interface notes & milestone changelog; Appendix B for incremental upgrade/migration scripts.
