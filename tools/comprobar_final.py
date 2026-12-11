"""
Quick check before anything is uploaded to Moodle: one line per check, OK, CHECK or FAIL.

    cd "tareas/<name>" && python -I ../../tools/comprobar_final.py .

  OK     nothing to do
  CHECK  a person confirms (the list says what), then uploads
  FAIL   fix it first, then run this again

The checks, in the order the work is done:
  1 key and files   every code's file is in entregas/, no file without a code, no row twice
  2 groups          every graded copy has a group, no group twice; groups not confirmed by
                    the students' names (fuente in grupos.csv) are listed for a look
  3 coverage        every roster group of the graded seminars has a copy or is in
                    anonimizadas/sin_entrega.csv; a group whose files could not be brought in
                    (anonimizadas/no_importados.csv: images that could not be read, online text,
                    other types) is a CHECK even when it is in sin_entrega.csv: it did send something
  4 grading         every copy graded, no open flag, notas.csv rebuilt after the last change
  5 commented PDFs  correccion/ and final/ rebuilt after the grades changed
  6 originals       each original is the same work as its copy in anonimizadas/ (pages and text),
                    and final/ has the original's pages: a wrong file under a code shows here
  7 late groups     correccion/tardias.csv against the worksheet's Estado / Status ("retrasada",
                    "late"): a late group graded in full, or a halved group that was not late, is
                    listed to confirm
  8 Moodle          final/moodle/ (tools/moodle.py): the worksheet's grades equal notas.csv (halved
                    for the groups in tardias.csv), the files are newer than the grades, the ZIPs
                    are sound and under moodle_zip_limit_mb (curso.json, default 500)
  9 copying and AI  every proposal the TA confirmed (correccion/copias_confirmadas.csv, written by
                    revision_ta.py aplicar-copias) was applied as politicas.md says: that exercise
                    (its block 0 in notas.csv), the whole submission (grade 0), half the grade
                    (mitad.csv, mitad 1 in notas.csv) or a note only (aviso_ia.csv). A row in
                    copias.csv or aviso_ia.csv that no confirmation explains is a CHECK

Tables may come back from Excel saved with ";" or as cp1252. With CORRECCION_DEBUG=1 an unexpected
error shows its full traceback (on this computer only).

Moodle's column titles are read in Spanish or English (tools/curso.py); tested only in Spanish.

Reads entregas/, estudiantes/ and final/, which hold students' names. Like the other tools, it
prints only codes, groups and counts, also when something fails.
"""
import csv
import glob
import json
import os
import re
import sys
import unicodedata
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
import curso
import espacio
import tablas

sys.stdout.reconfigure(encoding="utf-8")
try:
    import site
    sys.path.append(site.getusersitepackages())    # -I hides it; PyMuPDF often lives there
    import fitz
    fitz.TOOLS.mupdf_display_errors(False)
except Exception:
    fitz = None

GROUP = re.compile(r"\b[sS]\s*(\d{3})\s*[-_.,]?\s*[gG]\s*(\d{1,2})\b")
EXTS = (".pdf", ".docx", ".odt", ".doc")
results = []                                        # (status, title, details)


def label(text):
    m = GROUP.search(text or "")
    return "S%s G%d" % (m.group(1), int(m.group(2))) if m else ""


def order(g):
    s, n = g.split()
    return s, int(n[1:])


def nfc(s):
    return unicodedata.normalize("NFC", s)


def tokens(text):
    t = unicodedata.normalize("NFKD", text)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return {w for w in re.split(r"[^0-9a-zñç]+", t) if len(w) >= 3}


def report(status, title, *details):
    results.append((status, title, [d for d in details if d]))


def rows(path):
    """The rows of a CSV (UTF-8 or cp1252, "," or ";"), or None if there is no such file."""
    return tablas.read_rows(path) if os.path.exists(path) else None


def number(v):
    try:
        return float(str(v).strip().replace(",", "."))
    except ValueError:
        return None


def col(r, name):
    """A row's value for a Moodle column, whatever the export's language (see curso.py)."""
    return r.get(curso.column(r.keys(), name) or name)


def mtime(path):
    return os.path.getmtime(path) if os.path.exists(path) else 0


