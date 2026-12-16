r"""
Moodle integration: prepare the grades and the commented PDFs for upload to a Moodle
assignment, matching students by their seminar group, without anyone reading their names.

    cd "tareas/<name>" && python -I ../../tools/moodle.py . --grupos [grupos_moodle.txt] [--write]
    cd "tareas/<name>" && python -I ../../tools/moodle.py . --individual [--write]
    options: --prueba "S101 G1"   the group for the test ZIP (default: the first graded one)
             --escalar            the assignment's maximum grade is not the rubric's (say 100 against
                                  10): write the grades on the assignment's scale. Without it a
                                  different maximum stops the write
             --sin-pdf            leave out of the ZIPs the groups whose commented PDF is missing
                                  (their grade still goes in the worksheet); without it, a
                                  missing PDF stops the write
             --moodle-zip <file>  a "Descargar todas las entregas (Download all submissions)" ZIP,
                                  to cross-check the group ids
    An unknown option is refused. The exit status is 1 whenever it reports a problem, a dry run
    included, so a script that runs it stops there.

Decimal separator. The grades go into the worksheet with the separator the worksheet itself
uses: curso.json "moodle_decimal" ("," or ".") if set; otherwise the one in its existing grades
and maximum grades (10,00 or 10.00); otherwise the language of its column titles (Spanish or
Catalan ",", English "."). It prints which one and why. Moodle reads the grades by the site's
language, so before uploading the whole worksheet, upload the test group first and check that
Moodle shows its grade right (8,5 and not 85).

Tested with Moodle in Spanish, on group assignments. The English column titles are accepted as
aliases (see tools/curso.py) but have not been tested on a real course; --individual has not been
tried on a real course either.

What it reads
  correccion/notas.csv        columns grupo, nota_final and one column per rubric block (its id).
                              A group on two rows (two codes) stops it: their grades would mix.
  correccion/tardias.csv      the late groups, graded at half marks: one column, grupo (with none, only
                              the header). Required.
  correccion/mitad.csv        optional: groups that keep half of their grade (e.g. for copying),
                              columns grupo, mensaje
  rubrica.json                the blocks' weights (peso) and the checks' maxima, to work every grade
                              out again: a late group's grade is half its full grade, so a row
                              halved by hand in notas.csv is never halved twice
  final/<S101_G5>_comentado.pdf   the commented originals (notas_a_originales.py)
  estudiantes/hoja_calificaciones.csv
      Moodle's offline grading worksheet: the assignment's "Descargar hoja de calificaciones
      (Download grading worksheet)", with the feedback type "Offline grading worksheet" enabled
      in the assignment's settings. UTF-8 (with or without BOM) or cp1252. Columns it
      needs, in Spanish or English:
        Identificador (Identifier)          "Participante 123456": the digits are the participant id
        Nombre completo (Full name)         only for the folder names of --individual
        Estado (Status)                     a value with "retrasada" / "late" marks a late submission
        Grupo (Group)                       the student's group, "S101 G1" (hoja_grupos.py converts
                                            other forms); a row whose group is in no graded seminar,
                                            or in two graded groups, is not touched
        Calificación (Grade)                the only cell it fills
        La calificación puede ser cambiada (Grade can be changed)
                                            rows not "Sí"/"Yes" are left as they are (locked)
      Optional: Calificación máxima (Maximum Grade). Its value must be one and the same in every
      row and equal the rubric's total (normally 10). If it differs, nothing is written unless
      --escalar is given, which multiplies every grade by maximum / rubric total.
  estudiantes/grupos_moodle.txt, written by the anonymizer from the folder names of Moodle's
      download (step 1), is read first; then the file given to --grupos, or else grupos_moodle.txt
      in the task folder. Both are merged: an id that disagrees stops the write.
  grupos_moodle.txt (--grupos)
      any text with one group per line: the label "S101 G1" and Moodle's group id, a number of
      5 or more digits, written as value="…", data-value="…" or data-groupid="…" (the <option>
      lines of a group selector in the course, copied from the page
      source), as ?group=… or groupid=… in a link, or at the start of the line followed by a
      comma, semicolon or tab ("102758,S101 G1"), or after the label ("S101 G1,102758"). Nothing is written if a graded group has no id,
      two ids, or an id shared with another group. A group with another name in Moodle (101A,
      say) is read under the label hoja_grupos.py gave it (estudiantes/mapa_grupos.csv).
  --moodle-zip: Moodle's own download; the group id is the number in each top folder's name,
      "S101 G1_102758_assignsubmission_file". Its local headers are read directly, so a download
      Moodle cut short still works.

What it writes (with --write; without it, it only checks and prints counts), in final/moodle/:
  calificaciones.csv           the worksheet with Calificación (Grade) filled, unrounded with a
                               decimal comma (9,6875), for every student of a graded group whose
                               grade can be changed. The headers and every other byte stay as they
                               were, so it goes back with "Upload grading worksheet".
  retroalimentacion_1.zip, …   the PDFs for "Subir múltiples archivos de retroalimentación en un
                               ZIP (Upload multiple feedback files in a zip)". Each ZIP is kept 4%
                               under Moodle's upload limit (moodle_zip_limit_mb in curso.json,
                               default 500 MB: ZIPs of at most 480 MB); a group is never split
                               across two ZIPs, and a group alone over the limit stops the write.
  retroalimentacion_prueba.zip one group only, for a first test.

Inside each ZIP, one folder per feedback recipient, which Moodle uses to match each file:
  --grupos      group submissions: <label>_<Moodle group id>_assignsubmission_file/
                <S101_G1>_comentado.pdf. Moodle matches on the id alone and gives the file to
                every member of the group.
  --individual  individual submissions: one folder per student,
                <full name>_<participant id>_assignsubmission_file_/<S101_G1>_comentado.pdf,
                the participant id being the number in Identificador (Identifier) and the name
                Nombre completo (Full name) with \ / : * ? " < > | _ replaced by spaces.
  These are the folder names of Moodle's own "Descargar todas las entregas (Download all
  submissions)". After writing, every ZIP is reopened: entries counted, names checked against
  that format, CRC tested, size against the limit.

The worksheet, the Moodle download and final/ contain students' names. This script prints
only counts, group labels, Estado values and group-level paths, also when something fails.
"""
import csv
import glob
import html
import json
import os
import re
import struct
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
import curso
import espacio
import tablas

