"""
Check the graders' files for one problem set, then write the annotated PDFs,
notas.csv and a summary of points and flags. Any problem set: what is graded
and how it adds up comes from the rubric file.

    cd "tareas/<name>" && python -I ../../tools/finish_grading.py . rubrica.json [--out <folder>]
                             [--check-rubric] [--parcial]
    (the two folders/files come first, then the options; an unknown option is refused)

  <task folder>    the problem set's folder, normally "." (run from inside it). Copies are
                 read from <task folder>/anonimizadas/ (and the code -> seminar group
                 table, grupos.csv).
  <rubric.json>  the problem set's rubric (see GRADING_GUIDE.md), normally rubrica.json.
  --out          where the graders' JSON files are and where the outputs go;
                 default <task folder>/correccion.
  --parcial      work only on the copies that already have a JSON file (the pilot, or a
                 wave in progress), instead of reporting the others as MISSING.
  --check-rubric validate the rubric itself (values, failure codes, numeric specs,
                 comment style of the code texts) and stop. Run it before grading.
  The scores of <task folder>/correccion/similitud.json (similitud.py) fill the two
  suspicion columns and the list of similar copies.

Comments. For a check whose rubric entry has "fallos" (a bank of failure codes) the
grader writes only "fallo" (OK, a code of the bank, or OTRO) and, if it helps, a short
"detalle". The comment students read is built here: the bank's text for the code plus
the detail ("Correcto." / "Correcte." / "Correct." for OK). Only OTRO, or a check with no bank, needs
the grader's own "comentario". The score must be the one the bank gives that code.

Writes into the output folder:
  <group>_comentado.pdf   each copy with the comments as sticky notes (author
                          "Corrección", "Correcció" or "Feedback", by the rubric's
                          comentarios.idioma), named by seminar group (S101_G4). Each
                          note sits beside the part it comments, found through the
                          rubric's "encabezado" and "apartados"; where they are
                          missing or not found, the page's notes are spaced evenly.
                          The general note sits at the top of page 1.
  notas.csv               one row per copy: points per block, final grade,
                          number of flags, possible copy, and the two suspicion
                          scores (solutions manual, AI), 0-3
  An optional <out>/mitad.csv (columns grupo, mensaje) lists copies that the person grading
  has decided are plainly copied: they keep their points per block, but nota_final is
  half of the grade earned, notas.csv has mitad = 1, and the general note on page 1 says so
  with the message (the text the students read). moodle.py reads the same file. Every row needs a message and a group of this problem set.
  Copying and AI, once the TA has confirmed the session's proposal (revision_ta.py aplicar-copias):
  <out>/copias.csv (grupo, bloque, tipo, mensaje) sets the block's checks, the completeness checks that
  point to it and the copy rule's anula_checks to 0, with the message as their comment;
  <out>/aviso_ia.csv (grupo, mensaje) adds the message to the general note. The JSON files are not
  changed; notas.csv has copia_confirmada and aviso_ia.
  resumen.md              spread of points per check, every flag, and every
                          suspicion of 1 or more, for the report

Numbers students read (the notes, the page-1 summary) have a decimal point when comentarios.idioma
is "en" (7.5 / 10) and a decimal comma in "es" and "ca" (7,5 / 10); resumen.md follows the same rule.

It stops, writing nothing, and exits with 1 when anything is wrong: a MISSING or invalid grader's file,
a bad row in mitad.csv, copias.csv or aviso_ia.csv, two codes with the same group (their PDFs and
grades would overwrite each other: the codes are named), or no graded copy at all. With the rubric's
"seminarios", copies with no group are listed as NOT GRADED (they are never left out silently).
--check-rubric exits with 1 when the rubric has errors.

Never reads entregas/ or estudiantes/.
"""
import collections
import copy
import csv
import json
import os
import re
import sys
import site
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
sys.path.append(site.getusersitepackages())   # with python -I too: PyMuPDF often lives there
import espacio
import fitz
import tablas

