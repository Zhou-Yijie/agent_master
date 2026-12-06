#!/usr/bin/env python3
"""agent_master 工作区命令行工具。

只依赖 Python 标准库和 git。所有路径都相对仓库根目录解析。
运行 `tools/am.py --help` 查看命令。
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKS = ROOT / "agentic_works"
PROJECTS = ROOT / "projects"
KNOWLEDGE = ROOT / "knowledge"
SKILLS = ROOT / "skills"
GIT_CODES = ROOT / "git_codes"
TOOLS = ROOT / "tools"
TASK_TEMPLATE = WORKS / "_template"
PROJECT_TEMPLATE = PROJECTS / "_template"
KB_TEMPLATE = KNOWLEDGE / "_template.md"
MANIFEST = GIT_CODES / "manifest.json"

TASK_STATUSES = ["active", "paused", "blocked", "done", "archived"]
KB_TYPES = ["principle", "technique", "pitfall", "decision", "reference", "checklist"]
KB_STATUSES = ["draft", "active", "deprecated"]
STATUS_ORDER = {"active": 0, "blocked": 1, "paused": 2, "done": 3, "archived": 4, "?": 5}
KB_STATUS_ORDER = {"active": 0, "draft": 1, "deprecated": 2}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_TRACKED_BYTES = 5 * 1024 * 1024
SECRET_PATTERNS = (
    ("私钥", re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("OpenAI 风格 key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
)
BINARY_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip", ".gz", ".tgz",
    ".tar", ".docx", ".xlsx", ".pptx", ".woff", ".woff2", ".ttf", ".mp4", ".mov",
    ".mp3", ".wav", ".bin", ".pyc", ".sqlite", ".db",
}


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------

def now():
    return datetime.now()


def stamp():
    return now().strftime("%Y-%m-%d %H:%M")


def today():
    return now().strftime("%Y-%m-%d")


def fail(message, code=1):
    print("错误: " + message, file=sys.stderr)
    raise SystemExit(code)


def read_text(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


def write_text(path, text, mode=0o644):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".am-", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def append_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(text)


def rel(path):
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def is_date(value):
    return isinstance(value, str) and bool(DATE_RE.match(value))


def days_since(value):
    try:
        return (date.today() - date.fromisoformat(str(value))).days
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 简易 YAML frontmatter（只支持本仓库使用的标量、行内列表和块列表）
# ---------------------------------------------------------------------------

def parse_scalar(raw):
    value = raw.strip()
    if value and not value.startswith(('"', "'")):
        value = re.sub(r"\s+#.*$", "", value).strip()
    if value == "":
        return ""
    if value.startswith("[") and value.endswith("]"):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, list):
                return [str(item) for item in parsed]
        except Exception:
            pass
        inner = value[1:-1]
        return [item.strip().strip("\"'") for item in inner.split(",") if item.strip()]
    if value.startswith('"'):
        try:
            return json.loads(value)
        except Exception:
            return value.strip('"')
    if len(value) >= 2 and value[0] == "'" and value[-1] == "'":
        return value[1:-1]
    lowered = value.lower()
    if lowered in ("true", "yes"):
        return True
    if lowered in ("false", "no"):
        return False
    if lowered in ("null", "~"):
        return None
    return value


def parse_frontmatter(text):
    """返回 (data, body, has_frontmatter)。"""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text, False
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return {}, text, False

    data = {}
    index = 1
    while index < end:
        line = lines[index]
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            index += 1
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value == "":
            items = []
            lookahead = index + 1
            while lookahead < end:
                match = re.match(r"^\s+-\s+(.*)$", lines[lookahead])
                if not match:
                    break
                items.append(parse_scalar(match.group(1)))
                lookahead += 1
            if items:
                data[key] = items
                index = lookahead
                continue
        data[key] = parse_scalar(value)
        index += 1

    body = "\n".join(lines[end + 1:]).lstrip("\n")
    return data, body, True


def dump_frontmatter(data):
    out = ["---"]
    for key, value in data.items():
        if isinstance(value, list):
            out.append("%s: %s" % (key, json.dumps(value, ensure_ascii=False)))
        elif isinstance(value, bool):
            out.append("%s: %s" % (key, "true" if value else "false"))
        elif value is None:
            out.append("%s: null" % key)
        elif isinstance(value, (int, float)):
            out.append("%s: %s" % (key, value))
        else:
            out.append("%s: %s" % (key, json.dumps(str(value), ensure_ascii=False)))
    out.append("---")
    return "\n".join(out) + "\n"


def write_frontmatter(path, data, body):
    write_text(path, dump_frontmatter(data) + "\n" + body.lstrip("\n"))


def render(text, mapping):
    for key, value in mapping.items():
        text = text.replace("{{" + key + "}}", str(value))
    return text


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower().strip()).strip("-")


def md_cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


# ---------------------------------------------------------------------------
# 任务
# ---------------------------------------------------------------------------

def task_dirs():
    if not WORKS.exists():
        return []
    return sorted(
        path for path in WORKS.iterdir()
        if path.is_dir() and not path.name.startswith("_")
    )


def read_task(path):
    readme = Path(path) / "README.md"
    if not readme.exists():
        return None
    data, body, _ = parse_frontmatter(read_text(readme))
    return {"path": Path(path), "name": Path(path).name, "data": data, "body": body}


def is_project_path(path):
    resolved = Path(path).resolve()
    return resolved.parent == PROJECTS.resolve() and not resolved.name.startswith("_")


def project_dirs():
    if not PROJECTS.exists():
        return []
    return sorted(
        path for path in PROJECTS.iterdir()
        if path.is_dir() and not path.name.startswith("_")
    )


def read_project(path):
    readme = Path(path) / "README.md"
    if not readme.exists():
        return None
    data, body, _ = parse_frontmatter(read_text(readme))
    return {"path": Path(path), "name": Path(path).name, "data": data, "body": body}


def lookup_project(reference):
    reference = str(reference).strip()
    if not reference:
        return None
    path_like = "/" in reference or "\\" in reference or reference in (".", "..")
    candidate = Path(reference)
    if candidate.exists() and candidate.is_dir():
        resolved = candidate.resolve()
        if is_project_path(resolved):
            return resolved
        if path_like or candidate.is_absolute():
            return None
    if not path_like and not reference.startswith("_"):
        exact = PROJECTS / reference
        if exact.is_dir() and is_project_path(exact):
            return exact
    matches = [path for path in project_dirs() if reference in path.name]
    return matches[0] if len(matches) == 1 else None


def resolve_project(reference):
    path = lookup_project(reference)
    if path:
        return path
    fail("找不到项目（或名字不唯一、越出 projects/）: " + str(reference))


def project_exists(slug):
    if not slug or "/" in slug or "\\" in slug:
        return False
    path = PROJECTS / slug
    return is_project_path(path) and (path / "README.md").is_file()


def project_tasks(project_id):
    result = []
    for path in task_dirs():
        task = read_task(path)
        if task and str(task["data"].get("project") or "") == project_id:
            result.append(task)
    return result


def touch_project(project_id):
    if not project_exists(project_id):
        return
    path = PROJECTS / project_id
    project = read_project(path)
    if not project:
        return
    data = project["data"]
    data["updated"] = today()
    write_frontmatter(path / "README.md", data, project["body"])


def task_title(path):
    task = read_task(path)
    if task and task["data"].get("title"):
        return str(task["data"]["title"])
    return Path(path).name


def is_task_path(path):
    resolved = Path(path).resolve()
    return resolved.parent == WORKS.resolve() and not resolved.name.startswith("_")


def lookup_task(reference):
    reference = str(reference).strip()
    if not reference:
        return None
    path_like = "/" in reference or "\\" in reference or reference in (".", "..")
    candidate = Path(reference)
    if candidate.exists() and candidate.is_dir():
        resolved = candidate.resolve()
        if is_task_path(resolved):
            return resolved
        if path_like or candidate.is_absolute():
            return None
    if not path_like and not reference.startswith("_"):
        exact = WORKS / reference
        if exact.is_dir() and is_task_path(exact):
            return exact
    matches = [path for path in task_dirs() if reference in path.name]
    return matches[0] if len(matches) == 1 else None


def resolve_task(reference):
    path = lookup_task(reference)
    if path:
        return path
    fail("找不到任务（或名字不唯一、越出 agentic_works/）: " + str(reference))


def cmd_new(args):
    title = args.title.strip()
    if not title:
        fail("标题不能为空")
    if "\n" in title or "\r" in title:
        fail("标题不能包含换行")
    slug = (args.slug or slugify(title)).lower()
    if not slug or not SLUG_RE.match(slug):
        fail("slug 必须是 kebab-case（小写字母/数字/连字符）。中文标题请显式传 --slug，例如 --slug demo-task")
    folder = "%s-%s" % (today(), slug)
    dest = WORKS / folder
    if dest.exists():
        fail("任务目录已存在: " + rel(dest))
    if not TASK_TEMPLATE.is_dir():
        fail("缺少任务模板: " + rel(TASK_TEMPLATE))
    project = (args.project or "").strip()
    if project and not project_exists(project):
        fail("项目不存在: %s（先 am.py project new）" % project)

    shutil.copytree(
        str(TASK_TEMPLATE), str(dest),
        ignore=shutil.ignore_patterns(".DS_Store", "__pycache__", "*.pyc"),
    )
    mapping = {
        "ID": folder,
        "TITLE": title,
        "TITLE_YAML": json.dumps(title, ensure_ascii=False),
        "SLUG": slug,
        "PROJECT": project,
        "PROJECT_YAML": json.dumps(project or None, ensure_ascii=False),
        "DATE": today(),
        "TIME": now().strftime("%H:%M"),
    }
    for path in dest.rglob("*"):
        if path.is_file() and path.suffix.lower() in (".md", ".txt", ".yaml", ".yml", ".json"):
            text = read_text(path)
            if "{{" in text:
                write_text(path, render(text, mapping))

    append_text(
        dest / "memory" / "journal.md",
        "\n## %s — 创建任务\n"
        "- 请求/目标: %s\n"
        "- 动作: 初始化任务卡与记忆骨架\n"
        "- 结果/证据: `%s`\n"
        "- 决策/风险: 待补充\n"
        "- 下一步: 在任务卡中明确目标、范围与验收标准\n"
        % (stamp(), title, rel(dest)),
    )
    if project:
        touch_project(project)
    write_indexes()
    print("已创建任务: %s" % rel(dest))
    print("  任务卡: %s" % rel(dest / "README.md"))
    print("  记忆:   %s" % rel(dest / "memory" / "journal.md"))
    print("  项目:   %s" % (project or "未归类（临时任务）"))
    print("下一步: 补全目标/验收标准，然后开始工作。")


def cmd_list(args):
    rows = []
    for path in task_dirs():
        task = read_task(path)
        data = task["data"] if task else {}
        status = str(data.get("status") or "?").strip()
        project = str(data.get("project") or "").strip()
        if not args.all and status in ("done", "archived"):
            continue
        if args.project and project != args.project:
            continue
        rows.append({
            "name": path.name,
            "status": status,
            "project": project,
            "updated": str(data.get("updated") or ""),
            "title": str(data.get("title") or path.name),
            "path": rel(path),
        })
    rows.sort(key=lambda row: row["updated"], reverse=True)
    rows.sort(key=lambda row: STATUS_ORDER.get(row["status"], 9))

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    if not rows:
        print("没有匹配的任务。用 --all 查看已结束任务，或 am.py new 创建。")
        return
    for row in rows:
        print("%-8s %-10s  %-42s  %-20s  %s" % (
            row["status"], row["updated"] or "-", row["name"],
            row["project"] or "临时", row["title"],
        ))
    total = len(task_dirs())
    print("\n显示 %d / %d 个任务。" % (len(rows), total))


def cmd_status(args):
    if args.value not in TASK_STATUSES:
        fail("状态必须是: " + ", ".join(TASK_STATUSES))
    path = resolve_task(args.task)
    task = read_task(path)
    if not task:
        fail("任务缺少 README.md: " + rel(path))
    data = task["data"]
    data["status"] = args.value
    data["updated"] = today()
    write_frontmatter(path / "README.md", data, task["body"])
    write_indexes()
    print("%s -> status=%s" % (path.name, args.value))


def cmd_log(args):
    path = resolve_task(args.task)
    task = read_task(path)
    if not task:
        fail("任务缺少 README.md: " + rel(path))
    summary = " ".join(args.summary.split())
    if not summary:
        fail("摘要不能为空")
    entry = "\n## %s — %s\n" % (stamp(), summary)
    if args.body:
        entry += args.body.rstrip() + "\n"
    else:
        entry += (
            "- 请求/目标: \n"
            "- 动作: \n"
            "- 结果/证据: \n"
            "- 决策/风险: \n"
            "- 下一步: \n"
        )
    append_text(path / "memory" / "journal.md", entry)
    data = task["data"]
    data["updated"] = today()
    write_frontmatter(path / "README.md", data, task["body"])
    write_indexes()
    print("已追加日志: %s" % rel(path / "memory" / "journal.md"))


# ---------------------------------------------------------------------------
# 项目
# ---------------------------------------------------------------------------

def knowledge_for_task(task_name):
    return [
        note for note in kb_notes()
        if str(note["data"].get("source_work") or "") == task_name
    ]


def cmd_project_new(args):
    slug = args.slug.lower()
    if not SLUG_RE.match(slug):
        fail("项目 slug 必须是 kebab-case")
    title = args.title.strip()
    if not title:
        fail("项目标题不能为空")
    if "\n" in title or "\r" in title:
        fail("项目标题不能包含换行")
    dest = PROJECTS / slug
    if dest.exists():
        fail("项目目录已存在: " + rel(dest))
    if not (PROJECT_TEMPLATE / "README.md").is_file():
        fail("缺少项目模板: " + rel(PROJECT_TEMPLATE / "README.md"))
    shutil.copytree(
        str(PROJECT_TEMPLATE), str(dest),
        ignore=shutil.ignore_patterns(".DS_Store", "__pycache__", "*.pyc"),
    )
    mapping = {
        "ID": slug,
        "TITLE": title,
        "TITLE_YAML": json.dumps(title, ensure_ascii=False),
        "REPO": args.repo or "",
        "REPO_YAML": json.dumps(args.repo or "", ensure_ascii=False),
        "DATE": today(),
    }
    for path in dest.rglob("*"):
        if path.is_file() and path.suffix.lower() in (".md", ".txt", ".yaml", ".yml", ".json"):
            text = read_text(path)
            if "{{" in text:
                write_text(path, render(text, mapping))
    write_indexes()
    print("已创建项目: %s" % rel(dest))
    print("  项目卡: %s" % rel(dest / "README.md"))
    print("下一步: 开任务时加 --project %s，或用 project link 归组已有任务。" % slug)


def cmd_project_list(args):
    rows = []
    for path in project_dirs():
        project = read_project(path)
        data = project["data"] if project else {}
        tasks = project_tasks(path.name)
        rows.append({
            "name": path.name,
            "title": str(data.get("title") or path.name),
            "status": str(data.get("status") or "?"),
            "updated": str(data.get("updated") or ""),
            "total": len(tasks),
            "active": sum(1 for task in tasks if task["data"].get("status") == "active"),
            "repo": str(data.get("repo") or "-"),
        })
    rows.sort(key=lambda row: row["updated"], reverse=True)
    rows.sort(key=lambda row: STATUS_ORDER.get(row["status"], 9))
    if not rows:
        print("还没有项目。用 am.py project new 创建。")
        return
    for row in rows:
        print("%-8s %-10s %3d/%-3d  %-24s  %s" % (
            row["status"], row["updated"] or "-", row["active"], row["total"],
            row["name"], row["title"],
        ))
    print("\n共 %d 个项目。格式：活跃/总任务。" % len(rows))


def cmd_project_show(args):
    path = resolve_project(args.project)
    project = read_project(path)
    if not project:
        fail("项目缺少 README.md: " + rel(path))
    data = project["data"]
    print("%s  [%s]" % (str(data.get("title") or path.name), str(data.get("status") or "?")))
    print("  id:   %s" % path.name)
    print("  repo: %s" % (str(data.get("repo") or "-")))
    print("  file: %s" % rel(path / "README.md"))
    tasks = project_tasks(path.name)
    if not tasks:
        print("  任务: 暂无（用 am.py new --project %s 或 project link 加入）" % path.name)
        return
    print("  任务 %d 个:" % len(tasks))
    for task in tasks:
        task_data = task["data"]
        print("    %-8s %-10s %-42s %s" % (
            str(task_data.get("status") or "?"),
            str(task_data.get("updated") or "-"),
            task["name"],
            str(task_data.get("title") or task["name"]),
        ))


def cmd_project_status(args):
    if args.value not in TASK_STATUSES:
        fail("状态必须是: " + ", ".join(TASK_STATUSES))
    path = resolve_project(args.project)
    project = read_project(path)
    if not project:
        fail("项目缺少 README.md: " + rel(path))
    data = project["data"]
    data["status"] = args.value
    data["updated"] = today()
    write_frontmatter(path / "README.md", data, project["body"])
    write_indexes()
    print("%s -> status=%s" % (path.name, args.value))


def cmd_project_link(args):
    project_path = resolve_project(args.project)
    project_id = project_path.name
    task_paths = [resolve_task(value) for value in args.tasks]
    plans = []
    for task_path in task_paths:
        task = read_task(task_path)
        if not task:
            fail("任务缺少 README.md: " + rel(task_path))
        old_project = str(task["data"].get("project") or "")
        if old_project and old_project != project_id:
            fail("%s 已属于项目 %s；先 project unlink 再改归属" % (task_path.name, old_project))
        notes = knowledge_for_task(task_path.name)
        for note in notes:
            note_project = str(note["data"].get("project") or "")
            if note_project and note_project != project_id:
                fail("%s 的知识条目 %s 已属于项目 %s，无法迁移" % (
                    task_path.name, note["name"], note_project,
                ))
        plans.append((task_path, task, notes))

    for task_path, task, notes in plans:
        data = task["data"]
        data["project"] = project_id
        data["updated"] = today()
        write_frontmatter(task_path / "README.md", data, task["body"])
        for note in notes:
            note_data = note["data"]
            note_data["project"] = project_id
            note_data["updated"] = today()
            write_frontmatter(note["path"], note_data, note["body"])
        print("linked    %s -> %s%s" % (
            task_path.name, project_id,
            ("（迁移知识 %d 条）" % len(notes)) if notes else "",
        ))
    touch_project(project_id)
    write_indexes()


def cmd_project_unlink(args):
    task_path = resolve_task(args.task)
    task = read_task(task_path)
    if not task:
        fail("任务缺少 README.md: " + rel(task_path))
    old_project = str(task["data"].get("project") or "")
    if not old_project:
        fail("任务本来就不属于任何项目: " + task_path.name)
    notes = knowledge_for_task(task_path.name)
    if notes:
        fail("任务还有知识条目引用，先处理再 unlink: " + ", ".join(note["name"] for note in notes))
    data = task["data"]
    data["project"] = None
    data["updated"] = today()
    write_frontmatter(task_path / "README.md", data, task["body"])
    touch_project(old_project)
    write_indexes()
    print("unlinked  %s <- %s" % (task_path.name, old_project))


# ---------------------------------------------------------------------------
# 知识
# ---------------------------------------------------------------------------

def kb_notes():
    if not KNOWLEDGE.exists():
        return []
    notes = []
    for path in sorted(KNOWLEDGE.glob("*.md")):
        if path.name in ("INDEX.md", "README.md") or path.name.startswith("_"):
            continue
        data, body, _ = parse_frontmatter(read_text(path))
        notes.append({"path": path, "name": path.stem, "data": data, "body": body})
    return notes


def cmd_kb_new(args):
    slug = args.slug.lower()
    if not SLUG_RE.match(slug):
        fail("知识 slug 必须是 kebab-case")
    title = args.title.strip()
    if not title:
        fail("知识标题不能为空")
    if "\n" in title or "\r" in title:
        fail("知识标题不能包含换行")
    if not KB_TEMPLATE.is_file():
        fail("缺少知识模板: " + rel(KB_TEMPLATE))
    source_task = lookup_task(args.source)
    if not source_task:
        fail("来源任务不存在: %s。知识只能来自任务，且该任务必须已归入项目。" % args.source)
    task = read_task(source_task)
    if not task:
        fail("来源任务缺少 README.md: " + rel(source_task))
    project = str(task["data"].get("project") or "").strip()
    if not project:
        fail("任务 %s 尚未归入项目；临时任务的结论只能留在任务 memory。先 project new/link。" % source_task.name)
    if not project_exists(project):
        fail("任务 %s 指向的项目不存在: %s" % (source_task.name, project))
    dest = KNOWLEDGE / (slug + ".md")
    if dest.exists():
        fail("知识文件已存在: " + rel(dest))
    tags = [tag.strip() for tag in (args.tags or "").split(",") if tag.strip()]
    source = source_task.name
    mapping = {
        "SLUG": slug,
        "ID": "kb-" + slug,
        "TITLE": title,
        "TITLE_YAML": json.dumps(title, ensure_ascii=False),
        "TYPE": args.type,
        "PROJECT": project,
        "PROJECT_YAML": json.dumps(project, ensure_ascii=False),
        "TAGS": json.dumps(tags, ensure_ascii=False),
        "SOURCE": source,
        "SOURCE_YAML": json.dumps(source, ensure_ascii=False),
        "DATE": today(),
    }
    write_text(dest, render(read_text(KB_TEMPLATE), mapping))
    write_indexes()
    print("已创建知识: %s" % rel(dest))
    print("  项目: %s" % project)
    print("下一步: 填写「一句话结论」「证据」「适用条件」，再把 status 改为 active。")


def cmd_kb_list(args):
    notes = kb_notes()
    if not notes:
        print("knowledge/ 还没有条目。用 am.py kb new 创建。")
        return
    notes.sort(key=lambda note: str(note["data"].get("updated") or ""), reverse=True)
    notes.sort(key=lambda note: KB_STATUS_ORDER.get(str(note["data"].get("status") or ""), 9))
    for note in notes:
        data = note["data"]
        print("%-10s %-10s %-32s %-18s %s" % (
            str(data.get("status") or "?"),
            str(data.get("type") or "?"),
            str(data.get("id") or note["name"]),
            str(data.get("project") or "-"),
            str(data.get("title") or note["name"]),
        ))


# ---------------------------------------------------------------------------
# 索引
# ---------------------------------------------------------------------------

def project_cell(project):
    project = str(project or "").strip()
    if not project:
        return "临时"
    if project_exists(project):
        return "[%s](../projects/%s/README.md)" % (md_cell(project), project)
    return "!%s" % md_cell(project)


def task_index_text():
    rows = []
    for path in task_dirs():
        task = read_task(path)
        data = task["data"] if task else {}
        rows.append({
            "name": path.name,
            "title": str(data.get("title") or path.name),
            "status": str(data.get("status") or "?"),
            "project": str(data.get("project") or ""),
            "updated": str(data.get("updated") or ""),
        })
    rows.sort(key=lambda row: row["updated"], reverse=True)
    rows.sort(key=lambda row: STATUS_ORDER.get(row["status"], 9))

    lines = [
        "<!-- 由 tools/am.py index 生成，请勿手改 -->",
        "# 任务索引",
        "",
        "共 %d 个任务，活跃 %d 个，临时 %d 个。" % (
            len(rows),
            sum(1 for row in rows if row["status"] == "active"),
            sum(1 for row in rows if not row["project"]),
        ),
        "",
    ]
    if not rows:
        lines.append("暂无任务。用 `tools/am.py new --slug <slug> --title \"<标题>\"` 创建。")
        return "\n".join(lines) + "\n"

    lines.extend([
        "| 状态 | 更新 | 任务 | 项目 | 标题 | 记忆 |",
        "|---|---|---|---|---|---|",
    ])
    for row in rows:
        base = row["name"]
        lines.append("| %s | %s | [%s](%s/README.md) | %s | %s | [journal](%s/memory/journal.md) |" % (
            md_cell(row["status"]),
            md_cell(row["updated"] or "-"),
            md_cell(base),
            base,
            project_cell(row["project"]),
            md_cell(row["title"]),
            base,
        ))
    return "\n".join(lines) + "\n"


def kb_index_text():
    notes = kb_notes()
    notes.sort(key=lambda note: str(note["data"].get("updated") or ""), reverse=True)
    notes.sort(key=lambda note: KB_STATUS_ORDER.get(str(note["data"].get("status") or ""), 9))

    lines = [
        "<!-- 由 tools/am.py index 生成，请勿手改 -->",
        "# 知识索引",
        "",
        "共 %d 条，active %d 条。" % (
            len(notes),
            sum(1 for note in notes if note["data"].get("status") == "active"),
        ),
        "",
    ]
    if not notes:
        lines.append("暂无知识。用 `tools/am.py kb new <slug> --title \"<一句结论>\" --type technique --source <task>` 创建。")
        return "\n".join(lines) + "\n"

    lines.extend([
        "| 状态 | 类型 | 项目 | 更新 | 知识 | 标签 | 来源任务 |",
        "|---|---|---|---|---|---|---|",
    ])
    for note in notes:
        data = note["data"]
        tags = data.get("tags") or []
        if not isinstance(tags, list):
            tags = [str(tags)]
        source = str(data.get("source_work") or "-")
        if (WORKS / source).is_dir():
            source_cell = "[%s](../agentic_works/%s/README.md)" % (md_cell(source), source)
        else:
            source_cell = md_cell(source)
        lines.append("| %s | %s | %s | %s | [%s](%s.md) | %s | %s |" % (
            md_cell(data.get("status") or "?"),
            md_cell(data.get("type") or "?"),
            project_cell(data.get("project")),
            md_cell(data.get("updated") or "-"),
            md_cell(data.get("title") or note["name"]),
            note["name"],
            md_cell(", ".join(str(tag) for tag in tags) or "-"),
            source_cell,
        ))
    return "\n".join(lines) + "\n"


def project_index_text():
    rows = []
    all_tasks = task_dirs()
    for path in project_dirs():
        project = read_project(path)
        data = project["data"] if project else {}
        tasks = [
            task for task in (
                read_task(task_path) for task_path in all_tasks
            ) if task and str(task["data"].get("project") or "") == path.name
        ]
        rows.append({
            "name": path.name,
            "title": str(data.get("title") or path.name),
            "status": str(data.get("status") or "?"),
            "updated": str(data.get("updated") or ""),
            "repo": str(data.get("repo") or ""),
            "total": len(tasks),
            "active": sum(1 for task in tasks if task["data"].get("status") == "active"),
        })
    rows.sort(key=lambda row: row["updated"], reverse=True)
    rows.sort(key=lambda row: STATUS_ORDER.get(row["status"], 9))

    lines = [
        "<!-- 由 tools/am.py index 生成，请勿手改 -->",
        "# 项目索引",
        "",
        "共 %d 个项目，活跃 %d 个。" % (
            len(rows),
            sum(1 for row in rows if row["status"] == "active"),
        ),
        "",
    ]
    if not rows:
        lines.append("暂无项目。用 `tools/am.py project new --slug <slug> --title \"<标题>\"` 创建。")
        return "\n".join(lines) + "\n"

    lines.extend([
        "| 状态 | 更新 | 项目 | 标题 | 任务 | 活跃 | 仓库 |",
        "|---|---|---|---|---|---|---|",
    ])
    for row in rows:
        repo = row["repo"]
        if repo.startswith(("http://", "https://")):
            repo_cell = "[仓库](%s)" % repo
        else:
            repo_cell = md_cell(repo or "-")
        lines.append("| %s | %s | [%s](%s/README.md) | %s | %d | %d | %s |" % (
            md_cell(row["status"]),
            md_cell(row["updated"] or "-"),
            md_cell(row["name"]),
            row["name"],
            md_cell(row["title"]),
            row["total"],
            row["active"],
            repo_cell,
        ))
    return "\n".join(lines) + "\n"


def write_indexes():
    write_text(WORKS / "INDEX.md", task_index_text())
    write_text(KNOWLEDGE / "INDEX.md", kb_index_text())
    write_text(PROJECTS / "INDEX.md", project_index_text())


def cmd_index(args):
    write_indexes()
    print("已重建索引:")
    print("  " + rel(WORKS / "INDEX.md"))
    print("  " + rel(PROJECTS / "INDEX.md"))
    print("  " + rel(KNOWLEDGE / "INDEX.md"))


# ---------------------------------------------------------------------------
# git_codes 清单
# ---------------------------------------------------------------------------

def default_manifest():
    return {"version": 1, "repos": []}


def read_manifest():
    if not MANIFEST.exists():
        return default_manifest(), None
    try:
        data = json.loads(read_text(MANIFEST))
    except Exception as error:
        return default_manifest(), "manifest.json 不是合法 JSON: %s" % error
    if not isinstance(data, dict) or not isinstance(data.get("repos"), list):
        return default_manifest(), "manifest.json 顶层必须是 {version, repos: []}"
    if not all(isinstance(item, dict) for item in data["repos"]):
        return default_manifest(), "manifest.json 的 repos 必须是对象数组"
    data.setdefault("version", 1)
    return data, None


def load_manifest():
    data, error = read_manifest()
    if error:
        fail(error)
    return data


def save_manifest(data):
    data.setdefault("version", 1)
    data["repos"].sort(key=lambda item: str(item.get("name") or ""))
    write_text(MANIFEST, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def find_repo(data, name):
    for item in data["repos"]:
        if item.get("name") == name:
            return item
    return None


def repo_path(item):
    """清单路径必须严格是 git_codes/<name>，避免路径越界。"""
    name = str(item.get("name") or "")
    raw = str(item.get("path") or ("git_codes/" + name))
    path = (ROOT / raw).resolve()
    if path.parent != GIT_CODES.resolve():
        fail("清单路径必须是 git_codes/<name>: " + raw)
    if path.name != name:
        fail("清单路径与 name 不一致: " + raw)
    return path


def run_git(arguments, cwd=None):
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    try:
        return subprocess.run(
            ["git"] + arguments,
            cwd=str(cwd) if cwd else None,
            text=True,
            capture_output=True,
            env=env,
        )
    except FileNotFoundError:
        fail("未找到 git，请先安装")


def head_commit(path):
    result = run_git(["rev-parse", "HEAD"], cwd=path)
    return result.stdout.strip() if result.returncode == 0 else None


def current_branch(path):
    result = run_git(["symbolic-ref", "--quiet", "--short", "HEAD"], cwd=path)
    return result.stdout.strip() if result.returncode == 0 else None


def is_dirty(path):
    result = run_git(["status", "--porcelain"], cwd=path)
    if result.returncode != 0:
        return None
    return bool(result.stdout.strip())


def derive_repo_name(url):
    value = url.rstrip("/")
    if value.endswith(".git"):
        value = value[:-4]
    base = re.split(r"[/:]", value)[-1].lower()
    return base if SLUG_RE.match(base) else None


def cmd_link_add(args):
    if args.url.startswith("-"):
        fail("URL 不能以 - 开头")
    if args.url.startswith(("http://", "https://")):
        authority = args.url.split("://", 1)[1].split("/", 1)[0]
        if "@" in authority:
            fail("URL 不能包含用户名/密码；凭据不要写入 manifest")
    data = load_manifest()
    name = (args.name or derive_repo_name(args.url) or "").lower()
    if not name or not SLUG_RE.match(name):
        fail("无法从 URL 推断合法名字，请用 --name 指定 kebab-case 名称")
    if find_repo(data, name):
        fail("清单中已存在同名仓库: " + name)

    dest = GIT_CODES / name
    if dest.exists():
        fail("目录已存在，先移走或改名: " + rel(dest))

    record = {
        "name": name,
        "url": args.url,
        "path": "git_codes/" + name,
        "kind": "clone",
        "branch": args.branch,
        "commit": args.pin if args.no_clone else None,
        "purpose": args.purpose or "待补充",
        "license": args.license or "unknown",
        "added": today(),
    }

    if not args.no_clone:
        GIT_CODES.mkdir(parents=True, exist_ok=True)
        clone_cmd = ["git", "clone"]
        if args.branch:
            clone_cmd.extend(["--branch", args.branch])
        clone_cmd.extend([args.url, str(dest)])
        env = dict(os.environ)
        env["GIT_TERMINAL_PROMPT"] = "0"
        try:
            result = subprocess.run(clone_cmd, text=True, capture_output=True, env=env)
        except FileNotFoundError:
            fail("未找到 git，请先安装")
        if result.returncode != 0:
            if dest.exists() and not any(dest.iterdir()):
                dest.rmdir()
            fail("克隆失败: " + (result.stderr.strip() or result.stdout.strip()))

        if args.pin:
            checkout = run_git(["checkout", "--detach", args.pin], cwd=dest)
            if checkout.returncode != 0:
                if dest.parent == GIT_CODES:
                    shutil.rmtree(str(dest))
                fail("检出 %s 失败，已回滚克隆: %s" % (args.pin, checkout.stderr.strip()))
        record["commit"] = head_commit(dest)
        record["branch"] = args.branch or current_branch(dest)

    data["repos"].append(record)
    save_manifest(data)
    print("已登记: %s -> %s" % (name, record["path"]))
    print("  commit: %s" % (record["commit"] or "-"))
    print("  branch: %s" % (record["branch"] or "-"))
    print("提示: purpose/license 尽量补全；用法见 git_codes/README.md。")


def cmd_link_list(args):
    data = load_manifest()
    if not data["repos"]:
        print("git_codes 清单为空。用 am.py link add 登记。")
        return
    for item in data["repos"]:
        print("%-24s %-10s %-10s %s" % (
            str(item.get("name") or "?"),
            str(item.get("kind") or "?"),
            str(item.get("commit") or "-")[:10],
            str(item.get("purpose") or ""),
        ))


def cmd_link_status(args):
    data = load_manifest()
    repos = data["repos"]
    if args.name:
        repos = [item for item in repos if item.get("name") == args.name]
        if not repos:
            fail("清单中找不到: " + args.name)
    if not repos:
        print("git_codes 清单为空。")
        return

    for item in repos:
        name = str(item.get("name") or "?")
        path = repo_path(item)
        recorded = str(item.get("commit") or "")
        if not path.exists():
            print("missing   %-24s 未克隆。运行 am.py link sync" % name)
            continue
        head = head_commit(path)
        if not head:
            print("broken    %-24s 目录存在但不是可读的 git 仓库" % name)
            continue
        flags = []
        if recorded and not (head.startswith(recorded) or recorded.startswith(head)):
            flags.append("drift")
        if is_dirty(path):
            flags.append("dirty")
        status = "+".join(flags) if flags else "ok"
        print("%-9s %-24s HEAD=%s  recorded=%s" % (
            status, name, head[:8], recorded[:8] or "-",
        ))


def clone_entry(item):
    name = str(item.get("name") or "")
    path = repo_path(item)
    if path.exists():
        print("skip      %-24s 已存在" % name)
        return True
    url = item.get("url")
    if not url:
        print("error     %-24s 清单缺少 url" % name)
        return False
    clone_cmd = ["git", "clone"]
    branch = item.get("branch")
    if branch and not item.get("commit"):
        clone_cmd.extend(["--branch", str(branch)])
    clone_cmd.extend([str(url), str(path)])
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    try:
        result = subprocess.run(clone_cmd, text=True, capture_output=True, env=env)
    except FileNotFoundError:
        fail("未找到 git，请先安装")
    if result.returncode != 0:
        print("error     %-24s 克隆失败: %s" % (name, (result.stderr or result.stdout).strip()))
        return False
    commit = item.get("commit")
    if commit:
        checkout = run_git(["checkout", "--detach", str(commit)], cwd=path)
        if checkout.returncode != 0:
            print("error     %-24s 检出 %s 失败: %s" % (name, commit, checkout.stderr.strip()))
            return False
    print("cloned    %-24s %s" % (name, head_commit(path) or ""))
    return True


def cmd_link_sync(args):
    data = load_manifest()
    repos = data["repos"]
    if args.name:
        repos = [item for item in repos if item.get("name") == args.name]
        if not repos:
            fail("清单中找不到: " + args.name)
    if not repos:
        print("git_codes 清单为空，没有需要同步的仓库。")
        return
    ok = True
    for item in repos:
        if item.get("kind") == "submodule":
            print("skip      %-24s submodule 请用 git submodule update --init" % item.get("name"))
            continue
        ok = clone_entry(item) and ok
    if not ok:
        raise SystemExit(1)


def cmd_link_pin(args):
    data = load_manifest()
    item = find_repo(data, args.name)
    if not item:
        fail("清单中找不到: " + args.name)
    path = repo_path(item)
    if not path.exists():
        fail("本地目录不存在: " + rel(path))
    rev = args.rev or "HEAD"
    result = run_git(["rev-parse", "--verify", rev + "^{commit}"], cwd=path)
    if result.returncode != 0:
        fail("无法解析 revision: " + rev)
    item["commit"] = result.stdout.strip()
    save_manifest(data)
    print("%s -> commit %s" % (args.name, item["commit"]))


def cmd_link_remove(args):
    data = load_manifest()
    item = find_repo(data, args.name)
    if not item:
        fail("清单中找不到: " + args.name)
    path = repo_path(item)
    data["repos"] = [repo for repo in data["repos"] if repo.get("name") != args.name]
    save_manifest(data)
    print("已从清单移除: " + args.name)
    if path.exists():
        print("本地目录保留（已被忽略，可手动删除）: " + rel(path))


# ---------------------------------------------------------------------------
# 检查
# ---------------------------------------------------------------------------

class Checker:
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.passed = 0

    def ok(self, message):
        self.passed += 1
        print("  ok    " + message)

    def warn(self, message):
        self.warnings.append(message)
        print("  warn  " + message)

    def err(self, message):
        self.errors.append(message)
        print("  ERROR " + message)


def check_structure(check):
    print("== 结构 ==")
    for directory in (WORKS, PROJECTS, KNOWLEDGE, SKILLS, GIT_CODES, TOOLS, ROOT / "docs"):
        if directory.is_dir():
            check.ok("目录存在: " + rel(directory))
        else:
            check.err("缺少目录: " + rel(directory))
    for path in (
        ROOT / "README.md",
        ROOT / "AGENTS.md",
        ROOT / ".gitignore",
        MANIFEST,
        TOOLS / "am.py",
        KB_TEMPLATE,
        TASK_TEMPLATE / "README.md",
        PROJECT_TEMPLATE / "README.md",
    ):
        if path.is_file():
            check.ok("文件存在: " + rel(path))
        else:
            check.err("缺少文件: " + rel(path))

    gitignore = ROOT / ".gitignore"
    if gitignore.is_file():
        rules = read_text(gitignore)
        for token in ("/git_codes/*", "!/git_codes/manifest.json", ".env", ".DS_Store"):
            if token not in rules:
                check.warn(".gitignore 缺少关键规则: " + token)
        check.ok(".gitignore 关键规则存在")

    link = ROOT / ".dsh" / "skills"
    if not link.exists():
        check.err("缺少 .dsh/skills 软链接；运行: ln -s ../skills .dsh/skills")
    elif not link.is_symlink():
        check.err(".dsh/skills 应为软链接，而不是实体目录")
    else:
        target = os.readlink(str(link))
        if target != "../skills":
            check.warn(".dsh/skills 指向 %s，建议用相对路径 ../skills" % target)
        if link.resolve() == SKILLS.resolve():
            check.ok(".dsh/skills -> ../skills")
        else:
            check.err(".dsh/skills 解析到 %s，而不是 skills/" % link.resolve())


def check_skills(check):
    print("== 技能 ==")
    if not SKILLS.is_dir():
        check.err("skills/ 不存在")
        return
    count = 0
    for entry in sorted(SKILLS.iterdir()):
        if entry.name.startswith("."):
            continue
        if entry.is_dir():
            skill_file = entry / "SKILL.md"
            if not skill_file.is_file():
                check.err("技能目录缺少 SKILL.md: " + rel(entry))
                continue
            count += 1
            data, _, has_fm = parse_frontmatter(read_text(skill_file))
            if not has_fm:
                check.err("技能缺少 YAML frontmatter: " + rel(skill_file))
                continue
            expected = entry.name
            validate_skill(check, skill_file, data, expected)
        elif entry.suffix == ".md":
            count += 1
            data, _, has_fm = parse_frontmatter(read_text(entry))
            if not has_fm:
                check.err("技能缺少 YAML frontmatter: " + rel(entry))
                continue
            validate_skill(check, entry, data, entry.stem)
        else:
            check.warn("skills/ 根出现非技能条目: " + rel(entry))
    if count == 0:
        check.warn("skills/ 下还没有技能")
    else:
        check.ok("技能数量: %d" % count)


def validate_skill(check, path, data, expected_name):
    name = data.get("name")
    description = data.get("description")
    if not name:
        check.err("技能缺少 name: " + rel(path))
    elif not isinstance(name, str) or not SLUG_RE.match(name):
        check.err("技能 name 不是 kebab-case: " + rel(path))
    elif name != expected_name:
        check.err("技能 name (%s) 与目录/文件名 (%s) 不一致: %s" % (name, expected_name, rel(path)))
    else:
        check.ok("技能名合法: " + name)
    if not description or not str(description).strip():
        check.err("技能缺少 description: " + rel(path))
    elif len(str(description)) > 500:
        check.warn("技能 description 超过 500 字符，可能被截断: " + rel(path))
    for key in ("disable-model-invocation", "user-invocable"):
        if key in data and not isinstance(data[key], bool):
            check.err("%s 必须是布尔值: %s" % (key, rel(path)))


def check_templates(check):
    print("== 模板 ==")
    task_template = TASK_TEMPLATE / "README.md"
    if not task_template.is_file():
        check.err("缺少任务模板: " + rel(task_template))
    else:
        text = read_text(task_template)
        for token in ("{{ID}}", "{{TITLE_YAML}}", "{{PROJECT_YAML}}", "{{DATE}}"):
            if token not in text:
                check.err("任务模板缺少占位符 " + token)
        data, _, has_fm = parse_frontmatter(text)
        if not has_fm:
            check.err("任务模板缺少 frontmatter")
        elif data.get("status") != "active":
            check.warn("任务模板的初始 status 不是 active")
        check.ok("任务模板占位符完整")
    for name in ("journal.md", "conclusions.md", "open-questions.md"):
        path = TASK_TEMPLATE / "memory" / name
        if not path.is_file():
            check.err("任务模板缺少 memory/" + name)
    for name in ("work/.gitkeep", "work/.gitignore"):
        path = TASK_TEMPLATE / name
        if not path.is_file():
            check.err("任务模板缺少 work 脚手架: " + name)
    if (TASK_TEMPLATE / "work" / ".gitignore").is_file():
        check.ok("任务模板 work/ 脚手架存在")
    if not KB_TEMPLATE.is_file():
        check.err("缺少知识模板: " + rel(KB_TEMPLATE))
    else:
        text = read_text(KB_TEMPLATE)
        for token in ("{{ID}}", "{{TITLE_YAML}}", "{{TYPE}}", "{{PROJECT_YAML}}", "{{TAGS}}", "{{SOURCE_YAML}}", "{{DATE}}"):
            if token not in text:
                check.err("知识模板缺少占位符 " + token)
        check.ok("知识模板占位符完整")
    project_template = PROJECT_TEMPLATE / "README.md"
    if not project_template.is_file():
        check.err("缺少项目模板: " + rel(project_template))
    else:
        text = read_text(project_template)
        for token in ("{{ID}}", "{{TITLE_YAML}}", "{{REPO_YAML}}", "{{DATE}}"):
            if token not in text:
                check.err("项目模板缺少占位符 " + token)
        check.ok("项目模板占位符完整")
    skill_template = TOOLS / "templates" / "skill" / "SKILL.md"
    if skill_template.is_file():
        check.ok("技能模板存在")
    else:
        check.warn("缺少技能模板: " + rel(skill_template))


def check_projects(check):
    print("== 项目 ==")
    projects = project_dirs()
    if not projects:
        check.warn("projects/ 还没有项目")
    kb_ids = set()
    for note in kb_notes():
        note_id = note["data"].get("id")
        if isinstance(note_id, str):
            kb_ids.add(note_id)
    for path in projects:
        project = read_project(path)
        if not project:
            check.err("项目缺少 README.md: " + rel(path))
            continue
        data = project["data"]
        label = path.name
        for key in ("id", "title", "status", "created", "updated"):
            if not data.get(key):
                check.err("%s 缺少 frontmatter 字段 %s" % (label, key))
        if data.get("id") and data["id"] != label:
            check.err("%s 的 id 应为目录名" % label)
        if not SLUG_RE.match(label):
            check.err("项目目录名不是 kebab-case: " + label)
        if data.get("status") not in TASK_STATUSES:
            check.err("%s 的 status 非法: %s" % (label, data.get("status")))
        for key in ("created", "updated"):
            if data.get(key) and not is_date(data[key]):
                check.err("%s 的 %s 不是 YYYY-MM-DD: %s" % (label, key, data[key]))
        related = data.get("related_knowledge", [])
        if related and not isinstance(related, list):
            check.warn("%s 的 related_knowledge 应为列表" % label)
        elif isinstance(related, list):
            for ref in related:
                ref = str(ref)
                candidate = ref if ref.startswith("kb-") else "kb-" + ref
                if candidate not in kb_ids:
                    check.warn("%s 的 related_knowledge 找不到: %s" % (label, ref))
        tasks = project_tasks(label)
        check.ok("%s: %d 个任务" % (label, len(tasks)))
    if projects:
        check.ok("项目数量: %d" % len(projects))


def check_tasks(check):
    print("== 任务 ==")
    tasks = task_dirs()
    if not tasks:
        check.warn("agentic_works/ 还没有任务")
    kb_ids = set()
    for note in kb_notes():
        note_id = note["data"].get("id")
        if isinstance(note_id, str):
            kb_ids.add(note_id)
    manifest, _ = read_manifest()
    repo_names = {
        str(item.get("name")) for item in manifest["repos"] if item.get("name")
    }
    task_names = {path.name for path in tasks}
    for path in tasks:
        task = read_task(path)
        if not task:
            check.err("任务缺少 README.md: " + rel(path))
            continue
        data = task["data"]
        label = path.name
        for key in ("id", "title", "status", "created", "updated"):
            if not data.get(key):
                check.err("%s 缺少 frontmatter 字段 %s" % (label, key))
        if data.get("id") and data["id"] != label:
            check.err("%s 的 id 应为目录名" % label)
        if "project" not in data:
            check.err("%s 缺少 frontmatter 字段 project（临时任务写 null）" % label)
        project = data.get("project")
        if project not in (None, ""):
            if not isinstance(project, str):
                check.err("%s 的 project 应为字符串或 null" % label)
            elif not project_exists(project):
                check.err("%s 指向的项目不存在: %s" % (label, project))
        status = data.get("status")
        if status not in TASK_STATUSES:
            check.err("%s 的 status 非法: %s" % (label, status))
        for key in ("created", "updated"):
            if data.get(key) and not is_date(data[key]):
                check.err("%s 的 %s 不是 YYYY-MM-DD: %s" % (label, key, data[key]))
        if data.get("created") and data.get("updated") and data["updated"] < data["created"]:
            check.warn("%s 的 updated 早于 created" % label)
        for name in ("journal.md", "conclusions.md", "open-questions.md"):
            mem = path / "memory" / name
            if not mem.is_file():
                check.err("%s 缺少 memory/%s" % (label, name))
        for name in ("notes", "artifacts"):
            if not (path / name).is_dir():
                check.warn("%s 缺少 %s/ 目录" % (label, name))
        work = path / "work"
        if not work.is_dir():
            check.warn("%s 缺少 work/ 目录（代码孵化位置）" % label)
        elif not (work / ".gitignore").is_file():
            check.warn("%s 的 work/ 缺少 .gitignore（易把生成物带进仓库）" % label)
        if "{{" in str(data.get("title") or ""):
            check.err("%s 的标题还有模板占位符" % label)

        related_kb = data.get("related_knowledge", [])
        if related_kb and not isinstance(related_kb, list):
            check.warn("%s 的 related_knowledge 应为列表" % label)
        elif isinstance(related_kb, list):
            for ref in related_kb:
                ref = str(ref)
                candidate = ref if ref.startswith("kb-") else "kb-" + ref
                if candidate not in kb_ids:
                    check.warn("%s 的 related_knowledge 找不到: %s" % (label, ref))
        related_repos = data.get("related_git_codes", [])
        if related_repos and not isinstance(related_repos, list):
            check.warn("%s 的 related_git_codes 应为列表" % label)
        elif isinstance(related_repos, list):
            for ref in related_repos:
                if str(ref) not in repo_names:
                    check.warn("%s 的 related_git_codes 找不到: %s" % (label, ref))
        related_tasks = data.get("related_tasks", [])
        if related_tasks and not isinstance(related_tasks, list):
            check.warn("%s 的 related_tasks 应为列表" % label)
        elif isinstance(related_tasks, list):
            for ref in related_tasks:
                if str(ref) not in task_names:
                    check.warn("%s 的 related_tasks 找不到: %s" % (label, ref))
        claims = data.get("claims", [])
        if claims and not isinstance(claims, list):
            check.warn("%s 的 claims 应为列表" % label)

        conclusions_path = path / "memory" / "conclusions.md"
        open_questions_path = path / "memory" / "open-questions.md"
        if status in ("done", "archived"):
            if conclusions_path.is_file() and not re.search(r"^## C\d+\b", read_text(conclusions_path), re.M):
                check.warn("%s 已是 %s，但 conclusions 没有编号结论（C1…）" % (label, status))
            if open_questions_path.is_file() and re.search(r"^- \[ \]", read_text(open_questions_path), re.M):
                check.warn("%s 已是 %s，但仍有未勾选的未决问题" % (label, status))
        if status == "active" and data.get("updated"):
            age = days_since(data["updated"])
            if age is not None and age > 90:
                check.warn("%s 已 %d 天未更新，考虑 paused/done/archived" % (label, age))
            elif age is not None and age > 30:
                check.warn("%s 已 %d 天未更新，考虑回顾" % (label, age))
    if tasks:
        check.ok("任务数量: %d" % len(tasks))


def check_knowledge(check):
    print("== 知识 ==")
    subdirs = [path for path in KNOWLEDGE.iterdir() if path.is_dir()] if KNOWLEDGE.is_dir() else []
    for path in subdirs:
        check.warn("knowledge/ 目前按平铺设计，子目录不进入索引: " + rel(path))
    notes = kb_notes()
    if not notes:
        check.warn("knowledge/ 还没有条目")
    seen = set()
    for note in notes:
        data = note["data"]
        label = note["name"]
        for key in ("id", "title", "type", "status", "project", "source_work", "created", "updated"):
            if not data.get(key):
                check.err("%s 缺少 frontmatter 字段 %s" % (label, key))
        expected_id = "kb-" + label
        if data.get("id") and data["id"] != expected_id:
            check.err("%s 的 id 应为 %s" % (label, expected_id))
        note_id = data.get("id")
        if isinstance(note_id, str) and note_id:
            if note_id in seen:
                check.err("重复的知识 id: %s" % note_id)
            seen.add(note_id)
        if not SLUG_RE.match(label):
            check.err("知识文件名不是 kebab-case: " + label)
        if data.get("type") not in KB_TYPES:
            check.err("%s 的 type 非法: %s" % (label, data.get("type")))
        if data.get("status") not in KB_STATUSES:
            check.err("%s 的 status 非法: %s" % (label, data.get("status")))
        for key in ("created", "updated"):
            if data.get(key) and not is_date(data[key]):
                check.err("%s 的 %s 不是 YYYY-MM-DD" % (label, key))
        project = str(data.get("project") or "")
        if project and not project_exists(project):
            check.err("%s 指向的项目不存在: %s" % (label, project))
        source = str(data.get("source_work") or "")
        source_task = lookup_task(source) if source else None
        if not source_task:
            check.err("%s 的 source_work 必须是已存在的任务: %s" % (label, source))
        else:
            source_data = read_task(source_task)["data"]
            source_project = str(source_data.get("project") or "")
            if source_project != project:
                check.err("%s 的项目 %s 与来源任务 %s 的项目 %s 不一致" % (
                    label, project or "-", source_task.name, source_project or "-",
                ))
        if note["path"].stat().st_size > 64 * 1024:
            check.warn("%s 超过 64KB，考虑拆分" % label)
    if notes:
        check.ok("知识数量: %d" % len(notes))


def check_indexes(check):
    print("== 索引 ==")
    expected = [
        (WORKS / "INDEX.md", task_index_text(), "任务索引"),
        (PROJECTS / "INDEX.md", project_index_text(), "项目索引"),
        (KNOWLEDGE / "INDEX.md", kb_index_text(), "知识索引"),
    ]
    for path, text, label in expected:
        if not path.is_file():
            check.err("缺少%s: %s（运行 am.py index）" % (label, rel(path)))
        elif read_text(path) != text:
            check.err("%s已过期: %s（运行 am.py index）" % (label, rel(path)))
        else:
            check.ok("%s已同步" % label)


def check_manifest(check):
    print("== git_codes ==")
    data, error = read_manifest()
    if error:
        check.err(error)
        return
    if not data["repos"]:
        check.ok("清单为空")
    seen = set()
    for item in data["repos"]:
        name = str(item.get("name") or "")
        if not name or not SLUG_RE.match(name):
            check.err("仓库 name 非法: %r" % name)
        if name in seen:
            check.err("重复的仓库 name: " + name)
        seen.add(name)
        if item.get("kind") not in ("clone", "submodule"):
            check.err("%s 的 kind 非法: %s" % (name, item.get("kind")))
        expected_path = "git_codes/" + name
        if item.get("path") != expected_path:
            check.err("%s 的 path 必须是 %s（防止路径越界）" % (name, expected_path))
        if not item.get("url"):
            check.warn("%s 缺少 url" % name)
        if str(item.get("purpose") or "").strip() in ("", "待补充"):
            check.warn("%s 缺少 purpose" % name)
        if str(item.get("license") or "").strip() in ("", "unknown"):
            check.warn("%s 未记录 license" % name)
        commit = item.get("commit")
        if commit and (not isinstance(commit, str) or len(commit) < 7):
            check.warn("%s 的 commit 看起来不合法" % name)
        if item.get("path") == expected_path:
            path = ROOT / expected_path
            if not path.exists():
                check.warn("%s 尚未克隆（am.py link sync）" % name)
    if data["repos"]:
        check.ok("清单条目: %d" % len(data["repos"]))


def check_recovery(check):
    print("== 可恢复性 ==")
    result = run_git(["ls-files", "-z"], cwd=ROOT)
    if result.returncode != 0:
        check.warn("无法检查 Git 跟踪状态")
        return
    tracked = {item for item in result.stdout.split("\0") if item}
    required = (
        "README.md",
        "AGENTS.md",
        "tools/am.py",
        ".dsh/skills",
        "agentic_works/_template/README.md",
        "projects/_template/README.md",
        "projects/INDEX.md",
        "knowledge/_template.md",
        "git_codes/manifest.json",
    )
    missing = [path for path in required if path not in tracked]
    if missing:
        check.warn("框架尚未入库，clone 无法恢复；先 git add/commit。缺失: " + ", ".join(missing))
    else:
        check.ok("框架关键文件已入库")


def candidate_files():
    """已跟踪 + 未被忽略的未跟踪文件；忽略文件不参与。"""
    result = run_git(["ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT)
    if result.returncode != 0:
        return None
    return [item for item in result.stdout.split("\0") if item]


def check_hygiene(check):
    print("== 入库卫生 ==")
    files = candidate_files()
    if files is None:
        check.warn("无法读取 git 文件列表，跳过卫生检查")
        return
    data, _ = read_manifest()
    submodules = {
        str(item.get("path"))
        for item in data["repos"] if item.get("kind") == "submodule"
    }
    forbidden = re.compile(
        r"^(\.DS_Store|\.env|id_rsa|id_ed25519|\.netrc|credentials(\.(json|ya?ml|txt|ini|cfg))?|.*\.pem|.*\.key|.*\.p12)$"
    )
    for name in files:
        base = Path(name).name
        if base == ".env.example":
            continue
        if base == ".env" or (base.startswith(".env.") and base != ".env.example"):
            check.err("疑似密钥文件会被提交: " + name)
        elif forbidden.match(base):
            check.err("敏感/垃圾文件会被提交: " + name)
        if name.startswith("git_codes/"):
            allowed = name in ("git_codes/README.md", "git_codes/manifest.json") or name in submodules
            if not allowed:
                check.err("git_codes 源码会被提交: " + name)
    check.ok("已检查 %d 个待提交文件" % len(files))

    content_hits = 0
    for name in files:
        path = ROOT / name
        if not path.is_file() or path.stat().st_size > MAX_TRACKED_BYTES:
            continue
        if path.suffix.lower() in BINARY_SUFFIXES:
            continue
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if b"\0" in raw[:4096]:
            continue
        text = raw.decode("utf-8", errors="ignore")
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                check.err("疑似密钥内容: %s（%s）" % (name, label))
                content_hits += 1
                break
    if content_hits == 0:
        check.ok("未发现常见密钥模式")

    large = []
    for name in files:
        path = ROOT / name
        if path.is_file() and path.stat().st_size > MAX_TRACKED_BYTES:
            large.append((name, path.stat().st_size))
    for name, size in large:
        check.err("待提交文件超过 5MiB: %s (%.1f MiB)，请移出或加入 .gitignore" % (name, size / 1024 / 1024))
    if not large:
        check.ok("没有超过 5MiB 的待提交文件")

    work_files = [
        name for name in files
        if re.match(r"^agentic_works/[^/]+/work/", name)
    ]
    work_bytes = sum((ROOT / name).stat().st_size for name in work_files)
    if len(work_files) > 100 or work_bytes > 2 * 1024 * 1024:
        check.warn("work/ 待提交内容偏多：%d 个文件，%.1f MiB；只带核心代码，其余忽略或迁出" % (
            len(work_files), work_bytes / 1024 / 1024,
        ))
    elif work_files:
        check.ok("work/ 待提交文件 %d 个，%.1f MiB" % (len(work_files), work_bytes / 1024 / 1024))


def cmd_check(args):
    check = Checker()
    check_structure(check)
    check_templates(check)
    check_projects(check)
    check_skills(check)
    check_tasks(check)
    check_knowledge(check)
    check_indexes(check)
    check_manifest(check)
    check_hygiene(check)
    check_recovery(check)
    print("")
    print("检查完成: %d 项通过，%d 个警告，%d 个错误。" % (
        check.passed, len(check.warnings), len(check.errors),
    ))
    if check.errors:
        print("请先修复错误；警告可后续处理。", file=sys.stderr)
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="am.py",
        description="agent_master 工作区工具：任务、知识、源码指针、索引与体检。",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    new = sub.add_parser("new", help="创建任务工作区")
    new.add_argument("--title", required=True, help="任务标题（中文可用）")
    new.add_argument("--slug", help="kebab-case 短名；中文标题必须指定")
    new.add_argument("--project", help="归入的项目 slug；省略则为临时任务")
    new.set_defaults(func=cmd_new)

    listing = sub.add_parser("list", help="列出任务")
    listing.add_argument("--all", action="store_true", help="包含 done/archived")
    listing.add_argument("--project", help="只看某个项目")
    listing.add_argument("--json", action="store_true", help="输出 JSON")
    listing.set_defaults(func=cmd_list)

    status = sub.add_parser("status", help="更新任务状态")
    status.add_argument("task", help="任务目录名或唯一片段")
    status.add_argument("value", choices=TASK_STATUSES)
    status.set_defaults(func=cmd_status)

    log = sub.add_parser("log", help="向任务 journal 追加一条记录")
    log.add_argument("task", help="任务目录名或唯一片段")
    log.add_argument("summary", help="一句话标题")
    log.add_argument("--body", help="正文；省略时生成五段式空模板")
    log.set_defaults(func=cmd_log)

    index = sub.add_parser("index", help="重建任务/知识索引")
    index.set_defaults(func=cmd_index)

    check = sub.add_parser("check", help="检查结构、技能、索引、清单与入库卫生")
    check.set_defaults(func=cmd_check)

    project = sub.add_parser("project", help="长期项目操作")
    project_sub = project.add_subparsers(dest="project_command", required=True)
    project_new = project_sub.add_parser("new", help="创建项目")
    project_new.add_argument("--slug", required=True, help="kebab-case 项目 id")
    project_new.add_argument("--title", required=True, help="项目标题")
    project_new.add_argument("--repo", default="", help="代码仓库 URL/路径")
    project_new.set_defaults(func=cmd_project_new)
    project_list = project_sub.add_parser("list", help="列出项目")
    project_list.set_defaults(func=cmd_project_list)
    project_show = project_sub.add_parser("show", help="查看项目与任务")
    project_show.add_argument("project")
    project_show.set_defaults(func=cmd_project_show)
    project_status = project_sub.add_parser("status", help="更新项目状态")
    project_status.add_argument("project")
    project_status.add_argument("value", choices=TASK_STATUSES)
    project_status.set_defaults(func=cmd_project_status)
    project_link = project_sub.add_parser("link", help="把任务归入项目")
    project_link.add_argument("project")
    project_link.add_argument("tasks", nargs="+", help="任务目录名或唯一片段")
    project_link.set_defaults(func=cmd_project_link)
    project_unlink = project_sub.add_parser("unlink", help="把任务移出项目")
    project_unlink.add_argument("task")
    project_unlink.set_defaults(func=cmd_project_unlink)

    kb = sub.add_parser("kb", help="知识操作")
    kb_sub = kb.add_subparsers(dest="kb_command", required=True)
    kb_new = kb_sub.add_parser("new", help="创建知识条目")
    kb_new.add_argument("slug", help="kebab-case 文件名")
    kb_new.add_argument("--title", required=True, help="写成一句结论")
    kb_new.add_argument("--type", required=True, choices=KB_TYPES)
    kb_new.add_argument("--tags", default="", help="逗号分隔")
    kb_new.add_argument("--source", required=True, help="来源任务目录名或链接")
    kb_new.set_defaults(func=cmd_kb_new)
    kb_list = kb_sub.add_parser("list", help="列出知识")
    kb_list.set_defaults(func=cmd_kb_list)

    link = sub.add_parser("link", help="git_codes 指针管理")
    link_sub = link.add_subparsers(dest="link_command", required=True)
    link_add = link_sub.add_parser("add", help="登记并（默认）克隆仓库")
    link_add.add_argument("url")
    link_add.add_argument("--name")
    link_add.add_argument("--purpose", default="")
    link_add.add_argument("--branch")
    link_add.add_argument("--pin")
    link_add.add_argument("--license", default="")
    link_add.add_argument("--no-clone", action="store_true")
    link_add.set_defaults(func=cmd_link_add)
    link_list = link_sub.add_parser("list", help="列出清单")
    link_list.set_defaults(func=cmd_link_list)
    link_status = link_sub.add_parser("status", help="查看克隆状态")
    link_status.add_argument("--name")
    link_status.set_defaults(func=cmd_link_status)
    link_sync = link_sub.add_parser("sync", help="补齐缺失克隆")
    link_sync.add_argument("--name")
    link_sync.set_defaults(func=cmd_link_sync)
    link_pin = link_sub.add_parser("pin", help="记录验证过的 commit")
    link_pin.add_argument("name")
    link_pin.add_argument("--rev", help="默认 HEAD")
    link_pin.set_defaults(func=cmd_link_pin)
    link_remove = link_sub.add_parser("remove", help="从清单移除（保留本地文件）")
    link_remove.add_argument("name")
    link_remove.set_defaults(func=cmd_link_remove)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
