---
name: agent-master-ops
description: 在 agent_master 个人工作区里创建/推进/收尾项目与任务，维护项目记忆，晋升知识，沉淀技能，登记第三方源码，管理任务 work/ 代码。
whenToUse: 在 agent_master 中开始新项目/新任务、需要写 journal/conclusions、需要判断结论能否晋升 knowledge、需要新建技能、登记 git_codes 仓库或在任务 work/ 孵化代码时。
---

# agent_master 工作区操作手册

本技能是 [`AGENTS.md`](../../AGENTS.md) 的详细执行版。冲突时以 `AGENTS.md` 为准。
以下命令默认从仓库根目录执行；若会话 cwd 不同，先 `cd` 到含 `AGENTS.md` 的仓库根。

## 0. 进入状态（30 秒）

1. 读根 `README.md` 与 `AGENTS.md`。
2. 用 `tools/am.py list` 找任务；读任务卡。
3. 任务有 `project:` → 读 `projects/<project>/README.md`（目标/里程碑/代码位置）。
4. 读任务 `memory/conclusions.md` → `memory/open-questions.md` → `memory/journal.md` 末尾。
5. 明确：目标、验收、当前焦点、下一步。缺什么先问用户，不要猜。

## 1. 项目优先

**项目是长期容器，任务是一次工作。** 一个任务最多属于一个项目，任务卡 `project:` 是唯一归属真源。

- 用户说“做一个长期项目/产品/方向” → 先 `project new`，再开任务。
- 用户只给一次具体工作 → 可开临时任务（不带 `--project`）。
- 已经有一堆零散任务、用户想合并 → `project new` + `project link`。
- 临时任务的结论**不能**进 `knowledge/`；要晋升，先建议用户建项目/归组。

```bash
tools/am.py project new --slug <slug> --title "<标题>" [--repo <url>]
tools/am.py project list
tools/am.py project show <slug>
tools/am.py project link <slug> <task> [<task>...]
tools/am.py project unlink <task>
```

## 2. 创建任务

```bash
# 项目任务
tools/am.py new --slug <kebab-slug> --title "<标题>" --project <project>

# 临时任务
tools/am.py new --slug <kebab-slug> --title "<标题>"
```

然后：

- 填写任务卡的「目标 / 范围 / 验收标准」；
- 在 `memory/open-questions.md` 放初始未知；
- 在 `memory/journal.md` 的首条创建记录后继续追加，不要改写它。

**不要手工建任务目录**：会漏 frontmatter、memory/work 骨架和索引。

## 3. 推进循环

每一轮有实质进展后：

1. 追加 `memory/journal.md`（3–8 行，格式见下）；
2. 有阶段性结论 → 更新 `memory/conclusions.md`（编号、状态、证据）；
3. 有新风险/未知 → 更新 `memory/open-questions.md`；
4. 更新任务卡 `updated`（`am.py log` 会自动做）；
5. 结构有变化 → `tools/am.py index`。

日志格式：

```markdown
## 2026-12-06 14:20 — 一句话标题
- 请求/目标:
- 动作:
- 结果/证据:
- 决策/风险:
- 下一步:
```

要求：

- 只追加；旧记录错了在新记录里更正。
- 不贴完整对话、不贴大段日志；细节放 `notes/` 并写路径。
- 证据优先写：文件路径、commit、命令、指标变化。
- 结论没有证据就标 `provisional`。

## 4. 晋升知识（先看项目）

**先看任务卡 `project:`。没有项目 → 不晋升。** 临时任务的可复用经验，先建议用户建项目/归组，或明确“暂不晋升”。

项目任务还要满足 `knowledge/README.md` 的「项目 + 五问」：可复用、有证据、能独立读懂、可公开、已搜重。

```bash
tools/am.py kb new <slug> --title "<一句结论>" --type <principle|technique|pitfall|decision|reference|checklist> \
  --tags a,b --source <task-dir>
```

工具会：

- 校验来源任务存在且已归入项目；
- 从任务卡推导 `project`，写入知识 frontmatter；
- 如果任务未归组，直接拒绝。

然后：

1. 填「一句话结论 / 证据 / 适用条件 / 怎么用 / 风险」；
2. 把 `status` 从 `draft` 改成 `active`（证据够了才改）；
3. `tools/am.py index`；
4. 在任务 `conclusions.md` 加回链；
5. 在 journal 记一条“已晋升”。

**不要**把整段会话、临时命令输出、未经证实的猜测写进 knowledge。

## 5. 沉淀技能

触发条件：同一操作重复 3 次以上，或步骤固定/易错/需要脚本。

1. 复制 `tools/templates/skill/SKILL.md` 到 `skills/<kebab-name>/SKILL.md`；
2. 写清 `description`（做什么 + 何时用）与最短成功路径；
3. 脚本放 `scripts/`，长资料放 `references/`；
4. `tools/am.py check`；
5. 新技能最可靠的验证方式是新建会话，看技能目录是否出现。

不要在 `skills/` 根放 README、模板、草稿。

## 6. work/ 代码孵化

- 业务代码优先放独立仓库；孵化期放任务 `work/`。
- 只带**核心源码**；依赖、构建产物、大文件由 `work/.gitignore` 排除。
- 不把整个项目/数据集/模型塞进 `work/`。
- 代码成熟后迁出，项目卡 `repo` 写新地址，任务保留决策记忆。
- 提交前看 `am.py check` 的 work 体积提示。

## 7. 登记第三方源码

```bash
tools/am.py link add <url> --purpose "<为什么需要>" [--branch main] [--pin <sha>] [--license MIT]
```

- 源码落在 `git_codes/<name>/`，不入库；只提交 `manifest.json`。
- 先看 license；`unknown` 按不可复制处理。
- 需要改代码就 fork，或把 patch 存到任务 `notes/`。
- 换机器：`tools/am.py link sync`。

## 8. 收尾

按 `AGENTS.md` 第 11 节逐项做，核心是：

1. 验收标准逐条确认；
2. conclusions 收敛，open-questions 清空或转任务；
3. 任务已归入项目；知识晋升（或明确不需要/暂不晋升）；
4. 产物路径写清，`work/` 大文件不入库；
5. `tools/am.py status <task> done`；
6. `tools/am.py index && tools/am.py check`。

收尾不是删除：任务目录保留，作为证据和决策档案。

## 9. 安全红线

- 不提交密钥、token、私钥、客户数据。
- 不 `git add -f git_codes/...`。
- 不提交 >5 MiB 的二进制；大产物外置。
- 不主动 `git push`，除非用户明确要求。
- 不改写别人的任务目录或历史日志。

## 10. 常见误判

| 情况 | 正确做法 |
|---|---|
| 用户只是问个问题，没有任务 | 可以先答；若会产生可复用结论，再建任务记录 |
| 任务很小，不想建目录 | 走 `am.py new`，成本 5 秒；不建会丢上下文 |
| 临时任务结论很有价值 | 先建项目并 `project link`，再晋升；否则留任务里 |
| 已有多个任务想合并 | `project new` + `project link <slug> <task>...` |
| 任务想换项目 | 先处理知识条目，再 `project unlink` → `project link` |
| 结论很有价值，但没验证 | 标 `provisional`，放任务；验证后再晋升 |
| 知识已有类似条目 | 更新旧条目并记录 `updated`，不要重复新建 |
| 技能正文改完没生效 | 正文每次加载重读；目录刷新靠 watcher，新会话最稳 |
