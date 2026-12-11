"""Reading files for the graders: each submission in a few PDFs of at most 10 pages.

Usage, from the task folder (tareas/<name>):
  python -I ../../tools/lectura.py . lectura                  every copy in anonimizadas/
  python -I ../../tools/lectura.py . lectura G01 G02 ...      only these
  python -I ../../tools/lectura.py . lectura2 --paginas G12:3,5 G05:7 ...   (second pass;
                                                        segunda_pasada.py runs this)

For each code it reads anonimizadas/<Gnn>.pdf and writes, in <out>/<Gnn>/:
  lectura_1.pdf, lectura_2.pdf ...  each page of the submission (with its text
      layer); after it, every picture on that page (a photo, scan or screenshot
      covering at least 5% of the page) on a page of its own; after that, the
      four overlapping close-ups of the picture when it holds more detail than
      a whole page shows. Every added page has a label in its top margin, such
      as "Página 5 · imagen 1 · detalle 2 de 4 (arriba a la derecha)".
      At most 10 pages per file: the Read tool reads a file of up to 10 pages
      whole, and refuses these files when asked for a page range.
  texto.txt     the typed text of each page.
  paginas.json  per page: characters of typed text, share covered by pictures.
  leer.txt      the grader's REQUIRED list: the solution's reading files and
      those of every past solution in the rubric's "referencias_copia" (not
      with --paginas), this submission's reading files, and texto.txt.
And <out>/solucion/lectura_1.pdf ... (solucion.pdf), and
<out>/referencias/<name>/lectura_1.pdf ... for each file in "referencias_copia".

With --paginas, only the pages listed for each code go into its reading files
(for the final pass), and texto.txt still covers every page.

Image budget. The rubric's "imagenes" (all optional) decides how many pictures and
close-ups go into the reading files, which is most of what a copy costs to grade:
  detalles                "auto" (default): close-ups only where a picture is likely to
                          hold what the page cannot show: it covers at least 35% of its
                          page and the page has under 600 characters of typed text, or it
                          covers 20% of a page with under 100 characters (handwriting
                          photographed or scanned), or it covers 25% and holds more than
                          twice the detail a single crop shows (a graph or a table);
                          "siempre": for every picture with more detail than a page
                          shows; "nunca": none.
  max_detalles_por_copia  pictures per copy that get close-ups (default 6; each adds 4 pages)
  max_imagenes_por_copia  pictures per copy cropped on their own page (default 16, the
                          largest first; 0 = no limit). The whole page is always included.
  lado_max                longest side in pixels of crops and close-ups (default 1500)

Prints only codes and counts. Delete <out> when grading is over.
"""
import glob
import json
import math
import os
import site
import subprocess
import sys

sys.path.append(site.getusersitepackages())
import fitz  # PyMuPDF

MAX_SIDE = 1500
MAX_PIXELS = 1_150_000
OVERLAP = 0.12
MIN_PICTURE = 0.05
MORE_DETAIL = 1.5
# "auto" close-ups: (share of the page a picture covers, typed characters on the page below
# which they are made), or a share and how many times more detail than a crop shows
AUTO_RULES = [(0.35, 600), (0.20, 100)]
AUTO_DETAIL = (0.25, 2.0)
BAND = 22            # pt, label band above each reading page
WIDTH = 595          # pt, width of the pages that hold pictures and close-ups
PART = 10            # pages per reading file
WHERE = {1: "arriba a la izquierda", 2: "arriba a la derecha", 3: "abajo a la izquierda",
         4: "abajo a la derecha"}


def fit(rect):
    w, h = rect.width, rect.height
    return min(MAX_SIDE / max(w, h), math.sqrt(MAX_PIXELS / (w * h)))


def tiles(rect, n=2):
    tw = rect.width / (n - (n - 1) * OVERLAP)
    th = rect.height / (n - (n - 1) * OVERLAP)
    return [fitz.Rect(rect.x0 + c * tw * (1 - OVERLAP), rect.y0 + r * th * (1 - OVERLAP),
                      min(rect.x0 + c * tw * (1 - OVERLAP) + tw, rect.x1),
                      min(rect.y0 + r * th * (1 - OVERLAP) + th, rect.y1))
            for r in range(n) for c in range(n)]


