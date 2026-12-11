"""Picture of one page of a coded copy, to show next to a doubt on screen.

Usage, from the task folder (tareas/<name>):
  python -I ../../tools/recortes.py . <code> --pagina N [--zona superior|inferior|todo]
  python -I ../../tools/recortes.py . --desde-tabla correccion/revision/casos.csv [--max-por-fila 3]
  options: --zona      superior (top half), inferior (bottom half) or todo (the whole page, default)
           --dpi 130   the resolution of the picture

It renders the page of the coded copy anonimizadas/<code>.pdf to a PNG in correccion/recortes/
(<code>_p<N>.png, or <code>_p<N>_superior.png ...) and prints its path, which the session shows
beside the question. On the direct route (no anonymizing) the coded copies still carry the
students' names, and so do these pictures: limpieza.py deletes them with the rest.

--desde-tabla <table> renders one picture per row that has a copy and a page: any review table
with the columns codigo (or a one-group grupo) and pagina, such as auditoria.csv or the tables of
revision_ta.py exportar, and an optional column zona. For casos.csv, which has one row per case,
the copies of each case come from casos_copias.csv next to it and each page from the graders'
files (correccion/, or correccion/pasada1 while correccion/ has none): at most --max-por-fila
copies per case (default 3). Rows with no page are counted, not rendered.

It reads only anonimizadas/, the table and the graders' files, never entregas/ or estudiantes/.
Prints codes, pages and paths only.
"""
import argparse
import json
import os
import re
import site
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
sys.path.append(site.getusersitepackages())
import fitz  # noqa: E402  PyMuPDF
from auditoria import groups_of, json_dir, read_table  # noqa: E402

ZONES = ("superior", "inferior", "todo")
GROUP = re.compile(r"\bS?\s*(\d{3})\s*[-_. ]?\s*G?\s*(\d{1,2})\b", re.IGNORECASE)


def render(ps, code, page, zone="todo", dpi=130):
    """Write the PNG and return its path relative to the task folder. Raises ValueError with a
    message that names only the code and the page."""
    if not re.fullmatch(r"G\d{2,}", code or ""):
        raise ValueError("%r is not a copy's code (G01, G02 ...)" % code)
    if zone not in ZONES:
        raise ValueError("zona %r: use superior, inferior or todo" % zone)
    pdf = os.path.join(ps, "anonimizadas", code + ".pdf")
    if not os.path.exists(pdf):
        raise ValueError("no coded copy %s in anonimizadas/" % code)
    with fitz.open(pdf) as doc:
        if not 1 <= page <= len(doc):
            raise ValueError("%s has %d page(s), not a page %d" % (code, len(doc), page))
        p = doc[page - 1]
        r = p.rect
        clip = {"todo": r, "superior": fitz.Rect(r.x0, r.y0, r.x1, r.y0 + r.height / 2),
                "inferior": fitz.Rect(r.x0, r.y0 + r.height / 2, r.x1, r.y1)}[zone]
        pix = p.get_pixmap(dpi=dpi, clip=clip)
    out = os.path.join(ps, "correccion", "recortes")
    os.makedirs(out, exist_ok=True)
    name = "%s_p%d%s.png" % (code, page, "" if zone == "todo" else "_" + zone)
    pix.save(os.path.join(out, name))
    return os.path.join("correccion", "recortes", name)


def to_code(text, groups):
    t = (text or "").strip()
    if t in groups:
        return t
    m = GROUP.fullmatch(t) or (GROUP.search(t) if "," not in t and ";" not in t else None)
    if m:
        lab = "S%s G%d" % (m.group(1), int(m.group(2)))
        hits = [c for c, g in groups.items() if g == lab]
        if len(hits) == 1:
            return hits[0]
    return None


def page_of(ps, code, check, cache):
    """The page the grader gave for this check, or None."""
    if code not in cache:
        f = os.path.join(json_dir(ps), code + ".json")
        cache[code] = {}
        if os.path.exists(f):
            with open(f, encoding="utf-8") as fh:
                cache[code] = {c.get("id"): c for c in json.load(fh).get("checks", [])}
    c = cache[code].get(check) or {}
    return c.get("pagina") or ((c.get("paginas") or [None])[0])


