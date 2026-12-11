"""Second pass: sort each check into a route, build the reading files, check the results.

Run from the task folder (tareas/<name>), with python -I. Prints only codes, check ids and counts.

  python -I ../../tools/segunda_pasada.py preparar . [--decisiones correccion/decisiones.md]
      Reads the first pass (correccion/pasada1/Gnn.json, with "medio" and the
      pages of every answer) and the TA's rulings. For each copy it writes, in
      lectura2/<Gnn>/:
        tarea.json  the rubric's checks in three groups, and the rulings file:
          "fijos"   checks the TA ruled on for this copy alone, with the score.
                    They come from any table in the rulings file whose header
                    has a Code column, a Check column and a Decision (or Score)
                    column, such as "| Group | Code | Check | Decision | Why |".
                    A Check cell may list several checks ("4b.i, 4b.iv").
                    Rows whose decision is not a number are ignored;
          "imagen"  every check whose answer came as an image (the first pass
                    says "medio": "imagen"), or sits on a page that is mostly a
                    picture or has little typed text;
          "texto"   the rest: typed answers.
        lectura_*.pdf, texto.txt, leer.txt  the pages that hold the "imagen"
                    answers, and the typed text of every page.
      And lectura2/rutas.csv (codigo, check, ruta).
      Rulings files are the files correccion/decisiones*.md. If there is one,
      it applies to every copy. If there are more (each TA keeps their own),
      correccion/decisiones_por_copia.csv (columns codigo,decisiones) must
      give each copy's file. The script stops, saying why, if a copy has no
      file, a listed file does not exist, or a copy is listed twice with
      different files. --decisiones <file> applies one file to every copy.

  python -I ../../tools/segunda_pasada.py saltar . [--forzar]
      No second pass: copies the first-pass grades (correccion/pasada1/Gnn.json) to
      correccion/, where the review tables, notas_a_originales.py, moodle.py and
      comprobar_final.py read them. It stops if a copy in correccion/ is newer than its
      first-pass file (a hand correction would be lost) unless --forzar, and keeps a
      backup of any file it replaces in correccion/backup_saltar_<time>/.

  python -I ../../tools/segunda_pasada.py comprobar .
      After the second-pass agents: sets every "fijos" score the agent got
      wrong (and says so), and counts, by route, the scores that changed from
      the first pass.
"""
import csv
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
import espacio
import tablas

MIN_TEXT = 200          # a page with less typed text than this counts as an image
MIN_PICTURES = 0.5      # ... and so does one at least half covered by pictures (a scan, a photo)
HERE = os.path.dirname(os.path.abspath(__file__))


def rubric(P):
    r = json.load(open(os.path.join(P, "rubrica.json"), encoding="utf-8"))
    return [c["id"] for b in r["bloques"] for c in b["checks"]], \
           {c["id"]: max(c["valores"]) for b in r["bloques"] for c in b["checks"]}


WORDS = {"full": 1.0, "completo": 1.0, "entero": 1.0, "half": 0.5, "media": 0.5, "mitad": 0.5,
         "none": 0.0, "cero": 0.0}


def score(token, top):
    """A decision such as "0,25", "0,25, no copy", "full" or "half" as a score, or None."""
    token = token.strip().lower()
    m = re.match(r"(\d+(?:[.,]\d+)?)", token)
    if m:
        return float(m.group(1).replace(",", "."))
    for word, share in WORDS.items():
        if token.startswith(word):
            return share * top
    return None


def calls_in(path, ids, tops):
    """{code: {check: score}} from the tables of a rulings file. A cell may pair several
    checks with several decisions: "3a / comp.3" with "0 / full"."""
    out, header = {}, None
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip().strip("`*").strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        low = [c.lower() for c in cells]
        if header is None:
            col = lambda *names: next((k for k, c in enumerate(low) if c in names), None)
            header = (col("code", "código", "codigo"), col("check", "checks"),
                      col("decision", "decisión", "score", "puntos", "nota"))
            if None in header:
                header = ()
            continue
        if not header or len(cells) <= max(header):
            continue
        code = cells[header[0]]
        if not re.fullmatch(r"G\d+", code):
            continue
        groups = [g for g in cells[header[1]].split("/")]
        decisions = [d for d in cells[header[2]].split("/")]
        if len(groups) != len(decisions):
            groups, decisions = ["/".join(groups)], ["/".join(decisions)]
        for group, decision in zip(groups, decisions):
            for cid in re.split(r"[,/\s]+", group):
                if cid in ids:
                    value = score(decision, tops[cid])
                    if value is not None:
                        out.setdefault(code, {})[cid] = value
    return out


