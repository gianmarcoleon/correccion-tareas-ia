"""
The shared pieces and the safety stops: tools/tablas.py (tables saved again by Excel, codes past
G99), the option check and the privacy guard (tools/espacio.py), finish_grading.py's exit status and
stops, the decimal separator in English, the pilot's approval (piloto.py aprobar), the costs of
copying and AI from politicas.md (revision_ta.py copias / aplicar-copias, comprobar_final.py check 9),
the list of changed scores, letter groups and other team names at step 0 (hoja_grupos.py, the
anonymizer and moodle.py) and the import of images, other file types and Moodle's group ids.

    python -I tests/test_tablas.py

Builds a copy of the workspace in a temporary folder, with tiny invented tasks: no real data,
nothing outside it is touched. Exits with 1 if any check fails.
"""
import csv
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(REPO, "tools"))
import fitz  # noqa: E402
import finish_grading as fg  # noqa: E402
import tablas  # noqa: E402

failures = []
WS = TOOLS = HOME = None
PRIVATE, ROSTER = "estudiantes", "roster.csv"


def check(what, cond):
    print("%-4s %s" % ("ok" if cond else "FAIL", what))
    if not cond:
        failures.append(what)


def write(path, text, encoding="utf-8"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding=encoding, newline="") as fh:
        fh.write(text)


def read(path):
    with open(path, encoding="utf-8-sig") as fh:
        return fh.read()


def run(tool, *args, cwd=None, env=None):
    r = subprocess.run([sys.executable, "-I", os.path.join(TOOLS, tool)] + list(args), cwd=cwd or WS,
                       capture_output=True, text=True,
                       env=dict(os.environ, HOME=HOME, PYTHONIOENCODING="utf-8", **(env or {})))
    return r.returncode, r.stdout + r.stderr


def make_workspace(tmp):
    global WS, TOOLS, HOME
    WS = os.path.join(tmp, "espacio de trabajo")
    ign = shutil.ignore_patterns("__pycache__", "*.pyc")
    for d in ("tools", "plantillas"):
        shutil.copytree(os.path.join(REPO, d), os.path.join(WS, d), ignore=ign)
    for f in ("GRADING_GUIDE.md", "curso.json"):
        shutil.copy(os.path.join(REPO, f), WS)
    TOOLS = os.path.join(WS, "tools")
    HOME = os.path.join(tmp, "home")
    os.makedirs(HOME)


def pdf(path, text="tres palabras aquí", pages=1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    d = fitz.open()
    for _ in range(pages):
        d.new_page().insert_text((72, 72), text)
    d.save(path)
    d.close()


# ------------------------------------------------------------------ tablas.py
def test_tablas(tmp):
    p = os.path.join(tmp, "t", "excel.csv")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as fh:
        fh.write("grupo;mensaje\r\nS101 G1;Señal inventada, con coma\r\n".encode("cp1252"))
    rows = tablas.read_rows(p, ("grupo",))
    check("Excel's ';' and cp1252 read", rows == [{"grupo": "S101 G1", "mensaje": "Señal inventada, con coma"}])
    with open(p, "wb") as fh:
        fh.write(b"\xef\xbb\xbf codigo , grupo \nG100,S101 G2\n")
    check("BOM and spaces around the titles", tablas.read_rows(p) == [{"codigo": "G100", "grupo": "S101 G2"}])
    with open(p, "w", encoding="utf-8") as fh:
        fh.write('grupo,mensaje\nS101 G1,"uno; dos; tres"\n')
    check("a ';' inside quotes does not make it the delimiter", tablas.read_rows(p)[0]["mensaje"] == "uno; dos; tres")
    code = subprocess.run([sys.executable, "-I", os.path.join(TOOLS, "tablas.py"), p], capture_output=True,
                          text=True)
    check("tablas.py <file> prints its delimiter and columns", code.returncode == 0 and "grupo" in code.stdout)
    r = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); import tablas; "
                        "tablas.read_rows(%r, ('codigo',))" % (TOOLS, p)], capture_output=True, text=True)
    check("a missing column stops, naming it and the columns there",
          r.returncode == 1 and "codigo" in r.stderr + r.stdout and "mensaje" in r.stderr + r.stdout)
    check("codes past G99", tablas.CODE.findall("G07 G99 G100 G1234 XG01") == ["G07", "G99", "G100", "G1234"])
    check("codes in number order", sorted(["G100", "G11", "G09"], key=tablas.code_order) == ["G09", "G11", "G100"])
    check("group labels", tablas.group_label("s101-g3") == "S101 G3" and tablas.group_label("101A") == "")
    dup = tablas.shared_groups({"G07": "S101 G4", "G19": "S101 G4", "G02": "S102 G1"})
    check("two codes with one group, named", tablas.shared_message(dup) == "G07 and G19 are both S101 G4")