def from_table(ps, table, zone, dpi, per_row):
    path = table if os.path.isabs(table) else os.path.join(ps, table)
    if not os.path.exists(path):
        sys.exit("no table %s" % table)
    rows = read_table(path)
    groups = groups_of(ps)
    cache, wanted, no_page = {}, [], 0
    if rows and "caso" in rows[0] and "codigo" not in rows[0]:
        side = os.path.join(os.path.dirname(path), "casos_copias.csv")
        if not os.path.exists(side):
            sys.exit("casos.csv has no codes; its copies are in casos_copias.csv, which is not next to it")
        members = {}
        for r in read_table(side):
            members.setdefault((r.get("caso") or "").strip(), []).append(((r.get("codigo") or "").strip(),
                                                                           (r.get("check") or "").strip()))
        for r in rows:
            for code, check in members.get((r.get("caso") or "").strip(), [])[:per_row]:
                pg = page_of(ps, code, check, cache)
                if pg:
                    wanted.append((code, int(pg), zone, (r.get("caso") or "").strip() + " " + check))
                else:
                    no_page += 1
    else:
        for r in rows:
            code = to_code(r.get("codigo") or r.get("grupo"), groups)
            if not code:
                continue
            pg = str(r.get("pagina") or "").strip()
            pg = int(pg) if pg.isdigit() else page_of(ps, code, (r.get("check") or "").strip(), cache)
            if not pg:
                no_page += 1
                continue
            z = (r.get("zona") or "").strip().lower() or zone
            wanted.append((code, int(pg), z, (r.get("check") or "").strip()))
    done, what_of = {}, {}
    for code, pg, z, what in wanted:
        key = (code, pg, z)
        what_of.setdefault(key, [])
        if what and what not in what_of[key]:
            what_of[key].append(what)
        if key not in done:
            try:
                done[key] = render(ps, code, pg, z, dpi)
            except ValueError as e:
                done[key] = None
                print("  skipped: %s" % e)
    for key, png in done.items():
        if png:
            print("%s  %s page %d%s: %s" % (png, key[0], key[1], "" if key[2] == "todo" else " (%s)" % key[2],
                                           ", ".join(what_of[key])))
    made = sum(1 for v in done.values() if v)
    print("%d picture(s) in correccion/recortes/ from %d row(s) of %s%s" % (
        made, len(rows), os.path.basename(path), "; %d copy and check(s) with no page" % no_page if no_page else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 usage="python -I ../../tools/recortes.py . <code> --pagina N [--zona ...] | "
                                       ". --desde-tabla <table>")
    ap.add_argument("carpeta")
    ap.add_argument("codigo", nargs="?")
    ap.add_argument("--pagina", type=int)
    ap.add_argument("--zona", choices=ZONES, default="todo")
    ap.add_argument("--desde-tabla")
    ap.add_argument("--max-por-fila", type=int, default=3)
    ap.add_argument("--dpi", type=int, default=130)
    a = ap.parse_args()
    ps = a.carpeta
    if not os.path.isdir(os.path.join(ps, "anonimizadas")):
        sys.exit("no anonimizadas/ here: run this from the task folder (tareas/<name>), with . as the folder")
    if not 50 <= a.dpi <= 300:
        sys.exit("--dpi must be between 50 and 300")
    if a.desde_tabla:
        if a.codigo or a.pagina:
            sys.exit("give either a code and --pagina, or --desde-tabla, not both")
        from_table(ps, a.desde_tabla, a.zona, a.dpi, max(1, a.max_por_fila))
        return
    if not a.codigo or not a.pagina:
        sys.exit("say which copy and page: recortes.py . G07 --pagina 3 (or --desde-tabla <table>)")
    try:
        print(render(ps, a.codigo, a.pagina, a.zona, a.dpi))
    except ValueError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:      # no path, no traceback: they could hold a student's name
        if os.environ.get("CORRECCION_DEBUG") == "1":
            raise
        sys.exit("recortes.py failed: %s (CORRECCION_DEBUG=1 shows the details)" % type(e).__name__)
