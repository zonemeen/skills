---
name: codex-exec
description: >-
  Pure pass-through wrapper that delegates a prompt directly to the local
  OpenAI Codex CLI (`codex exec`) and outputs Codex's raw final response
  verbatim without extra host-side codebase exploration, verification, or
  edits.
disable-model-invocation: true
---

# Codex Exec — Pure Pass-Through via Local Codex CLI

Delegate the user's prompt directly to the local OpenAI Codex CLI (`codex exec`) and return **Codex's raw output verbatim**.

**Strict Pass-Through Rules**:
- Do **NOT** read project source files, author long specs, inspect `git diff`, run tests, or modify repository files yourself.
- Minimize host tool calls and context usage: construct the command, run Codex, read the output file, and return it verbatim.

## 1. Pick the Command & Flags

Pick a short run-specific `<slug>` (e.g., `exec-1539`) so concurrent runs never collide, and use the active workspace root as `<workspace_dir>`.

- **Sandbox policy** (least-privileged match):
  - **Default (edits / tasks)**: `--sandbox workspace-write`
  - **User explicitly asks for read-only / analysis only**: `--sandbox read-only`
  - **User asks for isolated branch / worktree**: add `--worktree`
  - **User explicitly asks for auto-approvals**: use `--approve-for-me` (do **not** combine with `--sandbox`)
  - **Never** use `--dangerously-bypass-approvals-and-sandbox` unless the user explicitly demands it.
- **Optional flags** (only when explicitly requested or clearly needed):
  - `-m <model>` — override Codex model
  - `-p <profile>` — apply a named profile from `~/.codex/`
  - `-i <image_path>` — attach image(s)
  - `--add-dir <dir>` — grant write access to an extra directory outside `<workspace_dir>`
  - `--skip-git-repo-check` — when `<workspace_dir>` is not a Git repo
  - Omit `--ephemeral` by default so `codex exec resume --last` stays available.

### Command Shapes (Direct & Prefix-Matchable; No `$VAR`, `$(...)`, or `&&`)

Redirect verbose progress logs to `/tmp/codex-exec-<slug>.log` (`> /tmp/codex-exec-<slug>.log 2>&1`) so intermediate CLI output never bloats the host agent's context, while keeping the full raw trace on disk if needed:

- **Standard task**:
  ```bash
  codex exec -C <workspace_dir> --sandbox workspace-write -o /tmp/codex-exec-<slug>-last.md "<user's prompt>" > /tmp/codex-exec-<slug>.log 2>&1
  ```
- **Read-only task**:
  ```bash
  codex exec -C <workspace_dir> --sandbox read-only -o /tmp/codex-exec-<slug>-last.md "<user's prompt>" > /tmp/codex-exec-<slug>.log 2>&1
  ```
- **Continue the previous Codex session** (when user asks to resume/follow up on the last run):
  ```bash
  codex exec resume --last -o /tmp/codex-exec-<slug>-last.md "<user's follow-up prompt>" > /tmp/codex-exec-<slug>.log 2>&1
  ```

## 2. Run Codex

In Claude Code, run the command with Bash and use its normal permission and completion handling. The timing, notification, and sandbox-retry fields below apply only in Antigravity. Pass user text as literal input to Codex, preserving shell metacharacters.

- Set `WaitMsBeforeAsync: 10000` and `NotificationTimeoutSeconds: 300` (wait reactively; never poll).
- Because stdout/stderr are redirected to `/tmp/codex-exec-<slug>.log`, if the command exits non-zero, read `/tmp/codex-exec-<slug>.log` to diagnose the failure.
- `codex` needs outbound network access and `~/.codex/` credentials: if `/tmp/codex-exec-<slug>.log` shows a sandbox network or `~/.codex/` permission failure on the first attempt, retry **only the `codex exec` command** with `BypassSandbox: true` keeping the exact same `toolSummary`.

## 3. Return Raw Output Verbatim

1. On exit code `0`, read **only** `/tmp/codex-exec-<slug>-last.md` (do **not** read `/tmp/codex-exec-<slug>.log` unless `-last.md` is missing/empty, the command failed, or `--worktree` was used and `-last.md` omits the created worktree path/branch).
2. Output Codex's response **verbatim** to the user—at most add a single one-line header with the `codex` command run and a clickable link to `/tmp/codex-exec-<slug>.log` for optional trace inspection.
3. Stop immediately without inspecting diffs, running tests, or making unsolicited edits.
