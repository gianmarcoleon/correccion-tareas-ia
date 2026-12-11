"""Try the whole procedure on the invented example, end to end, without any AI grader.

    python ejemplo/probar.py [<test workspace>] [--ruta A|B] [--solo] [--segunda-pasada | --solo-preparar]

  <test workspace>  where to build a test workspace (default: /tmp/correccion-ejemplo on a Mac or
                    Linux, %TEMP%\\correccion-ejemplo on Windows). It is deleted and built again on
                    every run, but only if it is empty or was made by this script. The example is
                    its task folder, tareas/ejemplo/.
  --ruta A          anonymized route (names removed; Tesseract is used if installed). Default.
  --ruta B          direct route (copies coded, not redacted).
  --solo            one person grades alone: no correccion/tas.csv, and every revision_ta.py command
                    runs without --ta. Default: two TAs (Ana for S101, Teo for S102), a table each.
  --segunda-pasada  run the second pass (segunda_pasada.py preparar / comprobar, with simulated
                    second-pass files) instead of skipping it (segunda_pasada.py saltar).
  --solo-preparar   stop once the copies are coded and the reading files made (no simulated grades,
                    no rulings): the workspace is then ready to try the real AI graders on it.

The tools run with the interpreter in the PYTHON environment variable, by default the Python
running this script. It needs PyMuPDF.

What it does: it builds a workspace as the user has it (tools/, .claude/, the rule files and
guides, plantillas/, curso.json, copied from the repository), creates the task with
"python -I tools/nueva_tarea.py ejemplo" from the workspace, puts the example's files into
tareas/ejemplo/ where the guide puts them, and runs every step of GRADING_GUIDE.md in order from
inside that task folder ("python -I ../../tools/<tool>.py ."), printing each one. The graders'
work is SIMULATED: instead of starting sonnet_grader, it copies the hand-written files in
ejemplo/respuestas_simuladas/ to correccion/pasada1/, and writes a simulated session log so that
comprobar_omisiones.py can check them. The TA's answers in the review tables are simulated too
("ok" everywhere). It stops at the first step that fails.

Everything in the example is invented: no real student, course or institution.
"""
import csv
import glob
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
MARK = ".carpeta_de_prueba_del_ejemplo"
EXAMPLE_FILES = ["enunciado.pdf", "solucion.pdf", "criterios.md", "preguntas_core.md", "politicas.md",
                 "rubrica.json", "grupos_moodle.txt"]
SIM = os.path.join(HERE, "respuestas_simuladas")
COPY_MESSAGE = ("Varios apartados del ejercicio 1 reproducen literalmente un texto que no es del grupo. "
                "Según las normas de la asignatura, el ejercicio se califica con 0.")

step_no = 0


def python():
    env = os.environ.get("PYTHON")
    if env:
        return env
    return sys.executable


PY = python()


def title(text):
    global step_no
    step_no += 1
    print("\n" + "=" * 100 + "\n== %d. %s\n" % (step_no, text) + "=" * 100, flush=True)


FG_ERRORS = r"ERRORS|MISSING|invalid JSON|NOT GRADED|STOPPED"   # finish_grading.py must report none


def run(P, text, args, isolated=True, ok_codes=(0,), must_not=None):
    """Run one tool from inside the folder P; stop on failure. Inside a task folder (tareas/<name>/)
    a tool named tools/x.py runs as ../../tools/x.py, as the guide says."""
    title(text)
    if args and args[0].startswith("tools/") and os.path.basename(os.path.dirname(P)) == "tareas":
        args = ["../../" + args[0]] + list(args[1:])
    cmd = [PY] + (["-I"] if isolated else []) + args
    shown = " ".join(('"%s"' % a) if " " in a else a for a in cmd[1:])
    print("$ python %s\n" % shown, flush=True)
    t = time.time()
    p = subprocess.run(cmd, cwd=P, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    out = p.stdout.decode("utf-8", "replace")
    print(out.rstrip())
    print("\n[exit %d, %.1f s]" % (p.returncode, time.time() - t), flush=True)
    if p.returncode not in ok_codes or (must_not and re.search(must_not, out)):
        print("\nSTOPPED at step %d (%s)." % (step_no, text))
        sys.exit(1)
    return out


def note(text):
    title("SIMULATED: " + text)


def read_table(path):
    raw = open(path, "rb").read().decode("utf-8-sig")
    head = raw.splitlines()[0] if raw.strip() else ""
    delim = max(";,\t", key=head.count)
    rows = list(csv.DictReader(io.StringIO(raw, newline=""), delimiter=delim))
    return rows, delim, (rows[0].keys() if rows else next(csv.reader(io.StringIO(head), delimiter=delim), []))


def fill_table(P, rel, column, value, only_blank=False):
    """The TA's answer in a review table: `value` in `column` of every row (or of every row where
    it is blank)."""
    path = os.path.join(P, rel)
    if not os.path.exists(path):
        print("%s: not written (nothing to review)" % rel)
        return 0
    rows, delim, cols = read_table(path)
    n = 0
    for r in rows:
        if not (only_blank and (r.get(column) or "").strip()):
            r[column] = value
            n += 1
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(cols), delimiter=delim)
        w.writeheader()
        w.writerows(rows)
    print("%s: %s = \"%s\" in %d row(s)" % (rel, column, value, n))
    return len(rows)


