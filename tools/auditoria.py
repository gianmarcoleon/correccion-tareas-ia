"""Audit list: the copies a person looks at by hand after a grading pass, with the reason and the page.

Usage, from the task folder (tareas/<name>):
  python -I ../../tools/auditoria.py .                          after the first or the second pass
  python -I ../../tools/auditoria.py . --dir correccion/pasada1 --semilla 7 --aprobado 5

  --dir <folder>      the graders' JSON files (default: correccion/, or correccion/pasada1 while
                      correccion/ has none yet, as revision_ta.py does)
  --semilla <n>       the seed of the random draw (default 1). The same seed and the same copies
                      always give the same draw; the seed is written in the table
  --aprobado <x>      the pass mark, on the rubric's scale (default: half the rubric's maximum,
                      5 when the maximum is 10)
  --margen <x>        how close to the pass mark counts as close (default 0.5)
  --salida <file>     default correccion/revision/auditoria.csv

A flag catches the doubts a grader had. This list is for the errors a grader made with
confidence, which raise no flag. It takes, from the coded copies only:
  PRECHEQUEO  every check where the numeric pre-check (correccion/prechequeo/, prechequeo.py) and
              the grade disagree, on copies with typed text: every expected number is in the text
              but the check earned less than half its points, or none is there (and the grader
              did not read the answer from a picture) but it earned full marks;
  EJEMPLO     one copy per check and per failure code used (the first copy, in code order, that
              got it): if the graders misread a criterion, every copy with that code shares it;
  MUESTRA     a seeded random sample of the copies with no flag at all: max(3, 5% of the copies),
              at most 20 (every check of the copy is listed);
  APROBADO    the copies whose grade is within the margin of the pass mark (every check listed).

It writes one row per copy and check, with the same columns and conventions as
"revision_ta.py exportar" (";", UTF-8 with BOM, decimal comma), so it opens in Excel:
  grupo, codigo, check, max, valores, ahora, fallo_ahora, comentario_ahora,
  motivo      why the row is in the list (several reasons are joined with " | "),
  archivo     the copy to open, anonimizadas/<code>.pdf, and pagina, the page,
  evidencia   what the grader quoted,
  decision    for the person: "ok" if the grade is right, or the right score ("0,75");
  fallo, comentario   as in revision_ta.py exportar.
To see a page: python -I ../../tools/recortes.py . <code> --pagina N, or every row at once with
--desde-tabla correccion/revision/auditoria.csv. Then apply the table as any review table:
  python -I ../../tools/revision_ta.py aplicar . correccion/revision/auditoria.csv
A blank decision is left pending. Prints codes, groups, checks and counts only; reads only
rubrica.json, anonimizadas/grupos.csv and correccion/, never entregas/ or estudiantes/.
"""
import argparse
import csv
import json
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
import tablas  # noqa: E402

COLUMNS = ["grupo", "codigo", "check", "max", "valores", "ahora", "fallo_ahora", "comentario_ahora", "motivo",
           "archivo", "pagina", "evidencia", "decision", "fallo", "comentario"]


def fmt(x):
    return ("%g" % x).replace(".", ",")


def read_table(path):
    """Rows of a CSV a person may have saved from Excel: BOM or not, ";" or "," or tab, UTF-8 or cp1252
    (the shared reader, tools/tablas.py)."""
    return tablas.read_rows(path)


def write_table(path, rows, columns):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=columns, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def groups_of(ps):
    p = os.path.join(ps, "anonimizadas", "grupos.csv")
    return {r["codigo"]: r.get("grupo", "") for r in read_table(p)} if os.path.exists(p) else {}


def json_dir(ps, given=None):
    """Where the graded files are: --dir, else correccion/, else correccion/pasada1 (as revision_ta.py)."""
    if given:
        return given if os.path.isabs(given) else os.path.join(ps, given)
    d = os.path.join(ps, "correccion")
    has = lambda f: os.path.isdir(f) and any(re.fullmatch(r"G\d{2,}\.json", x) for x in os.listdir(f))
    p1 = os.path.join(d, "pasada1")
    return p1 if (not has(d) and has(p1)) else d


def graded(folder):
    """{code: the grader's JSON} for every Gnn.json in the folder."""
    out = {}
    for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if re.fullmatch(r"G\d{2,}\.json", f):
            with open(os.path.join(folder, f), encoding="utf-8") as fh:
                out[f[:-5]] = json.load(fh)
    return out


def number(text):
    try:
        return float(str(text).strip().replace(",", "."))
    except ValueError:
        return None


def decimal(text):
    """An option's number, with a decimal point or comma."""
    x = number(text)
    if x is None:
        raise argparse.ArgumentTypeError("%r is not a number" % text)
    return x


