"""Start-up check: which of the files ARRANQUE.md asks for are already in this folder, and
how far the grading has got. Run it at the start of every session, new or resumed, and ask
the TA only for what it lists as MISSING or CHECK.

    python -I tools/arranque.py <PS folder>        (normally ".", run from inside it)

Policies. A single folder needs nothing more: its own politicas.md is the one used, as it is.
Optionally, several instructors grading the same problem set can each have a folder next to the
others, with one shared politicas.md in the folder above (../politicas.md). Then that file counts:
this script copies it into the folder's own politicas.md, keeping only the folder's own last
section, the one under the heading "## Solo para esta carpeta" (what differs in this folder only,
such as groups named with letters). The section is found by that heading alone, whatever the
folders are called. Edit the shared file, never the copy. This is the only thing it writes, and
../politicas.md the only file outside the folder it reads.

Course settings come from curso.json (see tools/curso.py); its course_name, if any, is printed.

Apart from that it writes nothing. It looks inside entregas/ and estudiantes/ only to count files and to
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

sys.stdout.reconfigure(encoding="utf-8")
EXTS = (".pdf", ".docx")
MOODLE_DIR = re.compile(r"_\d{4,}_assignsubmission_\w+_?$")


def header(path):
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    return next(csv.reader(io.StringIO(text)), []), max(0, len(text.splitlines()) - 1)


def blank_items(path):
    """Lines of politicas.md such as '- Deadline: ' still empty after the colon."""
    n = 0
    lines = open(path, encoding="utf-8").read().splitlines()
    for i, line in enumerate(lines):
        follow = lines[i + 1] if i + 1 < len(lines) else ""
        # a line ending in ":" whose answer continues on the indented lines below is filled in
        if line.startswith("- ") and re.search(r":\s*$", line) and not re.match(r"^\s{2,}\S", follow):
            n += 1
    return n


LOCAL = "## Solo para esta carpeta"
NOTE = ("<!-- Copy of ../politicas.md, shared by every instructor of this problem set. Edit that file, "
        "not this one: tools/arranque.py copies it again at every session. Only the last section, this "
        "folder's own, is kept. -->")
OLD_NOTES = ("<!-- Copia de ../politicas.md",)          # the same note, as earlier versions wrote it
LOCAL_RX = re.compile(r"^## Solo para esta carpeta[ \t]*$", re.MULTILINE)


def own_section(text):
    """The text of the folder's own section: what follows the last heading line '## Solo para esta carpeta'."""
    found = list(LOCAL_RX.finditer(text))
    return text[found[-1].end():].strip("\n") if found else ""


def before_section(text):
    found = list(LOCAL_RX.finditer(text))
    return text[:found[0].start()].rstrip("\n") if found else text


