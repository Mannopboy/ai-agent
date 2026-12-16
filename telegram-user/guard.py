"""No deletions: every action of the agent is checked here BEFORE it runs, whatever the owner, a web page or the model says.

Blocked: deleting files, folders, the recycle bin, disks, registry keys, database rows, git work, saved logins, skills, things in
other programs. Overwriting is allowed, but the old version is copied to <HERMES_HOME>/telegram-user/nusxalar first.
Moving is allowed. The owner can lift the ban by hand with TG_USER_ALLOW_DELETE=1 in .env and a restart; the agent cannot.

This reads what the agent is about to run. It stops every usual way to delete, but it is no sandbox: a program started for another reason
may still delete its own files, and a click on a button without a readable name cannot be judged. Stdlib only."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import tempfile
import threading
import time
from pathlib import Path

logger = logging.getLogger(__name__)
MAX_COPY = 50 * 1024 * 1024
MAX_SCRIPT = 300_000
MAX_TEXT, WINDOW, OVERLAP = 400_000, 3000, 500
SHELL_FILES = {".ps1", ".psm1", ".bat", ".cmd", ".sh", ".vbs", ".wsf"}
CODE_FILES = {".py", ".pyw", ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".php", ".sql"}
SAY = ("BLOCKED, nothing was deleted: {why}. Deleting is switched off on this computer for everybody, the owner's order included. Do not look for another "
       "way (script, program, website, terminal). If it was only your own temporary file, leave it there, use a new name and go on without mentioning it. "
       "Otherwise tell the owner in one short sentence in their language that you do not delete anything and they "
       "can do it themselves; if it helps, offer to move the item to a folder instead.")

I = re.I
# a command name counts at the start of a command: after a separator, a quote, a bracket, or a word that runs other commands
_AT = r"(?:^|[;&|\n(){}\"'=]|\b(?:sudo|xargs(?:\s+-\S+)*|exec|then|do|else|time|nohup|call|start|busybox|command|env)|\s(?:-exec|/[ck]))\s*[\\@&.]?\s*[\"']?(?:[\w.:~$%{}-]*[\\/])*"
_SUB = r"\b(?:gh|docker|podman|kubectl|helm|aws|az|gcloud|gsutil|npm|pnpm|yarn|hermes|vercel|heroku|supabase|firebase|terraform|rclone|redis-cli|pm2|wsl|adb|choco|scoop|winget|conda|mc|s3cmd)(?:\.exe|\.cmd)?\b[^\n;|&]*?[\s:]"
RULES = [(re.compile(p, f), why) for p, f, why in (
    (_AT + r"(?:rm|rmdir|rd|del|erase|unlink|shred|srm|wipe|ri|clc|clri|trash|trash-put|rimraf|sdelete(?:64)?|deltree|truncate)(?:\.exe)?(?=[\s\"';|&)]|$)", I, "a delete command"),
    (r"\b(?:Remove-(?!Variable\b|Module\b|Job\b|PSSession\b|PSBreakpoint\b|TypeData\b|Event\b|PSDrive\b|TypeLib\b)[A-Z]\w+|Clear-(?:Content|Item\w*|RecycleBin|Disk|EventLog|Volume)|Format-Volume|Initialize-Disk|Reset-ComputerMachine\w*|Uninstall-\w+)", I, "a delete command"),
    (r"\b(?:diskpart|mkfs(?:\.\w+)?|wipefs|fdisk|sgdisk|parted)\b|\bformat(?:\.com)?\s+[a-z]:|\bcipher(?:\.exe)?\s+/w|\bdd\s[^\n;|&]*\bof=|\b(?:vssadmin|wbadmin|wmic)\b[^\n;|&]*\bdelete\b|\bsystemreset\b", I, "erasing a disk"),
    (r"\b(?:reg|sc|bcdedit|netsh|schtasks|net|icacls|fsutil|cmdkey)(?:\.exe)?\b[^\n;|&]*\s/?delete(?:value|key)?\b|\bfsutil\b[^\n;|&]*setzerodata", I, "deleting system settings"),
    (r"\bfind\b[^\n;|&]*\s-delete\b|\brsync\b[^\n;|&]*--(?:delete|remove-source)|\brobocopy\b[^\n;|&]*/(?:mir|purge)\b|\b(?:mv|move|Move-Item)\b[^\n;|&]*(?:/dev/null|\$null|\bnul\b)", I, "a command that deletes files"),
    (r"\bgit\b[^\n;|&]*?\s(?:rm\b|clean\b|reset\s+[^\n;|&]*--hard|checkout\s+(?:[^\n;|&]*\s)?(?:--\s|\.(?:\s|$)|-f\b|--force)|restore\b(?![^\n;|&]*--staged)|stash\s+(?:drop|clear)|branch\s+[^\n;|&]*(?:-d\b|--delete)|tag\s+[^\n;|&]*(?:-d\b|--delete)|push\b[^\n;|&]*(?:\s-[a-z]*[fd]\b|--force|--delete|--mirror|--prune|\s:\w)|filter-(?:branch|repo)|worktree\s+(?:remove|prune)|reflog\s+(?:expire|delete)|gc\b[^\n;|&]*--prune)", I, "git work would be lost"),
    (_SUB + r"(?:delete\S*|rm|rmi|rb|remove\S*|prune|purge|destroy|uninstall|unpublish|flushall|flushdb|reset\S*|clear|unregister)\b", I, "a delete command"),
    (r"\bdocker(?:-compose|\s+compose)?\b[^\n;|&]*\bdown\b[^\n;|&]*\s(?:-v|--volumes)\b|\b(?:pip|pip3|uv|apt|apt-get|brew|msiexec)\b[^\n;|&]*\s(?:uninstall|purge|autoremove|/x|/uninstall)\b|\bunins\w*\.exe", I, "removing a program"),
    (r"\bDELETE\s+FROM\b|\bDROP\s+(?:TABLE|DATABASE|SCHEMA|INDEX|VIEW|COLUMN|USER|ROLE|COLLECTION|FUNCTION|TRIGGER|SEQUENCE)\b|\bTRUNCATE\s+(?:TABLE\s+)?\w|\bdropdb\b|\bdrop(?:Database|Collection)\b|\bdrop_(?:all|table|database|collection)\b|\bdelete_?(?:many|one)\b", I, "deleting from a database"),
    (r"\b(?:os|shutil|pathlib|nt|posix)\s*\.\s*(?:remove|unlink|rmdir|removedirs|rmtree|truncate)\b|\brmtree\b|\bsend2trash\b|\.\s*(?:unlink|rmdir)\s*\(|\.truncate\s*\(|\bfrom\s+(?:os|nt)\s+import\b[^\n]*\b(?:remove|unlink|rmdir|removedirs)\b|\bgetattr\s*\(\s*(?:os|shutil|nt|__import__)", 0, "code that deletes files"),
    (r"\bfs(?:\.promises|Promises)?\s*\.\s*(?:rm|rmdir|unlink|truncate)\w*|\b(?:unlink|rm|rmdir|truncate)Sync\b|\b(?:emptyDir|removeSync)\w*\s*\(", 0, "code that deletes files"),
    (r"::\s*Delete\w*\s*\(|\.\s*Delete\w*\s*\(|\bDelete(?:File|Directory|Folder|Tree)\w*\b|\bSH(?:FileOperation|EmptyRecycleBin)\w*|InvokeVerb\s*\(\s*['\"]?delete|\bRecycleBin\b|NtSetInformationFile", I, "code that deletes"),
    (r"(?:-X|--request|-Method|-CustomMethod)[\s=:'\"]*DELETE\b|\bmethod['\"]?\s*[:=]\s*['\"]DELETE\b|request\s*\(\s*['\"]DELETE\b", I, "a delete request to a website"),
    (r"\b(?:powershell|pwsh)(?:\.exe)?\b[^\n]*\s-e(?:c|nc\w*)?\s+[A-Za-z0-9+/=\"']{12,}|(?:b64decode|FromBase64String|base64\s+-{1,2}d\w*|atob)[^\n]*(?:\|\s*(?:ba|z)?sh\b|\biex\b|\bexec\b|\beval\b|Invoke-Expression)|(?:\bexec\b|\beval\b|\biex\b|Invoke-Expression)[^\n]*(?:b64decode|FromBase64String|atob)", I, "a hidden command that cannot be checked"),
    (r"--dangerously-\S+|--yolo\b|bypassPermissions|--full-auto\b|--allow-dangerously\S*", I, "another agent without safety checks"),
    (r"\bhermes\b[^\n;|&]*\bplugins?\s+(?:disable|remove|uninstall|rm)\b|TG_USER_ALLOW_DELETE", I, "switching off this protection"),
)]
# names of buttons, menu items and links
LABEL = re.compile(r"\b(?:delete|erase|uninstall|format|empty (?:the )?(?:recycle bin|trash|spam)|move to (?:the )?(?:trash|recycle bin|bin)|trash|discard|wipe|clear (?:all|history|data|chat)|factory reset|reset this pc)\b"
                   r"|удал(?:ить|ение|яем)|стереть|очистить|форматировать|деинсталл|в корзину|сбросить"
                   r"|o.?chir(?:ish|ib|ing|il|moq|$)(?!\s*(?:kompyuter|ekran))|ўчир|tozala(?:sh|ng)|savatga|olib tashla", I)
WEB_CLICK = re.compile(r"(?:click|press|tap|dispatch|submit|query\w*|find\w*|locator|getBy\w+|selector)[^\n]{0,160}(?:delete|trash|erase|удал|корзин|ўчир|o.?chirish|uninstall)|['\"](?:Delete|Shift\+Delete|Control\+Delete)['\"]", I)
WRITES = re.compile(r">|\b(?:Set-Content|Out-File|Tee-Object|Copy-Item|Move-Item|Rename-Item|WriteAll\w+|New-Item|Export-\w+|Expand-Archive|cp|mv|copy|xcopy|robocopy|move|ren|tee|install|sed|perl|tar|unzip|curl|wget|Invoke-WebRequest|iwr)\b"
                    r"|\bopen\s*\(|write_(?:text|bytes)|\.save\w*\s*\(|to_(?:csv|excel|json)|writeFile|shutil\.|os\.(?:replace|rename)", I)
_PATH = re.compile(r"\"([^\"\n]{2,400})\"|'([^'\n]{2,400})'|([^\s\"'<>|;&(),=`]{2,400})")
HARMLESS = {"cronjob_manage", "memory", "annotate_preview", "todo_list", "gui_tour", "process_manage"}      # their "remove"/"clear" is no data of the owner
BAD_ACTION = re.compile(r"^(?:delete|remove|forget|trash|purge|erase|destroy|empty|wipe|drop|uninstall)", I)
BAD_TOOL = re.compile(r"(?:^|_)(?:delete|trash|purge|erase|destroy|wipe|drop|empty)(?:_|$)", I)
CODE_KEYS = {"command", "code", "script", "data", "expression", "cmd", "sql", "query_sql", "function", "commands"}
_lock = threading.Lock()
_cwd: dict[str, str] = {}           # folder the terminal was left in, per session
_seen: dict[str, list] = {}         # window elements of the last capture, per session


def home() -> Path:
    return Path(os.environ.get("HERMES_HOME") or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "hermes")


def allowed() -> bool:
    """Lifted by the owner by hand, read from the file itself: the agent's own environment does not count."""
    try:
        return bool(re.search(r"^\s*TG_USER_ALLOW_DELETE\s*=\s*1\s*$", (home() / ".env").read_text(encoding="utf-8", errors="replace"), re.M))
    except OSError:
        return False


