"""Blind calibration in the pilot: the instructor grades a few pilot copies before seeing the AI's grades.

Usage, from the task folder (tareas/<name>):
  python -I ../../tools/calibracion.py preparar . [--n 3] [--forzar]
  python -I ../../tools/calibracion.py comparar . [--dir correccion/pasada1] [--forzar]

preparar   picks --n copies (default 3) of the pilot in correccion/piloto.txt (piloto.py): the one
           with the most typed text, the one with the least and the one most covered by pictures
           when piloto.py chose them so, then the next ones in the file. It writes
           correccion/calibracion/plantilla.csv, one row per copy and check of the rubric, with
           an empty column mi_nota, and correccion/calibracion/preparado.json (when it ran,
           the codes, and whether the graders' files of those copies already existed).
           The instructor opens each copy (anonimizadas/<code>.pdf, the coded copy), grades every
           check and writes the score in mi_nota (a comma or a point: 0,75), BEFORE looking at
           anything the graders wrote. An optional column, nota_mia, is free text.
           With graders' files already there for those copies, it stops: the check would not
           be blind. --forzar picks the copies anyway (mark the result as not blind).

comparar   compares mi_nota with the first-pass files (correccion/pasada1/<code>.json, or --dir).
           It prints, by check, how often the two agree; every difference, saying whether the
           grader had flagged that check (a doubt a person would see anyway) or not (a confident
           difference, the kind the review does not catch); and the overall exact agreement (%)
           and mean absolute difference, per check and in the total grade. It writes
           correccion/calibracion/resultado.csv (";", UTF-8 with BOM, decimal comma).
           It refuses when the comparison cannot be blind: the graders' files of a calibration
           copy existed when preparar ran, or the plantilla was saved after the first of them
           was written. --forzar compares anyway and marks the result "not blind".

Reads rubrica.json, correccion/ and anonimizadas/grupos.csv only, never entregas/ or
estudiantes/. Prints codes, checks and scores only.
"""
import argparse
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
from auditoria import fmt, load_rubric, number, read_table, write_table  # noqa: E402

PLANTILLA_COLS = ["codigo", "archivo", "check", "que", "max", "valores", "mi_nota", "nota_mia"]
RESULT_COLS = ["codigo", "check", "max", "mi_nota", "ia", "diferencia", "ia_fallo", "ia_marcado", "ciego"]
PREFERRED = ("most typed text", "least typed text", "most covered by pictures", "longest")


def folder(ps):
    return os.path.join(ps, "correccion", "calibracion")