CHECK_FIELDS = {"id", "puntos", "pagina", "evidencia", "revisar", "motivo_revisar"}
# medio: "texto" or "imagen"; paginas: every page the answer uses; comentario, fallo, detalle: see "Comments"
OPTIONAL_FIELDS = {"copia", "medio", "paginas", "comentario", "fallo", "detalle", "tipo_duda"}
# the kind of doubt behind a flag, so the TA rules on cases, not copy by copy (revision_ta.py casos)
TIPOS_DUDA = ("GRAFICO", "LECTURA", "JUSTIFICACION", "INCOMPLETO", "ILEGIBLE", "CRITERIO", "OTRO")
TOP_FIELDS = {"codigo", "checks", "posible_copia", "motivo_copia", "comentario_general"}
# Signals for the TA, never part of the grade: work that follows a solutions manual
# too closely, and work that may have been written entirely with AI. 0-3 confidence.
SUSPICIONS = {"solucionario": "Solutions manual", "ia": "Written with AI"}
OK_TEXT = {"es": "Correcto.", "ca": "Correcte.", "en": "Correct."}
# Every fixed text a student reads, in the three languages of comentarios.idioma.
TEXTS = {
    "es": {"author": "Corrección", "title": "Corrección de la %s", "counts": " (cuenta %s / %s)",
           "earned": "Nota obtenida en la corrección: %s / %s",
           "half": "Nota: %s / %s (la mitad de la nota obtenida)", "grade": "Nota: %s / %s",
           "zero": "%s: 0 puntos. %s"},
    "ca": {"author": "Correcció", "title": "Correcció de la %s", "counts": " (compta %s / %s)",
           "earned": "Nota obtinguda a la correcció: %s / %s",
           "half": "Nota: %s / %s (la meitat de la nota obtinguda)", "grade": "Nota: %s / %s",
           "zero": "%s: 0 punts. %s"},
    "en": {"author": "Feedback", "title": "Feedback on %s", "counts": " (counts %s / %s)",
           "earned": "Grade earned: %s / %s",
           "half": "Grade: %s / %s (half of the grade earned)", "grade": "Grade: %s / %s",
           "zero": "%s: 0 points. %s"},
}
# comentarios.tratamiento: the address forms each language allows (accents optional); en has none.
ADDRESS = {"es": ("ustedes", "vosotros", "tu", "usted"), "ca": ("vosaltres", "vostes", "tu", "voste"), "en": ()}
RESERVED = ("OK", "OTRO")        # failure codes every check accepts besides its own bank

VOSOTROS = re.compile(r"\b(?:hab[eé]is|pod[eé]is|ten[eé]is|sab[eé]is|deb[eé]is|vuestr[oa]s?|vosotr[oa]s|\w+[aá]steis)\b",
                      re.IGNORECASE)
# Catalan "vosaltres" forms, which a text addressed as "vostès" must not use: the pronoun and the
# possessive, the most common verbs, and the second person plural endings of the imperfect and the
# future; plus the imperative/present in -eu, except the words that only look like one.
VOSALTRES = re.compile(r"\b(?:vosaltres|vostr[ea]s?|vostres|heu|teniu|podeu|sabeu|feu|voleu|sou|aneu|digueu|"
                       r"\w+(?:àveu|íeu|àreu|éreu|areu|ereu|ireu)|\w{3,}eu)\b", re.IGNORECASE)
NOT_VOSALTRES = {"preu", "preus", "museu", "europeu", "trofeu", "arreu", "jueu", "liceu", "ateneu", "hebreu",
                 "plebeu", "apogeu", "fariseu", "corifeu", "mausoleu", "perigeu", "himeneu", "romeu"}
ALWAYS_FORBIDDEN = {
    "es": [r"\bIA\b", r"inteligencia artificial", r"\bClaude\b", r"\bChatGPT\b", r"solucionario"],
    "ca": [r"\bIA\b", r"intel[·.\-]?l?ig[eè]ncia artificial", r"\bClaude\b", r"\bChatGPT\b", r"solucionari"],
    "en": [r"\bAI\b", r"artificial intelligence", r"\bClaude\b", r"\bChatGPT\b", r"solutions? manual"],
}


def plain(word):
    """'Vostès' -> 'vostes', 'tú' -> 'tu': address forms compared without accents or capitals."""
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFD", str(word or "").strip().lower())
                   if unicodedata.category(ch) != "Mn")


def fmt(x, lang="es"):
    """A number as students read it: a decimal point in English, a decimal comma in es and ca."""
    return f"{x:g}" if lang == "en" else f"{x:g}".replace(".", ",")


def group_key(g):
    m = re.match(r"S(\d+) G(\d+)", g or "")
    return (int(m.group(1)), int(m.group(2))) if m else (10**9, 0)


