"""Claude Code hook: stops shell commands and searches that would show what is inside a task folder.

Claude Code runs it before every Bash, Glob and Grep call (a PreToolUse hook in
.claude/settings.json), with the call as JSON on standard input. It exits with 2 and a one-line
reason on standard error to block the call, which Claude Code then shows to the model; otherwise
it exits with 0. The deny rules in .claude/settings.json block a command that names a private
folder; this hook also blocks the commands that reach the files inside without naming them:

  Bash   - commands that list or search a folder tree: find, du, tree, ls -R, grep -r / -R,
           rg, unzip -l, zipinfo, tar -t (also behind sudo, xargs, bash -c, $( ) and the like);
         - a glob (*, ? or [ ]) in an argument that contains "tareas"; an unquoted glob in any
           argument while the command runs inside tareas/ (after a cd there, or when the session
           sits there); and, from the workspace or above it, an unquoted glob in a folder part of a
           path ("*/*/x"), which can reach a task's private folders;
         - any command naming a private folder: "entregas" or "estudiantes" anywhere, "final" as a
           word ("comprobar_final.py" is fine). "anonimizadas" is not private.
  Glob   - a pattern or path inside tareas/, or one that names a private folder;
         - from the workspace or above it, "**" or a glob in a folder part of the pattern, unless
           the pattern starts with a folder other than tareas ("tools/**/*.py" is fine).
  Grep   - a path inside tareas/ or naming a private folder (in path or glob);
         - a folder at or above the workspace (the search is recursive): give a folder such as
           tools/ or a file.

One task at a time. arranque.py and nueva_tarea.py write the active task's name into
<workspace>/.tarea_activa. Then:
  Read, Edit, Write, MultiEdit, NotebookEdit
         - a file in another task's folder is refused (reading another task's politicas.md is
           allowed: it holds no student data); with no active task, every file inside tareas/
           except a politicas.md is refused until arranque.py runs;
  Bash   - a command that names another task's folder (tareas/<other>), or that runs inside it,
           is refused, unless the only tools it runs are arranque.py or nueva_tarea.py (which set
           or list the tasks).
Two sessions grading two tasks of one workspace at the same time are not supported: the second
arranque.py moves the active task, and the first session is then refused until it runs its own
arranque.py again.

It allows every command the skill, GRADING_GUIDE.md and ARRANQUE.md use, such as
cd "tareas/<name>" && python -I ../../tools/<tool>.py . ... (tests/test_nuevas.py checks them).
A malformed input (not JSON, no tool name) is not blocked: the hook fails closed only on its own
patterns. It is a second line of defence, not a sandbox: a program the session writes and runs
can still read anything.

Test by hand:
  echo '{"tool_name":"Bash","tool_input":{"command":"find tareas"},"cwd":"."}' | python3 -I tools/guardia.py
Python 3.9 or later, standard library only.
"""
import json
import os
import re
import sys
import unicodedata

WORKSPACE = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLOB = set("*?[")
PRIVATE = re.compile(r"entregas|estudiantes|(?<![A-Za-z0-9_])final(?![A-Za-z0-9_])", re.IGNORECASE)
TAREAS = re.compile(r"tareas", re.IGNORECASE)
ALWAYS = {"find", "du", "tree", "rg", "ripgrep", "zipinfo", "fd", "fdfind", "locate", "mdfind", "gfind"}
WRAPPERS = {"sudo", "command", "builtin", "exec", "nohup", "time", "nice", "ionice", "env", "stdbuf", "doas"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "fish"}


class Block(Exception):
    pass


# ------------------------------------------------------------------ a small shell lexer
class Word:
    __slots__ = ("text", "glob_unquoted", "glob_any")

    def __init__(self):
        self.text, self.glob_unquoted, self.glob_any = "", False, False


