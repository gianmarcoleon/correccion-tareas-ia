"""Picks the 8-10 copies for the pilot grading: a spread of what the real run will meet.

Usage, from the task folder (tareas/<name>):
  python -I ../../tools/piloto.py .               9 copies
  python -I ../../tools/piloto.py . --n 10
  python -I ../../tools/piloto.py . --excluir G04 G11    leave these out (e.g. a copy already seen)
  python -I ../../tools/piloto.py aprobar .        record that the TA approved the pilot
  python -I ../../tools/piloto.py aprobar . --codigos G03 G07 ...   the same, naming the pilot copies
                                                   (default: the codes of correccion/piloto.txt)

Looks only at anonimizadas/: pages, typed text, share of each page covered by pictures
and seminar group. It picks the copy with the most typed text, the one with the least,
the one most covered by pictures and the longest, then adds copies far from those already
chosen, preferring groups not yet represented. The same folder always gives the same
pilot. Writes correccion/piloto.txt (code, group, why) and prints the codes. With the rubric's
"seminarios", copies with no group are listed (they are left out, never silently).

The approval. Once the pilot is graded, calibrated and approved by the TA (guide, step 4), the
session runs "piloto.py aprobar ." with the TA's yes. It writes correccion/piloto_aprobado.json
(fecha, codigos, rubrica_sha256: the date, the pilot's codes, a fingerprint of rubrica.json).
Without that file estado.py --lote gives only the pilot's own copies and refuses the rest of the
class, and arranque.py says the pilot is still to approve. If rubrica.json changes after the
approval, estado.py and arranque.py say so: after the pilot, changes are general rulings with a
date. To withdraw an approval, delete the file (and say why in correccion/decisiones.md).
"""
import hashlib
import json
import math
import os
import site
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
sys.path.append(site.getusersitepackages())
import espacio
import fitz  # PyMuPDF
import tablas

APPROVAL = Path("correccion") / "piloto_aprobado.json"


def rubric_hash(P):
    f = Path(P) / "rubrica.json"
    return hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else ""


def pilot_codes(P):
    """The codes of correccion/piloto.txt, in order; [] if there is none."""
    f = Path(P) / "correccion" / "piloto.txt"
    if not f.exists():
        return []
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        c = line.split("\t", 1)[0].strip()
        if tablas.CODE.fullmatch(c):
            out.append(c)
    return out


def approval(P):
    """The approval record ({fecha, codigos, rubrica_sha256}), or None if the pilot is not approved
    (no file, or a file that is not a valid record)."""
    f = Path(P) / APPROVAL
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) and d.get("fecha") else None


def rubric_changed(P, rec):
    """True if rubrica.json is not the one the pilot was approved with."""
    return bool(rec and rec.get("rubrica_sha256") and rec["rubrica_sha256"] != rubric_hash(P))


def approve(P, args):
    codes = []
    while args:
        a = args.pop(0)
        if a == "--codigos":
            while args and not args[0].startswith("--"):
                codes.append(args.pop(0).upper())
    codes = codes or pilot_codes(P)
    if not codes:
        sys.exit("no pilot to approve: pick it first (piloto.py .), or name its copies with --codigos")
    bad = [c for c in codes if not tablas.CODE.fullmatch(c)]
    if bad:
        sys.exit("not a code: %s" % " ".join(bad))
    if not (P / "rubrica.json").exists():
        sys.exit("rubrica.json is missing: the pilot is approved with a rubric")
    missing = [c for c in codes if not (P / "anonimizadas" / ("%s.pdf" % c)).exists()]
    if missing:
        sys.exit("not coded copies of this task: %s" % " ".join(missing))
    ungraded = [c for c in codes if not (P / "correccion" / "pasada1" / ("%s.json" % c)).exists()]
    rec = {"fecha": time.strftime("%Y-%m-%d %H:%M"), "codigos": sorted(codes, key=tablas.code_order),
           "rubrica_sha256": rubric_hash(P)}
    old = approval(P)
    (P / "correccion").mkdir(exist_ok=True)
    (P / APPROVAL).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print("PILOT APPROVED (%s): %s. Written to %s; the rest of the class can be graded now "
          "(estado.py . --lote N). From now on the rubric and the rulings are frozen: later changes are "
          "general rulings with a date." % (rec["fecha"], " ".join(rec["codigos"]), APPROVAL.as_posix()))
    if old:
        print("(it replaces the approval of %s)" % old.get("fecha"))
    if ungraded:
        print("warning: %d pilot copies have no first-pass file yet (%s): a pilot is approved once it is "
              "graded and calibrated" % (len(ungraded), " ".join(ungraded)))