def load_rubric(ps):
    with open(os.path.join(ps, "rubrica.json"), encoding="utf-8") as fh:
        rub = json.load(fh)
    order, specs, block_of = [], {}, {}
    for b in rub["bloques"]:
        for c in b["checks"]:
            order.append(c["id"])
            specs[c["id"]] = c
            block_of[c["id"]] = b
    top = sum(b.get("peso", 1) * sum(c["max"] for c in b["checks"]) for b in rub["bloques"])
    return rub, order, specs, block_of, top


def total(d, block_of):
    return sum(block_of[c["id"]].get("peso", 1) * float(c.get("puntos") or 0) for c in d.get("checks", [])
               if c.get("id") in block_of)


def flagged(d):
    return bool(d.get("posible_copia")) or any(c.get("revisar") for c in d.get("checks", []))


def precheck_disagreements(pre, d, specs):
    """[(check, reason, page)] where the pre-check and the grade disagree, on a copy with typed text."""
    out = []
    if not pre.get("texto_a_maquina"):
        return out
    checks = {c["id"]: c for c in d.get("checks", [])}
    for cid, res in (pre.get("checks") or {}).items():
        c, spec = checks.get(cid), specs.get(cid)
        if not c or not spec or not res:
            continue
        pts, top = float(c.get("puntos") or 0), spec["max"]
        strong = [r for r in res if r.get("encontrado") and not r.get("debil")]
        pages = sorted({h["pagina"] for r in strong for h in r.get("hallazgos", []) if h.get("pagina")})
        if len(strong) == len(res) and pts < top / 2 - 1e-9:
            out.append((cid, "PRECHEQUEO: every expected number (%s) is in the typed text, but the grade is %s of %s"
                        % (", ".join(r["etiqueta"] for r in res), fmt(pts), fmt(top)), pages[0] if pages else None))
        elif not any(r.get("encontrado") for r in res) and pts >= top - 1e-9 and c.get("medio") != "imagen":
            out.append((cid, "PRECHEQUEO: none of the expected numbers (%s) is in the typed text, but the grade is "
                        "full marks" % ", ".join(r["etiqueta"] for r in res), None))
    return out


