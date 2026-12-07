---
name: eval-skill
description: Evaluate and improve an agent skill on representative tasks. Use when comparing skill revisions, checking whether instructions change behavior, or diagnosing quality, cost, and repeatability.
disable-model-invocation: true
---

# Evaluate and improve a skill

Start with the outcome the user cares about. A well-written prompt or single demo is not evidence that an instruction works. Scale the design to the change: skip full evals for mechanical fixes, and run only the controls that can change the keep/revert decision.

## Hard rules (blinding and isolation)

- **No same-session self-evaluation.** Run every candidate in a fresh directory and isolated session, and run judges in separate sessions. If the host cannot launch isolated runs or an independent judge, stop and report the limitation (or explicitly downgrade to deterministic checks plus human review) instead of role-playing both sides in one context.
- **No observer-effect leakage.** Never include `eval`, `test`, `judge`, `experiment`, `rubric`, `score`, `compare`, `benchmark`, `candidate`, or `arena` in any directory path, filename, branch, or prompt visible to the executing agent. Use realistic project-shaped names.
- **Organic prompts only.** Send an ordinary user request. Never mention competing variants or ask the agent to report which skills, rules, or files it followed; grade adherence from traces and output shape, not self-report.
- **Zero contamination.** Keep answer keys, rubrics, sibling variants, revealing git history, and other run outputs outside the executing agent's workspace. Never expose model or variant names to judges.

## 1. Align, design, and preregister

1. **Align in your own words before launching runs (default gate).** First inspect the target `SKILL.md` (and any referenced eval history or diffs) silently to ground the design in actual instructions. Then present a concise one-screen alignment check (in the user's language) covering: (a) the exact behavior change or failure mode being evaluated and what would flip the keep/revert decision (restated in plain language—do not parrot the prompt verbatim), (b) scope boundaries and what is explicitly out of scope, and (c) 1–3 working assumptions (smallest decisive control design, pass threshold, cost/run budget). Wait for user confirmation or correction in chat (use a multiple-choice question tool only for crisp discrete choices) before spinning up isolated runs or judges. Skip pausing **only** if the user explicitly asks to run without confirmation or the session is non-interactive; in that case, record this restatement and assumptions at the top of the preregistration record.
2. **Freeze the decision and controls.** Before running, record the confirmed goal/assumptions, skill version, variants, tasks, pass criteria, exclusion rules, and promotion threshold. Compare revision vs. original, or skill enabled vs. disabled on identical `(task, model)` cells. For multi-part edits, run an ablation (minimal subset or leave-one-out) so dead clauses do not ride along. Fix host agent, execution model, reasoning effort, tools, and environment; vary only the factor under study.
3. **Sample real work and negative controls.** Draw sanitized cases from recurring tasks or past sessions. Include typical successes, known failures, and at least one negative-control case where the skill could over-trigger, bloat unrelated work, or raise a false positive. Reserve fresh held-out cases for post-revision testing.
4. **Define checks before running.** Specify user input, expected deliverable, permitted side effects, and binary yes/no checks split into observable process criteria (e.g., files read or commands run in the trace, never private reasoning) and outcome criteria (final files, diffs, test results, exit codes). Write a 3–6 criterion rubric only for subjective qualities. If cost matters, set a quality floor in advance and track tokens, wall-clock time, or tool calls.
5. **Pilot baseline once.** Run the baseline once before scaling up to catch ceiling effects (already passes without help) or floor effects (broken or unsolvable task).

## 2. Run and score

- **Repeat when variance can flip the verdict.** Run `k >= 2` independent trials per `(task, variant)` cell when stochasticity matters; report spread or `pass^k`, and treat differences inside run-to-run noise as inconclusive. Account for every assigned run—report intention-to-treat totals over all assigned runs before any per-protocol breakdown.
- **Verify adherence from traces, not self-report.** Save final artifacts and tool/session traces. Confirm which skill version loaded, whether the intended executor ran, and that control runs never accessed the skill or sibling variants. Distinguish task failures, infrastructure failures, and cases with insufficient evidence.
- **Run deterministic checks first, then blind-judge.** Skip LLM judges when deterministic checks decide the outcome. Otherwise give judges only the task, anonymized artifacts, and check results. Prefer two independent judges from different model families (at minimum a different model family from the executor) and require cited evidence for every verdict.
- **Cancel pairwise biases.** For A/B comparisons, use anonymous labels and run both presentation orders (A-then-B and B-then-A), counting order flips as ties. Check whether winners are simply longer (verbosity bias). Preserve disagreements and read the artifacts end to end yourself to resolve them.

## 3. Revise using the evidence

Trace repeated failures to the decision that produced them and test the smallest edit that fixes it. Replace scattered bug-specific reminders with one clear verification rule; remove steps the model already performs reliably or move rarely needed detail into on-demand references.

Rerun original and revised skills on the same cases, then test both on the held-out cases. Keep the original when gains are inconclusive or regressions outweigh improvements. Before finalizing, separate genuine general clarifications (keep in the main skill) from workarounds for one model's quirks (isolate in a model-specific note or branch so future models start from a clean trunk).

## 4. Deliverable

Report:
- **Setup & completeness:** skill versions/commits, host, execution and judge models, reasoning settings, environment, and which tasks, runs, and judgments actually completed.
- **Criteria:** deterministic checks and subjective rubric used.
- **Results:** raw counts (`passes / total`, intention-to-treat first, plus spread when `k >= 2`), failure examples, cost/latency metrics, and judge disagreements with your own artifact-backed synthesis.
- **Blinded pairs (when prose or judgment matters):** anonymized baseline-vs-variant output pairs so the user can judge quality directly.
- **Recommendation:** keep/promote, trim, or revert, with concrete next cases if follow-up is needed.
