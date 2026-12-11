"""
The newer tools: the audit list (auditoria.py), the blind calibration (calibracion.py), the page
pictures (recortes.py), the cleanup after hand-back (limpieza.py) and the privacy hook (guardia.py).

    python -I tests/test_nuevas.py

Builds a copy of the workspace's tools in a temporary folder with one tiny invented task (six coded
copies written with PyMuPDF, graders' files written by hand, one systematic error planted), and
runs the tools from inside the task folder as the guide does. The session logs are looked up under
a temporary HOME. The hook is fed JSON samples, and every command that SKILL.md, GRADING_GUIDE.md,
ARRANQUE.md, AGENTS.md and the tools' own usage lines give must pass it. No real data; nothing
outside the temporary folder is touched. Exits with 1 if any check fails.
"""
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "tools"))
import fitz  # noqa: E402  PyMuPDF
import auditoria  # noqa: E402

PY = sys.executable
failures = []


def check(what, cond):
    print("%-4s %s" % ("ok" if cond else "FAIL", what))
    if not cond:
        failures.append(what)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def run(cwd, tool, *args, home=None):
    env = dict(os.environ)
    if home:
        env["HOME"] = home
    env.pop("CORRECCION_DEBUG", None)
    p = subprocess.run([PY, "-I", "../../tools/%s" % tool] + list(args), cwd=cwd, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, encoding="utf-8")
    return p.returncode, p.stdout


def table(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter=";"))


def save_table(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter=";")
        w.writeheader()
        w.writerows(rows)


# ------------------------------------------------------------------ an invented task
RUBRIC = {
    "tarea": "Invented test task",
    "seminarios": ["S101", "S102"],
    "comentarios": {"idioma": "es", "tratamiento": "ustedes"},
    "bloques": [
        {"id": "ej1", "nombre": "Ejercicio 1", "peso": 1, "checks": [
            {"id": "1a", "max": 2, "valores": [0, 1, 2], "que": "P* = 30 y Q* = 60",
             "numerico": [{"etiqueta": "P*", "valor": 30, "cerca": "P"}, {"etiqueta": "Q*", "valor": 60, "cerca": "Q"}],
             "fallos": {"OK": {"texto": "Correcto."}, "CALCULO": {"puntos": 1, "texto": "Error de cálculo."},
                        "NADA": {"puntos": 0, "texto": "No se calcula."}}},
            {"id": "1b", "max": 4, "valores": [0, 2, 4], "que": "Explica la elasticidad",
             "fallos": {"OK": {"texto": "Correcto."}, "INTERPRETA": {"puntos": 2, "texto": "Falta interpretar."},
                        "NADA": {"puntos": 0, "texto": "No se responde."}}}]},
        {"id": "ej2", "nombre": "Ejercicio 2", "peso": 1, "checks": [
            {"id": "2a", "max": 4, "valores": [0, 2, 4], "que": "Recaudación 270",
             "numerico": [{"etiqueta": "recaudación", "valor": 270}],
             "fallos": {"OK": {"texto": "Correcto."}, "MITAD": {"puntos": 2, "texto": "A medias."},
                        "NADA": {"puntos": 0, "texto": "No se calcula."}}}]}]}
FILLER = ("Este texto es inventado para la prueba y no corresponde a ningún estudiante real. " * 5)
COPIES = {   # code: (group, page texts, {check: (points, code)})
    "G01": ("S101 G1", ["Ejercicio 1. En el equilibrio P = 30 y la cantidad Q = 60. " + FILLER,
                        "Ejercicio 2. La recaudación es 270. " + FILLER],
            {"1a": (2, "OK"), "1b": (4, "OK"), "2a": (4, "OK")}),
    # the planted error: both numbers are there, the grader gave 0 with confidence
    "G02": ("S101 G2", ["Ejercicio 1. Resolvemos y P = 30, Q = 60. " + FILLER, "Ejercicio 2. Recaudación 270. " + FILLER],
            {"1a": (0, "NADA"), "1b": (4, "OK"), "2a": (4, "OK")}),
    # and the other way: no number at all in the typed text, full marks
    "G03": ("S101 G3", ["Ejercicio 1. Lo calculamos en la hoja adjunta. " + FILLER, "Ejercicio 2. " + FILLER],
            {"1a": (2, "OK"), "1b": (2, "INTERPRETA"), "2a": (2, "MITAD")}),
    "G04": ("S102 G1", ["Ejercicio 1. P = 30 y Q = 60. " + FILLER, "Ejercicio 2. La recaudación es 270. " + FILLER],
            {"1a": (2, "OK"), "1b": (2, "INTERPRETA"), "2a": (2, None)}),
    "G05": ("S102 G2", ["Ejercicio 1. P = 31 y Q = 58. " + FILLER, "Ejercicio 2. La recaudación es 260. " + FILLER],
            {"1a": (1, "CALCULO"), "1b": (2, "INTERPRETA"), "2a": (2, "MITAD")}),
    "G06": ("S102 G3", ["Ejercicio 1. P = 30 y Q = 60. " + FILLER, "Ejercicio 2. La recaudación es 270. " + FILLER],
            {"1a": (2, "OK"), "1b": (4, "OK"), "2a": (4, "OK")}),
}