def codes_by_group(P):
    with open(os.path.join(P, "anonimizadas", "grupos.csv"), encoding="utf-8-sig", newline="") as fh:
        return {r["grupo"]: r["codigo"] for r in csv.DictReader(fh)}


def simulated_log(P, session, out_rel, lec_rel, message, rulings=True):
    """A Claude Code session log as the graders would leave it: one subagent per copy, whose first
    message gives <OUT> and which reads every file comprobar_omisiones.py requires."""
    sub = os.path.join(P, "registro_simulado", session, "subagents")
    shutil.rmtree(os.path.dirname(sub), ignore_errors=True)
    os.makedirs(sub)
    lec = os.path.join(P, lec_rel)
    for code in sorted(d for d in os.listdir(lec) if re.fullmatch(r"G\d+", d)):
        listed = [line.strip() for line in open(os.path.join(lec, code, "leer.txt"), encoding="utf-8")
                  if line.strip() and not line.startswith(("REQUIRED", "OPTIONAL"))]
        reads = [os.path.join(P, f) for f in ("rubrica.json", "criterios.md", "preguntas_core.md")]
        if rulings:
            reads.append(os.path.join(P, "correccion", "decisiones.md"))
        pre = os.path.join(P, "correccion", "prechequeo", code + ".json")
        if os.path.exists(pre):
            reads.append(pre)
        reads += listed
        lines = [{"type": "user", "message": {"role": "user", "content": message.format(
            code=code, P=P, OUT=os.path.join(P, out_rel), LEC=lec)}}]
        for f in reads:
            lines.append({"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "sim", "name": "Read", "input": {"file_path": f}}]}})
        with open(os.path.join(sub, "agent-simulado-%s.jsonl" % code), "w", encoding="utf-8") as fh:
            fh.write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines))
    print("simulated session log in registro_simulado/%s/ (%d graders)" % (session, len(os.listdir(sub))))
    return os.path.join("registro_simulado", session)


