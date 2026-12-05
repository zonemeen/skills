---
name: codex-review
description: >-
  Pure pass-through wrapper that runs the local OpenAI Codex CLI
  (`codex exec review` or read-only `codex exec`) and outputs Codex's raw
  review verbatim without extra host-side verification or code edits.
disable-model-invocation: true
---

# Codex Review — Pure Pass-Through via Local Codex CLI

Run an independent code or plan review using the local OpenAI Codex CLI and return **Codex's raw review output verbatim**.

**Strict Pass-Through Rules**:
- Do **NOT** read project source files to double-check, filter, rewrite, or summarize Codex's findings.
- Do **NOT** modify any repository files.
- Minimize host tool calls and context usage: determine the command, execute Codex, read the output file, and return it verbatim.

## 1. Pick the Command

Pick a short run-specific `<slug>` (e.g., `rev-1538`) so concurrent runs never overwrite each other. Only inspect `git status -s` if the user gave no scope and you need to confirm whether uncommitted changes exist.

Redirect verbose progress logs to `/tmp/codex-review-<slug>.log` (`> /tmp/codex-review-<slug>.log 2>&1`) so intermediate CLI output never bloats the host agent's context, while keeping the full raw trace on disk if needed:

1. **Uncommitted changes** (default when user gives no scope):
   ```bash
   codex exec review --uncommitted --ephemeral -o /tmp/codex-review-<slug>-last.md > /tmp/codex-review-<slug>.log 2>&1
   ```
2. **Branch diff against a base branch** (e.g., user mentions `main` or PR diff):
   ```bash
   codex exec review --base <branch> --ephemeral -o /tmp/codex-review-<slug>-last.md > /tmp/codex-review-<slug>.log 2>&1
   ```
3. **Specific commit** (e.g., user provides a commit SHA or `HEAD`):
   ```bash
   codex exec review --commit <sha> --ephemeral -o /tmp/codex-review-<slug>-last.md > /tmp/codex-review-<slug>.log 2>&1
   ```
4. **Custom review focus, specific files, design doc, or non-Git directory**:
   ```bash
   codex exec -C <workspace_dir> --sandbox read-only --ephemeral -o /tmp/codex-review-<slug>-last.md "<user's review instructions>" > /tmp/codex-review-<slug>.log 2>&1
   ```
   *(Add `--skip-git-repo-check` if not inside a Git repository; add `-m <model>` only if the user specifies a model.)*

> **CLI Note**: Do not combine `--uncommitted` / `--base` / `--commit` with a positional `[PROMPT]` on `codex exec review`; whenever the user supplies custom focus instructions, use option 4 (`codex exec --sandbox read-only`).

## 2. Run Codex

In Claude Code, run the command with Bash and use its normal permission and completion handling. The timing, notification, and sandbox-retry fields below apply only in Antigravity. Pass user text as literal input to Codex, preserving shell metacharacters.

Run the chosen `codex` command directly (no shell wrappers, `$VAR`, `$(...)`, or `&&`):

- Set `WaitMsBeforeAsync: 10000` and `NotificationTimeoutSeconds: 240` (wait reactively; never poll).
- Because stdout/stderr are redirected to `/tmp/codex-review-<slug>.log`, if the command exits non-zero, read `/tmp/codex-review-<slug>.log` to diagnose the failure.
- `codex` needs outbound network access and `~/.codex/` credentials: if `/tmp/codex-review-<slug>.log` shows a sandbox network or `~/.codex/` permission failure on the first attempt, retry **only the `codex` command** with `BypassSandbox: true` keeping the exact same `toolSummary`.

## 3. Return Raw Output Verbatim

1. On exit code `0`, read **only** `/tmp/codex-review-<slug>-last.md` (do **not** read `/tmp/codex-review-<slug>.log` unless `-last.md` is missing/empty or the command exited non-zero).
2. Output Codex's review **verbatim** to the user—at most add a single one-line header with the `codex` command run and a clickable link to `/tmp/codex-review-<slug>.log` for optional trace inspection.
3. Stop immediately without reading source files or proposing unsolicited edits.
