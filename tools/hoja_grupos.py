"""
Turn group labels written as letters ("101A", "12345-Seminar 101, 101A") into the labels every
other tool uses ("S101 G1"), in the grading worksheet and in the class list.

    python -I ../../tools/hoja_grupos.py <task folder> [--mapa letras.csv] [--write]

Some courses name their groups with a letter instead of a number: the Grupo (Group) column of
Moodle's grading worksheet says 101A, 101B… and the class list says "12345-Seminar 101, 101A".
Every tool here expects "S101 G1". With no option the script applies the rule A = G1, B = G2,
C = G3… inside each seminar. That rule is an assumption: confirm it with the professor before you
use it (the guide's start-up message asks for it). If the course numbers its groups another way,
give the real mapping in a file:

    --mapa letras.csv    columns: letra (101A), grupo (S101 G3). Letters not listed use the rule.

Reads estudiantes/hoja_calificaciones.csv and estudiantes/roster.csv. Without --write it prints
the mapping it would apply, one line per group, and changes nothing. With --write it keeps the
originals (hoja_calificaciones_original_letras.csv; roster.csv gets a column Grupos_original, or Groups_original),
rewrites only the Grupo field of each worksheet row, and leaves every other byte as it was.
Rows that say "No perteneces a ningún grupo…" ("Not a member of any group…") and labels already in
the form S101 G1 stay as they are. Moodle's column titles are read in Spanish or English
(tools/curso.py); tested only in Spanish.

It prints only group labels and counts, never names or ids, also when something fails.
"""
import csv
import io
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
import curso

sys.stdout.reconfigure(encoding="utf-8")

LETTER = re.compile(r"\b(\d{3})\s*([A-Za-z])\b")
DONE = re.compile(r"\bS\d{3}\s*G\s*\d+\b", re.IGNORECASE)


def quote(f):
    """Moodle's convention: quote a field that holds a comma, a quote, a space or a line break."""
    if f and any(ch in f for ch in ',"\r\n '):
        return '"' + f.replace('"', '""') + '"'
    return f


def records(text):
    """Split a CSV text into its raw records (a quoted field may span several lines)."""
    out, cur = [], ""
    for line in text.splitlines(keepends=True):
        cur += line
        if cur.count('"') % 2 == 0:
            out.append(cur)
            cur = ""
    if cur:
        out.append(cur)
    return out


def convert(value, mapa):
    """The new label for a group value written with a letter, or None if it is not one."""
    if DONE.search(value or ""):
        return None
    m = LETTER.search(value or "")
    if not m:
        return None
    key = (m.group(1) + m.group(2)).upper()
    if key in mapa:
        return mapa[key]
    return "S%s G%d" % (m.group(1), ord(m.group(2).upper()) - 64)


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        sys.exit(__doc__)
    ps, write = args[0], "--write" in args
    mapa = {}
    if "--mapa" in args:
        with open(args[args.index("--mapa") + 1], encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                mapa[(r.get("letra") or "").strip().upper()] = (r.get("grupo") or "").strip()
    est = os.path.join(ps, "estudiantes")
    hoja, roster = os.path.join(est, "hoja_calificaciones.csv"), os.path.join(est, "roster.csv")
    if not os.path.exists(hoja):
        sys.exit("estudiantes/hoja_calificaciones.csv is missing: download it from the assignment "
                 "(\"Descargar hoja de calificaciones\" / \"Download grading worksheet\") first")

    # ---- the worksheet
    raw = open(hoja, "rb").read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    recs = records(text)
    header = next(csv.reader(io.StringIO(recs[0])))
    if not curso.column(header, "Grupo"):
        sys.exit("the worksheet has no Grupo (Group) column")
    gi = header.index(curso.column(header, "Grupo"))
    counts, out, same = {}, [], 0
    for rec in recs:
        fields = next(csv.reader(io.StringIO(rec)), [])
        nl = rec[len(rec.rstrip("\r\n")):]
        if rec is not recs[0] and len(fields) > gi:
            new = convert(fields[gi], mapa)
            if new:
                key = (fields[gi].strip(), new)
                counts[key] = counts.get(key, 0) + 1
                fields[gi] = new
                rec = ",".join(quote(f) for f in fields) + nl
                out.append(rec)
                continue
        out.append(rec)
        same += 1
    # re-emitting must reproduce Moodle's own quoting, or the changed rows could differ in more than Grupo
    test = [r for r in recs[1:] if len(next(csv.reader(io.StringIO(r)), [])) > gi]
    drift = sum(",".join(quote(f) for f in next(csv.reader(io.StringIO(r)))) + r[len(r.rstrip("\r\n")):] != r
                for r in test)
    print("worksheet: %d rows with a letter group, %d left as they were" % (sum(counts.values()), same - 1))
    for (a, b), n in sorted(counts.items()):
        print("  %-8s -> %-9s %d student(s)" % (a, b, n))
    vals = set()
    for x in out[1:]:
        f = next(csv.reader(io.StringIO(x)), [])
        if len(f) > gi:
            vals.add(f[gi])
    left = sorted(v for v in vals if v and not DONE.search(v))
    others = [x for x in left if not x.lower().startswith(("no perteneces", "not a member"))]
    print("labels still not in the form S101 G1: %s" % (", ".join(others) or "none"))
    if drift:
        print("the quoting of %d unchanged row(s) would change when rewritten: not writing" % drift)
        write = False
    mixed = {}
    for (a, b) in counts:
        mixed.setdefault(a, set()).add(b)

    # ---- the class list
    rcount = 0
    rrows = None
    if os.path.exists(roster):
        with open(roster, encoding="utf-8-sig", newline="") as fh:
            rr = csv.DictReader(fh)
            rfields, rrows = list(rr.fieldnames or []), list(rr)
        gcol = curso.column(rfields, "Grupos")              # "Grupos", or "Groups" from Moodle in English
        if gcol and gcol + "_original" not in rfields:
            for r in rrows:
                new = convert(r.get(gcol), mapa)
                if new:
                    r[gcol + "_original"] = r[gcol]
                    r[gcol] = new
                    rcount += 1
                else:
                    r[gcol + "_original"] = r[gcol]
            rfields.append(gcol + "_original")
            print("class list: %d rows with a letter group" % rcount)
        else:
            rrows = None
            print("class list: nothing to do (no Grupos / Groups column, or already converted)")
    else:
        print("class list: estudiantes/roster.csv is missing, so the roster is not changed")

    if not write:
        print("\ndry run: nothing written (add --write). The rule is A = G1, B = G2… unless --mapa says otherwise.")
        return
    keep = os.path.join(est, "hoja_calificaciones_original_letras.csv")
    if not os.path.exists(keep):
        shutil.copyfile(hoja, keep)
    with open(hoja, "wb") as fh:
        fh.write((b"\xef\xbb\xbf" if bom else b"") + "".join(out).encode("utf-8"))
    if rrows is not None:
        shutil.copyfile(roster, os.path.join(est, "roster_original_letras.csv"))
        with open(roster, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=rfields)
            w.writeheader()
            w.writerows(rrows)
    print("\nwritten. Originals kept as hoja_calificaciones_original_letras.csv and roster_original_letras.csv.")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        print("failed: %s" % type(e).__name__)      # never a message that could carry a name
        sys.exit(1)