class Rubric:
    def __init__(self, path):
        r = json.loads(Path(path).read_text(encoding="utf-8"))
        self.title = r.get("tarea", "")
        self.seminars = tuple(r.get("seminarios") or ())
        com = r.get("comentarios", {})
        # Comments follow the TA's own style; a rubric may still ask for these checks.
        self.register_raw = com.get("tratamiento")
        self.register = plain(self.register_raw) or None
        self.lang = com.get("idioma", "es")      # language of the comments students read: "es", "ca" or "en"
        self.text = TEXTS.get(self.lang, TEXTS["es"])
        self.num = lambda x: fmt(x, self.lang)
        self.forbidden = [re.escape(w) for w in com.get("prohibido", [])] + \
            ALWAYS_FORBIDDEN.get(self.lang, ALWAYS_FORBIDDEN["es"])
        self.blocks = r["bloques"]
        self.copy = r.get("copia")
        self.checks = [c for b in self.blocks for c in b["checks"]]
        self.block_of = {c["id"]: b for b in self.blocks for c in b["checks"]}
        self.max_grade = sum(b.get("peso", 1) * sum(c["max"] for c in b["checks"]) for b in self.blocks)
        # Where each note goes: an exercise's heading as students write it, and the labels
        # of each part. A check can point to another block's exercise ("ejercicio"), as a
        # completeness check does.
        self.headings = {b["id"]: re.compile(b["encabezado"], re.IGNORECASE) for b in self.blocks if b.get("encabezado")}
        self.exercise_order = {bid: i for i, bid in enumerate(self.headings)}
        self.exercise_of = {c["id"]: c.get("ejercicio", b["id"]) for b in self.blocks for c in b["checks"]}
        self.check_index = {c["id"]: i for i, c in enumerate(self.checks)}

    def reading_key(self, spec):
        """Where a part comes in a copy: its exercise, then the exercise's heading
        before its labelled parts."""
        order = self.exercise_order.get(self.exercise_of[spec["id"]], len(self.exercise_order))
        return (order, 1 + self.check_index[spec["id"]] if spec.get("apartados") else 0)

    def positions(self, page, specs):
        """The height on the page of each check's part, None where it is not found. A
        part is looked for between its exercise's heading and the next exercise's."""
        ls = page_lines(page)
        heads = {ex: next((j for j, (_, t) in enumerate(ls) if rx.search(t)), None)
                 for ex, rx in self.headings.items()}
        ys, start = [], 0
        for spec in specs:
            ex = self.exercise_of[spec["id"]]
            h = heads.get(ex)
            labels = spec.get("apartados") or []
            if not labels:
                ys.append(ls[h][0] if h is not None else None)
                continue
            j0 = max(start, h if h is not None else 0)
            later = [heads[e] for e in heads if heads[e] is not None and heads[e] > j0
                     and self.exercise_order[e] > self.exercise_order.get(ex, -1)]
            j1, rx, y = (min(later) if later else len(ls)), label_re(labels), None
            for j in range(j0, j1):
                if rx.search(ls[j][1]):
                    y, start = ls[j][0], j        # the same line may anchor the next part too
                    break
            ys.append(y)
        return ys

    def comment_problems(self, text):
        out = []
        if self.lang == "es" and self.register == "ustedes":
            out += ["vosotros form: '%s'" % m.group(0) for m in VOSOTROS.finditer(text)]
        if self.lang == "ca" and self.register == "vostes":
            out += ["vosaltres form: '%s'" % m.group(0) for m in VOSALTRES.finditer(text)
                    if m.group(0).lower() not in NOT_VOSALTRES]
        out += ["forbidden mention: '%s'" % m.group(0)
                for p in self.forbidden for m in re.finditer(p, text, re.IGNORECASE)]
        if self.lang in ("es", "ca"):
            out += ["decimal point: '%s'" % m.group(0) for m in re.finditer(r"\d\.\d(?!\d{2})", text)]
            out += ["€ before the number: '%s'" % m.group(0) for m in re.finditer(r"€\s?\d", text)]
        elif self.lang == "en":
            # 3,5 in an English comment (1,000 is a thousands mark and stays)
            out += ["decimal comma: '%s'" % m.group(0) for m in re.finditer(r"(?<![\d,])\d+,\d(?!\d)", text)]
        return out

    def comment(self, c, spec):
        """The comment students read: built from the bank when the check has one and the grader
        gave a code; otherwise the grader's own comment."""
        bank, f = spec.get("fallos") or {}, c.get("fallo")
        free, detail = str(c.get("comentario", "")).strip(), str(c.get("detalle", "")).strip()
        if bank and f == "OK":
            base = str((bank.get("OK") or {}).get("texto") or OK_TEXT.get(self.lang, ""))
        elif bank and f in bank and f not in RESERVED:
            base = str(bank[f].get("texto", ""))
        else:
            return free
        return (base.strip() + " " + detail).strip()

    def fallo_problems(self, c, spec):
        bank, f = spec.get("fallos"), c.get("fallo")
        if not bank:
            return [] if str(c.get("comentario", "")).strip() else ["empty comment (this check has no failure codes)"]
        codes = [k for k in bank if k not in RESERVED]
        if f == "OK":
            return [] if c.get("puntos") == spec["max"] else ["fallo OK but it scores %s of %s" % (c.get("puntos"), spec["max"])]
        if f == "OTRO":
            return [] if str(c.get("comentario", "")).strip() else ["fallo OTRO needs a comentario"]
        if f in codes:
            want = bank[f]["puntos"]
            return [] if c.get("puntos") == want else ["fallo %s is worth %s, scored %s" % (f, want, c.get("puntos"))]
        return ["fallo %r is not OK, OTRO or one of %s" % (f, codes)]

    def problems(self):
        """Checks of the rubric itself: (errors, warnings)."""
        errs, warns, seen = [], [], set()
        if self.lang not in TEXTS:
            errs.append("comentarios.idioma %r is not 'es' (castellano), 'ca' (català) or 'en' (English)" % self.lang)
        elif self.register and self.register not in ADDRESS[self.lang] and not (self.lang == "en" and self.register == "you"):
            errs.append("comentarios.tratamiento %r is not one of %s for idioma %r" % (
                self.register_raw, ", ".join(ADDRESS[self.lang]) or "(none: leave it out)", self.lang))
        for c in self.checks:
            cid, v, bank = c["id"], c.get("valores") or [], c.get("fallos")
            if cid in seen:
                errs.append("duplicate check id %s" % cid)
            seen.add(cid)
            if not v or c.get("max") != max(v):
                errs.append("%s: max %r is not the largest of valores %s" % (cid, c.get("max"), v))
            if len(v) > 1 and not bank:
                warns.append("%s: no failure codes, the grader will write every comment" % cid)
            used = {c.get("max")}
            for k, e in (bank or {}).items():
                if k == "OTRO":
                    errs.append("%s: OTRO is reserved" % cid)
                elif k == "OK":
                    if not str(e.get("texto", "")).strip():
                        errs.append("%s/OK: empty texto" % cid)
                else:
                    if e.get("puntos") not in v:
                        errs.append("%s/%s: puntos %r not in valores %s" % (cid, k, e.get("puntos"), v))
                    used.add(e.get("puntos"))
                    if not str(e.get("texto", "")).strip():
                        errs.append("%s/%s: empty texto" % (cid, k))
                    warns += ["%s/%s texto %s" % (cid, k, w) for w in self.comment_problems(str(e.get("texto", "")))]
            if bank and set(v) - used:
                warns.append("%s: no failure code for %s (the grader would need OTRO)" % (cid, sorted(set(v) - used)))
            for n in c.get("numerico") or []:
                ok = isinstance(n, dict) and n.get("etiqueta") and (
                    (isinstance(n.get("valor"), (int, float)) and not isinstance(n.get("valor"), bool))
                    or (isinstance(n.get("valores"), list) and n["valores"]))
                if not ok:
                    errs.append("%s: bad numerico entry %r (needs etiqueta and valor or valores)" % (cid, n))
        return errs, warns

    def check(self, code, d, npages):
        errs, warns = [], []
        missing = TOP_FIELDS - set(d)
        if missing:
            return ["missing %s" % ", ".join(sorted(missing))], warns
        if d["codigo"] != code:
            errs.append("codigo is %r" % d["codigo"])
        got = [c.get("id") for c in d["checks"]]
        want = [c["id"] for c in self.checks]
        if got != want:
            errs.append("check ids %s, expected %s" % (got, want))
            return errs, warns
        for c, spec in zip(d["checks"], self.checks):
            extra = set(c) - CHECK_FIELDS - OPTIONAL_FIELDS
            if CHECK_FIELDS - set(c) or extra:
                errs.append("%s fields: missing %s, extra %s" % (c["id"], sorted(CHECK_FIELDS - set(c)), sorted(extra)))
            if c.get("puntos") not in spec["valores"]:
                errs.append("%s puntos %r not in %s" % (c["id"], c.get("puntos"), spec["valores"]))
            if not isinstance(c.get("revisar"), bool):
                errs.append("%s revisar is not true/false" % c["id"])
            if c.get("revisar") and not str(c.get("motivo_revisar", "")).strip():
                errs.append("%s flagged without a reason" % c["id"])
            if c.get("tipo_duda") not in (None, "") and c.get("tipo_duda") not in TIPOS_DUDA:
                errs.append("%s tipo_duda %r is not one of %s" % (c["id"], c.get("tipo_duda"), ", ".join(TIPOS_DUDA)))
            elif c.get("revisar") and not c.get("tipo_duda"):
                warns.append("%s flagged without tipo_duda (the review by cases will guess it)" % c["id"])
            p = c.get("pagina")
            if p is not None and not (isinstance(p, int) and 1 <= p <= npages):
                errs.append("%s pagina %r (copy has %d pages)" % (c["id"], p, npages))
            ps = c.get("paginas", [])
            if not isinstance(ps, list) or any(not (isinstance(x, int) and 1 <= x <= npages) for x in ps):
                errs.append("%s paginas %r (copy has %d pages)" % (c["id"], ps, npages))
            if c.get("medio", "texto") not in ("texto", "imagen"):
                errs.append("%s medio %r (texto or imagen)" % (c["id"], c.get("medio")))
            errs += ["%s %s" % (c["id"], e) for e in self.fallo_problems(c, spec)]
            if c.get("copia") and c.get("puntos") != 0:
                errs.append("%s uses old material but scores %s" % (c["id"], c["puntos"]))
            warns += ["%s %s" % (c["id"], w) for w in self.comment_problems(self.comment(c, spec))]
        warns += ["comentario_general %s" % w for w in self.comment_problems(d["comentario_general"])]
        if self.copy:
            in_block = [c for c in d["checks"] if self.block_of[c["id"]]["id"] == self.copy["bloque"]]
            n = sum(bool(c.get("copia")) for c in in_block)
            if n >= self.copy.get("minimo", 2):
                if any(c["puntos"] for c in in_block):
                    errs.append("copy rule: block %s should score 0" % self.copy["bloque"])
                for cid in self.copy.get("anula_checks", []):
                    if next(c for c in d["checks"] if c["id"] == cid)["puntos"] != 0:
                        errs.append("copy rule: %s should be 0" % cid)
                if d["posible_copia"] is not True:
                    errs.append("copy rule: posible_copia should be true")
        if d["posible_copia"] and not str(d["motivo_copia"]).strip():
            errs.append("posible_copia without motivo_copia")
        if not isinstance(d.get("observaciones", ""), str):
            errs.append("observaciones is not text")
        return errs, warns

    def totals(self, d):
        pts = {c["id"]: c["puntos"] for c in d["checks"]}
        raw = {b["id"]: sum(pts[c["id"]] for c in b["checks"]) for b in self.blocks}
        final = sum(b.get("peso", 1) * raw[b["id"]] for b in self.blocks)
        flags = sum(bool(c["revisar"]) for c in d["checks"])
        return raw, final, flags

    def summary_note(self, d, group, half=None, extra=()):
        raw, final, _ = self.totals(d)
        T = self.text
        lines = [T["title"] % self.title + (" · " + group if group else ""), ""]
        for b in self.blocks:
            top = sum(c["max"] for c in b["checks"])
            w = b.get("peso", 1)
            line = "%s: %s / %s" % (b["nombre"], self.num(raw[b["id"]]), self.num(top))
            if w != 1:
                line += T["counts"] % (self.num(w * raw[b["id"]]), self.num(w * top))
            lines.append(line)
        if half is not None:
            lines += ["", T["earned"] % (self.num(final), self.num(self.max_grade)),
                      T["half"] % (self.num(final / 2), self.num(self.max_grade)),
                      "", half]
        else:
            lines += ["", T["grade"] % (self.num(final), self.num(self.max_grade))]
        for x in extra:
            lines += ["", x]
        lines += ["", d["comentario_general"]]
        return "\n".join(lines)