def listing(items, limit=40):
    items = list(items)
    return ", ".join(items[:limit]) + (" … (%d in all)" % len(items) if len(items) > limit else "")


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    espacio.check_options(sys.argv[1:])
    ps = os.path.abspath(sys.argv[1])
    ent, anon, corr, final = (os.path.join(ps, d) for d in ("entregas", "anonimizadas", "correccion", "final"))
    moodle_dir = os.path.join(final, "moodle")

    # What is graded: the copies of the rubric's seminars (all of them if it names none).
    seminars = ()
    if os.path.exists(os.path.join(ps, "rubrica.json")):
        seminars = tuple(json.load(open(os.path.join(ps, "rubrica.json"), encoding="utf-8")).get("seminarios") or ())
    codes = sorted((os.path.basename(p)[:-4] for p in glob.glob(os.path.join(anon, "G*.pdf"))), key=tablas.code_order)
    table = {r["codigo"].strip(): r for r in rows(os.path.join(anon, "grupos.csv")) or []}
    group = {c: (table.get(c, {}).get("grupo") or "").strip() for c in codes}
    graded = [c for c in codes if not seminars or group[c].startswith(seminars)]

    # 1 key and files
    key = rows(os.path.join(ent, "clave_grupos.csv")) or []
    file_of = {r["codigo"]: nfc(r["archivo_original"]) for r in key}
    files = {nfc(f): f for f in os.listdir(ent)} if os.path.isdir(ent) else {}
    subs = {f for f in files if f.lower().endswith(EXTS) and not f.startswith(("~$", "revisar_"))}
    gone = [c for c in codes if c in file_of and file_of[c] not in files]
    no_row = [c for c in codes if c not in file_of]
    no_copy = sorted(c for c in file_of if c not in codes)
    uncoded = len(subs - set(file_of.values()))
    twice = sorted({r["codigo"] for r in key if [x["codigo"] for x in key].count(r["codigo"]) > 1} |
                   {c for c, f in file_of.items() if list(file_of.values()).count(f) > 1})
    bad = gone or no_row or no_copy or uncoded or twice
    report("FAIL" if bad else "OK", "1 key and files: %d codes, %d submission files" % (len(codes), len(subs)),
           gone and "file gone for: " + listing(gone),
           no_row and "copy with no row in the key: " + listing(no_row),
           no_copy and "row in the key but no copy in anonimizadas/: " + listing(no_copy),
           uncoded and "%d file(s) with no code: run the anonymizer" % uncoded,
           twice and "in two rows of the key: " + listing(twice))

    # 2 groups
    seen = {}
    for c in graded:
        seen.setdefault(group[c], []).append(c)
    none = [c for c in codes if not group[c]]
    dup = ["%s (%s)" % (g, ", ".join(cs)) for g, cs in sorted(seen.items()) if g and len(cs) > 1]
    unsure = ["%s %s (%s)" % (c, group[c], "hand" if (table[c].get("fuente") or "").startswith("a mano")
                                       else table[c].get("fuente") or "no source")
              for c in graded if group[c] and (table.get(c, {}).get("fuente") or "") not in ("nombres", "nombres y etiqueta")]
    report("FAIL" if none or dup else "CHECK" if unsure else "OK",
           "2 groups: %d copies graded%s" % (len(graded), " (seminars %s)" % ", ".join(seminars) if seminars else ""),
           none and "no group: " + listing(none),
           dup and "the same group twice: " + listing(dup),
           unsure and "not confirmed by the students' names, check against Moodle's groups: " + listing(unsure))

    # 3 coverage
    roster = os.path.join(ps, "estudiantes", "roster.csv")   # only this folder's own class list
    have = {group[c] for c in graded if group[c]}
    sems = set(seminars) or {(r.get("grupo") or "").split()[0] for r in table.values() if (r.get("grupo") or "").strip()}
    on_roster = {label(col(r, "Grupos")) for r in rows(roster) or []} - {""}
    on_roster = {g for g in on_roster if g.split()[0] in sems}
    excused = {label(r.get("grupo")) for r in rows(os.path.join(anon, "sin_entrega.csv")) or []} - {""}
    missing = sorted(on_roster - have - excused, key=order)
    both = sorted(have & excused, key=order)
    lost = {label(r.get("grupo")): r for r in rows(os.path.join(anon, "no_importados.csv")) or []}
    dropped = sorted((set(lost) - {""} - have) & (on_roster | excused), key=order)
    if not on_roster:
        report("CHECK", "3 coverage: no roster with a Grupos (Groups) column found, so not checked",
               dropped and "NOT IMPORTED, files the tools could not use: " + listing(
                   "%s (%s)" % (g, lost[g].get("tipos") or "?") for g in dropped))
    else:
        report("FAIL" if missing or both else "CHECK" if dropped else "OK",
               "3 coverage: %d roster groups; %d graded; %d with no submission (sin_entrega.csv)"
               % (len(on_roster), len(on_roster & have), len(on_roster & excused)),
               missing and "no copy and not in sin_entrega.csv: " + listing(missing),
               both and "in sin_entrega.csv but with a copy: " + listing(both),
               dropped and "NOT IMPORTED: they sent files the tools could not use (anonimizadas/no_importados.csv); "
                           "confirm someone looked at them before they count as sending nothing: " + listing(
                               "%s (%s)" % (g, lost[g].get("tipos") or "?") for g in dropped))

    # 4 grading
    notas = {r["codigo"]: r for r in rows(os.path.join(corr, "notas.csv")) or []}
    no_json, broken, flags, newest = [], [], [], 0
    data = {}
    for c in graded:
        p = os.path.join(corr, c + ".json")
        if not os.path.exists(p):
            no_json.append(c); continue
        newest = max(newest, mtime(p))
        try:
            data[c] = json.load(open(p, encoding="utf-8"))
        except Exception:
            broken.append(c); continue
        n = sum(bool(k.get("revisar")) for k in data[c].get("checks", []))
        if n:
            flags.append("%s (%d)" % (c, n))
    not_in = [c for c in graded if c not in notas]
    stale = notas and mtime(os.path.join(corr, "notas.csv")) < newest
    report("FAIL" if no_json or broken or flags or not_in or stale else "OK",
           "4 grading: %d graded, %d rows in notas.csv" % (len(data), len(notas)),
           no_json and "not graded: " + listing(no_json),
           broken and "JSON does not parse: " + listing(broken),
           flags and "open flags (revisar): " + listing(flags),
           not_in and "missing from notas.csv: " + listing(not_in),
           stale and "a JSON changed after notas.csv: run finish_grading.py again")

    # 5 commented PDFs
    name = lambda c: (group[c].replace(" ", "_") if group[c] else c) + "_comentado.pdf"
    old_c = [c for c in graded if c in data and mtime(os.path.join(corr, name(c))) < mtime(os.path.join(corr, c + ".json"))]
    old_f = [c for c in graded if c in data and mtime(os.path.join(final, name(c))) < mtime(os.path.join(corr, name(c)))]
    report("FAIL" if old_c or old_f else "OK", "5 commented PDFs",
           old_c and "correccion/ PDF missing or older than its JSON (run finish_grading.py): " + listing(old_c),
           old_f and "final/ PDF missing or older than correccion/'s (run notas_a_originales.py): " + listing(old_f))

    # 6 originals: the same work as the copy, the same pages in final/
    wrong, pages, unread = [], [], []
    route = "anonymized copies"
    try:                                                         # anonimizadas/modo.json, see the anonymizer
        if not json.load(open(os.path.join(anon, "modo.json"), encoding="utf-8")).get("anonimizar", True):
            route = "coded copies, NOT anonymized"
    except Exception:
        pass                                                     # no modo.json: shown as anonymized
    if fitz is None:
        report("CHECK", "6 originals: PyMuPDF not found, not checked")
    else:
        for c in graded:
            f = files.get(file_of.get(c, ""))
            if not f:
                continue                                         # reported in 1
            try:
                copy = fitz.open(os.path.join(anon, c + ".pdf"))
                ct, cp = set().union(*[tokens(p.get_text()) for p in copy]), copy.page_count
                copy.close()
                fp = os.path.join(final, name(c))
                if os.path.exists(fp):
                    with fitz.open(fp) as d:
                        if d.page_count != cp:
                            pages.append("%s (copy %d, final %d)" % (c, cp, d.page_count))
                if not f.lower().endswith(".pdf"):
                    continue                                     # .docx: final/ shows the pages
                with fitz.open(os.path.join(ent, f)) as d:
                    ot, op = set().union(*[tokens(p.get_text()) for p in d]), d.page_count
                if op != cp:
                    pages.append("%s (original %d, copy %d)" % (c, op, cp))
                if len(ct) >= 50 and len(ct & ot) / len(ct) < 0.9:
                    wrong.append("%s (%.0f%% of the copy's words)" % (c, 100 * len(ct & ot) / len(ct)))
            except Exception as e:
                unread.append("%s (%s)" % (c, type(e).__name__))
        report("FAIL" if wrong or pages else "CHECK" if unread else "OK",
               "6 originals: each original against its copy (%s)" % route,
               wrong and "the original is not the copy's work (another file under this code?): " + listing(wrong),
               pages and "pages differ: " + listing(pages),
               unread and "could not be read: " + listing(unread))

    # 7 late groups
    tard = rows(os.path.join(corr, "tardias.csv"))
    late = {label(r.get("grupo")) for r in tard or []} - {""}
    sheet = rows(os.path.join(ps, "estudiantes", "hoja_calificaciones.csv"))
    graded_groups = {group[c] for c in graded if group[c]}
    by_estado = set()
    for r in sheet or []:
        g = label(col(r, "Grupo"))
        if g in graded_groups and curso.LATE.search(col(r, "Estado") or ""):
            by_estado.add(g)
    if tard is None:
        report("FAIL", "7 late groups: correccion/tardias.csv is missing",
               "it lists the groups graded at half marks (one column, grupo); with none, leave only the header")
    else:
        full = sorted(by_estado - late, key=order)
        not_late = sorted(late - by_estado, key=order) if sheet else []
        unknown = sorted(late - graded_groups, key=order)
        report("FAIL" if unknown else "CHECK" if full or not_late else "OK",
               "7 late groups: %d halved (%s)%s" % (len(late), listing(sorted(late, key=order)) or "none",
                                                    "" if sheet else "; no worksheet yet, Estado not compared"),
               unknown and "in tardias.csv but not graded: " + listing(unknown),
               full and "late in Moodle but graded in full: confirm each was excused: " + listing(full),
               not_late and "halved but not late in Moodle: confirm: " + listing(not_late))

    # 8 Moodle files
    out_csv = os.path.join(moodle_dir, "calificaciones.csv")
    zips = sorted(glob.glob(os.path.join(moodle_dir, "retroalimentacion_*.zip")))
    if not os.path.exists(out_csv) and not zips:
        report("CHECK", "8 Moodle: final/moodle/ not written yet (run tools/moodle.py)")
    else:
        problems = []
        hard = curso.zip_limit(curso.load(ps))[0]
        grade = {}
        for r in notas.values():
            try:
                x = float(str(r.get("nota_final", "")).replace(",", "."))
            except ValueError:
                continue
            g = (r.get("grupo") or "").strip()
            grade[g] = x / 2 if g in late else x
        differ, rowsn = set(), 0
        # moodle.py --escalar writes on the assignment's scale (say out of 100): compare on it
        try:
            rb = json.load(open(os.path.join(ps, "rubrica.json"), encoding="utf-8"))["bloques"]
            top = sum(b.get("peso", 1) * sum(c["max"] for c in b["checks"]) for b in rb)
            num = lambda v: float(v.replace(".", "").replace(",", ".") if "," in v else v)
            mx = {round(num(str(col(r, "Calificación máxima") or "").strip()), 4)
                  for r in rows(out_csv) or [] if str(col(r, "Calificación máxima") or "").strip()}
            factor = (mx.pop() / top) if len(mx) == 1 and top else 1.0
        except Exception:
            factor = 1.0
        if abs(factor - 1) > 1e-9:
            grade = {g: x * factor for g, x in grade.items()}
            problems_scale = "grades on the assignment's scale (x%s)" % ("%g" % factor).replace(".", ",")
        else:
            problems_scale = ""
        for r in rows(out_csv) or []:
            g = label(col(r, "Grupo"))
            v = (col(r, "Calificación") or "").strip().replace(",", ".")
            if g in grade and v:
                rowsn += 1
                try:
                    if abs(float(v) - grade[g]) > 0.001:
                        differ.add(g)
                except ValueError:
                    differ.add(g)
        if not os.path.exists(out_csv):
            problems.append("calificaciones.csv is missing")
        elif mtime(out_csv) < max(mtime(os.path.join(corr, "notas.csv")), mtime(os.path.join(corr, "tardias.csv"))):
            problems.append("calificaciones.csv is older than notas.csv or tardias.csv: run tools/moodle.py --write")
        if differ:
            problems.append("worksheet grade differs from notas.csv%s: %s"
                            % (" (halved for late groups)" if late else "", listing(sorted(differ, key=order))))
        newest_pdf = max([mtime(os.path.join(final, name(c))) for c in graded] or [0])
        for z in zips:
            try:
                with zipfile.ZipFile(z) as zz:
                    if zz.testzip() is not None:
                        problems.append("%s: CRC failed" % os.path.basename(z))
            except Exception:
                problems.append("%s: not a valid ZIP" % os.path.basename(z))
            if mtime(z) < newest_pdf:
                problems.append("%s is older than a PDF in final/: run tools/moodle.py --write" % os.path.basename(z))
            if os.path.getsize(z) > hard:
                problems.append("%s is over Moodle's limit of %g MB (moodle_zip_limit_mb)"
                                % (os.path.basename(z), hard / 1e6))
        if not zips:
            problems.append("no feedback ZIP in final/moodle/")
        report("FAIL" if problems else "CHECK" if problems_scale else "OK",
               "8 Moodle: %d worksheet rows with a grade checked; %d ZIP(s)%s"
               % (rowsn, len(zips), "; " + problems_scale + ": confirm the assignment's maximum" if problems_scale else ""),
               *problems)

    # 9 copying and AI: each confirmation applied as the policy says
    check_copies(ps, corr, notas)

    for status, title, details in results:
        print("%-5s  %s" % (status, title))
        for d in details:
            print("       - " + d)
    fails = sum(s == "FAIL" for s, _, _ in results)
    checks = sum(s == "CHECK" for s, _, _ in results)
    print()
    print("NOT READY: %d check(s) failed" % fails if fails else
          "READY once a person confirms the %d CHECK line(s)" % checks if checks else "READY to upload")
    if fails:
        sys.exit(1)                      # so a script can stop on it; CHECK lines still exit 0