# ------------------------------------------------------------------ espacio.py
def test_guard_and_options():
    code, out = run("estado.py", ".", "--lotes", "3")
    check("an unknown option is refused (exit 2), with the known ones", code == 2 and "--lote" in out)
    code, out = run("piloto.py", ".", "--n")
    check("an option with no value is refused", code == 2 and "needs a value" in out)
    P = os.path.join(WS, "tareas", "opciones")
    os.makedirs(P)
    code, out = run("anonymize_submissions.py", ".", "--from", "x", "--dryrun", cwd=P)
    check("anonymizer: --dryrun is an error, not a real import",
          code == 2 and "--dryrun" in out and not os.path.exists(os.path.join(P, "entregas")))
    prog = ("import sys; sys.path.insert(0, %r); import espacio\n"
            "def f():\n    open('/no/such/folder/Nombre Inventado.pdf')\n"
            "espacio.guard(f)" % TOOLS)
    r = subprocess.run([sys.executable, "-I", "-c", prog], capture_output=True, text=True)
    check("guard: the error's type only, no path or name", r.returncode == 1 and "FileNotFoundError" in r.stdout
          and "Inventado" not in r.stdout + r.stderr)
    r = subprocess.run([sys.executable, "-I", "-c", prog], capture_output=True, text=True,
                       env=dict(os.environ, CORRECCION_DEBUG="1"))
    check("guard: CORRECCION_DEBUG=1 shows the traceback", r.returncode == 1 and "Inventado" in r.stderr)


# ------------------------------------------------------------------ finish_grading.py
def grading_task(name, lang="es", seminars=None):
    P = os.path.join(WS, "tareas", name)
    rub = {"tarea": "Tarea", "comentarios": {"idioma": lang, "tratamiento": None if lang == "en" else "ustedes"},
           "bloques": [{"id": "1", "nombre": "Exercise 1", "checks": [
               {"id": "1a", "max": 1, "valores": [0, 0.5, 1]}]}]}
    if seminars:
        rub["seminarios"] = seminars
    write(os.path.join(P, "rubrica.json"), json.dumps(rub))
    write(os.path.join(P, "anonimizadas", "grupos.csv"), "codigo,grupo\nG01,S101 G1\nG02,S101 G2\n")
    for c in ("G01", "G02"):
        pdf(os.path.join(P, "anonimizadas", c + ".pdf"))
        write(os.path.join(P, "correccion", c + ".json"), json.dumps(
            {"codigo": c, "posible_copia": False, "motivo_copia": "", "comentario_general": "Good work.",
             "checks": [{"id": "1a", "puntos": 0.5, "comentario": "One step missing.", "pagina": 1,
                         "evidencia": "tres palabras aquí", "revisar": False, "motivo_revisar": ""}]}))
    return P


def fg_run(P, *more):
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "finish_grading.py"), ".", "rubrica.json",
                        "--out", "correccion"] + list(more), cwd=P, capture_output=True, text=True,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    return r.returncode, r.stdout + r.stderr