sys.stdout.reconfigure(encoding="utf-8")

GROUP = re.compile(r"\b(S\d{3})\s*G\s*(\d+)\b", re.IGNORECASE)
BAD = re.compile(r'[\\/:*?"<>|_]')
COLS = ["Identificador", "Nombre completo", "Estado", "Grupo", "Calificación",
        "La calificación puede ser cambiada"]


def label(m):
    return "%s G%d" % (m.group(1).upper(), int(m.group(2)))


def order(g):
    s, n = g.split()
    return s, int(n[1:])


def split_records(text, delim=","):
    """CSV text -> records of raw field strings, each with its line ending, so the worksheet
    can be written back byte for byte except the cells we fill. delim: "," or, from Excel, ";"."""
    records, fields, cur, q, i = [], [], [], False, 0
    while i < len(text):
        ch = text[i]
        if q:
            if ch == '"' and text[i + 1:i + 2] == '"':
                cur.append('""'); i += 2; continue
            if ch == '"':
                q = False
            cur.append(ch)
        elif ch == '"':
            q = True; cur.append(ch)
        elif ch == delim:
            fields.append("".join(cur)); cur = []
        elif ch in "\r\n":
            nl = "\r\n" if text[i:i + 2] == "\r\n" else ch
            fields.append("".join(cur)); records.append((fields, nl))
            fields, cur = [], []
            i += len(nl); continue
        else:
            cur.append(ch)
        i += 1
    if cur or fields:
        fields.append("".join(cur)); records.append((fields, ""))
    return records


def value(raw):
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] == '"':
        return raw[1:-1].replace('""', '"')
    return raw


def comma(x, sep=","):
    """9.6875 -> "9,6875": unrounded, with a decimal comma (or sep)."""
    return ("%.5f" % x).rstrip("0").rstrip(".").replace(".", sep)


