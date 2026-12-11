"""
The workspace: where the tools, the rules and the tasks are. Shared by the tools.

The workspace is the folder that holds tools/ (this file's folder), GRADING_GUIDE.md, the rule
files, .claude/, plantillas/ and curso.json. Each assignment is a task folder inside it,
tareas/<name>/, and every tool runs from inside the task folder:

    cd "tareas/<name>" && python -I ../../tools/<tool>.py . ...

The tools find this folder through their own path (__file__), never through the task folder,
so a task folder holds only the task's own files.

Two helpers every tool shares:
  guard(main)     runs a tool's main function. An unexpected error prints only its type and a
                  generic line, never a path, a file name or a traceback, which could carry a
                  student's name (the private folders entregas/, estudiantes/ and final/ have them).
                  With the environment variable CORRECCION_DEBUG=1 the full traceback is shown, on
                  this computer only: never paste it into a chat.
  check_options   stops a tool, before it does anything, on an option it does not know or one that
                  lacks its value, so that a typo (--dryrun for --dry-run) is an error and not a
                  real run without the option.
"""
import glob
import json
import os
import re
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(TOOLS)
TAREAS = os.path.join(WORKSPACE, "tareas")
PLANTILLAS = os.path.join(WORKSPACE, "plantillas")
# a task's name: letters (accents too), digits, spaces, "-" and "_"
NAME = re.compile(r"^[^\W_](?:[\w \-]*[\w\-])?$")


def same(a, b):
    return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


def is_task(folder):
    """True if `folder` is a task folder: a folder directly inside <workspace>/tareas/."""
    return same(os.path.dirname(os.path.abspath(folder)), TAREAS) and os.path.isdir(folder)


ACTIVE = os.path.join(WORKSPACE, ".tarea_activa")   # the task being graded; tools/guardia.py reads it


def set_active(folder):
    """Record which task the session works on (arranque.py and nueva_tarea.py do it). The privacy
    hook then refuses to read or run anything in another task's folder."""
    try:
        with open(ACTIVE, "w", encoding="utf-8") as f:
            f.write(os.path.basename(os.path.abspath(folder)) + "\n")
    except OSError:
        pass


def workspace_problem():
    """What is missing from the workspace itself (None if nothing)."""
    lack = [f for f in ("GRADING_GUIDE.md",) if not os.path.exists(os.path.join(WORKSPACE, f))]
    lack += [d + "/" for d in ("tools", "plantillas") if not os.path.isdir(os.path.join(WORKSPACE, d))]
    return ("the workspace %s has no %s: download the template again" % (WORKSPACE, ", ".join(lack))) if lack else None


def cmd(tool, *args):
    """How a tool is run from inside a task folder, for the tools' messages."""
    return " ".join(["python -I ../../tools/%s" % tool] + list(args))


def guard(main):
    """Run main(); an unexpected error prints only its type (CORRECCION_DEBUG=1: the traceback)."""
    try:
        main()
    except SystemExit:
        raise
    except KeyboardInterrupt:
        print("stopped by the user")
        sys.exit(130)
    except Exception as e:
        if os.environ.get("CORRECCION_DEBUG") == "1":
            raise
        # Never a message, a path or a traceback: they can carry a student's file name or text.
        print("failed: %s. Nothing else is shown, because the details could hold a student's name. To see "
              "them on this computer only, run the same command again with CORRECCION_DEBUG=1 set "
              "(and never paste them into a chat)." % type(e).__name__)
        sys.exit(1)


def check_options(argv, flags=(), values=(), lists=()):
    """Stop (exit 2) if argv has an option not in flags (no value), values (one value) or lists (the
    values up to the next option), or a value option with no value. Words that do not start with
    "-" (folders, files, codes) and negative numbers are left alone."""
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("-") and len(a) > 1 and not re.fullmatch(r"-\d+(?:[.,]\d+)?", a):
            if a in values:
                if i + 1 >= len(argv) or (argv[i + 1].startswith("--") and len(argv[i + 1]) > 2):
                    print("option %s needs a value (see --help). Nothing done." % a)
                    sys.exit(2)
                i += 2
                continue
            if a in lists:
                i += 1
                while i < len(argv) and not argv[i].startswith("--"):
                    i += 1
                continue
            if a not in flags and a not in ("-h", "--help"):
                known = sorted(set(flags) | set(values) | set(lists))
                print("unknown option: %s. Nothing done. This tool knows: %s (see --help)"
                      % (a, ", ".join(known) or "no options"))
                sys.exit(2)
        i += 1


# ---------------------------------------------------------------- Claude Code's session logs
def _slug_dir(base, here, names):
    """Claude Code names a project's log folder after its absolute path, with every character
    other than a letter or a digit turned into "-", and cuts very long names to 200 characters."""
    wants = {re.sub(r"[^A-Za-z0-9]", "-", p).lower() for p in (here, os.path.realpath(here))}
    for d in names:
        if d.lower() in wants:
            return os.path.join(base, d)
    for d in names:
        if any(len(w) > 200 and d.lower().startswith(w[:200]) for w in wants):
            return os.path.join(base, d)
    return None


def log_dirs(folder):
    """Claude Code's log folders, on this computer, for sessions started in the task folder or in
    the workspace root (where the guided session starts). Empty list if there are none."""
    base = os.path.join(os.path.expanduser("~"), ".claude", "projects")
    names = os.listdir(base) if os.path.isdir(base) else []
    out = []
    for here in (os.path.abspath(folder), WORKSPACE):
        d = _slug_dir(base, here, names)
        if d and d not in out:
            out.append(d)
    return out


def sessions(folder):
    """Every session folder with subagents in those log folders, oldest first."""
    found = []
    for d in log_dirs(folder):
        found += [s for s in glob.glob(os.path.join(d, "*")) if os.path.isdir(os.path.join(s, "subagents"))]
    return sorted(found, key=lambda s: os.path.getmtime(os.path.join(s, "subagents")))


def first_message(path):
    """The text of the first user message of a subagent's log (its prompt), or ""."""
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if e.get("type") == "user":
                    c = (e.get("message") or {}).get("content")
                    return c if isinstance(c, str) else " ".join(
                        x.get("text", "") for x in (c or []) if isinstance(x, dict))
    except OSError:
        pass
    return ""


def mentions(session, folder):
    """True if a subagent of the session was given this task folder's path in its prompt."""
    paths = {os.path.abspath(folder), os.path.realpath(folder)}
    for f in glob.glob(os.path.join(session, "subagents", "*.jsonl")):
        t = first_message(f)
        if any(p in t for p in paths):
            return True
    return False


def newest_session(folder):
    """The newest session whose graders worked on this task folder; if none names it, the newest
    session of the task folder's or the workspace's logs; None if there is no session at all."""
    found = sessions(folder)
    for s in reversed(found):
        if mentions(s, folder):
            return s
    return found[-1] if found else None


if __name__ == "__main__":
    # python -I tools/espacio.py: where the tools think the workspace is (a module, used by the tools)
    print(__doc__)
    print("workspace: %s\ntasks:     %s\nproblem:   %s" % (WORKSPACE, TAREAS, workspace_problem() or "none"))
