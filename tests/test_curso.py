"""
curso.json, the student ID pattern, Moodle's English column titles and the shared politicas.md.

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
import arranque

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
    cfg = curso.load(ps)
    check("no curso.json: the defaults", cfg == curso.DEFAULTS)
    check("default ZIP limit: 500 MB, ZIPs built to 480 MB", curso.zip_limit(cfg) == (500e6, 480e6))
    check("default: no student ID pattern", curso.student_id(cfg) is None)
    shutil.copy(os.path.join(HERE, "..", "curso.json"), ps)
    check("the template curso.json gives the defaults", curso.load(ps) == curso.DEFAULTS)
    write(os.path.join(ps, "curso.json"), json.dumps(
        {"course_name": "Example course", "student_id_pattern": "u\\d{6}", "moodle_zip_limit_mb": 250}))
    cfg = curso.load(ps)
    check("values read", cfg["course_name"] == "Example course" and cfg["moodle_zip_limit_mb"] == 250)
    check("ZIP limit 250 MB, ZIPs built to 240 MB", curso.zip_limit(cfg) == (250e6, 240e6))
    write(os.path.join(ps, "curso.json"), json.dumps({"moodle_zip_limit_mb": 100}))
    cfg = curso.load(ps)
    check("a key left out keeps its default", cfg["student_id_pattern"] is None and cfg["moodle_zip_limit_mb"] == 100)
    for bad, what in (("{not json", "invalid JSON stops"),
                      ('{"student_id_pattern": "u(\\\\d"}', "an invalid regex stops"),
                      ('{"moodle_zip_limit_mb": "big"}', "a limit that is not a number stops"),
                      ('{"moodle_zip_limit_mb": 0}', "a limit of 0 stops"),
                      ('["a list"]', "a JSON that is not an object stops")):
        write(os.path.join(ps, "curso.json"), bad)
        check(what, exits(curso.load, ps))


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
    ps = os.path.join(tmp, "ps_en")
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
    code, out = run(os.path.join(TOOLS, "moodle.py"), ps, "--grupos", "grupos_moodle.txt", "--write")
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
    check("grades filled, late group halved", [r["Grade"] for r in rows] == ["8,5", "8,5", "3,5"])
    other = [{k: v for k, v in r.items() if k != "Grade"} for r in rows]
    orig = [{k: v for k, v in r.items() if k != "Grade"}
            for r in csv.DictReader(io.StringIO(WORKSHEET_EN))]
    check("every other field unchanged", other == orig)
    with zipfile.ZipFile(os.path.join(ps, "final", "moodle", "retroalimentacion_1.zip")) as z:
        names = sorted(z.namelist())
    check("ZIP folders in Moodle's format", names == [
        "S301 G4_100001_assignsubmission_file/S301_G4_comentado.pdf",
        "S302 G1_100002_assignsubmission_file/S302_G1_comentado.pdf"])
    code, out = run(os.path.join(TOOLS, "arranque.py"), ps)
    check("arranque.py: no column missing in an English worksheet",
          code == 0 and "missing columns" not in out)


def test_policies(tmp):
    single = os.path.join(tmp, "alone", "ps")
    write(os.path.join(single, "politicas.md"), "# Policies\n\n- Deadline: Friday\n")
    check("one folder, no ../politicas.md: nothing copied", arranque.sync_policies(single) is None)
    check("one folder: its politicas.md untouched",
          open(os.path.join(single, "politicas.md"), encoding="utf-8").read() == "# Policies\n\n- Deadline: Friday\n")
    code, out = run(os.path.join(TOOLS, "arranque.py"), single)
    line = [x for x in out.splitlines() if "politicas.md" in x]
    check("arranque.py says OK for a single folder's own politicas.md",
          line and line[0].split()[0] == "OK" and "single folder" in line[0])
    root = os.path.join(tmp, "shared")
    mine = os.path.join(root, "any name")
    write(os.path.join(root, "politicas.md"), "# Shared\n\n- Deadline: Monday\n\n## Solo para esta carpeta\n\n- ignored\n")
    write(os.path.join(mine, "politicas.md"), "old\n\n## Solo para esta carpeta\n\n- groups named with letters\n")
    note = arranque.sync_policies(mine)
    text = open(os.path.join(mine, "politicas.md"), encoding="utf-8").read()
    check("shared file copied, whatever the folder is called", note and note.startswith("copied"))
    check("the folder's own section kept, the shared file's dropped",
          "Deadline: Monday" in text and "groups named with letters" in text and "ignored" not in text)
    check("the folder's earlier policies kept aside",
          os.path.exists(os.path.join(mine, "politicas_antes_de_compartir.md")))
    check("a second run changes nothing", arranque.sync_policies(mine).startswith("the same"))


def main():
    tmp = tempfile.mkdtemp(prefix="test_curso_")
    try:
        test_config(tmp)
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