def decimal_of(cfg, header, records):
    """(separator, why) for the grades written into the worksheet: curso.json's moodle_decimal; the
    worksheet's own grades and maximum grades; else the language of its column titles."""
    if cfg.get("moodle_decimal"):
        return cfg["moodle_decimal"], "curso.json moodle_decimal"
    commas = dots = 0
    for name in ("Calificación", "Calificación máxima"):
        title = curso.column(header, name)
        if not title:
            continue
        k = header.index(title)
        for fields, _ in records[1:]:
            v = value(fields[k]).strip() if len(fields) > k else ""
            commas += bool(re.fullmatch(r"-?\d+(?:\.\d{3})*,\d+", v))
            dots += bool(re.fullmatch(r"-?\d+(?:,\d{3})*\.\d+", v))
    if commas != dots:
        sep = "," if commas > dots else "."
        return sep, "the worksheet's own numbers (%d with a comma, %d with a point)" % (commas, dots)
    title = curso.column(header, "Calificación") or ""
    if title == "Calificación" or title.lower().startswith("qualificaci"):
        return ",", "its column titles are in Spanish or Catalan"
    return ".", "its column titles are in English"


def named(line, mapa):
    """The label of the Moodle group a line names with a name hoja_grupos.py converted (101A, say:
    the text of an <option>, or a field between commas, semicolons or tabs), or ''."""
    if not mapa:
        return ""
    for part in re.findall(r">([^<>]+)<", line) + re.split(r"[,;\t]", line):
        lab = mapa.get(tablas.group_key(html.unescape(part)))
        if lab:
            return lab
    return ""


def group_ids(path, ids=None, mapa=None):
    """{"S101 G1": {"102758"}} from any text with one group per line, added to ids. mapa: the
    names hoja_grupos.py converted (tablas.group_map), for groups not named like S101 G1."""
    ids = {} if ids is None else ids
    for line in open(path, encoding="utf-8-sig", errors="replace"):
        m = GROUP.search(line)
        lab = label(m) if m else named(line, mapa)
        n = (re.search(r'(?:value|data-value|data-groupid)="(\d{5,})"', line)
             or re.search(r"[?&](?:group|groupid)=(\d{5,})\b", line)
             or re.match(r"\s*(\d{5,})\s*[,;\t]", line)
             or (m and re.match(r"\s*[,;\t]\s*(\d{5,})\s*$", line[m.end():]))
             or (lab and not m and re.search(r"[,;\t]\s*(\d{5,})\s*$", line)))
        if lab and n:
            ids.setdefault(lab, set()).add(n.group(1))
    return ids


def moodle_ids(path, mapa=None):
    """{"S103 G4": "102782"} from the folder names of Moodle's own download (a name hoja_grupos.py
    converted is read through mapa). Reads the local headers directly, so a download that Moodle
    cut short still works."""
    d, found, i = open(path, "rb").read(), {}, 0
    while True:
        i = d.find(b"PK\x03\x04", i)
        if i < 0:
            break
        flag, nl = struct.unpack("<H", d[i + 6:i + 8])[0], struct.unpack("<H", d[i + 26:i + 28])[0]
        try:
            name = d[i + 30:i + 30 + nl].decode("utf-8" if flag & 0x800 else "cp437")
        except UnicodeDecodeError:
            i += 4; continue
        m = re.search(r"^(.*)_(\d{5,})_assignsubmission_file/?$", name.split("/")[0])
        g = tablas.moodle_label(m.group(1), mapa or {}) if m else ""
        if m and g and "/" in name:
            found.setdefault(g, set()).add(m.group(2))
        i += 4
    return {g: s.pop() for g, s in found.items() if len(s) == 1}