def test_finish_grading():
    check("numbers students read: '.' in English, ',' in es and ca",
          fg.fmt(7.5, "en") == "7.5" and fg.fmt(7.5, "es") == "7,5" and fg.fmt(7.5, "ca") == "7,5")
    P = grading_task("en", "en")
    code, out = fg_run(P)
    check("finish_grading runs (en)", code == 0)
    if code:
        print(out)
    with fitz.open(os.path.join(P, "correccion", "S101_G1_comentado.pdf")) as d:
        notes = " ".join(a.info.get("content", "") for a in d[0].annots())
    check("English notes have a decimal point (0.5 / 1)", "0.5 / 1" in notes and "0,5" not in notes)
    check("English comment with a decimal comma is flagged",
          any("decimal comma" in x for x in fg.Rubric(os.path.join(P, "rubrica.json")).comment_problems("It is 3,5.")))
    os.remove(os.path.join(P, "correccion", "G02.json"))
    code, out = fg_run(P)
    check("a MISSING copy: exit 1, nothing written", code == 1 and "MISSING" in out and "nothing written" in out)
    write(os.path.join(P, "correccion", "G02.json"), "{not json")
    code, out = fg_run(P)
    check("invalid JSON: exit 1", code == 1 and "invalid JSON" in out)
    write(os.path.join(P, "anonimizadas", "grupos.csv"), "codigo,grupo\nG01,S101 G1\nG02,S101 G1\n")
    code, out = fg_run(P)
    check("two codes, one group: stops before writing, naming them",
          code == 1 and "G01 and G02 are both S101 G1" in out)
    write(os.path.join(P, "correccion", "mitad.csv"), "grupo,mensaje\nS999 G9,x\n")
    write(os.path.join(P, "anonimizadas", "grupos.csv"), "codigo,grupo\nG01,S101 G1\nG02,S101 G2\n")
    shutil.copy(os.path.join(P, "correccion", "G01.json"), os.path.join(P, "correccion", "G02.json"))
    code, out = fg_run(P)
    check("a bad row in mitad.csv: exit 1", code == 1 and "mitad.csv" in out)
    os.remove(os.path.join(P, "correccion", "mitad.csv"))
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "finish_grading.py"), ".", "rubrica.json", "--out",
                        "vacia", "--parcial"], cwd=P, capture_output=True, text=True)
    code, out = r.returncode, r.stdout + r.stderr
    check("no copy selected: exit 1, no crash", code == 1 and "no graded copies" in out and "Traceback" not in out)
    write(os.path.join(P, "rubrica_mal.json"), json.dumps({"bloques": [{"id": "1", "checks": [
        {"id": "1a", "max": 1, "valores": [0, 2]}]}]}))
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "finish_grading.py"), ".", "rubrica_mal.json",
                        "--check-rubric"], cwd=P, capture_output=True, text=True)
    check("--check-rubric with errors: exit 1", r.returncode == 1 and "ERRORS" in r.stdout)
    S = grading_task("seminarios", "es", ["S101"])
    write(os.path.join(S, "anonimizadas", "grupos.csv"), "codigo,grupo\nG01,S101 G1\nG02,\n")
    code, out = fg_run(S)
    check("seminarios: a copy with no group is listed, not left out silently", code == 0 and "NOT GRADED" in out
          and "G02" in out)


# ------------------------------------------------------------------ piloto.py aprobar
def test_pilot():
    P = grading_task("piloto")
    code, out = run("piloto.py", "aprobar", ".", cwd=P)
    check("aprobar with no pilot list: refused", code == 1 and "piloto.py ." in out)
    code, out = run("piloto.py", ".", cwd=P)
    check("the pilot is picked", code == 0 and "PILOT: G01 G02" in out)
    code, out = run("piloto.py", "aprobar", ".", cwd=P)
    rec = json.load(open(os.path.join(P, "correccion", "piloto_aprobado.json"), encoding="utf-8"))
    check("aprobar writes correccion/piloto_aprobado.json (date, codes, rubric fingerprint)",
          code == 0 and rec["codigos"] == ["G01", "G02"] and len(rec["rubrica_sha256"]) == 64 and rec["fecha"])
    code, out = run("piloto.py", "aprobar", ".", "--codigos", "G77", cwd=P)
    check("aprobar with a code that is not a copy: refused", code == 1 and "G77" in out)


# ------------------------------------------------------------------ copying and AI: costs from politicas.md
POLICY = ("- The message students read when a copy is flagged for AI: \"Aviso inventado.\"\n"
          "- Partial copying in one exercise (`COPIA`), what it costs (that exercise; the whole submission; "
          "half the grade): %s\n"
          "- Obvious copy-paste from AI (`COPIA_IA`), what it costs (that exercise; the whole submission; "
          "a note only): %s\n"
          "- AI suspicion that is not an obvious copy-paste (`AVISO_IA`), what it costs (a note only, or more): %s\n")