def lex(cmd, depth=0):
    """Split a command line into segments (lists of Words) at ; & | newlines ( ) and command
    substitutions, the text of each $( ) or `...` becoming segments of its own. Quotes are
    removed; each word records whether it had a glob character, and whether one was unquoted."""
    segs, seg, w = [], [], None
    i, n = 0, len(cmd)

    def end_word():
        nonlocal w
        if w is not None:
            seg.append(w)
            w = None

    def end_seg():
        nonlocal seg
        end_word()
        if seg:
            segs.append(seg)
        seg = []

    def sub(text):
        if depth < 5:
            segs.extend(lex(text, depth + 1))

    def closing(j):
        """Index just after the ) that closes the $( opened before j."""
        level, q = 1, None
        while j < n:
            ch = cmd[j]
            if q:
                if ch == q:
                    q = None
                elif ch == "\\" and q == '"':
                    j += 1
            elif ch in "'\"":
                q = ch
            elif ch == "(":
                level += 1
            elif ch == ")":
                level -= 1
                if level == 0:
                    return j + 1
            j += 1
        return n + 1

    while i < n:
        c = cmd[i]
        if c in " \t":
            end_word()
            i += 1
        elif c in ";&|\n()":
            end_seg()
            i += 1
        elif c in "<>":
            end_word()
            i += 1
        elif c == "#" and w is None:
            while i < n and cmd[i] != "\n":
                i += 1
        elif c == "\\":
            if w is None:
                w = Word()
            if i + 1 < n and cmd[i + 1] != "\n":
                w.text += cmd[i + 1]
            i += 2
        elif c == "'":
            if w is None:
                w = Word()
            j = cmd.find("'", i + 1)
            j = n if j < 0 else j
            part = cmd[i + 1:j]
            w.text += part
            w.glob_any |= bool(GLOB & set(part))
            i = j + 1
        elif c == '"':
            if w is None:
                w = Word()
            i += 1
            while i < n and cmd[i] != '"':
                if cmd[i] == "\\" and i + 1 < n and cmd[i + 1] in '$`"\\\n':
                    w.text += cmd[i + 1]
                    i += 2
                elif cmd.startswith("$(", i):
                    j = closing(i + 2)
                    sub(cmd[i + 2:j - 1])
                    i = j
                elif cmd[i] == "`":
                    j = cmd.find("`", i + 1)
                    j = n if j < 0 else j
                    sub(cmd[i + 1:j])
                    i = j + 1
                else:
                    w.glob_any |= cmd[i] in GLOB
                    w.text += cmd[i]
                    i += 1
            i += 1
        elif cmd.startswith("$(", i) or cmd.startswith("<(", i) or cmd.startswith(">(", i):
            j = closing(i + 2)
            sub(cmd[i + 2:j - 1])
            end_word()
            i = j
        elif c == "`":
            j = cmd.find("`", i + 1)
            j = n if j < 0 else j
            sub(cmd[i + 1:j])
            end_word()
            i = j + 1
        else:
            if w is None:
                w = Word()
            if c in GLOB:
                w.glob_unquoted = w.glob_any = True
            w.text += c
            i += 1
    end_seg()
    return segs


# ------------------------------------------------------------------ where a path is
def norm(p):
    return os.path.normcase(os.path.realpath(p))


def inside(path, folder):
    path, folder = norm(path), norm(folder)
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def place(path):
    """'tareas' inside <workspace>/tareas, 'above' the workspace or a folder holding it, else 'other'."""
    tareas = os.path.join(WORKSPACE, "tareas")
    if inside(path, tareas) or re.search(r"(^|[/\\])tareas([/\\]|$)", path, re.IGNORECASE):
        return "tareas"
    if inside(tareas, path):
        return "above"
    return "other"


def reaches(base, pattern):
    """Where a glob pattern, taken from the folder base, starts ('tareas', 'above', 'other'), and
    whether it goes down folders it does not name (** or a glob in a folder part)."""
    parts = [p for p in re.split(r"[/\\]", pattern)]
    k = 0
    while k < len(parts) - 1 and not (GLOB & set(parts[k])):
        k += 1
    if os.path.isabs(pattern):
        start = os.sep.join(parts[:k]) or os.sep
    else:
        start = os.path.join(base, *parts[:k]) if k else base
    rest = [p for p in parts[k:] if p]
    deep = any(GLOB & set(p) for p in rest[:-1]) or any("**" in p for p in rest)
    return place(start), deep


# ------------------------------------------------------------------ Bash
def flags(args):
    """The letters of every short option cluster (-rn gives r, n), and the long options."""
    short, long_ = set(), set()
    for a in args:
        if a.startswith("--"):
            long_.add(a.split("=")[0])
        elif a.startswith("-") and len(a) > 1:
            short |= set(a[1:])
    return short, long_


