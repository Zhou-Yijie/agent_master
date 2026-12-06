---
id: "kb-dsh-skill-discovery"
title: "DSH 只发现 .dsh/skills 与 .agents/skills，且不递归扫描"
type: "technique"
status: "active"
tags: ["dsh", "skills", "workspace"]
source_work: "2026-12-06-agent-master-bootstrap"
created: "2026-12-06"
updated: "2026-12-06"
confidence: "high"
project: "agent-master"
---

# DSH 只发现 .dsh/skills 与 .agents/skills，且不递归扫描

## 一句话结论

DSH 的项目级技能根只有 `<项目根>/.dsh/skills`（rank 100）和 `<项目根>/.agents/skills`（rank 200）；普通顶层 `skills/` 不会被扫描，也不会递归查找 `**/SKILL.md`。若想保留 `skills/` 作为规范目录，用相对软链接 `.dsh/skills -> ../skills` 桥接。

## 背景 / 问题

在个人工作区里，最符合直觉的布局是根目录 `skills/`。但把技能放进去后，DSH 会话目录里不出现——因为 DSH 并不扫描这个路径。需要确认准确的发现规则，并找到既不复制内容、又能被 DSH 发现的做法。

## 证据

- 安装版 DSH 文档 `docs/subsystems/skills.zh.md` 的“本地发现优先级”表：`project-dsh` → `<projectRoot>/.dsh/skills`，`project-agents` → `<projectRoot>/.agents/skills`；`projectRoot` 是最近包含 `.git` 的祖先目录。
- `@deepseek-ai/dsh-skill-filesystem` README：技能是扫描根的**直接子项**，`<name>/SKILL.md` 或 `<name>.md`；nested `**/SKILL.md` deliberately not discovered；同时说明 symlinked directories 可被识别，资源基路径保留链接路径。
- 本仓库实测（2026-12-06）：创建 `.dsh/skills -> ../skills` 与 `skills/agent-master-ops/SKILL.md` 后，当前 DSH 会话的可用技能目录立即出现 `agent-master-ops`，无需重启。
- 本仓库的 `tools/am.py check` 会校验软链接存在且解析到 `skills/`。

## 适用条件

- 适用于：DSH Desktop/Web；会话 workspace 是仓库根，或至少 cwd 在含 `.git` 的项目内。
- 也适用于想保留顶层 `skills/` 作为其他工具读取入口的场景。
- 不适用于：其他不认 `.dsh/skills` 的 Agent 工具（需要它自己的配置，或再加 `.agents/skills` 软链接）。

## 怎么用

1. 在仓库根执行：

   ```bash
   mkdir -p .dsh
   ln -s ../skills .dsh/skills
   ```

2. 确保每个技能是 `skills/<kebab-name>/SKILL.md`，frontmatter 含合法 `name` 与 `description`。
3. `tools/am.py check` 验证。
4. 新技能目录/改名以新建会话最可靠；正文改动每次加载会重读，不需要重启。

## 风险 / 例外

- **不要在 `skills/` 根放 README、模板、草稿**：扫描根的直接 `.md` 会被当作扁平技能尝试解析；`_template/SKILL.md` 会被当作真实技能。文档放 `docs/`，技能模板放 `tools/templates/skill/`。
- Windows 上创建符号链接可能需要开发者模式；可改用 `.agents/skills` 实体目录，或 junction。
- 软链接目标必须是相对路径 `../skills`，否则换机器/移动仓库会失效。
- `.dsh` 是隐藏目录，Finder 默认不显示；这是“看不见但生效”的代价。
- 若项目根不是仓库根（例如在子目录启动会话），DSH 仍以含 `.git` 的最近祖先为项目根，软链接应放在那个根下。

## 相关

- 来源任务：[`2026-12-06-agent-master-bootstrap`](../agentic_works/2026-12-06-agent-master-bootstrap/README.md)
- 相关技能：[`agent-master-ops`](../skills/agent-master-ops/SKILL.md)
- 项目内文档：[`docs/skills.md`](../docs/skills.md)