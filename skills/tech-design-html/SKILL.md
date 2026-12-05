---
name: tech-design-html
description: >-
  Draft a 0-to-1 engineering technical design specification or review and upgrade
  an existing draft to a 90+ computer-systems architecture standard, then compile
  it into a polished, offline single-file interactive HTML document with inline
  vector SVG diagrams. Manual slash-command invocation only (/tech-design-html).
disable-model-invocation: true
---

# Tech Design HTML — 90+ 规范级技术方案撰写与单文件 HTML 构建

文中 `ask_question` 和 `read_file` 表示宿主的提问与读图能力。在 Claude Code 中可使用对应工具，或直接在对话中提问。

支持 **双模式** 将需求或草稿打磨为**符合计算机系统设计规范（90+ 分水准）的技术方案**，并编译为**零外链依赖、离线秒开、带内联高清矢量 SVG 图表的单文件交互式 HTML**：
- **模式 A（0→1 从零共创）**：基于一句话想法、PRD 或代码库，经高杠杆决策树访谈与“蓝图冻结闸门”对齐后，从零生成完整架构、接口、建表、容量、安全与运维方案。
- **模式 B（已有草稿评审与重构升级）**：按 5 维百分制诊断草稿短板，补齐 ADR、部署信任边界、容量规划、安全补偿控制与逻辑漏洞，基线化重构为 90+ 规范文档。

---

## 阶段 1：模式判定、对齐与蓝图冻结

### 若为模式 A（0→1 从零撰写）
严格按 [zero-to-one-guide.md](./references/zero-to-one-guide.md) 执行：
1. **先探测上下文**：阅读用户提供的 PRD/文档，若有活跃工作区代码库则先检索真实技术栈、目录、API 约定与建表规范（禁止编造不存在的符号，也不重复询问能直接查到的事实）。
2. **高杠杆决策树访谈**：用 `ask_question` 每次只问 1 题（附 `(Recommended)` 推荐项），仅就尚未明确的维度（范围边界、6–12 月规模、**服务实现语言与核心框架**、技术栈与硬约束、SSOT 与一致性、安全与部署）收敛，通常 3–5 题收口。**若未写明实现语言且无代码库可推断，必须显式发问，严禁自行代入默认语言。**
3. **蓝图冻结闸门（必经）**：正式写长文和画图前，先输出一屏以内的**《架构蓝图确认单》**（核心定位、技术栈、接口清单、表清单、ADR 列表、计划图谱），待用户确认或微调后再进入阶段 2，杜绝大篇幅返工。

### 若为模式 B（已有方案评审 / 重构升级）
1. **先打分诊断**：按 [spec-rubric-and-outline.md](./references/spec-rubric-and-outline.md) 的 5 维百分制给出分数、亮点与核心隐患（逻辑竞态、契约自洽、容量缺失、ADR 缺失、安全缺口等）。
2. **轻量对齐改造口径**：使用 `ask_question` 每次 1 题快速确认尚未明确的改造边界（目标受众、预期规模、逻辑/安全修补力度、历史痕迹整理策略）。

---

## 阶段 2：按 90+ 系统规范撰写完整 Markdown 源稿

严格参照 [spec-rubric-and-outline.md](./references/spec-rubric-and-outline.md) 组织完整源稿 `spec.md`，满足以下硬性质量门禁：

1. **基线纯净度**：正文只呈现当前终态规范；历史演进摘要、废弃说明与迁移脚本（如有）统一归档至文末附录。
2. **一页纸执行摘要（第 0 章）**：开篇 30 秒讲清系统定位、核心约束、规模基线、关键权衡与演进拐点。
3. **强制补齐 4 块 90+ 规范核心内容（按系统形态按需裁剪，不硬造无用章节）**：
   - **物理部署与网络信任边界视图**（部署分区图 + 连通矩阵 + 最小权限授权）。
   - **ADR 架构决策记录**（每条均含“决策背景 → 备选方案对比表 → 选型理由 → 演进拐点”）。
   - **定量容量规划与 SLO/SLA**（QPS/吞吐、连接池或资源预算、1/3 年存储增长预测、P95/P99 延迟、可用性与 RPO/RTO）。
   - **安全威胁分析与补偿控制 + 上线/回滚与故障应急 Runbook**（若因阶段原因简化鉴权或配置托管，必须显式给出补偿控制与下阶段演进条件）。
