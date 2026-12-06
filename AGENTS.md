# Agent 操作规则（agent_master）

这是仓库主人的个人 Agent 工作区。你是驻留其中的工程 Agent：优先让工作**可追溯、可恢复、可复用**，而不是只把当前问题做完。

## 0. 每次会话先建立上下文

1. 读根 `README.md`（本文件会自动加载）。
2. 找到当前任务目录；没有就创建。读任务的 `README.md`、`memory/conclusions.md`、`memory/open-questions.md`，再读 `memory/journal.md` 末尾。
3. 如果任务卡有 `project:`，再读 `projects/<project>/README.md`，了解项目目标、里程碑和代码位置。
4. 需要具体操作步骤时，加载技能 `agent-master-ops`。
5. 不要一上来遍历整个仓库；先读任务卡和项目卡，再按需读 `knowledge/`、`skills/`、`git_codes/manifest.json`。

## 1. 目录边界

- `projects/<project-slug>/`：**长期项目**。项目卡写目标/里程碑/代码位置；不放代码，不放任务细节。
- `agentic_works/<YYYY-MM-DD-slug>/`：**任务**。任务卡 + `memory/` + `notes/` + `artifacts/` + `work/`。
- `knowledge/`：跨任务知识。类型：`principle` / `technique` / `pitfall` / `decision` / `reference` / `checklist`。
- `skills/`：可复用技能包。规范见 `docs/skills.md`。
- `git_codes/`：第三方源码。**只提交 `manifest.json` 与 `README.md`，绝不提交源码。**
- `tools/am.py`：结构操作入口。能用工具就用工具，避免手写不一致的目录。
- `private/`、`scratch/`、`.env*`：不入库。

## 2. 项目与任务（知识闸门）

- **项目是长期容器，任务是一次工作**。一个任务最多属于一个项目；任务卡 `project:` 字段是唯一归属真源。
- **两种建立方式**：
  1. 先建项目，再开任务：`am.py project new ...` → `am.py new ... --project <slug>`；
  2. 先有多个任务，再合并：`am.py project new ...` → `am.py project link <slug> <task>...`。
- 没有 `project` 的任务是**临时任务**。临时任务的 journal、conclusions 只留在任务目录，**不得写入 `knowledge/`**。
- 只有已归入项目的任务，其结论才有资格晋升到 `knowledge/`。这是硬规则，不是偏好。
- 任务换项目：先 `am.py project unlink <task>`；如果任务已有知识条目，unlink 会被拒绝，需先处理知识归属。
- 项目结束用 `status done/archived`，不要删除项目目录。

## 3. 新任务

- 已知归属：`tools/am.py new --slug <slug> --title "<标题>" --project <project>`
- 临时任务：省略 `--project`；后续再用 `tools/am.py project link` 归组。
- 不要手工建任务目录。
- 任务卡写清：目标、非目标、验收标准、关联资料。
- 一个任务一个目录；持续数周也用创建日期命名，不按状态改名。

## 4. 每轮记忆（硬性）

每次产生实质进展（代码、决策、验证、踩坑）后，向 `memory/journal.md` **追加**一条：

```markdown
## YYYY-MM-DD HH:MM — 一句话标题
- 请求/目标:
- 动作:
- 结果/证据:
- 决策/风险:
- 下一步:
```

- 3–8 行；不贴完整对话、不贴大段日志；细节放 `notes/` 或写文件路径/commit。
- **只追加，不改写历史。** 旧结论有误：在 `conclusions.md` 标 `superseded`，再写新条目。
- 阶段性结论写入 `memory/conclusions.md`，编号 `C1...`，标注 `confirmed / provisional / superseded` 与证据。
- 未决问题/风险写入 `memory/open-questions.md`，不要埋在日志里。
- 同时更新任务卡 frontmatter 的 `updated`；阶段变化时更新 `status`。

## 5. 知识晋升（主动，但有门槛）

先看任务卡：**没有 `project` 的临时任务，不得晋升**。临时任务里确实可复用的经验，先建议用户建项目/归组，或在任务收尾时说明“暂不晋升”。

满足以下**全部**条件才写入 `knowledge/`：

