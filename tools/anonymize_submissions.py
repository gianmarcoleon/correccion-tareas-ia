"""
Anonymize students' problem-set submissions before anyone (or any AI) grades
them, without a model ever reading the names. Anonymizing is optional: with
--sin-anonimizar the script only gives each submission a code and finds its seminar
group, and the copies keep their content (names included).

    python -I anonymize_submissions.py <PS folder> (--anonimizar | --sin-anonimizar)
                                       [--again | --all]
                                       [--from <folder> [--dry-run]] [--sin-ocr] [roster.csv]

  --anonimizar  the default route: names, IDs and e-mails are removed from the copies.
  --sin-anonimizar
                the direct route: copies are coded (G01.pdf ...) but NOT redacted. A
                grader sees the names and IDs written in them. No OCR, no review files,
                no tapar.csv. Everything else (codes, key, groups, coverage, duplicates)
                is the same, so the rest of the procedure does not change.
                The choice is the TA's: the script never picks one. It is written to
                anonimizadas/modo.json and every later run keeps it. Without a flag, a
                folder that already has a modo.json uses it; a folder with copies and no
                modo.json (made before this option existed) counts as --anonimizar; an
                empty folder stops and asks. To switch route in a folder with copies,
                run with --again (all copies redone, same codes) or --all.

  <PS folder>   the problem set's folder, normally "." (run from inside it). Submissions
                are read from <PS folder>/entregas/ (PDF or .docx, converted to PDF
                locally: Word on Windows, LibreOffice or Word on a Mac).
  (no flag)     files that already have a code keep it and their copy is left
                untouched; only new submissions are processed, with the next
                free codes.
  --again       redo every copy (after a change to this script), keeping the
                codes already given. With --only G02,G04, redo just those.
  --all         redo every copy and draw new codes for all.
  --from        first bring into entregas/ the submissions in <folder> and its
                subfolders (e.g. Moodle's download, unzipped; a file inside one of its
                group folders gets the folder's label before its name, "S101 G1 - Tarea.pdf"),
                skipping those already
                there: same name and size, or the same content under another
                name. A file with the name of one already there but another
                size (a resubmission?) is held back and its code reported, for
                a person to decide. Prints only counts and codes.
  --dry-run     with --from: report what would be brought in, change nothing.
  --sin-ocr     do not read the text inside images (faster; see below).
  roster.csv    Moodle's participants export, as CSV (columns Nombre,
                Apellido(s), Número de ID, Grupos; or, from Moodle in English, First
                name, Last name or Surname, ID number, Groups: accepted as aliases,
                not tested on a real course). Default:
                <PS folder>/estudiantes/roster.csv, or else the course's
                estudiantes/roster.csv, two folders above <PS folder>.
                With a Grupos column, each copy's seminar group ('S101 G5')
                is found and written to anonimizadas/grupos.csv.

Writes (all gitignored):
  <PS folder>/anonimizadas/G01.pdf ...   the copies to grade, names removed (with
                                         --sin-anonimizar: coded, names kept).
                                         The only student material an AI
                                         agent may read.
  <PS folder>/anonimizadas/modo.json     which route this folder uses
  <PS folder>/anonimizadas/grupos.csv    code -> seminar group, and its source
  <PS folder>/entregas/clave_grupos.csv  code -> original file name
  <PS folder>/entregas/revisar_anonimizadas.pdf
                                         every copy in one file, a bookmark per
                                         code, for a person's check by eye
  <PS folder>/entregas/revisar_imagenes.pdf
                                         only the images where a name could be
                                         (page 1, page headers, scans, names
                                         covered by OCR) of the copies made in
                                         this run, each labelled with its code,
                                         page and image number

Before it changes anything, it checks the key against entregas/ and stops if a
code's copy exists but the key's file for it is gone (a file renamed or moved
out): a new file with that name would otherwise take the code. With --from it
also stops if entregas/ holds files with no code yet, so that only the folder's
files are brought in; run it without --from first to code those.

grupos.csv has the columns codigo, grupo, fuente and the evidence. fuente says
where the group comes from: "nombres" (the roster's students named in the
copy), "etiqueta" (a label such as "S101 G2"), "nombres y etiqueta", or a
person's decision, written by that person as "a mano: <who and why>", never
with a student's name. A person's group is kept on every later run. A group
changed by hand without a fuente is kept too, as "a mano (sin motivo)". The
report lists the groups to confirm by eye (not confirmed by names) and the
roster's groups with no copy, except those in anonimizadas/sin_entrega.csv
(columns grupo, motivo).

entregas/ and the course's estudiantes/ are off limits to AI agents: they must
not open, list or read anything there, not even file names. This script is
the only thing that reads them, and it prints nothing from them: only codes
and counts, also when something fails.

What is removed, by real redaction (the text is deleted, not covered):
  - words that match a roster name (first names and surnames, accents and
    case ignored), but only where names come in company: a line with at least
    two such words, as in "Clara Fernández" or "Martí, Raúl, Martina". A
    matching word alone on its line is kept, because it is usually an
    ordinary word ("una disminución clara"); the report lists those spots by
    code and page so a person can look. A token that is also an ordinary word
    of the problem set or of most submissions ("Laia", "más") counts only
    next to another token of the same student;
  - the roster's ID numbers and any e-mail address;
  - any word matching the institution's student ID pattern, on the roster or
    not: "student_id_pattern" in curso.json, e.g. u\\d{6} for IDs like u123456
    (written "u\\\\d{6}" in the JSON file). It must match a whole word, case
    ignored. With no pattern (the default) only the roster's own IDs go;
  - lines labelled as a list of names ("Nombres:", "Integrantes:", "Grupo:" ...);
  - the files' metadata (author fields), existing annotations and attachments.

Names inside images: if Tesseract is installed (with its Spanish data, through
TESSDATA_PREFIX), the text inside every image is read locally and the same
rules apply to it: names in company, IDs and labelled lines are covered,
pixels included. Tesseract reads typed text (screenshots, typed covers) well
and handwriting badly, so a person still looks at revisar_imagenes.pdf.

The report ends with what a person should check, most likely first:
  - words of the copy's own students (those it names) still in the copy, as a
    surname in a footer or a first name in the text: probably real names;
  - names covered inside images by OCR, to check the cover;
  - pages 1 with no name found in the text and an image or little text;
  - other roster words kept alone on their line, usually ordinary words.
It cannot see a handwritten name that OCR misses, or a student missing from
the roster.

Areas a person asks to cover go in <PS folder>/anonimizadas/tapar.csv, with
the columns codigo, pagina, zona, and are blacked out on every run (image
pixels included). A zona is either "imagen N", the page's Nth image as the
report numbers them, or "x0 y0 x1 y1", fractions of the page from its top
left corner: "0 0 1 0,2" is the top fifth of the page. Then redo the copy
with --again --only <code>.
"""
import collections
import csv
import hashlib
import io
import json
import os
import random
import re
import shutil
import site
import subprocess
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
sys.path.append(site.getusersitepackages())   # -I hides it; PyMuPDF often lives there
sys.stdout.reconfigure(encoding='utf-8')
import curso
import fitz  # PyMuPDF

fitz.TOOLS.mupdf_display_errors(False)   # MuPDF messages could quote a file's contents

PARTICLES = {'de', 'del', 'la', 'las', 'los', 'y', 'i', 'da', 'das', 'do', 'dos',
             'van', 'von', 'der', 'den', 'el', 'al', 'san', 'santa', 'e', 'di', 'du', 'le'}
LABELS = {'nombre', 'nombres', 'integrantes', 'grupo', 'alumnos', 'alumnas', 'alumno',
          'estudiantes', 'nia', 'autores', 'autor', 'autoras', 'miembros', 'componentes',
          'participantes', 'noms', 'membres', 'alumnes', 'grup'}
EMAIL = re.compile(r'[^\s@]+@[^\s@]+\.[^\s@]+')
STUDENT_ID = None   # the institution's student ID pattern, from curso.json (set in main); None: none
WORD_EDGE = '.,;:()[]{}<>"\'«»'
BLACK = (0, 0, 0)
CONNECTORS = {'y', 'i', 'e', '&'}
EXTS = ('.pdf', '.docx')


