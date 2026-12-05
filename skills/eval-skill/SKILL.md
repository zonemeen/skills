---
name: eval-skill
description: Evaluate and improve an agent skill on representative tasks. Use when comparing skill revisions, checking whether instructions change behavior, or diagnosing quality, cost, and repeatability.
disable-model-invocation: true
---

# Evaluate and improve a skill

Start with the outcome the user cares about. For a code review skill, test whether it catches a known regression and whether it raises a false alarm on a correct change. A well-written prompt or a single successful demo provides little evidence that a particular instruction helped.

## Design the evaluation

1. **Define the decision.** To assess the current version, record the tasks, skill version, and pass criteria. To evaluate a revision, compare it with the original. To measure the skill's contribution, compare runs with it enabled and disabled. Record the host agent, execution model, reasoning effort, tools, and environment. Vary only the factor under study.
2. **Sample real work.** Draw cases from recurring tasks or past sessions you have permission to use. Remove private details. Include a typical success, a known failure, and a case where the skill might trigger unnecessarily or report a false positive. Reserve fresh cases for testing after revision.
3. **Set the criteria before running.** Specify the user input, expected deliverable, permitted side effects, and observable signs of success. Check file contents, test results, and exit codes directly. Use a short rubric for subjective qualities such as judgment or readability. If cost matters, set a minimum acceptable quality level in advance and track tokens, elapsed time, or tool calls.

## Run and score the tasks

- Give each variant the same task, starting files, and permissions. Use a fresh directory and session for every run. Give the executing agent an ordinary user request. Keep answer keys, judging rubrics, and competing variants outside its workspace. Account for every assigned run, including failures and retries.
- Save the final artifacts and enough tool evidence to verify what happened. Check which skill version the host loaded, whether it called the intended executor, and whether a control run had access to the skill under test. Distinguish task failures, infrastructure failures, and cases with insufficient evidence.
- Run objective checks first. Give judges the task, anonymized artifacts, and check results. When using two judges, choose different model families and have them score independently. Ask each judge to cite specific evidence. For A/B comparisons, use anonymous labels and randomize presentation order. If order appears to affect the verdict, reverse it and score again. Preserve disagreements and inspect the artifacts to resolve them.
- Report passes out of total runs for each task, along with failure examples, costs, and judge disagreements. Use raw counts for small samples. Name the execution and judge models and their reasoning settings. State which tasks, runs, and judgments actually finished.

## Revise using the evidence

Trace repeated failures to the decision that produced them and try the smallest change that addresses it. For example, several bug-specific reminders might reduce to one instruction to verify a critical assumption before implementation. Remove steps the model already performs reliably, or move rarely needed detail into a reference it can load on demand.

Rerun the original and revised skills on the same cases, then test both on the held-out cases. Record regressions, constraints each version missed, and any cost savings. Keep the original when the evidence is inconclusive. Deliver the reproduction settings, evidence for each result, and a recommendation to keep, trim, or revert the change.

For automated candidate revisions, Microsoft's SkillOpt offers one approach. Hold the execution model fixed and have a separate model propose small edits from run traces. Use a validation set to select revisions and reserve a separate held-out set for the final report. [Microsoft Research's SkillOpt](https://github.com/microsoft/SkillOpt)

Lauren Tan and Matt Palmer discuss ablations, token costs, and cross-model judging in the interview. The pstack playbook describes how to run a blinded comparison. [Interview at 24:13](https://www.youtube.com/watch?v=wyM8cSv85hk&t=1453s) · [Cross-model judging at 26:58](https://www.youtube.com/watch?v=wyM8cSv85hk&t=1618s) · [pstack evaluation playbook](https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-mode/playbooks/eval.md)