def copy_task(name, copia, copia_ia, aviso):
    P = os.path.join(WS, "tareas", name)
    rub = {"tarea": "Tarea", "comentarios": {"idioma": "es", "tratamiento": "ustedes"},
           "bloques": [{"id": b, "nombre": "Ejercicio " + b, "checks": [
               {"id": b + "a", "max": 1, "valores": [0, 0.5, 1]}]} for b in ("1", "2")]}
    write(os.path.join(P, "rubrica.json"), json.dumps(rub))
    write(os.path.join(P, "anonimizadas", "grupos.csv"),
          "codigo,grupo,fuente\nG01,S101 G1,nombres\nG02,S101 G2,nombres\nG03,S101 G3,nombres\n")
    write(os.path.join(P, "politicas.md"), POLICY % (copia, copia_ia, aviso))
    for c in ("G01", "G02", "G03"):
        pdf(os.path.join(P, "anonimizadas", c + ".pdf"))
        write(os.path.join(P, "correccion", c + ".json"), json.dumps(
            {"codigo": c, "posible_copia": False, "motivo_copia": "", "comentario_general": "Bien.",
             "checks": [{"id": i, "puntos": 1, "comentario": "Bien.", "pagina": 1, "evidencia": "tres palabras aquí",
                         "revisar": False, "motivo_revisar": ""} for i in ("1a", "2a")]}))
    write(os.path.join(P, "correccion", "propuestas_copia.csv"),
          "grupo,tipo,bloque,evidencia\nS101 G1,COPIA,1,inventada\nS101 G2,COPIA_IA,,inventada\n"
          "S101 G3,AVISO_IA,,inventada\n")
    return P


def confirm_all(P, table):
    rows = list(csv.DictReader(io.StringIO(read(table)), delimiter=";"))
    for r in rows:
        r["confirmar"] = "ok"
        r["mensaje"] = r["mensaje"] or "Mensaje inventado."
    with open(table, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter=";")
        w.writeheader()
        w.writerows(rows)
    return rows


def test_copy_costs():
    P = copy_task("costes", "la entrega entera", "la mitad de la nota", "")
    code, out = run("revision_ta.py", "copias", ".", cwd=P)
    check("a blank cost for a proposed kind stops, saying what to write",
          code == 1 and "AVISO_IA" in out and "a note only" in out)
    write(os.path.join(P, "politicas.md"), POLICY % ("la entrega entera", "la mitad de la nota", "quizás"))
    code, out = run("revision_ta.py", "copias", ".", cwd=P)
    check("an answer that is not a cost stops too", code == 1 and "'quizás'" in out)
    write(os.path.join(P, "politicas.md"), POLICY % ("tota l'entrega", "la mitad de la nota", "a note only"))
    code, out = run("revision_ta.py", "copias", ".", cwd=P)
    table = os.path.join(P, "correccion", "revision", "copias.csv")
    rows = confirm_all(P, table) if code == 0 else []
    check("copias: que_supone comes from the policy (Catalan and Spanish answers read)",
          code == 0 and any("whole submission" in r["que_supone"] for r in rows)
          and any("half the grade" in r["que_supone"] for r in rows))
    code, out = run("revision_ta.py", "aplicar-copias", ".", "correccion/revision/copias.csv", cwd=P)
    cop = read(os.path.join(P, "correccion", "copias.csv"))
    check("whole submission: one copias.csv row per block", code == 0 and "S101 G1,1,COPIA" in cop
          and "S101 G1,2,COPIA" in cop)
    check("half the grade: a mitad.csv row", "S101 G2" in read(os.path.join(P, "correccion", "mitad.csv")))
    check("a note only: an aviso_ia.csv row", "S101 G3" in read(os.path.join(P, "correccion", "aviso_ia.csv")))
    check("the cost is printed, the block's points before -> 0",
          "every block -> 0 (1 1 -> 0, 2 1 -> 0)" in out and "half of the grade" in out)
    check("all proposals confirmed: the warning to look at a few copies", "WARNING: 3 of 3" in out)
    check("confirmations recorded", "entrega" in read(os.path.join(P, "correccion", "copias_confirmadas.csv")))
    code, out = fg_run(P)
    notas = {r["grupo"]: r for r in csv.DictReader(io.StringIO(read(os.path.join(P, "correccion", "notas.csv"))))}
    check("finish_grading applies them", code == 0 and float(notas["S101 G1"]["nota_final"]) == 0
          and notas["S101 G2"]["mitad"] == "1" and notas["S101 G3"]["aviso_ia"] == "1")
    code, out = run("comprobar_final.py", ".", cwd=P)
    check("comprobar_final check 9: each confirmation applied", "OK     9 copying and AI: 3 confirmation(s)" in out)
    write(os.path.join(P, "correccion", "mitad.csv"), "grupo,mensaje\n")
    code, out = run("comprobar_final.py", ".", cwd=P)
    check("comprobar_final check 9: a confirmation not applied is a FAIL",
          "FAIL   9 copying and AI" in out and "S101 G2" in out)
    rows = list(csv.DictReader(io.StringIO(read(table)), delimiter=";"))
    for r in rows:
        r["confirmar"] = "no" if r["grupo"] == "S101 G2" else "ok"
    with open(table, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter=";")
        w.writeheader()
        w.writerows(rows)
    write(os.path.join(P, "correccion", "mitad.csv"), "grupo,mensaje\nS101 G2,Aviso inventado.\nS101 G3,A mano.\n")
    code, out = run("revision_ta.py", "aplicar-copias", ".", "correccion/revision/copias.csv", cwd=P)
    half = read(os.path.join(P, "correccion", "mitad.csv"))
    if code:
        print(out)
    check("a reversal takes out the mitad.csv row it wrote, and keeps one written by hand",
          code == 0 and "S101 G2" not in half and "S101 G3" in half)


