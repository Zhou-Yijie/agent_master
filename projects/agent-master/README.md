---
id: "agent-master"
title: "agent_master 个人 Agent 工作区"
status: "active"
created: "2026-12-06"
updated: "2026-12-06"
tags: ["workspace", "agent", "tooling"]
repo: "https://github.com/Zhou-Yijie/agent_master"
related_knowledge: ["kb-dsh-skill-discovery", "kb-cli-path-containment"]
---

# agent_master 个人 Agent 工作区

## 目标

把 `agent_master` 长期维护成个人 Agent 的控制面：任务有记忆、项目有归属、知识可晋升、技能可复用、第三方源码只留指针。

## 当前里程碑

v0.2：`projects/` 项目层、项目闸门、任务 `work/` 已落地；只有项目任务的经验可晋升到 `knowledge/`；提交时只带核心代码，保持仓库轻量。

## 范围

- 做：工作区结构、规则、工具、模板、知识/技能沉淀、DSH 接入。
- 不做：具体业务项目的长期代码（放独立仓库或任务 `work/` 孵化）。

## 关键决策

| 日期 | 决策 | 理由 | 状态 |
|---|---|---|---|
| 2026-12-06 | `git_codes` 用 manifest 指针而非默认 submodule | 保留“超链接”语义，降低日常摩擦 | confirmed |
| 2026-12-06 | `skills/` 通过 `.dsh/skills -> ../skills` 接入 DSH | DSH 只扫描 `.dsh/skills`，且不递归 | confirmed |
| 2026-12-06 | 任务共用一个 DSH workspace | 避免写 `knowledge/` 等目录时触发沙箱外审批 | confirmed |
| 2026-12-06 | 引入 `projects/` 作为知识晋升闸门 | 临时任务结论局部化，避免全局知识注水 | confirmed |
| 2026-12-06 | 代码在任务 `work/` 孵化，只提交核心 | 防止 agent_master 因业务代码膨胀 | confirmed |

## 任务

> 任务归属由任务卡的 `project` 字段决定；用 `tools/am.py project show agent-master` 查看当前任务。

- `2026-12-06-agent-master-bootstrap`：搭建 v0.1 框架、v0.2 项目层与知识闸门。

## 代码位置

- 工作区自身：本仓库（`tools/am.py`、模板、文档）。
- 业务项目：独立仓库；孵化期代码放对应任务的 `work/`，毕业后迁出。

## 关联资料

- 知识：[`kb-dsh-skill-discovery`](../../knowledge/dsh-skill-discovery.md)、[`kb-cli-path-containment`](../../knowledge/cli-path-containment.md)
- 设计：[`docs/architecture.md`](../../docs/architecture.md)
- 任务：[`2026-12-06-agent-master-bootstrap`](../../agentic_works/2026-12-06-agent-master-bootstrap/README.md)