def page_lines(page):
    """The page's text lines, top to bottom, as (height, text)."""
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = re.sub(r"[​-‏⁠﻿\xa0]", " ", "".join(s["text"] for s in l["spans"])).strip()
            if t:
                out.append((l["bbox"][1], t))
    return sorted(out)


def label_re(labels):
    """A line that starts a part: "a)", "(a)", "a.", "1)", "1.3.", "Pregunta 2", "Apartado b"."""
    alts = "|".join(re.escape(x) for x in labels)
    return re.compile(r"^\s*(?:\d+\.\d*\.?\s*)?\(?(?:%s)\s*[\).:]|^\s*(?:pregunta|apartado|literal)\s*(?:%s)\b"
                      % (alts, alts), re.IGNORECASE)


def fill(ys, top, bottom):
    """Heights for the parts not found: between their neighbours, or evenly spaced."""
    known = [(i, y) for i, y in enumerate(ys) if y is not None]
    if not known:
        step = (bottom - top) / (len(ys) + 1)
        return [top + step * (i + 1) for i in range(len(ys))]
    out = list(ys)
    pts = [(-1, top)] + known + [(len(ys), bottom)]
    for (i0, y0), (i1, y1) in zip(pts, pts[1:]):
        for i in range(i0 + 1, i1):
            out[i] = y0 + (y1 - y0) * (i - i0) / (i1 - i0)
    return out