# ------------------------------------------------------------------ revision_ta.py aplicar: changes and calls
def test_changes():
    P = grading_task("cambios")
    for c in ("G01", "G02"):
        d = json.load(open(os.path.join(P, "correccion", c + ".json"), encoding="utf-8"))
        d["checks"][0]["revisar"] = c == "G01"
        d["checks"][0]["motivo_revisar"] = "two readings" if c == "G01" else ""
        write(os.path.join(P, "correccion", c + ".json"), json.dumps(d))
    write(os.path.join(P, "tabla.csv"), "grupo;check;decision;fallo;comentario\nS101 G1;1a;1;;Bien visto.\n"
                                        "S101 G2;1a;ok;;\n")
    code, out = run("revision_ta.py", "aplicar", ".", "tabla.csv", cwd=P)
    dec = read(os.path.join(P, "correccion", "decisiones.md"))
    check("aplicar prints each changed score: code (group) check: old -> new", code == 0 and "G01 (S101 G1) 1a: 0,5 -> 1" in out)
    check("an ok on a check nobody flagged is not a call in decisiones.md", "| S101 G1 |" in dec and "S101 G2" not in dec)
    check("... but the log keeps it", "S101 G2" in read(os.path.join(P, "correccion", "revision_ta_log.csv")))
    write(os.path.join(P, "tabla.csv"), "grupo;check;decision\nS101 G1;1a;ok\nS101 G2;1a;ok\nS101 G1;1a;ok\n")
    code, out = run("revision_ta.py", "aplicar", ".", "tabla.csv", "--dry-run", cwd=P)
    check("a row twice is a problem, nothing written", code == 1 and "twice" in out)


# ------------------------------------------------------------------ vostè
def test_voste(tmp):
    p = os.path.join(tmp, "rub_voste.json")
    for form in ("vostè", "vosté", "voste"):
        write(p, json.dumps({"comentarios": {"idioma": "ca", "tratamiento": form},
                             "bloques": [{"id": "1", "checks": [{"id": "1a", "max": 1, "valores": [0, 1]}]}]}))
        errs, _ = fg.Rubric(p).problems()
        check("ca with tratamiento %s: valid" % form, not errs)