def sync_policies(P):
    """Copy ../politicas.md into politicas.md, keeping this folder's own section. Returns a note."""
    shared = os.path.join(os.path.dirname(P), "politicas.md")
    local = os.path.join(P, "politicas.md")
    if not os.path.exists(shared):
        return None
    text = open(shared, encoding="utf-8").read().rstrip("\n")
    text = before_section(text)                           # a folder's section never comes from the shared file
    old = open(local, encoding="utf-8").read() if os.path.exists(local) else ""
    mine = own_section(old)
    new = NOTE + "\n\n" + text + "\n\n" + LOCAL + "\n\n" + (mine + "\n" if mine else
          "- (what differs in this folder only, e.g. groups named with letters; leave empty if nothing)\n")
    if new != old:
        if old and NOTE not in old and not any(n in old for n in OLD_NOTES):
            # the folder had its own policies before the shared file existed: keep them aside
            keep = os.path.join(P, "politicas_antes_de_compartir.md")
            if not os.path.exists(keep):
                with open(keep, "w", encoding="utf-8") as fh:
                    fh.write(old)
        with open(local, "w", encoding="utf-8") as fh:
            fh.write(new)
        return "copied from ../politicas.md (shared by every instructor)"
    return "the same as ../politicas.md (shared by every instructor)"


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    P = os.path.abspath(sys.argv[1])
    lines = []

    def say(state, what, note=""):
        lines.append((state, what, note))

    def have(name):
        return os.path.exists(os.path.join(P, name))

    cfg = curso.load(P)
    print("Start-up check of %s%s" % (os.path.basename(P),
                                      " (%s)" % cfg["course_name"] if cfg["course_name"] else ""))
    if not have("GRADING_GUIDE.md") or not os.path.isdir(os.path.join(P, "tools")):
        print("This does not look like a problem set's folder (no GRADING_GUIDE.md or tools/). "
              "Start the session inside the PS folder itself.")
    # 1. the instructors' documents
    for name, what in (("enunciado.pdf", "problem set statement"), ("solucion.pdf", "official solution")):
        say("OK" if have(name) else "MISSING", name, what)
    md, docx = have("criterios.md"), have("criterios.docx")
    if md and docx and os.path.getmtime(os.path.join(P, "criterios.docx")) > os.path.getmtime(os.path.join(P, "criterios.md")) + 60:
        say("CHECK", "criterios.md", "criterios.docx is newer: convert it again and show the TA the differences")
    elif md:
        say("OK", "criterios.md", "grading criteria")
    elif docx:
        say("CHECK", "criterios.md", "only criterios.docx: convert it to criterios.md (the session can)")
    else:
        say("MISSING", "criterios.md", "grading criteria, from the professor (latest version)")
    if have("preguntas_core.md"):
        shots = len([f for f in os.listdir(os.path.join(P, "preguntas_core"))
                     if not f.startswith(".")]) if os.path.isdir(os.path.join(P, "preguntas_core")) else 0
        say("OK", "preguntas_core.md", "%d files in preguntas_core/" % shots)
    else:
        say("MISSING", "preguntas_core.md", "exact wording of the textbook exercises the statement cites "
            "(write 'none' in the file if it cites none)")
    shared_note = sync_policies(P)
    if have("politicas.md"):
        n = blank_items(os.path.join(P, "politicas.md"))
        where = (shared_note + "; ") if shared_note else "this folder's own (single folder, no ../politicas.md); "
        say("CHECK" if n else "OK", "politicas.md", where + ("%d items still blank" % n if n else "filled in"))
    else:
        say("MISSING", "politicas.md", "copy it from the template into this folder (or, with several "
            "instructors' folders side by side, to ../politicas.md) and fill it in with the instructors")
    # 2. the submissions (counts only)
    ent = os.path.join(P, "entregas")
    top = nested = folders = moodle = 0
    if os.path.isdir(ent):
        for f in os.listdir(ent):
            p = os.path.join(ent, f)
            if os.path.isdir(p):
                if f == "_tmp":
                    continue
                folders += 1
                moodle += bool(MOODLE_DIR.search(f))
                nested += sum(1 for _, _, fs in os.walk(p) for g in fs if g.lower().endswith(EXTS)
                              and not g.startswith("~$"))
            elif f.lower().endswith(EXTS) and not f.startswith(("~$", "revisar_")):
                top += 1
    if top and not nested:
        say("OK", "entregas/", "%d submissions" % top)
    elif nested:
        say("CHECK", "entregas/", "%d files at the top, %d inside %d subfolders (%d named like Moodle's "
            "download). The anonymizer reads only the top: unzip the download into a folder outside "
            "this one and bring it in with --from (step 1), or ask the TA to move the files up"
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
    if have("grupos_moodle.txt"):
        ids = sum(1 for line in open(os.path.join(P, "grupos_moodle.txt"), encoding="utf-8", errors="replace")
                  if re.search(r"\d{5,}", line))
        say("OK" if ids else "CHECK", "grupos_moodle.txt", "%d lines with a group id" % ids)
    else:
        say("LATER", "grupos_moodle.txt", "group assignments only; needed at step 8")
    corr = os.path.join(P, "correccion")
    say("OK" if os.path.exists(os.path.join(corr, "tas.csv")) else "LATER", "correccion/tas.csv",
        "which TA reviews which seminars (needed for the review tables, step 7)")
    say("OK" if os.path.exists(os.path.join(corr, "tardias.csv")) else "LATER", "correccion/tardias.csv",
        "late groups graded at half marks (step 8)")
    width = max(len(w) for _, w, _ in lines)
    for state, what, note in lines:
        print("  %-8s %-*s  %s" % (state, width, what, note))

    # Where the grading is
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
    print()
    print("Progress: coded copies %d%s; rubrica.json %s; audit %s; pilot list %s; rulings %s; "
          "first-pass files %d; final notes %s"
          % (len(codes), " (route: %s)" % mode if mode else "",
             "yes" if have("rubrica.json") else "no",
             "yes" if os.path.exists(os.path.join(corr, "auditoria.md")) else "no",
             "yes" if os.path.exists(os.path.join(corr, "piloto.txt")) else "no",
             "yes" if dec else "no", graded,
             "yes" if os.path.exists(os.path.join(corr, "notas.csv")) else "no"))
    if not codes:
        nxt = "step 0 (ask for what is MISSING), then the route question and steps 1-2"
    elif not have("rubrica.json"):
        nxt = "step 3 (rubric and audit)"
    elif not dec:
        nxt = "step 4 (pilot of 8 to 10 copies; remind the TA it is a pilot, not the whole class)"
    elif graded < len(codes):
        nxt = "step 4 or 5: run tools/estado.py . to see which copies still need a grader"
    else:
        nxt = "steps 6-8"
    print("Likely next: %s." % nxt)
    print("Ask the TA only for MISSING and CHECK items the next steps need; LATER items can wait.")


if __name__ == "__main__":
    main()