def norm(s):
    s = unicodedata.normalize('NFKD', s)
    return ''.join(c for c in s if not unicodedata.combining(c)).lower()


def tokens(s):
    """Letter runs of a string, normalized; numbers kept as their own tokens."""
    return [t for t in re.split(r'[^0-9a-zñç]+', norm(s)) if t]


def nfc(s):
    return unicodedata.normalize('NFC', s)


GROUP_LABEL = re.compile(r'\bs\s*(\d{3})\s*[-_.,]?\s*g\s*(\d{1,2})\b')


def read_roster(path):
    """Students' name tokens, their ID numbers, and each student's seminar group
    ('S101 G5', from the Grupos column; None if the export has none)."""
    raw = open(path, 'rb').read()
    try:
        txt = raw.decode('utf-8-sig')
    except UnicodeDecodeError:           # saved again by Excel on Windows
        txt = raw.decode('cp1252')
    students, ids, groups = [], set(), []
    header = next(csv.reader(io.StringIO(txt)), [])
    missing = curso.missing(header, ('Nombre', 'Apellido(s)'))
    if missing:
        # Column titles only, never a row: they hold no student's data.
        sys.exit('roster.csv: no column %s. Its columns are: %s. Download the participants list '
                 'from Moodle again, as ARRANQUE.md says (tested with Moodle in Spanish).'
                 % (' or '.join(curso.described(missing).split(', ')), ', '.join(header[:12]) or 'none'))
    col = {c: curso.column(header, c) for c in ('Nombre', 'Apellido(s)', 'Grupos', 'Número de ID')}
    if not col['Grupos']:
        print('roster.csv has no Grupos (Groups) column: seminar groups cannot be found from it.')
    for r in csv.DictReader(io.StringIO(txt)):
        get = lambda c: (r.get(col[c]) or '') if col[c] else ''
        toks = {t for t in tokens(get('Nombre') + ' ' + get('Apellido(s)'))
                if t not in PARTICLES and len(t) >= 2 and not t.isdigit()}
        if toks:
            students.append(toks)
            g = GROUP_LABEL.search(norm(get('Grupos')))
            groups.append('S%s G%d' % (g.group(1), int(g.group(2))) if g else None)
        ids.update(t for t in tokens(get('Número de ID')) if len(t) >= 4)
    return students, ids, groups


def words_of_pdf(path):
    doc = fitz.open(path)
    out = [w[4] for page in doc for w in page.get_text('words')]
    doc.close()
    return out


def words_of_docx(path):
    import zipfile
    x = zipfile.ZipFile(path).read('word/document.xml').decode('utf-8', 'ignore')
    return re.findall(r'<w:t[^>]*>([^<]*)</w:t>', x)


class NoDocxConverter(RuntimeError):
    """Neither Word (Windows), LibreOffice nor Word for Mac was found on this computer."""


class DocxConversionFailed(RuntimeError):
    """The converter ran but made no PDF. The message never names the file."""


def docx_to_pdf(src, dst):
    """Convert a .docx with the software installed on this computer; nothing leaves it.
    Windows: Word. Mac and Linux: LibreOffice if installed, else (Mac) Microsoft Word.
    Errors never carry the file's name, which may hold a student's name."""
    src, dst = os.path.abspath(src), os.path.abspath(dst)
    if os.name == "nt":
        env = dict(os.environ, SRC_DOC=src, DST_PDF=dst)
        ps = ("$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
              "try { $d = $w.Documents.Open($env:SRC_DOC, $false, $true); "
              "$d.SaveAs2($env:DST_PDF, 17); $d.Close($false) } finally { $w.Quit() }")
        try:
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=env, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except FileNotFoundError:
            raise NoDocxConverter() from None
        except subprocess.CalledProcessError:
            raise DocxConversionFailed() from None
        return
    office = shutil.which("soffice") or shutil.which("libreoffice")
    for cand in ("/Applications/LibreOffice.app/Contents/MacOS/soffice",):
        if not office and os.path.exists(cand):
            office = cand
    if office:
        import tempfile
        tmp = tempfile.mkdtemp()
        try:
            subprocess.run([office, "--headless", "--convert-to", "pdf", "--outdir", tmp, src],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
            made = os.path.join(tmp, os.path.splitext(os.path.basename(src))[0] + ".pdf")
            if not os.path.exists(made):
                raise DocxConversionFailed()
            shutil.move(made, dst)
        except subprocess.TimeoutExpired:
            raise DocxConversionFailed() from None
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        return
    if sys.platform == "darwin" and os.path.isdir("/Applications/Microsoft Word.app"):
        jxa = ("function run(argv) { var w = Application('Microsoft Word'); w.open(Path(argv[0])); "
               "var d = w.activeDocument; d.saveAs({fileName: argv[1], fileFormat: 'format PDF'}); "
               "d.close({saving: 'no'}); }")
        r = subprocess.run(["osascript", "-l", "JavaScript", "-e", jxa, src, dst],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if r.returncode or not os.path.exists(dst):
            raise DocxConversionFailed()
        return
    raise NoDocxConverter()


class Matcher:
    """Decides which words are names, from the roster and the ordinary vocabulary."""

    def __init__(self, students, ids, common):
        self.students, self.ids = students, ids
        self.all_tokens = set().union(*students) if students else set()
        self.common = common
        self.strict = self.all_tokens - common     # count as a name wherever they appear
        self.owners = {}                           # token -> students that have it
        for i, s in enumerate(students):
            for t in s:
                self.owners.setdefault(t, set()).add(i)

    def is_name_word(self, word_toks, line_toks):
        for t in word_toks:
            if t in self.strict:
                return True
            for i in self.owners.get(t, ()):       # ordinary word: only beside its owner's other tokens
                if (self.students[i] - {t}) & line_toks:
                    return True
        return False

    def on_roster(self, word):
        return any(t in self.all_tokens for t in tokens(word))

    def ordinary(self, word):
        return any(t in self.common for t in tokens(word))

    def is_id(self, word):
        if EMAIL.search(word) or any(t in self.ids for t in tokens(word)):
            return True
        return is_student_id(word)


def is_student_id(word):
    """Whether a word is a student ID by the institution's pattern (curso.json): the pattern
    must match the whole word, without the punctuation around it, or one of its tokens."""
    if STUDENT_ID is None:
        return False
    w = word.strip().strip(WORD_EDGE)
    return bool(w and STUDENT_ID.fullmatch(w)) or any(STUDENT_ID.fullmatch(t) for t in tokens(word))


def lines_of(page, words=None):
    lines = {}
    for w in page.get_text('words') if words is None else words:
        lines.setdefault((w[5], w[6]), []).append(w)
    for ws in lines.values():
        ws.sort(key=lambda w: w[7])
    return list(lines.values())


class quiet_stderr:
    """Tesseract writes notes such as "Image too small to scale" straight to the terminal.
    They hold no text from the page, but they bury the report, so they go nowhere."""
    def __enter__(self):
        sys.stderr.flush()
        self.saved = os.dup(2)
        self.null = os.open(os.devnull, os.O_WRONLY)
        os.dup2(self.null, 2)

    def __exit__(self, *exc):
        os.dup2(self.saved, 2)
        os.close(self.saved)
        os.close(self.null)


def ocr_language():
    """The Tesseract language to read images with, or None if OCR is not available here.
    Tesseract runs on this computer; nothing leaves it."""
    for lang in ('spa+eng', 'spa', 'eng'):
        try:
            d = fitz.open()
            p = d.new_page(width=200, height=60)
            img = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 200, 60), False)
            img.clear_with(255)
            p.insert_image(p.rect, pixmap=img)
            with quiet_stderr():
                p.get_textpage_ocr(language=lang, dpi=72, full=False)
            d.close()
            return lang
        except Exception:
            continue
    return None


