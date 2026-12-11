"""Numeric pre-check: does each expected number appear in a copy's typed text?

Usage, from the task folder (tareas/<name>):
  python -I ../../tools/prechequeo.py .                      every copy in anonimizadas/
  python -I ../../tools/prechequeo.py . G01 G02 ...          only these
  options: --out <folder>   default correccion/prechequeo

It reads the rubric's "numerico" entries and anonimizadas/<Gnn>.pdf. A check lists
the numbers a correct answer contains:

  "numerico": [
    {"etiqueta": "equilibrium wage",            # what the number is, for the grader
     "valor": 12.5,                              # or "valores": [12.5, 25] for alternative routes
     "tol_rel": 0.005,                           # optional, relative tolerance (default 0.5%)
     "tol_abs": 0,                               # optional, absolute tolerance (default 0)
     "cerca": "wage|salario"}                    # optional regex that must appear within 100
  ]                                              #   characters of the number (use it for small
                                                 #   or common values such as 2 or 10)

Formats are not a problem: 39.900, 39,900 and 39900 are all read as 39900 (39.9 too, when
the separator could be a decimal one), 7,31 / 7.31 / 7'31 are the same, 12,5% also reads
as 0.125, and fractions such as 3/4 read as 0.75.

Writes <out>/<Gnn>.json (found or not, page and a few words of context, per number) and
<out>/resumen.md (how many copies hold each number: if a number is in none of the
copies that have typed text, check the rubric's value first).

READ THIS BEFORE USING IT. It sees only typed text. A number that is not found is NOT
a missing answer: it may be handwritten, in a picture, or written another way. A number
that is found is a hint to confirm in its context, not a score. The grader still reads
the work; the pre-check only saves it from hunting through a long text. Only the typed
text of anonimizadas/ is read, never entregas/ or estudiantes/.
"""
import json
import re
import site
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # -I leaves tools/ off the path
sys.path.append(site.getusersitepackages())
import espacio
import fitz  # PyMuPDF
import tablas

MIN_TYPED = 300          # characters of typed text below which a copy is "probably handwritten"
CONTEXT = 70             # characters of context on each side of a match
MAX_HITS = 3
SPACES = "   "
TOKEN = re.compile(r"(?<![\w.,])[-−–]?\d{1,3}(?:[ %s]\d{3})+(?:[.,]\d+)?(?![\w])|(?<![\w.,])[-−–]?\d+(?:[.,'’´]\d+)*" % SPACES)
FRACTION = re.compile(r"(?<![\d.,])(\d+)\s*/\s*(\d+)(?![\d.,/])")


def candidates(tok):
    """Every number a token can be read as: 39.900 is 39.9 or 39900, 7'31 is 7.31."""
    neg = tok[0] in "-−–"
    t = tok.lstrip("-−–")
    parts = None
    if re.search(r"[ %s]" % SPACES, t):                # 39 900: joined, and also each part on its own
        parts = re.split(r"[ %s]+" % SPACES, t)
        t = "".join(parts)
    t = t.replace("’", ".").replace("'", ".").replace("´", ".")
    out = set()
    seps = [ch for ch in t if ch in ".,"]
    if not seps:
        out.add(float(t))
    elif "." in seps and "," in seps:                  # the last one is the decimal mark
        k = max(t.rfind("."), t.rfind(","))
        out.add(float(re.sub(r"[.,]", "", t[:k]) + "." + t[k + 1:]))
    elif len(seps) > 1:                                # 1.234.567: thousands marks
        out.add(float(re.sub(r"[.,]", "", t)))
    else:
        left, right = re.split(r"[.,]", t)
        out.add(float(left + "." + right))
        if len(right) == 3 and 1 <= len(left) <= 3 and left != "0":
            out.add(float(left + right))               # could be a thousands mark
    if parts:
        for x in parts:
            out |= candidates(x)
    return {-v if neg else v for v in out}


def numbers(text):
    """(values it can be read as, start, end) for each number in the text."""
    out = []
    for m in FRACTION.finditer(text):
        if int(m.group(2)):
            out.append(({int(m.group(1)) / int(m.group(2))}, m.start(), m.end()))
    taken = [(a, b) for _, a, b in out]
    for m in TOKEN.finditer(text):
        if any(a <= m.start() < b for a, b in taken):
            continue
        try:
            vals = candidates(m.group(0))
        except ValueError:
            continue
        if re.match(r"\s*(%|por\s*ciento|percent)", text[m.end():m.end() + 12], re.IGNORECASE):
            vals |= {v / 100 for v in vals}
        out.append((vals, m.start(), m.end()))
    return out


def close(x, want, tol_rel, tol_abs):
    return abs(x - want) <= max(tol_abs, tol_rel * abs(want))