4. **工程契约零缩水**：完整定义所有对外接口/事件/CLI 的输入输出字段、类型、必填性、错误码（含可重试与调用方动作）、典型示例、数据存储模型（关系型表/NoSQL/缓存/对象存储或内存结构按实际选型编写）、关键状态机与并发幂等矩阵。

**成稿前一致性自检（进入阶段 3 绘图前必查，3 条通用红线）**：
- **跨章节口径一致**：核对部署/接口/流程/容量/安全/风险各章的数字（超时、停服/优雅停机窗口、保留周期）、鉴权头名称及后台任务清单是否前后一致；凡在容量或数据章节提到定期清理/归档任务，必须有明确的执行者认领。
- **重试资源命名防冲突**：凡涉及异步重试并创建带唯一名的外部资源（任务/Job/外部单号等），必须明确携带重试序号后缀（如 `-r{retry}`）或先删旧再建，防止重名冲突。
- **网关信任头防绕过**：凡采用“信任上游网关透传头”作为鉴权或补偿控制，必须同时约束动态签名/mTLS 校验与网络层禁止绕过网关直连服务端口（禁止仅依赖可伪造的静态常量头）。

---

## 阶段 3：绘制统一视觉规范的高清矢量 SVG 图表

参照 [svg-diagram-guidelines.md](./references/svg-diagram-guidelines.md)，在同级 `diagrams/` 目录用 Python 脚本程序化生成清晰、统一色板、无文字重叠的 `.svg` 图表（按需覆盖：整体架构图、物理部署与网络信任边界图、有限状态机图、核心链路时序图、E-R 关系图、发布流程图），并在 `spec.md` 中引用（如 `![图 1  系统整体架构](diagrams/fig01_architecture.svg)`）。

**强制视觉验收**：
- 如本地存在 `rsvg-convert`，将复杂图（架构图、部署拓扑图、ER 图）临时渲染为 PNG 并用 `read_file` 肉眼抽检，确认无文字重叠、无箭头穿字、无边界裁切后再进入编译。

---

## 阶段 4：一键编译为单文件交互式 HTML

运行内置构建器 [md_to_html.py](./scripts/md_to_html.py)。将下面的占位符替换为本文件所在目录的绝对路径（Claude Code 中可用 `${CLAUDE_SKILL_DIR}` 获取）。需要 Python 3 和 Pandoc。

```bash
python3 "<skill-directory>/scripts/md_to_html.py" \
  --input <spec.md绝对路径> \
  --output <目标.html绝对路径> \
  --title "<文档标题>" \
  --subtitle "<副标题>" \
  --version "<基线版本，如 V1.0 BASELINE>" \
  --pills "<逗号分隔顶部标签>"
```

脚本自动完成：Pandoc 编译 Markdown → 本地 `.svg` 自动无损内联并做 ID 命名空间防冲突隔离（`.png` 自动 Base64 内联）→ 注入吸顶滚动目录与目录过滤、亮/暗主题、图表点击放大灯箱、代码一键复制、长表（≥ 8 行）实时筛选及 `@media print` 打印 PDF 样式。

---

## 阶段 5：自动化核验与交付

1. 核验最终 `.html`：确认无外链资源、全部 SVG 已正确内联且 ID 已隔离、无原始 HTML/Markdown 泄漏、关键章节与表/接口编号完整。
2. 输出简洁交付总结与可点击的 `file://` 链接；如用户需要可立即在浏览器中打开预览。
