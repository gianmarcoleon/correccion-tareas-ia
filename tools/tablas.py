"""
Tables and codes, shared by the tools: one way to read every CSV a person may have opened in Excel,
and one pattern for the copies' codes.

    python -I ../../tools/tablas.py <file.csv>     how this module reads a table: its encoding,
                                                    delimiter, columns and number of rows (the
                                                    column titles only, never a row)

Reading a table (read_rows). A table the tools write (grupos.csv, the review tables, notas.csv…) can
come back from Excel, LibreOffice or Google Sheets saved another way. read_rows accepts all of them:
  - UTF-8, with or without a BOM (Excel's "CSV UTF-8"), or cp1252 (Excel on Windows, "CSV");
  - a comma, a semicolon (Excel in Spanish or Catalan) or a tab between the fields, found from the
    header line;
  - spaces around the column titles.
A required column that is missing stops the tool with a message that names it and lists the
columns the file has (titles only: they hold no student's data). The writers keep their own format;
only the reading is shared.

Codes. The anonymizer gives the copies the codes G01, G02… and, past 99 copies, G100, G101…: every
tool that finds a code in a text uses CODE (two digits or more), and code_order sorts them as
numbers (G9 < G10 < G100), not as text.

Groups. Every tool names a group "S101 G1" (group_label). A course whose Moodle groups have other
names (101A, say) has them converted at step 0 by hoja_grupos.py, which records each
Moodle name with its label in estudiantes/mapa_grupos.csv; group_map reads that file and
moodle_label gives the label of any Moodle name.
"""
import csv
import io
import os
import re
import sys
import unicodedata

CODE = re.compile(r"\bG\d{2,}\b")                       # a copy's code in a text: G01, G100…
CODE_FILE = re.compile(r"G\d+")                          # a code as a file's stem (G01.json)
DELIMITERS = (",", ";", "\t")
GROUP = re.compile(r"\b[sS]\s*(\d{3})\s*[-_.,]?\s*[gG]\s*(\d{1,2})\b")


def code_order(code):
    """Sort key for codes: G9, G10, G100 in that order; anything else after them."""
    m = re.fullmatch(r"G(\d+)", (code or "").strip())
    return (0, int(m.group(1)), "") if m else (1, 0, code or "")


def group_label(text):
    """'S101 G1' from any usual spelling of a seminar group (s101g1, S101-G01…), or ''."""
    m = GROUP.search(text or "")
    return "S%s G%d" % (m.group(1), int(m.group(2))) if m else ""


GROUP_MAP = "mapa_grupos.csv"       # in estudiantes/: Moodle's group name -> its label (hoja_grupos.py)


def group_key(name):
    """A Moodle group name as the map compares it: accents composed, case and spacing ignored."""
    return " ".join(unicodedata.normalize("NFC", name or "").split()).casefold()


def group_map(P):
    """{group_key(Moodle name): 'S101 G3'} as hoja_grupos.py --write recorded it in
    <task>/estudiantes/mapa_grupos.csv (and, from older tasks, letras_grupos.csv); {} if neither."""
    est, out = os.path.join(P, "estudiantes"), {}
    for name, col in (("letras_grupos.csv", "letra"), (GROUP_MAP, "moodle")):
        path = os.path.join(est, name)
        if os.path.exists(path):
            for r in read_rows(path, (col, "grupo"), "estudiantes/" + name):
                if (r.get(col) or "").strip() and group_label(r.get("grupo")):
                    out[group_key(r[col])] = group_label(r["grupo"])
    return out


def moodle_label(name, mapa):
    """The label of a Moodle group name: its own when it is written like S101 G1, else the one the
    map recorded for it, else ''."""
    return group_label(name) or mapa.get(group_key(name), "")


def decode(raw):
    """(text, encoding, had a BOM) of a file's bytes: UTF-8 (with or without BOM), else cp1252."""
    bom = raw.startswith(b"\xef\xbb\xbf")
    try:
        return raw.decode("utf-8-sig"), "utf-8", bom
    except UnicodeDecodeError:
        return raw.decode("cp1252"), "cp1252", False


