"""Start-up check: which of the files ARRANQUE.md asks for are already in this task folder, and
how far the grading has got. Run it at the start of every session, new or resumed, and ask
the user only for what it lists as MISSING or CHECK.

    cd "tareas/<name>" && python -I ../../tools/arranque.py .

The folder must be a task folder, tareas/<name>/ inside the workspace (the folder that holds
tools/ and GRADING_GUIDE.md); tools/nueva_tarea.py creates one. Its own politicas.md is the one
used. Of it, this script reports:
  - whether the instructor has confirmed the settings yet (the item "Values confirmed by the
    instructor (date)", which the start-up fills in once its summary screen is answered);
  - how many items are still blank, an item that ends with a colon and nothing after it;
  - apart from those, the blank items whose label says "(asked at step N)": they are asked at
    that step (the deadline at step 8, say), so they are not missing at start-up.

Course settings come from curso.json, the task's own or else the workspace's (see tools/curso.py);
its course_name, if any, is printed.

It writes nothing. It looks inside entregas/ and estudiantes/ only to count files and to
check that the class list and the worksheet exist and have the columns the tools need. It
prints the folder's own fixed file names, counts and column titles: never the name of a
submission, never a row of a class list or worksheet.
"""
import csv
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
import curso
import espacio
import tablas