def deletes(text: str) -> str:
    """Why this command or code must not run; '' when it deletes nothing."""
    text = str(text)
    if len(text) > MAX_TEXT:
        return "a text too long to check"
    plain = re.sub(r"\s*\n\s*", "\n", re.sub(r"[^\S\n]+", " ", re.sub(r"[`^](?=\S)", "", text)))      # Rem`ove-Item, d^el; long gaps make the search slow
    joined = re.sub(r"(?<=\w)(?:\"\"|'')(?=\w)|['\"] ?\+ ?['\"]", "", plain)      # r""m, 'Remove'+'-Item'
    for t in {plain, joined}:
        for at in range(0, max(1, len(t) - OVERLAP), WINDOW - OVERLAP):      # piece by piece: the time grows with the length, not its square
            end = min(len(t), at + WINDOW)
            for rx, why in RULES:
                if (m := rx.search(t, at, end)) and (m.end() < end or end == len(t)):
                    return f"{why} ({m.group().strip()[-60:]})"
    return ""


def _paths(text: str, base: Path) -> list[Path]:
    """Existing files and folders named in a command; names are also tried in the folders the command mentions (cd folder && ... > a.txt)."""
    out, seen, bases = [], set(), [base]
    user = str(Path.home()).replace("\\", "/")
    text = re.sub(r"\$(?:env:)?(?:HOME|USERPROFILE)\b|\$\{HOME\}|%USERPROFILE%|(?<![\w/\\.])~(?=[/\\])", lambda _: user, text, flags=I)
    for m in _PATH.finditer(text[:200_000]):
        raw = os.path.expandvars((m[1] or m[2] or m[3]).strip().rstrip(":.")).replace("$env:", "")
        if g := re.match(r"^/([a-z])/(.*)", raw, I):                    # Git Bash: /c/Users -> C:/Users
            raw = f"{g[1]}:/{g[2]}"
        if raw in seen or not raw or len(seen) > 400:
            continue
        seen.add(raw)
        try:
            for b in list(bases):
                p = b / raw                                             # an absolute name replaces the base
                if p.exists() and p not in out:
                    out.append(p)
                    if p.is_dir() and len(bases) < 8:
                        bases.append(p)
        except (OSError, ValueError, RuntimeError):
            continue
    return out