def features(pdf):
    with fitz.open(pdf) as doc:
        chars, share = 0, 0.0
        for page in doc:
            area = abs(page.rect)
            chars += len(page.get_text().strip())
            cover = 0.0
            for info in page.get_image_info():
                r = fitz.Rect(info["bbox"]) & page.rect
                if not r.is_empty and abs(r) >= 0.05 * area:
                    cover += abs(r)
            share += min(cover / area, 1.0)
        return {"paginas": len(doc), "texto": chars, "imagenes": share / max(len(doc), 1)}


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if args else 2)
    if args[0] == "aprobar":
        espacio.check_options(args[1:], lists=("--codigos",))
        if len(args) < 2 or args[1].startswith("--"):
            sys.exit("usage: piloto.py aprobar . [--codigos G01 G02 ...]")
        return approve(Path(args[1]), args[2:])
    espacio.check_options(args, values=("--n",), lists=("--excluir",))
    P = Path(args.pop(0))
    n, skip = 9, set()
    while args:
        a = args.pop(0)
        if a == "--n":
            try:
                n = int(args.pop(0))
            except ValueError:
                sys.exit("--n needs a whole number")
        elif a == "--excluir":
            while args and not args[0].startswith("--"):
                skip.add(args.pop(0).upper())
    src = P / "anonimizadas"
    groups = tablas.read_groups(str(P))
    seminars = tuple((json.loads((P / "rubrica.json").read_text(encoding="utf-8")).get("seminarios") or ())) \
        if (P / "rubrica.json").exists() else ()
    codes = sorted((p.stem for p in src.glob("G*.pdf") if p.stem not in skip), key=tablas.code_order)
    if seminars:
        lost = tablas.without_group(groups, codes, seminars)
        if lost:
            print("left out, no group (the rubric's seminarios need one): %s. Give each its group in "
                  "anonimizadas/grupos.csv" % " ".join(lost))
        codes = [c for c in codes if groups.get(c, "").startswith(seminars)]
    feat = {c: features(src / f"{c}.pdf") for c in codes}
    if len(codes) <= n:
        chosen = {c: "all copies" for c in codes}
    else:
        def vec(c):
            f = feat[c]
            return (math.log1p(f["texto"]), f["imagenes"], f["paginas"])
        cols = list(zip(*[vec(c) for c in codes]))
        mean = [sum(x) / len(x) for x in cols]
        sd = [max((sum((v - m) ** 2 for v in x) / len(x)) ** 0.5, 1e-9) for x, m in zip(cols, mean)]
        z = {c: tuple((v - m) / s for v, m, s in zip(vec(c), mean, sd)) for c in codes}
        chosen = {}
        for why, key in (("most typed text", lambda c: feat[c]["texto"]),
                         ("least typed text", lambda c: -feat[c]["texto"]),
                         ("most covered by pictures", lambda c: feat[c]["imagenes"]),
                         ("longest", lambda c: feat[c]["paginas"])):
            best = max((c for c in codes if c not in chosen), key=lambda c: (key(c), tablas.code_order(c)))
            chosen[best] = why
        dist = lambda a, b: math.dist(z[a], z[b])
        while len(chosen) < n:
            def gain(c):
                d = min(dist(c, s) for s in chosen)
                new_group = groups.get(c) and groups[c] not in {groups.get(s) for s in chosen}
                return (d + (0.75 if new_group else 0), tablas.code_order(c))
            best = max((c for c in codes if c not in chosen), key=gain)
            chosen[best] = "spread" + (" (new group)" if groups.get(best) not in {groups.get(s) for s in chosen} else "")
    rows = ["%s\t%s\tpages %d, typed characters %d, pictures %d%% of a page\t%s" % (
        c, groups.get(c, "-"), feat[c]["paginas"], feat[c]["texto"], round(100 * feat[c]["imagenes"]), chosen[c])
        for c in sorted(chosen, key=tablas.code_order)]
    (P / "correccion").mkdir(exist_ok=True)
    (P / "correccion" / "piloto.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("\n".join(rows))
    print("PILOT: " + " ".join(sorted(chosen, key=tablas.code_order)))
    if approval(P):
        print("note: a pilot was already approved (%s); this new list does not change that record" % APPROVAL.as_posix())


if __name__ == "__main__":
    espacio.guard(main)
