# zm-skills

六个 agent skills，覆盖 Codex 任务委派、代码审查、双模型方案评审、技术设计文档生成、一手信源技术预研和 skill 评测。

| Skill | 适用场景 | 运行依赖 |
| --- | --- | --- |
| [codex-exec](skills/codex-exec/SKILL.md) | 把任务交给本机 Codex CLI，原样返回最终答复 | 已登录的 Codex CLI |
| [codex-review](skills/codex-review/SKILL.md) | 审查工作区改动、分支差异、指定提交或设计草稿 | 已登录的 Codex CLI，审查 Git 差异时需要 Git 仓库 |
| [dual-plan](skills/dual-plan/SKILL.md) | 让宿主 agent 和 Codex 各自独立拟定方案，再交叉评审并合成实施计划 | 已登录的 Codex CLI |
| [tech-design-html](skills/tech-design-html/SKILL.md) | 从零撰写或改进技术方案，生成内嵌 SVG 的离线单文件 HTML（非 Codex 宿主下支持可选 Codex 只读红队审校） | Python 3、Pandoc，可选 rsvg-convert、可选已登录的 Codex CLI |
| [tech-presearch](skills/tech-presearch/SKILL.md) | 一手信源核验驱动的技术预研与方案选型，含日期/版本锚定、主张账本、反面踩坑审计与确定性防幻觉校验 | Python 3（仅标准库），可选 `gh` CLI、Context7 / DeepWiki / Grep MCP |
| [eval-skill](skills/eval-skill/SKILL.md) | 用真实任务和可核验的产物评测或对比 skill，再依据失败案例改写、精简和复测 | 任务所需的执行环境；做跨模型评审时需要相应评委 |

使用 `codex-exec`、`codex-review` 或 `dual-plan` 时，可以选择 **Claude Code** 或 **Antigravity** 等作为宿主 agent。宿主通过本机已登录的 Codex CLI 调用 Codex。

## Skill 评测

`eval-skill` 用于给现有 skill 设计验收任务、比较改写前后的产物，并根据失败案例决定要保留或删减哪些指令。例如，在 Claude Code 中可输入 `/zm-skills:eval-skill`，再指定待测 skill 和关心的结果。

以下记录覆盖初版的 `codex-exec`、`codex-review`、`dual-plan` 和 `tech-design-html`。

Evaluated with `antigravity` (Gemini 4 Neon high) and Codex (gpt-6.2-astra high) judges over 7 tasks x 2 runs.

14 次运行中，12 次获两位评委一致通过。其余 2 次都来自技术方案短评任务，Gemini 判为通过，Codex 判为部分通过。[逐项报告与改进建议](evals/2026-12-05-original-four/report.md)

同步英文版 `tech-design-html` 后，用同一组 7 个任务各复测 1 次。6 项获双评委一致通过，草稿短评仍是 Gemini 通过、Codex 部分通过。[本地版本复测与历史对照](evals/2026-12-05-english-rerun/report.md)

在 `6c8b60b` 上复测，四个原有 skills 的 7 项任务中，5 项获双评委一致通过。双方案规划和草稿短评均为 Gemini 通过、Codex 部分通过。另对有改动的 `eval-skill` 做了两组新旧版盲测，同一案例上均未分出一致胜者。[本轮报告与匿名答卷](evals/2026-12-05-6c8b60b/report.md)

针对 `dual-plan` 单独增加了 API 兼容性用例。两轮独立规划都保留了数字与同形字符串的路由差异，均获 Gemini 和 Codex 通过。两份方案给出的验收断言也都检出了三类回归。[D2 正式盲评报告](evals/dual-plan-api-compatibility/2026-12-06/report.md)

## 在 Claude Code 安装

在 Claude Code 会话里逐行运行：

```text
/plugin marketplace add zonemeen/skills
/plugin install zm-skills@zm-skills
```

安装后运行 `/reload-plugins` 或重开会话。例如，输入 `/zm-skills:codex-review` 审查当前改动，或输入 `/zm-skills:tech-design-html` 起草技术方案。

获取上游更新：

```text
/plugin marketplace update zm-skills
```

需要单独更新已安装的插件时，可在终端运行 `claude plugin update zm-skills@zm-skills`。本仓库按 Git 提交分发更新。

## 通过 skills CLI 安装

在目标项目的终端运行以下命令，然后选择需要的 skills 和宿主：

```sh
npx skills add zonemeen/skills
```

使用 pnpm 的等价命令是 `pnpm dlx skills add zonemeen/skills`。可以用 `--list` 只查看可用项目，或用 `--skill tech-design-html` 只选一个 skill。两个安装渠道任选其一即可。

### Antigravity、Cursor 和 Codex

在项目根目录打开终端，按宿主选择一条命令，即可将全部 skill 安装到当前项目。

| 宿主 | 安装命令 |
| --- | --- |
| Antigravity | `pnpm dlx skills add zonemeen/skills --agent antigravity --skill '*' -y` |
| Cursor | `pnpm dlx skills add zonemeen/skills --agent cursor --skill '*' -y` |
| Codex | `pnpm dlx skills add zonemeen/skills --agent codex --skill '*' -y` |

三者都能读取项目的 `.agents/skills/`。如果在同一项目中切换宿主，安装一次即可。

## 从本地目录试用

在本仓库根目录运行：

```sh
claude plugin marketplace add .
claude plugin install zm-skills@zm-skills
```

也可以在目标项目中运行 `pnpm dlx skills add "/本仓库的绝对路径" --list` 检查发现结果。

## 仓库结构

```text
.claude-plugin/
  marketplace.json
skills/
  codex-exec/SKILL.md
  codex-review/SKILL.md
  dual-plan/SKILL.md
  eval-skill/SKILL.md
  tech-design-html/
    SKILL.md
    references/
    scripts/
      md_to_html.py
      codex_redteam.py
  tech-presearch/
    SKILL.md
    references/
      source-routing-and-rubric.md
      report-template.md
    scripts/
      probe_repo.py
      lint_research.py
```

[marketplace.json](.claude-plugin/marketplace.json) 定义 marketplace 名称和插件条目。`source: "./"` 让 Claude Code 从仓库根目录加载整个插件。skills CLI 可以直接从各目录的 `SKILL.md` 读取名称和说明。

## 许可证

[MIT](LICENSE)