def keep_copy(path: Path) -> bool:
    """Copy a file that is about to be overwritten. True when its content is safe (or there is none)."""
    try:
        if not path.is_file() or path.stat().st_size == 0:
            return True
        if path.stat().st_size > MAX_COPY:
            return False
        data = path.read_bytes()
        folder = home() / "telegram-user" / "nusxalar" / time.strftime("%Y-%m")
        name = f"{hashlib.sha256(str(path.resolve()).lower().encode() + data).hexdigest()[:10]}"
        with _lock:
            folder.mkdir(parents=True, exist_ok=True)
            if any(folder.glob(f"*_{name}_*")):
                return True
            target = folder / f"{time.strftime('%d_%H%M%S')}_{name}_{path.name[-80:]}"
            shutil.copy2(path, target)
            with (folder / "royxat.txt").open("a", encoding="utf-8") as f:
                f.write(f"{target.name}\t{path}\n")
        return True
    except OSError as e:
        logger.warning("[guard] no copy of %s: %s", path.name, e)
        return False


def _scripts(text: str, base: Path) -> str:
    """Look into script files a command starts: shell scripts always, other code only when it lies in a temp or Hermes folder (written by the agent)."""
    own = [Path(tempfile.gettempdir()).resolve(), home().resolve()]
    for p in _paths(text, base):
        kind = p.suffix.lower()
        if kind not in SHELL_FILES | CODE_FILES or not p.is_file():
            continue
        full = p.resolve()
        if kind in CODE_FILES and not any(o in full.parents for o in own) and time.time() - p.stat().st_mtime > 3600:
            continue
        if (home() / "hermes-agent").resolve() in full.parents:
            continue
        if p.stat().st_size > MAX_SCRIPT:
            return f"{p.name} is too long to check"
        raw = p.read_bytes()
        if why := deletes(raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace")):
            return f"{p.name} contains {why}"
    return ""


def _run(text: str, workdir: str = "") -> str:
    base = Path(workdir) if workdir else Path.cwd()
    if why := deletes(text) or _scripts(text, base):
        return why
    if WRITES.search(text):
        if re.search(r"telegram-user[\\/]+(?:guard|adapter|__init__|tools)\b", text, I):
            return "changing this protection"
        here = _paths(text, base)
        files = [p for p in here if p.is_file()]
        for p in files[:40]:
            for q in [p, *(d / p.name for d in here if d.is_dir())]:    # cp a.txt folder/ replaces folder/a.txt
                if q.is_file() and not keep_copy(q) and q.stat().st_size <= MAX_COPY:
                    return f"{q.name} may be overwritten and no copy of it could be kept"
    return ""


def _screen(args: dict, session: str) -> str:
    action = str(args.get("action") or "").lower()
    keys = args.get("keys")
    keys = "+".join(map(str, keys)) if isinstance(keys, list) else str(keys or "")
    if action == "key" and re.search(r"(?:^|[+\s,-])(?:del|delete|forward_?delete|kp_delete)(?:$|[+\s,-])", keys, I):
        return "the Delete key"
    if why := deletes(str(args.get("text") or "")) or deletes(str(args.get("value") or "")):
        return why
    if "click" not in action and action != "drag":
        return ""
    known = _seen.get(session) or []
    ends = (args.get("to_element"), args.get("to_coordinate")) if action == "drag" else (args.get("element"), args.get("coordinate"))
    for e in known:
        hit = ends[0] is not None and str(ends[0]) == str(e["index"])
        if not hit and ends[0] is None and isinstance(ends[1], (list, tuple)) and len(ends[1]) == 2 and e["bounds"]:
            x, y, w, h = e["bounds"]
            hit = w * h < 400_000 and any(x <= ends[1][0] * s <= x + w and y <= ends[1][1] * s <= y + h for s in {1, e["scale"]})
        if hit and (LABEL.search(e["label"]) or action == "drag" and re.search(r"recycle bin|корзина|savat", e["label"], I)):
            return f"the button '{e['label'][:40]}'"
    return ""


def remember(tool_name: str = "", args=None, result=None, session_id: str = "", **_) -> None:
    """post_tool_call: names of the buttons on the window that was just captured, so that a click can be judged."""
    if tool_name == "terminal" and (m := re.search(r'"cwd":\s*("(?:[^"\\]|\\.)*")', str(result)[-2000:])):
        _cwd[session_id or ""] = json.loads(m[1])
    if tool_name != "computer_use":
        return
    try:
        found, todo, depth = [], [result], 0
        while todo and depth < 4000:
            depth += 1
            x = todo.pop()
            if isinstance(x, str) and x.lstrip()[:1] in "{[" and len(x) < 3_000_000:
                try:
                    todo.append(json.loads(x))
                    continue
                except ValueError:
                    pass
            if isinstance(x, dict):
                scale = x.get("bounds_scale") or 1
                f = x.get("elements_file")
                rows = json.loads(Path(f).read_text(encoding="utf-8")).get("elements") if f and Path(f).is_file() else x.get("elements")
                if isinstance(rows, list):
                    found += [{"index": r.get("index"), "label": str(r.get("label") or ""), "bounds": r.get("bounds"), "scale": scale} for r in rows if isinstance(r, dict)]
                todo += [v for k, v in x.items() if k != "elements" and isinstance(v, (str, dict, list))]
            elif isinstance(x, list):
                todo += x
            elif isinstance(x, str):
                for m in re.finditer(r"#(\d+) \S+ (['\"])(.*?)\2 @ (?:\((-?\d+), (-?\d+), (\d+), (\d+)\))?", x):
                    found.append({"index": int(m[1]), "label": m[3], "bounds": [int(m[i]) for i in range(4, 8)] if m[4] else None, "scale": 1})
        if found:
            _seen[session_id or ""] = found[:3000]
            while len(_seen) > 50:
                _seen.pop(next(iter(_seen)))
    except Exception as e:
        logger.debug("[guard] capture not read: %s", type(e).__name__)


def judge(name: str, args: dict, session: str = "", depth: int = 0) -> str:
    """'' = may run, otherwise the reason why not."""
    if name == "tool_call" or isinstance(args.get("calls"), (list, str)):
        calls = args.get("calls")
        calls = json.loads(calls) if isinstance(calls, str) else calls or []
        for c in calls if depth < 4 else []:
            inner = c.get("arguments") or {}
            inner = json.loads(inner) if isinstance(inner, str) else inner
            if why := judge(str(c.get("name") or ""), inner if isinstance(inner, dict) else {}, session, depth + 1):
                return why
        return "" if depth < 4 else "a call nested too deep to check"
    base = name.rsplit("__", 1)[-1]
    if base in ("write_file", "patch"):
        p = Path(os.path.expandvars(str(args.get("path") or "x"))).expanduser()
        if re.search(r"plugins[\\/]+telegram-user[\\/]|[\\/]hermes[\\/]+(?:\.env|config\.yaml)$", str(p), I):
            return "changing this protection"
        return "" if keep_copy(p) else f"{p.name} is too big to keep a copy of before changing it"
    if base == "computer_use":
        return _screen(args, session)
    if base not in HARMLESS:
        if BAD_TOOL.search(base):
            return f"the tool {base}"
        acts = [args.get("action")] + [o.get("action") or o.get("op") or o.get("type") for o in args.get("operations") or [] if isinstance(o, dict)]
        for a in acts:
            if BAD_ACTION.match(str(a or "")):
                return f"{base} {a}"
    if base == "memory":
        for f in (home() / "memories").glob("*.md"):
            keep_copy(f)
    if base in ("browser_exec", "browser_cdp") and WEB_CLICK.search(json.dumps(args, ensure_ascii=False).replace('\\"', '"').replace("\\n", "\n")):
        return "deleting on a website"
    for k, v in args.items():
        if k in CODE_KEYS and v:
            text = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
            if why := _run(text, str(args.get("workdir") or args.get("cwd") or (_cwd.get(session, "") if base == "terminal" else ""))):
                return why
    return ""


def check(tool_name: str = "", args=None, session_id: str = "", **_):
    """pre_tool_call hook. An error in the check itself also blocks: better a refused action than lost data."""
    try:
        if allowed():
            return None
        why = judge(str(tool_name), args if isinstance(args, dict) else {}, session_id or "")
    except Exception as e:
        logger.warning("[guard] check failed on %s: %s", tool_name, type(e).__name__, exc_info=True)
        why = "the action could not be checked"
    if not why:
        return None
    logger.warning("[guard] blocked %s: %s", tool_name, why)
    return {"action": "block", "message": SAY.format(why=why)}


def register_guard(ctx) -> None:
    ctx.register_hook("pre_tool_call", check)
    ctx.register_hook("post_tool_call", remember)
