"""
Turn Moodle's group names into the labels every other tool uses ("S101 G1"), in the class list
and in the grading worksheet.

    cd "tareas/<name>" && python -I ../../tools/hoja_grupos.py . [--mapa mapa.csv] [--write]

Every tool here names a group by its seminar and its number inside the seminar: "S101 G1". Moodle's
groups can be called anything. For every team (the group students submit with) the script finds
a seminar and a number:
  - a name like S101 G1 is already a label and stays as it is;
  - 101A, 101B… follow the rule A = G1, B = G2… inside each seminar;
  - any other name takes its seminar from its members' seminar group in the class list (the
    three-digit number in "12345-Seminari 101") and its number from the name, when the name
    holds one (G4, in seminar 101, is S101 G4). The teams of a seminar whose names hold no number,
    or the same number twice, are numbered after the highest number taken, in alphabetical order.
These rules are an assumption: show the mapping and confirm it with the user before --write (item
"Mapping" of politicas.md). If the course numbers its groups another way, give the mapping in a file:

    --mapa mapa.csv      columns: moodle (the name in Moodle, such as 101A) and grupo (S101 G3).
                         Names not listed follow the rules. A file with the column letra instead
                         of moodle, from an older version, is read too.

Which groups are teams. The class list's Grupos column holds every group a student is in: the
seminar group and, if the course has them, the team ("12345-Seminari 101, 101A"). Names
like S101 G1 or 101A are taken as teams. Any other name is told apart only by the assignment's
grading worksheet (estudiantes/hoja_calificaciones.csv): its Grupo column holds the team Moodle uses
for each student's submission. So when a course's teams have other names, download the worksheet at
step 0 as well. A worksheet with no Grupo column belongs to an individual assignment, which the
tools do not support yet.

When. Run it at step 0, as soon as the class list (estudiantes/roster.csv) is in and before the
submissions are brought in: the anonymizer stops when no student's group is written like S101 G1.
Run it again at step 8, once the worksheet for the upload is in: the class list, already converted,
is left as it is, and the worksheet is converted with the mapping recorded at step 0 (a team that
is new by then takes the next free number of its seminar).

Without --write it prints the mapping it would apply, one line per team, and changes nothing. With
--write it keeps the originals (hoja_calificaciones_original_grupos.csv, roster_original_grupos.csv;
roster.csv also gets a column Grupos_original, or Groups_original), rewrites only the Grupo field of
each worksheet row and leaves every other byte as it was (its encoding, BOM and delimiter too). It
records the mapping in estudiantes/mapa_grupos.csv (moodle, grupo): the anonymizer reads it to name
the folders of Moodle's download ("101A_…" is S101 G1), and moodle.py to match Moodle's group
ids. A worksheet row whose Grupo is none of the class list's groups (Moodle writes there that the
student is in no group, or in more than one) stays as it is and is counted. Students in more than
one team are left as they are too: Moodle cannot tell either which one they submit with, which
the assignment's grouping ("Agrupamiento para los grupos de estudiantes") settles. Moodle's column
titles are read in Spanish or English (tools/curso.py); tested only in Spanish. The files may be
UTF-8 or cp1252 (saved again by Excel), with ',' or ';'.

The exit status is 1 when the mapping cannot be made (a team with no seminar, or two teams with
one label): nothing is written then. It prints only group names, labels and counts, never a
student's name or id, also when something fails.
"""
import collections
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
SEMINAR = re.compile(r"(?<!\d)(\d{3})(?!\d)")        # a seminar in a group's name: "12345-Seminari 101"
NUMBER = re.compile(r"(?<!\d)\d{1,3}(?!\d)")         # a number in a team's name: "G4"
MAP_FILE = tablas.GROUP_MAP                          # estudiantes/: the mapping applied, for the other tools
KEPT_SHEET, KEPT_ROSTER = "hoja_calificaciones_original_grupos.csv", "roster_original_grupos.csv"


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
    """The new label for a group value written with a letter, or None if it is not one. mapa:
    {'101A': 'S101 G3'}; a letter not in it follows the rule A = G1, B = G2…"""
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


def names_in(value):
    """The group names in a Grupos cell ("12345-Seminari 101, 101A"): Moodle separates them
    with commas."""
    return [g.strip() for g in (value or "").split(",") if g.strip()]