def ocr_words(page, lang):
    """Words Tesseract reads inside the page's images, in the same form as
    page.get_text('words'); the page's own text is left out."""
    if not lang or not page.get_image_info():
        return []
    try:
        with quiet_stderr():
            tp = page.get_textpage_ocr(language=lang, dpi=200, full=False)
        native = {(round(w[0]), round(w[1]), w[4]) for w in page.get_text('words')}
        return [w for w in page.get_text('words', textpage=tp)
                if (round(w[0]), round(w[1]), w[4]) not in native]
    except Exception:
        return []


def is_connector(word):
    return word.strip(',;').lower() in CONNECTORS


def capitalized(word):
    w = word.lstrip('(¿¡"\'«“')
    return bool(w) and w[0].isupper() and sum(c.isalpha() for c in w) >= 2


def joined_names(words, hits, prev_named, prev_open, on_roster=lambda word: True,
                 ordinary=lambda word: True):
    """Capitalized words joined to names already found: 'Ana López y Laura',
    'Laura y Ana López', 'Laura, Ana López'. A first name shared by many
    students counts as an ordinary word, so without this it can stay readable.
    words: the line's words; hits: indices already taken as names; prev_named:
    the line before held names; prev_open: and it ended in 'y' or a comma, so
    this line may carry on the list; on_roster: whether a word is any roster
    name, needed before a comma ('Además, Ana López' keeps 'Además'); ordinary:
    whether a word is ordinary vocabulary. On a line that already holds two names,
    a capitalized word right next to a name that is not ordinary vocabulary is a
    name too: a second surname or a spelling the roster lacks.
    Returns (indices added, carried over)."""
    named_line = len(hits) >= 2
    hits, added, carried = set(hits), set(), False
    changed = True
    while changed:
        changed = False
        for i, wd in enumerate(words):
            if i in hits or not capitalized(wd):
                continue
            prev = words[i - 1] if i else ''
            nxt = words[i + 1] if i + 1 < len(words) else ''
            lead = (i == 0 and prev_open) or (i == 1 and is_connector(prev) and prev_named)
            after = i >= 1 and (((i - 1) in hits and prev.endswith((',', ';')))
                                or (is_connector(prev) and (i - 2) in hits)
                                or ((i - 1) in added and prev[-1:].isalpha()))
            before = ((i + 2 < len(words) and is_connector(nxt) and (i + 2) in hits)
                      or ((i + 1) in hits and wd.endswith(',') and on_roster(wd))
                      or ((i + 1) in added and wd[-1:].isalpha()))
            beside = named_line and not ordinary(wd) and (
                ((i - 1) in hits and prev[-1:].isalpha()) or ((i + 1) in hits and wd[-1:].isalpha()))
            after = after or beside
            if lead or after or before:
                hits.add(i)
                added.add(i)
                carried |= lead
                changed = True
    return added, carried


def line_is_open(words, hits):
    last = len(words) - 1
    return is_connector(words[last]) or (last in hits and words[last].endswith((',', ';')))


def read_covers(path):
    """{code: [(page, zona)]} from tapar.csv, the areas a person asked to cover."""
    covers = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8-sig', newline='') as fh:
            for row in csv.DictReader(fh):
                zona = ','.join([row['zona']] + row.get(None, []))   # decimal commas, unquoted
                covers.setdefault(row['codigo'].strip().upper(), []).append(
                    (int(row['pagina']), zona.strip().lower()))
    return covers


def image_boxes(page):
    """The page's images, in the order the report numbers them, in the unrotated
    coordinates that redaction uses."""
    return [fitz.Rect(i['bbox']) for i in page.get_image_info()]


def cover_rects(page, zonas):
    """Rectangles for 'imagen N' or 'x0 y0 x1 y1' (fractions of the page as it is
    seen, rotation included, from its top left corner; a decimal comma is fine)."""
    r, rects = page.rect, []
    for z in zonas:
        if z.startswith('imagen'):
            rects.append(image_boxes(page)[int(z.split()[1]) - 1])
        else:
            x0, y0, x1, y1 = (float(v.replace(',', '.')) for v in z.split())
            seen = fitz.Rect(r.x0 + x0 * r.width, r.y0 + y0 * r.height,
                             r.x0 + x1 * r.width, r.y0 + y1 * r.height)
            rects.append(seen * page.derotation_matrix)
    return rects


def page_one_note(page, found):
    """Why page 1 needs a look by eye, or None: no name was found in its text, and
    it has an image or little readable text, so the names may be in a picture."""
    if found:
        return None
    chars = len(page.get_text('text').strip())
    boxes = image_boxes(page)
    if chars >= 200 and not boxes:
        return None
    r, parts = page.rect, []
    if chars < 200:
        parts.append('little text (%d characters)' % chars)
    for k, b in enumerate(boxes, 1):
        b = (b * page.rotation_matrix) & r          # as the page is seen
        parts.append('imagen %d at x %.2f-%.2f, y %.2f-%.2f (%d%% of the page)' % (
            k, (b.x0 - r.x0) / r.width, (b.x1 - r.x0) / r.width,
            (b.y0 - r.y0) / r.height, (b.y1 - r.y0) / r.height,
            round(100 * abs(b) / abs(r))))
    return '; '.join(parts)


def tile_areas(page, pno, ocr_pages):
    """Where on this page a name may sit inside an image, for revisar_imagenes.pdf:
    (area as the page is seen, label). Every image on page 1, an image in the top
    seventh of any page (a header), and the images of pages where OCR found names.
    Of an image taller than 40% of the page (a scan, a photo of a page) only its top."""
    r, out = page.rect, []
    for k, b in enumerate(image_boxes(page), 1):
        b = (b * page.rotation_matrix) & r
        if b.is_empty or abs(b) < 0.005 * abs(r):
            continue
        if not (pno == 1 or (b.y0 - r.y0) / r.height < 0.15 or pno in ocr_pages):
            continue
        if b.height > 0.4 * r.height:
            b = fitz.Rect(b.x0, b.y0, b.x1, b.y0 + 0.35 * r.height)
        out.append((pno, b, 'p.%d imagen %d' % (pno, k)))
    return out