# ------------------------------------------------------------------ letter groups at step 0, and the import
ROSTER_LETTERS = ("Nombre,Apellido(s),Número de ID,Dirección de correo,Grupos\n"
                  "Arnau,Quiroga Velasco,u900001,a@example.org,\"90001-Seminario 101, 101A\"\n"
                  "Berta,Llobet Ferrán,u900002,b@example.org,\"90001-Seminario 101, 101A\"\n"
                  "Ciro,Montiel Rubio,u900003,c@example.org,\"90001-Seminario 101, 101B\"\n"
                  "Dalia,Sotomayor Ibarra,u900004,d@example.org,\"90001-Seminario 101, 101B\"\n")


def test_letters_and_import():
    P = os.path.join(WS, "tareas", "letras")
    roster = os.path.join(P, PRIVATE, ROSTER)
    write(roster, ROSTER_LETTERS, encoding="cp1252")
    src = os.path.join(WS, "descarga")
    pdf(os.path.join(src, "101A_104512_assignsubmission_file", "entrega.pdf"),
        "Arnau Quiroga Velasco y Berta Llobet Ferrán, respuesta del ejercicio uno")
    img = os.path.join(src, "101B_104513_assignsubmission_file", "foto1.png")
    os.makedirs(os.path.dirname(img))
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 60), False)
    pix.set_rect(pix.irect, (200, 200, 200))
    pix.save(img)
    pix.save(img.replace("foto1", "foto2"))
    write(os.path.join(src, "101C_104514_assignsubmission_file", "respuesta.pages"), "x")
    write(os.path.join(src, "101C_104514_assignsubmission_onlinetext", "onlinetext.html"), "<p>x</p>")
    os.makedirs(os.path.join(P, "entregas"))
    code, out = run("anonymize_submissions.py", ".", "--from", src, "--sin-anonimizar", cwd=P)
    check("letter groups in the class list: the import stops, pointing to hoja_grupos.py",
          code == 1 and "hoja_grupos.py" in out and "101A" in out and "Arnau" not in out)
    code, out = run("hoja_grupos.py", ".", cwd=P)
    check("hoja_grupos at step 0, no worksheet yet: shows the mapping for the class list only",
          code == 0 and "101A" in out and "S101 G1" in out and "not there yet" in out and "Arnau" not in out)
    code, out = run("hoja_grupos.py", ".", "--write", cwd=P)
    rows = tablas.read_rows(roster)
    check("--write converts the class list (cp1252 kept) and records the mapping",
          code == 0 and rows[2]["Grupos"] == "S101 G2" and rows[0]["Grupos_original"].endswith("101A")
          and os.path.exists(os.path.join(P, PRIVATE, "mapa_grupos.csv")))
    code, out = run("anonymize_submissions.py", ".", "--from", src, "--sin-anonimizar", cwd=P)
    check("then the import runs", code == 0)
    if code:
        print(out)
    check("images of one group folder made into one PDF", "made into a PDF from images: 1  S101 G2 (2 images)" in out)
    check("other types reported by group and count, never dropped",
          "NOT brought in" in out and "S101 G3: .pages 1, online text 1" in out)
    check("a group with nothing usable is NOT IMPORTED", "NOT IMPORTED, nothing usable from these groups: S101 G3" in out)
    lost = tablas.read_rows(os.path.join(P, "anonimizadas", "no_importados.csv"))
    check("anonimizadas/no_importados.csv: labels and counts", [r["grupo"] for r in lost] == ["S101 G3"]
          and lost[0]["archivos"] == "2")
    ids = read(os.path.join(P, PRIVATE, "grupos_moodle.txt"))
    check("Moodle group ids from the folder names, letter labels converted",
          "S101 G1,104512" in ids and "S101 G2,104513" in ids and "S101 G3,104514" in ids)
    code_of = {g: c for c, g in tablas.read_groups(P).items()}
    with fitz.open(os.path.join(P, "anonimizadas", code_of.get("S101 G2", "G00") + ".pdf")) as d:
        pages = d.page_count
    check("the PDF made from images has one page per image", pages == 2)
    write(os.path.join(P, "anonimizadas", "sin_entrega.csv"), "grupo,motivo\nS101 G3,invented\n")
    code, out = run("comprobar_final.py", ".", cwd=P)
    check("comprobar_final: a NOT IMPORTED group is a CHECK even in sin_entrega.csv",
          "NOT IMPORTED" in out and "S101 G3" in out)


