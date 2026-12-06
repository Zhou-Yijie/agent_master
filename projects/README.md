# projects：长期项目层

`projects/` 放**长期存在、会包含多个任务**的项目。它不写代码，只写“这个项目为什么存在、现在到哪、任务如何归组、代码在哪”。

## 项目和任务的关系

```text
projects/<project-slug>/        ← 长期：目标/里程碑/代码位置
        ▲
        │  task.project = <project-slug>
        │
agentic_works/<task>/           ← 短期：一次任务的目标/记忆/结论
```

- 一个任务**最多属于一个项目**。
- 没有 `project` 的任务是**临时任务**：它的 journal、conclusions 只留在任务目录，**没有资格晋升到 `knowledge/`**。
- 任务一旦归入项目，它的结论才可以按 `knowledge/README.md` 的门槛晋升。
- 项目不存任务列表的副本；任务卡 `project:` 字段是唯一归属真源，`am.py project show` 动态汇总。

## 两种建立方式

**A. 先建项目，再开任务（推荐）**

```bash
tools/am.py project new --slug my-project --title "我的长期项目" --repo "https://github.com/me/my-project"
tools/am.py new --slug first-task --title "第一个任务" --project my-project
```

**B. 先有多个任务，再合并成项目**

```bash
# 任务已经存在，且结论还在任务目录里
tools/am.py project new --slug my-project --title "我的长期项目"
tools/am.py project link my-project 2026-12-01-task-a 2026-12-03-task-b
```

`project link` 会把任务卡 `project` 字段改成项目 slug；如果这些任务已经有手动创建的 `knowledge/` 条目，会把条目的 `project` 一并迁移过去。`project unlink` 在有知识条目引用时会拒绝，避免知识失去归属。

## 项目卡

路径：`projects/<kebab-slug>/README.md`。slug 全局唯一，不用日期前缀（项目是长期的）。

```yaml
---
id: my-project
title: "我的长期项目"
status: active          # active | paused | blocked | done | archived
created: 2026-12-06
updated: 2026-12-06
tags: [example]
repo: "https://github.com/me/my-project"
related_knowledge: []
---
```

正文写：

- **目标**：这个项目长期要达成什么；
- **当前里程碑**：现在到哪一步；
- **范围**：做什么 / 不做什么；
- **关键决策**：跨任务的取舍，不重复任务细节；
- **代码位置**：代码在哪个仓库/目录（项目本身不放代码）；
- **关联资料**：知识、外部链接。

## 代码放哪

- 项目目录**不放代码**，只放项目卡。
- 任务孵化期代码放 `agentic_works/<task>/work/`；提交时只带核心源码，生成物/依赖/大文件由任务内 `work/.gitignore` 排除。
- 代码成熟后迁到独立仓库；项目卡 `repo` 写新地址，任务目录保留决策记忆。
- `git_codes/` 只登记第三方参考源码，不登记自己的项目。

## 状态

| status | 含义 |
|---|---|
| `active` | 正在推进 |
| `paused` | 主动暂停 |
| `blocked` | 被外部阻塞 |
| `done` | 目标达成 |
| `archived` | 不再跟进，保留历史 |

项目 `done/archived` 不会删除任务；任务仍可按原样查阅。

## 命令

```bash
tools/am.py project new --slug <slug> --title "<标题>" [--repo <url>]
tools/am.py project list
tools/am.py project show <project>
tools/am.py project link <project> <task> [<task>...]
tools/am.py project unlink <task>
tools/am.py project status <project> <active|paused|blocked|done|archived>
tools/am.py list --project <project>
```

`projects/INDEX.md` 由 `am.py index` 生成，不要手改。

## 规则

1. **项目是知识闸门**：临时任务的结论不得进 `knowledge/`；要晋升，先把任务归入项目。
2. **一个任务只属于一个项目**；换项目必须先 `unlink`（有知识引用时需先处理知识条目）。
3. **项目卡不抄任务细节**：细节在任务里，项目卡只写跨任务的上下文。
4. **项目不放代码**：代码在任务 `work/` 或外部仓库；项目卡只记位置。
5. **不删除项目**：结束用 `done/archived`，保留任务与知识的历史引用。