def anonymize(src, out, m, code, lone_spots, covers=(), own=frozenset(), lang=None):
    """Write the anonymized copy of one submission; return its counts. own: the name
    tokens of the roster students the submission names; lang: Tesseract's language,
    or None for no OCR."""
    doc = fitz.open(src)
    n = dict(pages=doc.page_count, names=0, joined=0, alone=0, ids=0, labels=0, images=0,
             covered=0, page_one=None, ocr=0)
    ocr_pages, own_in_images = set(), set()
    original = {pno: [list(ws) for ws in lines_of(page)] for pno, page in enumerate(doc, 1)}
    for pno, page in enumerate(doc, 1):
        for a in list(page.annots() or []):
            page.delete_annot(a)
        n['images'] += len(page.get_images())
        found_before = n['names'] + n['labels']
        in_images = lines_of(page, ocr_words(page, lang))   # before any cover is drawn
        for r in cover_rects(page, [z for p, z in covers if p == pno]):
            page.add_redact_annot(r, fill=BLACK)
            n['covered'] += 1

        def redact(w, from_image):
            page.add_redact_annot(fitz.Rect(w[:4]), fill=BLACK)
            if from_image:
                n['ocr'] += 1
                ocr_pages.add(pno)

        def scan(lines, from_image):
            prev_named = prev_open = False
            for ws in lines:
                line_toks = {t for w in ws for t in tokens(w[4])}
                words = [w[4] for w in ws]
                first = tokens(ws[0][4])
                if first and first[0] in LABELS and ':' in ' '.join(words[:3]):
                    for w in ws:
                        redact(w, from_image)
                    n['labels'] += 1
                    prev_named, prev_open = True, line_is_open(words, set(range(len(ws))))
                    continue
                hits = set()
                for k, w in enumerate(ws):
                    if m.is_id(w[4]):
                        redact(w, from_image)
                        n['ids'] += 1
                    elif m.is_name_word(tokens(w[4]), line_toks):
                        hits.add(k)
                joined, carried = joined_names(words, hits, prev_named, prev_open, m.on_roster, m.ordinary)
                hits |= joined
                # Names come in company (a name and a surname, a list of members). A lone
                # match is usually an ordinary word: it stays, and the spot is reported.
                if len(hits) >= 2 or carried:
                    for k in hits:
                        redact(ws[k], from_image)
                    n['names'] += len(hits)
                    n['joined'] += len(joined)
                    prev_named, prev_open = True, line_is_open(words, hits)
                else:
                    if hits and from_image:
                        if any(t in own and t not in m.common for t in tokens(ws[min(hits)][4])):
                            own_in_images.add(pno)    # OCR text is noisy: only the copy's own students
                    elif hits:
                        n['alone'] += 1
                        lone_spots.append('%s p.%d' % (code, pno))
                    prev_named = prev_open = False

        scan(lines_of(page), False)
        scan(in_images, True)
        if pno == 1 and not any(p == 1 for p, _ in covers):
            n['page_one'] = page_one_note(page, n['names'] + n['labels'] - found_before)
        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS)
    doc.set_metadata({})
    doc.del_xml_metadata()
    for name in list(doc.embfile_names()):
        doc.embfile_del(name)
    doc.save(out, garbage=4, deflate=True, clean=True)
    doc.close()

    # Check the saved copy with the same rule: no names in company, no e-mail.
    left = near = 0
    chk = fitz.open(out)
    for pno, page in enumerate(chk, 1):
        for ws in lines_of(page):
            line_toks = {t for w in ws for t in tokens(w[4])}
            named = sum(1 for w in ws if m.is_name_word(tokens(w[4]), line_toks))
            left += named if named >= 2 else 0
            left += sum(1 for s in m.students if len(s & line_toks) >= 2)
            left += sum(1 for w in ws if EMAIL.search(w[4]))
        # And on the original lines: a word joined to a removed one ('[...] y Laura')
        # that is still in the copy.
        kept = {}
        for w in page.get_text('words'):
            kept.setdefault(w[4], []).append(w[:2])

        def still_there(w):
            return any(abs(x - w[0]) < 1 and abs(y - w[1]) < 1 for x, y in kept.get(w[4], ()))

        prev_named = prev_open = False
        for ws in original[pno]:
            words = [w[4] for w in ws]
            line_toks = {t for w in ws for t in tokens(w[4])}
            gone = {k for k, w in enumerate(ws) if not still_there(w)}
            named = {k for k, w in enumerate(ws) if m.is_name_word(tokens(w[4]), line_toks)}
            joined, carried = joined_names(words, gone | named, prev_named, prev_open, m.on_roster, m.ordinary)
            names = named | joined
            if len(names) >= 2 or carried or (gone and names):
                left += len(names - gone)
            # A capitalized word right beside a removed one that is a roster word or not
            # ordinary vocabulary: perhaps part of a name the rules above missed. Reported
            # for a person to look at, not counted as left.
            near += sum(1 for k, w in enumerate(words)
                        if k not in gone and ((k - 1) in gone or (k + 1) in gone)
                        and capitalized(w) and (m.on_roster(w) or not m.ordinary(w)))
            prev_named = bool(gone or len(names) >= 2 or carried)
            prev_open = prev_named and line_is_open(words, gone | names)
    n['left'] = left
    n['near'] = near
    # Words of the copy's own students still in it, wherever they are on the page (a
    # surname in a footer, a first name in a sentence). Not ordinary vocabulary: probably
    # a real name. Ordinary-vocabulary ones are only counted.
    n['own'], n['own_ordinary'] = [], 0
    n['tiles'] = []
    for pno, page in enumerate(chk, 1):
        strong = weak = 0
        for w in page.get_text('words'):
            hit = [t for t in tokens(w[4]) if t in own and len(t) >= 3]
            if any(t not in m.common for t in hit):
                strong += 1
            elif hit:
                weak += 1
        if strong or pno in own_in_images:
            n['own'].append('%s p.%d%s' % (code, pno, ' (in an image)' if pno in own_in_images and not strong else ''))
        n['own_ordinary'] += weak
        n['tiles'] += tile_areas(page, pno, ocr_pages)
    n['ocr_pages'] = sorted(ocr_pages)
    n['meta'] = any(v for k, v in chk.metadata.items() if k not in ('format', 'encryption') and v)
    chk.close()
    return n


def plain_copy(src, out):
    """The direct route: the copy is the submission itself under its code. Nothing is
    removed, nothing is checked. Returns the same counts as anonymize()."""
    with fitz.open(src) as d:
        pages = d.page_count
    shutil.copyfile(src, out)
    return dict(pages=pages, names=0, joined=0, alone=0, ids=0, labels=0, images=0, covered=0,
                page_one=None, ocr=0, left=0, near=0, own=[], own_ordinary=0, tiles=[],
                ocr_pages=[], meta=False)


MODE_FILE = 'modo.json'


def read_mode(out_dir):
    """True (anonymized), False (coded only) or None (not decided yet) for this folder.
    A folder with copies and no modo.json predates the option: it was anonymized."""
    path = os.path.join(out_dir, MODE_FILE)
    if os.path.exists(path):
        try:
            with open(path, encoding='utf-8') as fh:
                return bool(json.load(fh)['anonimizar'])
        except Exception:
            print('FIX: anonimizadas/%s is damaged. Delete it and run again with --anonimizar or'
                  ' --sin-anonimizar.' % MODE_FILE)
            sys.exit(1)
    if os.path.isdir(out_dir) and any(re.fullmatch(r'G\d+\.pdf', f) for f in os.listdir(out_dir)):
        return True
    return None


def choose_mode(argv, out_dir, dry, only=None):
    """The route for this run, from the flags and from what the folder already has."""
    yes, no = '--anonimizar' in argv, '--sin-anonimizar' in argv
    if yes and no:
        print('FIX: --anonimizar and --sin-anonimizar together. Choose one. Nothing done.')
        sys.exit(1)
    want = True if yes else False if no else None
    have = read_mode(out_dir)
    if want is not None and have is not None and want != have:
        every = '--all' in argv or ('--again' in argv and not only)
        if not every:
            print('FIX: this folder was made %s. To change route, redo every copy: run with'
                  ' --again (same codes; not with --only) or --all (new codes). Nothing done.'
                  % ('with anonymization' if have else 'without anonymization'))
            sys.exit(1)
        print('route changed: %s -> %s; every copy is redone'
              % ('anonymized' if have else 'coded only', 'anonymized' if want else 'coded only'))
        return want
    if want is None:
        want = have
    if want is None and not dry:
        print('FIX: choose the route first, with the TA: --anonimizar (names removed) or'
              ' --sin-anonimizar (copies coded, names kept). Nothing done.')
        sys.exit(1)
    return want


def write_image_review(path, made):
    """revisar_imagenes.pdf: the image areas of the copies made in this run, from the
    anonymized copies (so a person sees what is left), labelled by code, page and image,
    a bookmark per code. made: [(code, copy path, tiles)]. Returns the number of areas."""
    W, H, M = 595, 842, 36
    review, toc, page, y, count = fitz.open(), [], None, H, 0
    for code, copy, tiles in made:
        if not tiles:
            continue
        src = fitz.open(copy)
        first = True
        for pno, rect, label in tiles:
            pix = src[pno - 1].get_pixmap(clip=rect, dpi=110)
            scale = min((W - 2 * M) / pix.width, 330 / pix.height, 1.0)
            w, h = pix.width * scale, pix.height * scale
            if page is None or y + h + 22 > H - M:
                page, y = review.new_page(width=W, height=H), M
            if first:
                toc.append([1, code, review.page_count])
                first = False
            page.insert_text((M, y + 10), '%s %s' % (code, label), fontsize=10)
            box = fitz.Rect(M, y + 14, M + w, y + 14 + h)
            page.insert_image(box, pixmap=pix)
            page.draw_rect(box, color=(0.6, 0.6, 0.6), width=0.5)
            y += h + 26
            count += 1
        src.close()
    if os.path.exists(path):
        os.remove(path)
    if count:
        review.set_toc(toc)
        review.save(path, garbage=4, deflate=True)
    review.close()
    return count


def is_submission(f):
    """Students' files only: not Word's lock files, not this script's own review file."""
    return f.lower().endswith(EXTS) and not f.startswith(('~$', 'revisar_'))


MOODLE_FOLDER = re.compile(r'^(.+?)_\d{4,}_assignsubmission_[a-z]+_?$', re.IGNORECASE)


