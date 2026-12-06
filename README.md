# agent_master

个人 Agent 工作区的**控制面**：把散落的任务、项目、源码、技能和经验，收拢成一个可被 Agent 读写、可被 Git 版本化、跨会话可恢复的工作台。

> **项目进 `projects/`，任务进 `agentic_works/`，经验进 `knowledge/`，可复用动作进 `skills/`，第三方源码只留指针在 `git_codes/`。**

## 目录地图

| 路径 | 作用 | 入库内容 |
|---|---|---|
| [`projects/`](projects/README.md) | 长期项目：目标/里程碑/代码位置；一个项目包含多个任务 | 是（项目卡） |
| [`agentic_works/`](agentic_works/README.md) | 每个任务一个文件夹：任务卡 + 项目记忆 + 笔记 + 产物 + `work/` | 是（记忆/结论/核心代码） |
| [`knowledge/`](knowledge/README.md) | 跨任务知识；**只有项目任务的结论可晋升** | 是 |
| `skills/` | 可复用技能包（`SKILL.md` + `scripts/` + `references/`） | 是 |
| [`git_codes/`](git_codes/README.md) | 第三方源码的“超链接表”与本地克隆 | 只提交 `manifest.json` 与说明 |
| [`tools/`](tools/README.md) | 工作区自身工具（`am.py`） | 是 |
| [`docs/`](docs/architecture.md) | 设计说明、技能接入、长期演进 | 是 |
| `AGENTS.md` | 给 Agent 的强制操作规则（每次会话自动加载） | 是 |
| `private/`、`scratch/` | 私人资料 / 临时文件（已忽略，按需创建） | 否 |

## 4 分钟上手

```bash
# 1. 建长期项目（可选；也可以先有任务再合并）
tools/am.py project new --slug my-project --title "我的长期项目" --repo "https://github.com/me/my-project"

# 2. 开任务：有项目就 --project；没有就是临时任务
tools/am.py new --slug first-task --title "第一个任务" --project my-project

# 3. 看项目/任务、重建索引
tools/am.py project list
tools/am.py project show my-project
tools/am.py list
tools/am.py index

# 4. 体检：结构、项目、技能、索引、密钥、work/ 体积、软链接
tools/am.py check
```

在 DSH 里把**仓库根目录**作为 workspace 打开即可：

- 根目录 `AGENTS.md` 会自动注入到每次会话；
- `skills/` 通过 `.dsh/skills -> ../skills` 软链接被 DSH 发现（原因见 [`docs/skills.md`](docs/skills.md)）。

## 四个核心区分

| 层 | 回答的问题 | 生命周期 | 载体 |
|---|---|---|---|
| 项目 `projects/` | 这件事长期要达成什么？ | 长期，`active/paused/done/archived` | 项目卡 + 任务归属 |
| 任务 `agentic_works/` | 这轮工作现在做到哪了？ | 会结束、会归档 | 任务卡 + journal + conclusions |
| 知识 `knowledge/` | 以后遇到类似问题，我该知道什么？ | 长期，可修订/废弃 | 一篇一个结论 |
| 技能 `skills/` | 以后遇到类似问题，我该怎么做？ | 长期，可版本化 | 可执行流程 + 脚本 |

> 记忆独立于会话：DSH 会话历史会压缩、归档，不会一直留在上下文里；任务目录里的 `memory/` 才是可提交、可交接的项目记忆。

## 知识闸门（最重要的一条）

- **临时任务**（没有 `project`）：journal、conclusions 只留在任务目录，**不能进 `knowledge/`**。
- **项目任务**（`project: <slug>`）：结论满足证据/可复用/可公开等门槛后，才可晋升。
- 多个零散任务可以后补合并成项目：`am.py project link my-project <task>...`；如果任务已有手动创建的知识条目，会一并迁移项目归属。
- 任务移出项目时，如果还有知识条目引用，`project unlink` 会拒绝，避免知识失去归属。

完整规则见 [`AGENTS.md`](AGENTS.md) 与 [`knowledge/README.md`](knowledge/README.md)。

## 日常工作流

1. **项目**：新建或找到 `projects/<slug>/`；读项目卡的目标/里程碑/代码位置。
2. **接题**：在 `agentic_works/` 找任务；没有就 `am.py new`；有项目就带 `--project`。
3. **推进**：每轮有实质进展，向 `memory/journal.md` 追加 3–8 行。
4. **收敛**：阶段性结论写进 `memory/conclusions.md`，未决项写进 `open-questions.md`。
5. **晋升**：只有项目任务的稳定结论 → 写入 `knowledge/`，任务里回链。
6. **固化**：重复三次以上的操作 → 写成 `skills/`。
7. **收尾**：状态改 `done`，`am.py index` + `am.py check`。

## 代码放哪

- 长期代码放独立仓库；孵化期代码放任务 `work/`。
- `work/` 只带**核心源码**；依赖、构建产物、大文件由任务内 `work/.gitignore` 排除；`am.py check` 会提示 `work/` 体积。
- 代码成熟后迁出；项目卡 `repo` 写新地址，`git_codes/` 不登记自己的项目。
- 原则：**agent_master 保持轻量，业务代码不把主仓库撑大**。

## 设计原则

- **默认轻量**：仓库只存文本、指针、索引和核心代码；源码、大二进制、临时产物不进 Git。
- **先规则后工具**：`AGENTS.md` 定义硬约束，`tools/am.py` 降低违规成本；其他文档解释细节，冲突时以 `AGENTS.md` 为准。
- **追加优先**：日志只追加；结论可修订，但保留日期、状态和证据。
- **可恢复**：换机器 = clone + `am.py link sync` + 读项目卡/任务卡。
- **默认公开**：远程仓库按公开处理，密钥与隐私内容一律不入库。

## 已知取舍

- `projects/` 是知识闸门：临时任务不能晋升，可能让一些小结论滞留任务内；换来确定性。
- `git_codes` 默认用 **manifest 指针**而非 submodule：避免 submodule 的日常摩擦；确需强绑定时按 [`git_codes/README.md`](git_codes/README.md) 切换。
- `skills/` 用相对软链接接入 DSH：DSH 只扫描 `.dsh/skills` 和 `.agents/skills`，且**不递归**。
- 所有任务共用一个 DSH workspace：任务目录是**约定**，不是沙箱边界；多会话并发靠追加日志、单写者约定。
- 索引是生成物，不要手改：`projects/INDEX.md`、`agentic_works/INDEX.md`、`knowledge/INDEX.md` 由 `am.py index` 生成。

## 下一步演进

- 周期性回顾：清理 stale 任务/项目、评审 `knowledge/`、淘汰过时技能。
- 更聪明的检索：笔记过百后再考虑标签检索/全文索引，而不是一开始上向量库。
- 任务“毕业”：代码迁出后，项目卡更新 `repo`，任务目录保留决策记忆。
- 多机同步、私有/公开仓库拆分、pre-commit 校验。

---

**规则**：[`AGENTS.md`](AGENTS.md) · **设计**：[`docs/architecture.md`](docs/architecture.md) · **技能接入**：[`docs/skills.md`](docs/skills.md) · **工具**：[`tools/README.md`](tools/README.md)
