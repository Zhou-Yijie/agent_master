# agentic_works：任务工作区

每个新任务一个独立文件夹。**任务卡是契约，`memory/` 是项目记忆，二者都不依赖 DSH 会话存活。**

任务可以属于 `projects/` 下的长期项目；没有 `project` 的是**临时任务**。只有项目任务的结论才有资格晋升到 `knowledge/`。

## 一任务一目录

命名：`YYYY-MM-DD-<kebab-slug>`（创建日期 + 英文短名）。

- 日期用创建日，不随状态改名；持续三周也不改名。
- slug 用英文/数字/连字符；标题可以是中文，放在任务卡 frontmatter。
- 一个任务一个目标；大目标拆成多个任务，用 `related_tasks` 互链。
- 没有明确任务时不要在这里乱建目录：先建任务卡，或把临时材料放仓库根的 `scratch/`（不入库）。

创建：

```bash
# 项目任务
tools/am.py new --slug refactor-demo --title "重构 demo 服务" --project my-project

# 临时任务（后续可归组）
tools/am.py new --slug scratch-analysis --title "临时排查"
```

## 目录结构

```text
agentic_works/2026-12-06-refactor-demo/
├── README.md                  # 任务卡：目标/范围/验收/决策/交接
├── memory/
│   ├── journal.md             # 逐轮行为与对话摘要（只追加）
│   ├── conclusions.md         # 阶段性结论（编号、状态、证据）
│   └── open-questions.md      # 未决问题、风险、阻塞
├── notes/                     # 调研、草稿、证据、patch
├── artifacts/                 # 产物（小文件；大文件见下方策略）
└── work/                      # 代码孵化：只带核心源码（见下方策略）
```

`_template/` 是模板，`am.py new` 会复制它；不要直接改已创建任务的结构。

## 任务卡写什么

`README.md` frontmatter：

```yaml
---
id: 2026-12-06-refactor-demo
title: "重构 demo 服务"
status: active
project: "my-project"
created: 2026-12-06
updated: 2026-12-06
tags: []
related_knowledge: []
related_git_codes: []
related_tasks: []
claims: []
---
```

`status` 取值：`active` / `paused` / `blocked` / `done` / `archived`。

`project` 取值：`projects/` 下的项目 slug，或 `null`。归属真源是任务卡，不是项目卡。

## 临时任务 vs 项目任务

| | 临时任务 | 项目任务 |
|---|---|---|
| `project` | 省略 / `null` | `projects/<slug>` |
| 记忆 | 任务目录内 | 任务目录内 |
| 结论晋升 knowledge | **不允许** | 允许（项目 + 五问） |
| 收尾 | 可 `done/archived` | 可 `done/archived` |

先有多个临时任务、后决定合并成项目时：

```bash
tools/am.py project new --slug my-project --title "我的长期项目"
tools/am.py project link my-project 2026-12-01-task-a 2026-12-03-task-b
```

`project link` 会修改任务卡的 `project`，并迁移这些任务已有的手动知识条目的项目归属。已有知识条目引用的任务，`project unlink` 会拒绝。

正文：

- **目标**：一句话，可验收。
- **背景与约束**：为什么现在做、不能动什么。
- **范围**：做 / 不做。不做的部分尤其重要。
- **验收标准**：可勾选，不要写“优化一下”。
- **关键决策**：日期、决策、理由、状态。
- **交接提示**：当前焦点、下一步、阻塞；让新会话 30 秒进入状态。
- **关联资料**：知识、源码、外部链接。

任务卡是**稳定契约**；进度变化写 `memory/`，不要每轮重写任务卡。

## 项目记忆

### journal.md：逐轮日志

每次有实质进展（代码、决策、验证、踩坑）追加一条：

```markdown
## 2026-12-06 11:40 — 定位超时原因
- 请求/目标: 查清 /api 超时
- 动作: 复现、抓包、对比连接池配置
- 结果/证据: 连接池上限 5；`notes/trace.txt`
- 决策/风险: 先调至 20，观察一天
- 下一步: 压测验证
```

规则：

- **只追加，不改写历史。** 旧条目错了，在新条目里更正。
- 3–8 行；不贴完整对话、不贴大段日志；细节放 `notes/` 并写路径。
- 一条日志只对应一个可复述的进展；纯聊天、寒暄不记。
- 时间用 `YYYY-MM-DD HH:MM`（Asia/Shanghai）。

### conclusions.md：阶段性结论

