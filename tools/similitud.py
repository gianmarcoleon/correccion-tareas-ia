"""Signals of copying and of AI use, measured by a script instead of by the graders.

Usage, from the task folder (tareas/<name>):
  python -I ../../tools/similitud.py .
  python -I ../../tools/similitud.py . --con "../<other task>" [--con ...]
  options: --out <folder>    default correccion
           --con <task folder> optional, only when the user asks: also compare against the
                             copies of another task folder of THIS same assignment, next
                             to this one in tareas/ (e.g. other seminars graded apart;
                             any number of times): students share work across groups. A folder that is not a sibling of this one,
                             or has no anonimizadas/, or whose enunciado.pdf is another problem set's, is refused. Nothing else outside
                             this folder is ever read.

It reads the typed text of anonimizadas/*.pdf (never entregas/ or estudiantes/), the
problem statement (enunciado.pdf, if there; the rubric's "excluir_similitud" can list more
PDFs whose wording students copy into their answers, such as the textbook's exercise), the solution (solucion.pdf) and the past
solutions listed in the rubric's "referencias_copia". It writes, in <out>:
  similitud.json   per copy: the two suspicion scores (0-3) with where and why, and the
                   pairs of copies that share long stretches of text. finish_grading.py
                   reads it and puts the scores in notas.csv and resumen.md.
  similitud.csv    one row per copy, for sorting.
  similitud.md     what was found, strongest first, with the thresholds used.

What is measured
  solucionario  share of the copy's word sequences (6 words, prose only) that also appear
                in the solution or a past solution, and the longest stretch copied word
                for word. Sequences from the statement, or used by many copies, do not count.
  ia            raw chatbot formatting pasted into the typed text (**bold** markdown,
                ### headings, \\frac or $$ LaTeX source, emoji ticks), stock phrases ("Como
                modelo de lenguaje", "Aquí tienes", "Es importante destacar") and the like.
  pares         two copies sharing word sequences that no other copy, the statement or the
                solution has.

What it cannot see: handwriting and pictures (a copy with little typed text scores 0 with
a note, which means "not measured"), and AI text that was retyped or paraphrased. A score
is a signal for the TA to look at, never a verdict. The thresholds below are a first
calibration: look at similitud.md for the pilot copies and adjust them if they are loud
or silent.
"""
import collections
import csv
import json
import re
import site
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # -I leaves tools/ off the path
sys.path.append(site.getusersitepackages())
import espacio
import fitz  # PyMuPDF
import tablas

N = 6                    # words per sequence
PROSE = 4                # a sequence counts only with at least this many words of 3+ letters
MIN_WORDS = 150          # typed words below which a copy is "not measured"
MIN_SEQUENCES = 40       # distinct sequences below which it is "not measured"
COMMON = (4, 0.20)       # a sequence in more than max(4, 20%) of the copies is boilerplate
# solutions manual: (share of the copy's sequences, longest stretch in words) for scores 1, 2, 3
SOL = [(0.06, 18), (0.15, 35), (0.30, 60)]
# AI: points for scores 1, 2, 3
AI = [3, 6, 12]
# pairs: report when they share this many sequences, or a stretch of this many words
PAIR_SHARED, PAIR_RUN, PAIR_TOP = 25, 40, 60
STRONG = [  # (label, regex, flags)
    ("bold markdown (**…**)", r"(?<![\w*])\*\*(?=\S)[^*\n]{1,80}?(?<=\S)\*\*(?![\w*])", 0),
    ("markdown heading (###)", r"^[ \t]*#{1,4}[ \t]+\w", re.MULTILINE),
    ("LaTeX source", r"\\(?:frac|text|cdot|times|sum|int|left|right|begin|end|quad|alpha|beta|partial)\b|\\\(|\\\[|\$\$", 0),
    ("emoji tick", "[✅❌✔📌🔹➡⭐]", 0),
    ("chatbot phrase", r"como (?:un )?modelo de lenguaje|as an ai\b|¡claro!|\bclaro,? aqu[ií]|aqu[ií] (?:tienes|est[aá])|"
                       r"\bhere(?:'s| is) (?:a|the|your)\b|espero que (?:esto )?(?:te )?(?:sirva|ayude)|i hope this helps|"
                       r"no dudes en|let me know if|\bcertainly!", re.IGNORECASE),
]
WEAK = [
    ("stock phrase", r"es (?:importante|fundamental|crucial) (?:destacar|se[ñn]alar|recordar|notar|tener en cuenta)|"
                     r"cabe (?:destacar|se[ñn]alar|mencionar)|it is (?:important|worth|crucial) (?:to )?(?:note|noting|mention)|"
                     r"let'?s (?:break|dive|analy[sz]e)\b|\bdelve\b", re.IGNORECASE),
    ("summary opener", r"\ben resumen,|\ben conclusi[oó]n,|\bin summary,|\bin conclusion,|por lo tanto,? podemos (?:concluir|afirmar)",
     re.IGNORECASE),
    ("step label", r"\b(?:paso|step) \d+:", re.IGNORECASE),
    ("equation debris", r"\(\([A-Za-z]{1,3}\)\)|\([A-Za-z]=[A-Za-z]_\d", 0),
    ("addresses the user", r"\bte (?:pas[eé]|he pasado|adjunto)\b|\btienes la (?:figura|imagen)\b", re.IGNORECASE),
]