def rulings_for(P, forced, codes):
    """{code: rulings file}, checked. One rulings file in correccion/ applies to every copy.
    With more than one, correccion/decisiones_por_copia.csv must give each copy's file."""
    if forced:
        return {c: forced for c in codes}
    folder = os.path.join(P, "correccion")
    files = sorted(f for f in os.listdir(folder)
                   if re.fullmatch(r"decisiones.*\.md", f) and os.path.isfile(os.path.join(folder, f)))
    if not files:
        sys.exit("No rulings file: write correccion/decisiones.md (step 4) first.")
    if len(files) == 1:
        print(f"rulings: correccion/{files[0]} for every copy")
        return {c: os.path.join("correccion", files[0]) for c in codes}
    by_copy = os.path.join(folder, "decisiones_por_copia.csv")
    if not os.path.exists(by_copy):
        sys.exit(f"There are {len(files)} rulings files ({', '.join(files)}), so "
                 "correccion/decisiones_por_copia.csv must say which one goes with each copy "
                 "(columns codigo,decisiones).")
    rows = tablas.read_rows(by_copy, ("codigo", "decisiones"), "correccion/decisiones_por_copia.csv")
    table, problems = {}, []
    for r in rows:
        code, name = r["codigo"].strip(), os.path.basename(r["decisiones"].strip())
        if code in table and table[code] != name:
            problems.append(f"{code} is listed twice, with different files")
        if name not in files:
            problems.append(f"{code}: {name or '(empty)'} is not a rulings file in correccion/")
        table[code] = name
    missing = [c for c in codes if c not in table]
    if missing:
        problems.append(f"copies with no rulings file: {' '.join(missing)}")
    if problems:
        sys.exit("decisiones_por_copia.csv:\n  " + "\n  ".join(problems))
    unused = sorted(set(files) - {table[c] for c in codes})
    print(f"rulings: {len(files)} files, by decisiones_por_copia.csv"
          + (f"; not used by any copy: {', '.join(unused)}" if unused else ""))
    return {c: os.path.join("correccion", table[c]) for c in codes}


def build(P, out, code, pages):
    """Reading files for one copy, in a process of its own, with a second try: PyMuPDF can
    crash now and then on large files."""
    cmd = [sys.executable, "-I", os.path.join(HERE, "lectura.py"), P, out, "--una", code, pages]
    if subprocess.run(cmd, stdout=subprocess.DEVNULL).returncode:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)