def annotate(src, dst, rubric, d, group, half=None, extra=()):
    doc = fitz.open(src)

    def add(page, y, text, icon="Comment"):
        a = page.add_text_annot(fitz.Point(page.rect.x1 - 30, y), text, icon=icon)
        a.set_info(title=rubric.text["author"])
        a.update()

    by_page = collections.defaultdict(list)
    for c, spec in zip(d["checks"], rubric.checks):
        by_page[min(max((c["pagina"] or 1) - 1, 0), len(doc) - 1)].append((c, spec))
    for pno, items in by_page.items():
        items.sort(key=lambda it: rubric.reading_key(it[1]))
        page, r = doc[pno], doc[pno].rect
        top = r.y0 + (70 if pno == 0 else 20)           # page 1's corner is for the general note
        ys = fill(rubric.positions(page, [s for _, s in items]), top, r.y1 - 40)
        placed = []
        for (c, spec), y in zip(items, ys):
            y = max(top, min(y, r.y1 - 30))
            while any(abs(y - p) < 22 for p in placed):  # keep the icons apart
                y += 22
            placed.append(y)
            add(page, min(y, r.y1 - 20), "%s: %s / %s\n%s" % (c["id"], rubric.num(c["puntos"]), rubric.num(spec["max"]), rubric.comment(c, spec)))
    add(doc[0], doc[0].rect.y0 + 25, rubric.summary_note(d, group, half, extra), icon="Note")
    try:
        doc.save(dst, garbage=0, deflate=True)
        saved = True
    except Exception as e:
        print("%s %s, not replaced" % (dst.name, "is open in another program" if isinstance(e, PermissionError)
                                       or "permission" in str(e).lower() else "could not be written (%s)" % type(e).__name__))
        saved = False
    doc.close()
    return saved