def incoming_name(path):
    """The name a file brought in with --from gets in entregas/. Inside a folder of Moodle's
    download ('S101 G1_102758_assignsubmission_file'), the folder's label goes
    before the file's own name ('S101 G1 - entrega.pdf'): many groups send a file with the
    same name, and the label gives the seminar group."""
    m = MOODLE_FOLDER.match(os.path.basename(os.path.dirname(path)))
    base = os.path.basename(path)
    return nfc(m.group(1).strip() + ' - ' + base if m else base)


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def check_key(ent, key_path, out_dir):
    """The key against the files, by code and count only:
      gone      codes whose copy exists but whose file is no longer in entregas/
      dead      codes with neither file nor copy (dropped from the key on this run)
      uncoded   how many submission files have no code yet
      twice     codes, or file names, in more than one row of the key"""
    rows = []
    if os.path.exists(key_path):
        with open(key_path, encoding='utf-8-sig', newline='') as fh:
            rows = [(r['codigo'], nfc(r['archivo_original'])) for r in csv.DictReader(fh)]
    files = {nfc(f) for f in os.listdir(ent) if is_submission(f)}
    has_copy = lambda c: os.path.exists(os.path.join(out_dir, c + '.pdf'))
    codes = collections.Counter(c for c, _ in rows)
    names = collections.Counter(f for _, f in rows)
    return dict(
        rows=len(rows),
        gone=sorted(c for c, f in rows if f not in files and has_copy(c)),
        dead=sorted(c for c, f in rows if f not in files and not has_copy(c)),
        uncoded=len(files - set(names)),
        twice=sorted({c for c, k in codes.items() if k > 1} |
                     {c for c, f in rows if names[f] > 1}))


def print_key_check(k):
    print('key check: %d rows; files gone for: %s; uncoded files: %d; in two rows: %s%s'
          % (k['rows'], ', '.join(k['gone']) or 'none', k['uncoded'], ', '.join(k['twice']) or 'none',
             '; rows with neither file nor copy, dropped: ' + ', '.join(k['dead']) if k['dead'] else ''))


def text_tokens(path):
    try:
        ws = words_of_pdf(path) if path.lower().endswith('.pdf') else words_of_docx(path)
    except Exception:
        return set()
    return {t for w in ws for t in tokens(w) if len(t) >= 3}


def relink(orphans, candidates, ent, out_dir):
    """Codes whose copy exists but whose row the key lost: find each one's original
    again, as the only submission whose text contains almost all of the copy's."""
    found = {}
    cand = {f: text_tokens(os.path.join(ent, f)) for f in candidates}
    for code in orphans:
        copy = text_tokens(os.path.join(out_dir, code + '.pdf'))
        if len(copy) < 50:
            continue                           # too little text (a scan) to be sure
        scores = sorted(((len(copy & t) / len(copy), f) for f, t in cand.items()), reverse=True)
        if scores and scores[0][0] >= 0.95 and (len(scores) < 2 or scores[1][0] < 0.8):
            found[nfc(scores[0][1])] = code
            del cand[scores[0][1]]
    return found


def name_tokens(path):
    """Tokens of a file name, also where words were run together without a separator
    ('JuanPerezMariaLopez' -> juan perez maria lopez). macOS stores file names
    decomposed (NFD), so they are composed first, or an accent would hide the capital."""
    stem = nfc(os.path.splitext(os.path.basename(path))[0])
    split = re.sub(r'(?<=[a-záéíóúàèòïüñç])(?=[A-ZÁÉÍÓÚÀÈÒÏÜÑÇ])', ' ', stem)
    return set(tokens(stem)) | set(tokens(split))


def members(path, students):
    """Roster students named in a file (two of their names, in its text or its file
    name), as indices: the same group sending its work twice, by e-mail and on
    Moodle, may have changed the file between the two."""
    toks = text_tokens(path) | name_tokens(path)
    return {i for i, s in enumerate(students) if len(s & toks) >= 2}


def surname_members(path, students, groups):
    """Students named in the file name by one word each, as in 'Perez_Garcia_Lopez.pdf'
    (one surname per student). A word counts only if it has at least 4 letters and
    belongs to a single student of the roster, and the result counts only if at least
    two such students are in the same seminar group: one surname alone proves nothing."""
    owners = collections.defaultdict(set)
    for i, s in enumerate(students):
        for t in s:
            owners[t].add(i)
    hits = {next(iter(owners[t])) for t in name_tokens(path)
            if len(t) >= 4 and len(owners.get(t, ())) == 1}
    votes = collections.Counter(groups[i] for i in hits if groups[i])
    if not votes:
        return set()
    (g, k), = votes.most_common(1)
    if k < 2 or list(votes.values()).count(k) > 1:
        return set()                           # too few, or two groups tie
    return {i for i in hits if groups[i] == g}


def group_of(path, students, groups):
    """A submission's seminar group, found two ways: the groups of the roster
    students it names (majority), and a label such as 'S101 G2' in its file name
    or text. A file name that gives only one surname per student counts as names when
    two of them are in the same group (surname_members). Returns (group, by names,
    by label, how many students named)."""
    mem = members(path, students)
    if not any(groups[i] for i in mem):
        mem = surname_members(path, students, groups) or mem
    votes = collections.Counter(groups[i] for i in mem if groups[i])
    by_names = votes.most_common(1)[0][0] if votes else ''
    try:
        ws = words_of_pdf(path) if path.lower().endswith('.pdf') else words_of_docx(path)
    except Exception:
        ws = []
    text = norm(os.path.basename(path) + ' ' + ' '.join(ws))
    labels = collections.Counter('S%s G%d' % (a, int(b)) for a, b in GROUP_LABEL.findall(text))
    by_label = labels.most_common(1)[0][0] if labels else ''
    if by_names and by_label and by_names != by_label:
        group = ''                             # they disagree: a person decides
    else:
        group = by_names or by_label
    return group, by_names, by_label, len(mem)


AUTO_SOURCES = {'', 'nombres', 'etiqueta', 'nombres y etiqueta'}
NO_REASON = 'a mano (sin motivo)'
OLD_MANUAL = 'grupos_manual.csv'                # the separate file of earlier versions


def write_groups(rows, out_dir, students, groups, ent, has_name=lambda s: False):
    """grupos.csv next to the copies: code -> seminar group and its source (no names in it).
    A group a person decided is kept on every run: its fuente is "a mano: <who and why>",
    or "a mano (sin motivo)" when only the group was changed. Delete the file to have every
    group worked out again. A separate manual file of an earlier version is merged in once."""
    table_path = os.path.join(out_dir, 'grupos.csv')
    written, legacy = {}, {}
    if os.path.exists(table_path):
        with open(table_path, encoding='utf-8-sig', newline='') as fh:
            written = {r['codigo'].strip(): ((r.get('grupo') or '').strip(), (r.get('fuente') or '').strip())
                       for r in csv.DictReader(fh)}
    if os.path.exists(os.path.join(out_dir, OLD_MANUAL)):
        with open(os.path.join(out_dir, OLD_MANUAL), encoding='utf-8-sig', newline='') as fh:
            legacy = {r['codigo'].strip(): (r.get('grupo') or '').strip() for r in csv.DictReader(fh)}
    table = []
    for code, f in sorted(rows):
        auto, by_names, by_label, n = group_of(os.path.join(ent, f), students, groups)
        size = sum(1 for x in groups if x == by_names) if by_names else 0
        src = ('nombres y etiqueta' if auto and auto == by_names == by_label else
               'nombres' if auto and auto == by_names else 'etiqueta' if auto else '')
        g0, s0 = written.get(code, ('', ''))
        if g0 and s0 not in AUTO_SOURCES:      # a person's decision, with its reason
            g, src = g0, s0
        elif legacy.get(code):
            g, src = legacy[code], 'a mano: ' + OLD_MANUAL
        elif g0 and g0 != auto:                # changed by hand, no reason given
            g, src = g0, NO_REASON
        else:
            g = auto
        table.append((code, g, src, by_names, '%d of %d' % (n, size) if by_names else '%d' % n, by_label))
    with open(table_path, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['codigo', 'grupo', 'fuente', 'segun_nombres', 'nombres_encontrados', 'segun_etiqueta'])
        w.writerows(table)
    seen = collections.Counter(g for _, g, *_ in table if g)
    named = {code for code, _, src, *_ in table if src not in AUTO_SOURCES and has_name(src)}
    shown = lambda code, src: '(hidden: a name?)' if code in named else (src or '-')   # never echo a name
    print()
    print('seminar groups (grupos.csv in anonimizadas/):')
    write_groups.result = {code: g for code, g, *_ in table}
    print('code  group     source              by names  (students found)  by label')
    for code, g, src, by_names, n, by_label in table:
        note = ('  NOT DECIDED: the two disagree' if by_names and by_label and not g else
                '  NOT FOUND' if not g else
                '  same group as another code' if seen[g] > 1 else '')
        print('%-4s  %-8s  %-18s  %-8s  %-16s  %-8s%s' % (code, g or '-', shown(code, src)[:18], by_names or '-',
                                                        n, by_label or '-', note))
    if legacy:
        print('%s merged into grupos.csv (fuente "a mano: %s"): write each reason in fuente, '
              'then delete %s' % (OLD_MANUAL, OLD_MANUAL, OLD_MANUAL))
    if named:
        print('FIX: the fuente of %s seems to contain a student\'s name: rewrite it without names'
              % ', '.join(sorted(named)))
    unsure = ['%s %s (%s)' % (code, g, shown(code, src)) for code, g, src, *_ in table
              if g and src not in ('nombres', 'nombres y etiqueta')]
    write_groups.unsure = unsure
    return table


