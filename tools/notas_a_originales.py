"""
Copy the grading notes onto the students' original submissions, at exactly the same
page and position, without anyone reading the originals.

    cd "tareas/<name>" && python -I ../../tools/notas_a_originales.py .

Reads <task folder>/correccion/*_comentado.pdf (the coded copies, anonymized or not, with the notes) and,
through entregas/clave_grupos.csv, the matching original in entregas/. Writes
<task folder>/final/<group>_comentado.pdf: the original with the same notes. Originals sent as
.docx, .odt or .doc are converted again on this computer, the same way the anonymizer did.

entregas/ and final/ contain students' names. Like anonymize_submissions.py, this script
prints nothing from them: only codes, groups and counts, also when something fails.
A copy whose page count or page size differs from its original is skipped and reported, and
then the exit status is 1, so the upload does not go ahead with some originals missing.
It stops before writing anything when two codes have the same group (their files would
overwrite each other): it names the codes.
"""
import os
import shutil
import site
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
sys.path.append(site.getusersitepackages())   # -I hides it; PyMuPDF often lives there
sys.stdout.reconfigure(encoding="utf-8")
import espacio
import fitz  # PyMuPDF
import tablas
from anonymize_submissions import docx_to_pdf, is_office   # one conversion for both scripts

# the notes' author as finish_grading.py writes it, in es, ca and en (its TEXTS[...]["author"])
AUTHORS = ("Corrección", "Correcció", "Feedback")

fitz.TOOLS.mupdf_display_errors(False)   # MuPDF messages could quote a file's contents


def nfc(s):
    return unicodedata.normalize("NFC", s)


def same_geometry(a, b):
    if a.page_count != b.page_count:
        return False
    return all(abs(pa.rect.width - pb.rect.width) < 1 and abs(pa.rect.height - pb.rect.height) < 1
               and pa.rotation == pb.rotation for pa, pb in zip(a, b))


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    espacio.check_options(sys.argv[1:])
    ps = os.path.abspath(sys.argv[1])
    ent, corr, anon = (os.path.join(ps, d) for d in ("entregas", "correccion", "anonimizadas"))
    out = os.path.join(ps, "final")
    key = os.path.join(ent, "clave_grupos.csv")
    if not os.path.exists(key):
        sys.exit("the key (entregas/clave_grupos.csv) is missing: nothing to match the copies with")

    original_of = {r["codigo"].strip(): r["archivo_original"]
                   for r in tablas.read_rows(key, ("codigo", "archivo_original"), "entregas/clave_grupos.csv")}
    group_of = tablas.read_groups(ps)
    graded = [c for c in group_of if os.path.exists(os.path.join(
        corr, (group_of[c].replace(" ", "_") if group_of[c] else c) + "_comentado.pdf"))]
    dup = tablas.shared_groups(group_of, graded)
    if dup:
        sys.exit("STOPPED, nothing written: %s. Their originals would overwrite each other in final/. Decide in "
                 "anonimizadas/grupos.csv which group each copy is, run finish_grading.py again, then this."
                 % tablas.shared_message(dup))
    files = {nfc(f): f for f in os.listdir(ent)}
    tmp = os.path.join(out, "_tmp")
    os.makedirs(tmp, exist_ok=True)

    done, skipped = 0, []
    for code in sorted(group_of, key=tablas.code_order):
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
            if is_office(f):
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
    if skipped:
        print("NOT DONE for the copies skipped above: fix them before the upload (moodle.py stops on a missing PDF)")
        sys.exit(1)


if __name__ == "__main__":
    espacio.guard(main)