def check_copies(ps, corr, notas):
    record = rows(os.path.join(corr, "copias_confirmadas.csv"))
    cop = rows(os.path.join(corr, "copias.csv")) or []
    avi = rows(os.path.join(corr, "aviso_ia.csv")) or []
    half = rows(os.path.join(corr, "mitad.csv")) or []
    prop = rows(os.path.join(corr, "propuestas_copia.csv"))
    if record is None and not (cop or avi or prop):
        report("OK", "9 copying and AI: nothing proposed or confirmed")
        return
    if record is None:
        report("CHECK", "9 copying and AI: no record of the TA's confirmations (correccion/copias_confirmadas.csv)",
               prop and "proposals in propuestas_copia.csv: run revision_ta.py copias, and aplicar-copias once the "
                        "TA has answered",
               (cop or avi) and "copias.csv / aviso_ia.csv have rows, but no confirmation explains them: "
                                "confirm them with the TA (revision_ta.py copias)")
        return
    try:
        blocks = [b["id"] for b in json.load(open(os.path.join(ps, "rubrica.json"), encoding="utf-8"))["bloques"]]
    except Exception:
        blocks = []
    by_group = {(r.get("grupo") or "").strip(): r for r in notas.values()}
    in_cop = {((r.get("grupo") or "").strip(), (r.get("bloque") or "").strip()) for r in cop}
    in_avi = {(r.get("grupo") or "").strip() for r in avi}
    in_half = {label(r.get("grupo")) for r in half} - {""}
    wrong, explained = [], set()
    for r in record:
        g, cost, b = (r.get("grupo") or "").strip(), (r.get("coste") or "").strip(), (r.get("bloque") or "").strip()
        n = by_group.get(g, {})
        what = "%s %s (%s)" % (g, r.get("tipo") or "?", cost or "?")
        if not n:
            wrong.append(what + ": not in notas.csv")
            continue
        if cost == "ejercicio":
            explained.add((g, b))
            if (g, b) not in in_cop:
                wrong.append(what + ": block %s not in copias.csv" % b)
            elif number(n.get(b)) != 0:
                wrong.append(what + ": block %s is %s in notas.csv, not 0 (run finish_grading.py)" % (b, n.get(b)))
        elif cost == "entrega":
            explained.update((g, x) for x in blocks)
            if any((g, x) not in in_cop for x in blocks):
                wrong.append(what + ": not every block is in copias.csv")
            elif number(n.get("nota_final")) != 0:
                wrong.append(what + ": nota_final is %s, not 0 (run finish_grading.py)" % n.get("nota_final"))
        elif cost == "mitad":
            if g not in in_half:
                wrong.append(what + ": not in mitad.csv")
            elif str(n.get("mitad")).strip() != "1":
                wrong.append(what + ": notas.csv does not halve it (run finish_grading.py)")
        elif cost == "nota":
            explained.add((g, "aviso"))
            if g not in in_avi:
                wrong.append(what + ": not in aviso_ia.csv")
            elif str(n.get("aviso_ia")).strip() != "1":
                wrong.append(what + ": notas.csv has no note for it (run finish_grading.py)")
        else:
            wrong.append(what + ": unknown cost")
    loose = sorted({"%s %s" % x for x in in_cop if x not in explained} |
                   {"%s (note)" % g for g in in_avi if (g, "aviso") not in explained})
    report("FAIL" if wrong else "CHECK" if loose else "OK",
           "9 copying and AI: %d confirmation(s), each applied as politicas.md says" % len(record),
           wrong and "not applied as confirmed: " + listing(wrong),
           loose and "in copias.csv / aviso_ia.csv with no confirmation (written by hand?): " + listing(loose))


if __name__ == "__main__":
    espacio.guard(main)      # never an error message that could carry a name, a field value or a path