def make_pdf(path, pages):
    doc = fitz.open()
    for t in pages:
        p = doc.new_page()
        p.insert_textbox(fitz.Rect(50, 50, 550, 800), t, fontsize=11)
    doc.save(path)
    doc.close()


def grader_file(code, flag_1b=False):
    checks = []
    for cid, (pts, fallo) in COPIES[code][2].items():
        c = {"id": cid, "puntos": pts, "pagina": 1 if cid.startswith("1") else 2,
             "evidencia": "Invented evidence for the test.", "revisar": False, "motivo_revisar": "", "medio": "texto"}
        if fallo:
            c["fallo"] = fallo
        if flag_1b and cid == "1b":
            c["revisar"], c["motivo_revisar"], c["tipo_duda"] = True, "Invented doubt.", "LECTURA"
        checks.append(c)
    return {"codigo": code, "checks": checks, "posible_copia": False, "comentario_general": "Invented."}


def build(root):
    ws = os.path.join(root, "ws")
    shutil.copytree(os.path.join(REPO, "tools"), os.path.join(ws, "tools"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(os.path.join(REPO, "plantillas"), os.path.join(ws, "plantillas"))
    for f in ("GRADING_GUIDE.md", "curso.json"):
        shutil.copy(os.path.join(REPO, f), ws)
    task = os.path.join(ws, "tareas", "prueba")
    write(os.path.join(task, "rubrica.json"), json.dumps(RUBRIC, ensure_ascii=False, indent=1))
    write(os.path.join(task, "anonimizadas", "grupos.csv"),
          "codigo,grupo\n" + "".join("%s,%s\n" % (c, v[0]) for c, v in COPIES.items()))
    for c, v in COPIES.items():
        make_pdf(os.path.join(task, "anonimizadas", c + ".pdf"), v[1])
    write(os.path.join(task, "correccion", "piloto.txt"),
          "G01\tS101 G1\tpages 2\tmost typed text\nG03\tS101 G3\tpages 2\tleast typed text\n"
          "G04\tS102 G1\tpages 2\tspread\nG05\tS102 G2\tpages 2\tmost covered by pictures\n")
    return ws, task


def write_first_pass(task):
    for c in COPIES:
        write(os.path.join(task, "correccion", "pasada1", c + ".json"),
              json.dumps(grader_file(c, flag_1b=(c == "G05")), ensure_ascii=False))


# ------------------------------------------------------------------ tests
def test_calibracion(task):
    print("\n-- calibracion.py")
    rc, out = run(task, "calibracion.py", "preparar", ".")
    check("preparar picks most, least typed and pictures: %s" % out.splitlines()[0], rc == 0 and "CALIBRATION: G01 G03 G05" in out)
    plantilla = os.path.join(task, "correccion", "calibracion", "plantilla.csv")
    rows = table(plantilla)
    check("plantilla: one row per copy and check, mi_nota empty", len(rows) == 9 and all(r["mi_nota"] == "" for r in rows))
    rc, out = run(task, "calibracion.py", "preparar", ".")
    check("preparar again refuses to overwrite", rc != 0 and "exists already" in out)
    rc, out = run(task, "calibracion.py", "comparar", ".")
    check("comparar before the pilot is graded stops", rc != 0)
    mine = {("G01", "1a"): "2", ("G01", "1b"): "4", ("G01", "2a"): "4",
            ("G03", "1a"): "0", ("G03", "1b"): "2", ("G03", "2a"): "2",       # G03 1a: 0, the AI gave 2
            ("G05", "1a"): "1", ("G05", "1b"): "4", ("G05", "2a"): "2"}       # G05 1b: 4, the AI gave 2 (flagged)
    for r in rows:
        r["mi_nota"] = mine[(r["codigo"], r["check"])]
    save_table(plantilla, rows)
    now = time.time()
    os.utime(plantilla, (now + 5, now + 5))
    write_first_pass(task)
    for c in COPIES:
        f = os.path.join(task, "correccion", "pasada1", c + ".json")
        os.utime(f, (now + 10, now + 10))
    rc, out = run(task, "calibracion.py", "comparar", ".")
    check("comparar: blind, 9 checks", rc == 0 and "Blind calibration: 3 copies, 9 check(s)" in out)
    check("comparar: exact agreement 77,8%, one unflagged difference",
          "exact agreement 77,8% (7 of 9" in out and "1 difference(s) the grader did not flag" in out)
    check("comparar: G03 1a shown as NOT flagged", re.search(r"G03 1a: instructor 0, AI 2 \(OK\), NOT flagged", out) is not None)
    check("comparar: G05 1b shown as flagged", "G05 1b: instructor 4, AI 2 (INTERPRETA), flagged" in out)
    res = table(os.path.join(task, "correccion", "calibracion", "resultado.csv"))
    check("resultado.csv: 9 rows, blind", len(res) == 9 and all(r["ciego"] == "si" for r in res))
    os.utime(plantilla, (now + 20, now + 20))
    rc, out = run(task, "calibracion.py", "comparar", ".")
    check("a plantilla saved after the graders' files: refused", rc != 0 and "not blind" in out)
    rc, out = run(task, "calibracion.py", "comparar", ".", "--forzar")
    check("--forzar compares and marks it not blind", rc == 0 and "NOT BLIND" in out and
          all(r["ciego"] == "no" for r in table(os.path.join(task, "correccion", "calibracion", "resultado.csv"))))
    rc, out = run(task, "calibracion.py", "preparar", ".", "--forzar")
    check("preparar with graded copies needs --forzar, and records them", rc == 0)
    rc, out = run(task, "calibracion.py", "preparar", ".")
    check("preparar with graded copies and no --forzar refuses", rc != 0 and "already graded" in out)
    rc, out = run(task, "calibracion.py", "comparar", ".", "--bogus")
    check("an unknown option is an error", rc != 0 and "unrecognized" in out)


def test_auditoria(task):
    print("\n-- auditoria.py")
    rc, out = run(task, "prechequeo.py", ".")
    check("prechequeo.py ran on the invented copies", rc == 0)
    rc, out = run(task, "auditoria.py", ".")
    check("auditoria runs on the first pass", rc == 0 and "from correccion/pasada1" in out)
    path = os.path.join(task, "correccion", "revision", "auditoria.csv")
    raw = open(path, "rb").read()
    check("table: UTF-8 with BOM and ';'", raw.startswith(b"\xef\xbb\xbf") and b";" in raw.splitlines()[0])
    rows = table(path)
    check("columns as revision_ta exportar plus archivo", list(rows[0]) == auditoria.COLUMNS)
    by = {(r["codigo"], r["check"]): r for r in rows}
    check("planted error found: G02 1a, numbers there and 0 points",
          ("G02", "1a") in by and "PRECHEQUEO" in by[("G02", "1a")]["motivo"] and by[("G02", "1a")]["pagina"] == "1")
    check("G03 1a: no number typed, full marks", ("G03", "1a") in by and "PRECHEQUEO" in by[("G03", "1a")]["motivo"])
    check("no pre-check row for G05 (wrong numbers, partial marks)",
          not any("PRECHEQUEO" in r["motivo"] for r in rows if r["codigo"] == "G05"))
    examples = [r for r in rows if "EJEMPLO" in r["motivo"]]
    pairs = {(r["check"], r["fallo_ahora"] or r["ahora"]) for r in examples}
    check("one example per check and failure code (8)", len(examples) == 8 and len(pairs) == 8)
    check("a check with no code is grouped by its score", ("2a", "2") in pairs)
    check("example is the first copy with the code", by[("G03", "1b")]["motivo"].count("EJEMPLO") == 1)
    sample = sorted({r["codigo"] for r in rows if "MUESTRA" in r["motivo"]})
    check("random sample: 3 of the 5 unflagged copies, never G05 (flagged): %s" % " ".join(sample),
          len(sample) == 3 and "G05" not in sample)
    check("sampled copies list every check", all(len([r for r in rows if r["codigo"] == c]) == 3 for c in sample))
    rc, out2 = run(task, "auditoria.py", ".")
    check("the same seed gives the same draw", sorted({r["codigo"] for r in table(path) if "MUESTRA" in r["motivo"]}) == sample)
    near = [r for r in rows if "APROBADO" in r["motivo"]]
    check("near the pass mark: G05 only (grade 5; G03 and G04 have 6)", sorted({r["codigo"] for r in near}) == ["G05"])
    rc, out = run(task, "auditoria.py", ".", "--aprobado", "7", "--margen", "0,5", "--semilla", "3",
                  "--salida", "correccion/revision/aud2.csv")
    check("options: --aprobado 7 takes no copy near it", rc == 0 and "pass mark 7: 0 copies" in out)
    check("sample sizes: 3, 3, 5, 20", [auditoria.sample_size(n) for n in (6, 60, 100, 1000)] == [3, 3, 5, 20])
    # revision_ta.py applies it
    for r in rows:
        r["decision"] = "ok"
    by[("G02", "1a")]["decision"] = "2"
    save_table(path, rows)
    rc, out = run(task, "revision_ta.py", "aplicar", ".", "correccion/revision/auditoria.csv", "--dry-run")
    check("revision_ta.py aplicar accepts the filled table: %s" % (out.strip().splitlines() or ["?"])[0],
          rc == 0 and "0 with a problem" in out)
    rc, out = run(task, "auditoria.py", ".", "--aprobado", "x")
    check("a bad number is an error", rc != 0)


def test_recortes(task):
    print("\n-- recortes.py")
    rc, out = run(task, "recortes.py", ".", "G02", "--pagina", "1")
    png = os.path.join(task, "correccion", "recortes", "G02_p1.png")
    check("one page: %s" % out.strip(), rc == 0 and out.strip() == "correccion/recortes/G02_p1.png"
          and open(png, "rb").read(8) == b"\x89PNG\r\n\x1a\n")
    rc, out = run(task, "recortes.py", ".", "G02", "--pagina", "2", "--zona", "superior")
    with fitz.open(os.path.join(task, "correccion", "recortes", "G02_p2_superior.png")) as im, \
            fitz.open(png) as full:
        check("the top half is half as tall", rc == 0 and abs(im[0].rect.height * 2 - full[0].rect.height) < 3)
    rc, out = run(task, "recortes.py", ".", "G02", "--pagina", "7")
    check("a page that does not exist: a clear stop", rc != 0 and "2 page(s)" in out and "Traceback" not in out)
    rc, out = run(task, "recortes.py", ".", "../x", "--pagina", "1")
    check("not a code: refused", rc != 0 and "not a copy's code" in out)
    rc, out = run(task, "recortes.py", ".", "--desde-tabla", "correccion/revision/auditoria.csv")
    check("from the audit table: one picture per copy and page", rc == 0 and re.search(r"\d+ picture\(s\)", out) is not None)
    write(os.path.join(task, "correccion", "revision", "casos.csv"),
          "﻿caso;check;tipo;decision\nC01;1b;LECTURA;\n")
    write(os.path.join(task, "correccion", "revision", "casos_copias.csv"),
          "﻿caso;codigo;grupo;check\nC01;G05;S102 G2;1b\n")
    rc, out = run(task, "recortes.py", ".", "--desde-tabla", "correccion/revision/casos.csv")
    check("from casos.csv: the page comes from the grader's file", rc == 0 and "G05_p1.png" in out and "C01 1b" in out)


def test_limpieza(ws, task, root):
    print("\n-- limpieza.py")
    home = os.path.join(root, "home")
    slug = lambda p: re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(p))
    wsd = os.path.join(home, ".claude", "projects", slug(ws))
    tkd = os.path.join(home, ".claude", "projects", slug(task))
    a, b, c = ("%d1111111-1111-1111-1111-111111111111" % i for i in (1, 2, 3))
    write(os.path.join(wsd, a + ".jsonl"), json.dumps({"type": "user", "message": {
        "content": 'cd "tareas/prueba" && python -I ../../tools/arranque.py .'}}) + "\n")
    os.makedirs(os.path.join(wsd, a, "subagents"))
    write(os.path.join(wsd, b + ".jsonl"), json.dumps({"type": "user", "message": {"content": "tareas/otra"}}) + "\n")
    write(os.path.join(wsd, "memory", "MEMORY.md"), "invented")
    write(os.path.join(tkd, c + ".jsonl"), "{}\n")
    write(os.path.join(task, "lectura", "G01", "texto.txt"), "invented")
    write(os.path.join(task, "correccion", "notas.csv"), "codigo,grupo,nota_final\n")
    write(os.path.join(task, "correccion", "decisiones.md"), "# Decisiones\n")
    write(os.path.join(task, "correccion", "similitud.md"), "invented excerpt")
    rc, out = run(task, "limpieza.py", ".", home=home)
    check("dry run: lists, deletes nothing", rc == 0 and "anonimizadas/" in out and "Dry run" in out
          and os.path.isdir(os.path.join(task, "anonimizadas")))
    check("dry run: lists this task's transcripts and their commands",
          a + ".jsonl" in out and c + ".jsonl" in out and b not in out and 'rm -rf "' in out)
    rc, out = run(task, "limpieza.py", ".", "--borrar", home=home)
    check("no upload in final/moodle/: refused", rc != 0 and os.path.isdir(os.path.join(task, "anonimizadas")))
    write(os.path.join(task, "final", "moodle", "calificaciones.csv"), "invented\n")
    rc, out = run(task, "limpieza.py", ".", "--borrar", home=home)
    gone = [os.path.join(task, x) for x in ("anonimizadas", "lectura", os.path.join("correccion", "recortes"),
                                            os.path.join("correccion", "prechequeo"), os.path.join("correccion", "similitud.md"),
                                            os.path.join("correccion", "pasada1", "G01.json"))]
    check("--borrar deletes the derived copies", rc == 0 and not any(os.path.exists(p) for p in gone))
    kept = [os.path.join(task, "correccion", x) for x in ("notas.csv", "decisiones.md", os.path.join("revision", "auditoria.csv"),
                                                          os.path.join("calibracion", "plantilla.csv"))]
    kept.append(os.path.join(task, "final", "moodle", "calificaciones.csv"))
    check("--borrar keeps notas.csv, the rulings, the review tables and final/", all(os.path.exists(p) for p in kept))
    check("--borrar alone leaves the transcripts", os.path.exists(os.path.join(wsd, a + ".jsonl")))
    rc, out = run(task, "limpieza.py", ".", "--borrar-registros", home=home)
    check("--borrar-registros deletes this task's transcripts only",
          rc == 0 and not os.path.exists(os.path.join(wsd, a + ".jsonl")) and not os.path.exists(os.path.join(wsd, a))
          and not os.path.exists(os.path.join(tkd, c + ".jsonl")) and os.path.exists(os.path.join(wsd, b + ".jsonl"))
          and os.path.exists(os.path.join(wsd, "memory", "MEMORY.md")))


# ------------------------------------------------------------------ the hook
def hook(ws, data, cwd=None):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=ws)
    if isinstance(data, dict):
        data = dict(data)
        data.setdefault("cwd", cwd or ws)
        data = json.dumps(data)
    p = subprocess.run([PY, "-I", os.path.join(REPO, "tools", "guardia.py")], input=data, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, encoding="utf-8")
    return p.returncode, p.stderr


