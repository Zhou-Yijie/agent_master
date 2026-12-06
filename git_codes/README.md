# git_codes：第三方源码的“超链接”

这里**不提交源码**。每个外部仓库在 [`manifest.json`](manifest.json) 里留一条指针：URL、固定 commit、用途、许可证。真正的克隆放在 `git_codes/<name>/`，由 `.gitignore` 排除。

```text
agent_master Git 历史
└── git_codes/manifest.json          ← 只提交这个（+ 本 README）
        │
        ├── url / commit / purpose   ← “超链接”
        ▼
  git_codes/<name>/                  ← 本地克隆，不入库
```

这样换机器时：clone agent_master → `tools/am.py link sync` → 源码按记录的 commit 重建。

## 为什么不用默认 submodule

| | manifest 指针（默认） | git submodule |
|---|---|---|
| 主仓库是否记录 commit | 是（JSON 字段） | 是（gitlink） |
| 日常操作成本 | 低，普通目录 | 高：init/update、detached HEAD、dirty 状态 |
| 本地改源码 | 自由，不影响主仓库 | 主仓库显示 dirty，易误提交 |
| 新机器恢复 | `am.py link sync` | `git submodule update --init` |
| 克隆失败的影响 | 只影响对应仓库 | 可能卡住整体流程 |
| 强绑定程度 | 约定级 | Git 级 |

结论：**默认用指针**；只有“某个依赖必须和主仓库 commit 严格绑定、且你愿意承担 submodule 成本”时，才对个别仓库切 submodule。

## manifest 字段

```json
{
  "version": 1,
  "repos": [
    {
      "name": "repo-name",
      "url": "https://github.com/owner/repo.git",
      "path": "git_codes/repo-name",
      "kind": "clone",
      "branch": "main",
      "commit": "0123456789abcdef0123456789abcdef01234567",
      "purpose": "为什么需要它：参考实现 / 依赖源码 / 对照实验",
      "license": "MIT",
      "added": "2026-12-06"
    }
  ]
}
```

| 字段 | 说明 |
|---|---|
| `name` | kebab-case，唯一，与目录名一致 |
| `url` | 克隆地址；不要写入带 token 的 URL |
| `path` | 相对仓库根，固定 `git_codes/<name>` |
| `kind` | `clone` / `submodule` |
| `branch` | 参考分支，可空 |
| `commit` | 登记时验证过的 commit；`null` 表示尚未克隆 |
| `purpose` | 必填，写清“为什么需要”，未来才能判断能否删除 |
| `license` | 许可证标识；未知写 `unknown`，不要默认 MIT |
| `added` | 登记日期 |

## 常用操作

```bash
# 登记并克隆（默认分支）
tools/am.py link add https://github.com/owner/repo.git --purpose "对照某实现"

# 指定分支 + 固定 commit（克隆后 detached checkout）
tools/am.py link add https://github.com/owner/repo.git \
  --name repo --branch main --pin <sha> --purpose "复现实验"

# 只登记、暂不克隆
tools/am.py link add https://github.com/owner/repo.git --no-clone --purpose "以后再看"

tools/am.py link list          # 清单
tools/am.py link status        # 缺失 / commit 漂移 / 本地改动
tools/am.py link sync          # 补齐缺失克隆，已有目录不动
tools/am.py link pin repo      # 把当前 HEAD 记为验证 commit
tools/am.py link remove repo   # 只删清单项，本地文件保留
```

`link sync` **不会** reset 已有仓库，避免吞掉本地改动；是否漂移由 `link status` 提示。

## 使用规则

1. **只读优先**：`git_codes/` 是参考源码，不是工作区。需要长期改动就 fork，或在任务 `notes/` 存 patch。
2. **记录用途**：`purpose` 为空或写“学习”等于没写；至少写清“看它的哪个部分、为什么”。
3. **许可证**：复制代码片段进自己的项目前先看 license；`unknown` 按“不可复制”处理。
4. **隐私**：私有仓库地址、带凭据的 URL 不进 manifest；私有仓库用本机凭据访问。
5. **体积**：超大仓库（>1GB）、含大二进制的仓库先评估是否真的需要全量克隆。
6. **禁止 `git add -f`**：一旦源码进入主仓库历史，清理成本很高。

## 新机器恢复

```bash
git clone <agent_master-url> agent_master
cd agent_master
tools/am.py link sync
tools/am.py link status
```

`sync` 会按 `commit` 做 detached checkout；如果你更想跟分支走，克隆后手动 `git switch <branch>`，再用 `link pin` 更新记录。

## 如果确实要用 submodule

只建议对 1–2 个“必须强绑定”的仓库使用：

```bash
git submodule add -f https://github.com/owner/repo.git git_codes/repo
git commit -m "chore: add repo as submodule"
```

- `-f` 是因为 `git_codes/*` 被忽略；submodule 的 gitlink 仍会被 Git 跟踪。
- 在 `manifest.json` 中补一条 `kind: "submodule"`，保持清单完整。
- 克隆主仓库的人需要 `git clone --recurse-submodules` 或 `git submodule update --init`。
- 本地修改会让主仓库显示 dirty；不要在 submodule 里做长期开发。

## 排错

| 现象 | 处理 |
|---|---|
| `link add` 要求输入账号 | 私有仓库先配置 SSH/credential；工具已关闭交互提示，避免挂起 |
| `link status` 显示 drift | 正常，本地可能更新过；确认后用 `link pin` 记录新 commit，或忽略 |
| 克隆目录被 Git 看到 | 检查 `.gitignore` 是否被改；`git check-ignore -v git_codes/<name>` |
| 想删除某仓库 | `link remove` 删清单，再手动删目录；不要 `git rm`（本来就没入库） |
