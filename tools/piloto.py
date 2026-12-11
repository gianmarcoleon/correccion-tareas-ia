"""Picks the 8-10 copies for the pilot grading: a spread of what the real run will meet.

Usage, from the task folder (tareas/<name>):
  python -I ../../tools/piloto.py .               9 copies
  python -I ../../tools/piloto.py . --n 10
  python -I ../../tools/piloto.py . --excluir G04 G11    leave these out (e.g. a copy already seen)

Looks only at anonimizadas/: pages, typed text, share of each page covered by pictures
and seminar group. It picks the copy with the most typed text, the one with the least,
the one most covered by pictures and the longest, then adds copies far from those already
chosen, preferring groups not yet represented. The same folder always gives the same
pilot. Writes correccion/piloto.txt (code, group, why) and prints the codes.
"""
import csv
import math
import site
import sys
from pathlib import Path

sys.path.append(site.getusersitepackages())
import fitz  # PyMuPDF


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
        sys.exit(__doc__)
    P = Path(args.pop(0))
    n, skip = 9, set()
    while args:
        a = args.pop(0)
        if a == "--n":
            n = int(args.pop(0))
        elif a == "--excluir":
            while args and not args[0].startswith("--"):
                skip.add(args.pop(0))
    src = P / "anonimizadas"
    groups = {}
    if (src / "grupos.csv").exists():
        with open(src / "grupos.csv", encoding="utf-8", newline="") as fh:
            groups = {r["codigo"]: r["grupo"] for r in csv.DictReader(fh)}
    import json
    seminars = tuple((json.loads((P / "rubrica.json").read_text(encoding="utf-8")).get("seminarios") or ())) \
        if (P / "rubrica.json").exists() else ()
    codes = [p.stem for p in sorted(src.glob("G*.pdf")) if p.stem not in skip]
    if seminars:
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
            best = max((c for c in codes if c not in chosen), key=lambda c: (key(c), c))
            chosen[best] = why
        dist = lambda a, b: math.dist(z[a], z[b])
        while len(chosen) < n:
            def gain(c):
                d = min(dist(c, s) for s in chosen)
                new_group = groups.get(c) and groups[c] not in {groups.get(s) for s in chosen}
                return (d + (0.75 if new_group else 0), c)
            best = max((c for c in codes if c not in chosen), key=gain)
            chosen[best] = "spread" + (" (new group)" if groups.get(best) not in {groups.get(s) for s in chosen} else "")
    rows = ["%s\t%s\tpages %d, typed characters %d, pictures %d%% of a page\t%s" % (
        c, groups.get(c, "-"), feat[c]["paginas"], feat[c]["texto"], round(100 * feat[c]["imagenes"]), chosen[c])
        for c in sorted(chosen)]
    (P / "correccion").mkdir(exist_ok=True)
    (P / "correccion" / "piloto.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("\n".join(rows))
    print("PILOT: " + " ".join(sorted(chosen)))


if __name__ == "__main__":
    main()
