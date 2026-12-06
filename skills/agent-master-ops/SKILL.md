---
name: agent-master-ops
description: 在 agent_master 个人工作区里创建/推进/收尾任务，维护项目记忆，晋升知识，沉淀技能，登记第三方源码。当需要按本仓库约定落盘工作过程时使用。
whenToUse: 在 agent_master 中开始一个新任务、需要写 journal/conclusions、需要把结论晋升到 knowledge、需要新建技能或登记 git_codes 仓库时。
---

# agent_master 工作区操作手册

本技能是 [`AGENTS.md`](../../AGENTS.md) 的详细执行版。冲突时以 `AGENTS.md` 为准。
以下命令默认从仓库根目录执行；若会话 cwd 不同，先 `cd` 到含 `AGENTS.md` 的仓库根。

## 0. 进入状态（30 秒）

1. 读根 `README.md` 与 `AGENTS.md`。
2. 用 `tools/am.py list` 找到任务；没有就创建。
3. 读任务 `README.md` → `memory/conclusions.md` → `memory/open-questions.md` → `memory/journal.md` 末尾。
4. 明确：目标、验收、当前焦点、下一步。缺什么先问用户，不要猜。

## 1. 创建任务

```bash
tools/am.py new --slug <kebab-slug> --title "<标题>"
```

然后：

- 填写任务卡的「目标 / 范围 / 验收标准」；
- 在 `memory/open-questions.md` 放初始未知；
- 在 `memory/journal.md` 的首条创建记录后继续追加，不要改写它。

**不要手工建任务目录**：会漏 frontmatter、memory 骨架和索引。

## 2. 推进循环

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

## 3. 晋升知识

先判断：这个结论离开当前任务还有用吗？满足 `knowledge/README.md` 的「五问」才做。

```bash
tools/am.py kb new <slug> --title "<一句结论>" --type <principle|technique|pitfall|decision|reference|checklist> \
  --tags a,b --source <task-dir>
```

然后：

1. 填「一句话结论 / 证据 / 适用条件 / 怎么用 / 风险」；
2. 把 `status` 从 `draft` 改成 `active`（证据够了才改）；
3. `tools/am.py index`；
4. 在任务 `conclusions.md` 加回链；
5. 在 journal 记一条“已晋升”。

**不要**把整段会话、临时命令输出、未经证实的猜测写进 knowledge。

## 4. 沉淀技能

触发条件：同一操作重复 3 次以上，或步骤固定/易错/需要脚本。

1. 复制 `tools/templates/skill/SKILL.md` 到 `skills/<kebab-name>/SKILL.md`；
2. 写清 `description`（做什么 + 何时用）与最短成功路径；
3. 脚本放 `scripts/`，长资料放 `references/`；
4. `tools/am.py check`；
5. 新技能最可靠的验证方式是新建会话，看技能目录是否出现。

不要在 `skills/` 根放 README、模板、草稿。

## 5. 登记第三方源码

```bash
tools/am.py link add <url> --purpose "<为什么需要>" [--branch main] [--pin <sha>] [--license MIT]
```

- 源码落在 `git_codes/<name>/`，不入库；只提交 `manifest.json`。
- 先看 license；`unknown` 按不可复制处理。
- 需要改代码就 fork，或把 patch 存到任务 `notes/`。
- 换机器：`tools/am.py link sync`。

## 6. 收尾

按 `AGENTS.md` 第 9 节逐项做，核心是：

1. 验收标准逐条确认；
2. conclusions 收敛，open-questions 清空或转任务；
3. 知识晋升（或明确不需要）；
4. 产物路径写清，大文件不入库；
5. `tools/am.py status <task> done`；
6. `tools/am.py index && tools/am.py check`。

收尾不是删除：任务目录保留，作为证据和决策档案。

## 7. 安全红线

- 不提交密钥、token、私钥、客户数据。
- 不 `git add -f git_codes/...`。
- 不提交 >5 MiB 的二进制；大产物外置。
- 不主动 `git push`，除非用户明确要求。
- 不改写别人的任务目录或历史日志。

## 8. 常见误判

| 情况 | 正确做法 |
|---|---|
| 用户只是问个问题，没有任务 | 可以先答；若会产生可复用结论，再建任务记录 |
| 任务很小，不想建目录 | 走 `am.py new`，成本 5 秒；不建会丢上下文 |
| 结论很有价值，但没验证 | 标 `provisional`，放任务；验证后再晋升 |
| 知识已有类似条目 | 更新旧条目并记录 `updated`，不要重复新建 |
| 技能正文改完没生效 | 正文每次加载重读；目录刷新靠 watcher，新会话最稳 |
