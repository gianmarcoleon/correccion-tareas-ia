"""
Turn group labels written as letters ("101A", "12345-Seminar 101, 101A") into the labels every
other tool uses ("S101 G1"), in the class list and in the grading worksheet.

    cd "tareas/<name>" && python -I ../../tools/hoja_grupos.py . [--mapa letras.csv] [--write]

Some courses name their groups with a letter instead of a number: the Grupo (Group) column of
Moodle's grading worksheet says 101A, 101B… and the class list says "12345-Seminar 101, 101A".
Every tool here expects "S101 G1". With no option the script applies the rule A = G1, B = G2,
C = G3… inside each seminar. That rule is an assumption: confirm it with the user before you
use it (item "Mapping" of politicas.md). If the course numbers its groups another way, give the
real mapping in a file:

    --mapa letras.csv    columns: letra (101A), grupo (S101 G3). Letters not listed use the rule.

When. Run it at step 0, as soon as the class list (estudiantes/roster.csv) is in and before the
submissions are brought in: the anonymizer stops when none of the class list's groups is written
like S101 G1. The worksheet is not there yet then, so only the class list is converted. Run it
again at step 8, once estudiantes/hoja_calificaciones.csv is in: the class list, already
converted, is left as it is, and the worksheet is converted with the same rule (and --mapa, if
one was used).

Without --write it prints the mapping it would apply, one line per group, and changes nothing.
With --write it keeps the originals (hoja_calificaciones_original_letras.csv,
roster_original_letras.csv; roster.csv also gets a column Grupos_original, or Groups_original),
rewrites only the Grupo field of each worksheet row and leaves every other byte as it was (its
encoding, BOM and delimiter too). It also writes the mapping it applied to
estudiantes/letras_grupos.csv (letra, grupo), so that the anonymizer turns a Moodle download
folder named "101A_…" into the same S101 G1. Rows that say "No perteneces a ningún grupo…"
("Not a member of any group…") and labels already in the form S101 G1 stay as they are. Moodle's
column titles are read in Spanish or English (tools/curso.py); tested only in Spanish. The files
may be UTF-8 or cp1252 (saved again by Excel), with ',' or ';'.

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
import espacio
import tablas

sys.stdout.reconfigure(encoding="utf-8")

LETTER = re.compile(r"\b(\d{3})\s*([A-Za-z])\b")
DONE = re.compile(r"\bS\d{3}\s*G\s*\d+\b", re.IGNORECASE)
MAP_FILE = "letras_grupos.csv"      # estudiantes/: the mapping applied, for the anonymizer


def quote(f, delim=","):
    """Moodle's convention: quote a field that holds the delimiter, a quote, a space or a line break."""
    if f and any(ch in f for ch in delim + '"\r\n '):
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


def letter_key(value):
    """'101A' for a value written with a letter ('12345-Seminar 101, 101a'), or None."""
    m = LETTER.search(value or "")
    return (m.group(1) + m.group(2)).upper() if m else None


def convert(value, mapa):
    """The new label for a group value written with a letter, or None if it is not one."""
    if DONE.search(value or ""):
        return None
    key = letter_key(value)
    if not key:
        return None
    if key in mapa:
        return mapa[key]
    return "S%s G%d" % (key[:3], ord(key[3]) - 64)


def fields_of(rec, delim):
    return next(csv.reader(io.StringIO(rec), delimiter=delim), [])


def worksheet(hoja, mapa, used):
    """The worksheet's records with Grupo converted, its (encoding, BOM), and whether it can be
    written back byte for byte. Prints the mapping, labels and counts only."""
    text, enc, bom, delim = tablas.read_text(hoja)
    recs = records(text)
    header = fields_of(recs[0], delim)
    if not curso.column(header, "Grupo"):
        sys.exit("the worksheet has no Grupo (Group) column")
    gi = header.index(curso.column(header, "Grupo"))
    counts, out, same = {}, [], 0
    for rec in recs:
        fields = fields_of(rec, delim)
        nl = rec[len(rec.rstrip("\r\n")):]
        if rec is not recs[0] and len(fields) > gi:
            new = convert(fields[gi], mapa)
            if new:
                key = (letter_key(fields[gi]), new)
                counts[key] = counts.get(key, 0) + 1
                used[key[0]] = new
                fields[gi] = new
                out.append(delim.join(quote(f, delim) for f in fields) + nl)
                continue
        out.append(rec)
        same += 1
    # re-emitting must reproduce Moodle's own quoting, or the changed rows could differ in more than Grupo
    test = [r for r in recs[1:] if len(fields_of(r, delim)) > gi]
    drift = sum(delim.join(quote(f, delim) for f in fields_of(r, delim)) + r[len(r.rstrip("\r\n")):] != r
                for r in test)
    print("worksheet: %d rows with a letter group, %d left as they were" % (sum(counts.values()), same - 1))
    for (a, b), n in sorted(counts.items()):
        print("  %-8s -> %-9s %d student(s)" % (a, b, n))
    vals = {f[gi] for f in (fields_of(x, delim) for x in out[1:]) if len(f) > gi}
    left = sorted(v for v in vals if v and not DONE.search(v))
    others = [x for x in left if not x.lower().startswith(("no perteneces", "not a member"))]
    print("labels still not in the form S101 G1: %s" % (", ".join(others) or "none"))
    if drift:
        print("the quoting of %d unchanged row(s) would change when rewritten: not writing" % drift)
    return out, enc, bom, not drift