def tokens(text):
    t = unicodedata.normalize("NFKD", text.lower())
    return re.findall(r"[a-z0-9]+", "".join(ch for ch in t if not unicodedata.combining(ch)))


def sequences(toks):
    """One entry per position: a hash for a prose sequence, None otherwise (so runs break)."""
    out = []
    for i in range(len(toks) - N + 1):
        w = toks[i:i + N]
        out.append(hash(" ".join(w)) if sum(x.isalpha() and len(x) >= 3 for x in w) >= PROSE else None)
    return out


def read(pdf):
    with fitz.open(pdf) as doc:
        return {i + 1: doc[i].get_text() for i in range(len(doc))}


def load_copy(pdf):
    pages = read(pdf)
    toks = {p: tokens(t) for p, t in pages.items()}
    seqs = {p: sequences(t) for p, t in toks.items()}
    return {"pages": pages, "toks": toks, "seqs": seqs, "words": sum(len(t) for t in toks.values()),
            "set": {h for s in seqs.values() for h in s if h is not None}}


def longest(seq, known):
    """Longest stretch of consecutive sequences in `known`, in words."""
    best = cur = 0
    for h in seq:
        cur = cur + 1 if h is not None and h in known else 0
        best = max(best, cur)
    return best + N - 1 if best else 0


def best_run(c, known):
    """(words, page, first words) of the longest stretch of the copy found in `known`."""
    best = (0, 0, "")
    for p, seq in c["seqs"].items():
        cur = 0
        for i, h in enumerate(seq):
            cur = cur + 1 if h is not None and h in known else 0
            if cur > best[0]:
                best = (cur, p, " ".join(c["toks"][p][i - cur + 1:i + N]))
    return (best[0] + N - 1 if best[0] else 0), best[1], " ".join(best[2].split()[:10])


def score(cont, run):
    return sum(cont >= c or run >= r for c, r in SOL)


