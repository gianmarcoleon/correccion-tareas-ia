"""
Copy the grading notes onto the students' original submissions, at exactly the same
page and position, without anyone reading the originals.

    python -I ../../tools/notas_a_originales.py <task folder>

Reads <task folder>/correccion/*_comentado.pdf (the coded copies, anonymized or not, with the notes) and,
through entregas/clave_grupos.csv, the matching original in entregas/. Writes
<task folder>/final/<group>_comentado.pdf: the original with the same notes.

entregas/ and final/ contain students' names. Like anonymize_submissions.py, this script
prints nothing from them: only codes, groups and counts, also when something fails.
A copy whose page count or page size differs from its original is skipped and reported.
"""
import csv
import os
import shutil
import site
import subprocess
import sys
import unicodedata

sys.path.append(site.getusersitepackages())   # -I hides it; PyMuPDF often lives there
sys.stdout.reconfigure(encoding="utf-8")
import fitz  # PyMuPDF

# the notes' author as finish_grading.py writes it, in es, ca and en (its TEXTS[...]["author"])
AUTHORS = ("Corrección", "Correcció", "Feedback")

fitz.TOOLS.mupdf_display_errors(False)   # MuPDF messages could quote a file's contents


def nfc(s):
    return unicodedata.normalize("NFC", s)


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


def same_geometry(a, b):
    if a.page_count != b.page_count:
        return False
    return all(abs(pa.rect.width - pb.rect.width) < 1 and abs(pa.rect.height - pb.rect.height) < 1
               and pa.rotation == pb.rotation for pa, pb in zip(a, b))


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    ps = os.path.abspath(sys.argv[1])
    ent, corr, anon = (os.path.join(ps, d) for d in ("entregas", "correccion", "anonimizadas"))
    out = os.path.join(ps, "final")
    tmp = os.path.join(out, "_tmp")
    os.makedirs(tmp, exist_ok=True)

    with open(os.path.join(ent, "clave_grupos.csv"), encoding="utf-8-sig", newline="") as fh:
        original_of = {r["codigo"]: r["archivo_original"] for r in csv.DictReader(fh)}
    with open(os.path.join(anon, "grupos.csv"), encoding="utf-8", newline="") as fh:
        group_of = {r["codigo"]: r["grupo"] for r in csv.DictReader(fh)}
    files = {nfc(f): f for f in os.listdir(ent)}

    done, skipped = 0, []
    for code in sorted(group_of):
        g = group_of[code]
        name = (g.replace(" ", "_") if g else code) + "_comentado.pdf"
        commented = os.path.join(corr, name)
        if not os.path.exists(commented):
            continue                                   # not graded (another seminar)
        try:
            f = files.get(nfc(original_of.get(code, "")))
            if not f:
                skipped.append("%s (original not found)" % code)
                continue
            src = os.path.join(ent, f)
            if f.lower().endswith(".docx"):
                pdf = os.path.join(tmp, code + ".pdf")
                docx_to_pdf(src, pdf)
                src = pdf
            orig, notes = fitz.open(src), fitz.open(commented)
            if not same_geometry(orig, notes):
                skipped.append("%s (pages differ: %d vs %d)" % (code, orig.page_count, notes.page_count))
                orig.close(), notes.close()
                continue
            n = 0
            for pno, page in enumerate(notes):
                for a in page.annots(types=[fitz.PDF_ANNOT_TEXT]):
                    if a.info.get("title") not in AUTHORS:
                        continue
                    new = orig[pno].add_text_annot(a.rect.tl, a.info["content"], icon=a.info.get("name") or "Comment")
                    new.set_info(title=a.info.get("title"))
                    new.update()
                    n += 1
            orig.save(os.path.join(out, name), garbage=0, deflate=True)
            print("%s -> %s: %d notes, %d pages" % (code, name[:-14], n, orig.page_count))
            orig.close(), notes.close()
            done += 1
        except Exception as e:
            # Never let an error message carry a student's file name or text.
            skipped.append("%s (failed: %s)" % (code, type(e).__name__))
    shutil.rmtree(tmp, ignore_errors=True)
    print()
    print("%d originals with notes in final/; skipped: %s" % (done, ", ".join(skipped) or "none"))
    print("final/ contains students' names: off limits to AI agents, like entregas/.")


if __name__ == "__main__":
    main()