def command_of(words):
    """(command name, its arguments) after assignments and wrappers such as sudo or xargs."""
    k = 0
    while k < len(words):
        t = words[k].text
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", t):
            k += 1
            continue
        name = os.path.basename(t)
        if name in WRAPPERS or name == "xargs" or name == "timeout":
            k += 1
            while k < len(words) and words[k].text.startswith("-"):
                k += 1
            if name == "timeout" and k < len(words):
                k += 1
            continue
        return name, words[k + 1:]
    return "", []


def check_segment(words):
    name, rest = command_of(words)
    args = [w.text for w in rest]
    short, long_ = flags(args)
    if name in ALWAYS:
        raise Block("%s lists or searches a whole folder tree" % name)
    if name == "ls" and ("R" in short or "--recursive" in long_):
        raise Block("ls -R lists a whole folder tree")
    if name in ("grep", "egrep", "fgrep", "zgrep", "ggrep") and (
            short & set("rR") or long_ & {"--recursive", "--dereference-recursive", "--directories"}
            or "recurse" in args):
        raise Block("grep -r searches a whole folder tree")
    if name == "unzip" and short & set("lvZt"):
        raise Block("unzip -l lists the names inside an archive")
    if name in ("tar", "bsdtar", "gtar") and (
            "--list" in long_ or (args and not args[0].startswith("--") and "t" in args[0].lstrip("-"))):
        raise Block("tar -t lists the names inside an archive")
    if name in ("7z", "7za", "7zz") and args and args[0] == "l":
        raise Block("7z l lists the names inside an archive")
    if name in SHELLS and "-c" in args:
        k = args.index("-c")
        if k + 1 < len(args):
            check_command(args[k + 1], None)
    if name == "eval":
        check_command(" ".join(args), None)


LISTING_CODE = re.compile(r"\b(walk|glob|iglob|rglob|listdir|scandir|iterdir)\b")


def check_command(cmd, cwd):
    if PRIVATE.search(cmd):
        raise Block("the command names a private folder (entregas, estudiantes or final)")
    here = cwd or WORKSPACE
    for seg in lex(cmd):
        check_segment(seg)
        name, rest = command_of(seg)
        where = place(here) if here else "tareas"
        for w in seg:
            if w.glob_any and TAREAS.search(w.text):
                raise Block("a glob in a path under tareas/ would list a task's files")
            if w.glob_unquoted and where == "tareas":
                raise Block("an unquoted glob inside tareas/ would list a task's files")
            if w.glob_unquoted and where == "above":
                start, deep = reaches(here, w.text)
                if start == "tareas" or (start == "above" and deep):
                    raise Block("a glob in a folder part of a path can reach a task's private folders")
        if name.startswith("python") and LISTING_CODE.search(cmd) and (
                where != "other" or TAREAS.search(cmd)) and any(
                w.text == "-c" or w.text == "-" for w in rest):
            raise Block("Python code that lists folders, run from the workspace or a task folder")
        if name in ("cd", "pushd") and here:
            target = next((w.text for w in rest if not w.text.startswith("-")), os.path.expanduser("~"))
            here = os.path.join(here, os.path.expanduser(target)) if target != "-" else None


# ------------------------------------------------------------------ one task at a time
TASK_IN = re.compile(r"(?:^|[/\\])tareas[/\\]+([^/\\]+)", re.IGNORECASE)
SETUP_TOOLS = re.compile(r"^(arranque|nueva_tarea)\.py$")


def key(name):
    return unicodedata.normalize("NFC", name.strip()).casefold()


def active_task():
    """The active task's name (casefolded), or None."""
    try:
        with open(os.path.join(WORKSPACE, ".tarea_activa"), encoding="utf-8") as f:
            name = f.readline().strip()
        return key(name) if name else None
    except OSError:
        return None


def task_of(path, cwd):
    """The task (casefolded) a path is in, or None if it is not inside <workspace>/tareas/<name>/."""
    full = norm(os.path.join(cwd or WORKSPACE, os.path.expanduser(path)))
    tareas = norm(os.path.join(WORKSPACE, "tareas"))
    if not full.startswith(tareas + os.sep):
        return None
    return key(full[len(tareas) + 1:].split(os.sep)[0])