def pictures(page):
    area = abs(page.rect)
    out = []
    for info in page.get_image_info():
        clip = fitz.Rect(info["bbox"]) & page.rect
        if clip.is_empty or abs(clip) < MIN_PICTURE * area:
            continue
        bbox = fitz.Rect(info["bbox"])
        own = max(info["width"] / max(bbox.width, 1e-6), info["height"] / max(bbox.height, 1e-6))
        out.append((clip, own))
    return out


def label(page, text):
    page.insert_text((14, BAND - 7), text, fontsize=10, fontname="helv", color=(0.1, 0.25, 0.5))


def add_original(out, src, pno, text):
    r = src[pno].rect
    page = out.new_page(width=r.width, height=r.height + BAND)
    page.show_pdf_page(fitz.Rect(0, BAND, r.width, r.height + BAND), src, pno)
    label(page, text)


def add_crop(out, src_page, clip, zoom, text):
    pix = src_page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip)
    h = WIDTH * pix.height / pix.width
    page = out.new_page(width=WIDTH, height=h + BAND)
    page.insert_image(fitz.Rect(0, BAND, WIDTH, h + BAND), stream=pix.tobytes("jpeg", jpg_quality=88))
    label(page, text)


def save_parts(doc, folder):
    """Splits doc into files of at most PART pages; returns their paths."""
    paths = []
    for k, start in enumerate(range(0, doc.page_count, PART), 1):
        part = fitz.open()
        part.insert_pdf(doc, from_page=start, to_page=min(start + PART, doc.page_count) - 1)
        path = os.path.join(folder, f"lectura_{k}.pdf")
        part.save(path, garbage=4, deflate=True)
        part.close()
        paths.append(path)
    return paths


def set_side(n):
    global MAX_SIDE, MAX_PIXELS
    MAX_SIDE, MAX_PIXELS = int(n), int(n * n * 0.511)


def load_budget(P):
    """The rubric's "imagenes" settings, with their defaults."""
    try:
        b = json.load(open(os.path.join(P, "rubrica.json"), encoding="utf-8")).get("imagenes") or {}
    except (OSError, ValueError, TypeError):
        b = {}
    return {"detalles": b.get("detalles", "auto"), "max_detalles": b.get("max_detalles_por_copia", 6),
            "max_imagenes": b.get("max_imagenes_por_copia", 16), "lado_max": b.get("lado_max", 1500)}