def write_summary(path, rubric, data, groups, susp, pairs):
    spread = collections.defaultdict(collections.Counter)
    flags = collections.defaultdict(list)
    for code in sorted(data, key=lambda c: group_key(groups.get(c))):
        for c in data[code]["checks"]:
            spread[c["id"]][c["puntos"]] += 1
            if c["revisar"]:
                flags[c["id"]].append("- **%s** (%s): %s" % (groups.get(code) or code, rubric.num(c["puntos"]),
                                                            " ".join(str(c["motivo_revisar"]).split())))
    values = sorted({v for c in rubric.checks for v in c["valores"]})
    out = ["## Spread of points per check (%d copies)" % len(data), "",
           "| Check | " + " | ".join(rubric.num(v) for v in values) + " | flagged |",
           "|---" * (len(values) + 2) + "|"]
    for c in rubric.checks:
        s = spread[c["id"]]
        out.append("| %s | %s | %d |" % (c["id"], " | ".join(str(s[v]) if s[v] else "" for v in values), len(flags[c["id"]])))
    counts = collections.defaultdict(collections.Counter)
    otro = []
    for code in sorted(data, key=lambda c: group_key(groups.get(c))):
        for c in data[code]["checks"]:
            counts[c["id"]][c.get("fallo") or "-"] += 1
            if c.get("fallo") == "OTRO":
                otro.append("- **%s** %s (%s): %s" % (groups.get(code) or code, c["id"], rubric.num(c["puntos"]),
                                                    " ".join(str(c.get("comentario", "")).split())))
    out += ["", "## Failure codes per check", "",
            "How often each code was used (- = the check has no codes). OTRO means the bank lacked the case.", ""]
    out += ["- **%s**: %s" % (c["id"], ", ".join("%s %d" % (k, n) for k, n in sorted(counts[c["id"]].items())))
            for c in rubric.checks]
    out += ["", "### OTRO (%d): cases the bank did not cover" % len(otro), ""] + (otro or ["None."])
    out += ["", "## Suspicions (signals for the TA, not part of the grade)", "",
            "Confidence 0-3: 1 weak, 2 moderate, 3 strong. Only 1 or more are listed, strongest first.", ""]
    for key, label in SUSPICIONS.items():
        rows = sorted(((susp(c, key), groups.get(c) or c) for c in data
                       if susp(c, key)["confianza"]), key=lambda x: (-x[0]["confianza"], group_key(x[1])))
        out += ["### %s (%d)" % (label, len(rows)), ""]
        out += ["- **%s** (%d; %s): %s" % (g, v["confianza"], ", ".join(v["donde"]) or "whole copy",
                                         " ".join(str(v["indicios"]).split())) for v, g in rows] or ["None."]
        out.append("")
    obs = [(groups.get(c) or c, " ".join(str(data[c].get("observaciones", "")).split())) for c in sorted(
        data, key=lambda c: group_key(groups.get(c))) if str(data[c].get("observaciones", "")).strip()]
    out += ["### Grader observations (%d)" % len(obs), "",
            "Concrete oddities the grader noticed that no script can measure (chat text addressed to the user, "
            "a change of language, a pasted passage).", ""] + ["- **%s**: %s" % o for o in obs] + (["None."] if not obs else []) + [""]
    name = lambda x: groups.get(x) or x
    out += ["### Similar to another copy (%d pairs)" % len(pairs), "",
            "Typed text only; word sequences shared by two copies and not by the statement or the solution.", ""]
    out += ["- **%s** and **%s**: %d shared sequences, longest %d words%s" % (
        name(p["a"]), name(p["b"]), p["comparten"], p["racha"],
        ' (starts: "%s…")' % p["inicio"] if p.get("inicio") else "") for p in pairs] or ["None."]
    out.append("")
    out += ["## Every flag", "", "Group, points given and the grader's reason.", ""]
    for c in rubric.checks:
        if flags[c["id"]]:
            out += ["### %s (%d)" % (c["id"], len(flags[c["id"]])), ""] + flags[c["id"]] + [""]
    path.write_text("\n".join(out), encoding="utf-8")
    return sum(len(v) for v in flags.values())