def worksheet_grades(ps):
    """({"S101 G5": grade for the worksheet}, late groups): nota_final, halved for the groups in
    correccion/tardias.csv. Each full grade is worked out again from the block points and the
    rubric's weights; a late group's grade is half of that, whatever notas.csv holds. Stops if
    tardias.csv is missing or a row fits neither case, instead of writing a wrong grade."""
    path = os.path.join(ps, "correccion", "tardias.csv")
    if not os.path.exists(path):
        sys.exit("correccion/tardias.csv is missing. It lists the late groups graded at half marks, one "
                 "column, grupo; with no late groups, leave only that header.")
    late = set()
    for r in tablas.read_rows(path, ("grupo",), "correccion/tardias.csv"):
        m = GROUP.search(r.get("grupo") or "")
        if m:
            late.add(label(m))
        elif (r.get("grupo") or "").strip():
            sys.exit("correccion/tardias.csv: a row is not a group like S101 G2.")
    half = set()
    hpath = os.path.join(ps, "correccion", "mitad.csv")
    if os.path.exists(hpath):
        for r in tablas.read_rows(hpath, ("grupo",), "correccion/mitad.csv"):
            m = GROUP.search(r.get("grupo") or "")
            if m:
                half.add(label(m))
            elif (r.get("grupo") or "").strip():
                sys.exit("correccion/mitad.csv: a row is not a group like S101 G2.")
    with open(os.path.join(ps, "rubrica.json"), encoding="utf-8") as fh:
        weights = {b["id"]: b.get("peso", 1) for b in json.load(fh)["bloques"]}
    grades, halved, bad = {}, [], []
    notas = tablas.read_rows(os.path.join(ps, "correccion", "notas.csv"), ("grupo", "nota_final"),
                             "correccion/notas.csv")
    seen = {}
    for k, r in enumerate(notas, 2):
        m = GROUP.search(r.get("grupo") or "")
        if m:
            seen.setdefault(label(m), []).append((r.get("codigo") or "").strip() or "row %d" % k)
    dup = {g: v for g, v in seen.items() if len(v) > 1}
    if dup:
        sys.exit("STOPPED, nothing written: %s in correccion/notas.csv. One group gets one grade: decide in "
                 "anonimizadas/grupos.csv which group each copy is, then run finish_grading.py again."
                 % tablas.shared_message(dup))
    for r in notas:
        m = GROUP.search(r.get("grupo") or "")
        if not m:
            continue
        g = label(m)
        full = sum(w * float(r[b].replace(",", ".")) for b, w in weights.items())
        have = float(r["nota_final"].replace(",", "."))
        earned = full / 2 if g in half else full      # a copied group keeps half of its grade
        if abs(have - full) < 0.001 or abs(have - earned) < 0.001 or (g in late and abs(have - full / 2) < 0.001):
            grades[g] = earned / 2 if g in late else earned
            if g in late:
                halved.append("%s %s -> %s" % (g, comma(earned), comma(earned / 2)))
            if g in half:
                print("copied group, half of its grade: %s %s -> %s" % (g, comma(full), comma(earned)))
        else:
            bad.append(g)
    if bad:
        sys.exit("nota_final does not fit the block points for %s: run finish_grading.py again, "
                 "and check correccion/tardias.csv" % ", ".join(sorted(bad, key=order)))
    print("late groups, graded at half marks: %s" % ("; ".join(sorted(halved)) or "none"))
    waiting = sorted(late - set(grades), key=order)
    if waiting:
        print("late groups with no grade: " + ", ".join(waiting))
    return grades, late


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return
    # --grupos takes its file optionally: with none, the ids come from estudiantes/grupos_moodle.txt
    # and grupos_moodle.txt in the task folder
    if "--grupos" in args:
        k = args.index("--grupos")
        ids_file = args[k + 1] if k + 1 < len(args) and not args[k + 1].startswith("--") else None
        args = args[:k] + args[k + 1 + (ids_file is not None):] + ["--grupos"]
    else:
        ids_file = None
    espacio.check_options(args, flags=("--grupos", "--individual", "--write", "--escalar", "--sin-pdf"),
                          values=("--prueba", "--moodle-zip"))
    opt = lambda k: args[args.index(k) + 1] if k in args else None
    ps, write, mode = os.path.abspath(args[0]), "--write" in args, None
    if "--grupos" in args:
        mode = "grupos"
    elif "--individual" in args:
        mode = "individual"
    out, final = os.path.join(ps, "final", "moodle"), os.path.join(ps, "final")
    hard, LIMIT = curso.zip_limit(curso.load(ps))   # Moodle's limit per file; the ZIPs keep a margin
    pdf = lambda g: os.path.join(final, g.replace(" ", "_") + "_comentado.pdf")

    grades, late = worksheet_grades(ps)
    seminars = sorted({g.split()[0] for g in grades})

    hoja = os.path.join(ps, "estudiantes", "hoja_calificaciones.csv")
    if not os.path.exists(hoja):
        sys.exit("estudiantes/hoja_calificaciones.csv is missing: download the grading worksheet from the "
                 "assignment first (ARRANQUE.md)")
    text, enc, bom, delim = tablas.read_text(hoja)
    records = split_records(text, delim)
    header = [value(f) for f in records[0][0]]
    missing = curso.missing(header, COLS)
    if missing:
        sys.exit("worksheet columns not found: %s. Download the grading worksheet again from the "
                 "assignment; the tools were tested with Moodle in Spanish (Español), and accept the "
                 "English titles in brackets." % curso.described(missing))
    ix = {c: header.index(curso.column(header, c)) for c in COLS}
    sep, why = decimal_of(curso.load(ps), header, records)
    print("decimal separator of the grades: %r (%s). Upload the test group first and check its grade "
          "in Moodle%s" % (sep, why, "; the worksheet uses ';' between fields" if delim == ";" else ""))

    # The assignment's maximum grade must be the rubric's (normally 10). A worksheet out of 100
    # would otherwise get 8,5 where 85 was meant.
    with open(os.path.join(ps, "rubrica.json"), encoding="utf-8") as fh:
        rb = json.load(fh)["bloques"]
    top = sum(b.get("peso", 1) * sum(c["max"] for c in b["checks"]) for b in rb)
    scale, maxima = 1.0, set()
    if curso.column(header, "Calificación máxima"):
        mx = header.index(curso.column(header, "Calificación máxima"))
        for fields, _ in records[1:]:
            if len(fields) > mx and value(fields[mx]).strip():
                try:
                    maxima.add(round(float(value(fields[mx]).replace(".", "").replace(",", ".")
                                           if "," in value(fields[mx]) else value(fields[mx])), 4))
                except ValueError:
                    pass
    scale_problem = ""
    if len(maxima) > 1:
        scale_problem = "the worksheet has more than one maximum grade (%s)" % ", ".join(comma(m) for m in sorted(maxima))
    elif maxima and abs(next(iter(maxima)) - top) > 0.001:
        m = next(iter(maxima))
        if "--escalar" in args:
            scale = m / top
            print("scale: the rubric is out of %s and the assignment out of %s: grades multiplied by %s"
                  % (comma(top), comma(m), comma(scale)))
        else:
            scale_problem = ("the assignment's maximum grade is %s but the rubric is out of %s. Set the "
                             "assignment's maximum to %s in Moodle and download the worksheet again, or "
                             "add --escalar to write the grades out of %s" % (comma(m), comma(top), comma(top), comma(m)))
    if scale != 1.0:
        grades = {g: x * scale for g, x in grades.items()}

    per_seminar = {s: 0 for s in seminars}
    no_group = other = several = locked = 0
    blank, filled, estado, students = {}, set(), {}, {}      # students: group -> [folder]
    overdue = set()                                          # late according to Moodle's Estado
    new = [records[0]]
    for fields, nl in records[1:]:
        if not any(f.strip() for f in fields) or len(fields) < len(header):
            new.append((fields, nl)); continue
        labels = {label(m) for m in GROUP.finditer(value(fields[ix["Grupo"]]))}
        mine = {g for g in labels if g.split()[0] in seminars}
        if not labels:
            no_group += 1
        elif not mine:
            other += 1
        elif len(mine) > 1:
            several += 1
        else:
            g = mine.pop()
            per_seminar[g.split()[0]] += 1
            if g not in grades:
                blank[g] = blank.get(g, 0) + 1
            elif value(fields[ix["La calificación puede ser cambiada"]]).strip().lower() not in curso.YES:
                locked += 1
            else:
                fields = list(fields)
                fields[ix["Calificación"]] = '"%s"' % comma(grades[g], sep)
                filled.add(g)
                st = value(fields[ix["Estado"]])
                estado[st] = estado.get(st, 0) + 1
                if curso.LATE.search(st):
                    overdue.add(g)
                pid = re.sub(r"\D", "", value(fields[ix["Identificador"]]))
                name = BAD.sub(" ", value(fields[ix["Nombre completo"]])).strip()
                students.setdefault(g, []).append("%s_%s_assignsubmission_file_" % (name, pid))
        new.append((fields, nl))

    n_filled = sum(estado.values())
    print("worksheet: %d rows; %d in %s (%s)" % (len(new) - 1, sum(per_seminar.values()), ", ".join(seminars),
          ", ".join("%s %d" % kv for kv in per_seminar.items())))
    print("grades filled: %d students in %d groups" % (n_filled, len(filled)))
    print("  by status: " + "; ".join("%d %s" % (n, s) for s, n in sorted(estado.items(), key=lambda kv: -kv[1])))
    print("left blank, no grade for the group: " + (", ".join("%s (%d)" % kv for kv in sorted(blank.items())) or "none"))
    print("not touched: %d with no seminar group, %d in other seminars, %d in two graded groups, %d locked"
          % (no_group, other, several, locked))
    print("graded groups with no student in the worksheet: " + (", ".join(sorted(set(grades) - filled, key=order)) or "none"))
    print("late according to Estado: %s; graded in full (excused? confirm): %s; halved but not late: %s"
          % (", ".join(sorted(overdue, key=order)) or "none",
             ", ".join(sorted(overdue - late, key=order)) or "none",
             ", ".join(sorted(late - overdue, key=order)) or "none"))

    # Feedback units: one per group, each a list of (zip folder, pdf name).
    groups = sorted(filled, key=order)
    units, ok = {}, True
    if scale_problem:
        print("MAXIMUM GRADE: " + scale_problem)
        ok = False
    if mode == "grupos":
        if ids_file and not os.path.exists(os.path.join(ps, ids_file)):
            sys.exit("--grupos: %s not found" % ids_file)
        ids, sources, mapa = {}, [], tablas.group_map(ps)
        for shown, f in (("estudiantes/grupos_moodle.txt", os.path.join(ps, "estudiantes", "grupos_moodle.txt")),
                         (ids_file or "grupos_moodle.txt", os.path.join(ps, ids_file or "grupos_moodle.txt"))):
            if os.path.exists(f):
                before = sum(len(v) for v in ids.values())
                group_ids(f, ids, mapa)
                sources.append("%s (%d id(s) not already read)" % (shown, sum(len(v) for v in ids.values()) - before))
        print("group ids read from: %s" % ("; ".join(sources) or "nowhere: no ids file"))
        no_id = [g for g in groups if g not in ids]
        two = [g for g in groups if len(ids.get(g, ())) > 1]
        flat = {g: next(iter(s)) for g, s in ids.items() if len(s) == 1}
        shared = sorted({g for g in groups if g in flat and list(flat.values()).count(flat[g]) > 1}, key=order)
        conflict = []
        if opt("--moodle-zip"):
            known = moodle_ids(opt("--moodle-zip"), mapa)
            conflict = [g for g in groups if g in known and flat.get(g) != known[g]]
            print("Moodle download: ids for %d groups; %d of them graded, %d disagree with the ids file"
                  % (len(known), len([g for g in groups if g in known]), len(conflict)))
        print("group ids: %d read; graded groups with none: %s; with two: %s; shared: %s; conflicts: %s"
              % (len(ids), ", ".join(no_id) or "none", ", ".join(two) or "none",
                 ", ".join(shared) or "none", ", ".join(conflict) or "none"))
        ok = not (no_id or two or shared or conflict)
        if ok:
            units = {g: [("%s_%s_assignsubmission_file" % (g, flat[g]), g.replace(" ", "_") + "_comentado.pdf")]
                     for g in groups}
    elif mode == "individual":
        units = {g: [(f, g.replace(" ", "_") + "_comentado.pdf") for f in students[g]] for g in groups}
    else:
        print("no ZIP: say --grupos <ids file> for a group submission, or --individual")

    no_pdf = [g for g in units if not os.path.exists(pdf(g))]
    if no_pdf and "--sin-pdf" in args:
        # a group whose original is not available yet: its grade stays in the worksheet, its PDF
        # is left out of the ZIPs and is uploaded later on its own
        print("PDFs missing in final/: " + ", ".join(no_pdf)
              + "  (left out of the ZIPs; grade stays in the worksheet; upload the PDF later)")
        for g in no_pdf:
            del units[g]
        no_pdf = []
    elif no_pdf:
        print("PDFs missing in final/: " + ", ".join(no_pdf) + "  (say --sin-pdf to leave them out of the ZIPs)")
        ok = False
    size = lambda g: os.path.getsize(pdf(g)) * len(units[g])
    zips, cur, total = [], [], 0
    for g in [x for x in groups if x in units] if units and not no_pdf else []:
        if size(g) > LIMIT:
            print("%s alone is over the limit (%.0f MB)" % (g, size(g) / 1e6)); ok = False
        if cur and total + size(g) > LIMIT:
            zips.append(cur); cur, total = [], 0
        cur.append(g); total += size(g)
    if cur:
        zips.append(cur)
    test = opt("--prueba") or next((g for g in groups if g in units), None)
    if units:
        print("feedback: %d folders in %d ZIP(s) of %s MB; test ZIP: %s"
              % (sum(len(v) for v in units.values()), len(zips),
                 " + ".join("%.0f" % (sum(size(g) for g in z) / 1e6) for z in zips), test))

    if not write:
        print("\ndry run: nothing written (add --write)")
        if not ok:
            print("NOT READY: fix the problems above before --write")
            sys.exit(1)
        return
    if not ok:
        sys.exit("not writing: fix the problems above first")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "calificaciones.csv"), "wb") as fh:
        fh.write((b"\xef\xbb\xbf" if bom else b"") + "".join(delim.join(f) + nl for f, nl in new).encode(enc))
    old = glob.glob(os.path.join(out, "retroalimentacion_*.zip"))
    for f in old:
        os.remove(f)
    names = [("retroalimentacion_%d.zip" % (k + 1), z) for k, z in enumerate(zips)]
    if test in units:
        names.append(("retroalimentacion_prueba.zip", [test]))
    for name, gs in names:
        with zipfile.ZipFile(os.path.join(out, name), "w", zipfile.ZIP_DEFLATED) as z:
            for g in gs:
                for folder, f in units[g]:
                    z.write(pdf(g), folder + "/" + f)

    # Checks, printing no path that holds a name.
    print("\nwritten to final/moodle/ (%d old ZIPs removed):" % len(old))
    pattern = re.compile(r"^[^/]+_\d{5,}_assignsubmission_file_?/S\d{3}_G\d+_comentado\.pdf$")
    for name, gs in names:
        with zipfile.ZipFile(os.path.join(out, name)) as z:
            entries = z.namelist()
            good = sum(bool(pattern.match(e)) for e in entries)
            crc = z.testzip() is None
        mb = os.path.getsize(os.path.join(out, name)) / 1e6
        print("  %s: %d entries (%d expected), %d in Moodle's format, CRC %s, %.1f MB%s"
              % (name, len(entries), sum(len(units[g]) for g in gs), good, "ok" if crc else "FAILED",
                 mb, "" if mb * 1e6 < hard else "  OVER THE LIMIT"))
    back = split_records((lambda b: (b[3:] if bom else b).decode(enc))(
        open(os.path.join(out, "calificaciones.csv"), "rb").read()), delim)
    changed = sum(a != b for (a, _), (b, _) in zip(records, back))
    others = sum([x for k, x in enumerate(a) if k != ix["Calificación"]] !=
                 [x for k, x in enumerate(b) if k != ix["Calificación"]] for (a, _), (b, _) in zip(records, back))
    print("  calificaciones.csv: %d records (%d before), %d rows changed, %d with any other field changed"
          % (len(back), len(records), changed, others))
    print("final/ contains students' names: off limits to AI agents, like entregas/.")


if __name__ == "__main__":
    espacio.guard(main)      # never an error message that could carry a name, a field value or a path