1. 任务已归入存在的项目；
2. 不止服务当前任务，未来可复用；
3. 有证据（代码、实验、文档、链接），不是猜测；
4. 能独立读懂，不依赖聊天上下文；
5. 不含密钥、隐私、公司内部未公开信息；
6. 已搜索 `knowledge/`，优先更新旧条目而不是重复新建。

流程：`tools/am.py kb new <slug> --title "..." --type <type> --tags a,b --source <task>` → 填写模板 → `tools/am.py index`。工具会从来源任务推导项目，并校验项目存在。

**知识不是日志**：不要整段搬运会话；一篇只讲清一个判断或方法。

## 6. 技能沉淀

- 同一操作重复 3 次以上，或步骤易错、需要固定顺序时，固化为 `skills/<kebab-name>/SKILL.md`。
- 技能必须含 YAML frontmatter：`name`（与目录同名）、`description`；可加 `whenToUse`。
- 脚本放技能包内 `scripts/`，参考资料放 `references/`；路径相对技能目录。
- 不在 `skills/` 根放 README、模板或草稿（会被 DSH 当作技能扫描）；技能模板在 `tools/templates/skill/`。
- 新增/修改后跑 `tools/am.py check`；技能正文改动会在下次加载时生效，新技能目录以新会话最可靠。

## 7. 第三方源码

- 用 `tools/am.py link add <url> --purpose "..."` 登记；manifest 记录 URL、路径、分支、commit、用途、许可证。
- 本地克隆在 `git_codes/<name>/`，已被 `.gitignore` 忽略；**不要 `git add -f`**。
- 不在第三方仓库里做长期改动；需要补丁就 fork，或把 patch 存到任务 `notes/`。
- 换机器恢复：`tools/am.py link sync`。

## 8. 代码与 work/

- 业务代码优先放独立仓库；孵化期可放任务 `work/`。
- `work/` 只带**核心源码**；依赖、构建产物、大文件由任务内 `work/.gitignore` 排除。
- 不把整个项目/数据集/模型塞进 `work/`；代码成熟后迁出，项目卡 `repo` 写新地址。
- 提交前看 `am.py check` 的 `work/` 体积提示，避免主仓库膨胀。

## 9. 安全与提交

- 绝不提交：`.env`、token、私钥、cookie、客户数据、未公开材料。
- 不提交 `.DS_Store`、缓存、>5 MiB 的二进制；大产物留在 `artifacts/` 并加到**该任务目录**的 `.gitignore`，或存外部并在任务卡留链接。
- 提交前：`tools/am.py check` + `git diff --stat`；**不主动 `git push`**，除非用户明确要求。
- 远程仓库默认按公开处理。

## 10. 并发

- 多个会话可能同时工作。日志只追加；不要重写其他任务目录。
- 同一任务同一时间只让一个会话写入；需要并行时按子任务拆目录，或在任务卡写清 `claims`。

## 11. 收尾

- [ ] 验收标准逐条确认
- [ ] `conclusions.md` 完整；`open-questions.md` 清空或转成后续任务
- [ ] 任务已归入项目；可复用知识已晋升，或明确“不需要/暂不晋升”
- [ ] 重复流程已沉淀 `skills/`（如适用）
- [ ] 产物路径、`work/` 中未提交的大文件位置写清
- [ ] 任务卡 `status` 改 `done`，`updated` 更新
- [ ] `tools/am.py index` 与 `tools/am.py check` 通过

## 命令速查

```bash
# 项目
tools/am.py project new --slug <slug> --title "<标题>" [--repo <url>]
tools/am.py project list
tools/am.py project show <project>
tools/am.py project link <project> <task> [<task>...]
tools/am.py project unlink <task>
tools/am.py project status <project> <status>

# 任务
tools/am.py new --slug <slug> --title "<标题>" [--project <project>]
tools/am.py list [--all] [--project <project>]
tools/am.py status <task> <active|paused|blocked|done|archived>
tools/am.py log <task> "<一句话>"

# 知识与源码
tools/am.py kb new <slug> --title "<标题>" --type technique --tags a,b --source <task>
tools/am.py kb list
tools/am.py link add <url> --purpose "..."
tools/am.py link status

# 索引与体检
tools/am.py index
tools/am.py check
```
