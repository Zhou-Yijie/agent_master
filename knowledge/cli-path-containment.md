---
id: "kb-cli-path-containment"
title: "把用户输入拼进文件路径时，必须校验解析后的父目录"
type: "pitfall"
status: "active"
tags: ["cli", "security", "path"]
source_work: "2026-12-06-agent-master-bootstrap"
created: "2026-12-06"
updated: "2026-12-06"
confidence: "high"
project: "agent-master"
---

# 把用户输入拼进文件路径时，必须校验解析后的父目录

## 一句话结论

任何把用户输入当“名字”拼进路径的 CLI，都不能只检查 `is_dir()`、存在性或字符串前缀；必须 `resolve()` 后验证父目录等于白名单根，并拒绝 `.`、`..`、路径分隔符和保留前缀，或者只从白名单目录枚举候选。

## 背景 / 问题

`am.py` 的任务命令允许用“任务名或唯一片段”定位目录。最初的分支直接执行 `exact = WORKS / reference`，只检查 `is_dir()`：

- `reference = "agentic_works/../knowledge"` 会指向 `knowledge/`；
- 该目录里有 `README.md`，于是被当成任务卡；
- 随后 `status` / `log` 会重写 `knowledge/README.md`，并创建 `knowledge/memory/journal.md`。

这是“看着像任务、实际是任意目录”的典型边界漏洞。

## 证据

- 修复前：`am.py` 的 `resolve_task()` 在 `exact` 分支没有父目录校验。
- 修复后：新增 `is_task_path()`，要求 `resolve().parent == agentic_works/` 且目录名不以 `_` 开头；路径型输入（含 `/`、`\`、`.`、`..`）必须命中任务路径，否则拒绝。
- 临时副本验证：`agentic_works/../knowledge`、`../knowledge`、`knowledge`、`_template`、`agentic_works/_template` 五种引用全部被拒；操作前后 `knowledge/README.md` 校验和不变，未生成 `knowledge/memory/`。
- 本仓库 `tools/am.py` 的 `is_task_path` / `resolve_task`；`tools/am.py check` 对模板与任务结构做校验。

## 适用条件

- 适用于：任何接受“名称/ID”并映射到目录的 CLI、脚本、Agent 工具。
- 尤其适用于：有模板目录、保留目录（`_template`）、多层目录、符号链接、大小写不敏感文件系统的场景。
- 不适用于：用户明确传绝对路径且工具设计就是“任意路径操作”的命令（那需要另一套权限模型）。

## 怎么用

1. `resolved = Path(user_input).resolve()`，不要用原字符串做判断。
2. 验证 `resolved.parent == allowed_root.resolve()`；不要用 `str.startswith`（`/root/foo` 会误匹配 `/root/foobar`）。
3. 拒绝 `.`、`..`、含 `/` 或 `\` 的“名字”输入；绝对路径单独走受控分支。
4. 拒绝保留前缀（如 `_`）和根目录本身。
5. 测试至少覆盖：`../x`、`root/../x`、绝对路径、保留目录、符号链接目录。
6. 高权限写操作在 `resolve` 后重新打开文件，防止 TOCTOU；普通个人工具至少做到解析边界校验。

## 风险 / 例外

- `resolve()` 会跟随符号链接：如果白名单根本身就是软链接，比较前要统一 `resolve`。
- macOS/Windows 大小写不敏感，必要时用 `os.path.normcase` 再比较。
- Windows 的 `\` 与 POSIX 的 `/` 都要拒绝，不能只判一种。
- 只校验父目录仍可能被“白名单目录内的符号链接”绕过；高安全场景还需 `lstat`/`O_NOFOLLOW`。

## 相关

- 来源任务：[`2026-12-06-agent-master-bootstrap`](../agentic_works/2026-12-06-agent-master-bootstrap/README.md)
- 实现：[`tools/am.py`](../tools/am.py)
- 结构约定：[`docs/architecture.md`](../docs/architecture.md)