def possible_duplicates(rows, ent, students, group_of_code=None):
    """Pairs of coded copies that look like the same group's work twice: nearly the
    same text, or two or more of the same roster students named (unless the two are
    already known to be different seminar groups: then common names explain it).
    Codes only."""
    group_of_code = group_of_code or {}
    info = {code: (text_tokens(os.path.join(ent, f)), members(os.path.join(ent, f), students))
            for code, f in rows}
    found = []
    codes = sorted(info)
    for i, a in enumerate(codes):
        for b in codes[i + 1:]:
            (ta, ma), (tb, mb) = info[a], info[b]
            same_text = len(ta) >= 50 and len(tb) >= 50 and min(len(ta & tb) / len(ta), len(ta & tb) / len(tb)) >= 0.9
            shared = len(ma & mb)
            ga, gb = group_of_code.get(a), group_of_code.get(b)
            if ga and gb and ga != gb:
                shared = 0
            if same_text or shared >= 2:
                found.append('%s-%s (%s)' % (a, b, ', '.join(
                    x for x in ('same text' if same_text else '', '%d students in common' % shared if shared >= 2 else '') if x)))
    print()
    print('possible duplicates (the same group twice?): %s' % (', '.join(found) or 'none'))


def another_group(path, match_path, students):
    """True when a file whose text is nearly the same as match_path's was sent by another group:
    a different group label in the two names (a Moodle download folder or the file name), or two
    different sets of roster students named. Such a file is a submission of its own (maybe a
    copy between groups), never a duplicate to drop."""
    if not match_path:
        return False
    la = GROUP_LABEL.search(nfc(os.path.basename(incoming_name(path))).lower())
    lb = GROUP_LABEL.search(nfc(os.path.basename(match_path)).lower())
    if la and lb and (la.group(1), int(la.group(2))) != (lb.group(1), int(lb.group(2))):
        return True
    ma, mb = members(path, students), members(match_path, students)
    return len(ma) >= 2 and len(mb) >= 2 and len(ma & mb) < 2


