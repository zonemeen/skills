# <Research Title: e.g., Vector Database Selection for Local-First Search>

- **Decision Question**: <Single concrete technical decision to make>
- **Verification Date**: YYYY-MM-DD
- **Depth Tier**: standard <!-- quick | standard | deep -->
- **Hard Constraints**: <Runtime/language, license, hosting/budget, scale/latency, team constraints>

---

## 1. Executive Recommendation

- **Recommended Option**: **<Candidate A>** (`<version>`, `<license>`) [S1]
- **Why It Wins**: <2-3 concise sentences tying verified capabilities directly to Hard Constraints, citing `[S<n>]`>
- **Why Others Were Not Chosen**:
  - **<Candidate B>**: <Concrete verified dealbreaker or trade-off [S<n>]>
  - **<Candidate C>**: <Concrete verified dealbreaker or trade-off [S<n>]>
- **Revisit Triggers**:
  - Switch to **<Candidate B>** if `<measurable threshold, e.g., dataset exceeds 50M vectors or multi-region active-active becomes required>`.
  - Re-evaluate if `<upstream event, e.g., license changes or Candidate A fails to ship X by YYYY-Q#>`.

---

## 2. Candidate Landscape & Version Pulse

| Candidate | Latest Release (Date) | License | Maintenance Pulse | Primary Source |
| --- | --- | --- | --- | --- |
| **<Candidate A>** | `vX.Y.Z` (YYYY-MM-DD) | MIT | Active (last push YYYY-MM-DD; N open issues) | [S1], [S2] |
| **<Candidate B>** | `vA.B.C` (YYYY-MM-DD) | Apache-2.0 | Active (last push YYYY-MM-DD; N open issues) | [S3], [S4] |

---

## 3. Weighted Comparison Matrix

| Evaluation Axis (Weight) | <Candidate A> | <Candidate B> |
| --- | --- | --- |
| **<Axis 1, e.g., API & Feature Fit (30%)>** | <Verified fact [S1]> | <Verified fact [S3]> |
| **<Axis 2, e.g., Performance / Limits (25%)>** | <Verified metric or `[UNVERIFIED]` [S2]> | <Verified metric or `[UNVERIFIED]` [S4]> |
| **<Axis 3, e.g., Operational & Integration Cost (25%)>** | <Verified fact [S1]> | <Verified fact [S3]> |
| **<Axis 4, e.g., Ecosystem & Maintenance Risk (20%)>** | <Verified fact [S2]> | <Verified fact [S4]> |

---

## 4. Failure Modes & Pitfalls

### <Candidate A> (Recommended — How Could This Hurt Us?)
- **<Pitfall 1>**: <Concrete verified bug/limitation/breaking change and mitigation [S2]>
- **<Pitfall 2>**: <Operational or lock-in trap and mitigation [S5]>

### <Candidate B> (Runner-Up Pitfalls)
- **<Pitfall 1>**: <Concrete verified issue or trade-off [S4]>

---

## 5. Claim Ledger

| Claim ID | Claim | Status | Evidence | Verification Note |
| --- | --- | --- | --- | --- |
| C1 | <Candidate A supports X natively since vX.Y> | VERIFIED | [S1] | Confirmed in official docs for vX.Y |
| C2 | <Candidate B throughput under workload Z> | UNVERIFIED | — | No reproducible benchmark for target payload; requires local spike |
| C3 | <Feature Y behavior under concurrent writes> | CONFLICTING | [S1], [S5] | Docs state safe; open issue #123 reports race condition in vX.Y.Z |

---

## 6. Sources & Evidence Registry

| ID | Tier | Type | Version / Date | Locator |
| --- | --- | --- | --- | --- |
| [S1] | T1 | Official Docs | vX.Y.Z (YYYY-MM-DD) | https://example.com/docs |
| [S2] | T1 | GitHub Repo / Releases | probe_repo.py (YYYY-MM-DD) | https://github.com/org/candidate-a |
| [S3] | T1 | Official Docs | vA.B.C (YYYY-MM-DD) | https://example.org/docs |
| [S4] | T1 | GitHub Repo / Releases | probe_repo.py (YYYY-MM-DD) | https://github.com/org/candidate-b |
| [S5] | T2 | GitHub Issue | Opened YYYY-MM-DD | https://github.com/org/candidate-a/issues/123 |