def place_simulated(P, dest_rel):
    """Copy the hand-written grader files, giving each the code its group got in this run."""
    groups = codes_by_group(P)
    dest = os.path.join(P, dest_rel)
    os.makedirs(dest, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(SIM, "*.simulado.json"))):
        group = os.path.basename(f).split(".")[0].replace("_", " ")
        code = groups.get(group)
        if not code:
            print("no copy for %s in anonimizadas/grupos.csv" % group)
            sys.exit(1)
        d = json.load(open(f, encoding="utf-8"))
        d["codigo"] = code
        with open(os.path.join(dest, code + ".json"), "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=1)
        print("%s (%s) -> %s/%s.json" % (os.path.basename(f), group, dest_rel, code))


def build(W, route, alone):
    """The test workspace W, as the user has it, with the example as its task tareas/ejemplo/.
    Returns the task folder."""
    if os.path.exists(W):
        if os.listdir(W) and not os.path.exists(os.path.join(W, MARK)):
            sys.exit("%s exists and was not made by this script: give another test folder." % W)
        shutil.rmtree(W)
    os.makedirs(W)
    open(os.path.join(W, MARK), "w").close()
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "settings.local.json")
    for d in ("tools", ".claude", "plantillas"):
        shutil.copytree(os.path.join(REPO, d), os.path.join(W, d), ignore=ignore)
    # the workspace's own files: every .md at the top (the rule files and the guides) and curso.json
    for f in sorted(glob.glob(os.path.join(REPO, "*.md"))) + [os.path.join(REPO, "curso.json")]:
        if os.path.isfile(f):
            shutil.copy2(f, W)
    print("test workspace %s (route %s, %s) built from the repository" % (
        W, route, "one person grading alone" if alone else "two TAs"))
    print("Python for the tools: %s" % PY)
    tess = shutil.which("tesseract")
    office = shutil.which("soffice") or shutil.which("libreoffice") or \
        (os.path.exists("/Applications/LibreOffice.app") and "/Applications/LibreOffice.app")
    print("Tesseract: %s; LibreOffice: %s (needed only for .docx submissions; the example has none)"
          % (tess or "not found (route A then cannot read names inside images)", office or "not found"))
    run(W, "Create the task, from the workspace", ["tools/nueva_tarea.py", "ejemplo"])
    run(W, "Creating it again is refused", ["tools/nueva_tarea.py", "ejemplo"], ok_codes=(1,))
    P = os.path.join(W, "tareas", "ejemplo")
    run(P, "Step 0 on the new, empty task: everything still MISSING", ["tools/arranque.py", "."])
    title("The user puts the example's files into tareas/ejemplo/")
    # the example's politicas.md (filled in) replaces the template's copy; its curso.json is the task's own
    for f in EXAMPLE_FILES + ["curso.json"]:
        shutil.copy2(os.path.join(HERE, f), P)
    for sub, names in (("estudiantes", ["roster.csv", "hoja_calificaciones.csv"]),
                       ("correccion", ["tardias.csv"] + ([] if alone else ["tas.csv"]))):
        os.makedirs(os.path.join(P, sub), exist_ok=True)
        for f in names:
            shutil.copy2(os.path.join(HERE, sub, f), os.path.join(P, sub, f))
    print("copied: %s, and the class list, the worksheet and correccion/%s" % (
        ", ".join(EXAMPLE_FILES + ["curso.json"]), "tardias.csv" if alone else "tardias.csv and tas.csv"))
    run(W, "The tasks in the workspace", ["tools/nueva_tarea.py", "--lista"])
    return P