sys.stdout.reconfigure(encoding="utf-8")
EXTS = (".pdf", ".docx", ".odt", ".doc")
IMAGES = (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff")
MOODLE_DIR = re.compile(r"_\d{4,}_assignsubmission_\w+_?$")


def header(path):
    """Column titles and number of rows (UTF-8 or cp1252, ',' or ';'): titles only, never a row."""
    return tablas.header(path)


def no_labels(roster, cols):
    """True when the class list has group labels and none is written like S101 G1 (101A or
    other names instead)."""
    gcol = curso.column(cols, "Grupos")
    vals = [v for v in ((r.get(gcol) or "").strip() for r in tablas.read_rows(roster)) if v] if gcol else []
    return bool(vals) and not any(tablas.group_label(v) for v in vals)


CONFIRMED = re.compile(r"^- Values confirmed by the instructor\b[^:]*:\s*(.*)$")
LATER_STEP = re.compile(r"\(asked at step (\d+)\)\s*:\s*$")


def policy_items(path):
    """(confirmed, blank, later) of a politicas.md. confirmed: the date after "Values confirmed by
    the instructor (date):", "" while it is blank, None when the file has no such item (an older
    form). blank: the number of items still empty after the colon, that item and those asked
    later left out. later: {step: number of blank items whose label says "(asked at step N)"}."""
    confirmed, blank, later = None, 0, {}
    lines = open(path, encoding="utf-8").read().splitlines()
    for i, line in enumerate(lines):
        follow = lines[i + 1] if i + 1 < len(lines) else ""
        m = CONFIRMED.match(line)
        if m:
            confirmed = m.group(1).strip()
            continue
        # a line ending in ":" whose answer continues on the indented lines below is filled in
        if line.startswith("- ") and re.search(r":\s*$", line) and not re.match(r"^\s{2,}\S", follow):
            step = LATER_STEP.search(line)
            if step:
                later[int(step.group(1))] = later.get(int(step.group(1)), 0) + 1
            else:
                blank += 1
    return confirmed, blank, later


def blank_items(path):
    """The number of items of politicas.md still blank now (see policy_items)."""
    return policy_items(path)[1]


def policy_line(path):
    """(state, note) of the line politicas.md in the report."""
    confirmed, n, later = policy_items(path)
    notes = []
    if confirmed == "":
        notes.append("settings not confirmed yet (the start-up asks them in one screen)")
    elif confirmed:
        notes.append("settings confirmed %s" % confirmed)
    if n:
        notes.append("%d items blank" % n if confirmed == "" else "%d items still blank (the session asks them)" % n)
    elif confirmed is None or confirmed:
        notes.append("filled in")
    if later:
        notes.append("%d asked later, at their step (%s)" % (
            sum(later.values()), ", ".join("step %d: %d" % (k, later[k]) for k in sorted(later))))
    return ("CHECK" if n or confirmed == "" else "OK"), "; ".join(notes)


def progress(P):
    """(what is done, the likely next step) of a task folder, from anonimizadas/, rubrica.json and
    correccion/ only: never entregas/, estudiantes/ or final/. nueva_tarea.py --lista uses it too."""
    have = lambda name: os.path.exists(os.path.join(P, name))
    corr = os.path.join(P, "correccion")
    anon = os.path.join(P, "anonimizadas")
    codes = [f for f in os.listdir(anon) if re.fullmatch(r"G\d+\.pdf", f)] if os.path.isdir(anon) else []
    mode = ""
    if os.path.exists(os.path.join(anon, "modo.json")):
        try:
            anonymized = json.load(open(os.path.join(anon, "modo.json"), encoding="utf-8"))["anonimizar"]
            mode = "A, anonymized" if anonymized else "B, coded only"
        except (ValueError, OSError, KeyError, TypeError):
            mode = "?"
    p1 = os.path.join(corr, "pasada1")
    graded = len([f for f in os.listdir(p1) if re.fullmatch(r"G\d+\.json", f)]) if os.path.isdir(p1) else 0
    dec = os.path.isdir(corr) and any(re.fullmatch(r"decisiones.*\.md", f) for f in os.listdir(corr))
    approved = False   # correccion/piloto_aprobado.json, written by piloto.py aprobar (read here directly)
    try:
        approved = bool(json.load(open(os.path.join(corr, "piloto_aprobado.json"), encoding="utf-8")).get("fecha"))
    except (OSError, ValueError, AttributeError):
        pass
    done = ("coded copies %d%s; rubrica.json %s; audit %s; pilot list %s; rulings %s; pilot approved %s; "
            "first-pass files %d; final notes %s" % (len(codes), " (route: %s)" % mode if mode else "",
                                "yes" if have("rubrica.json") else "no",
                                "yes" if os.path.exists(os.path.join(corr, "auditoria.md")) else "no",
                                "yes" if os.path.exists(os.path.join(corr, "piloto.txt")) else "no",
                                "yes" if dec else "no", "yes" if approved else "no", graded,
                                "yes" if os.path.exists(os.path.join(corr, "notas.csv")) else "no"))
    if not codes:
        nxt = "step 0 (ask for what is MISSING and the settings), then the route question and steps 1-2"
    elif not have("rubrica.json"):
        nxt = "step 3 (rubric and audit)"
    elif not approved:
        nxt = ("step 4 (pilot of 8 to 10 copies; remind the user it is a pilot, not the whole class; once the "
               "person grading approves it, record it with %s)" % espacio.cmd("piloto.py", "aprobar ."))
    elif graded < len(codes):
        nxt = "step 4 or 5: run %s to see which copies still need a grader" % espacio.cmd("estado.py", ".")
    elif not have(os.path.join("correccion", "notas.csv")):
        nxt = "steps 6-8"
    else:
        nxt = "steps 7-8 (review, final grades, Moodle upload)"
    return done, nxt


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    espacio.check_options(sys.argv[1:])
    P = os.path.abspath(sys.argv[1])
    bad = espacio.workspace_problem()
    if bad:
        sys.exit("Stopped: " + bad + ".")
    if not espacio.is_task(P):
        sys.exit("Stopped: %s is not a task folder. A task folder is tareas/<name>/ inside the workspace "
                 "(%s). Create one from the workspace with: python -I tools/nueva_tarea.py \"<name>\" "
                 "(list them with --lista), then run this from inside it: cd \"tareas/<name>\" && "
                 "python -I ../../tools/arranque.py ." % (P, espacio.WORKSPACE))
    espacio.set_active(P)   # from now on the privacy hook keeps the session inside this task
    lines = []

    def say(state, what, note=""):
        lines.append((state, what, note))

    def have(name):
        return os.path.exists(os.path.join(P, name))

    cfg = curso.load(P)
    print("Start-up check of tareas/%s%s" % (os.path.basename(P),
                                             " (%s)" % cfg["course_name"] if cfg["course_name"] else ""))
    print("Task folder: %s" % P)
    # 1. the instructors' documents
    for name, what in (("enunciado.pdf", "problem set statement"), ("solucion.pdf", "official solution")):
        say("OK" if have(name) else "MISSING", name, what)
    md, docx = have("criterios.md"), have("criterios.docx")
    if md and docx and os.path.getmtime(os.path.join(P, "criterios.docx")) > os.path.getmtime(os.path.join(P, "criterios.md")) + 60:
        say("CHECK", "criterios.md", "criterios.docx is newer: convert it again and show the user the differences")
    elif md:
        say("OK", "criterios.md", "grading criteria")
    elif docx:
        say("CHECK", "criterios.md", "only criterios.docx: convert it to criterios.md (the session can)")
    else:
        say("MISSING", "criterios.md", "grading criteria, from the instructor (latest version)")
    if have("preguntas_core.md"):
        shots = len([f for f in os.listdir(os.path.join(P, "preguntas_core"))
                     if not f.startswith(".")]) if os.path.isdir(os.path.join(P, "preguntas_core")) else 0
        say("OK", "preguntas_core.md", "%d files in preguntas_core/" % shots)
    else:
        say("MISSING", "preguntas_core.md", "exact wording of the textbook exercises the statement cites "
            "(write 'none' in the file if it cites none)")
    if have("politicas.md"):
        state, note = policy_line(os.path.join(P, "politicas.md"))
        say(state, "politicas.md", note)
    else:
        say("MISSING", "politicas.md", "the task's policies: run "
            "python -I ../../tools/nueva_tarea.py \"%s\" --existe-ok (copies plantillas/politicas.md)" % os.path.basename(P))
    say("OK", "curso.json",
        "the task's own" if have("curso.json") else "the workspace's (optional: a task may have its own)")
    # 2. the submissions (counts only)
    ent = os.path.join(P, "entregas")
    top = nested = folders = moodle = images = 0
    if os.path.isdir(ent):
        for f in os.listdir(ent):
            p = os.path.join(ent, f)
            if os.path.isdir(p):
                if f in ("_tmp", "_tmp_import"):
                    continue
                folders += 1
                moodle += bool(MOODLE_DIR.search(f))
                nested += sum(1 for _, _, fs in os.walk(p) for g in fs if g.lower().endswith(EXTS)
                              and not g.startswith("~$"))
            elif f.lower().endswith(EXTS) and not f.startswith(("~$", "revisar_")):
                top += 1
            elif f.lower().endswith(IMAGES):
                images += 1
    if images:
        say("CHECK", "entregas/ (images)", "%d image file(s) at the top: the tools use only PDF and Word files. "
            "Move them to a folder outside this one and bring them in with --from (step 1), which makes them "
            "into a PDF" % images)
    if top and not nested:
        say("OK", "entregas/", "%d submissions" % top)
    elif nested:
        say("CHECK", "entregas/", "%d files at the top, %d inside %d subfolders (%d named like Moodle's "
            "download). The anonymizer reads only the top: unzip the download into a folder outside "
            "this one and bring it in with --from (step 1), or move the files up yourself"
            % (top, nested, folders, moodle))
    else:
        say("MISSING", "entregas/", "the submissions from Moodle (Descargar todas las entregas / "
            "Download all submissions)")
    # 3. the class list and the worksheet (column titles only)
    est = os.path.join(P, "estudiantes")
    roster = os.path.join(est, "roster.csv")
    if os.path.exists(roster):
        cols, n = header(roster)
        need = curso.missing(cols, ("Nombre", "Apellido(s)", "Grupos"))
        if not need and no_labels(roster, cols):
            say("CHECK", "estudiantes/roster.csv (groups)", "no group is written like S101 G1 (they may be letters, "
                "like 101A, or other names): before step 1, run %s and, once the user confirms the mapping, "
                "the same with --write. For names other than 101A it also needs the assignment's grading "
                "worksheet in estudiantes/hoja_calificaciones.csv" % espacio.cmd("hoja_grupos.py", "."))
        say("CHECK" if need else "OK", "estudiantes/roster.csv",
            "%d rows; missing columns: %s (download it again from Moodle; tested in Spanish)"
            % (n, curso.described(need)) if need else
            "%d rows, with first name, last name and groups (%s, %s, %s)"
            % ((n,) + tuple(curso.column(cols, c) for c in ("Nombre", "Apellido(s)", "Grupos"))))
    else:
        say("MISSING", "estudiantes/roster.csv", "Moodle > Participantes (Participants), as .csv, with the "
            "column Grupos (Groups)")
    hoja = os.path.join(est, "hoja_calificaciones.csv")
    if os.path.exists(hoja):
        cols, n = header(hoja)
        need = curso.missing(cols, ("Identificador", "Nombre completo", "Estado", "Grupo", "Calificación",
                                    "La calificación puede ser cambiada"))
        say("CHECK" if need else "OK", "estudiantes/hoja_calificaciones.csv",
            "%d rows; missing columns: %s" % (n, curso.described(need)) if need else "%d rows" % n)
    else:
        say("LATER", "estudiantes/hoja_calificaciones.csv", "needed at step 8")
    ids_at = [n for n in (os.path.join("estudiantes", "grupos_moodle.txt"), "grupos_moodle.txt") if have(n)]
    if ids_at:
        ids = sum(1 for n in ids_at for line in open(os.path.join(P, n), encoding="utf-8", errors="replace")
                  if re.search(r"\d{5,}", line))
        say("OK" if ids else "CHECK", ids_at[0].replace(os.sep, "/"),
            "%d lines with a group id%s" % (ids, " (from the folder names of Moodle's download, step 1)"
                                             if ids_at[0].startswith("estudiantes") else ""))
    else:
        say("LATER", "grupos_moodle.txt", "group assignments only, needed at step 8: step 1 writes "
            "estudiantes/grupos_moodle.txt from the folder names of Moodle's download; otherwise copy the "
            "ids from Moodle (moodle.py --help)")
    lost = os.path.join(P, "anonimizadas", "no_importados.csv")
    if os.path.exists(lost) and tablas.read_rows(lost, ("grupo",)):
        say("CHECK", "anonimizadas/no_importados.csv", "%d group(s) sent only files the tools cannot use: "
            "convert them to PDF and bring them in with --from (step 2 lists them)"
            % len(tablas.read_rows(lost, ("grupo",))))
    corr = os.path.join(P, "correccion")
    if os.path.exists(os.path.join(corr, "tas.csv")):
        say("OK", "correccion/tas.csv", "grading with teaching assistants: one review table per TA (step 7)")
    else:
        say("LATER", "correccion/tas.csv", "only when grading with teaching assistants: which TA reviews which "
            "seminars (the session writes it from the answers). Not needed when you grade alone")
    say("OK" if os.path.exists(os.path.join(corr, "tardias.csv")) else "LATER", "correccion/tardias.csv",
        "late groups graded at half marks (step 8)")
    width = max(len(w) for _, w, _ in lines)
    for state, what, note in lines:
        print("  %-8s %-*s  %s" % (state, width, what, note))

    print()
    done, nxt = progress(P)
    print("Progress: " + done)
    print("Likely next: %s." % nxt)
    print("Ask the user only for MISSING and CHECK items the next steps need; LATER items can wait.")


if __name__ == "__main__":
    espacio.guard(main)
