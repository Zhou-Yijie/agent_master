# 技能：DSH 发现规则与本仓库接法

本文说明 `skills/` 如何被 DSH 发现、技能怎么写、怎么排错。操作流程另见技能 `agent-master-ops`。

> 版本相关事实（根目录、rank、frontmatter 字段）以安装版 DSH 文档为准；本文只记录当前版本下的接法与坑。

## 1. 一个必须知道的事实

DSH 的项目级技能根**只有两个**：

| Rank | 来源 | 路径 |
|---|---|---|
| 100 | `project-dsh` | `<projectRoot>/.dsh/skills` |
| 200 | `project-agents` | `<projectRoot>/.agents/skills` |

`projectRoot` = 最近的、包含 `.git` 的祖先目录。除此之外还有用户级根（`<dshHome>/skills`、`<agentsHome>/skills`）和 `customSkillDirs`。

**普通 `<projectRoot>/skills/` 不会被扫描，也不会递归发现 `**/SKILL.md`。** 所以只建 `skills/` 是不够的。

## 2. 本仓库的接法

```text
agent_master/
├── skills/                      # 规范目录：技能包都放这里
│   └── agent-master-ops/
│       └── SKILL.md
└── .dsh/
    └── skills -> ../skills      # 相对软链接，DSH 从这里发现
```

创建/修复：

```bash
ln -s ../skills .dsh/skills
tools/am.py check   # 会校验软链接存在且解析到 skills/
```

为什么用软链接而不是把内容直接放 `.dsh/skills`：

- 顶层 `skills/` 符合人的直觉，也方便其他工具直接读取；
- 只是把 DSH 的发现路径“桥接”过去，不复制内容；
- 相对链接跨机器可用，Git 会记录链接本身。

为什么优先 `.dsh/skills` 而不是 `.agents/skills`：

- `.dsh` 是 DSH 原生根，rank 100，优先级最高；
- `.agents/skills` 适合以后接入其他兼容 Agent 工具；需要时再加一个同样的软链接即可，二者同名技能不会重复展示（rank 决定胜出者）。

## 3. 技能格式

一个技能是目录包或扁平文件：

```text
skills/<name>/
├── SKILL.md          # 必需，YAML frontmatter + 指令正文
├── scripts/          # 可选，可执行脚本
├── references/       # 可选，长文档
└── assets/           # 可选，模板/图片
```

或 `skills/<name>.md`（只适合很短、无资源的技能）。

`SKILL.md` 最小示例：

```markdown
---
name: pdf-report
description: 把一组 CSV 生成带图表的 PDF 周报；当用户要求固定版式周报时使用。
whenToUse: 用户明确要 PDF 周报，或已有周报模板需要复用。
---

# PDF 周报

## 步骤

1. 读取 `references/layout.md` 的版式约定。
2. 运行 `scripts/build.py --input <csv> --out <pdf>`。
3. 检查页数、图表标题、日期。

## 约束

- 不覆盖已有文件，除非用户确认。
```

规则：

- `name` 必须 **kebab-case**，且与目录名一致；`description` 必填，控制在 500 字符内，写清“做什么 + 何时用”。
- 开发时可用 `disable-model-invocation: true` 暂时只允许人工调用；`user-invocable: false` 则只允许模型调用。
- 脚本路径相对技能目录；不要在正文里写死本机绝对路径。
- 资源文件改动不会触发目录刷新；**新增/删除技能**或改 frontmatter 才会。新技能最可靠的验证方式是新建会话。

## 4. 绝对不要在 `skills/` 根放的东西

DSH 会把扫描根的**直接子项**当作候选技能：

- `skills/README.md` → 被当成扁平技能尝试解析，frontmatter 缺失 → 警告并跳过；
- `skills/_template/SKILL.md` → 会被当成一个真实技能，出现在目录里；
- 草稿、备份、`.md` 笔记 → 同上。

因此：

- 说明文档放 `docs/`（本文）或技能包内部；
- 技能模板放 `tools/templates/skill/SKILL.md`；
- `skills/` 根只放正式技能包。

## 5. 写出一个好技能

**先判断该不该写技能**：

- 同一操作重复 3 次以上；
- 或步骤固定、易错、有顺序依赖；
- 或需要带脚本/模板才能稳定复现。

**写法**：

1. 标题一句话说明能力，`description` 写清触发条件。
2. 正文先给“最短成功路径”，再给边界与排错；长资料放 `references/`。
3. 脚本要能独立运行，参数、退出码、输出路径明确；不要依赖交互式输入。
4. 写一条最小验证（命令 + 预期输出），让未来的 Agent 能自检。
5. 不把密钥、cookie、客户数据写进技能。
6. 改完跑 `tools/am.py check`。

**技能 vs 知识**：

| | knowledge | skill |
|---|---|---|
| 回答 | 是什么/为什么/何时适用 | 按什么步骤做 |
| 形态 | 一篇结论 + 证据 | 指令 + 脚本 + 资源 |
| 复用 | 被引用、被判断 | 被加载、被执行 |
| 失败 | 过时判断误导人 | 脚本坏/步骤漏 |

## 6. 排错

| 现象 | 检查 |
|---|---|
| 技能不出现 | `.dsh/skills` 是否存在、是否指向 `../skills`、`SKILL.md` 是否在技能目录根 |
| 出现奇怪的技能 | `skills/` 根是否有 README/模板/草稿 |
| 改了正文不生效 | 正文每次加载会重读；若目录没刷新，新建会话 |
| 新技能不出现 | 新建会话最可靠；确认 frontmatter 的 `name` 合法 |
| 描述被截断 | `description` 控制在 500 字符内，触发条件写前面 |

## 7. 跨工具复用（可选）

若以后使用其他兼容 Agent 工具，可再加：

```bash
mkdir -p .agents
ln -s ../skills .agents/skills
```

DSH 会同时看到两个根，同名技能按 rank 取 `.dsh` 的版本，不会重复展示。若某个工具只认 `skills/` 实体目录，它可以直接读顶层 `skills/`。