def sample_size(n):
    return min(20, max(3, math.ceil(0.05 * n)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 usage="python -I ../../tools/auditoria.py . [options]")
    ap.add_argument("carpeta")
    ap.add_argument("--dir")
    ap.add_argument("--semilla", type=int, default=1)
    ap.add_argument("--aprobado", type=decimal)
    ap.add_argument("--margen", type=decimal, default=0.5)
    ap.add_argument("--salida")
    a = ap.parse_args()
    ps = a.carpeta
    if not os.path.exists(os.path.join(ps, "rubrica.json")):
        sys.exit("no rubrica.json here: run this from the task folder (tareas/<name>), with . as the folder")
    rub, order, specs, block_of, top = load_rubric(ps)
    src = json_dir(ps, a.dir)
    docs = graded(src)
    if not docs:
        sys.exit("no graded copies (Gnn.json) in %s: run it after a grading pass, or say where with --dir"
                 % os.path.relpath(src, ps))
    groups = groups_of(ps)
    passmark = a.aprobado if a.aprobado is not None else top / 2
    # earlier flags count too: the first pass, and every row a person already decided
    was_flagged = {c for c, d in docs.items() if flagged(d)}
    p1 = os.path.join(ps, "correccion", "pasada1")
    if os.path.normcase(os.path.abspath(p1)) != os.path.normcase(os.path.abspath(src)):
        was_flagged |= {c for c, d in graded(p1).items() if flagged(d)}
    logp = os.path.join(ps, "correccion", "revision_ta_log.csv")
    if os.path.exists(logp):
        was_flagged |= {(r.get("codigo") or "").strip() for r in read_table(logp)}
    reasons = {}         # (code, check) -> [reason]
    pages = {}           # (code, check) -> page to open

    def add(code, cid, why, page=None):
        reasons.setdefault((code, cid), [])
        if why not in reasons[(code, cid)]:
            reasons[(code, cid)].append(why)
        if page and not pages.get((code, cid)):
            pages[(code, cid)] = page

    # 1. pre-check against grade
    pre_dir = os.path.join(ps, "correccion", "prechequeo")
    covered, n_pre = 0, 0
    for code, d in docs.items():
        f = os.path.join(pre_dir, code + ".json")
        if not os.path.exists(f):
            continue
        covered += 1
        with open(f, encoding="utf-8") as fh:
            pre = json.load(fh)
        for cid, why, page in precheck_disagreements(pre, d, specs):
            add(code, cid, why, page)
            n_pre += 1
    has_numbers = any(specs[c].get("numerico") for c in order)
    # 2. one example per check and failure code
    n_ex, seen = 0, set()
    for code, d in docs.items():
        for c in d.get("checks", []):
            if c.get("id") not in specs:
                continue
            label = (c.get("fallo") or "").strip().upper() or "score %s" % fmt(float(c.get("puntos") or 0))
            if (c["id"], label) in seen:
                continue
            seen.add((c["id"], label))
            used = sum(1 for x in docs.values() for y in x.get("checks", []) if y.get("id") == c["id"]
                       and ((y.get("fallo") or "").strip().upper() or "score %s" % fmt(float(y.get("puntos") or 0))) == label)
            add(code, c["id"], "EJEMPLO: first copy with %s %s (%d of %d copies)" % (c["id"], label, used, len(docs)))
            n_ex += 1
    # 3. a seeded random sample of the copies never flagged
    clean = sorted(c for c in docs if c not in was_flagged)
    k = min(len(clean), sample_size(len(docs)))
    drawn = sorted(random.Random(a.semilla).sample(clean, k)) if k else []
    for code in drawn:
        for c in docs[code].get("checks", []):
            add(code, c["id"], "MUESTRA: random copy with no flag (seed %d, %d of %d unflagged)" % (a.semilla, k, len(clean)))
    # 4. near the pass mark
    notes = {}
    for np_ in (os.path.join(src, "notas.csv"),):
        if os.path.exists(np_):
            notes = {r.get("codigo", ""): number(r.get("nota_final", "")) for r in read_table(np_)}
    near = []
    for code, d in docs.items():
        g = notes.get(code)
        g = total(d, block_of) if g is None else g
        if abs(g - passmark) <= a.margen + 1e-9:
            near.append(code)
            for c in d.get("checks", []):
                add(code, c["id"], "APROBADO: grade %s, within %s of the pass mark %s" % (fmt(round(g, 4)), fmt(a.margen), fmt(passmark)))
    # the table, in code and rubric order
    rows = []
    rank = {cid: i for i, cid in enumerate(order)}
    for code, cid in sorted(reasons, key=lambda k: (k[0], rank.get(k[1], 999))):
        d = docs[code]
        c = next(x for x in d["checks"] if x.get("id") == cid)
        spec = specs[cid]
        page = pages.get((code, cid)) or c.get("pagina") or ((c.get("paginas") or [None])[0])
        rows.append({"grupo": groups.get(code, ""), "codigo": code, "check": cid, "max": fmt(spec["max"]),
                     "valores": " / ".join(fmt(v) for v in spec.get("valores", [])),
                     "ahora": fmt(float(c.get("puntos") or 0)), "fallo_ahora": c.get("fallo", ""),
                     "comentario_ahora": (c.get("detalle") or c.get("comentario") or "").strip(),
                     "motivo": " | ".join(reasons[(code, cid)]), "archivo": "anonimizadas/%s.pdf" % code,
                     "pagina": page or "", "evidencia": str(c.get("evidencia", ""))[:300],
                     "decision": "", "fallo": "", "comentario": ""})
    dest = a.salida or os.path.join(ps, "correccion", "revision", "auditoria.csv")
    write_table(dest, rows, COLUMNS)
    copies = sorted({r["codigo"] for r in rows})
    pre_codes = sorted({c for (c, k), w in reasons.items() if any(x.startswith("PRECHEQUEO") for x in w)})
    print("Audit list: %s, %d row(s) in %d of %d graded copies (from %s)"
          % (os.path.relpath(dest, ps), len(rows), len(copies), len(docs), os.path.relpath(src, ps)))
    if has_numbers:
        print("  pre-check against grade: %d disagreement(s) in %d copies%s" % (
            n_pre, len(pre_codes), (": " + " ".join(pre_codes)) if pre_codes else ""))
        if covered < len(docs):
            print("  the pre-check covers %d of %d copies: run python -I ../../tools/prechequeo.py . for the rest, "
                  "then this again" % (covered, len(docs)))
    else:
        print("  pre-check against grade: the rubric has no \"numerico\" entries, nothing to compare")
    print("  one example per check and failure code: %d row(s)" % n_ex)
    print("  random sample of unflagged copies (seed %d): %d of %d%s" % (
        a.semilla, k, len(clean), (": " + " ".join(drawn)) if drawn else ""))
    print("  within %s of the pass mark %s: %d copies%s" % (fmt(a.margen), fmt(passmark), len(near),
                                                         (": " + " ".join(sorted(near))) if near else ""))
    print("Open each row's page (archivo, pagina), or render them all: python -I ../../tools/recortes.py . "
          "--desde-tabla %s" % os.path.relpath(dest, ps))
    print("Write decision (ok, or the right score) in each row, then: python -I ../../tools/revision_ta.py aplicar . %s%s"
          % (os.path.relpath(dest, ps), (" --dir %s" % a.dir) if a.dir else ""))


if __name__ == "__main__":
    main()
