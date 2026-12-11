"""
curso.json, the student ID pattern, Moodle's English column titles, the workspace fallback of curso.json and the start-up check of a task folder.

    python -I tests/test_curso.py

Builds tiny invented files in a temporary folder (no real data, nothing outside it is touched)
and runs the tools on them. Exits with 1 if any check fails.
"""
import csv
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "tools")
sys.path.insert(0, TOOLS)
import curso
import anonymize_submissions as anon

failures = []


def check(what, cond):
    print("%-4s %s" % ("ok" if cond else "FAIL", what))
    if not cond:
        failures.append(what)


def exits(f, *a):
    try:
        f(*a)
    except SystemExit:
        return True
    return False


def write(path, text, encoding="utf-8"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding=encoding, newline="") as fh:
        fh.write(text)


def run(*args):
    r = subprocess.run([sys.executable, "-I"] + list(args), capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def test_config(tmp):
    ps = os.path.join(tmp, "config")
    os.makedirs(ps)
    cfg = curso.load(ps, workspace=ps)
    check("no curso.json: the defaults", cfg == curso.DEFAULTS)
    check("default ZIP limit: 500 MB, ZIPs built to 480 MB", curso.zip_limit(cfg) == (500e6, 480e6))
    check("default: no student ID pattern", curso.student_id(cfg) is None)
    shutil.copy(os.path.join(HERE, "..", "curso.json"), ps)
    check("the template curso.json gives the defaults", curso.load(ps, workspace=ps) == curso.DEFAULTS)
    write(os.path.join(ps, "curso.json"), json.dumps(
        {"course_name": "Example course", "student_id_pattern": "u\\d{6}", "moodle_zip_limit_mb": 250}))
    cfg = curso.load(ps, workspace=ps)
    check("values read", cfg["course_name"] == "Example course" and cfg["moodle_zip_limit_mb"] == 250)
    check("ZIP limit 250 MB, ZIPs built to 240 MB", curso.zip_limit(cfg) == (250e6, 240e6))
    write(os.path.join(ps, "curso.json"), json.dumps({"moodle_zip_limit_mb": 100}))
    cfg = curso.load(ps, workspace=ps)
    check("a key left out keeps its default", cfg["student_id_pattern"] is None and cfg["moodle_zip_limit_mb"] == 100)
    for bad, what in (("{not json", "invalid JSON stops"),
                      ('{"student_id_pattern": "u(\\\\d"}', "an invalid regex stops"),
                      ('{"moodle_zip_limit_mb": "big"}', "a limit that is not a number stops"),
                      ('{"moodle_zip_limit_mb": 0}', "a limit of 0 stops"),
                      ('["a list"]', "a JSON that is not an object stops")):
        write(os.path.join(ps, "curso.json"), bad)
        check(what, exits(curso.load, ps, ps))


def test_student_id():
    m = anon.Matcher([{"ada", "quiros"}], {"98765"}, set())
    anon.STUDENT_ID = None
    check("no pattern: u123456 is not an ID", not m.is_id("u123456"))
    check("no pattern: the roster's own ID still is", m.is_id("98765"))
    check("no pattern: an e-mail still is", m.is_id("someone@example.org"))
    anon.STUDENT_ID = curso.student_id({"student_id_pattern": "u\\d{6}"})
    for w in ("u123456", "U123456", "(u123456),", "u123456."):
        check("pattern u\\d{6}: %r is an ID" % w, m.is_id(w))
    for w in ("u1234567", "123456", "su123456", "equilibrium"):
        check("pattern u\\d{6}: %r is not" % w, not m.is_id(w))
    anon.STUDENT_ID = curso.student_id({"student_id_pattern": "\\d{4}-[a-z]"})
    check("pattern with a hyphen matches the whole word", m.is_id("2024-X") and not m.is_id("2024"))
    anon.STUDENT_ID = None


def test_aliases(tmp):
    es = ["Nombre", "Apellido(s)", "Número de ID", "Dirección de correo", "Grupos"]
    en = ["First name", "Last name", "ID number", "Email address", "Groups"]
    old = ["First name", "Surname", "ID number", "Email address", "Groups"]
    for h, lang in ((es, "Spanish"), (en, "English"), (old, "English, Surname")):
        check("participants list in %s: every column found" % lang,
              not curso.missing(h, ("Nombre", "Apellido(s)", "Grupos", "Número de ID")))
    check("the title as the file writes it", curso.column(["﻿Full name", "GRADE"], "Calificación") == "GRADE")
    check("a missing column is reported", curso.missing(["First name"], ("Nombre", "Grupos")) == ["Grupos"])
    path = os.path.join(tmp, "roster_en.csv")
    write(path, "First name,Last name,ID number,Email address,Groups\r\n"
                "Ada,Quirós Brisa,98765,ada@example.org,S301 G4\r\n"
                "Telmo,Fenoll Arcilla,87654,telmo@example.org,S302 G1\r\n", encoding="utf-8-sig")
    students, ids, groups = anon.read_roster(path)
    check("English roster read: names, IDs, groups",
          students == [{"ada", "quiros", "brisa"}, {"telmo", "fenoll", "arcilla"}]
          and ids == {"98765", "87654"} and groups == ["S301 G4", "S302 G1"])


WORKSHEET_EN = ('"Identifier","Full name","Email address","Status","Group","Grade","Maximum Grade",'
                '"Grade can be changed","Last modified (submission)","Last modified (grade)","Feedback comments"\r\n'
                '"Participant 1001","Ada Quirós Brisa",ada@example.org,"Submitted for grading",'
                '"S301 G4",,10.00,Yes,"Monday, 1 January 2001, 10:00 AM",-,\r\n'
                '"Participant 1002","Nélida Zarzal Ondarra",nelida@example.org,"Submitted for grading",'
                '"S301 G4",,10.00,Yes,"Monday, 1 January 2001, 10:00 AM",-,\r\n'
                '"Participant 1003","Telmo Fenoll Arcilla",telmo@example.org,'
                '"Submitted for grading - Assignment was submitted 2 hours late","S302 G1",,10.00,Yes,'
                '"Monday, 1 January 2001, 10:00 PM",-,\r\n')


def test_moodle_english(tmp):
    import fitz
    ps = os.path.join(WS, "tareas", "ps_en")
    write(os.path.join(ps, "rubrica.json"), json.dumps(
        {"bloques": [{"id": "b1", "peso": 1, "checks": [{"max": 10}]}]}))
    write(os.path.join(ps, "correccion", "notas.csv"), "grupo,nota_final,b1\nS301 G4,8.5,8.5\nS302 G1,3.5,7\n")
    write(os.path.join(ps, "correccion", "tardias.csv"), "grupo\nS302 G1\n")
    write(os.path.join(ps, "estudiantes", "hoja_calificaciones.csv"), WORKSHEET_EN, encoding="utf-8-sig")
    write(os.path.join(ps, "grupos_moodle.txt"),
          '<option value="100001">S301 G4</option>\n<option value="100002">S302 G1</option>\n')
    for g in ("S301_G4", "S302_G1"):
        d = fitz.open()
        d.new_page()
        os.makedirs(os.path.join(ps, "final"), exist_ok=True)
        d.save(os.path.join(ps, "final", g + "_comentado.pdf"))
        d.close()
    code, out = run(os.path.join(WS_TOOLS, "moodle.py"), ps, "--grupos", "grupos_moodle.txt", "--write")
    check("moodle.py runs on an English worksheet", code == 0)
    if code:
        print(out)
        return
    check("late by the English Status", "late according to Estado: S302 G1" in out)
    res = os.path.join(ps, "final", "moodle", "calificaciones.csv")
    raw = open(res, "rb").read()
    before = WORKSHEET_EN.encode("utf-8")
    check("written back with its own BOM and English headers",
          raw.startswith(b"\xef\xbb\xbf") and raw[3:].split(b"\r\n")[0] == before.split(b"\r\n")[0])
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    check("grades filled, late group halved, decimal point (English worksheet)",
          [r["Grade"] for r in rows] == ["8.5", "8.5", "3.5"])
    check("the separator and why are printed", "decimal separator of the grades: '.'" in out)
    other = [{k: v for k, v in r.items() if k != "Grade"} for r in rows]
    orig = [{k: v for k, v in r.items() if k != "Grade"}
            for r in csv.DictReader(io.StringIO(WORKSHEET_EN))]
    check("every other field unchanged", other == orig)
    with zipfile.ZipFile(os.path.join(ps, "final", "moodle", "retroalimentacion_1.zip")) as z:
        names = sorted(z.namelist())
    check("ZIP folders in Moodle's format", names == [
        "S301 G4_100001_assignsubmission_file/S301_G4_comentado.pdf",
        "S302 G1_100002_assignsubmission_file/S302_G1_comentado.pdf"])
    code, out = run(os.path.join(WS_TOOLS, "arranque.py"), ps)
    check("arranque.py: no column missing in an English worksheet",
          code == 0 and "missing columns" not in out)


def test_policies(tmp):
    """arranque.py counts the blank items of the task's politicas.md and runs only in a task folder."""
    task = os.path.join(WS, "tareas", "alone")
    write(os.path.join(task, "politicas.md"), "# Policies\n\n- Deadline: Friday\n- Tone:\n")
    code, out = run(os.path.join(WS_TOOLS, "arranque.py"), task)
    line = [x for x in out.splitlines() if "politicas.md" in x]
    check("arranque.py: the task's own politicas.md, 1 item blank",
          code == 0 and line and line[0].split()[0] == "CHECK" and "1 items still blank" in line[0])
    check("arranque.py writes nothing into politicas.md",
          open(os.path.join(task, "politicas.md"), encoding="utf-8").read() == "# Policies\n\n- Deadline: Friday\n- Tone:\n")
    write(os.path.join(task, "politicas.md"), "# Policies\n\n## Set-up\n\n- Values confirmed by the instructor (date):\n"
          "- Language:\n- Grade scale: out of 10\n- Deadline (asked at step 8):\n- Graphs (asked at step 3):\n")
    code, out = run(os.path.join(WS_TOOLS, "arranque.py"), task)
    line = [x for x in out.splitlines() if "politicas.md" in x]
    check("arranque.py: a new task's settings reported as not confirmed, not as a count of blanks",
          code == 0 and line and line[0].split()[0] == "CHECK" and "settings not confirmed yet" in line[0]
          and "1 items blank" in line[0])
    check("arranque.py: items asked at a later step are not counted as blank",
          "2 asked later, at their step (step 3: 1, step 8: 1)" in line[0])
    write(os.path.join(task, "politicas.md"), "# Policies\n\n- Values confirmed by the instructor (date): 3 March 2026\n"
          "- Language: català\n- Deadline (asked at step 8):\n")
    code, out = run(os.path.join(WS_TOOLS, "arranque.py"), task)
    line = [x for x in out.splitlines() if "politicas.md" in x]
    check("arranque.py: confirmed, nothing blank but a later item: OK, with the date",
          code == 0 and line and line[0].split()[0] == "OK" and "settings confirmed 3 March 2026" in line[0]
          and "1 asked later" in line[0])
    tpl = os.path.join(WS, "tareas", "fresh")
    write(os.path.join(tpl, "politicas.md"), open(os.path.join(WS, "plantillas", "politicas.md"), encoding="utf-8").read())
    code, out = run(os.path.join(WS_TOOLS, "arranque.py"), tpl)
    line = [x for x in out.splitlines() if "politicas.md" in x]
    check("arranque.py on the template: not confirmed, only the start-up screen's items blank",
          line and "settings not confirmed yet" in line[0] and "5 items blank" in line[0])
    code, out = run(os.path.join(WS_TOOLS, "arranque.py"), os.path.join(tmp, "outside"))
    check("arranque.py stops on a folder outside tareas/", code == 1 and "not a task folder" in out)
    code, out = run(os.path.join(WS_TOOLS, "arranque.py"), WS)
    check("arranque.py stops on the workspace itself", code == 1 and "not a task folder" in out)


def make_workspace(tmp):
    """A copy of the workspace's tools and templates, so the tools find it through their own path."""
    global WS, WS_TOOLS
    WS = os.path.join(tmp, "ws")
    ign = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(TOOLS, os.path.join(WS, "tools"), ignore=ign)
    shutil.copytree(os.path.join(HERE, "..", "plantillas"), os.path.join(WS, "plantillas"), ignore=ign)
    for f in ("GRADING_GUIDE.md", "curso.json"):
        shutil.copy(os.path.join(HERE, "..", f), WS)
    os.makedirs(os.path.join(WS, "tareas"))
    os.makedirs(os.path.join(tmp, "outside"))
    WS_TOOLS = os.path.join(WS, "tools")


def test_fallback(tmp):
    """curso.json: the task's own, else the workspace's."""
    ws = os.path.join(tmp, "fallback")
    task = os.path.join(ws, "tareas", "t1")
    os.makedirs(task)
    write(os.path.join(ws, "curso.json"), json.dumps({"course_name": "Workspace course", "moodle_zip_limit_mb": 300}))
    cfg = curso.load(task, workspace=ws)
    check("no task curso.json: the workspace's is used", cfg["course_name"] == "Workspace course"
          and cfg["moodle_zip_limit_mb"] == 300 and curso.source(task, ws) == os.path.join(ws, "curso.json"))
    write(os.path.join(task, "curso.json"), json.dumps({"course_name": "Task course"}))
    cfg = curso.load(task, workspace=ws)
    check("the task's curso.json wins, whole (no key taken from the workspace's)",
          cfg["course_name"] == "Task course" and cfg["moodle_zip_limit_mb"] == 500)
    os.remove(os.path.join(ws, "curso.json"))
    os.remove(os.path.join(task, "curso.json"))
    check("neither: the defaults", curso.load(task, workspace=ws) == curso.DEFAULTS and curso.source(task, ws) is None)
    check("the default workspace is the folder above tools/",
          os.path.realpath(curso.WORKSPACE) == os.path.realpath(os.path.join(HERE, "..")))
    # the tool itself, in a copy of the workspace: the workspace's curso.json, then the task's
    t2 = os.path.join(WS, "tareas", "cfg")
    os.makedirs(t2)
    write(os.path.join(WS, "curso.json"), json.dumps({"course_name": "WS"}))
    code, out = run(os.path.join(WS_TOOLS, "curso.py"), t2)
    check("curso.py: the workspace's curso.json", code == 0 and "the workspace's" in out and '"WS"' in out)
    write(os.path.join(t2, "curso.json"), json.dumps({"course_name": "T2"}))
    code, out = run(os.path.join(WS_TOOLS, "curso.py"), t2)
    check("curso.py: the task's own curso.json", code == 0 and "the task's own" in out and '"T2"' in out)
    shutil.copy(os.path.join(HERE, "..", "curso.json"), WS)


def main():
    tmp = tempfile.mkdtemp(prefix="test_curso_")
    try:
        make_workspace(tmp)
        test_config(tmp)
        test_fallback(tmp)
        test_student_id()
        test_aliases(tmp)
        test_moodle_english(tmp)
        test_policies(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("ALL OK" if not failures else "%d FAILURE(S)" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
