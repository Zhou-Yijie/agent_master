# knowledge：跨任务的知识

这里放**以后还会用到、能独立读懂、有证据**的判断。它不是日志，也不是文档搬运站。

## 什么该放进来

- 一个被验证过的技术判断（“为什么 X 在这个场景下比 Y 稳”）
- 一个可复用的方法（“排查这类超时的固定顺序”）
- 一个踩过的坑（“这样做会在 macOS 上静默失败”）
- 一个影响后续决策的取舍（“为什么选 manifest 而不是 submodule”）
- 一份外部资料的浓缩索引（“这份规范里真正要紧的三条”）

## 什么不该放进来

- 只对当前任务有意义的进度细节 → 放任务 `memory/`
- 完整对话、大段日志、一次性命令输出 → 放任务 `notes/` 或 `artifacts/`
- 没有验证的猜测 → 先留任务 `open-questions.md`
- 密钥、客户数据、未公开材料 → 不入库
- 别人仓库的整段文档 → 给链接 + 你的理解，不复制

## 类型

| `type` | 用途 | 例子 |
|---|---|---|
| `principle` | 稳定的原则/规律 | “先做可逆决策，再做不可逆决策” |
| `technique` | 可复用的技术手法 | “用软链接把 `skills/` 接入 DSH” |
| `pitfall` | 坑与反模式 | “`skills/` 根放 README 会被当成技能” |
| `decision` | 有上下文的取舍 | “git_codes 默认用 manifest 指针” |
| `reference` | 外部资料的浓缩索引 | “DSH 技能发现规则的三个要点” |
| `checklist` | 可勾选的固定检查 | “任务收尾检查清单” |

## 文件格式

文件名：`<kebab-slug>.md`，与 frontmatter 的 `id` 对应（`kb-<slug>`）。

```yaml
---
id: kb-dsh-skill-discovery
title: "DSH 只发现 .dsh/skills 与 .agents/skills，且不递归扫描"
type: technique
status: active
project: "my-project"
tags: [dsh, skills, workspace]
source_work: "2026-12-06-agent-master-bootstrap"
created: 2026-12-06
updated: 2026-12-06
confidence: high
---
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | `kb-<slug>`，全局唯一 |
| `title` | 是 | **写成一句结论**，不是主题词 |
| `type` | 是 | 上表六类 |
| `status` | 是 | `draft` / `active` / `deprecated` |
| `project` | 是 | 归属的 `projects/` 项目 slug；只有项目任务的结论可晋升 |
| `tags` | 否 | 小写、短、少而准（3–6 个） |
| `source_work` | 是 | 来源任务目录名；该任务必须已归入同一项目 |
| `created` / `updated` | 是 | `YYYY-MM-DD` |
| `confidence` | 否 | `low` / `medium` / `high` |

正文用 [`_template.md`](_template.md)：一句话结论 → 背景 → 证据 → 适用条件 → 怎么用 → 风险/例外 → 相关。

## 状态与修订

- `draft`：有雏形，证据不足，暂不作为决策依据。
- `active`：可被引用；修改时更新 `updated`，不要偷偷改结论。
- `deprecated`：被新条目取代或已过时；正文顶部写“被 `kb-xxx` 取代”，**不删除**，保留历史。

修订原则：

- 结论变化大 → 新建一条，旧条目标 `superseded`（在正文写清），`status: deprecated`；
- 只是补充证据/例子 → 原地更新，`updated` 改日期；
- 发现重复 → 合并到更完整的一条，另一条标 `deprecated` 并互链。

## 晋升门槛（项目 + 五问）

**先决条件：任务已归入 `projects/`。** 没有 `project` 的临时任务，结论只能留在任务 `memory/`，不得写入 `knowledge/`。要晋升，先建项目并 `project link`。

从项目任务的 `conclusions.md` 晋升前，逐条回答：

1. **可复用吗？** 换个任务还用得上吗？
2. **有证据吗？** 代码、实验、文档、链接，至少一个。
3. **能独立读懂吗？** 不依赖聊天上下文和“当时那个文件”。
4. **能公开吗？** 不含密钥、隐私、内部未公开信息。
5. **搜过了吗？** `knowledge/` 里没有重复；有就更新旧的。

项目 + 五问全过才写；否则留在任务里。外部资料也挂到项目下的研究任务，不单独漂在全局。

## 写法

- **标题即结论**：`DSH 只发现 .dsh/skills…` 好过 `DSH 技能机制`。
- **一页一结论**：一篇只回答一个问题；复杂主题拆成多条并互链。
- **先给答案**：正文第一段就是可执行的结论，背景放后面。
- **写清适用边界**：什么情况下不适用，比“万能最佳实践”更有价值。
- **证据可追溯**：文件路径、commit、命令输出摘要、外部链接。
- **给未来的自己写**：假设读者不知道当时的任务。

## 操作

```bash
tools/am.py kb new <slug> --title "一句结论" --type technique --tags a,b --source <task>
tools/am.py kb list
tools/am.py index        # 重建 projects/、agentic_works/、knowledge/ 三个索引
tools/am.py check        # 校验 frontmatter / id 唯一 / 项目归属 / 来源任务 / 索引是否过期
```

`--source` 必须是已归入项目的任务；工具会从任务卡推导 `project`，不需要手填。临时任务会直接拒绝。

`knowledge/INDEX.md` 是生成物，不要手改。任务 `conclusions.md` 中引用知识时写相对路径，例如 `[kb-dsh-skill-discovery](dsh-skill-discovery.md)`。

## 回顾节奏（建议）

- 每完成 3–5 个任务：扫一遍 `INDEX.md`，合并重复、废弃过时、补证据。
- 每季度：挑 10 条 `active` 问“还在用吗？”，不用就 `deprecated`。
- 知识不是越多越好；**能被检索到、被引用、被验证**才算资产。
