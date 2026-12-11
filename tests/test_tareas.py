"""
The single workspace: task folders (tools/nueva_tarea.py), the comments' languages
(finish_grading.py), the review without --ta when one person grades (revision_ta.py), and the
session logs looked up in the workspace root too (comprobar_omisiones.py).

    python -I tests/test_tareas.py

Builds a copy of the workspace (tools/, plantillas/, GRADING_GUIDE.md, curso.json) in a temporary
folder, with tiny invented tasks: no real data, nothing outside it is touched (the session logs are
looked up under a temporary HOME). Exits with 1 if any check fails.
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
import finish_grading as fg

failures = []
WS = TOOLS = HOME = None


def check(what, cond):
    print("%-4s %s" % ("ok" if cond else "FAIL", what))
    if not cond:
        failures.append(what)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def read(path):
    with open(path, encoding="utf-8-sig") as fh:
        return fh.read()


def run(tool, *args, cwd=None):
    """A tool of the workspace copy, with python -I, from cwd (default: the workspace)."""
    r = subprocess.run([sys.executable, "-I", os.path.join(TOOLS, tool)] + list(args), cwd=cwd or WS,
                       capture_output=True, text=True, env=dict(os.environ, HOME=HOME, PYTHONIOENCODING="utf-8"))
    return r.returncode, r.stdout + r.stderr


def make_workspace(tmp):
    global WS, TOOLS, HOME
    WS = os.path.join(tmp, "espacio de trabajo")           # a space in the path, as users have
    ign = shutil.ignore_patterns("__pycache__", "*.pyc")
    for d in ("tools", "plantillas"):
        shutil.copytree(os.path.join(REPO, d), os.path.join(WS, d), ignore=ign)
    for f in ("GRADING_GUIDE.md", "curso.json"):
        shutil.copy(os.path.join(REPO, f), WS)
    TOOLS = os.path.join(WS, "tools")
    HOME = os.path.join(tmp, "home")
    os.makedirs(HOME)


# ------------------------------------------------------------------ nueva_tarea.py
def test_nueva_tarea():
    code, out = run("nueva_tarea.py", "--lista")
    check("--lista with no task yet", code == 0 and "No tasks yet" in out)
    code, out = run("nueva_tarea.py", "Tarea 1")
    P = os.path.join(WS, "tareas", "Tarea 1")
    check("create: exit 0 and the absolute path printed", code == 0 and ("Task folder: %s" % P) in out)
    check("create: the four folders", all(os.path.isdir(os.path.join(P, d))
                                          for d in ("entregas", "estudiantes", "correccion", "preguntas_core")))
    check("create: politicas.md is the template's",
          read(os.path.join(P, "politicas.md")) == read(os.path.join(WS, "plantillas", "politicas.md")))
    check("create: says which files go where", "enunciado.pdf" in out and "roster.csv" in out and
          'cd "tareas/Tarea 1" && python -I ../../tools/arranque.py .' in out)
    write(os.path.join(P, "politicas.md"), "# mine\n- Deadline: Friday\n")
    code, out = run("nueva_tarea.py", "Tarea 1")
    check("an existing task is refused", code == 1 and "already exists" in out)
    check("... and left as it was", read(os.path.join(P, "politicas.md")) == "# mine\n- Deadline: Friday\n")
    os.rmdir(os.path.join(P, "preguntas_core"))
    code, out = run("nueva_tarea.py", "Tarea 1", "--existe-ok")
    check("--existe-ok adds what is missing, overwrites nothing",
          code == 0 and os.path.isdir(os.path.join(P, "preguntas_core"))
          and read(os.path.join(P, "politicas.md")) == "# mine\n- Deadline: Friday\n")
    code, out = run("nueva_tarea.py", "tarea 1")
    check("a name that differs only in capitals is refused", code == 1 and "capitals" in out)
    for bad in ("../fuera", "a/b", " ", ".oculta", "x" * 61, "punto.final"):
        code, out = run("nueva_tarea.py", bad)
        check("invalid name refused: %r" % bad, code == 1 and "Not a valid task name" in out)
    check("nothing created outside tareas/", sorted(os.listdir(WS)) ==
          [".tarea_activa", "GRADING_GUIDE.md", "curso.json", "plantillas", "tareas", "tools"])
    code, out = run("nueva_tarea.py", "PS_2-b")
    check("letters, digits, '-' and '_' accepted", code == 0)
    code, out = run("nueva_tarea.py", "--lista")
    check("--lista: both tasks with their progress", code == 0 and "2 task(s)" in out and "Tarea 1" in out
          and "PS_2-b" in out and "coded copies 0" in out)
    # the start-up check from inside the task, as the guide says
    code, out = run("arranque.py", ".", cwd=os.path.join(WS, "tareas", "PS_2-b"))
    check("arranque.py from inside a new task: runs, MISSING items listed", code == 0 and "MISSING  enunciado.pdf" in out
          and "the workspace's" in out)


def test_desde():
    tpl = read(os.path.join(WS, "plantillas", "politicas.md"))
    check("the template has the section '## Esta tarea'", "\n## Esta tarea\n" in tpl)
    earlier = os.path.join(WS, "tareas", "Antes")
    os.makedirs(earlier)
    text = ("# Policies\n\nIntro.\n\n## Set-up\n\n- Values confirmed by the instructor (date): 1 February 2026\n"
            "- Language of the comments: català\n- Who grades: only me\n"
            "- Grade scale:\n\n## Copying and use of AI\n\n- The message students read: \"Un missatge.\"\n"
            "  continued on the next line\n\n## Esta tarea\n\n- Deadline: 1 March, 23:59\n"
            "- Anything else decided for this assignment only: no e-mail\n")
    write(os.path.join(earlier, "politicas.md"), text)
    write(os.path.join(earlier, "entregas", "private.pdf"), "not read")
    code, out = run("nueva_tarea.py", "Despues", "--desde", "Antes")
    new = read(os.path.join(WS, "tareas", "Despues", "politicas.md"))
    check("--desde: created", code == 0 and "from tareas/Antes" in out)
    check("--desde: the sections that carry over are copied",
          "- Language of the comments: català" in new and "- Who grades: only me" in new and "Un missatge." in new)
    check("--desde: '## Esta tarea' comes blank from the template",
          "1 March" not in new and "no e-mail" not in new and new.split("\n## Esta tarea\n")[-1].strip() == tpl.split("\n## Esta tarea\n")[-1].strip())
    check("--desde: the date of the confirmation comes blank",
          "\n- Values confirmed by the instructor (date):\n" in new and "1 February" not in new)
    check("--desde: the session is told the decisions are not yet confirmed", "not yet confirmed" in out)
    check("--desde: nothing but politicas.md copied", not os.listdir(os.path.join(WS, "tareas", "Despues", "entregas")))
    code, out = run("nueva_tarea.py", "Otra", "--desde", "No existe")
    check("--desde an unknown task is refused", code == 1 and "No task named" in out
          and not os.path.exists(os.path.join(WS, "tareas", "Otra")))
    old = os.path.join(WS, "tareas", "Vieja")
    write(os.path.join(old, "politicas.md"), "# Old form\n\n## Late work\n\n- Deadline: Monday\n")
    code, out = run("nueva_tarea.py", "Nueva", "--desde", "Vieja")
    new = read(os.path.join(WS, "tareas", "Nueva", "politicas.md"))
    check("--desde an older politicas.md: copied, '## Esta tarea' added blank, with a note",
          code == 0 and "Note:" in out and "- Deadline: Monday" in new and "\n## Esta tarea\n" in new)
    check("--desde an older politicas.md: the confirmation item added blank under its first section",
          "## Late work\n\n- Values confirmed by the instructor (date):\n- Deadline: Monday" in new)
    code, out = run("nueva_tarea.py", "--decisiones", "Antes")
    check("--decisiones: section headings and items with their answers",
          code == 0 and "## Set-up" in out and "- Language of the comments: català" in out
          and "- Who grades: only me" in out)
    check("--decisiones: a blank item says so", "- Grade scale: (blank)" in out)
    check("--decisiones: an answer on two lines joined", "\"Un missatge.\" continued on the next line" in out)
    check("--decisiones: '## Esta tarea' left out", "Deadline" not in out and "no e-mail" not in out)
    code, out = run("nueva_tarea.py", "--decisiones", "Nadie")
    check("--decisiones of an unknown task is refused", code == 1 and "No task named" in out)


# ------------------------------------------------------------------ languages of the comments
def rubric(tmp, lang, form, title="Tarea 3"):
    path = os.path.join(tmp, "rub_%s_%s.json" % (lang, form))
    r = {"tarea": title, "comentarios": {"idioma": lang, "tratamiento": form},
         "bloques": [{"id": "1", "nombre": "Exercici 1", "peso": 1, "checks": [
             {"id": "1a", "max": 1, "valores": [0, 1], "fallos": {"OK": {"texto": "Bé."},
                                                                 "MAL": {"puntos": 0, "texto": "Revisin el càlcul."}}}]},
                     {"id": "2", "nombre": "Exercici 2", "peso": 2, "checks": [
                         {"id": "2a", "max": 1, "valores": [0, 1], "fallos": {"OK": {"texto": "Bé."},
                                                                             "MAL": {"puntos": 0, "texto": "No."}}}]}]}
    if form is None:
        del r["comentarios"]["tratamiento"]
    write(path, json.dumps(r, ensure_ascii=False))
    return fg.Rubric(path)


def test_languages(tmp):
    r = rubric(tmp, "ca", "vostès")
    errs, _ = r.problems()
    check("ca with vostès: a valid rubric", not errs)
    d = {"checks": [{"id": "1a", "puntos": 1, "revisar": False}, {"id": "2a", "puntos": 0, "revisar": False}], "comentario_general": "Bona feina."}
    note = r.summary_note(d, "S101 G1")
    lines = note.splitlines()
    check("ca: page-1 note title", lines[0] == "Correcció de la Tarea 3 · S101 G1")
    check("ca: a weighted block 'compta'", "Exercici 2: 0 / 1 (compta 0 / 2)" in note)
    check("ca: 'Nota: 1 / 3'", "Nota: 1 / 3" in note)
    half = r.summary_note(d, "S101 G1", half="Missatge.")
    check("ca: half grade in Catalan", "Nota obtinguda a la correcció: 1 / 3" in half
          and "Nota: 0,5 / 3 (la meitat de la nota obtinguda)" in half)
    check("ca: notes' author and OK text", r.text["author"] == "Correcció" and fg.OK_TEXT["ca"] == "Correcte.")
    check("ca: '0 punts' for a confirmed copy", r.text["zero"] % ("Exercici 1", "M.") == "Exercici 1: 0 punts. M.")
    bad = r.comment_problems("La IA i la intel·ligència artificial, el solucionari, ChatGPT i Claude.")
    check("ca: every always-forbidden word caught", len([b for b in bad if b.startswith("forbidden")]) == 5)
    vos = r.comment_problems("Vosaltres teniu el vostre resultat; calculeu-ho i expliqueu per què heu fallat.")
    check("ca vostès: vosaltres forms caught", sum(b.startswith("vosaltres form") for b in vos) >= 5)
    fine = r.comment_problems("El preu és 3,5 euros; vostè ho veu: deu unitats, el seu museu europeu. Calculin-ho.")
    check("ca vostès: no false alarm (preu, deu, seu, museu, europeu, calculin)", fine == [])
    check("ca: decimal point caught", any("decimal point" in b for b in r.comment_problems("El preu és 3.5.")))
    r2 = rubric(tmp, "ca", "vosaltres")
    check("ca with vosaltres: vosaltres forms allowed", r2.comment_problems("Teniu raó, calculeu-ho.") == [])
    for lang, form in (("ca", "ustedes"), ("es", "vostes"), ("en", "usted")):
        errs, _ = rubric(tmp, lang, form).problems()
        check("%s with tratamiento %s: an error" % (lang, form), any("tratamiento" in e for e in errs))
    for lang, form in (("es", "tú"), ("es", "ustedes"), ("ca", "vosté"), ("ca", "tu"), ("en", None), ("en", "you")):
        errs, _ = rubric(tmp, lang, form).problems()
        check("%s with tratamiento %s: valid" % (lang, form), not errs)
    errs, _ = rubric(tmp, "fr", None).problems()
    check("idioma fr: an error naming es, ca, en", any("idioma" in e and "'ca'" in e for e in errs))
    en = rubric(tmp, "en", None)
    note = en.summary_note(d, "")
    check("en: page-1 note in English", note.startswith("Feedback on Tarea 3") and "Grade: 1 / 3" in note
          and "(counts 0 / 2)" in note)
    check("en: no decimal-comma check", en.comment_problems("It is 3.5.") == [])
    es = rubric(tmp, "es", "ustedes")
    note = es.summary_note(d, "S1 G1", half="M.")
    check("es: the Spanish note unchanged", note.startswith("Corrección de la Tarea 3") and
          "Nota: 0,5 / 3 (la mitad de la nota obtenida)" in note and "(cuenta 0 / 2)" in note)
    check("es ustedes: vosotros forms still caught", es.comment_problems("Habéis calculado") != [])


# ------------------------------------------------------------------ review without --ta
def tiny_task(name):
    P = os.path.join(WS, "tareas", name)
    rub = {"tarea": "Tarea", "comentarios": {"idioma": "es", "tratamiento": "ustedes"},
           "bloques": [{"id": "1", "nombre": "Ejercicio 1", "checks": [
               {"id": "1a", "max": 1, "valores": [0, 0.5, 1],
                "fallos": {"OK": {"texto": "Correcto."}, "MEDIO": {"puntos": 0.5, "texto": "Falta un paso."},
                           "MAL": {"puntos": 0, "texto": "Revisen el cálculo."}}},
               {"id": "1b", "max": 1, "valores": [0, 1]}]}]}
    write(os.path.join(P, "rubrica.json"), json.dumps(rub, ensure_ascii=False))
    write(os.path.join(P, "anonimizadas", "grupos.csv"), "codigo,grupo\nG01,S101 G1\nG02,S102 G1\n")
    write(os.path.join(P, "politicas.md"),
          '- The message students read when a copy is flagged for AI: "Mensaje de aviso inventado."\n'
          "- Partial copying in one exercise (`COPIA`), what it costs (that exercise; the whole submission; "
          "half the grade): that exercise\n"
          "- Obvious copy-paste from AI (`COPIA_IA`), what it costs (that exercise; the whole submission; "
          "a note only): la meitat de la nota\n"
          "- AI suspicion that is not an obvious copy-paste (`AVISO_IA`), what it costs (a note only, or more): "
          "a note only\n")
    for code in ("G01", "G02"):
        g = {"codigo": code, "posible_copia": False, "motivo_copia": "", "comentario_general": "Bien.",
             "checks": [{"id": "1a", "puntos": 0.5, "fallo": "MEDIO", "pagina": 1, "evidencia": "tres palabras aquí",
                         "revisar": True, "motivo_revisar": "two readings", "tipo_duda": "LECTURA"},
                        {"id": "1b", "puntos": 1, "comentario": "Bien hecho.", "pagina": 1,
                         "evidencia": "tres palabras aquí", "revisar": True, "motivo_revisar": "graph unclear",
                         "tipo_duda": "GRAFICO"}]}
        write(os.path.join(P, "correccion", code + ".json"), json.dumps(g, ensure_ascii=False))
    write(os.path.join(P, "correccion", "propuestas_copia.csv"),
          "grupo,tipo,bloque,evidencia\nS102 G1,AVISO_IA,,invented evidence\n")
    return P


def fill(path, column, value):
    raw = read(path)
    rows = list(csv.DictReader(io.StringIO(raw), delimiter=";"))
    for r in rows:
        r[column] = value
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter=";")
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def test_review_alone():
    P = tiny_task("sola")
    rt = lambda *a: run("revision_ta.py", *a, cwd=P)
    code, out = rt("casos", ".", "--ta", "Ana")
    check("alone: --ta without tas.csv refused with a clear message", code == 1 and "without --ta" in out)
    code, out = rt("casos", ".")
    check("alone: casos without --ta", code == 0 and "4 open flag(s) in 2 case(s)" in out
          and "aplicar-casos . correccion/revision/casos.csv\n" in out + "\n" and "--ta" not in out)
    casos = os.path.join(P, "correccion", "revision", "casos.csv")
    rows = list(csv.DictReader(io.StringIO(read(casos)), delimiter=";"))
    for r in rows:
        r["decision"] = "ok" if r["check"] == "1a" else "copia"
    with open(casos, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter=";")
        w.writeheader()
        w.writerows(rows)
    code, out = rt("aplicar-casos", ".", "correccion/revision/casos.csv")
    g1 = json.load(open(os.path.join(P, "correccion", "G01.json"), encoding="utf-8"))
    check("alone: aplicar-casos without --ta", code == 0 and not g1["checks"][0]["revisar"]
          and g1["checks"][1]["revisar"] and os.path.exists(os.path.join(P, "correccion", "revision", "por_copia.csv")))
    code, out = rt("exportar", ".")
    todos = os.path.join(P, "correccion", "revision", "todos.csv")
    check("alone: exportar without --ta writes todos.csv with both groups",
          code == 0 and os.path.exists(todos) and "2 row(s) in 2 group(s)" in out and "--ta" not in out)
    fill(todos, "decision", "0")
    fill(todos, "comentario", "Falta la curva.")
    code, out = rt("aplicar", ".", "correccion/revision/todos.csv")
    g2 = json.load(open(os.path.join(P, "correccion", "G02.json"), encoding="utf-8"))
    check("alone: aplicar without --ta", code == 0 and g2["checks"][1]["puntos"] == 0
          and g2["checks"][1]["comentario"] == "Falta la curva." and not g2["checks"][1]["revisar"])
    log = read(os.path.join(P, "correccion", "revision_ta_log.csv"))
    check("alone: the log keeps a trace, with no TA name", "S102 G1" in log and ",,S102 G1," in log)
    code, out = rt("copias", ".")
    cop = os.path.join(P, "correccion", "revision", "copias.csv")
    check("alone: copias without --ta, the AI message from politicas.md",
          code == 0 and os.path.exists(cop) and "Mensaje de aviso inventado." in read(cop))
    fill(cop, "confirmar", "ok")
    code, out = rt("aplicar-copias", ".", "correccion/revision/copias.csv")
    check("alone: aplicar-copias without --ta", code == 0 and "S102 G1" in read(os.path.join(P, "correccion", "aviso_ia.csv")))
    code, out = rt("estado", ".")
    check("alone: estado without tas.csv", code == 0 and "open flags: 0" in out)


def test_review_tas():
    P = tiny_task("con ayudantes")
    write(os.path.join(P, "correccion", "tas.csv"), "ta,seminarios\nAna,S101\nTeo,S102\n")
    rt = lambda *a: run("revision_ta.py", *a, cwd=P)
    code, out = rt("casos", ".", "--ta", "Ana")
    check("TAs: casos --ta Ana takes only S101", code == 0 and "2 open flag(s)" in out and '--ta "Ana"' in out)
    code, out = rt("exportar", ".", "--ta", "Teo")
    teo = os.path.join(P, "correccion", "revision", "teo.csv")
    check("TAs: exportar --ta Teo, only S102", code == 0 and os.path.exists(teo)
          and "S101" not in read(teo) and "S102 G1" in read(teo))
    fill(teo, "decision", "ok")
    code, out = rt("aplicar", ".", "correccion/revision/teo.csv", "--ta", "Teo")
    check("TAs: aplicar --ta Teo", code == 0 and ",Teo,S102 G1," in read(os.path.join(P, "correccion", "revision_ta_log.csv")))
    code, out = rt("copias", ".", "--ta", "Teo")
    check("TAs: copias --ta Teo", code == 0 and os.path.exists(os.path.join(P, "correccion", "revision", "copias_teo.csv")))
    code, out = rt("casos", ".", "--ta", "Nadie")
    check("TAs: an unknown TA refused, names listed", code == 1 and "Ana" in out and "Teo" in out)
    code, out = rt("estado", ".")
    check("TAs: estado per TA", code == 0 and "Ana (S101)" in out and "Teo (S102)" in out)


# ------------------------------------------------------------------ session logs at the workspace root
def test_logs():
    P = os.path.join(WS, "tareas", "logs")
    write(os.path.join(P, "rubrica.json"), json.dumps({"bloques": [{"id": "1", "checks": [
        {"id": "1a", "max": 1, "valores": [0, 1]}]}]}))
    for f in ("criterios.md", "preguntas_core.md"):
        write(os.path.join(P, f), "x\n")
    page = os.path.join(P, "lectura", "G01", "p1.png")
    write(os.path.join(P, "lectura", "G01", "leer.txt"), "REQUIRED\n%s\n" % page)
    write(os.path.join(P, "lectura", "G01", "paginas.json"), "[1]")
    out = os.path.join(P, "correccion", "pasada1")
    write(os.path.join(out, "G01.json"), json.dumps({"codigo": "G01", "checks": [
        {"id": "1a", "puntos": 1, "pagina": 1, "evidencia": "tres palabras aquí", "revisar": False,
         "motivo_revisar": "", "medio": "texto", "fallo": "OK"}]}))
    slug = "".join(c if c.isalnum() and c.isascii() else "-" for c in os.path.realpath(WS))
    sub = os.path.join(HOME, ".claude", "projects", slug, "sesion-1", "subagents")
    msgs = [{"type": "user", "message": {"role": "user", "content": "Your code is G01. <OUT> = %s. (invented)" % out}}]
    for f in [os.path.join(P, x) for x in ("rubrica.json", "criterios.md", "preguntas_core.md")] + [page]:
        msgs.append({"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "x", "name": "Read", "input": {"file_path": f}}]}})
    write(os.path.join(sub, "agent-1.jsonl"), "".join(json.dumps(m) + "\n" for m in msgs))
    code, res = run("comprobar_omisiones.py", ".", "correccion/pasada1", "lectura", "--sin-dec", cwd=P)
    check("comprobar_omisiones.py finds the session started at the workspace root",
          code == 0 and "no grader" not in res and "omissions by kind: none" in res)
    code, res = run("medir_tokens.py", cwd=P)
    check("medir_tokens.py finds it too", code == 0 and "1 subagents in sesion-1" in res)


def main():
    tmp = tempfile.mkdtemp(prefix="test_tareas_")
    try:
        make_workspace(tmp)
        test_nueva_tarea()
        test_desde()
        test_languages(tmp)
        test_review_alone()
        test_review_tas()
        test_logs()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("ALL OK" if not failures else "%d FAILURE(S)" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
