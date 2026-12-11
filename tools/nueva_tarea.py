"""Create a task folder, list the existing ones, or show the decisions one carries over. Run it
from the workspace (the folder that holds tools/ and GRADING_GUIDE.md):

    python -I tools/nueva_tarea.py "<name>"                  create tareas/<name>/
    python -I tools/nueva_tarea.py "<name>" --desde "<task>" the same, with the policies of an earlier
                                                             task: every section of its politicas.md
                                                             but "## Esta tarea", which comes blank
                                                             from the template, and with the item
                                                             "Values confirmed by the instructor
                                                             (date)" blank
    python -I tools/nueva_tarea.py "<name>" --existe-ok      for a folder that already exists: adds
                                                             only what it lacks, overwrites nothing
    python -I tools/nueva_tarea.py --lista                   the existing tasks and how far each has got
    python -I tools/nueva_tarea.py --decisiones "<task>"     the decisions of that task that carry over
                                                             (its politicas.md but "## Esta tarea")

A name has letters, digits, spaces, "-" and "_" (for example "Tarea 5" or "PS3_2026"), at most
60 characters, starting with a letter or a digit.

What it creates in tareas/<name>/: the empty folders entregas/, estudiantes/, correccion/ and
preguntas_core/, and politicas.md, copied from plantillas/politicas.md (the form of the task's
policies, which the session fills in with the user) or, with --desde, built from the earlier
task's. Then it prints the folder's absolute path and which files the user must put where. Every
later command runs from inside that folder:

    cd "tareas/<name>" && python -I ../../tools/arranque.py .

Policies that carry over. plantillas/politicas.md keeps what belongs to one assignment only under
the heading "## Esta tarea"; every other section (language and address form of the comments, who
grades, copying and AI, the general grading rules…) usually stays the same from one task to the
next. --desde copies those sections from the earlier task and takes "## Esta tarea" blank from the
template; --decisiones prints them, item and answer one per line, under their section headings, so
the session can show them before asking whether to keep them. Of the earlier task only its
politicas.md is read: it holds no student data.

The confirmation. The template's first item, "Values confirmed by the instructor (date):", stays
blank until the instructor answers the start-up's summary screen; the session then writes the
date. With --desde it comes blank too (and is added, if the earlier task's file is of an older form
without it), so that arranque.py reports the settings as not confirmed until the instructor says
whether to keep them for the new task.

--lista prints, for each folder in tareas/, its name and the progress arranque.py reports. It
reads only anonimizadas/, rubrica.json and correccion/ of each task: never entregas/,
estudiantes/ or final/, and nothing below the first level of tareas/ besides those.
"""
import os
import re
import shutil
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
import espacio

sys.stdout.reconfigure(encoding="utf-8")
FOLDERS = ("entregas", "estudiantes", "correccion", "preguntas_core")
OWN = "## Esta tarea"                          # the section that belongs to one assignment only
CONFIRMED = re.compile(r"^(- Values confirmed by the instructor\b[^:]*:).*$")   # blank in every new task
HEADING = re.compile(r"^#{1,2}(?!#)\s")        # a section starts at a "# " or "## " line
# What goes where (names only): the same list as ARRANQUE.md, which says how to get each one.
FILES = [
    ("enunciado.pdf", "the assignment's statement, from the instructor"),
    ("solucion.pdf", "the official solution, from the instructor"),
    ("criterios.md", "the grading criteria (or criterios.docx: the session converts it)"),
    ("preguntas_core.md", "the exact wording of the textbook exercises the statement cites, with any "
                          "screenshots in preguntas_core/ (write 'none' if it cites none)"),
    ("entregas/", "the submissions: Moodle's 'Descargar todas las entregas' (Download all submissions), "
                  "unzipped in a folder OUTSIDE this one (Downloads is fine); the session brings them in"),
    ("estudiantes/roster.csv", "the class list: Moodle > Participantes (Participants), as .csv, "
                               "with the column Grupos (Groups)"),
    ("estudiantes/hoja_calificaciones.csv", "Moodle's grading worksheet (can wait: needed at the end)"),
    ("grupos_moodle.txt", "the Moodle group ids, group assignments only (can wait: needed at the end)"),
]


def tasks():
    if not os.path.isdir(espacio.TAREAS):
        return []
    return sorted(d for d in os.listdir(espacio.TAREAS)
                  if not d.startswith(".") and os.path.isdir(os.path.join(espacio.TAREAS, d)))


def find_task(name):
    """The folder of an existing task (capitals ignored); stops with the list of tasks otherwise."""
    name = unicodedata.normalize("NFC", (name or "").strip())
    hit = [t for t in tasks() if t == name] or [t for t in tasks() if t.lower() == name.lower()]
    if not hit:
        sys.exit("No task named %r in tareas/. The tasks: %s" % (name, ", ".join(tasks()) or "none yet"))
    return os.path.join(espacio.TAREAS, hit[0])