def preparar(P, forced):
    ids, tops = rubric(P)
    first = os.path.join(P, "correccion", "pasada1")
    out = os.path.join(P, "lectura2")
    codes = sorted((f[:-5] for f in os.listdir(first) if re.fullmatch(r"G\d+\.json", f)), key=tablas.code_order)
    per_copy = rulings_for(P, forced, codes)
    cache, rows, n_route = {}, [], {"fijos": 0, "imagen": 0, "texto": 0}
    for code in codes:
        d = {c["id"]: c for c in json.load(open(os.path.join(first, f"{code}.json"), encoding="utf-8"))["checks"]}
        rul = per_copy[code]
        if rul not in cache:
            cache[rul] = calls_in(os.path.join(P, rul), ids, tops)
        fixed = cache[rul].get(code, {})
        folder = os.path.join(out, code)
        os.makedirs(folder, exist_ok=True)
        build(P, out, code, "")                      # page facts and typed text only
        facts = json.load(open(os.path.join(folder, "paginas.json"), encoding="utf-8"))
        task = {"codigo": code, "decisiones": rul, "fijos": {}, "imagen": [], "texto": []}
        image_pages = set()
        for i in ids:
            c = d.get(i, {})
            pages = [p for p in (c.get("paginas") or [c.get("pagina")]) if isinstance(p, int)]
            if i in fixed:
                task["fijos"][i] = fixed[i]
                route = "fijos"
            else:
                looks_image = any(facts.get(str(p), {}).get("caracteres_texto", 9999) < MIN_TEXT
                                  or facts.get(str(p), {}).get("parte_con_imagenes", 0) >= MIN_PICTURES
                                  for p in pages)
                route = "imagen" if c.get("medio") == "imagen" or looks_image else "texto"
                if route == "imagen":
                    image_pages.update(pages)
                task[route].append(i)
            n_route[route] += 1
            rows.append({"codigo": code, "check": i, "ruta": route})
        build(P, out, code, ",".join(str(p) for p in sorted(image_pages)))
        task["paginas_imagen"] = sorted(image_pages)
        with open(os.path.join(folder, "tarea.json"), "w", encoding="utf-8") as fh:
            json.dump(task, fh, ensure_ascii=False, indent=1)
        n_files = len([f for f in os.listdir(folder) if f.startswith("lectura_")])
        print(f"{code}: fijos {len(task['fijos'])}, imagen {len(task['imagen'])}, texto {len(task['texto'])}; "
              f"pages {sorted(image_pages)} in {n_files} reading files")
    with open(os.path.join(out, "rutas.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["codigo", "check", "ruta"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(codes)} copies; checks by route: {n_route}")


def comprobar(P):
    ids, _ = rubric(P)
    lec = os.path.join(P, "lectura2")
    route = {(r["codigo"], r["check"]): r["ruta"]
             for r in csv.DictReader(open(os.path.join(lec, "rutas.csv"), encoding="utf-8"))}
    changed = {"fijos": 0, "imagen": 0, "texto": 0}
    total = dict(changed)
    set_by_script, missing = 0, []
    for code in sorted({c for c, _ in route}, key=tablas.code_order):
        path = os.path.join(P, "correccion", f"{code}.json")
        try:
            doc = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError):
            print(f"{code}: missing or not JSON: run its agent again")
            missing.append(code)
            continue
        task = json.load(open(os.path.join(lec, code, "tarea.json"), encoding="utf-8"))
        got = {c["id"]: c for c in doc["checks"]}
        dirty = False
        for i, v in task["fijos"].items():
            if i in got and got[i]["puntos"] != v:
                print(f"{code} {i}: the agent wrote {got[i]['puntos']:g}; set to the TA's {v:g}")
                got[i]["puntos"] = v
                dirty, set_by_script = True, set_by_script + 1
        if dirty:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, ensure_ascii=False, indent=1)
        first = {c["id"]: c for c in json.load(open(os.path.join(P, "correccion", "pasada1", f"{code}.json"),
                                                    encoding="utf-8"))["checks"]}
        for i in ids:
            r = route[(code, i)]
            total[r] += 1
            if i in got and i in first and got[i]["puntos"] != first[i]["puntos"]:
                changed[r] += 1
    print(f"scores the script set to the TA's call: {set_by_script}")
    for r in ("fijos", "imagen", "texto"):
        print(f"  route {r:6s}: {total[r]} checks, {changed[r]} changed from the first pass")
    if missing:
        print("NOT DONE: %d copies have no valid second-pass file: %s" % (len(missing), " ".join(missing)))
        sys.exit(1)


def saltar(P, force):
    import shutil, time
    first, corr = os.path.join(P, "correccion", "pasada1"), os.path.join(P, "correccion")
    if not os.path.isdir(first):
        sys.exit("No correccion/pasada1/: run the first pass (step 5) first.")
    codes = sorted((f for f in os.listdir(first) if re.fullmatch(r"G\d+\.json", f)), key=lambda f: tablas.code_order(f[:-5]))
    newer = [f[:-5] for f in codes if os.path.exists(os.path.join(corr, f))
             and os.path.getmtime(os.path.join(corr, f)) > os.path.getmtime(os.path.join(first, f))]
    if newer and not force:
        sys.exit("correccion/ already has newer grades for %s (hand corrections?). Nothing copied. "
                 "Add --forzar to replace them (a backup is kept)." % " ".join(newer))
    backup = os.path.join(corr, "backup_saltar_" + time.strftime("%Y%m%d_%H%M%S"))
    kept = 0
    for f in codes:
        dst = os.path.join(corr, f)
        if os.path.exists(dst):
            os.makedirs(backup, exist_ok=True)
            shutil.copy2(dst, os.path.join(backup, f))
            kept += 1
        shutil.copy2(os.path.join(first, f), dst)
    print("no second pass: %d first-pass grades copied to correccion/%s"
          % (len(codes), "; %d replaced, backup in %s" % (kept, os.path.relpath(backup, P)) if kept else ""))
    print("next: python ../../tools/finish_grading.py . rubrica.json --out correccion")


def main():
    args = [a for a in sys.argv[1:]]
    if args and args[0] in ("-h", "--help"):
        print(__doc__)
        return
    if len(args) < 2 or args[0] not in ("preparar", "comprobar", "saltar"):
        sys.exit(__doc__)
    espacio.check_options(args, flags=("--forzar",) if args[0] == "saltar" else (),
                          values=("--decisiones",) if args[0] == "preparar" else ())
    forced = None
    if "--decisiones" in args:
        k = args.index("--decisiones")
        forced = args[k + 1]
        del args[k:k + 2]
    if args[0] == "preparar":
        preparar(args[1], forced)
    elif args[0] == "saltar":
        saltar(args[1], "--forzar" in args)
    else:
        comprobar(args[1])


if __name__ == "__main__":
    espacio.guard(main)