```markdown
## C1 — 连接池上限是超时主因
- 状态: confirmed
- 日期: 2026-12-06
- 证据: `notes/trace.txt`；压测前后 P95 从 2.1s 降到 180ms
- 影响: 线上配置需同步；相关任务见 ...
```

- 编号 `C1...`，状态 `confirmed / provisional / superseded`。
- 每条必须有证据；没有证据就标 `provisional`。
- 被推翻的结论保留，标 `superseded` 并指向新结论。
- **项目任务的 conclusions 才是 knowledge 晋升的候选池**；临时任务的结论留在本地。

### open-questions.md：未决问题

```markdown
- [ ] Q1 是否需要兼容旧客户端？（影响：发布范围；下一步：查网关日志；阻塞：无）
```

- 风险、未知、待确认都放这里，不要埋在 journal 里。
- 解决后勾掉，并写一条 journal / conclusion。

### 什么时候写

- 每轮有实质进展 → journal。
- 做出可复用的判断 → conclusions。
- 发现新风险/未知 → open-questions。
- 任务卡契约变化（范围/验收）→ 更新任务卡，并说明原因。

## 生命周期

| status | 含义 | 进入条件 |
|---|---|---|
| `active` | 正在做 | 默认 |
| `paused` | 主动暂停 | 有原因和恢复条件，写进 open-questions |
| `blocked` | 被外部阻塞 | 写清阻塞谁、等什么 |
| `done` | 已完成 | 验收标准全过，结论已收敛 |
| `archived` | 不再跟进 | 放弃/合并/毕业；结论仍保留 |

`done` 不等于删除：目录保留，作为证据与决策档案。`archived` 用于“明确不做/已合并”，同样保留。

## 收尾清单

- [ ] 验收标准逐条确认
- [ ] `conclusions.md` 完整；`open-questions.md` 清空或转成后续任务
- [ ] 任务已归入项目；可复用知识已晋升，或明确“不需要/暂不晋升”
- [ ] 重复流程已沉淀 `skills/`（如适用）
- [ ] 产物路径、未提交的大文件位置写清
- [ ] 任务卡 `status` 改 `done`，`updated` 更新
- [ ] `tools/am.py index` + `tools/am.py check`

## 产物策略

- `artifacts/` 只放**小**产物（截图、导出的 md/json、几十 KB 的 PDF）。
- 大文件（>5 MiB）、模型权重、视频、数据集：不放 Git。存外部，任务卡写链接；或放到任务内并在**该任务** `.gitignore` 中排除。
- 临时下载、日志、缓存放 `scratch/` 或 `/tmp`，不要进任务目录。
- 产物命名带日期/版本，例如 `artifacts/2026-12-06-benchmark.csv`。

## work/ 代码策略

- 只放**核心源码**，不放整个项目、依赖、构建产物、数据集、模型。
- `work/.gitignore` 已排除常见生成物；新增工具链时补规则。
- `am.py check` 会统计待提交的 `work/` 文件数与体积，超过阈值给警告。
- 代码成熟后迁到独立仓库，项目卡 `repo` 写新地址；任务目录保留决策记忆。

## 多会话与并发

- 一个任务可能跨多个 DSH 会话：新会话先读任务卡 + conclusions + open-questions + journal 末尾。
- 同一任务同一时间尽量只有一个写入者；需要并行时按子任务拆目录，或在任务卡写 `claims`。
- journal 只追加，天然冲突小；`INDEX.md` 冲突时重跑 `am.py index`。
- 会话标题建议与任务 slug 对齐；需要时把关键会话 id 记在任务卡（可选）。

## 常见错误

| 错误 | 后果 | 正确做法 |
|---|---|---|
| 把整段对话贴进 journal | 记忆膨胀、难检索 | 3–8 行摘要 + `notes/` 细节 |
| 只写“完成了 XX” | 未来无法复盘 | 写证据、决策、下一步 |
| 每轮重写任务卡 | 契约漂移、diff 噪声 | 任务卡稳定，进度进 memory |
| 任务完成后删除目录 | 丢失决策证据 | 改 `done`/`archived`，保留 |
| 把源码/大文件放 artifacts | 仓库膨胀 | 外部存储 + 链接 |
| 不更新 INDEX | 找不到任务 | `am.py index` |
| 临时任务直接晋升知识 | 全局知识失去项目上下文 | 先建项目并 `project link`，再晋升 |
| 把整个项目塞进 work/ | 主仓库膨胀 | 只带核心代码，其余忽略/迁出 |
| 任务换项目不处理知识 | 知识项目归属错误 | 先处理知识条目，再 unlink/link |
