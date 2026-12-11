"""Where is the grading? Which copies are done, which need to run, which to run next.

Usage, from the task folder (tareas/<name>):
  python -I ../../tools/estado.py .                         status of correccion/pasada1
  python -I ../../tools/estado.py . --lote 10               also print the next wave of up to 10 codes
  python -I ../../tools/estado.py . --mover-invalidos       rename each invalid JSON to Gnn.json.invalido
                                                      so a new grader can write that file again
  python -I ../../tools/estado.py . --reabrir G03 G07       set aside these JSONs (Gnn.json.previo) so the
                                                      copies are pending again (e.g. the pilot copies
                                                      after the rubric changed)
  options: --dir <folder>   where the graders' JSON files are (default correccion/pasada1)
           --incluir-obsoletas  the next wave also takes valid copies graded before the last
                                change of rubrica.json, criterios.md or decisiones.md
           --solo G01 G02 ...   only these codes

Every copy is in one state:
  valida       the JSON exists and passes the same checks as finish_grading.py
  invalida     it exists but is broken or fails a check (the reason is printed)
  pendiente    no JSON yet
  obsoleta     valid, but older than the last change of the rubric, criteria or rulings
It writes <correccion>/estado.json, so a new session can see where the last one stopped.
Nothing here reads entregas/ or estudiantes/; it only opens anonimizadas/ and the JSON files.
With the rubric's "seminarios", copies with no group are listed as "no group" (left out, never
silently). An unknown option is refused.
"""
import json
import os
import site
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(site.getusersitepackages())
import espacio
import fitz  # PyMuPDF
import tablas
from finish_grading import load_rubric


def rename(path, suffix):
    dst = Path(str(path) + suffix)
    k = 1
    while dst.exists():
        k += 1
        dst = Path("%s%s%d" % (path, suffix, k))
    os.replace(path, dst)


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if args else 2)
    espacio.check_options(args, flags=("--mover-invalidos", "--incluir-obsoletas"), values=("--dir", "--lote"),
                          lists=("--solo", "--reabrir"))
    P = Path(args.pop(0))
    folder, lote, only, reopen = P / "correccion" / "pasada1", 0, [], []
    flags = set()
    while args:
        a = args.pop(0)
        if a == "--dir":
            folder = Path(args.pop(0))
        elif a == "--lote":
            try:
                lote = int(args.pop(0))
            except ValueError:
                sys.exit("--lote needs a whole number (how many codes the next wave may hold)")
        elif a in ("--solo", "--reabrir"):
            target = only if a == "--solo" else reopen
            while args and not args[0].startswith("--"):
                target.append(args.pop(0).upper())
        else:
            flags.add(a)
    rubric = load_rubric(P / "rubrica.json")
    src = P / "anonimizadas"
    groups = tablas.read_groups(str(P))
    codes = sorted((p.stem for p in src.glob("G*.pdf")), key=tablas.code_order)
    lost = []
    if rubric.seminars:
        lost = tablas.without_group(groups, codes, rubric.seminars)
        codes = [c for c in codes if groups.get(c, "").startswith(rubric.seminars)]
    if only:
        lost = [c for c in lost if c in only]
        codes = [c for c in codes if c in only]
    for c in reopen:
        if (folder / f"{c}.json").exists():
            rename(folder / f"{c}.json", ".previo")
            print(f"{c}: set aside as {c}.json.previo")
    stamps = [(P / n).stat().st_mtime for n in ("rubrica.json", "criterios.md") if (P / n).exists()]
    if (P / "correccion").exists():
        stamps += [p.stat().st_mtime for p in (P / "correccion").glob("decisiones*.md")]
    ref = max(stamps)
    state = {"valida": [], "invalida": [], "pendiente": [], "obsoleta": []}
    why = {}
    for code in codes:
        f = folder / f"{code}.json"
        if not f.exists():
            state["pendiente"].append(code)
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            with fitz.open(src / f"{code}.pdf") as doc:
                errs, _ = rubric.check(code, d, len(doc))
        except Exception as e:
            errs = ["unreadable: %s" % str(e)[:80]]
        if errs:
            state["invalida"].append(code)
            why[code] = errs[0] + (" (+%d more)" % (len(errs) - 1) if len(errs) > 1 else "")
        elif f.stat().st_mtime < ref:
            state["obsoleta"].append(code)
        else:
            state["valida"].append(code)
    if "--mover-invalidos" in flags:
        for c in state["invalida"]:
            if (folder / f"{c}.json").exists():
                rename(folder / f"{c}.json", ".invalido")
        print("set aside %d invalid files as .json.invalido: %s" % (len(state["invalida"]), " ".join(state["invalida"])))
        state["pendiente"] = sorted(state["pendiente"] + state["invalida"], key=tablas.code_order)
        state["invalida"] = []
    print("%d copies in %s: %d valid, %d invalid, %d pending, %d outdated" % (
        len(codes), folder, len(state["valida"]), len(state["invalida"]), len(state["pendiente"]), len(state["obsoleta"])))
    for c in state["invalida"]:
        print("  invalid %s: %s" % (c, why[c]))
    if state["pendiente"]:
        print("  pending: " + " ".join(state["pendiente"]))
    if state["obsoleta"]:
        print("  outdated (graded before the last change of rubric, criteria or rulings): " + " ".join(state["obsoleta"]))
    nxt = state["pendiente"] + state["invalida"] + (state["obsoleta"] if "--incluir-obsoletas" in flags else [])
    if lost:
        print("  no group: %s (the rubric's seminarios leave them out: give each its group in "
              "anonimizadas/grupos.csv)" % " ".join(lost))
    if lote:
        # the class waits for the pilot: until correccion/piloto_aprobado.json exists, a wave holds only
        # pilot copies (guide, step 4)
        import piloto
        rec = piloto.approval(P)
        if rec is None:
            pilot = set(piloto.pilot_codes(P))
            if not pilot:
                print("NO WAVE: there is no pilot list yet (correccion/piloto.txt). Choose the pilot first: %s"
                      % espacio.cmd("piloto.py", "."))
                sys.exit(1)
            nxt = [c for c in nxt if c in pilot]
            if not nxt:
                print("NO WAVE: the pilot is graded and not approved. The whole class waits until the person "
                      "grading approves the pilot (guide, step 4): %s" % espacio.cmd("piloto.py", "aprobar ."))
                sys.exit(1)
            print("  pilot not approved yet: the wave holds only pilot copies")
        elif piloto.rubric_changed(P, rec):
            print("  WARNING: rubrica.json changed after the pilot was approved (%s). After the pilot, changes "
                  "are general rulings with a date; if the rubric itself changed, approve again." % rec.get("fecha"))
    nxt = sorted(nxt, key=tablas.code_order)[:lote] if lote else []
    out = {"fecha": time.strftime("%Y-%m-%d %H:%M"), "carpeta": str(folder), "sin_grupo": lost, **state}
    if (P / "correccion").exists():
        (P / "correccion" / "estado.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    if lote:
        print("NEXT WAVE (%d): %s" % (len(nxt), " ".join(nxt)))


if __name__ == "__main__":
    espacio.guard(main)