def pilot_codes(ps):
    p = os.path.join(ps, "correccion", "piloto.txt")
    if not os.path.exists(p):
        sys.exit("no correccion/piloto.txt: pick the pilot first (python -I ../../tools/piloto.py .)")
    rows = []
    for line in open(p, encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if parts and re.fullmatch(r"G\d{2,}", parts[0].strip()):
            rows.append((parts[0].strip(), parts[-1].strip() if len(parts) > 1 else ""))
    return rows


def choose(rows, n):
    chosen = []
    for why in PREFERRED:
        chosen += [c for c, w in rows if w == why and c not in chosen]
    chosen += [c for c, _ in rows if c not in chosen]
    return sorted(chosen[:n])


def first_pass(ps, given=None):
    if given:
        return given if os.path.isabs(given) else os.path.join(ps, given)
    return os.path.join(ps, "correccion", "pasada1")


def preparar(a):
    ps = a.carpeta
    rub, order, specs, _, _ = load_rubric(ps)
    codes = choose(pilot_codes(ps), a.n)
    if not codes:
        sys.exit("correccion/piloto.txt lists no copies")
    missing = [c for c in codes if not os.path.exists(os.path.join(ps, "anonimizadas", c + ".pdf"))]
    if missing:
        sys.exit("no coded copy for %s in anonimizadas/: run step 2 first" % " ".join(missing))
    p1 = first_pass(ps)
    graded = [c for c in codes if os.path.exists(os.path.join(p1, c + ".json"))]
    if graded and not a.forzar:
        sys.exit("the graders have already graded %s (correccion/pasada1/): the calibration would not be blind. "
                 "Run preparar before the pilot is graded, or add --forzar (the result is then marked not blind)"
                 % " ".join(graded))
    out = folder(ps)
    plantilla = os.path.join(out, "plantilla.csv")
    if os.path.exists(plantilla) and not a.forzar:
        sys.exit("correccion/calibracion/plantilla.csv exists already (it may hold grades): "
                 "add --forzar to write a new, empty one")
    rows = [{"codigo": c, "archivo": "anonimizadas/%s.pdf" % c, "check": cid, "que": specs[cid].get("que", ""),
             "max": fmt(specs[cid]["max"]), "valores": " / ".join(fmt(v) for v in specs[cid].get("valores", [])),
             "mi_nota": "", "nota_mia": ""} for c in codes for cid in order]
    write_table(plantilla, rows, PLANTILLA_COLS)
    record = {"preparado": datetime.datetime.now().isoformat(timespec="seconds"), "codigos": codes,
              "ya_corregidas": graded, "plantilla_vacia_mtime": os.path.getmtime(plantilla)}
    with open(os.path.join(out, "preparado.json"), "w", encoding="utf-8") as fh:
        json.dump(record, fh, ensure_ascii=False, indent=1)
    print("CALIBRATION: %s" % " ".join(codes))
    print("wrote correccion/calibracion/plantilla.csv: %d row(s), %d copies x %d checks" % (len(rows), len(codes), len(order)))
    print("The instructor opens each copy (anonimizadas/<code>.pdf), writes a score for every check in mi_nota, "
          "and saves the file, before looking at any grade the AI wrote. Then, after the pilot is graded: "
          "python -I ../../tools/calibracion.py comparar .")


def comparar(a):
    ps = a.carpeta
    rub, order, specs, block_of, top = load_rubric(ps)
    out = folder(ps)
    plantilla = os.path.join(out, "plantilla.csv")
    rec_path = os.path.join(out, "preparado.json")
    if not (os.path.exists(plantilla) and os.path.exists(rec_path)):
        sys.exit("no calibration prepared: python -I ../../tools/calibracion.py preparar .")
    with open(rec_path, encoding="utf-8") as fh:
        rec = json.load(fh)
    p1 = first_pass(ps, a.dir)
    codes = rec.get("codigos") or []
    files = {c: os.path.join(p1, c + ".json") for c in codes}
    absent = [c for c, f in files.items() if not os.path.exists(f)]
    if absent:
        sys.exit("no first-pass file for %s in %s: grade the pilot first" % (" ".join(absent), os.path.relpath(p1, ps)))
    problems = []
    if rec.get("ya_corregidas"):
        problems.append("when preparar ran, the graders had already graded %s" % " ".join(rec["ya_corregidas"]))
    first = min(os.path.getmtime(f) for f in files.values())
    saved = os.path.getmtime(plantilla)
    if saved > first:
        problems.append("the plantilla was saved at %s, after the first grader's file of these copies was written "
                        "(%s)" % (stamp(saved), stamp(first)))
    if saved <= rec.get("plantilla_vacia_mtime", 0):
        sys.exit("the plantilla has not been filled in since preparar wrote it")
    if problems and not a.forzar:
        sys.exit("not blind: %s. If nobody looked at the AI's grades before filling it in, add --forzar "
                 "(the result is marked not blind)" % "; ".join(problems))
    blind = not problems
    mine, errors = {}, []
    for n, r in enumerate(read_table(plantilla), 2):
        code, cid = (r.get("codigo") or "").strip(), (r.get("check") or "").strip()
        txt = (r.get("mi_nota") or "").strip()
        if not code or not cid or not txt:
            continue
        if code not in files or cid not in specs:
            errors.append("row %d: %s %s is not a calibration copy and check" % (n, code, cid))
            continue
        x = number(txt)
        if x is None or x < -1e-9 or x > specs[cid]["max"] + 1e-9:
            errors.append("row %d (%s %s): mi_nota %r is not a score from 0 to %s" % (n, code, cid, txt, fmt(specs[cid]["max"])))
            continue
        mine[(code, cid)] = x
    for e in errors:
        print("  problem: " + e)
    if errors:
        sys.exit("nothing compared: fix the rows above in correccion/calibracion/plantilla.csv")
    if not mine:
        sys.exit("mi_nota is empty in every row of correccion/calibracion/plantilla.csv")
    ai = {}
    for c, f in files.items():
        with open(f, encoding="utf-8") as fh:
            for x in json.load(fh).get("checks", []):
                ai[(c, x.get("id"))] = x
    rows, diffs = [], []
    for code in codes:
        for cid in order:
            if (code, cid) not in mine:
                continue
            g = ai.get((code, cid))
            if g is None:
                continue
            m, p = mine[(code, cid)], float(g.get("puntos") or 0)
            row = {"codigo": code, "check": cid, "max": fmt(specs[cid]["max"]), "mi_nota": fmt(m), "ia": fmt(p),
                   "diferencia": fmt(round(p - m, 4)), "ia_fallo": g.get("fallo", ""),
                   "ia_marcado": "si" if g.get("revisar") else "no", "ciego": "si" if blind else "no"}
            rows.append(row)
            if abs(p - m) > 1e-9:
                diffs.append(row)
    blank = sum(1 for c in codes for cid in order) - len(rows)
    write_table(os.path.join(out, "resultado.csv"), rows, RESULT_COLS)
    print("Blind calibration%s: %d copies, %d check(s) compared%s" % (
        "" if blind else " (NOT BLIND, --forzar)", len(codes), len(rows),
        ", %d left blank" % blank if blank else ""))
    print("\n%-10s %8s %10s" % ("check", "agree", "mean |d|"))
    for cid in order:
        rs = [r for r in rows if r["check"] == cid]
        if rs:
            ag = sum(1 for r in rs if number(r["diferencia"]) == 0)
            mad = sum(abs(number(r["diferencia"])) for r in rs) / len(rs)
            print("%-10s %8s %10s" % (cid, "%d/%d" % (ag, len(rs)), fmt(round(mad, 3))))
    print("\nDifferences (%d):" % len(diffs))
    for r in diffs:
        print("  %s %s: instructor %s, AI %s (%s)%s" % (r["codigo"], r["check"], r["mi_nota"], r["ia"],
                                                         r["ia_fallo"] or "no code",
                                                         ", flagged by the grader" if r["ia_marcado"] == "si"
                                                         else ", NOT flagged"))
    if not diffs:
        print("  none")
    exact = 100.0 * (len(rows) - len(diffs)) / len(rows)
    mad = sum(abs(number(r["diferencia"])) for r in rows) / len(rows)
    unflagged = [r for r in diffs if r["ia_marcado"] == "no"]
    print("\nOverall: exact agreement %s%% (%d of %d checks), mean absolute difference %s points per check; "
          "%d difference(s) the grader did not flag" % (fmt(round(exact, 1)), len(rows) - len(diffs), len(rows),
                                                       fmt(round(mad, 3)), len(unflagged)))
    for code in codes:
        cs = [cid for cid in order if (code, cid) in mine and (code, cid) in ai]
        if len(cs) == len(order):
            t_m = sum(block_of[c].get("peso", 1) * mine[(code, c)] for c in cs)
            t_a = sum(block_of[c].get("peso", 1) * float(ai[(code, c)].get("puntos") or 0) for c in cs)
            print("  %s total: instructor %s, AI %s of %s (difference %s)" % (code, fmt(round(t_m, 4)), fmt(round(t_a, 4)),
                                                                          fmt(top), fmt(round(t_a - t_m, 4))))
    print("wrote correccion/calibracion/resultado.csv")


def stamp(t):
    return datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 usage="python -I ../../tools/calibracion.py {preparar,comparar} . [options]")
    ap.add_argument("accion", choices=["preparar", "comparar"])
    ap.add_argument("carpeta")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--dir")
    ap.add_argument("--forzar", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(os.path.join(a.carpeta, "rubrica.json")):
        sys.exit("no rubrica.json here: run this from the task folder (tareas/<name>), with . as the folder")
    if a.n < 1:
        sys.exit("--n must be at least 1")
    if a.accion == "preparar":
        if a.dir:
            sys.exit("--dir is an option of comparar")
        preparar(a)
    else:
        comparar(a)


if __name__ == "__main__":
    main()
