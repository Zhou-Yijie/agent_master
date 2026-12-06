# 阶段性结论

> 结论要编号、有状态、有证据。稳定且可复用的结论晋升到 `knowledge/`，并在下方回链。
> 状态：`confirmed` / `provisional` / `superseded`。旧结论不要删除。

## C1 — 四类资产必须分层，而不是都放在任务目录

- 状态: confirmed
- 日期: 2026-12-06
- 证据: `docs/architecture.md` 的分层与信息流；`agentic_works/README.md`、`knowledge/README.md`、`git_codes/README.md` 的边界说明。
- 影响: 任务态会结束，知识和技能要跨任务复用；混放会导致任务归档时丢资产。

## C2 — `git_codes` 用 manifest 指针即可满足“超链接”语义

- 状态: confirmed
- 日期: 2026-12-06
- 证据: `git_codes/README.md` 的对比表；`.gitignore` 只放行 README/manifest；`am.py link` 的 add/status/sync/pin 流程。
- 影响: 主仓库不承载源码；新机器用 `am.py link sync` 重建；强绑定需求可局部切 submodule。
- 晋升: 见 `knowledge/` 后续条目（设计取舍类）。

## C3 — DSH 技能发现需要 `.dsh/skills` 桥接

- 状态: confirmed
- 日期: 2026-12-06
- 证据: 安装版 DSH 文档 `docs/subsystems/skills.zh.md` 的发现表；provider README 明确不递归；创建软链接与 `skills/agent-master-ops/SKILL.md` 后，当前会话技能目录立即出现该技能。
- 影响: 只在根目录建 `skills/` 不会被 DSH 发现；`docs/skills.md` 记录接法与禁忌。
- 晋升: [`kb-dsh-skill-discovery`](../../../knowledge/dsh-skill-discovery.md)

## C4 — 项目记忆必须与 DSH 会话解耦

- 状态: confirmed
- 日期: 2026-12-06
- 证据: `agentic_works/README.md` 的 journal/conclusions/open-questions 协议；`AGENTS.md` 第 3 节。
- 影响: 会话压缩/归档不影响任务交接；代价是 Agent 需要每轮自律落盘。

## C5 — 索引与结构检查必须自动化

- 状态: confirmed
- 日期: 2026-12-06
- 证据: `tools/am.py index` 生成两个索引；`check` 校验 frontmatter、软链接、索引漂移、git_codes 跟踪、密钥文件名、大文件。
- 影响: 手工维护索引必然过期；`check` 可以放进提交前流程。

## C6 — 默认单 workspace，任务目录是约定而非沙箱边界

- 状态: confirmed
- 日期: 2026-12-06
- 证据: DSH 的文件策略按 workspace 生效；任务需要跨目录写 `knowledge/`、`skills/`、`git_codes/`。
- 影响: 多任务共享沙箱；并发靠追加日志与单写者约定，不靠目录边界。

## C7 — 任务解析必须校验解析后的父目录

- 状态: confirmed
- 日期: 2026-12-06
- 证据: 临时副本中 `agentic_works/../knowledge` 等 5 种引用全部被拒；`knowledge/README.md` 校验和不变；`tools/am.py` 的 `is_task_path` / `resolve_task`。
- 影响: 只有 `agentic_works/` 下非 `_` 目录能被当成任务；模板与知识目录不会被误改写。
- 晋升: [`kb-cli-path-containment`](../../../knowledge/cli-path-containment.md)

## C8 — `check` 必须区分“结构正确”和“可恢复”

- 状态: confirmed
- 日期: 2026-12-06
- 证据: `check_recovery` 在框架未跟踪时给出警告；此前 `check` 全绿但 clone 只有 README。
- 证据: commit `ae6b80f` 后，`check_recovery` 转为通过，整体 29 项通过 / 0 警告 / 0 错误。
- 影响: 首个 commit 前用户会看到明确警告；`check` 的“全绿”不再等于“可恢复”。
- 备注: 警告而非错误，避免与“提交前跑 check”形成鸡生蛋死锁；提交后自动转为通过。

## C9 — 项目是知识晋升的硬闸门

- 状态: confirmed
- 日期: 2026-12-06
- 证据: `am.py kb new` 对无项目任务直接拒绝；`project link` 把本任务与两条已有知识迁移到 `agent-master`；`check_knowledge` 校验 `project` 与来源任务一致；临时副本测试通过。
- 影响: 临时任务可以自由试错，不污染全局知识；要晋升先建项目/归组。代价是晋升前多一步。
- 相关: [`projects/README.md`](../../../projects/README.md)

## C10 — 代码在任务 `work/` 孵化，主仓库只带核心

- 状态: confirmed
- 日期: 2026-12-06
- 证据: 任务模板新增 `work/.gitignore`；`check` 统计 work 待提交文件与体积；项目卡只记录 `repo` 位置。
- 影响: 代码与任务上下文同目录，便于 Agent 协作；生成物/依赖默认过滤，避免主仓库膨胀；成熟后迁出。
- 相关: [`agentic_works/README.md`](../../../agentic_works/README.md)

## 待晋升检查

- C2 可整理为“工具选型/取舍”类知识；
- C3 已晋升；
- C4/C6 可整理为“Agent 工作区设计”类知识；
- 先保留在任务内，等真实使用一轮后再判断是否值得晋升，避免早期注水。
