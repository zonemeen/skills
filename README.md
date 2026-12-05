# zm-skills

四个手动调用的 agent skills，覆盖 Codex 任务委派、代码审查、双模型方案评审和技术设计文档生成。

| Skill | 适用场景 | 运行依赖 |
| --- | --- | --- |
| [codex-exec](skills/codex-exec/SKILL.md) | 把任务交给本机 Codex CLI，原样返回最终答复 | 已登录的 Codex CLI |
| [codex-review](skills/codex-review/SKILL.md) | 审查工作区改动、分支差异、指定提交或设计草稿 | 已登录的 Codex CLI，审查 Git 差异时需要 Git 仓库 |
| [dual-plan](skills/dual-plan/SKILL.md) | 让宿主 agent 和 Codex 各自独立拟定方案，再交叉评审并合成实施计划 | 已登录的 Codex CLI |
| [tech-design-html](skills/tech-design-html/SKILL.md) | 从零撰写或改进技术方案，生成内嵌 SVG 的离线单文件 HTML | Python 3、Pandoc，可选 rsvg-convert |

使用 `codex-exec`、`codex-review` 或 `dual-plan` 时，可以选择 **Claude Code** 或 **Antigravity** 等作为宿主 agent。宿主通过本机已登录的 Codex CLI 调用 Codex。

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

在项目根目录打开终端，按宿主选择一条命令，即可将四个 skill 全部安装到当前项目。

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
  tech-design-html/
    SKILL.md
    references/
    scripts/md_to_html.py
```

[marketplace.json](.claude-plugin/marketplace.json) 定义 marketplace 名称和插件条目。`source: "./"` 让 Claude Code 从仓库根目录加载整个插件。skills CLI 可以直接从各目录的 `SKILL.md` 读取名称和说明。

## 许可证

[MIT](LICENSE)
