# agent_master

个人 Agent 工作区的**控制面**：把散落的任务、源码、技能和经验，收拢成一个可被 Agent 读写、可被 Git 版本化、跨会话可恢复的工作台。

> **任务进 `agentic_works/`，经验进 `knowledge/`，可复用动作进 `skills/`，第三方源码只留指针在 `git_codes/`。**

## 目录地图

| 路径 | 作用 | 入库内容 |
|---|---|---|
| [`agentic_works/`](agentic_works/README.md) | 每个任务一个独立文件夹：任务卡 + 项目记忆 + 笔记 + 产物 | 是（记忆/结论/小产物） |
| [`knowledge/`](knowledge/README.md) | 跨任务沉淀的原则、技术、坑、决策 | 是 |
| `skills/` | 可复用技能包（`SKILL.md` + `scripts/` + `references/`） | 是 |
| [`git_codes/`](git_codes/README.md) | 第三方源码的“超链接表”与本地克隆 | 只提交 `manifest.json` 与说明 |
| [`tools/`](tools/README.md) | 工作区自身工具（`am.py`） | 是 |
| [`docs/`](docs/architecture.md) | 设计说明、技能接入、长期演进 | 是 |
| `AGENTS.md` | 给 Agent 的强制操作规则（每次会话自动加载） | 是 |
| `private/`、`scratch/` | 私人资料 / 临时文件（已忽略，按需创建） | 否 |

## 3 分钟上手

```bash
# 1. 开一个新任务：创建任务卡 + memory/ + notes/ + artifacts/
tools/am.py new --slug refactor-demo --title "重构 demo 服务"

# 2. 看活跃任务、重建索引
tools/am.py list
tools/am.py index

# 3. 体检：结构、技能、索引、密钥、软链接
tools/am.py check
```

在 DSH 里把**仓库根目录**作为 workspace 打开即可：

- 根目录 `AGENTS.md` 会自动注入到每次会话；
- `skills/` 通过 `.dsh/skills -> ../skills` 软链接被 DSH 发现（原因见 [`docs/skills.md`](docs/skills.md)）。

## 三个核心区分

| 层 | 回答的问题 | 生命周期 | 载体 |
|---|---|---|---|
| 任务态 `agentic_works/` | 这件事现在做到哪了？ | 会结束、会归档 | 任务卡 + journal + conclusions |
| 知识 `knowledge/` | 以后遇到类似问题，我该知道什么？ | 长期，可修订/废弃 | 一篇一个结论 |
| 技能 `skills/` | 以后遇到类似问题，我该怎么做？ | 长期，可版本化 | 可执行流程 + 脚本 |

> 记忆独立于会话：DSH 会话历史会压缩、归档，不会一直留在上下文里；任务目录里的 `memory/` 才是可提交、可交接的项目记忆。

## 日常工作流

1. **接题**：在 `agentic_works/` 找到任务；没有就 `am.py new`。
2. **推进**：每轮有实质进展，向 `memory/journal.md` 追加 3–8 行。
3. **收敛**：阶段性结论写进 `memory/conclusions.md`，未决项写进 `open-questions.md`。
4. **晋升**：结论稳定、可复用、有证据 → 写入 `knowledge/`，任务里回链。
5. **固化**：重复三次以上的操作 → 写成 `skills/`。
6. **收尾**：状态改 `done`，`am.py index` + `am.py check`。

## 设计原则

- **默认轻量**：仓库只存文本、指针和索引；源码、大二进制、临时产物不进 Git。
- **先规则后工具**：`AGENTS.md` 定义硬约束，`tools/am.py` 降低违规成本；其他文档解释细节，冲突时以 `AGENTS.md` 为准。
- **追加优先**：日志只追加；结论可修订，但保留日期、状态和证据。
- **可恢复**：换机器 = clone + `am.py link sync` + 读任务卡。
- **默认公开**：远程仓库按公开处理，密钥与隐私内容一律不入库。

## 已知取舍

- `git_codes` 默认用 **manifest 指针**而非 submodule：避免 submodule 的日常摩擦（detached HEAD、dirty 状态、克隆失败）。确需把 commit 强绑定进主仓库时，按 [`git_codes/README.md`](git_codes/README.md) 切换。
- `skills/` 用相对软链接接入 DSH：DSH 只扫描项目根的 `.dsh/skills` 和 `.agents/skills`，且**不递归**查找 `**/SKILL.md`。
- 所有任务共用一个 DSH workspace：任务目录是**约定**，不是沙箱边界；多会话并发靠追加日志、单写者约定。
- 业务代码默认不进本仓库：任务只存记忆、笔记和小产物；长期代码在独立仓库/目录，任务卡记录路径。需要时可在任务下加 `work/`，毕业后迁出。
- 索引是生成物，不要手改：`agentic_works/INDEX.md`、`knowledge/INDEX.md` 由 `am.py index` 生成。

## 下一步演进

- 周期性回顾：清理 stale 任务、评审 `knowledge/`、淘汰过时技能。
- 更聪明的检索：笔记过百后再考虑标签检索/全文索引，而不是一开始上向量库。
- 任务“毕业”：代码长成独立项目时迁出仓库，在 `git_codes/manifest.json` 留指针，任务目录保留决策记忆。
- 多机同步、私有/公开仓库拆分、pre-commit 校验。

---

**规则**：[`AGENTS.md`](AGENTS.md) · **设计**：[`docs/architecture.md`](docs/architecture.md) · **技能接入**：[`docs/skills.md`](docs/skills.md) · **工具**：[`tools/README.md`](tools/README.md)
