# 0-to-1 Technical Specification: Decision-Tree Interview & Blueprint Freeze Guide

When the user provides only a rough concept, PRD summary, or codebase context without an existing design draft, follow this workflow strictly. **Never skip alignment to dump a long assumption-filled architecture document.**

---

## 1. Context Discovery (Do Homework Before Asking)

Before asking your first question, gather all observable facts automatically. **Never ask questions whose answers already exist in provided materials**:
1. Read any user-supplied PRD, RFC, notes, or reference docs thoroughly to extract entities, core use cases, and hard constraints.
2. If an active workspace codebase exists, inspect its layout, tech stack (language, framework, ORM, database, config mechanism), existing API response envelopes, error code conventions, and schema standards so the new design matches the repository seamlessly.

---

## 2. High-Leverage Decision-Tree Interview (1 Question per Turn, 3–5 Questions Total)

Use `ask_question` to ask **one decisive branching question at a time**, offering 2–4 concrete options with the best choice first prefixed by `(Recommended)`. Skip any dimension already settled by the PRD or codebase:

| Branch | Key Decisions to Lock | Why It Drives Downstream Architecture |
| --- | --- | --- |
| **1. Scope, Ownership & Audience** | Explicit In-Scope vs Out-of-Scope boundaries; resource ownership & isolation key (user / tenant / business domain / cross-service sharing & quotas); target audience (internal dev review vs external compliance) | Prevents scope creep and avoids rewriting unique keys and authorization models later |
| **2. Scale & Data Lifecycle** | 6–12 month peak concurrency / QPS / daily volume / object size; retention periods, automated cleanup, or cold archival for hot data, blobs, and append-only logs | Determines KISS minimal-dependency design vs cache/MQ/partitioning, and prevents unbounded disk/storage growth |
| **3. Stack, Language & Hard Constraints** | **Service implementation language & core framework (Python / Go / Java / Node.js, etc. — mandatory)**, storage choices (relational / NoSQL / cache / object store / stateless) & DBA rules, external dependencies, interface protocol style (RESTful / RPC / MQ events / SDK / CLI) | Language dictates concurrency model, DB/SDK drivers, memory sizing, and runbooks; prevents full rework over team standards |
| **4. SSOT, Sync/Async & Consistency** | Single Source of Truth (SSOT); which slow operations must be async (job ID + polling/callback); concurrency locks, external timeout idempotency/verification, stuck intermediate-state self-healing (plus reconciliation & grace periods when integrating external state engines) | Determines locking primitives, transaction boundaries, state machine invariants, and failure recovery |
| **5. Security, Deployment & Degradation** | Auth & authorization boundaries (driven by real caller roles—do not fabricate an OpenAPI or Admin split unless actually needed), config/secret storage, deployment topology & network isolation, upstream dependency degradation policy | Drives deployment topology diagrams, trust boundaries, fault tolerance, and explicit compensating controls |

> **Hard Red Line (Never Silently Assume Implementation Language)**: Even when the user already specifies databases and middleware (e.g., PostgreSQL, Redis, Consul, MinIO), if the **service implementation language and core framework** are unstated and cannot be inferred from an active codebase, you **MUST** confirm them explicitly via `ask_question` (with no hardcoded language bias). **Never** sneak Go, Java, Python, or Node.js into a "default assumption".
>
> **Convergence Discipline**: Keep interviews to at most 5–6 questions. If the user says "go with your recommendations", immediately adopt the recommended choices and proceed to the Blueprint Freeze Gate.

---

## 2.5 Constraint Tension Check (Mandatory Before Blueprint Freeze)

Before presenting the blueprint, scan the frozen choices for **intrinsic engineering tensions** so you never silently paper over contradictions during Stage 2 drafting. Whenever a tension is present, explicitly surface the trade-off and its concrete resolution in the Blueprint Confirmation:

- **Minimal Infra vs. Stateful Controls**: e.g., zero cache/Redis + claims of request anti-replay, rate limiting, or instant token revocation -> explicitly choose a lightweight DB table with a tight window, or honestly narrow the security claim.
- **Single-Process Async Runtime vs. Heavy Workloads**: e.g., single-threaded event loop (Python `asyncio` / Node.js) + large-stream hashing, compression, or bulk scans -> explicitly offload to worker threads/external jobs and bound concurrency.
- **Sync User Experience vs. Slow External Side-Effects**: e.g., synchronous API returning ready state + multi-second external provisioning -> explicitly bound the sync wait below graceful-shutdown/gateway limits, define safe async fallback, and specify retry/cancel behavior while in flight.
- **Shared Entry Proxy vs. Network-Layer Identity**: e.g., traffic routed through a shared gateway/ingress + claims of source-label network isolation -> explicitly pair network isolation with cryptographic per-request/per-session authentication at the right trust boundary.
- **Async DB Replication (RPO > 0) vs. Irreversible External Mutations**: e.g., DB failover losing recent WAL + external storage/resource deletion -> explicitly define reconciliation and operator recovery guardrails.

---

## 3. Blueprint Freeze Gate (Mandatory Checkpoint)

Before writing the full specification chapters and generating SVG diagrams, output a **one-screen Architecture Blueprint Confirmation** (in the user's language) for rapid sign-off:

```markdown
### Architecture Blueprint Confirmation (Full Spec + SVGs + HTML Follow Upon Sign-Off)
- **Positioning, Ownership & Scale**: <1-sentence goal>; isolated by <ownership key>; sized for <scale>, evolving at <trigger threshold>.
- **Implementation Language & Core Framework**: **<Confirmed language, framework, key drivers/SDKs>** (never leave blank or hide under default assumptions).
- **Core Architecture, SSOT & Lifecycle**: <Infrastructure stack>; SSOT = <component>; concurrency/locks = <mechanism>; slow paths = <sync/async & stuck-state recovery>; retention = <policy & cleanup/archival>.
- **Key Constraint Tensions & Mitigations**: <Explicitly list any tension from Section 2.5 and how the design resolves it cleanly within constraints>.
- **Planned External Contracts / Interfaces**: Grouped strictly by actual caller roles and protocols (business API / internal RPC / MQ events / CLI; **do not invent OpenAPI or Admin groupings unless real roles require them**).
- **Planned Storage & Data Model**: Matches actual storage choice (relational table list / NoSQL collections / cache keys / object paths / stateless structs; mark mutable vs append-only where applicable).
- **Core ADRs (Trade-Offs)**: ADR-01 <A vs B>; ADR-02 <A vs B> ...
- **Planned Vector Diagrams**: List only needed views (e.g., architecture, deployment & trust boundaries, core sequences, state machine, data/E-R diagram).
- **Open Defaults / Assumptions**: <1–3 explicit low-risk defaults>.
```

Once the user confirms (or specifies minor adjustments), proceed directly to full specification authoring, verification, diagram generation, and HTML compilation in one clean pass.