def bash(ws, command, cwd=None):
    return hook(ws, {"tool_name": "Bash", "tool_input": {"command": command}}, cwd)[0]


def doc_commands():
    """Every command line in the skill, the guide, ARRANQUE.md, AGENTS.md and the tools' usage
    lines, with the placeholders filled in, as the session runs it (from the workspace)."""
    files = [os.path.join(REPO, ".claude", "skills", "corregir", "SKILL.md")] + [
        os.path.join(REPO, f) for f in ("GRADING_GUIDE.md", "ARRANQUE.md", "AGENTS.md")]
    lines = []
    for f in files:
        if not os.path.exists(f):
            continue
        text = open(f, encoding="utf-8").read()
        lines += re.findall(r"`((?:python|py |cd |open |explorer |xdg-open )[^`]*)`", text)
        fence = False
        for ln in text.splitlines():
            if ln.strip().startswith("```"):
                fence = not fence
            elif fence and re.match(r"\s*(python|py |cd )", ln):
                lines.append(ln.strip())
    for f in sorted(os.listdir(os.path.join(REPO, "tools"))):
        if f.endswith(".py"):
            for ln in open(os.path.join(REPO, "tools", f), encoding="utf-8").read().splitlines():
                m = re.match(r"\s*(python -I \.\./\.\./tools/\S+\.py .*)", ln)
                if m:
                    lines.append(m.group(1))
    fill = {"<name>": "Tarea 1", "<tool>": "arranque", "<folder>": "/Users/ana/Downloads/Tarea 1 descarga",
            "<route>": "--sin-anonimizar", "<earlier task>": "Tarea 0", "<task folder>": "."}
    out = []
    for ln in lines:
        ln = ln.replace("…", "").replace("...", "")
        for k, v in fill.items():
            ln = ln.replace(k, v)
        ln = re.sub(r"<[^<>\s]*>", "x", ln)
        ln = re.sub(r"\[[^\]]*\]", "", ln) if ln.startswith("python -I ../../tools") and "--regla" not in ln else ln
        if "../../tools" in ln and not ln.startswith("cd "):
            ln = 'cd "tareas/Tarea 1" && ' + ln
        out.append(ln.strip())
    return sorted(set(out))