def check_item(item, pages, found_numbers):
    wants = item["valores"] if isinstance(item.get("valores"), list) else [item["valor"]]
    tol_rel, tol_abs = item.get("tol_rel", 0.005), item.get("tol_abs", 0)
    near = re.compile(item["cerca"], re.IGNORECASE) if item.get("cerca") else None
    weak = near is None and any(float(w).is_integer() and abs(w) < 10 for w in wants)
    hits = []
    for p, text in pages.items():
        for vals, a, b in found_numbers[p]:
            if not any(close(v, w, 0 if weak else tol_rel, 0 if weak else tol_abs) for v in vals for w in wants):
                continue
            # positions refer to the unflattened text: take context from it, then flatten
            ctx = re.sub(r"\s+", " ", text[max(0, a - CONTEXT):b + CONTEXT]).strip()
            if near and not near.search(re.sub(r"\s+", " ", text[max(0, a - 100):b + 100])):
                continue
            hits.append({"pagina": p, "contexto": ctx})
    return {"etiqueta": item["etiqueta"], "esperado": wants, "encontrado": bool(hits), "debil": weak and bool(hits),
            "hallazgos": hits[:MAX_HITS], "apariciones": len(hits)}


def main():
    args = [a for a in sys.argv[1:]]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if args else 2)
    espacio.check_options(args, values=("--out",))
    P = args.pop(0)
    out = Path(args[args.index("--out") + 1]) if "--out" in args else Path(P) / "correccion" / "prechequeo"
    if "--out" in args:
        del args[args.index("--out"):args.index("--out") + 2]
    rubric = json.loads((Path(P) / "rubrica.json").read_text(encoding="utf-8"))
    checks = [c for b in rubric["bloques"] for c in b["checks"] if c.get("numerico")]
    if not checks:
        sys.exit("The rubric has no \"numerico\" entries: nothing to pre-check.")
    src = Path(P) / "anonimizadas"
    groups = tablas.read_groups(P)
    seminars = tuple(rubric.get("seminarios") or ())
    codes = [a.upper() for a in args] or sorted((p.stem for p in src.glob("G*.pdf")), key=tablas.code_order)
    if seminars and not args:
        lost = tablas.without_group(groups, codes, seminars)
        if lost:
            print("left out, no group (the rubric's seminarios need one): %s" % " ".join(lost))
        codes = [c for c in codes if groups.get(c, "").startswith(seminars)]
    out.mkdir(parents=True, exist_ok=True)
    tally = {c["id"]: [0] * len(c["numerico"]) for c in checks}      # copies where each number was found
    given = {}          # numbers that are already in the statement: finding them proves nothing
    if (Path(P) / "enunciado.pdf").exists():
        with fitz.open(Path(P) / "enunciado.pdf") as doc:
            stat = {i + 1: doc[i].get_text() for i in range(len(doc))}
        stat_numbers = {p: numbers(t) for p, t in stat.items()}
        for c in checks:
            for i, item in enumerate(c["numerico"]):
                given[(c["id"], i)] = check_item(item, stat, stat_numbers)["encontrado"]
    typed = 0
    for code in codes:
        with fitz.open(src / f"{code}.pdf") as doc:
            pages = {i + 1: doc[i].get_text() for i in range(len(doc))}
        found_numbers = {p: numbers(t) for p, t in pages.items()}
        chars = sum(len(t.strip()) for t in pages.values())
        result = {"codigo": code, "caracteres_texto": chars, "texto_a_maquina": chars >= MIN_TYPED, "checks": {}}
        if chars < MIN_TYPED:
            result["aviso"] = ("Almost no typed text: the answers are probably handwritten or in pictures. "
                               "The pre-check says nothing about this copy.")
        else:
            typed += 1
        for c in checks:
            res = [check_item(item, pages, found_numbers) for item in c["numerico"]]
            result["checks"][c["id"]] = res
            if chars >= MIN_TYPED:
                for i, r in enumerate(res):
                    tally[c["id"]][i] += r["encontrado"]
        (out / f"{code}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{code}: {chars} characters of typed text")
    lines = ["# Numeric pre-check", "",
             f"{len(codes)} copies, {typed} with typed text (at least {MIN_TYPED} characters). "
             "Only typed text is read: a number not found may be handwritten or in a picture.", "",
             "| Check | Number | Found in | Weak | In the statement |", "|---|---|---|---|---|"]
    for c in checks:
        for i, item in enumerate(c["numerico"]):
            want = item["valores"] if isinstance(item.get("valores"), list) else [item["valor"]]
            weak = "x" if not item.get("cerca") and any(float(w).is_integer() and abs(w) < 10 for w in want) else ""
            lines.append(f"| {c['id']} | {item['etiqueta']} ({', '.join(str(w) for w in want)}) | "
                         f"{tally[c['id']][i]} of {typed} | {weak} | {'yes' if given.get((c['id'], i)) else ''} |")
    lines += ["", "A number found in none (or in very few) of the typed copies: check the rubric's value or its "
              "formats before trusting the pre-check. \"Weak\": a small whole number with no \"cerca\" context, "
              "matched exactly; it will often hit by chance. \"In the statement\": the number is given in "
              "enunciado.pdf, so finding it in a copy proves nothing; use a derived number instead."]
    (out / "resumen.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {len(codes)} files and resumen.md in {out}")


if __name__ == "__main__":
    espacio.guard(main)