# ---------------------------------------------------------------- politicas.md, by sections
def sections(text):
    """[(heading line or "" for the text before the first heading, its lines)], in order."""
    out = [("", [])]
    for line in text.splitlines():
        if HEADING.match(line):
            out.append((line.rstrip(), [line]))
        else:
            out[-1][1].append(line)
    return out


def is_own(heading):
    return heading.strip().lower() == OWN.lower()


def carried_over(earlier, template):
    """politicas.md for a new task: the earlier task's sections, but its "## Esta tarea" replaced
    by the template's (blank). Returns (text, note or None)."""
    mine, blank = sections(earlier), sections(template)
    own = [lines for h, lines in blank if is_own(h)]
    if not own:
        return earlier, ("plantillas/politicas.md has no section %r: the earlier task's policies were "
                         "copied whole; check the items of this assignment (deadline, e-mail…)" % OWN)
    out, replaced = [], False
    for h, lines in mine:
        if is_own(h):
            if not replaced:
                out += own[0]
                replaced = True
            continue
        out += lines
    note = None
    if not replaced:
        while out and not out[-1].strip():
            out.pop()
        out += [""] + own[0]
        note = ("the earlier task's politicas.md had no section %r (an older form): it was added blank "
                "from the template, and the rest copied as it was; check the items that belong to one "
                "assignment only (deadline, e-mail…), which may be in it" % OWN)
    return "\n".join(unconfirmed(out, template)).rstrip("\n") + "\n", note


def unconfirmed(lines, template):
    """The lines of a new task's politicas.md with the item "Values confirmed by the instructor
    (date)" blank: emptied if the earlier task had it, added after the first "## " heading (as in
    the template) if it did not and the template has it."""
    found = False
    out = []
    for line in lines:
        m = CONFIRMED.match(line)
        if m:
            found = True
            line = m.group(1)
        out.append(line)
    tpl = [m.group(1) for m in (CONFIRMED.match(t) for t in template.splitlines()) if m]
    if found or not tpl:
        return out
    for i, line in enumerate(out):
        if line.startswith("## "):
            j = i + 1
            while j < len(out) and not out[j].strip():
                j += 1
            return out[:j] + [tpl[0]] + out[j:]
    return out


def items(lines):
    """The items of a section, '- text: answer', with an answer that continues on indented lines
    joined to it. HTML comments are left out."""
    text = re.sub(r"<!--.*?-->", "", "\n".join(lines), flags=re.DOTALL)
    out, open_item = [], False
    for line in text.splitlines():
        if line.startswith("- "):
            out.append(line.strip())
            open_item = True
        elif open_item and re.match(r"^\s{2,}\S", line):
            out[-1] += " " + line.strip()
        else:
            open_item = False                # a blank line or prose ends the item before it
    return out


def decisiones(name):
    P = find_task(name)
    pol = os.path.join(P, "politicas.md")
    if not os.path.exists(pol):
        sys.exit("tareas/%s has no politicas.md" % os.path.basename(P))
    secs = sections(open(pol, encoding="utf-8").read())
    print("Decisions of tareas/%s that carry over to a new task (everything but %r):"
          % (os.path.basename(P), OWN))
    n = blank = 0
    for h, lines in secs:
        if not h or is_own(h) or h.startswith("# "):
            continue
        found = items(lines[1:])
        if not found:
            continue
        print()
        print(h)
        for x in found:
            empty = bool(re.search(r":\s*$", x))
            blank += empty
            n += 1
            print(x + (" (blank)" if empty else ""))
    print()
    print("%d item(s), %d of them blank. With --desde these are copied; %r starts blank." % (n, blank, OWN))


# ---------------------------------------------------------------- the commands
def lista():
    import arranque
    names = tasks()
    if not names:
        print("No tasks yet in %s. Create one with: python -I tools/nueva_tarea.py \"<name>\"" % espacio.TAREAS)
        return
    print("%d task(s) in %s:" % (len(names), espacio.TAREAS))
    for n in names:
        try:
            done, nxt = arranque.progress(os.path.join(espacio.TAREAS, n))
        except OSError:
            done, nxt = "?", "run arranque.py inside it"
        print("  %s\n      %s\n      next: %s" % (n, done, nxt))