def test_guardia(ws):
    print("\n-- guardia.py")
    with open(os.path.join(ws, ".tarea_activa"), "w", encoding="utf-8") as fh:
        fh.write("Tarea 1\n")   # arranque.py has run for Tarea 1
    os.makedirs(os.path.join(ws, "tareas", "Tarea 1", "correccion"), exist_ok=True)
    task = os.path.join(ws, "tareas", "Tarea 1")
    blocked = [
        "find tareas -name '*.pdf'", 'cd "tareas/Tarea 1" && find .', "du -a tareas", "du -sh tools", "tree tareas",
        "ls -R tareas", "ls -lR", "grep -rl nota tareas/", "grep -R x .", "grep --recursive x .", "egrep -ri x",
        "rg nota", "unzip -l descarga.zip", "zipinfo descarga.zip", "tar -tf x.tar", "tar tzf x.tgz", "tar --list -f x.tar",
        'ls "tareas/Tarea 1"/*', "ls tareas/*/", 'cd "tareas/Tarea 1" && ls *', "ls */*/*", "echo */*/*/*",
        'ls "tareas/Tarea 1/final"', "ls tareas/x/final", "ls tareas/x/Entregas", "cat tareas/x/estudiantes/roster.csv",
        "ls Final", "python3 -c \"import glob; print(glob.glob('tareas/*/*/*'))\"",
        "python3 -c \"import os; print(list(os.walk('.')))\"", "sudo find / -name x", "echo x | xargs find",
        'bash -c "find tareas"', "echo $(find tareas)", 'echo "$(ls -R)"', "echo `tree`", "timeout 5 find .",
        "FOO=1 find .", "ls ./tareas/T*", "cd tareas && ls */*",
    ]
    for c in blocked:
        check("blocks   %s" % c, bash(ws, c) == 2)
    check("blocks   ls * with the session inside a task folder", bash(ws, "ls *", cwd=task) == 2)
    check("blocks   python -c with os.walk inside a task folder",
          bash(ws, "python3 -c \"import os; print(list(os.walk('.')))\"", cwd=task) == 2)
    allowed = [
        "ls", "ls -la tools", "ls tareas", 'ls "tareas/Tarea 1"', "git status", "git diff --stat",
        'cd "tareas/Tarea 1" && python -I ../../tools/revision_ta.py exportar . --regla "4c [GRAFICO]"',
        'cd "tareas/Tarea 1" && python -I ../../tools/comprobar_final.py .',
        'cd "tareas/Tarea 1" && rm -rf lectura lectura2', "tar -czf copia.tgz tools", "ls tools/*.py",
        'python -I -c "import fitz"', "echo 'a * b'", "cat GRADING_GUIDE.md | head -5",
        'cd "tareas/Tarea 1" && python -I ../../tools/recortes.py . G07 --pagina 3 --zona superior',
        'cd "tareas/Tarea 1" && python -I ../../tools/limpieza.py . --borrar',
        'cd "tareas/Tarea 1" && python -I ../../tools/auditoria.py . --semilla 3',
        'cd "tareas/Tarea 1" && python -I ../../tools/calibracion.py preparar . --n 3',
    ]
    for c in allowed:
        check("allows   %s" % c, bash(ws, c) == 0)
    cmds = doc_commands()
    bad = [c for c in cmds if bash(ws, c) != 0]
    check("allows all %d commands of SKILL.md, GRADING_GUIDE.md, ARRANQUE.md, AGENTS.md and the tools' usage%s"
          % (len(cmds), (": blocked " + " || ".join(bad)) if bad else ""), len(cmds) > 40 and not bad)
    glob_cases = [
        ({"pattern": "tareas/**/*.pdf"}, ws, 2), ({"pattern": "**/*.pdf"}, ws, 2), ({"pattern": "*/*/*"}, ws, 2),
        ({"pattern": "*.pdf", "path": "tareas/Tarea 1"}, ws, 2), ({"pattern": "*.pdf"}, task, 2),
        ({"pattern": "**/final/*"}, "/tmp", 2), ({"pattern": "**/*.py", "path": "tools"}, ws, 0),
        ({"pattern": "tools/**/*.py"}, ws, 0), ({"pattern": "*.md"}, ws, 0),
        ({"pattern": "**/*.py", "path": os.path.join(ws, "tools")}, "/", 0),
        ({"pattern": "**/*.md", "path": os.path.dirname(ws)}, ws, 2),
    ]
    for inp, cwd, want in glob_cases:
        check("Glob %s from %s -> %d" % (inp, "task" if cwd == task else os.path.basename(cwd) or "/", want),
              hook(ws, {"tool_name": "Glob", "tool_input": inp}, cwd)[0] == want)
    grep_cases = [
        ({"pattern": "x"}, ws, 2), ({"pattern": "x", "path": "tools"}, ws, 0),
        ({"pattern": "x", "path": "tareas/Tarea 1/correccion"}, ws, 2), ({"pattern": "x", "path": "GRADING_GUIDE.md"}, ws, 0),
        ({"pattern": "entregas|final", "path": "tools"}, ws, 0), ({"pattern": "x", "path": "tools", "glob": "**/final/*"}, ws, 2),
        ({"pattern": "x"}, task, 2), ({"pattern": "x", "path": "."}, ws, 2),
    ]
    for inp, cwd, want in grep_cases:
        check("Grep %s from %s -> %d" % (inp, "task" if cwd == task else "workspace", want),
              hook(ws, {"tool_name": "Grep", "tool_input": inp}, cwd)[0] == want)
    rc, err = hook(ws, {"tool_name": "Bash", "tool_input": {"command": "find tareas"}})
    check("a block says why on stderr", rc == 2 and "find" in err and "guardia.py" in err)
    for raw in ("not json", "", "null", "{}", '{"tool_name": "Bash", "tool_input": "x"}', "[1, 2]"):
        check("malformed or other input %r: not blocked" % raw[:40], hook(ws, raw)[0] == 0)
    check("Read inside tareas/ with no active task: blocked",
          hook(ws, '{"tool_name": "Read", "tool_input": {"file_path": "tareas/x/a.pdf"}}')[0] == 2)


def main():
    root = tempfile.mkdtemp(prefix="test_nuevas_")
    try:
        ws, task = build(root)
        test_calibracion(task)
        test_auditoria(task)
        test_recortes(task)
        test_limpieza(ws, task, root)
        test_guardia(ws)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("\n%d check(s) failed" % len(failures) if failures else "\nall checks passed")
    if failures:
        for f in failures:
            print("  FAIL " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
