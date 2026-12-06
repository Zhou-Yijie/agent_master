---
id: "2026-12-06-agent-master-bootstrap"
title: "构建 agent_master 个人 Agent 工作区框架"
status: "active"
created: "2026-12-06"
updated: "2026-12-06"
tags: ["workspace", "framework", "dsh"]
related_knowledge: ["kb-dsh-skill-discovery", "kb-cli-path-containment"]
related_git_codes: []
related_tasks: []
claims: []
project: "agent-master"
---

# 构建 agent_master 个人 Agent 工作区框架

## 目标

把空的 `agent_master` 仓库落成一个可日常使用的个人 Agent 控制面：项目、任务、知识、技能、源码指针有明确边界；项目是知识晋升闸门；项目记忆不依赖会话存活；常用操作可重复执行；并能在 DSH 中真正加载到技能。

## 背景与约束

- 仓库原本只有一个 `README.md`，无 `.gitignore`、无目录约束。
- 用户希望：
  - `git_codes/` 存本地第三方源码，但提交主仓库时不带源码，用“类似超链接”的方式；
  - `skills/` 存可复用脚本/技能手册；
  - `knowledge/` 沉淀后续项目形成的知识与经验；
  - `agentic_works/` 每个任务一个文件夹，有独立项目记忆（每轮对话/行为总结、阶段结论），重要结论可上升至 `knowledge/`。
  - 项目包含多个任务；只有归入项目的任务，其结论才有资格进 `knowledge/`。
  - 业务代码可放任务 `work/` 孵化，但主仓库只带核心代码。
- 运行环境：macOS，DSH 作为主要 Agent 运行时，GitHub 远程仓库。
- 约束：不引入重依赖；不默认使用 submodule；不把密钥/大文件带入仓库；不自动 push。

## 范围

- 做：
  - 根入口、`AGENTS.md` 硬规则、`.gitignore`/`.gitattributes`；
  - `projects/`、`agentic_works/`、`knowledge/`、`skills/`、`git_codes/` 的 README、模板与索引；
  - `tools/am.py`（项目、任务、日志、状态、知识、源码指针、索引、体检）；
  - `.dsh/skills -> ../skills` 技能桥接；
  - 首个真实任务（本目录）、首条知识（`kb-dsh-skill-discovery`）与项目层 v0.2；
  - 设计文档与取舍说明。
- 不做：
  - 具体业务项目代码；
  - 复杂知识图谱/向量检索；
  - DSH 插件或 GUI；
  - submodule 默认化、自动推送、跨机同步。

## 验收标准

- [x] `projects/` 与四个资产目录存在，各自 README 说明“放什么/不放什么/怎么用”
- [x] `git_codes/` 只跟踪 `README.md` 与 `manifest.json`，克隆内容被忽略
- [x] `skills/` 内容通过 `.dsh/skills` 被 DSH 发现（当前会话已出现 `agent-master-ops`）
- [x] `tools/am.py new/log/status/kb/link/index/check` 可用
- [x] 本任务由 `am.py new` 创建，记忆骨架齐全
- [x] `projects/INDEX.md`、`agentic_works/INDEX.md`、`knowledge/INDEX.md` 可重建且不过期
- [x] `tools/am.py check` 无错误
- [x] `docs/architecture.md` 与 `docs/skills.md` 解释关键取舍
- [x] 无密钥/私密内容入库
- [x] 框架已本地提交（最新 `97d5809`）
- [ ] 已 push 到 origin（等待 GitHub 凭据：PAT 或授权 SSH key）
- [x] `projects/` 项目层可用：项目卡、任务归属、项目索引
- [x] 知识闸门生效：临时任务 `kb new` 被拒，项目任务可晋升；已有知识迁移到 `agent-master`
- [x] 任务模板含 `work/` 与 `.gitignore`；`check` 提示 work 体积

## 计划

1. 调研 DSH 的 workspace、AGENTS.md、skills 发现规则。
2. 设计目录、记忆协议、知识晋升门槛、源码指针模型。
3. 写根入口、规则、目录说明、模板与工具。
4. 打通 DSH 技能桥接，跑通建任务/记日志/晋升知识/索引/体检。
5. 独立评审，补充改进项。
6. 按用户确认实现 `projects/` 项目层、知识闸门、任务 `work/`。
7. 回归测试并推送 origin。

## 关键决策

| 日期 | 决策 | 理由 | 状态 |
|---|---|---|---|
| 2026-12-06 | `git_codes` 默认用 manifest 指针，不用 submodule | 保留“超链接”语义，同时避免 submodule 日常摩擦 | confirmed |
| 2026-12-06 | `skills/` 为规范目录，`.dsh/skills` 为相对软链接 | DSH 只扫描 `.dsh/skills`；保留顶层直觉目录 | confirmed |
| 2026-12-06 | 所有任务共用仓库根 DSH workspace | 避免写 `knowledge/` 等目录时触发沙箱外审批 | confirmed |
| 2026-12-06 | journal 追加 + conclusions 收敛 + knowledge 晋升门槛 | 过程可追溯，知识不注水 | confirmed |
| 2026-12-06 | 索引由 `am.py index` 生成 | 避免手写索引过期 | confirmed |
| 2026-12-06 | 引入 `projects/` 作为知识晋升闸门 | 临时任务结论局部化，避免全局知识注水 | confirmed |
| 2026-12-06 | 业务代码在任务 `work/` 孵化，只提交核心 | 防止 agent_master 因业务代码膨胀 | confirmed |
| 2026-12-06 | 暂不默认 `git push` | 个人仓库也需人工确认 | confirmed |

## 交接提示

- 当前焦点：v0.2 项目层、知识闸门、`work/` 已落盘；做回归与推送。
- 下一步：推送 origin；后续按“周回顾/任务毕业/检索/工具测试”演进。
- 阻塞：无。

## 关联资料

- 项目：[`agent-master`](../../projects/agent-master/README.md)
- 知识：[`kb-dsh-skill-discovery`](../../knowledge/dsh-skill-discovery.md)、[`kb-cli-path-containment`](../../knowledge/cli-path-containment.md)
- 设计：[`docs/architecture.md`](../../docs/architecture.md)、[`docs/skills.md`](../../docs/skills.md)
- 工具：[`tools/README.md`](../../tools/README.md)
- 源码清单：[`git_codes/manifest.json`](../../git_codes/manifest.json)