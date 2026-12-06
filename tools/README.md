# tools：工作区工具

## `am.py`

只依赖 Python 3 标准库和 git。从仓库根运行：

```bash
tools/am.py --help
```

| 命令 | 作用 |
|---|---|
| `project new --slug <slug> --title "<标题>" [--repo <url>]` | 从 `projects/_template/` 创建长期项目 |
| `project list` / `project show <project>` | 列出项目 / 查看项目与所属任务 |
| `project link <project> <task>...` | 把任务归入项目；迁移已有知识条目的项目归属 |
| `project unlink <task>` | 把任务移出项目；有知识引用时拒绝 |
| `project status <project> <status>` | 更新项目状态 |
| `new --slug <slug> --title "<标题>" [--project <project>]` | 创建任务（省略 `--project` 为临时任务），追加首条日志，重建索引 |
| `list [--all] [--project <project>] [--json]` | 列出任务（默认隐藏 done/archived） |
| `status <task> <status>` | 更新任务状态与 `updated` |
| `log <task> "<摘要>" [--body ...]` | 向任务 journal 追加一条记录 |
| `kb new <slug> --title "..." --type <type> --source task [--tags a,b]` | 从知识模板创建条目；来源任务必须已归入项目 |
| `kb list` | 列出知识 |
| `link add <url> [--name] [--purpose] [--branch] [--pin] [--license] [--no-clone]` | 登记并克隆源码 |
| `link list` | 列出指针清单 |
| `link status [--name]` | 检查缺失 / commit 漂移 / 本地改动 |
| `link sync [--name]` | 补齐缺失克隆（不动已有目录） |
| `link pin <name> [--rev]` | 记录验证过的 commit |
| `link remove <name>` | 移除清单项，保留本地文件 |
| `index` | 重建 `projects/INDEX.md`、`agentic_works/INDEX.md`、`knowledge/INDEX.md` |
| `check` | 结构、模板、项目、技能、任务、知识、索引、清单、入库卫生、work 体积、可恢复性 |

## 设计原则

- **标准库**：不引入依赖，换机器不需要 `pip install`。
- **路径固定**：所有路径相对仓库根，不写死绝对路径。
- **安全默认**：`link sync` 不 reset 已有仓库；`link remove` 不删本地文件；`check` 只读。
- **幂等/可重建**：索引随时可由 `index` 重建；manifest 是源码指针的唯一真源。
- **失败要响**：`check` 有错误时退出码为 1，适合放进 pre-commit 或 CI。

## 约束

- 任务目录必须由 `new` 创建，保证 frontmatter、memory/work 骨架、索引一致。
- 知识只能从**已归入项目**的任务创建；`kb new` 会拒绝临时任务。`check` 校验知识 `project` 与来源任务一致。
- `check` 不校验内容质量（结论是否有证据、知识是否注水），那需要人和 Agent 判断。
- `work/` 代码默认被任务级 `.gitignore` 过滤生成物；`check` 只给体积警告，不替代人工判断。
- `link` 需要网络时用 `git clone`；已关闭交互式凭据提示，私有仓库请先配置 SSH/credential helper。
- 修改命令格式时同步更新本文件、根 `README.md`、`AGENTS.md` 与技能 `agent-master-ops`。

## 技能模板

`tools/templates/skill/SKILL.md` 是新建技能时的起点；不要把它放进 `skills/`（会被 DSH 当成真实技能扫描）。