def build(pdf, folder, solution=False, only=None, title="Solución", budget=None):
    budget = budget or load_budget(None)
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        if f.startswith("lectura_") and f.endswith(".pdf"):
            os.remove(os.path.join(folder, f))
    src = fitz.open(pdf)          # full resolution: pictures and close-ups are cut from it
    light = fitz.open(pdf)        # the same with its photos shrunk, for whole pages
    try:
        light.rewrite_images(dpi_threshold=160, dpi_target=150, quality=85)
    except Exception:
        pass
    out = fitz.open()
    info, texts, found, cand = {}, [], {}, []
    for pno in range(src.page_count):
        page, p = src[pno], pno + 1
        text = page.get_text().strip()
        texts.append(f"=== Página {p} ===\n{text or '(sin texto escrito a máquina: ver la imagen)'}\n")
        pics = pictures(page)
        area = abs(page.rect)
        info[p] = {"caracteres_texto": len(text),
                   "parte_con_imagenes": round(min(sum(abs(c) for c, _ in pics) / area, 1.0), 2)}
        if solution or (only is not None and p not in only):
            continue
        found[pno] = pics
        for j, (clip, own) in enumerate(pics):
            big = abs(clip) / area
            ratio = own / fit(clip)
            more = ratio > MORE_DETAIL
            auto = any(big >= sh and len(text) < ch for sh, ch in AUTO_RULES) or \
                (big >= AUTO_DETAIL[0] and ratio >= AUTO_DETAIL[1])
            wants = more and (budget["detalles"] == "siempre" or (budget["detalles"] == "auto" and auto))
            cand.append((big, pno, j, wants))
    cand.sort(reverse=True)                                    # the largest pictures first
    crops = {(pno, j) for _, pno, j, _ in cand[:budget["max_imagenes"] or None]}
    details = set()
    for _, pno, j, wants in cand:
        if wants and (pno, j) in crops and len(details) < (budget["max_detalles"] or 10**6):
            details.add((pno, j))
    for pno in range(src.page_count):
        if only is not None and pno + 1 not in only:
            continue
        p = pno + 1
        if solution:
            add_original(out, light, pno, f"{title} · página {p}")
            continue
        add_original(out, light, pno, f"Página {p} (completa)")
        for j, (clip, own) in enumerate(found.get(pno, []), 0):
            if (pno, j) not in crops:
                continue
            add_crop(out, src[pno], clip, min(fit(clip), own), f"Página {p} · imagen {j + 1}")
            if (pno, j) in details:
                for k, sub in enumerate(tiles(clip), 1):
                    add_crop(out, src[pno], sub, min(fit(sub), own),
                             f"Página {p} · imagen {j + 1} · detalle {k} de 4 ({WHERE[k]})")
    paths = save_parts(out, folder) if out.page_count else []
    reading_pages = out.page_count
    out.close(), src.close(), light.close()
    if not solution:
        with open(os.path.join(folder, "texto.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(texts))
        with open(os.path.join(folder, "paginas.json"), "w", encoding="utf-8") as fh:
            json.dump(info, fh, indent=1)
    return paths, reading_pages, (len(cand), len(details))


def shared_files(out):
    """The solution's reading files, then those of each past solution, in a fixed order."""
    found = []
    for folder in [os.path.join(out, "solucion")] + sorted(glob.glob(os.path.join(out, "referencias", "*"))):
        if os.path.isdir(folder):
            found += sorted(os.path.join(folder, f) for f in os.listdir(folder)
                            if f.startswith("lectura_") and f.endswith(".pdf"))
    return found


def write_list(folder, files):
    with open(os.path.join(folder, "leer.txt"), "w", encoding="utf-8") as fh:
        fh.write("REQUIRED: read every file in this list, whole, in this order, before you write "
                 "anything. Never use the Read tool's pages option.\n")
        fh.write("".join(os.path.abspath(f) + "\n" for f in files))


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    P, out, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
    if rest and rest[0] == "--una":           # internal: one submission in this process
        code, pages = rest[1], rest[2]
        only = None if pages == "*" else {int(x) for x in pages.split(",") if x}
        folder = os.path.join(out, code)
        budget = load_budget(P)
        set_side(budget["lado_max"])
        paths, n, (n_pics, n_det) = build(os.path.join(P, "anonimizadas", f"{code}.pdf"), folder, only=only,
                                          budget=budget)
        shared = [] if only is not None else shared_files(out)
        write_list(folder, shared + paths + [os.path.join(folder, "texto.txt")])
        mb = sum(os.path.getsize(x) for x in paths) / 1e6
        print(f"{code}: {n} reading pages in {len(paths)} files ({mb:.1f} MB), {n_pics} pictures, {n_det} with close-ups")
        return
    only = {}
    if rest and rest[0] == "--paginas":
        for item in rest[1:]:
            code, pages = item.split(":")
            only[code] = pages
        codes = list(only)
    else:
        codes = rest or sorted(f[:-4] for f in os.listdir(os.path.join(P, "anonimizadas"))
                               if f.startswith("G") and f.endswith(".pdf"))
        sol, n, _ = build(os.path.join(P, "solucion.pdf"), os.path.join(out, "solucion"), solution=True)
        print(f"solucion: {n} reading pages in {len(sol)} files")
        try:
            refs = json.load(open(os.path.join(P, "rubrica.json"), encoding="utf-8")).get("referencias_copia", [])
        except (OSError, ValueError):
            refs = []
        for ref in refs:
            name = os.path.splitext(os.path.basename(ref))[0]
            files, n, _ = build(os.path.join(P, ref), os.path.join(out, "referencias", name), solution=True,
                                title=f"Referencia {name}")
            print(f"{ref}: {n} reading pages in {len(files)} files")
    # One process per submission, and a second try if it fails: PyMuPDF can crash now and
    # then on large files.
    failed = []
    for code in codes:
        cmd = [sys.executable, "-I", os.path.abspath(__file__), P, out, "--una", code,
               only.get(code, "*") if only else "*"]
        if subprocess.run(cmd).returncode and subprocess.run(cmd).returncode:
            failed.append(code)
    if failed:
        sys.exit(f"failed: {' '.join(failed)}")


if __name__ == "__main__":
    main()