def other_task(name, active):
    return name is not None and name != active


def check_file(tool, inp, cwd):
    path = str(inp.get("file_path") or inp.get("notebook_path") or "")
    if not path:
        return
    task = task_of(path, cwd)
    if task is None:
        return
    active = active_task()
    if task == active:
        return
    if tool == "Read" and os.path.basename(path) == "politicas.md":
        return
    if active is None:
        raise Block("no active task yet: run arranque.py for the task first (cd \"tareas/<name>\" && python -I "
                    "../../tools/arranque.py .)")
    raise Block("that file is in another task's folder; this session works on the active task only (run "
                "arranque.py inside the other task to switch)")


def check_task_command(cmd, cwd):
    active = active_task()
    named, tools = set(), set()
    t = task_of(".", cwd) if cwd else None
    if t:
        named.add(t)
    for seg in lex(cmd):
        name, rest = command_of(seg)
        for w in seg:
            m = TASK_IN.search(w.text)
            if m:
                named.add(key(m.group(1)))
            base = os.path.basename(w.text)
            if base.endswith(".py"):
                tools.add(base)
        if name in ("cd", "pushd"):
            target = next((w.text for w in rest if not w.text.startswith("-")), "")
            t = task_of(target, cwd) if target else None
            if t:
                named.add(t)
    others = {n for n in named if other_task(n, active)}
    if not others:
        return
    if tools and all(SETUP_TOOLS.match(x) for x in tools):
        return      # arranque.py sets the active task; nueva_tarea.py creates and lists tasks
    raise Block("the command reaches another task's folder; this session works on the active task only (run "
                "arranque.py inside the other task to switch)")


# ------------------------------------------------------------------ Glob and Grep
def check_glob(inp, cwd):
    pattern = str(inp.get("pattern") or "")
    path = str(inp.get("path") or "")
    base = os.path.join(cwd or WORKSPACE, path) if path else (cwd or WORKSPACE)
    if PRIVATE.search(pattern) or PRIVATE.search(path):
        raise Block("the search names a private folder (entregas, estudiantes or final)")
    if TAREAS.search(pattern) or place(base) == "tareas":
        raise Block("Glob under tareas/: read exact paths instead")
    start, deep = reaches(base, pattern)
    if start == "tareas":
        raise Block("Glob under tareas/: read exact paths instead")
    if start == "above" and deep:
        raise Block("a recursive Glob from the workspace reaches tareas/: give a folder such as tools/")


def check_grep(inp, cwd):
    path = str(inp.get("path") or "")
    g = str(inp.get("glob") or "")
    if PRIVATE.search(path) or PRIVATE.search(g):
        raise Block("the search names a private folder (entregas, estudiantes or final)")
    if TAREAS.search(g):
        raise Block("Grep under tareas/: read exact paths instead")
    full = os.path.join(cwd or WORKSPACE, path) if path else (cwd or WORKSPACE)
    where = place(full)
    if where == "tareas":
        raise Block("Grep under tareas/: read exact paths instead")
    if where == "above" and not os.path.isfile(full):
        raise Block("Grep from the workspace searches every folder, tareas/ too: give a folder such as tools/ "
                    "or a file")


def main():
    try:
        data = json.loads(sys.stdin.read() or "null")
        tool = data.get("tool_name") or ""
        inp = data.get("tool_input") or {}
        cwd = data.get("cwd") or None
        if not isinstance(inp, dict):
            return 0
    except (ValueError, AttributeError):
        return 0
    try:
        if tool == "Bash":
            check_command(str(inp.get("command") or ""), cwd)
            check_task_command(str(inp.get("command") or ""), cwd)
        elif tool in ("Read", "Edit", "Write", "MultiEdit", "NotebookEdit"):
            check_file(tool, inp, cwd)
        elif tool == "Glob":
            check_glob(inp, cwd)
        elif tool == "Grep":
            check_grep(inp, cwd)
    except Block as b:
        sys.stderr.write("Blocked by tools/guardia.py (the task folders' privacy rules): %s. Use the tools "
                         "(arranque.py, nueva_tarea.py --lista) or exact paths.\n" % b)
        return 2
    except Exception:       # a bug here must not stop the session's work
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