def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        print(__doc__)
        return
    route = "A"
    if "--ruta" in args:
        route = args[args.index("--ruta") + 1].upper()
        if route not in ("A", "B"):
            sys.exit("--ruta A (anonymized) or --ruta B (direct)")
    second = "--segunda-pasada" in args
    only_prepare = "--solo-preparar" in args
    alone = "--solo" in args
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--ruta")]
    W = os.path.abspath(pos[0] if pos else os.path.join("/tmp" if os.name != "nt" else tempfile.gettempdir(),
                                                         "correccion-ejemplo"))
    # The real path (/tmp is /private/tmp on a Mac): comprobar_omisiones.py compares the <OUT> of the
    # graders' messages with the folder's path as Python sees it, without resolving links.
    W = os.path.join(os.path.realpath(os.path.dirname(W)), os.path.basename(W))
    flag = "--anonimizar" if route == "A" else "--sin-anonimizar"

    title("Build the test workspace")
    P = build(W, route, alone)

    # ---- step 0
    run(P, "Step 0: start-up check, with the files in place", ["tools/arranque.py", "."])
    run(W, "Step 0: the start-up check refuses a folder that is not a task folder", ["tools/arranque.py", "."],
        ok_codes=(1,))
    run(P, "Step 0: the course settings in force (the task's own curso.json)", ["tools/curso.py", "."])
    # ---- steps 1 and 2
    run(P, "Step 1: what the Moodle download would bring in (dry run)",
        ["tools/anonymize_submissions.py", ".", "--from", os.path.join(HERE, "descarga_moodle"), "--dry-run", "--explain"])
    run(P, "Steps 1-2: bring in the Moodle download and code the copies (route %s)" % route,
        ["tools/anonymize_submissions.py", ".", "--from", os.path.join(HERE, "descarga_moodle"), flag])
    run(P, "Steps 1-2: bring in the submission that came by e-mail",
        ["tools/anonymize_submissions.py", ".", "--from", os.path.join(HERE, "por_correo"), flag])
    note("the TA confirms that S102 G3 sent nothing (anonimizadas/sin_entrega.csv)")
    shutil.copy2(os.path.join(SIM, "sin_entrega.csv"), os.path.join(P, "anonimizadas", "sin_entrega.csv"))
    print("anonimizadas/sin_entrega.csv written")
    run(P, "Step 2: run again, nothing new: coverage now complete", ["tools/anonymize_submissions.py", "."])
    # ---- step 3
    run(P, "Step 3: check the rubric", ["tools/finish_grading.py", ".", "rubrica.json", "--check-rubric"],
        isolated=False, must_not=FG_ERRORS)
    # ---- step 4
    run(P, "Step 4: pick the pilot", ["tools/piloto.py", "."])
    run(P, "Step 4: numeric pre-check", ["tools/prechequeo.py", "."])
    run(P, "Step 4: copy and AI signals", ["tools/similitud.py", "."])
    run(P, "Steps 4-5: reading files for the graders", ["tools/lectura.py", ".", "lectura"])
    if only_prepare:
        print("\n" + "=" * 100)
        print("READY FOR REAL GRADERS: %s has the coded copies, the rubric and the reading files, and no "
              "grades or rulings yet. Open the workspace %s in Claude Code and ask it to continue the task "
              "ejemplo from the pilot (step 4)." % (P, W))
        return
    note("the pilot's rulings, approved by the TA (correccion/decisiones.md)")
    shutil.copy2(os.path.join(SIM, "decisiones.md"), os.path.join(P, "correccion", "decisiones.md"))
    print("correccion/decisiones.md written")
    # ---- step 5
    run(P, "Step 5: which copies need a grader (before)", ["tools/estado.py", ".", "--lote", "10"])
    note("one sonnet_grader per copy writes correccion/pasada1/Gnn.json (hand-written files, no AI)")
    place_simulated(P, os.path.join("correccion", "pasada1"))
    log1 = simulated_log(P, "pasada1", os.path.join("correccion", "pasada1"), "lectura",
                         "Your code is {code}. P = {P}. <LEC> = {LEC}. <OUT> = {OUT}. Rulings: {P}/correccion/decisiones.md. "
                         "Pre-check: {P}/correccion/prechequeo/{code}.json. Comments: Spanish, ustedes. (SIMULATED)")
    note("the TA approves the pilot (here every copy is in it); the session records the approval")
    run(P, "Step 4: record the pilot's approval", ["tools/piloto.py", "aprobar", "."])
    run(P, "Step 5: which copies need a grader (after)", ["tools/estado.py", ".", "--lote", "10"])
    run(P, "Step 5: omissions check, first pass (simulated log)",
        ["tools/comprobar_omisiones.py", ".", "correccion/pasada1", "lectura", "--marcar", log1])
    run(P, "Step 5: check the grades and write the annotated copies (first pass)",
        ["tools/finish_grading.py", ".", "rubrica.json", "--out", "correccion/pasada1"], isolated=False,
        must_not=FG_ERRORS)
    run(P, "Step 4/5: the flags grouped into cases (first pass, look only)",
        ["tools/revision_ta.py", "casos", ".", "--dir", "correccion/pasada1"])
    run(P, "Step 4: what a new value for a failure code would change (dry run)",
        ["tools/recalibrar.py", ".", "1c", "UNO", "--puntos", "0"])
    # ---- step 6
    if not second:
        run(P, "Step 6: no second pass: copy the grades to correccion/", ["tools/segunda_pasada.py", "saltar", "."])
    else:
        run(P, "Step 6: second pass, prepare", ["tools/segunda_pasada.py", "preparar", "."])
        note("one sonnet_final per copy writes correccion/Gnn.json (here: the first-pass files unchanged)")
        place_simulated(P, "correccion")
        log2 = simulated_log(P, "pasada2", "correccion", "lectura2",
                             "Your code is {code}. P = {P}. <DEC> = {P}/correccion/decisiones.md. "
                             "<P1> = {P}/correccion/pasada1/{code}.json. <TAREA> = {LEC}/{code}/tarea.json. "
                             "<LEC> = {LEC}. <OUT> = {OUT}. (SIMULATED)")
        run(P, "Step 6: omissions check, second pass (simulated log)",
            ["tools/comprobar_omisiones.py", ".", "correccion", "lectura2", "--marcar", log2])
        run(P, "Step 6: second pass, check the fixed scores", ["tools/segunda_pasada.py", "comprobar", "."])
    run(P, "Step 6: check the grades and write the annotated copies",
        ["tools/finish_grading.py", ".", "rubrica.json", "--out", "correccion"], isolated=False,
        must_not=FG_ERRORS)
    # ---- step 7: copying and AI
    note("the session's proposal on copying and AI (correccion/propuestas_copia.csv)")
    shutil.copy2(os.path.join(SIM, "propuestas_copia.csv"), os.path.join(P, "correccion", "propuestas_copia.csv"))
    print("correccion/propuestas_copia.csv written")
    if alone:
        # one person grades: no tas.csv, every command without --ta
        run(P, "Step 7: --ta without correccion/tas.csv is refused with a clear message",
            ["tools/revision_ta.py", "copias", ".", "--ta", "Teo"], ok_codes=(1,), must_not=r"failed:")
        run(P, "Step 7: copying and AI, the table (grading alone: no --ta)", ["tools/revision_ta.py", "copias", "."])
        note("the user confirms both proposals (confirmar = ok) and writes the message for the COPIA")
        copias = os.path.join("correccion", "revision", "copias.csv")
        fill_table(P, copias, "mensaje", COPY_MESSAGE, only_blank=True)
        fill_table(P, copias, "confirmar", "ok")
        run(P, "Step 7: apply the confirmation", ["tools/revision_ta.py", "aplicar-copias", ".", copias])
        run(P, "Step 7: the flags, by cases (no --ta)", ["tools/revision_ta.py", "casos", "."])
        note("the user accepts the graders' proposal in every case (decision = ok)")
        if fill_table(P, os.path.join("correccion", "revision", "casos.csv"), "decision", "ok"):
            run(P, "Step 7: apply the cases", ["tools/revision_ta.py", "aplicar-casos", ".", "correccion/revision/casos.csv"])
        run(P, "Step 7: what is left, copy by copy (no --ta)", ["tools/revision_ta.py", "exportar", "."])
        table = os.path.join("correccion", "revision", "todos.csv")
        note("the user keeps the graders' scores (decision = ok)")
        if fill_table(P, table, "decision", "ok"):
            run(P, "Step 7: apply the table", ["tools/revision_ta.py", "aplicar", ".", table])
    else:
        run(P, "Step 7: copying and AI, the table for the TA of S102", ["tools/revision_ta.py", "copias", ".", "--ta", "Teo"])
        note("the TA confirms both proposals (confirmar = ok) and writes the message for the COPIA")
        copias = os.path.join("correccion", "revision", "copias_teo.csv")
        fill_table(P, copias, "mensaje", COPY_MESSAGE, only_blank=True)
        fill_table(P, copias, "confirmar", "ok")
        run(P, "Step 7: apply the TA's confirmation",
            ["tools/revision_ta.py", "aplicar-copias", ".", "correccion/revision/copias_teo.csv", "--ta", "Teo"])
        # ---- step 7: flags, by cases then copy by copy
        for ta in ("Ana", "Teo"):
            run(P, "Step 7: the flags of %s's seminars, by cases" % ta, ["tools/revision_ta.py", "casos", ".", "--ta", ta])
            note("%s accepts the graders' proposal in every case (decision = ok)" % ta)
            if fill_table(P, os.path.join("correccion", "revision", "casos.csv"), "decision", "ok"):
                run(P, "Step 7: apply %s's cases" % ta,
                    ["tools/revision_ta.py", "aplicar-casos", ".", "correccion/revision/casos.csv", "--ta", ta])
            run(P, "Step 7: what is left for %s, copy by copy" % ta, ["tools/revision_ta.py", "exportar", ".", "--ta", ta])
            table = os.path.join("correccion", "revision", ta.lower() + ".csv")
            note("%s keeps the graders' scores (decision = ok)" % ta)
            if fill_table(P, table, "decision", "ok"):
                run(P, "Step 7: apply %s's table" % ta, ["tools/revision_ta.py", "aplicar", ".", table, "--ta", ta])
    run(P, "Step 7: what is still open", ["tools/revision_ta.py", "estado", "."])
    run(P, "Step 7: final grades and annotated copies",
        ["tools/finish_grading.py", ".", "rubrica.json", "--out", "correccion"], isolated=False,
        must_not=FG_ERRORS)
    run(P, "Step 7: the notes onto the originals", ["tools/notas_a_originales.py", "."])
    # ---- step 8
    run(P, "Step 8: Moodle upload, dry run (moodle.py)",
        ["tools/moodle.py", ".", "--grupos", "grupos_moodle.txt", "--prueba", "S101 G1"])
    run(P, "Step 8: Moodle upload, write the worksheet and the ZIPs",
        ["tools/moodle.py", ".", "--grupos", "grupos_moodle.txt", "--prueba", "S101 G1", "--write"])
    run(P, "Step 8: the check before the upload", ["tools/comprobar_final.py", "."], must_not=r"NOT READY")
    print("\n" + "=" * 100)
    print("DONE: every step ran (route %s, %s, %s). The task folder is %s" % (
        route, "with a second pass" if second else "second pass skipped",
        "one person grading alone" if alone else "two TAs", P))
    print("Look at correccion/resumen.md, correccion/notas.csv and correccion/*_comentado.pdf there;")
    print("final/moodle/ holds what would be uploaded to Moodle (invented names only).")


if __name__ == "__main__":
    main()