def load_rubric(path):
    """The rubric, or a stop with a message that names what is wrong (not a traceback)."""
    try:
        return Rubric(path)
    except FileNotFoundError:
        sys.exit("%s not found" % path)
    except ValueError as e:
        sys.exit("%s is not valid JSON (line %s): fix it, then run this again" % (path, getattr(e, "lineno", "?")))
    except KeyError as e:
        sys.exit("%s: a block or a check has no %s" % (path, e))
    except re.error as e:
        sys.exit("%s: an encabezado is not a valid regular expression (%s)" % (path, e))


def main():
    if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    espacio.check_options(sys.argv[1:], flags=("--check-rubric", "--parcial"), values=("--out",))
    argv = sys.argv[1:]
    if "--out" in argv:
        k = argv.index("--out")
        out_arg, argv = argv[k + 1], argv[:k] + argv[k + 2:]
    else:
        out_arg = None
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 2:
        print("give the task folder and the rubric, then the options: finish_grading.py . rubrica.json [--out <folder>]")
        sys.exit(2)
    ps, rubric = Path(args[0]), load_rubric(args[1])
    if "--check-rubric" in argv:
        errs, warns = rubric.problems()
        for e in errs:
            print("error: " + e)
        for w in warns:
            print("warn:  " + w)
        print("rubric: %s (%d checks, %s points, language %s)" % ("ERRORS" if errs else "OK", len(rubric.checks),
                                                                rubric.num(rubric.max_grade), rubric.lang))
        if errs:
            sys.exit(1)
        return
    out = Path(out_arg) if out_arg else ps / "correccion"
    src = ps / "anonimizadas"
    groups = tablas.read_groups(str(ps))
    codes = sorted((p.stem for p in src.glob("G*.pdf")), key=tablas.code_order)
    if rubric.seminars:
        lost = tablas.without_group(groups, codes, rubric.seminars)
        if lost:
            print("NOT GRADED: %d copies have no group, so the rubric's seminarios leave them out: %s. Give each "
                  "its group in anonimizadas/grupos.csv (fuente \"a mano: <who and why>\")" % (len(lost), " ".join(lost)))
        codes = [c for c in codes if groups.get(c, "").startswith(rubric.seminars)]
    if "--parcial" in argv:
        codes = [c for c in codes if (out / ("%s.json" % c)).exists()]
    dup = tablas.shared_groups(groups, codes)
    if dup:
        print("STOPPED, nothing written: %s. Their commented PDFs and grades would overwrite each other. Decide "
              "in anonimizadas/grupos.csv which group each copy is (or merge the two submissions), then run "
              "this again." % tablas.shared_message(dup))
        sys.exit(1)

    halves = {}
    if (out / "mitad.csv").exists():
        halves = {r["grupo"].strip(): (r.get("mensaje") or "").strip()
                  for r in tablas.read_rows(str(out / "mitad.csv"), ("grupo",), "mitad.csv") if (r.get("grupo") or "").strip()}
        unknown = sorted(set(halves) - set(groups.values()))
        if unknown:
            print("mitad.csv: not a group of this problem set: %s" % ", ".join(unknown))
            sys.exit(1)
        if any(not m for m in halves.values()):
            print("mitad.csv: every row needs a mensaje (the note the students will read)")
            sys.exit(1)

    # copying and AI, as confirmed by the TA (revision_ta.py aplicar-copias): applied here, the graders'
    # files stay as they are, so a reversal only means taking the group out of the file
    def read_rows(name):
        f = out / name
        if not f.exists():
            return []
        return [r for r in tablas.read_rows(str(f), ("grupo",), name) if (r.get("grupo") or "").strip()]
    copies, notices = {}, {}
    for r in read_rows("copias.csv"):
        copies.setdefault(r["grupo"].strip(), []).append(((r.get("bloque") or "").strip(), (r.get("mensaje") or "").strip()))
    for r in read_rows("aviso_ia.csv"):
        notices[r["grupo"].strip()] = (r.get("mensaje") or "").strip()
    block_ids = {b["id"] for b in rubric.blocks}
    bad = sorted((set(copies) | set(notices)) - set(groups.values()))
    bad += ["%s: block %r" % (g, b) for g, v in copies.items() for b, _ in v if b not in block_ids]
    bad += ["%s: no mensaje" % g for g, v in copies.items() for _, m in v if not m]
    bad += ["%s: no mensaje" % g for g, m in notices.items() if not m]
    if bad:
        print("copias.csv / aviso_ia.csv: %s" % "; ".join(bad))
        sys.exit(1)

    sim_path = ps / "correccion" / "similitud.json"
    sim = json.loads(sim_path.read_text(encoding="utf-8")) if sim_path.exists() else {}
    data, bad = {}, False
    for code in codes:
        f = out / ("%s.json" % code)
        if not f.exists():
            print("%s (%s): MISSING" % (code, groups.get(code, "?")))
            bad = True
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print("%s: invalid JSON (%s)" % (code, e))
            bad = True
            continue
        with fitz.open(src / ("%s.pdf" % code)) as doc:
            try:
                errs, warns = rubric.check(code, d, len(doc))
            except (KeyError, TypeError, AttributeError) as e:
                errs, warns = ["the file does not have the shape of a grader's file (%s)" % type(e).__name__], []
        print("%s: %s%s" % (code, "OK" if not errs else "ERRORS", " (%d warnings)" % len(warns) if warns else ""))
        for e in errs:
            print("   error: " + e)
        for w in warns:
            print("   warn:  " + w)
        bad |= bool(errs)
        data[code] = d
    if bad:
        print("ERRORS: nothing written. Fix the files above (or run their graders again), then run this again.")
        sys.exit(1)
    if not data:
        print("no graded copies%s: nothing written" % (" yet (--parcial)" if "--parcial" in argv else ""))
        sys.exit(1)

    def susp(code, key):
        v = (sim.get("copias") or {}).get(code, {}).get(key)
        return v or {"confianza": 0, "donde": [], "indicios": ""}

    pairs = [p for p in sim.get("pares", []) if p["a"] in data or p["b"] in data]
    partners = collections.defaultdict(list)
    for p in pairs:
        partners[p["a"]].append(p["b"])
        partners[p["b"]].append(p["a"])
    rows, unsaved = [], []
    for code in sorted(data, key=lambda c: (group_key(groups.get(c)), tablas.code_order(c))):
        d, g = data[code], groups.get(code, "")
        name = (g.replace(" ", "_") if g else code) + "_comentado.pdf"
        half = halves.get(g)
        extra = []
        if g in copies:
            d = copy.deepcopy(d)
            for blk, msg in copies[g]:
                gone = [c for c in d["checks"] if rubric.block_of[c["id"]]["id"] == blk
                        or rubric.exercise_of[c["id"]] == blk
                        or (rubric.copy and rubric.copy.get("bloque") == blk and c["id"] in rubric.copy.get("anula_checks", []))]
                for c in gone:
                    spec = next(x for x in rubric.checks if x["id"] == c["id"])
                    c["puntos"] = 0
                    c["revisar"] = False
                    c["motivo_revisar"] = ""
                    c.pop("detalle", None)
                    if spec.get("fallos"):
                        c["fallo"] = "OTRO"
                    c["comentario"] = msg
                extra.append(rubric.text["zero"] % (next((b["nombre"] for b in rubric.blocks if b["id"] == blk), blk), msg))
        if g in notices:
            extra.append(notices[g])
        if not annotate(src / ("%s.pdf" % code), out / name, rubric, d, g, half, extra):
            unsaved.append(code)
        raw, final, flags = rubric.totals(d)
        if half is not None:
            final = final / 2
        rows.append({"codigo": code, "grupo": g, **{b["id"]: raw[b["id"]] for b in rubric.blocks},
                     "nota_final": round(final, 4), "mitad": int(half is not None),
                     "copia_confirmada": ";".join(b for b, _ in copies.get(g, [])), "aviso_ia": int(g in notices),
                     "n_revisar": flags, "posible_copia": d["posible_copia"],
                     **{"sosp_" + k: susp(code, k)["confianza"] for k in SUSPICIONS},
                     "pares_similares": ";".join(partners.get(code, []))})
    with open(out / "notas.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    n = write_summary(out / "resumen.md", rubric, data, groups, susp, pairs)
    print("wrote %d annotated PDFs, notas.csv and resumen.md (%d flags)" % (len(rows) - len(unsaved), n))
    if unsaved:
        print("NOT WRITTEN: the annotated PDF of %s (see above): close it or free some space, then run this again, "
              "or the PDFs and notas.csv will not agree" % " ".join(unsaved))
        sys.exit(1)


if __name__ == "__main__":
    espacio.guard(main)