def first_record(text):
    """The first record of a CSV text (the header), even if a quoted title spans lines."""
    out, q = [], False
    for ch in text:
        if ch == '"':
            q = not q
        elif ch in "\r\n" and not q:
            break
        out.append(ch)
    return "".join(out)


def sniff(text):
    """The delimiter of a CSV text: the one of , ; tab that appears most in its header line, outside
    quotes (a comma by default)."""
    head, q, counts = first_record(text), False, dict.fromkeys(DELIMITERS, 0)
    for ch in head:
        if ch == '"':
            q = not q
        elif not q and ch in counts:
            counts[ch] += 1
    best = max(DELIMITERS, key=lambda d: counts[d])
    return best if counts[best] else ","


def read_text(path):
    """(text, encoding, BOM, delimiter) of a CSV file, for the tools that write a file back byte for
    byte (the Moodle worksheet)."""
    with open(path, "rb") as fh:
        text, enc, bom = decode(fh.read())
    return text, enc, bom, sniff(text)


def read_rows(path, need=(), what=None):
    """The rows of a CSV file as dicts, whatever Excel did to it (see the module's help). Keys are
    the column titles without spaces around them; a field missing at the end of a short row is ''.
    `need`: columns that must be there, else the tool stops naming them. `what`: how the file is
    called in that message (default: its name)."""
    text, _, _, delim = read_text(path)
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delim)
    titles = [(t or "").strip().lstrip("﻿") for t in (reader.fieldnames or [])]
    reader.fieldnames = titles
    lack = [c for c in need if c not in titles]
    if lack:
        sys.exit("%s: no column %s. Its columns are: %s. Keep the column titles as the tool wrote them "
                 "(any of , ; or tab between the fields is fine)."
                 % (what or os.path.basename(path), ", ".join(lack), ", ".join(t for t in titles if t) or "none"))
    rows = []
    for r in reader:
        rows.append({k: ("" if v is None else v) if k is not None else v for k, v in r.items()})
    return rows


def header(path):
    """(column titles, number of data rows) of a CSV file. Reads no row's content into the output."""
    text, _, _, delim = read_text(path)
    head = next(csv.reader(io.StringIO(first_record(text)), delimiter=delim), [])
    rows = sum(1 for r in csv.reader(io.StringIO(text, newline=""), delimiter=delim) if any(f.strip() for f in r))
    return [h.strip() for h in head], max(0, rows - 1)


def read_groups(P):
    """{code: seminar group} from <task>/anonimizadas/grupos.csv ({} if there is none)."""
    path = os.path.join(P, "anonimizadas", "grupos.csv")
    if not os.path.exists(path):
        return {}
    return {r["codigo"].strip(): (r.get("grupo") or "").strip()
            for r in read_rows(path, ("codigo", "grupo"), "anonimizadas/grupos.csv") if (r.get("codigo") or "").strip()}


def shared_groups(groups, codes=None):
    """{group: [codes]} for every group that two or more of the codes have (codes: default all)."""
    seen = {}
    for c in sorted(groups if codes is None else codes, key=code_order):
        g = groups.get(c, "")
        if g:
            seen.setdefault(g, []).append(c)
    return {g: cs for g, cs in seen.items() if len(cs) > 1}


def shared_message(dup):
    """'G07 and G19 are both S101 G4; …', for the tools that stop before overwriting one with the other."""
    return "; ".join("%s are all %s" % (", ".join(cs), g) if len(cs) > 2 else "%s and %s are both %s" % (cs[0], cs[1], g)
                     for g, cs in sorted(dup.items()))


def without_group(groups, codes, seminars):
    """The codes left out by the rubric's "seminarios" because they have no group at all."""
    return [c for c in codes if seminars and not groups.get(c, "")]


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
    else:
        text, enc, bom, delim = read_text(sys.argv[1])
        cols, n = header(sys.argv[1])
        print("%s: %s%s, delimiter %r, %d rows; columns: %s"
              % (os.path.basename(sys.argv[1]), enc, " with BOM" if bom else "", delim, n, ", ".join(cols)))