# ------------------------------------------------------------------ teams with other names, seminar from the class list
SHEET_HEAD = ["Identificador", "Nombre completo", "Número de ID", "Estado", "Grupo", "Calificación",
              "Calificación máxima", "La calificación puede ser cambiada", "Última modificación (entrega)",
              "Última modificación (calificación)"]
# Teams named without their seminar: G2 keeps its number; Grupo A and Grupo B hold none, so they are
# numbered after the numbers already taken in their seminar.
TEAMS = [("Arnau", "Quiroga Velasco", "101", "Grupo A"), ("Berta", "Llobet Ferrán", "101", "Grupo A"),
         ("Ciro", "Montiel Rubio", "101", "G2"), ("Dalia", "Sotomayor Ibarra", "101", "G2"),
         ("Elena", "Prats Ruiz", "102", "Grupo B"), ("Fede", "Vidal Soler", "102", "Grupo B"),
         ("Gala", "Ortiz Mena", "102", None)]
NO_TEAM = "Not a member of any group, so unable to make submissions."
TEAM_IDS = (("Grupo A", 104601), ("G2", 104602), ("Grupo B", 104603))
LABEL_OF = {"Grupo A": "S101 G3", "G2": "S101 G2", "Grupo B": "S102 G1"}
TEAM_LABELS = {"S101 G3": "104601", "S101 G2": "104602", "S102 G1": "104603"}


def moodle_csv(rows):
    """Rows as Moodle writes them: a field with a comma, a quote or a space between double quotes."""
    q = lambda f: '"%s"' % f.replace('"', '""') if any(c in f for c in ',"\r\n ') else f
    return "".join(",".join(q(f) for f in r) + "\n" for r in rows)


def class_list(teams):
    return moodle_csv([["Nombre", "Apellido(s)", "Número de ID", "Grupos"]] +
                      [[n, s, "u90%04d" % i, "90001-Seminari %s" % sem + (", " + t if t else "")]
                       for i, (n, s, sem, t) in enumerate(teams, 1)])


def grading_sheet(teams):
    return moodle_csv([SHEET_HEAD] + [["Participante %d" % (1000 + i), "%s %s" % (n, s), "u90%04d" % i,
                                       "Enviado para calificar" if t else "Sin entrega", t or NO_TEAM, "",
                                       "10,00", "Sí", "", ""] for i, (n, s, sem, t) in enumerate(teams, 1)])