def order(label):
    """Sort key of a label: S101 G2 before S101 G10."""
    s, g = label.split()
    return int(s[1:]), int(g[1:])


def read_mapa(path):
    """{group_key: 'S101 G3'} from a --mapa file (columns moodle, or letra, and grupo)."""
    cols, _ = tablas.header(path)
    name = "moodle" if "moodle" in cols else "letra" if "letra" in cols else None
    if not name or "grupo" not in cols:
        sys.exit("--mapa: it needs the columns moodle (the group's name in Moodle) and grupo (S101 G3); "
                 "its columns are: %s" % (", ".join(cols) or "none"))
    out = {tablas.group_key(r.get(name)): (r.get("grupo") or "").strip()
           for r in tablas.read_rows(path) if tablas.group_key(r.get(name))}
    bad = sorted(k for k, v in out.items() if not DONE.fullmatch(v))
    if bad:
        sys.exit("--mapa: the grupo of %s is not written like S101 G1" % ", ".join(bad))
    return {k: tablas.group_label(v) for k, v in out.items()}


def plan(rows, src, sheet, mapa, saved):
    """Which groups are teams, and the new label of every team that needs one.

    rows, src: the class list's rows and the column that holds Moodle's own group names (Grupos,
    or Grupos_original once converted); sheet: the worksheet's Grupo values, or None; mapa: --mapa;
    saved: the mapping recorded earlier. Returns (labels {key: (Moodle name, label, how)}, teams
    {key}, names {key: Moodle name}, problems [text])."""
    names, groups_of = {}, []
    for r in rows:
        own = names_in(r.get(src)) if src else []
        groups_of.append([tablas.group_key(g) for g in own])
        for g in own:
            names.setdefault(tablas.group_key(g), g)
    teams = {k for k, g in names.items()
             if DONE.search(g) or LETTER.fullmatch(g.strip()) or k in mapa or k in saved}
    if sheet is not None:
        teams |= {tablas.group_key(v) for v in sheet if tablas.group_key(v) in names}
    seminars = collections.defaultdict(set)              # team -> its members' seminars
    for keys in groups_of:
        own = {s for k in keys if k not in teams for s in SEMINAR.findall(names[k])}
        for k in keys:
            if k in teams:
                seminars[k] |= own
    labels, problems, wanted, plain = {}, [], [], []
    taken = collections.defaultdict(set)                 # seminar -> numbers already used
    for k in sorted(teams, key=lambda k: names[k].casefold()):
        g = names[k]
        if k in mapa:
            lab, how = mapa[k], "--mapa"
        elif DONE.search(g):
            lab, how = tablas.group_label(g), None
        elif k in saved:
            lab, how = saved[k], "recorded earlier"
        elif LETTER.fullmatch(g.strip()):
            lab, how = convert(g, {}), "rule A = G1, B = G2…"
        else:
            sem = seminars[k] or set(SEMINAR.findall(g))
            if len(sem) != 1:
                problems.append("%s: %s" % (g, "its members are in seminars %s" % ", ".join(sorted(sem)) if sem else
                                            "no seminar found (no three-digit number in its members' other groups)"))
                continue
            sem = sem.pop()
            nums = [int(n) for n in NUMBER.findall(g) if n != sem]
            if len(nums) == 1 and nums[0] > 0:
                wanted.append((k, sem, nums[0]))
            else:
                plain.append((k, sem))
            continue
        s, n = order(lab)
        taken["%03d" % s].add(n)
        if how:
            labels[k] = (g, lab, how)
    claims = collections.Counter((s, n) for _, s, n in wanted)
    for k, s, n in wanted:
        if n in taken[s] or claims[(s, n)] > 1:
            plain.append((k, s))
        else:
            taken[s].add(n)
            labels[k] = (names[k], "S%s G%d" % (s, n), "the number in its name")
    for k, s in sorted(plain, key=lambda x: (x[1], names[x[0]].casefold())):
        n = max(taken[s] | {0}) + 1
        taken[s].add(n)
        labels[k] = (names[k], "S%s G%d" % (s, n), "numbered in alphabetical order")
    holders = collections.defaultdict(list)
    for k in teams:
        lab = labels[k][1] if k in labels else tablas.group_label(names[k])
        if lab:
            holders[lab].append(names[k])
    problems += ["%s would be the label of %s" % (lab, " and ".join(sorted(gs)))
                 for lab, gs in sorted(holders.items()) if len(gs) > 1]
    return labels, teams, names, problems


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        print(__doc__)
        sys.exit(0 if args and args[0] in ("-h", "--help") else 2)
    espacio.check_options(args, flags=("--write",), values=("--mapa",))
    ps, write = args[0], "--write" in args
    mapa = read_mapa(args[args.index("--mapa") + 1]) if "--mapa" in args else {}
    est = os.path.join(ps, "estudiantes")
    hoja, roster = os.path.join(est, "hoja_calificaciones.csv"), os.path.join(est, "roster.csv")
    if not os.path.exists(hoja) and not os.path.exists(roster):
        sys.exit("neither the class list (estudiantes/roster.csv) nor the worksheet "
                 "(estudiantes/hoja_calificaciones.csv) is there yet: put the class list in first "
                 "(ARRANQUE.md says how)")
    saved = tablas.group_map(ps)

    # the class list: Moodle's own names come from Grupos, or from Grupos_original once converted
    rows, src, cl = [], None, None
    if os.path.exists(roster):
        text, enc, _, delim = tablas.read_text(roster)
        rr = csv.DictReader(io.StringIO(text, newline=""), delimiter=delim)
        fields = [(t or "").strip() for t in (rr.fieldnames or [])]
        rr.fieldnames = fields
        rows = list(rr)
        gcol = curso.column(fields, "Grupos")              # "Grupos", or "Groups" from Moodle in English
        if not gcol:
            print("class list: no Grupos (Groups) column, so no group can be read from it")
        elif gcol + "_original" in fields:
            src = gcol + "_original"
            print("class list: already converted (it has %s), so it is left as it is" % src)
        else:
            src, cl = gcol, (fields, enc, delim, gcol)
    else:
        print("class list: estudiantes/roster.csv is missing, so only names already recorded are converted")

    # the worksheet: its Grupo column says which group each student submits with
    sheet, ws = None, None
    if os.path.exists(hoja):
        text, enc, bom, delim = tablas.read_text(hoja)
        recs = records(text)
        head = fields_of(recs[0], delim) if recs else []
        if not curso.column(head, "Grupo"):
            sys.exit("the worksheet has no Grupo (Group) column: in Moodle this assignment is individual "
                     "(\"Los estudiantes envían en grupos\" is off). The tools do not support individual "
                     "assignments yet.")
        gi = head.index(curso.column(head, "Grupo"))
        sheet = [f[gi] for f in (fields_of(r, delim) for r in recs[1:]) if len(f) > gi]
        ws = (recs, gi, enc, bom, delim)
    else:
        print("worksheet: not there yet (estudiantes/hoja_calificaciones.csv). It comes at step 8; it is "
              "needed now only if the teams have names other than S101 G1 or 101A.")

    labels, teams, names, problems = plan(rows, src, sheet, mapa, saved)

    members = collections.Counter()
    one = several = no_team = no_group = 0
    for r in rows:
        keys = [tablas.group_key(g) for g in names_in(r.get(src))] if src else []
        mine = [k for k in keys if k in teams]
        members.update(mine)
        if not keys:
            no_group += 1
        elif not mine:
            no_team += 1
        elif len(mine) > 1:
            several += 1
        else:
            one += 1
    if rows and src:
        print("class list: %d students: %d in one team, %d in more than one, %d with groups but no team, "
              "%d in no group" % (len(rows), one, several, no_team, no_group))
    if several:
        print("  students in more than one team are left as they are: set the assignment's grouping "
              "(\"Agrupamiento para los grupos de estudiantes\") to the teams only")
    if rows and src and not one and no_team and sheet is None:
        print("  no student's groups say which one is their team. If the teams have names other than "
              "S101 G1 or 101A, put the assignment's grading worksheet in estudiantes/hoja_calificaciones.csv "
              "(its Grupo column says which group each student submits with) and run this again.")
    if labels:
        print("teams that get a new label: %d" % len(labels))
        for k, (g, lab, how) in sorted(labels.items(), key=lambda kv: order(kv[1][1])):
            print("  %-24s -> %-9s %d student(s), %s" % (g, lab, members[k], how))
    else:
        print("no team needs a new label")
    for p in problems:
        print("PROBLEM: " + p)
    if problems:
        print("Nothing can be written until each is settled: give those teams in --mapa (columns moodle, grupo).")
        write = False

    def new_label(v):
        k = tablas.group_key(v)
        if not k or DONE.search(v):
            return None
        if k in labels:
            return labels[k][1]
        if k in mapa or k in saved:
            return mapa.get(k) or saved[k]
        return convert(v, {}) if LETTER.fullmatch(v.strip()) else None

    sheet_out = None
    if ws is not None:
        recs, gi, enc, bom, delim = ws
        out, changed, left = [recs[0]], collections.Counter(), collections.Counter()
        for rec in recs[1:]:
            fields = fields_of(rec, delim)
            v = fields[gi] if len(fields) > gi else ""
            new = new_label(v)
            if new:
                fields[gi] = new
                out.append(delim.join(quote(f, delim) for f in fields) + rec[len(rec.rstrip("\r\n")):])
                changed[new] += 1
                continue
            if v.strip() and not DONE.search(v):
                left[v.strip()] += 1
            out.append(rec)
        # re-emitting must reproduce Moodle's own quoting, or the changed rows could differ in more than Grupo
        test = [r for r in recs[1:] if len(fields_of(r, delim)) > gi]
        drift = sum(delim.join(quote(f, delim) for f in fields_of(r, delim)) + r[len(r.rstrip("\r\n")):] != r
                    for r in test)
        print("worksheet: %d rows get a new Grupo, %d left as they were" % (sum(changed.values()), len(recs) - 1 - sum(changed.values())))
        if left:
            print("  left as they are, Grupo not one of the class list's teams: %s"
                  % "; ".join("%s (%d)" % kv for kv in sorted(left.items())))
        if drift:
            print("the quoting of %d unchanged row(s) would change when rewritten: not writing" % drift)
            write = False
        if changed:
            sheet_out = (out, enc, bom)

    roster_out = None
    if cl is not None:
        fields, enc, delim, gcol = cl
        n = 0
        for r in rows:
            r[gcol + "_original"] = r.get(gcol) or ""
            mine = [k for k in (tablas.group_key(g) for g in names_in(r.get(gcol))) if k in teams]
            if len(mine) == 1 and mine[0] in labels:
                r[gcol] = labels[mine[0]][1]
                n += 1
        print("class list: %d rows get a new Grupos" % n)
        if n:
            roster_out = (fields + [gcol + "_original"], enc, delim)

    if not write:
        print("\ndry run: nothing written%s. Show the user the mapping above and confirm it first."
              % ("" if problems else " (add --write)"))
        sys.exit(1 if problems else 0)
    kept = []
    if sheet_out is not None:
        out, enc, bom = sheet_out
        keep = os.path.join(est, KEPT_SHEET)
        if not os.path.exists(keep):
            shutil.copyfile(hoja, keep)
        with open(hoja, "wb") as fh:
            fh.write((b"\xef\xbb\xbf" if bom else b"") + "".join(out).encode(enc))
        kept.append(KEPT_SHEET)
    if roster_out is not None:
        fields, enc, delim = roster_out
        shutil.copyfile(roster, os.path.join(est, KEPT_ROSTER))
        with open(roster, "w", encoding="utf-8-sig" if enc == "utf-8" else enc, newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, delimiter=delim, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        kept.append(KEPT_ROSTER)
    if labels:
        path = os.path.join(est, MAP_FILE)
        old = ({tablas.group_key(r["moodle"]): (r["moodle"].strip(), r["grupo"].strip())
                for r in tablas.read_rows(path, ("moodle", "grupo")) if r["moodle"].strip()}
               if os.path.exists(path) else {})
        old.update({k: (g, lab) for k, (g, lab, _) in labels.items()})
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["moodle", "grupo"])
            w.writerows(sorted(old.values(), key=lambda gl: order(gl[1]) if DONE.fullmatch(gl[1]) else (0, 0)))
    print("\nwritten. Originals kept as %s.%s" % (" and ".join(kept) or "nothing (nothing to convert)",
          " The mapping is in estudiantes/%s." % MAP_FILE if labels else ""))


if __name__ == "__main__":
    espacio.guard(main)           # never a message that could carry a name