def ai_markers(pages):
    """(points, description, pages) of chatbot traces in the typed text."""
    pts, found, where = 0, [], set()
    for rows, w in ((STRONG, 3), (WEAK, 1)):
        for label, rx, fl in rows:
            n, pp = 0, []
            for p, t in pages.items():
                k = len(re.findall(rx, t, fl))
                if k:
                    n += k
                    pp.append(p)
            if n:
                pts += min(n, 3) * w
                found.append("%d× %s (p.%s)" % (n, label, ",".join(map(str, pp[:5]))))
                where.update(pp)
    return pts, found, sorted(where)


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if args else 2)
    espacio.check_options(args, values=("--out", "--con"))
    P = Path(args.pop(0))
    out = P / "correccion"
    extra = []
    while args:
        a = args.pop(0)
        if a == "--out":
            out = Path(args.pop(0))
        elif a == "--con":
            extra.append(Path(args.pop(0)))
        else:
            sys.exit("unknown option: %s (see --help)" % a)
    here = P.resolve()
    for folder in extra:
        there = folder.resolve()
        if there == here or there.parent != here.parent:
            sys.exit("--con %s: give another task folder of this same assignment, next to "
                     "this one in tareas/ (\"../<other task>\"). Folders of other assignments are not compared."
                     % folder)
        if not (there / "anonimizadas").is_dir():
            sys.exit("--con %s: it has no anonimizadas/ yet (its copies are not coded)." % folder)
        # same problem set: the two statements must say the same thing
        mine_e, theirs_e = P / "enunciado.pdf", there / "enunciado.pdf"
        if not (mine_e.exists() and theirs_e.exists()):
            sys.exit("--con %s: both folders need enunciado.pdf, to check it is the same problem set." % folder)
        words = lambda f: {w for t in load_copy(f)["toks"].values() for w in t if w.isalpha() and len(w) >= 4}
        a, b = words(mine_e), words(theirs_e)
        if not a or not b or len(a & b) / min(len(a), len(b)) < 0.8:
            sys.exit("--con %s: its enunciado.pdf is not this problem set's. Folders of other problem "
                     "sets are not compared." % folder)
    out.mkdir(parents=True, exist_ok=True)
    rubric = json.loads((P / "rubrica.json").read_text(encoding="utf-8")) if (P / "rubrica.json").exists() else {}
    src = P / "anonimizadas"
    groups = tablas.read_groups(str(P))
    seminars = tuple(rubric.get("seminarios") or ())
    mine = sorted((p.stem for p in src.glob("G*.pdf")), key=tablas.code_order)
    if seminars:
        lost = tablas.without_group(groups, mine, seminars)
        if lost:
            print("left out, no group (the rubric's seminarios need one): %s" % " ".join(lost))
        mine = [c for c in mine if groups.get(c, "").startswith(seminars)]
    corpus = {c: load_copy(src / f"{c}.pdf") for c in mine}
    for folder in extra:
        for pdf in sorted((folder / "anonimizadas").glob("G*.pdf")):
            corpus[f"{folder.name}:{pdf.stem}"] = load_copy(pdf)
    # reference texts: statement, solution, past solutions
    skip = set()
    # the statement, and any other text students tend to copy into their answers (the
    # textbook's exercise wording, say): the rubric's "excluir_similitud" lists more PDFs
    for name in ["enunciado.pdf"] + list(rubric.get("excluir_similitud") or []):
        if (P / name).exists():
            skip |= load_copy(P / name)["set"]
    refs = {}
    for name in ["solucion.pdf"] + list(rubric.get("referencias_copia") or []):
        if (P / name).exists():
            refs[Path(name).stem] = load_copy(P / name)["set"] - skip
    if not refs:
        print("warning: no solucion.pdf, so the solutions-manual score will be 0")
    df = collections.Counter(h for c in corpus.values() for h in c["set"])
    common = {h for h, n in df.items() if n > max(COMMON[0], COMMON[1] * len(corpus))} | skip
    ref_all = set().union(*refs.values()) if refs else set()

    result = {}
    for code in mine:
        c = corpus[code]
        own = c["set"] - common
        entry = {"n_palabras": c["words"]}
        if c["words"] < MIN_WORDS or len(own) < MIN_SEQUENCES:
            note = "Not measured: only %d typed words (handwritten or in pictures)." % c["words"]
            entry.update(solucionario={"confianza": 0, "donde": [], "indicios": note},
                         ia={"confianza": 0, "donde": [], "indicios": note}, contenido=0, racha=0)
        else:
            hits = own & ref_all
            cont = len(hits) / len(own)
            runs = {p: longest([h if h in own else None for h in s], ref_all) for p, s in c["seqs"].items()}
            run = max(runs.values(), default=0)
            where = ["p.%d" % p for p, r in sorted(runs.items()) if r >= 12][:6]
            which = max(refs, key=lambda k: len(own & refs[k])) if refs else ""
            ind = ("%d%% of its word sequences also appear in %s (%d of %d); longest stretch copied word for word: %d words."
                   % (round(100 * cont), which, len(hits), len(own), run)) if score(cont, run) else ""
            pts, found, ai_where = ai_markers(c["pages"])
            ai = 3 if pts >= AI[2] else 2 if pts >= AI[1] else 1 if pts >= AI[0] else 0
            entry.update(solucionario={"confianza": score(cont, run), "donde": where, "indicios": ind},
                         ia={"confianza": ai, "donde": ["p.%d" % p for p in ai_where][:6],
                             "indicios": ("Chatbot traces in the typed text: " + "; ".join(found) + ".") if ai else ""},
                         contenido=round(cont, 3), racha=run, marcas_ia=pts)
        result[code] = entry

    # pairs of copies: sequences held by 2 to COMMON[0] copies, none of them common or in the solution
    index = collections.defaultdict(list)
    for label, c in corpus.items():
        for h in c["set"] - common - ref_all:
            index[h].append(label)
    shared = collections.Counter()
    for h, who in index.items():
        if 2 <= len(who) <= COMMON[0]:
            for i in range(len(who)):
                for j in range(i + 1, len(who)):
                    if who[i] in result or who[j] in result:
                        shared[tuple(sorted((who[i], who[j])))] += 1
    pairs = []
    for (a, b), n in shared.most_common():
        if n < PAIR_SHARED // 2:
            break
        known = corpus[b]["set"] - common - ref_all
        run, page, start = best_run(corpus[a], known)
        if n >= PAIR_SHARED or run >= PAIR_RUN:
            pairs.append({"a": a, "b": b, "comparten": n, "racha": run, "pagina_a": page, "inicio": start})
    pairs = sorted(pairs, key=lambda p: (-p["comparten"], -p["racha"]))[:PAIR_TOP]

    doc = {"parametros": {"palabras_por_secuencia": N, "umbrales_solucionario": SOL, "umbrales_ia": AI,
                          "pares_min": [PAIR_SHARED, PAIR_RUN], "copias_comparadas": len(corpus)},
           "copias": result, "pares": pairs}
    (out / "similitud.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    partners = collections.defaultdict(list)
    for p in pairs:
        partners[p["a"]].append(p["b"])
        partners[p["b"]].append(p["a"])
    with open(out / "similitud.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["codigo", "grupo", "n_palabras", "contenido_en_solucion", "racha_solucion", "sosp_solucionario",
                    "marcas_ia", "sosp_ia", "pares"])
        for code in mine:
            e = result[code]
            w.writerow([code, groups.get(code, ""), e["n_palabras"], e["contenido"], e["racha"],
                        e["solucionario"]["confianza"], e.get("marcas_ia", 0), e["ia"]["confianza"],
                        ";".join(partners.get(code, []))])
    lab = lambda x: "%s (%s)" % (x, groups[x]) if x in groups else x
    md = ["# Copy and AI signals (script)", "",
          "%d copies read, %d compared in all. Typed text only; a score of 0 with \"not measured\" says nothing. "
          "Signals for the TA, never a verdict." % (len(mine), len(corpus)), ""]
    for key, title in (("solucionario", "Follows the solution"), ("ia", "Chatbot traces")):
        got = sorted((result[c][key]["confianza"], c) for c in mine if result[c][key]["confianza"])[::-1]
        md += ["## %s (%d)" % (title, len(got)), ""] + (["- **%s** %d: %s" % (lab(c), s, result[c][key]["indicios"]) for s, c in got]
                                                      or ["None."]) + [""]
    md += ["## Pairs of copies (%d)" % len(pairs), ""] + (["- **%s** and **%s**: %d shared sequences, longest %d words (%s p.%d: \"%s…\")"
                                                          % (lab(p["a"]), lab(p["b"]), p["comparten"], p["racha"], p["a"],
                                                             p["pagina_a"], p["inicio"]) for p in pairs]
                                                          or ["None."]) + [""]
    nm = sum(1 for c in mine if result[c]["n_palabras"] < MIN_WORDS)
    md += ["## Not measured", "", "%d copies have under %d typed words." % (nm, MIN_WORDS), ""]
    (out / "similitud.md").write_text("\n".join(md), encoding="utf-8")
    cnt = collections.Counter((result[c]["solucionario"]["confianza"], result[c]["ia"]["confianza"]) for c in mine)
    print("%d copies: solucionario>=1 %d, ia>=1 %d, pairs %d, not measured %d" % (
        len(mine), sum(v for (s, _), v in cnt.items() if s), sum(v for (_, a), v in cnt.items() if a), len(pairs), nm))


if __name__ == "__main__":
    espacio.guard(main)