def test_named_teams():
    import moodle
    import zipfile
    # a course like the one this was built for: S203 G7 next to the seminar group needs nothing
    Q = os.path.join(WS, "tareas", "como_s101")
    ours = [("Arnau", "Quiroga Velasco", "203", "S203 G7"), ("Berta", "Llobet Ferrán", "203", "S203 G7")]
    write(os.path.join(Q, PRIVATE, ROSTER), class_list(ours))
    write(os.path.join(Q, PRIVATE, "hoja_calificaciones.csv"), grading_sheet(ours))
    code, out = run("hoja_grupos.py", ".", cwd=Q)
    check("teams already written like S203 G7: no team needs a new label", code == 0 and "no team needs" in out)

    P = os.path.join(WS, "tareas", "equipos")
    est = os.path.join(P, PRIVATE)
    roster, hoja = os.path.join(est, ROSTER), os.path.join(est, "hoja_calificaciones.csv")
    sheet = grading_sheet(TEAMS)
    write(roster, class_list(TEAMS))
    code, out = run("hoja_grupos.py", ".", cwd=P)
    check("other team names, no worksheet yet: asks for the worksheet",
          code == 0 and "hoja_calificaciones.csv" in out and "no student's groups say" in out and "Arnau" not in out)
    os.makedirs(os.path.join(P, "entregas"))
    src = os.path.join(WS, "descarga_equipos")
    for team, gid in TEAM_IDS:
        pdf(os.path.join(src, "%s_%d_assignsubmission_file" % (team, gid), "entrega.pdf"), "respuesta del ejercicio uno")
    code, out = run("anonymize_submissions.py", ".", "--from", src, "--sin-anonimizar", cwd=P)
    check("the import stops until the teams are converted, pointing to hoja_grupos.py and the worksheet",
          code == 1 and "hoja_grupos.py" in out and "hoja_calificaciones.csv" in out and "Arnau" not in out)

    write(hoja, sheet)
    code, out = run("hoja_grupos.py", ".", cwd=P)
    check("with the worksheet: each team gets its members' seminar and a number (dry run)",
          code == 0 and "S101 G2" in out and "S101 G3" in out and "S102 G1" in out and NO_TEAM in out
          and "Arnau" not in out and "u900001" not in out)
    code, out = run("hoja_grupos.py", ".", "--write", cwd=P)
    rows = tablas.read_rows(roster)
    check("--write: the class list gets the labels; a student with no team keeps their groups",
          code == 0 and {r["Nombre"]: r["Grupos"] for r in rows} ==
          {"Arnau": "S101 G3", "Berta": "S101 G3", "Ciro": "S101 G2", "Dalia": "S101 G2",
           "Elena": "S102 G1", "Fede": "S102 G1", "Gala": "90001-Seminari 102"}
          and rows[0]["Grupos_original"] == "90001-Seminari 101, Grupo A")
    want = grading_sheet([(n, s, sem, LABEL_OF.get(t)) for n, s, sem, t in TEAMS])
    check("--write: the worksheet changes in Grupo only", read(hoja) == want)
    mapped = {r["moodle"]: r["grupo"] for r in tablas.read_rows(os.path.join(est, "mapa_grupos.csv"))}
    check("the mapping is recorded in estudiantes/mapa_grupos.csv", mapped == LABEL_OF)
    write(hoja, sheet)                       # step 8: a fresh worksheet, with Moodle's names again
    code, out = run("hoja_grupos.py", ".", "--write", cwd=P)
    check("step 8: a fresh worksheet is converted with the recorded mapping",
          code == 0 and "already converted" in out and read(hoja) == want)

    code, out = run("anonymize_submissions.py", ".", "--from", src, "--sin-anonimizar", cwd=P)
    check("then the import runs", code == 0)
    if code:
        print(out)
    ids = read(os.path.join(est, "grupos_moodle.txt"))
    check("Moodle group ids from folders named after the teams, under their labels",
          all("%s,%s" % kv in ids for kv in TEAM_LABELS.items()))
    check("each copy gets its team's label", sorted(tablas.read_groups(P).values()) == sorted(TEAM_LABELS))
    mapa = tablas.group_map(P)
    txt = os.path.join(P, "ids_moodle.txt")
    write(txt, '<option value="104601">Grupo A</option>\n104602,G2\nGrupo B;104603\n')
    check("moodle.py reads group ids written with Moodle's names",
          moodle.group_ids(txt, {}, mapa) == {g: {i} for g, i in TEAM_LABELS.items()})
    zpath = os.path.join(WS, "descarga_equipos.zip")
    with zipfile.ZipFile(zpath, "w") as zf:
        for team, gid in TEAM_IDS:
            zf.writestr("%s_%d_assignsubmission_file/entrega.pdf" % (team, gid), "x")
    check("... and from the folder names of Moodle's ZIP", moodle.moodle_ids(zpath, mapa) == TEAM_LABELS)

    bad = os.path.join(P, "mapa_mal.csv")
    write(bad, "moodle,grupo\nGrupo A,S101 G2\nG2,S101 G2\n")
    write(hoja, sheet)
    code, out = run("hoja_grupos.py", ".", "--mapa", bad, "--write", cwd=P)
    check("two teams with one label: PROBLEM, exit 1, nothing written",
          code == 1 and "PROBLEM" in out and read(hoja) == sheet)


def main():
    tmp = tempfile.mkdtemp(prefix="test_tablas_")
    try:
        make_workspace(tmp)
        test_tablas(tmp)
        test_guard_and_options()
        test_finish_grading()
        test_pilot()
        test_copy_costs()
        test_changes()
        test_voste(tmp)
        test_letters_and_import()
        test_named_teams()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("ALL OK" if not failures else "%d FAILURE(S)" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