def import_from(src_dir, ent, key_path, dry, explain=False, students=()):
    """Copy into entregas/ the submissions in src_dir that are not there yet."""
    code_of = {}
    if os.path.exists(key_path):
        with open(key_path, encoding='utf-8-sig', newline='') as fh:
            code_of = {nfc(r['archivo_original']): r['codigo'] for r in csv.DictReader(fh)}
    size_of, content = {}, {}                  # name -> size; digest -> code ('' if none)
    for f in os.listdir(ent):
        if is_submission(f):
            p = os.path.join(ent, f)
            size_of[nfc(f)] = os.path.getsize(p)
            content[digest(p)] = code_of.get(nfc(f), '')
    found = sorted(os.path.join(r, f) for r, _, fs in os.walk(src_dir) for f in fs if is_submission(f))
    brought, dups, dup_codes, twins, held, held_codes, clashes = 0, 0, set(), 0, 0, set(), 0
    NEW, new_names = '*', set()
    # The same work in another file (saved again in a viewer, downloaded another way):
    # nearly the same text, compared both ways.
    present = sorted(f for f in os.listdir(ent) if is_submission(f))
    uncoded = [f for f in present if nfc(f) not in code_of]
    label_of = {f: code_of.get(nfc(f)) or 'uncoded-%d' % (uncoded.index(f) + 1) for f in present}
    texts = {label_of[f]: text_tokens(os.path.join(ent, f)) for f in present}
    same_text, same_codes, low_text = 0, [], 0
    path_of = {label_of[f]: os.path.join(ent, f) for f in present}   # to compare who wrote a match
    other_group = []                           # near-identical text, but another group: imported
    groups = {label_of[f]: members(os.path.join(ent, f), students) for f in present} if explain else {}
    taken, taken_codes = 0, set()              # the name of a coded file that is not there
    if explain:
        print('  students identified in the coded files: %s'
              % ', '.join('%s %d' % (c, len(g)) for c, g in sorted(groups.items())))
        # One shared student is almost always a common first name read twice; only
        # two or more point to the same group.
        pairs = ['%s-%s (%d)' % (a, b, len(groups[a] & groups[b]))
                 for a in sorted(groups) for b in sorted(groups) if a < b and len(groups[a] & groups[b]) >= 2]
        print('  coded files sharing two or more students: %s' % (', '.join(pairs) or 'none'))
    for pos, p in enumerate(found, 1):
        name, size, dig = incoming_name(p), os.path.getsize(p), digest(p)
        mine = text_tokens(p)
        scored = sorted(((min(len(mine & t) / len(mine), len(mine & t) / len(t)), c)
                         for c, t in texts.items() if len(t) >= 50 and len(mine) >= 50), reverse=True)
        best = scored[0] if scored else (0, '')
        if explain:                            # position in the folder, never the name
            mem = members(p, students)
            shared = ', '.join('%s (%d of %d)' % (c, len(mem & g), len(g))
                               for c, g in sorted(groups.items()) if len(mem & g) >= 2)
            print('  file %2d: %4d words; closest text %s; %d students identified; shared with %s'
                  % (pos, len(mine), ', '.join('%s %.2f' % (c if not c.startswith(NEW) else 'new', s)
                                               for s, c in scored[:2]), len(mem), shared or 'none'))
        if content.get(dig) == NEW:
            twins += 1                         # the same file twice in the folder
        elif dig in content or (size_of.get(name) == size and name not in new_names):
            dups += 1
            dup_codes.add(content.get(dig) or code_of.get(name) or 'uncoded')
        elif len(mine) >= 50 and best[0] >= 0.9 and not another_group(p, path_of.get(best[1]), students):
            same_text += 1
            same_codes.append('a new one' if best[1].startswith(NEW) else best[1])
        elif name in new_names:
            clashes += 1                       # two different files of the folder, one name
        elif name in code_of and name not in size_of:
            taken += 1                         # it would take that code: never
            taken_codes.add(code_of[name])
        elif name in size_of and size_of[name] > 0:   # an empty file is a failed download
            held += 1
            held_codes.add(code_of.get(name) or 'uncoded')
        else:
            if not dry:
                shutil.copy2(p, os.path.join(ent, name))
            size_of[name], content[dig] = size, NEW
            new_names.add(name)
            texts[NEW + str(brought)] = mine
            path_of[NEW + str(brought)] = p
            if len(mine) >= 50 and best[0] >= 0.9:
                other_group.append('file %d ~ %s' % (pos, 'a new one' if best[1].startswith(NEW) else best[1]))
            brought += 1
            low_text += len(mine) < 50
    print('%s: %d files in the folder' % ('dry run' if dry else 'import', len(found)))
    print('  already in entregas/ (same name and size, or same content): %d  %s'
          % (dups, ', '.join(sorted(dup_codes))))
    print('  already in entregas/ as another file with the same text: %d  %s'
          % (same_text, ', '.join(sorted(same_codes))))
    print('  the same file twice in the folder: %d' % twins)
    print('  held, same name as a file already there but another size: %d  %s'
          % (held, ', '.join(sorted(held_codes))))
    print('  held, same name as another new file but other content: %d' % clashes)
    print('  held, same name as the file of a coded copy that is not in entregas/: %d  %s'
          % (taken, ', '.join(sorted(taken_codes))))
    if other_group:
        print('  imported although nearly the same text as another copy, because another group sent it '
              '(possible copying between groups, look at it): %d  %s' % (len(other_group), ', '.join(other_group)))
    if taken or held or clashes:
        print('  rename a held file (e.g. add the group: "S201G6 problem set.pdf") and import it again')
    print('  %s entregas/: %d, of which %d with too little text to compare (scans?)'
          % ('would be copied to' if dry else 'copied to', brought, low_text))
    print()


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        return
    argv, src, only = sys.argv[1:], None, None
    if '--from' in argv:
        k = argv.index('--from')
        src, argv = argv[k + 1], argv[:k] + argv[k + 2:]
    if '--only' in argv:
        k = argv.index('--only')
        only, argv = set(argv[k + 1].upper().split(',')), argv[:k] + argv[k + 2:]
    args = [a for a in argv if not a.startswith('--')]
    redo, again, dry = '--all' in argv, '--again' in argv, '--dry-run' in argv
    ps_dir = os.path.abspath(args[0])
    ent = os.path.join(ps_dir, 'entregas')
    own = os.path.join(ps_dir, 'estudiantes', 'roster.csv')
    roster = args[1] if len(args) > 1 else (
        own if os.path.exists(own) else os.path.join(ps_dir, '..', '..', 'estudiantes', 'roster.csv'))
    if roster != own and len(args) <= 1:
        print('no estudiantes/roster.csv in this folder: using the course roster two folders above, '
              'if there is one (put the class list in estudiantes/roster.csv to use your own).')
    out_dir = os.path.join(ps_dir, 'anonimizadas')
    tmp_dir = os.path.join(ent, '_tmp')
    key_path = os.path.join(ent, 'clave_grupos.csv')
    if not os.path.exists(roster):
        sys.exit('No class list: save the participants export from Moodle as '
                 'estudiantes/roster.csv (ARRANQUE.md says how), then run this again.')
    global STUDENT_ID
    STUDENT_ID = curso.student_id(curso.load(ps_dir))
    print('student ID pattern (curso.json): %s' % ('set' if STUDENT_ID else
          'none; only the roster\'s own ID numbers are removed'))
    students, ids, groups = read_roster(roster)
    os.makedirs(ent, exist_ok=True)
    anon_mode = choose_mode(argv, out_dir, dry, only)       # None only in a dry run with no route yet

    # The key against the files, before anything changes.
    k = check_key(ent, key_path, out_dir)
    print_key_check(k)
    if k['gone'] and not redo:
        print('FIX: the key gives %s a file that is no longer in entregas/ (renamed or moved out?).'
              % ', '.join(k['gone']))
        print('     Put each file back under its old name. If the copy should go instead, delete')
        print('     anonimizadas/<code>.pdf. %s' % ('Shown only: a dry run changes nothing.' if dry else 'Nothing done.'))
        if not dry:
            sys.exit(1)
    if src and k['uncoded'] and not dry:
        print('FIX: entregas/ already has %d file(s) with no code. Run without --from first to code them,'
              % k['uncoded'])
        print('     or move them out; then import. Nothing done.')
        sys.exit(1)
    if src:
        import_from(src, ent, key_path, dry, '--explain' in argv, students)
        if dry:
            return
    plain = anon_mode is False
    lang = None if plain or '--sin-ocr' in argv else ocr_language()
    if plain:
        print('route: WITHOUT anonymization. The copies in anonimizadas/ keep the names and IDs written in them.')
    else:
        print('route: anonymization')
        print('OCR of images: %s' % ('Tesseract, %s (on this computer)' % lang if lang else
                                     'off (--sin-ocr)' if '--sin-ocr' in argv else
                                     'not available here: names inside images are not searched'))
    covers = read_covers(os.path.join(out_dir, 'tapar.csv'))
    if plain and covers:
        print('tapar.csv ignored: nothing is covered on this route')
        covers = {}
    if redo:
        if covers:
            print('tapar.csv deleted with the old copies: its codes no longer apply')
            covers = {}
        shutil.rmtree(out_dir, ignore_errors=True)
    shutil.rmtree(tmp_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(tmp_dir)
    with open(os.path.join(out_dir, MODE_FILE), 'w', encoding='utf-8') as fh:
        json.dump({'anonimizar': bool(anon_mode),
                   'nota': 'chosen by the TA: ' + ('names removed from the copies' if anon_mode
                           else 'copies coded but NOT redacted, names kept')}, fh, ensure_ascii=False)

    subs = sorted(f for f in os.listdir(ent) if is_submission(f))
    empty = [f for f in subs if os.path.getsize(os.path.join(ent, f)) == 0]
    if empty:                                  # failed downloads: nothing to code
        subs = [f for f in subs if f not in empty]
        print('%d empty file(s) in entregas/ skipped (a failed download?)' % len(empty))

    # Codes already given keep their meaning, so a check or a grading already
    # started stays valid when a late submission arrives.
    known = {}
    if not redo and os.path.exists(key_path):
        with open(key_path, encoding='utf-8-sig', newline='') as fh:
            for row in csv.DictReader(fh):
                if os.path.exists(os.path.join(out_dir, row['codigo'] + '.pdf')):
                    known[nfc(row['archivo_original'])] = row['codigo']
    if not redo:
        orphans = sorted(f[:-4] for f in os.listdir(out_dir)
                         if re.fullmatch(r'G\d+\.pdf', f) and f[:-4] not in known.values())
        if orphans:
            back = relink(orphans, [f for f in subs if nfc(f) not in known], ent, out_dir)
            known.update(back)
            print('copies missing from the key, relinked by their text: %s; not relinked: %s'
                  % (', '.join(sorted(back.values())) or 'none',
                     ', '.join(c for c in orphans if c not in back.values()) or 'none'))

    # Ordinary vocabulary: the problem set's own documents, plus any word that
    # appears in four or more different submissions.
    common = set()
    for f in os.listdir(ps_dir):
        p = os.path.join(ps_dir, f)
        if f.lower().endswith('.pdf'):
            common.update(t for w in words_of_pdf(p) for t in tokens(w))
        elif f.lower().endswith('.docx'):
            common.update(t for w in words_of_docx(p) for t in tokens(w))
    seen_in = {}
    for f in subs:
        p = os.path.join(ent, f)
        try:
            ws = words_of_pdf(p) if f.lower().endswith('.pdf') else words_of_docx(p)
        except Exception:
            continue
        for t in {t for w in ws for t in tokens(w)}:
            seen_in[t] = seen_in.get(t, 0) + 1
    common.update(t for t, k in seen_in.items() if k >= 4)
    m = Matcher(students, ids, common)

    new = [f for f in subs if nfc(f) not in known]
    start = max([int(c[1:]) for c in known.values()] + [0]) + 1
    codes = ['G%02d' % (start + k) for k in range(len(new))]
    random.SystemRandom().shuffle(codes)
    old = [(f, known[nfc(f)]) for f in subs if nfc(f) in known]
    if again and only:
        key_rows = [(c, f) for f, c in old if c not in only]
        todo = [(f, c) for f, c in old if c in only] + list(zip(new, codes))
        print('%d already coded: %d redone with the same codes, the rest kept; %d new'
              % (len(old), len(todo) - len(new), len(new)))
    elif again:
        key_rows, todo = [], old + list(zip(new, codes))
        print('%d already coded: redone with the same codes; %d new' % (len(old), len(new)))
    else:
        key_rows, todo = [(c, f) for f, c in old], list(zip(new, codes))
        print('%d already coded, kept as they are; %d new' % (len(old), len(new)))

    unknown = sorted(set(covers) - {c for _, c in todo} - {c for _, c in old})
    if unknown:
        print('tapar.csv names codes that do not exist: %s' % ', '.join(unknown))
    lone_spots, locked, page_one, covered = [], [], [], []
    own_spots, own_ordinary, ocr_spots, made = [], 0, [], []
    if plain:
        print('code  pages')
    else:
        print('code  pages  names  joined  kept-alone  ids/emails  label-lines  images  in-images  left-after-check  near-removed')
    for f, code in sorted(todo, key=lambda x: x[1]):
        out = os.path.join(out_dir, code + '.pdf')
        try:
            if os.path.exists(out):
                open(out, 'r+b').close()       # open in a viewer: MuPDF would fail on save
            src = os.path.join(ent, f)
            if f.lower().endswith('.docx'):
                src = os.path.join(tmp_dir, code + '.pdf')
                docx_to_pdf(os.path.join(ent, f), src)
            if plain:
                n = plain_copy(src, out)
            else:
                mem = members(os.path.join(ent, f), students)
                own = set().union(*(students[i] for i in mem)) if mem else set()
                n = anonymize(src, out, m, code, lone_spots, covers.get(code, ()), own, lang)
        except PermissionError:
            locked.append(code)          # open in a PDF viewer: Windows will not replace it
            if os.path.exists(out):
                key_rows.append((code, f))
            print('%-4s  open in another program, not replaced' % code)
            continue
        except Exception as e:
            # Never let an error message carry a student's file name or text.
            print('%-4s  failed (%s); %s' % (code, type(e).__name__, 'not copied' if plain else 'not anonymized'))
            if os.path.exists(out):
                key_rows.append((code, f))       # an earlier copy: the code still holds
            continue
        key_rows.append((code, f))
        if n['page_one']:
            page_one.append('%s p.1: %s' % (code, n['page_one']))
        if n['covered']:
            covered.append('%s (%d)' % (code, n['covered']))
        own_spots += n['own']
        own_ordinary += n['own_ordinary']
        if n['ocr']:
            ocr_spots.append('%s p.%s' % (code, ','.join(map(str, n['ocr_pages']))))
        made.append((code, out, n['tiles']))
        if plain:
            print('%-4s  %5d' % (code, n['pages']))
        else:
            print('%-4s  %5d  %5d  %6d  %10d  %10d  %11d  %6d  %9d  %16d  %12d%s' % (
                code, n['pages'], n['names'], n['joined'], n['alone'], n['ids'], n['labels'], n['images'],
                n['ocr'], n['left'], n['near'], '  (metadata left!)' if n['meta'] else ''))

    with open(key_path, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['codigo', 'archivo_original'])
        w.writerows(sorted(key_rows))
    shutil.rmtree(tmp_dir, ignore_errors=True)

    if locked:
        print()
        print('close %s in your PDF viewer, then run again with --again' % ', '.join(locked))

    # Every copy in one file, a bookmark per code, for a person's check by eye.
    tiles = -1
    if not plain:
        review, toc = fitz.open(), []
        for c, _ in sorted(key_rows):
            d = fitz.open(os.path.join(out_dir, c + '.pdf'))
            toc.append([1, c, review.page_count + 1])
            review.insert_pdf(d)
            d.close()
        review.set_toc(toc)
        review.set_metadata({})
        try:
            review.save(os.path.join(ent, 'revisar_anonimizadas.pdf'), garbage=4, deflate=True)
        except Exception:
            print('the review file is open in another program, not replaced')
        review.close()

        try:
            tiles = write_image_review(os.path.join(ent, 'revisar_imagenes.pdf'), made)
        except Exception:
            tiles = -1
            print('revisar_imagenes.pdf is open in another program, not replaced')

    if covered:
        print()
        print('areas covered from tapar.csv: ' + ', '.join(covered))
    known_groups, unsure = {}, []
    if any(groups):
        table = write_groups(key_rows, out_dir, students, groups, ent,
                             lambda s: any(t in m.strict for t in tokens(s)))
        known_groups, unsure = write_groups.result, write_groups.unsure
        coverage(table, groups, out_dir)
    possible_duplicates(key_rows, ent, students, known_groups)

    if plain:
        # Nothing was removed, so there are no names to look for. Only the groups remain.
        print()
        print('TO CHECK (TA): 5. groups not confirmed by the students\' names: check each against Moodle\'s groups: %s'
              % (', '.join(unsure) if unsure else 'none'))
        print()
        print('%d copies in anonimizadas/ (coded, NOT anonymized) ; key in entregas/ (off limits to agents)'
              % len(key_rows))
        return
    # What a person should look at, most likely to be a real name first.
    print()
    print('TO CHECK BY EYE (TA), in entregas/revisar_anonimizadas.pdf and revisar_imagenes.pdf.')
    print('For a name still visible, the area goes in anonimizadas/tapar.csv (codigo,pagina,zona);')
    print('then run --again --only <code>.')
    items = [
        ('1. words of the copy\'s own students still in it: probably real names', own_spots),
        ('2. names covered inside images by OCR: check the cover is complete', ocr_spots),
        ('3. page 1 with no name found in its text, and an image or little text', page_one),
        ('4. other roster words kept alone on their line: usually ordinary words',
         [s for s in dict.fromkeys(lone_spots) if s not in own_spots]),
        ('5. groups not confirmed by the students\' names: check each against Moodle\'s groups', unsure),
    ]
    for title, spots in items:
        print('  %s: %s' % (title, ', '.join(spots) if spots else 'none'))
    if own_ordinary:
        print('     (also %d words of the copies\' own students that are ordinary vocabulary, not listed)'
              % own_ordinary)
    print('  revisar_imagenes.pdf: %s' % (
        'not written' if tiles < 0 else '%d image areas of the copies made in this run%s' % (
            tiles, '' if lang else '; OCR was off, so look at every one' if tiles else '')))
    print()
    print('%d copies in anonimizadas/ ; key and review files in entregas/ (off limits to agents)'
          % len(key_rows))
    print('roster: %d students; name tokens matched anywhere: %d; only beside the same student: %d'
          % (len(students), len(m.strict), len(m.all_tokens & common)))


def order(g):
    s, n = g.split()
    return s, int(n[1:])


def coverage(table, groups, out_dir):
    """The roster's groups with no copy, in the seminars that have copies, except those in
    anonimizadas/sin_entrega.csv (grupo, motivo): groups known to have sent nothing."""
    have = {g for _, g, *_ in table if g}
    seminars = {g.split()[0] for g in have}
    on_roster = {g for g in groups if g and g.split()[0] in seminars}
    excused = set()
    path = os.path.join(out_dir, 'sin_entrega.csv')
    if os.path.exists(path):
        with open(path, encoding='utf-8-sig', newline='') as fh:
            for r in csv.DictReader(fh):
                g = GROUP_LABEL.search(norm(r.get('grupo') or ''))
                if g:
                    excused.add('S%s G%d' % (g.group(1), int(g.group(2))))
    missing = sorted(on_roster - have - excused, key=order)
    print()
    print('coverage: %d roster groups in %s; with a copy: %d; in sin_entrega.csv: %d; NO COPY: %s'
          % (len(on_roster), ', '.join(sorted(seminars)) or '-', len(on_roster & have),
             len(on_roster & excused), ', '.join(missing) or 'none'))
    stray = sorted(have - on_roster, key=order)
    if stray:
        print('  groups with a copy but no student on the roster: %s' % ', '.join(stray))
    both = sorted(have & excused, key=order)
    if both:
        print('  FIX: in sin_entrega.csv but with a copy: %s (take them out of sin_entrega.csv)'
              % ', '.join(both))
    if missing:
        print('  for each: find the submission (e-mail, a draft in Moodle) or, once you know it')
        print('  sent nothing, add it to anonimizadas/sin_entrega.csv (grupo,motivo)')


if __name__ == '__main__':
    main()