def create(name, exist_ok, desde=None):
    name = unicodedata.normalize("NFC", name.strip())
    if not espacio.NAME.match(name) or len(name) > 60:
        sys.exit("Not a valid task name: %r. Use letters, digits, spaces, '-' and '_' (e.g. \"Tarea 5\"), "
                 "at most 60 characters, starting with a letter or a digit." % name)
    if re.search(r"entregas|estudiantes|final", name, re.IGNORECASE):
        # .claude/settings.json refuses every shell command that names these words, so a task
        # whose name holds one could not be worked on at all
        sys.exit("Not a valid task name: %r. It may not contain the words \"entregas\", \"estudiantes\" "
                 "or \"final\" (the privacy settings block every command that names them)." % name)
    template = os.path.join(espacio.PLANTILLAS, "politicas.md")
    if not os.path.exists(template):
        sys.exit("plantillas/politicas.md is missing from the workspace %s: download the template again."
                 % espacio.WORKSPACE)
    P = os.path.join(espacio.TAREAS, name)
    clash = [t for t in tasks() if t.lower() == name.lower() and t != name]
    if clash:
        sys.exit("A task named %r already exists (names differ only in capitals): use that one, or "
                 "another name." % clash[0])
    if os.path.exists(P) and not exist_ok:
        sys.exit("tareas/%s already exists. To continue it: cd \"tareas/%s\" && python -I ../../tools/arranque.py . "
                 "To add only what it lacks: python -I tools/nueva_tarea.py \"%s\" --existe-ok" % (name, name, name))
    source = None
    if desde:
        source = find_task(desde)
        if espacio.same(source, P):
            sys.exit("--desde names this same task: give an earlier one.")
        if not os.path.exists(os.path.join(source, "politicas.md")):
            sys.exit("tareas/%s has no politicas.md to carry over." % os.path.basename(source))
    pol = os.path.join(P, "politicas.md")
    if source and os.path.exists(pol):
        sys.exit("tareas/%s already has a politicas.md: --desde never overwrites it. Edit it, or create the "
                 "task under another name." % name)
    made = []
    for d in ("",) + FOLDERS:
        path = os.path.join(P, d)
        if not os.path.isdir(path):
            os.makedirs(path)
            made.append(d + "/" if d else "tareas/%s/" % name)
    espacio.set_active(P)   # the privacy hook keeps the session inside this task from now on
    note = None
    if not os.path.exists(pol):
        if source:
            text, note = carried_over(open(os.path.join(source, "politicas.md"), encoding="utf-8").read(),
                                      open(template, encoding="utf-8").read())
            with open(pol, "w", encoding="utf-8") as fh:
                fh.write(text)
            made.append("politicas.md (from tareas/%s, with %r blank)" % (os.path.basename(source), OWN))
        else:
            shutil.copyfile(template, pol)
            made.append("politicas.md (from plantillas/politicas.md)")
    print("Task folder: %s" % P)
    print("Created: %s" % (", ".join(made) if made else "nothing (it had everything)"))
    if note:
        print("Note: " + note)
    if any(m.startswith("politicas.md") for m in made):
        print("politicas.md: %s" % (
            "the earlier task's decisions, not yet confirmed for this one (the start-up asks whether to keep them)"
            if source else "the template's defaults; the start-up asks the rest in one screen and writes the "
            "date the instructor confirms them"))
    print()
    print("Put these files in it, with exactly these names:")
    width = max(len(f) for f, _ in FILES)
    for f, what in FILES:
        print("  %-*s  %s" % (width, f, what))
    print("Optional: curso.json (this task's own course settings; otherwise the workspace's is used), "
          "solucion_anterior.pdf (last year's solution, if it circulates).")
    print()
    print("Then, from inside the folder: cd \"tareas/%s\" && python -I ../../tools/arranque.py ." % name)


def main():
    args = sys.argv[1:]
    if not args or "-h" in args or "--help" in args:
        print(__doc__)
        return
    bad = espacio.workspace_problem()
    if bad:
        sys.exit("Stopped: " + bad + ".")
    value = lambda k: args[args.index(k) + 1] if k in args and args.index(k) + 1 < len(args) else None
    if "--lista" in args:
        lista()
        return
    if "--decisiones" in args:
        if not value("--decisiones"):
            sys.exit("--decisiones needs a task's name: python -I tools/nueva_tarea.py --decisiones \"<task>\"")
        decisiones(value("--decisiones"))
        return
    if "--desde" in args and not value("--desde"):
        sys.exit("--desde needs the earlier task's name: --desde \"<task>\"")
    taken = {i + 1 for i, a in enumerate(args) if a == "--desde"}
    names = [a for i, a in enumerate(args) if not a.startswith("--") and i not in taken]
    unknown = [a for a in args if a.startswith("--") and a not in ("--existe-ok", "--desde")]
    if unknown or len(names) != 1:
        sys.exit("Give one task name (in quotes if it has spaces), with --desde \"<task>\" or --existe-ok "
                 "if needed; or --lista, or --decisiones \"<task>\". See --help.")
    create(names[0], "--existe-ok" in args, value("--desde"))


if __name__ == "__main__":
    main()