def class_list(roster, mapa, used):
    """(fields, rows, encoding, delimiter) of the class list with Grupos converted, or None when
    there is nothing to convert. Prints the mapping, labels and counts only."""
    text, enc, _, delim = tablas.read_text(roster)
    rr = csv.DictReader(io.StringIO(text, newline=""), delimiter=delim)
    fields = [(t or "").strip() for t in (rr.fieldnames or [])]
    rr.fieldnames = fields
    rows = list(rr)
    gcol = curso.column(fields, "Grupos")              # "Grupos", or "Groups" from Moodle in English
    if not gcol or gcol + "_original" in fields:
        print("class list: nothing to do (no Grupos / Groups column, or already converted)")
        return None
    counts = {}
    for r in rows:
        r[gcol + "_original"] = r.get(gcol) or ""
        new = convert(r.get(gcol), mapa)
        if new:
            key = (letter_key(r[gcol]), new)
            counts[key] = counts.get(key, 0) + 1
            used[key[0]] = new
            r[gcol] = new
    print("class list: %d rows with a letter group" % sum(counts.values()))
    for (a, b), n in sorted(counts.items()):
        print("  %-8s -> %-9s %d student(s)" % (a, b, n))
    if not counts:
        return None
    return fields + [gcol + "_original"], rows, enc, delim


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        print(__doc__)
        sys.exit(0 if args and args[0] in ("-h", "--help") else 2)
    espacio.check_options(args, flags=("--write",), values=("--mapa",))
    ps, write = args[0], "--write" in args
    mapa = {}
    if "--mapa" in args:
        for r in tablas.read_rows(args[args.index("--mapa") + 1], ("letra", "grupo"), "--mapa"):
            mapa[(r.get("letra") or "").strip().upper()] = (r.get("grupo") or "").strip()
        bad = sorted(k for k, v in mapa.items() if k and not DONE.fullmatch(v))
        if bad:
            sys.exit("--mapa: the grupo of %s is not written like S101 G1" % ", ".join(bad))
    est = os.path.join(ps, "estudiantes")
    hoja, roster = os.path.join(est, "hoja_calificaciones.csv"), os.path.join(est, "roster.csv")
    if not os.path.exists(hoja) and not os.path.exists(roster):
        sys.exit("neither the class list (estudiantes/roster.csv) nor the worksheet "
                 "(estudiantes/hoja_calificaciones.csv) is there yet: put the class list in first "
                 "(ARRANQUE.md says how)")
    used = {}                                   # letter label -> new label, for letras_grupos.csv

    sheet = None
    if os.path.exists(hoja):
        sheet = worksheet(hoja, mapa, used)
        if not sheet[3]:
            write = False
    else:
        print("worksheet: not there yet (it comes at step 8); only the class list now. Run this again at "
              "step 8, once estudiantes/hoja_calificaciones.csv is in.")
    rl = None
    if os.path.exists(roster):
        rl = class_list(roster, mapa, used)
    else:
        print("class list: estudiantes/roster.csv is missing, so the roster is not changed")

    if not write:
        print("\ndry run: nothing written (add --write). The rule is A = G1, B = G2… unless --mapa says otherwise.")
        return
    kept = []
    if sheet is not None:
        out, enc, bom, _ = sheet
        keep = os.path.join(est, "hoja_calificaciones_original_letras.csv")
        if not os.path.exists(keep):
            shutil.copyfile(hoja, keep)
        with open(hoja, "wb") as fh:
            fh.write((b"\xef\xbb\xbf" if bom else b"") + "".join(out).encode(enc))
        kept.append("hoja_calificaciones_original_letras.csv")
    if rl is not None:
        fields, rows, enc, delim = rl
        shutil.copyfile(roster, os.path.join(est, "roster_original_letras.csv"))
        with open(roster, "w", encoding="utf-8-sig" if enc == "utf-8" else enc, newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, delimiter=delim, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        kept.append("roster_original_letras.csv")
    if used:
        path = os.path.join(est, MAP_FILE)
        old = ({r["letra"].strip().upper(): r["grupo"].strip() for r in tablas.read_rows(path, ("letra", "grupo"))}
               if os.path.exists(path) else {})
        old.update(used)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["letra", "grupo"])
            w.writerows(sorted(old.items()))
    print("\nwritten. Originals kept as %s.%s" % (" and ".join(kept) or "nothing (nothing to convert)",
          " The mapping applied is in estudiantes/%s." % MAP_FILE if used else ""))


if __name__ == "__main__":
    espacio.guard(main)           # never a message that could carry a name
