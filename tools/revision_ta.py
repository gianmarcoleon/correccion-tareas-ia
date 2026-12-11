"""
The TAs' review of the graded copies, as a table: export what needs a look, collect the decisions,
apply them, and see who still owes what.

    python -I ../../tools/revision_ta.py exportar . [--ta Ana | --seminario S301 | --grupos "S301 G7,S301 G9"]
                                              [--todo] [--salida correccion/revision/ana.csv]
    python -I ../../tools/revision_ta.py aplicar  . <table.csv> [--ta Ana] [--decisiones correccion/decisiones.md]
                                              [--aceptar-vacios] [--dry-run]
    python -I ../../tools/revision_ta.py casos    . [--ta Ana | --seminario S301 | --grupos …] [--dir correccion/pasada1]
    python -I ../../tools/revision_ta.py aplicar-casos . correccion/revision/casos.csv [--ta Ana] [--dry-run]
    python -I ../../tools/revision_ta.py copias   . [--ta Ana]
    python -I ../../tools/revision_ta.py aplicar-copias . correccion/revision/copias.csv [--ta Ana] [--dry-run]
    python -I ../../tools/revision_ta.py estado   . [--tas correccion/tas.csv]

exportar   (--regla "4c [GRAFICO]": the decisions taken under that case's rule, after it was replaced)
           writes one CSV (it opens in Excel or Google Sheets) with a row per flagged check of the
           chosen groups (--todo: every check). Columns: grupo, codigo, check, max, valores, ahora
           (the grader's score), fallo_ahora, comentario_ahora, motivo (why it is flagged), pagina,
           evidencia, and three columns for the TA to fill in:
             decision    a score ("0,25"), "full", "half" or "none" of the check's points, or "ok"
                         to keep the grader's score. "dejar" leaves the row for later.
             fallo       optional: a failure code of the check's bank, OK or OTRO. A code fixes
                         the score and builds the comment from the bank's text.
             comentario  the comment: needed with OTRO and with a check that has no bank when the
                         score changes; with a bank code it is added to the text as a detail.
           --ta Ana takes the seminars listed for her in correccion/tas.csv (columns ta, seminarios,
           the seminars separated by ";"). Groups can be written S301 G7, 301G7 or by code (G07).

aplicar    applies the filled-in rows to correccion/Gnn.json: score, failure code and comment,
           flag cleared. A row with a blank decision is not applied and is counted as pending
           (with --aceptar-vacios a blank decision means "ok"). It checks every value against the
           rubric and the failure-code bank, and writes nothing if any row has a problem. It also
           - keeps a copy of every changed JSON in correccion/backup_revision/<date>/,
           - sets the score as a ruling for that copy in lectura2/<code>/tarea.json and rutas.csv,
             when the second pass has been prepared,
           - appends the calls to the table of calls in the rulings file, so a rerun keeps them
             (--decisiones if there is more than one rulings file). An "ok" that keeps the score of
             a check that was not flagged is not a call: it is left out of that table and of
             lectura2 (the log still has it),
           - adds every change to correccion/revision_ta_log.csv,
           - prints every score it changes (code, group, check, old -> new), and a warning when 95%
             or more of the rows kept the grader's proposal: then look at a few copies yourself.
           Then run finish_grading.py, which checks the whole file again.

casos      groups the open flags into cases: one row per check and kind of doubt (tipo_duda, which
           the graders give with each flag: GRAFICO, LECTURA, JUSTIFICACION, INCOMPLETO, ILEGIBLE,
           CRITERIO, OTRO; guessed from the reason when it is missing), largest first, with how
           many copies, the scores the graders proposed and three of their reasons. Within a check
           and kind, copies are split by what the grader proposed (its failure code, or its
           score), so one decision fits the whole case; --sin-propuesta keeps them together. Writes
           correccion/revision/casos.csv and casos_copias.csv (which copies are in each case).
           Same selection options as exportar; --dir correccion/pasada1 for the first pass.
             decision  as in exportar, for every copy of the case ("ok" keeps each grader's own
                       score), or "copia" to decide the case copy by copy (they go to
                       correccion/revision/por_copia.csv). Blank: pending.
             fallo, comentario  as in exportar, the same for every copy of the case.
             regla     the general rule, as a grader should apply it next time ("a graph without
                       the isoprofit curve but with E marked right earns 0,5"). Needed with every
                       decision except ok and copia. It goes into the TA's rulings file
                       (decisiones.md, or the one --decisiones names when each TA keeps their own),
                       so the graders apply it without flagging from then on.

aplicar-casos  applies casos.csv: each decided case becomes per-copy rows applied as aplicar does
           (same checks, backup, log, table of calls), and the rules are written. Nothing is
           written if any case has a problem. If the TA's file already has a rule for the same
           check and kind, it is shown, so the TA stays consistent with their own earlier rule.

copias     the session's proposals on copying and AI, from correccion/propuestas_copia.csv (the session
           writes it from similitud.py and the copies: grupo, tipo, bloque, evidencia; tipo is COPIA,
           COPIA_IA or AVISO_IA), as a table for the TA, with the suspicion scores and the similar pairs.
           The standard AI message comes from politicas.md, and so does what each kind costs: the
           items "Partial copying in one exercise (`COPIA`), what it costs …", "Obvious copy-paste
           from AI (`COPIA_IA`) …" and "AI suspicion … (`AVISO_IA`) …", answered after the "):" with
           that exercise, the whole submission, half the grade or a note only (in English, Spanish
           or Catalan). que_supone says it. A kind that is proposed and whose item is blank or not
           one of these stops the command, saying what to write. The TA writes ok or no in confirmar.
aplicar-copias  applies each confirmed row as politicas.md says, and prints what it costs (the block's
           points before -> 0):
             that exercise         correccion/copias.csv, one row: that block and the completeness
                                   checks that point to it score 0, with the message;
             the whole submission  correccion/copias.csv, one row per block of the rubric;
             half the grade        correccion/mitad.csv, the group keeps half of its grade;
             a note only           correccion/aviso_ia.csv, a note on page 1, no points lost.
           finish_grading.py applies those files. "no" takes a group out of them (from mitad.csv only
           the rows this command wrote). Every confirmation is recorded in
           correccion/copias_confirmadas.csv (grupo, codigo, tipo, bloque, coste, mensaje), which
           comprobar_final.py checks against the grades. The graders' files are not changed, so a
           reversal costs nothing. A warning when 95% or more of the rows confirm the proposal.

estado     what is still open: flags per TA (or per seminar) and group, and the suspicions of 2
           or 3 in notas.csv.

Tables may come back from Excel saved with ";" or "," and as UTF-8 or cp1252. An unknown option is
refused. With CORRECCION_DEBUG=1 an unexpected error shows its full traceback (on this computer only).
Never reads entregas/ or estudiantes/. Prints only codes, groups, checks and counts.
"""
import csv
import datetime
import io
import json
import os
import re
import shutil
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
import espacio
import tablas

sys.stdout.reconfigure(encoding="utf-8")

WORDS = {"full": 1.0, "completo": 1.0, "entero": 1.0, "todo": 1.0, "half": 0.5, "media": 0.5, "mitad": 0.5,
         "none": 0.0, "cero": 0.0, "nada": 0.0}
OK_WORDS = ("ok", "acepto", "aceptar", "si", "sí", "yes")
SKIP_WORDS = ("dejar", "later", "luego", "pendiente")
GROUP = re.compile(r"\bS?\s*(\d{3})\s*[-_. ]?\s*G?\s*(\d{1,2})\b", re.IGNORECASE)


def fmt(x):
    return ("%g" % x).replace(".", ",")


def read_csv(path):
    """Rows of a table a person may have saved again in Excel (";" or ",", UTF-8 or cp1252)."""
    return tablas.read_rows(path)


def load(ps):
    rub = json.load(open(os.path.join(ps, "rubrica.json"), encoding="utf-8"))
    specs = {c["id"]: c for b in rub["bloques"] for c in b["checks"]}
    if not os.path.exists(os.path.join(ps, "anonimizadas", "grupos.csv")):
        sys.exit("anonimizadas/grupos.csv is missing: the copies have no groups yet (step 2)")
    return rub, specs, tablas.read_groups(ps)


def to_code(text, groups):
    """A code (G07) or a group label in any usual spelling to the copy's code, or None."""
    t = (text or "").strip()
    if t in groups:
        return t
    m = GROUP.search(t)
    if m:
        lab = "S%s G%d" % (m.group(1), int(m.group(2)))
        hits = [c for c, g in groups.items() if g == lab]
        if len(hits) == 1:
            return hits[0]
    return None


def number(token):
    try:
        return float(token.strip().replace(",", "."))
    except ValueError:
        return None


def value_in(x, valores):
    return next((v for v in valores if abs(v - x) < 1e-9), None)


JDIR = None        # where the graded JSON files are (--dir); default correccion/


def jdir(ps):
    if not JDIR:
        # during the first pass the graded files are in correccion/pasada1, not in correccion/
        d = out_dir(ps)
        p1 = os.path.join(d, "pasada1")
        has = lambda f: os.path.isdir(f) and any(re.fullmatch(r"G\d+\.json", x) for x in os.listdir(f))
        return p1 if (not has(d) and has(p1)) else d
    return JDIR if os.path.isabs(JDIR) else os.path.join(ps, JDIR)


def out_dir(ps):
    return os.path.join(ps, "correccion")


def tas_table(ps, path=None):
    p = path or os.path.join(out_dir(ps), "tas.csv")
    if not os.path.exists(p):
        return {}
    res = {}
    for r in read_csv(p):
        res[(r.get("ta") or "").strip()] = [s.strip() for s in re.split(r"[;|]", r.get("seminarios") or "") if s.strip()]
    return res


def ta_seminars(ps, ta):
    """The seminars correccion/tas.csv lists for this TA; stops with a clear message otherwise."""
    if not os.path.exists(os.path.join(out_dir(ps), "tas.csv")):
        sys.exit("--ta %s: there is no correccion/tas.csv, so this task is graded by one person: run the "
                 "same command without --ta (it then takes every group)" % ta)
    table = tas_table(ps)
    seminars = table.get(ta) or next((v for k, v in table.items() if k.lower() == (ta or "").lower()), None)
    if not seminars:
        sys.exit("--ta %s: no seminars for that name in correccion/tas.csv (columns ta, seminarios; names "
                 "there: %s)" % (ta, ", ".join(sorted(table)) or "none"))
    return seminars


# ------------------------------------------------------------------ exportar
def exportar(ps, args):
    rub, specs, groups = load(ps)
    opt = lambda k: args[args.index(k) + 1] if k in args else None
    if opt("--regla"):
        # the decisions taken under one case's rule (it was replaced): look at them again
        logp = os.path.join(out_dir(ps), "revision_ta_log.csv")
        log = read_csv(logp) if os.path.exists(logp) else []
        pairs = sorted({(x["codigo"], x["check"]) for x in log if (x.get("regla") or "") == opt("--regla")})
        if not pairs:
            sys.exit("no decision in correccion/revision_ta_log.csv was taken under %s" % opt("--regla"))
        name = re.sub(r"\W+", "_", opt("--regla")).strip("_").lower()
        export_rows(ps, specs, groups, pairs, opt("--salida") or os.path.join(out_dir(ps), "revision", "regla_%s.csv" % name))
        return
    chosen = None
    if opt("--grupos"):
        chosen = set()
        for part in re.split(r"[;,]\s*(?=S?\s*\d{3}|G\d)", opt("--grupos")):
            c = to_code(part, groups)
            if not c:
                sys.exit("group not found: %s" % part.strip())
            chosen.add(c)
    seminars = None
    if opt("--ta"):
        seminars = ta_seminars(ps, opt("--ta"))
    if opt("--seminario"):
        seminars = [opt("--seminario")]
    rows, ngroups = [], set()
    for code in sorted(groups):
        g = groups[code]
        f = os.path.join(jdir(ps), code + ".json")
        if not os.path.exists(f):
            continue
        if chosen is not None and code not in chosen:
            continue
        if seminars and not any(g.startswith(s) for s in seminars):
            continue
        d = json.load(open(f, encoding="utf-8"))
        for c in d["checks"]:
            if not (c.get("revisar") or "--todo" in args):
                continue
            spec = specs.get(c["id"], {})
            ngroups.add(code)
            rows.append({"grupo": g, "codigo": code, "check": c["id"], "max": fmt(spec.get("max", 0)),
                         "valores": " / ".join(fmt(v) for v in spec.get("valores", [])),
                         "ahora": fmt(c["puntos"]), "fallo_ahora": c.get("fallo", ""),
                         "comentario_ahora": (c.get("detalle") or c.get("comentario") or "").strip(),
                         "motivo": c.get("motivo_revisar", ""), "pagina": c.get("pagina") or "",
                         "evidencia": str(c.get("evidencia", ""))[:300],
                         "decision": "", "fallo": "", "comentario": ""})
    name = opt("--ta") or opt("--seminario") or ("seleccion" if chosen else "todos")
    dest = opt("--salida") or os.path.join(out_dir(ps), "revision", re.sub(r"\W+", "_", name).lower() + ".csv")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    cols = ["grupo", "codigo", "check", "max", "valores", "ahora", "fallo_ahora", "comentario_ahora", "motivo",
            "pagina", "evidencia", "decision", "fallo", "comentario"]
    with open(dest, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, delimiter=";")
        w.writeheader()
        w.writerows(rows)
    print("wrote %s: %d row(s) in %d group(s)%s" % (dest, len(rows), len(ngroups), "" if rows else " (nothing flagged)"))
    if rows:
        print("The TA fills in decision (and fallo / comentario where needed), then: "
              "python -I ../../tools/revision_ta.py aplicar . %s%s" % (os.path.relpath(dest, ps),
                                                                       " --ta \"%s\"" % opt("--ta") if opt("--ta") else ""))


# ------------------------------------------------------------------ aplicar
def plan_row(r, spec, cur):
    """(new puntos, fallo or None, comentario or detalle, field) or an error string.

    'ok' accepts the grader's proposal as it is: its score, its failure code and its comment. With
    no comentario in the row, a decision that leaves the score and the code as they were keeps the
    grader's comment."""
    r = dict(r)
    dec = (r.get("decision") or "").strip()
    if dec.lower() in OK_WORDS and not (r.get("fallo") or "").strip() and (cur.get("fallo") or "").strip():
        r["fallo"] = cur["fallo"]
    keep = str(cur.get("detalle") or cur.get("comentario") or "").strip()
    if not (r.get("comentario") or "").strip() and keep:
        res = _plan_row(dict(r, comentario=keep), spec, cur)
        if (not isinstance(res, str) and abs(res[0] - cur["puntos"]) < 1e-9
                and (res[1] or "").upper() == (cur.get("fallo") or "").upper()):
            return res
    return _plan_row(r, spec, cur)


def _plan_row(r, spec, cur):
    valores, top, bank = spec["valores"], spec["max"], spec.get("fallos") or {}
    dec = (r.get("decision") or "").strip()
    cod = (r.get("fallo") or "").strip().upper()
    com = (r.get("comentario") or "").strip()
    pts = None
    if dec.lower() in OK_WORDS:
        pts = cur["puntos"]
        dec = ""
    elif dec:
        low = dec.lower()
        if low in WORDS:
            pts = WORDS[low] * top
        else:
            pts = number(dec)
            if pts is None:
                return "decision %r is not a score, full, half, none or ok" % dec
        if value_in(pts, valores) is None:
            return "decision %s is not one of the check's values (%s)" % (fmt(pts), " / ".join(fmt(v) for v in valores))
        pts = value_in(pts, valores)
    codes = [k for k in bank if k not in ("OK", "OTRO")]
    if cod:
        if bank:
            if cod == "OK":
                want = top
            elif cod == "OTRO":
                want = pts
                if want is None:
                    return "fallo OTRO needs a decision (the score)"
                if not com:
                    return "fallo OTRO needs a comentario"
            elif cod in codes:
                want = bank[cod]["puntos"]
            else:
                return "fallo %s is not OK, OTRO or one of %s" % (cod, ", ".join(codes))
        else:
            return "this check has no failure codes: use decision and comentario"
        if pts is not None and cod != "OTRO" and abs(pts - want) > 1e-9:
            return "fallo %s is worth %s but the decision says %s" % (cod, fmt(want), fmt(pts))
        pts = value_in(want, valores)
        if pts is None:
            return "fallo %s: its points are not one of the check's values" % cod
        return pts, cod, com, "comentario" if cod == "OTRO" else "detalle"
    if pts is None:
        return "no decision"
    if not bank:
        if pts != cur["puntos"] and not com:
            return "the score changes: this check has no failure codes, so it needs a comentario"
        return pts, None, com or str(cur.get("comentario", "")).strip(), "comentario"
    # a bank: find the code that gives these points
    options = (["OK"] if abs(pts - top) < 1e-9 else []) + [k for k in codes if abs(bank[k]["puntos"] - pts) < 1e-9]
    if len(options) == 1:
        return pts, options[0], com, "detalle"
    if len(options) > 1:
        return "several failure codes give %s (%s): write which one in fallo" % (fmt(pts), ", ".join(options))
    if not com:
        return "no failure code gives %s: write fallo OTRO and a comentario" % fmt(pts)
    return pts, "OTRO", com, "comentario"


def aplicar(ps, args):
    table = [a for a in args[2:] if not a.startswith("--") and a.lower().endswith((".csv", ".tsv", ".txt"))]
    if not table:
        sys.exit("say which table to apply: aplicar . <table.csv>")
    apply_rows(ps, read_csv(table[0]), args)


def apply_rows(ps, rows, args, rules=()):
    """Apply per-copy rows (grupo/codigo, check, decision, fallo, comentario). rules: general
    rulings [(check, text, common)] written with them, only if every row is valid."""
    rub, specs, groups = load(ps)
    opt = lambda k: args[args.index(k) + 1] if k in args else None
    who = opt("--ta") or ""
    accept_blank = "--aceptar-vacios" in args
    cache, errors, pending, todo = {}, [], [], []
    reg = {}
    for n, r in enumerate(rows, 2):
        if not (r.get("check") or "").strip():
            continue
        code = to_code(r.get("codigo") or r.get("grupo"), groups)
        tag = "row %d (%s %s)" % (n, (r.get("grupo") or r.get("codigo") or "?").strip(), (r.get("check") or "").strip())
        if not code:
            errors.append("%s: group not found" % tag)
            continue
        if (r.get("grupo") or "").strip() and to_code(r["grupo"], groups) not in (None, code):
            errors.append("%s: grupo and codigo are different copies" % tag)
            continue
        cid = r["check"].strip()
        if cid not in specs:
            errors.append("%s: no such check" % tag)
            continue
        if r.get("regla"):
            reg[(code, cid)] = r["regla"]
        dec = (r.get("decision") or "").strip()
        if dec.lower() in SKIP_WORDS or (not dec and not (r.get("fallo") or "").strip()):
            if dec.lower() in SKIP_WORDS or not accept_blank:
                pending.append((code, cid))
                continue
            r["decision"] = "ok"
        if code not in cache:
            cache[code] = json.load(open(os.path.join(jdir(ps), code + ".json"), encoding="utf-8"))
        cur = next(c for c in cache[code]["checks"] if c["id"] == cid)
        res = plan_row(r, specs[cid], cur)
        if isinstance(res, str):
            errors.append("%s: %s" % (tag, res))
        else:
            # an "ok" that keeps the score of a check nobody flagged is no call (A15): it is logged only
            quiet = ((r.get("decision") or "").strip().lower() in OK_WORDS and abs(res[0] - cur["puntos"]) < 1e-9
                     and not cur.get("revisar"))
            todo.append((code, cid, res, cur, quiet))
    seen = {}
    for code, cid, res, cur, _ in todo:
        if (code, cid) in seen:
            errors.append("%s %s appears twice in the table" % (groups[code], cid))
        seen[(code, cid)] = 1
    print("%d row(s): %d to apply, %d pending, %d with a problem" % (len(rows), len(todo), len(pending), len(errors)))
    for e in errors:
        print("  problem: " + e)
    if errors:
        sys.exit("nothing written: fix the rows above and run again")
    dry = "--dry-run" in args
    report_changes([(code, groups[code], cid, cur["puntos"], res[0]) for code, cid, res, cur, _ in todo], dry)
    if dry or not todo:
        print("dry run: nothing written" if dry else "nothing to apply")
        return
    dec_file = ruling_file(ps, args)
    folder = out_dir(ps)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    back = os.path.join(folder, "backup_revision", stamp)
    os.makedirs(back, exist_ok=True)
    log_rows, table_rows = [], []
    for code, cid, (pts, cod, text, field), cur, quiet in todo:
        shutil.copyfile(os.path.join(jdir(ps), code + ".json"), os.path.join(back, code + ".json")) \
            if not os.path.exists(os.path.join(back, code + ".json")) else None
        before = (cur["puntos"], cur.get("fallo", ""), cur.get("detalle") or cur.get("comentario") or "", cur.get("motivo_revisar", ""))
        cur["puntos"] = pts
        if cod:
            cur["fallo"] = cod
        else:
            cur.pop("fallo", None)
        if field == "detalle":
            cur["detalle"] = text
            cur.pop("comentario", None)
        else:
            cur["comentario"] = text
            cur.pop("detalle", None)
        cur["revisar"] = False
        cur["motivo_revisar"] = ""
        log_rows.append({"fecha": datetime.date.today().isoformat(), "ta": who, "grupo": groups[code], "codigo": code,
                         "check": cid, "antes": fmt(before[0]), "despues": fmt(pts), "fallo": cod or "",
                         "comentario": text, "motivo_anterior": before[3], "regla": reg.get((code, cid), "")})
        if not quiet:
            table_rows.append((groups[code], code, cid, fmt(pts), (text or ("fallo " + cod if cod else "")).replace("|", "/")))
    for code in cache:
        with open(os.path.join(jdir(ps), code + ".json"), "w", encoding="utf-8") as fh:
            json.dump(cache[code], fh, ensure_ascii=False, indent=1)
    # lectura2: the score becomes a fixed one for that copy
    n2 = 0
    for code, cid, (pts, *_), cur, quiet in todo:
        tj = os.path.join(ps, "lectura2", code, "tarea.json")
        if quiet:
            continue
        if os.path.exists(tj):
            t = json.load(open(tj, encoding="utf-8"))
            for k in ("imagen", "texto"):
                t[k] = [x for x in t.get(k, []) if x != cid]
            t.setdefault("fijos", {})[cid] = pts
            json.dump(t, open(tj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            rp = os.path.join(ps, "lectura2", "rutas.csv")
            if os.path.exists(rp):
                with open(rp, encoding="utf-8", newline="") as fh:
                    rr = list(csv.DictReader(fh))
                for x in rr:
                    if x["codigo"] == code and x["check"] == cid:
                        x["ruta"] = "fijos"
                with open(rp, "w", encoding="utf-8", newline="") as fh:
                    w = csv.DictWriter(fh, fieldnames=["codigo", "check", "ruta"])
                    w.writeheader()
                    w.writerows(rr)
            n2 += 1
    # the table of calls
    new_file = not os.path.exists(dec_file)
    if table_rows:
        with open(dec_file, "a", encoding="utf-8") as fh:
            if new_file:
                fh.write("# Decisiones\n")
            fh.write("\n## Calls from revision_ta, %s%s\n\n" % (datetime.date.today().isoformat(), " (%s)" % who if who else ""))
            fh.write("| Group | Code | Check | Decision | Why |\n|---|---|---|---|---|\n")
            for t in table_rows:
                fh.write("| %s | %s | %s | %s | %s |\n" % t)
    logp = os.path.join(folder, "revision_ta_log.csv")
    fresh = not os.path.exists(logp)
    with open(logp, "a", encoding="utf-8-sig" if fresh else "utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["fecha", "ta", "grupo", "codigo", "check", "antes", "despues", "fallo",
                                           "comentario", "motivo_anterior", "regla"])
        if fresh:
            w.writeheader()
        w.writerows(log_rows)
    if rules:
        write_rules(ps, rules, who, dec_file)
    changed = sum(1 for x in log_rows if x["antes"] != x["despues"])
    print("applied %d row(s) in %d copies (%d change the score); backups in %s" % (len(todo), len(cache), changed, back))
    quiet = len(todo) - len(table_rows)
    print("%d call(s) added to %s%s; log in correccion/revision_ta_log.csv; %d fixed in lectura2"
          % (len(table_rows), os.path.relpath(dec_file, ps),
             " (%d ok on checks nobody flagged: in the log only)" % quiet if quiet else "", n2))
    print("next: python ../../tools/finish_grading.py . rubrica.json --out correccion")


def report_changes(rows, dry=False):
    """Print every score that changes, [(code, group, check, old, new)], and warn when nearly every
    row kept the grader's proposal: a review that changes nothing may not have looked."""
    changed = [r for r in rows if abs(r[3] - r[4]) > 1e-9]
    for code, g, cid, old, new in sorted(changed, key=lambda r: (tablas.code_order(r[0]), r[2])):
        print("  %s%s (%s) %s: %s -> %s" % ("would change " if dry else "", code, g, cid, fmt(old), fmt(new)))
    print("scores %s: %d of %d row(s)" % ("that would change" if dry else "changed", len(changed), len(rows)))
    warn_unchanged(len(rows) - len(changed), len(rows), "kept the grader's proposal")


def warn_unchanged(same, total, what):
    if total >= 3 and same >= 0.95 * total:
        print("WARNING: %d of %d row(s) %s. That is possible, but before you go on, open a few of these "
              "copies (their annotated PDF, correccion/*_comentado.pdf) and check that you agree with them." % (same, total, what))


# ------------------------------------------------------------------ casos
TIPOS = {
    "GRAFICO": "a graph or drawing that is incomplete, mislabelled or hard to read",
    "LECTURA": "two readings of the answer (or two valid routes) give different scores",
    "JUSTIFICACION": "the result is right but the reasoning is missing or incomplete",
    "INCOMPLETO": "a part is missing or only partly answered",
    "ILEGIBLE": "the page, image or file cannot be read",
    "CRITERIO": "the rubric and the criteria do not say what this case is worth",
    "OTRO": "none of the above",
}
GUESS = [  # for flags written before tipo_duda existed: a guess from the grader's reason
    ("ILEGIBLE", r"illegib|unreadab|broken image|cannot (?:be )?read|not visible|blurr|ilegible|no se lee|IMAGEN:"),
    ("GRAFICO", r"^\s*GR[AÁ]FICO|graph|diagram|drawing|figure|curve|axis|axes|isoprofit|panel"),
    ("LECTURA", r"altern|two (?:valid )?readings|either reading|another reading|could (?:also )?be read|valid route|interpret"),
    ("JUSTIFICACION", r"justif|explain|explanation|reasoning|never states|without (?:an? )?(?:explanation|argument)|no argument"),
    ("INCOMPLETO", r"missing|incomplete|only (?:one|part)|not answered|absent|no answer|does not answer|partial"),
    ("CRITERIO", r"rubric|criteria|criterion|judg(?:e)?ment call|borderline|unclear what"),
]


def tipo_of(c):
    t = (c.get("tipo_duda") or "").strip().upper()
    if t in TIPOS:
        return t, False
    m = c.get("motivo_revisar") or ""
    for k, rx in GUESS:
        if re.search(rx, m, re.IGNORECASE):
            return k, True
    return "OTRO", True


def chosen_codes(ps, groups, args):
    """The copies the options select (--ta, --seminario, --grupos), or all of them."""
    opt = lambda k: args[args.index(k) + 1] if k in args else None
    chosen = None
    if opt("--grupos"):
        chosen = set()
        for part in re.split(r"[;,]\s*(?=S?\s*\d{3}|G\d)", opt("--grupos")):
            c = to_code(part, groups)
            if not c:
                sys.exit("group not found: %s" % part.strip())
            chosen.add(c)
    seminars = None
    if opt("--ta"):
        seminars = ta_seminars(ps, opt("--ta"))
    if opt("--seminario"):
        seminars = [opt("--seminario")]
    return [c for c in sorted(groups) if (chosen is None or c in chosen)
            and (not seminars or any(groups[c].startswith(x) for x in seminars))]


def casos(ps, args):
    """Group the open flags by check and kind of doubt: one row per case for the TA."""
    rub, specs, groups = load(ps)
    opt = lambda k: args[args.index(k) + 1] if k in args else None
    src = jdir(ps)
    cases, guessed, nflags = {}, 0, 0
    for code in chosen_codes(ps, groups, args):
        f = os.path.join(src, code + ".json")
        if not os.path.exists(f):
            continue
        for c in json.load(open(f, encoding="utf-8"))["checks"]:
            if not c.get("revisar"):
                continue
            t, g = tipo_of(c)
            guessed += g
            nflags += 1
            # a case: one check, one kind of doubt, and what the grader proposed (its failure code,
            # or its score when the check has no codes), so one decision fits every copy in it
            prop = c.get("fallo") or fmt(c["puntos"])
            cases.setdefault((c["id"], t, prop if "--sin-propuesta" not in args else ""), []).append((code, c))
    order = {c: i for i, c in enumerate(specs)}
    keys = sorted(cases, key=lambda k: (-len(cases[k]), order.get(k[0], 99), k[1], k[2]))
    dest = opt("--salida") or os.path.join(out_dir(ps), "revision", "casos.csv")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    rows, members = [], []
    for i, k in enumerate(keys, 1):
        cid, t, _ = k
        items = cases[k]
        spec = specs.get(cid, {})
        pts = {}
        cods = {}
        for code, c in items:
            pts[fmt(c["puntos"])] = pts.get(fmt(c["puntos"]), 0) + 1
            if c.get("fallo"):
                cods[c["fallo"]] = cods.get(c["fallo"], 0) + 1
        # the graders' reasons in full: cutting them hid the alternative reading, usually at the end
        ej = [re.sub(r"\s+", " ", c.get("motivo_revisar") or "").strip() for _, c in items[:3]]
        rows.append({"caso": "C%02d" % i, "check": cid, "tipo": t, "propuesta": k[2], "copias": len(items),
                     "max": fmt(spec.get("max", 0)), "valores": " / ".join(fmt(v) for v in spec.get("valores", [])),
                     "puntos_propuestos": "; ".join("%s x%d" % kv for kv in sorted(pts.items(), key=lambda kv: -kv[1])),
                     "fallos_propuestos": "; ".join("%s x%d" % kv for kv in sorted(cods.items(), key=lambda kv: -kv[1])),
                     "grupos": ", ".join(groups[code] for code, _ in items),
                     "ejemplo_1": ej[0] if ej else "", "ejemplo_2": ej[1] if len(ej) > 1 else "",
                     "ejemplo_3": ej[2] if len(ej) > 2 else "",
                     "decision": "", "fallo": "", "comentario": "", "regla": ""})
        members += [{"caso": "C%02d" % i, "codigo": code, "grupo": groups[code], "check": cid} for code, _ in items]
    cols = ["caso", "check", "tipo", "propuesta", "copias", "max", "valores", "puntos_propuestos", "fallos_propuestos", "grupos",
            "ejemplo_1", "ejemplo_2", "ejemplo_3", "decision", "fallo", "comentario", "regla"]
    with open(dest, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, delimiter=";")
        w.writeheader()
        w.writerows(rows)
    with open(os.path.splitext(dest)[0] + "_copias.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["caso", "codigo", "grupo", "check"], delimiter=";")
        w.writeheader()
        w.writerows(members)
    big = [r for r in rows if r["copias"] >= 3]
    print("%d open flag(s) in %d case(s); %d case(s) with 3 or more copies hold %d flag(s)"
          % (nflags, len(rows), len(big), sum(r["copias"] for r in big)))
    if guessed:
        print("  %d flag(s) had no tipo_duda: their kind was guessed from the reason (check it in the table)" % guessed)
    for r in rows[:12]:
        print("  %s  %-8s %-13s %-8s %3d copies  proposed %s" % (r["caso"], r["check"], r["tipo"], r["propuesta"],
                                                              r["copias"], r["puntos_propuestos"]))
    if len(rows) > 12:
        print("  … and %d more" % (len(rows) - 12))
    print("wrote %s (and %s)" % (os.path.relpath(dest, ps), os.path.relpath(os.path.splitext(dest)[0] + "_copias.csv", ps)))
    print("The TA decides each case in decision (see the guide), writes the general rule in regla, and the "
          "session runs: python -I ../../tools/revision_ta.py aplicar-casos . %s%s"
          % (os.path.relpath(dest, ps), " --ta \"%s\"" % opt("--ta") if opt("--ta") else ""))


def aplicar_casos(ps, args):
    """Apply one decision per case to every copy in it; 'copia' sends the case to a per-copy table."""
    rub, specs, groups = load(ps)
    table = [a for a in args[2:] if not a.startswith("--") and a.lower().endswith(".csv")]
    if not table:
        sys.exit("say which table to apply: aplicar-casos . correccion/revision/casos.csv")
    crow = read_csv(table[0])
    mpath = os.path.splitext(table[0])[0] + "_copias.csv"
    if not os.path.exists(mpath):
        # a TA often sends the table back under another name (casos_ana.csv): use the export's list
        alt = os.path.join(os.path.dirname(table[0]), "casos_copias.csv")
        if not os.path.exists(alt):
            sys.exit("%s is missing: export the cases again with: revision_ta.py casos ." % mpath)
        print("note: %s not found; using %s" % (os.path.basename(mpath), os.path.basename(alt)))
        mpath = alt
    members = {}
    for m in read_csv(mpath):
        members.setdefault(m["caso"], []).append(m)
    # the table and the list of copies must come from the same export
    for r in crow:
        case = (r.get("caso") or "").strip()
        want = sorted(g.strip() for g in (r.get("grupos") or "").split(",") if g.strip())
        have = sorted(m["grupo"] for m in members.get(case, []))
        if case and want and want != have:
            sys.exit("%s: its groups (%s) are not the ones in %s (%s): the table comes from another export of "
                     "the cases. Nothing written." % (case, ", ".join(want), os.path.basename(mpath), ", ".join(have)))
    rows, rules, per_copy, pending, errors = [], [], [], [], []
    for r in crow:
        cid, dec = (r.get("check") or "").strip(), (r.get("decision") or "").strip()
        case = (r.get("caso") or "").strip()
        if not case:
            continue
        if not dec and not (r.get("fallo") or "").strip():
            pending.append(case)
            continue
        if dec.lower() in ("copia", "por copia", "una a una", "individual"):
            per_copy += members.get(case, [])
            continue
        rule = (r.get("regla") or "").strip()
        if (dec.lower() not in OK_WORDS and not (specs.get(cid) or {}).get("fallos")
                and not (r.get("comentario") or "").strip()):
            errors.append("%s (%s): this check has no failure codes, so a new score needs the comentario the "
                          "students will read (the same for every copy of the case)" % (case, cid))
            continue
        if not rule and dec.lower() not in OK_WORDS:
            errors.append("%s (%s, %s): write the general rule in regla, so later graders apply it" % (case, cid, r.get("tipo")))
            continue
        for m in members.get(case, []):
            rows.append({"grupo": m["grupo"], "codigo": m["codigo"], "check": m["check"], "decision": dec,
                         "fallo": r.get("fallo", ""), "comentario": r.get("comentario", ""),
                         "regla": "%s [%s]" % (cid, (r.get("tipo") or "OTRO").strip().upper())})
        if rule:
            rules.append({"check": cid, "tipo": (r.get("tipo") or "OTRO").strip().upper(), "text": rule})
    dec_path = ruling_file(ps, args)
    earlier = open(dec_path, encoding="utf-8").read() if os.path.exists(dec_path) else ""
    for x in rules:
        tag = "- %s [%s]:" % (x["check"], x["tipo"])
        old = [l for l in earlier.splitlines() if l.startswith(tag)]
        if old:
            print("  note: %s [%s] already has a rule in %s: %s" % (x["check"], x["tipo"], os.path.basename(dec_path),
                                                                old[-1][len(tag):].strip()[:140]))
            print("        the new one is added below it with today's date; say in regla if it replaces the earlier one")
    print("cases: %d decided, %d sent to the per-copy table, %d pending, %d with a problem"
          % (len({r['caso'] for r in crow if (r.get('decision') or r.get('fallo') or '').strip()}) - len({m['caso'] for m in per_copy}),
             len({m["caso"] for m in per_copy}), len(pending), len(errors)))
    for e in errors:
        print("  problem: " + e)
    if errors:
        sys.exit("nothing written: fix the cases above and run again")
    if per_copy and "--dry-run" not in args:
        dest = os.path.join(out_dir(ps), "revision", "por_copia.csv")
        export_rows(ps, specs, groups, [(m["codigo"], m["check"]) for m in per_copy], dest)
    if rows:
        apply_rows(ps, rows, args, rules)
    elif rules and "--dry-run" not in args:
        write_rules(ps, rules, (lambda k: args[args.index(k) + 1] if k in args else "")("--ta"), dec_path)


def export_rows(ps, specs, groups, pairs, dest):
    """A per-copy table (as exportar writes) for the given (code, check) pairs."""
    cols = ["grupo", "codigo", "check", "max", "valores", "ahora", "fallo_ahora", "comentario_ahora", "motivo",
            "pagina", "evidencia", "decision", "fallo", "comentario"]
    rows = []
    for code, cid in pairs:
        d = json.load(open(os.path.join(jdir(ps), code + ".json"), encoding="utf-8"))
        c = next(x for x in d["checks"] if x["id"] == cid)
        spec = specs.get(cid, {})
        rows.append({"grupo": groups[code], "codigo": code, "check": cid, "max": fmt(spec.get("max", 0)),
                     "valores": " / ".join(fmt(v) for v in spec.get("valores", [])), "ahora": fmt(c["puntos"]),
                     "fallo_ahora": c.get("fallo", ""), "comentario_ahora": (c.get("detalle") or c.get("comentario") or "").strip(),
                     "motivo": c.get("motivo_revisar", ""), "pagina": c.get("pagina") or "",
                     "evidencia": str(c.get("evidencia", ""))[:300], "decision": "", "fallo": "", "comentario": ""})
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, delimiter=";")
        w.writeheader()
        w.writerows(rows)
    print("wrote %s: %d copy-by-copy row(s) for the cases marked 'copia'" % (os.path.relpath(dest, ps), len(rows)))


def ruling_file(ps, args):
    """The rulings file that keeps the TA's calls and rules: --decisiones, or the only
    correccion/decisiones*.md (decisiones.md if there is none)."""
    folder = out_dir(ps)
    files = sorted(f for f in os.listdir(folder) if re.fullmatch(r"decisiones.*\.md", f)) if os.path.isdir(folder) else []
    if "--decisiones" in args:
        f = args[args.index("--decisiones") + 1]
        return f if os.path.isabs(f) or os.path.exists(f) else os.path.join(ps, f)
    if len(files) == 1:
        return os.path.join(folder, files[0])
    if not files:
        return os.path.join(folder, "decisiones.md")
    sys.exit("there are %d rulings files (%s): say which one is this TA's with --decisiones"
             % (len(files), ", ".join(files)))


def write_rules(ps, rules, who, dec_file):
    """General rulings from the cases, into the TA's rulings file."""
    local = ["%s [%s]: %s" % (x["check"], x["tipo"], x["text"]) for x in rules]
    today = datetime.date.today().isoformat()
    if local:
        dec_file = dec_file or os.path.join(out_dir(ps), "decisiones.md")
        new_file = not os.path.exists(dec_file)
        with open(dec_file, "a", encoding="utf-8") as fh:
            if new_file:
                fh.write("# Decisiones\n")
            fh.write("\n## General rulings from the review by cases, %s%s\n\n" % (today, " (%s)" % who if who else ""))
            for t in local:
                fh.write("- %s\n" % t)
        print("%d general ruling(s) added to %s" % (len(local), os.path.relpath(dec_file, ps)))


# ------------------------------------------------------------------ copias
KINDS = {"COPIA": "copied from another group or from a solution",
         "COPIA_IA": "an obvious copy-paste from AI",
         "AVISO_IA": "AI suspicion that is not an obvious copy-paste"}
# what a confirmed proposal costs, as politicas.md says it: the answer's words in en, es and ca
COSTS = {"mitad": (r"\bhalf\b|\bmitad\b|\bmeitat\b", "half the grade: the group keeps half of its grade"),
         "entrega": (r"\bwhole\b|\bentire\b|\ball (?:the )?(?:blocks|exercises)\b|toda la entrega|entrega entera|"
                     r"todos los ejercicios|tota l.entrega|entrega sencera|tots els exercicis",
                     "the whole submission: every block scores 0"),
         "ejercicio": (r"\bexercise\b|\bejercicio\b|\bexercici\b|\bblock\b|\bbloque\b|\bbloc\b",
                       "that exercise: the block, and the checks that point to it, score 0"),
         "nota": (r"\bnote\b|\bnota\b|\baviso\b|\bavis\b|\bno points\b|sin perder puntos|sense perdre punts",
                  "a note only: a note on page 1, no points lost")}
ANSWERS = "that exercise; the whole submission; half the grade; a note only"


def plain(text):
    return "".join(ch for ch in unicodedata.normalize("NFKD", text or "") if not unicodedata.combining(ch)).lower()


def cost_of(answer):
    """'ejercicio', 'entrega', 'mitad', 'nota' or None, from a politicas.md answer."""
    a = plain(answer)
    for key in ("mitad", "entrega", "ejercicio", "nota"):         # "half of the whole grade" is half
        if re.search(COSTS[key][0], a):
            return key
    return None


def policy_costs(ps):
    """{kind: (cost or None, the answer as written)} from the items of politicas.md that name
    (`COPIA`), (`COPIA_IA`) and (`AVISO_IA`); a kind with no item is left out."""
    p = os.path.join(ps, "politicas.md")
    out = {}
    if not os.path.exists(p):
        return out
    for line in open(p, encoding="utf-8"):
        for kind in KINDS:
            if "(`%s`)" % kind in line and kind not in out:
                rest = line.split("(`%s`)" % kind, 1)[1]
                answer = rest.split("):", 1)[1].strip() if "):" in rest else ""
                out[kind] = (cost_of(answer) if answer else None, answer)
    return out


def cost_problems(costs, kinds):
    """What to write in politicas.md for the kinds proposed whose cost cannot be read."""
    out = []
    for kind in sorted(kinds):
        cost, answer = costs.get(kind, (None, None))
        if cost:
            continue
        if answer is None:
            out.append("politicas.md has no item for `%s` (\"…(`%s`), what it costs (…): <answer>\"): add it, "
                       "with one of: %s" % (kind, kind, ANSWERS))
        elif not answer:
            out.append("politicas.md: the item for `%s` has no answer after the \"):\". The person who sets the "
                       "policies writes one of: %s" % (kind, ANSWERS))
        else:
            out.append("politicas.md: the answer for `%s` (%r) is not one of: %s. Write it in those words "
                       "(Spanish and Catalan work too)" % (kind, answer, ANSWERS))
    return out


def que_supone(kind, cost):
    return "%s; costs %s" % (KINDS[kind], COSTS[cost][1])


def ai_message(ps):
    """The standard AI message from politicas.md (a quoted text on the line about the message)."""
    p = os.path.join(ps, "politicas.md")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            if re.search(r"flagged for AI|AI message|message (?:the )?students read|sospecha de IA|mensaje (?:est[aá]ndar )?"
                         r"(?:de|sobre) (?:la )?IA|missatge", line, re.IGNORECASE):
                m = re.search(r'"([^"]{5,})"', line)
                if m:
                    return m.group(1).strip()
    return ""


def copias(ps, args):
    """The session's proposals on copying and AI (correccion/propuestas_copia.csv), as a table for the TA."""
    rub, specs, groups = load(ps)
    opt = lambda k: args[args.index(k) + 1] if k in args else None
    prop = os.path.join(out_dir(ps), "propuestas_copia.csv")
    if not os.path.exists(prop):
        sys.exit("correccion/propuestas_copia.csv is missing: the session writes it first (guide, step 7), one row per "
                 "group it proposes, columns grupo, tipo (%s), bloque, evidencia" % ", ".join(KINDS))
    blocks = {b["id"] for b in rub["bloques"]}
    notas = {}
    np_ = os.path.join(out_dir(ps), "notas.csv")
    if os.path.exists(np_):
        notas = {r.get("grupo"): r for r in read_csv(np_)}
    keep = set(chosen_codes(ps, groups, args))
    msg = ai_message(ps)
    costs = policy_costs(ps)
    rows, errors = [], []
    proposals = read_csv(prop)
    stop = cost_problems(costs, {(r.get("tipo") or "").strip().upper() for r in proposals} & set(KINDS))
    if stop:
        for x in stop:
            print("  " + x)
        sys.exit("STOPPED: what a confirmed proposal costs comes from politicas.md (section on copying and AI). "
                 "Nothing written.")
    for n, r in enumerate(proposals, 2):
        code = to_code(r.get("grupo") or r.get("codigo"), groups)
        kind = (r.get("tipo") or "").strip().upper()
        if not code:
            errors.append("row %d: group not found" % n)
            continue
        if kind not in KINDS:
            errors.append("row %d (%s): tipo %r is not %s" % (n, groups[code], kind, ", ".join(KINDS)))
            continue
        if costs[kind][0] == "ejercicio" and (r.get("bloque") or "").strip() not in blocks:
            errors.append("row %d (%s): bloque %r is not a block of the rubric (%s)" % (n, groups[code], r.get("bloque"), ", ".join(sorted(blocks))))
            continue
        if code not in keep:
            continue
        g = groups[code]
        nr = notas.get(g, {})
        rows.append({"grupo": g, "codigo": code, "tipo": kind, "bloque": (r.get("bloque") or "").strip(),
                     "que_supone": que_supone(kind, costs[kind][0]), "evidencia": (r.get("evidencia") or "").strip(),
                     "sosp_solucionario": nr.get("sosp_solucionario", ""), "sosp_ia": nr.get("sosp_ia", ""),
                     "pares_similares": nr.get("pares_similares", ""),
                     "mensaje": msg if kind in ("COPIA_IA", "AVISO_IA") else "", "confirmar": ""})
    for e in errors:
        print("  problem: " + e)
    if errors:
        sys.exit("fix correccion/propuestas_copia.csv first")
    dest = opt("--salida") or os.path.join(out_dir(ps), "revision", "copias%s.csv" % ("_" + re.sub(r"\W+", "_", opt("--ta")).lower() if opt("--ta") else ""))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    cols = ["grupo", "codigo", "tipo", "bloque", "que_supone", "evidencia", "sosp_solucionario", "sosp_ia",
            "pares_similares", "mensaje", "confirmar"]
    with open(dest, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, delimiter=";")
        w.writeheader()
        w.writerows(rows)
    by = {}
    for x in rows:
        by[x["tipo"]] = by.get(x["tipo"], 0) + 1
    print("wrote %s: %d proposal(s) (%s)" % (os.path.relpath(dest, ps), len(rows),
                                            ", ".join("%s %d" % kv for kv in sorted(by.items())) or "none"))
    if not msg:
        print("  note: no standard AI message found in politicas.md; the TA writes it in mensaje")
    print("The TA writes ok (confirm) or no (reverse) in confirmar, and the mensaje for a COPIA; then: "
          "python -I ../../tools/revision_ta.py aplicar-copias . %s%s"
          % (os.path.relpath(dest, ps), " --ta \"%s\"" % opt("--ta") if opt("--ta") else ""))


def aplicar_copias(ps, args):
    """Confirmed proposals are applied as politicas.md says (copias.csv, mitad.csv or aviso_ia.csv, which
    finish_grading.py applies) and recorded in copias_confirmadas.csv; reversed ones are taken out. The
    graders' JSON files are not changed."""
    rub, specs, groups = load(ps)
    opt = lambda k: args[args.index(k) + 1] if k in args else None
    table = [a for a in args[2:] if not a.startswith("--") and a.lower().endswith(".csv")]
    if not table:
        sys.exit("say which table to apply: aplicar-copias . correccion/revision/copias.csv")
    blocks = [b["id"] for b in rub["bloques"]]
    costs = policy_costs(ps)
    ok_rows, no_rows, pending, errors = [], [], [], []
    rows = read_csv(table[0])
    stop = cost_problems(costs, {(r.get("tipo") or "").strip().upper() for r in rows
                                 if (r.get("confirmar") or "").strip().lower() in OK_WORDS} & set(KINDS))
    for x in stop:
        print("  " + x)
    if stop:
        sys.exit("STOPPED: what a confirmed proposal costs comes from politicas.md. Nothing written.")
    for n, r in enumerate(rows, 2):
        code = to_code(r.get("codigo") or r.get("grupo"), groups)
        if not code:
            errors.append("row %d: group not found" % n)
            continue
        kind = (r.get("tipo") or "").strip().upper()
        c = (r.get("confirmar") or "").strip().lower()
        if c in OK_WORDS:
            if kind not in KINDS:
                errors.append("row %d (%s): tipo %r is not %s" % (n, groups[code], kind, ", ".join(KINDS)))
                continue
            cost = costs[kind][0]
            if not (r.get("mensaje") or "").strip():
                errors.append("row %d (%s): confirmed, but mensaje (what the students read) is empty" % (n, groups[code]))
                continue
            if cost == "ejercicio" and (r.get("bloque") or "").strip() not in blocks:
                errors.append("row %d (%s): %s costs that exercise, but bloque %r is not a block of the rubric (%s)"
                              % (n, groups[code], kind, r.get("bloque"), ", ".join(blocks)))
                continue
            said = (r.get("que_supone") or "").strip()
            if said and said != que_supone(kind, cost):
                errors.append("row %d (%s): the table says %r but politicas.md now says %r: run copias again so "
                              "the TA confirms what it costs now" % (n, groups[code], said, que_supone(kind, cost)))
                continue
            ok_rows.append((code, r, cost))
        elif c in ("no", "revertir", "rechazar", "revert"):
            no_rows.append((code, r, None))
        else:
            pending.append(groups[code])
    print("%d confirmed, %d reversed, %d pending%s" % (len(ok_rows), len(no_rows), len(pending),
                                                     ": " + ", ".join(pending) if pending else ""))
    for e in errors:
        print("  problem: " + e)
    if errors:
        sys.exit("nothing written: fix the rows above and run again")
    for code, r, cost in ok_rows:
        print("  " + cost_line(ps, rub, code, groups[code], r, cost))
    warn_unchanged(len(ok_rows), len(ok_rows) + len(no_rows), "confirm the session's proposal")
    if "--dry-run" in args:
        print("dry run: nothing written")
        return
    folder = out_dir(ps)

    def load_csv(name):
        p = os.path.join(folder, name)
        return [x for x in read_csv(p)] if os.path.exists(p) else []

    def save_csv(name, cols, rows):
        with open(os.path.join(folder, name), "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    touched = {groups[c] for c, _, _ in ok_rows + no_rows}
    record = load_csv(CONFIRMED)
    mine = {(x.get("grupo"), (x.get("mensaje") or "").strip()) for x in record if x.get("coste") == "mitad"}
    record = [x for x in record if x.get("grupo") not in touched]
    cop = [x for x in load_csv("copias.csv") if x.get("grupo") not in touched]
    avi = [x for x in load_csv("aviso_ia.csv") if x.get("grupo") not in touched]
    # mitad.csv may hold rows written by hand: only the ones this command wrote are taken out
    half = [x for x in load_csv("mitad.csv")
            if not (x.get("grupo") in touched and (x.get("grupo"), (x.get("mensaje") or "").strip()) in mine)]
    today = datetime.date.today().isoformat()
    for code, r, cost in ok_rows:
        g, kind, msg = groups[code], r["tipo"].strip().upper(), r["mensaje"].strip()
        bl = (r.get("bloque") or "").strip()
        if cost == "ejercicio":
            cop.append({"grupo": g, "bloque": bl, "tipo": kind, "mensaje": msg})
        elif cost == "entrega":
            cop += [{"grupo": g, "bloque": b, "tipo": kind, "mensaje": msg} for b in blocks]
        elif cost == "mitad":
            if not any(x.get("grupo") == g for x in half):
                half.append({"grupo": g, "mensaje": msg})
        else:
            same = [x for x in avi if x.get("grupo") == g]
            if same:
                if msg not in same[0]["mensaje"]:
                    same[0]["mensaje"] = same[0]["mensaje"].strip() + " " + msg
            else:
                avi.append({"grupo": g, "mensaje": msg})
        record.append({"fecha": today, "ta": opt("--ta") or "", "grupo": g, "codigo": code, "tipo": kind,
                       "bloque": bl if cost == "ejercicio" else "", "coste": cost, "mensaje": msg})
    save_csv("copias.csv", ["grupo", "bloque", "tipo", "mensaje"], cop)
    save_csv("aviso_ia.csv", ["grupo", "mensaje"], avi)
    if half or os.path.exists(os.path.join(folder, "mitad.csv")):
        save_csv("mitad.csv", ["grupo", "mensaje"], half)
    save_csv(CONFIRMED, ["fecha", "ta", "grupo", "codigo", "tipo", "bloque", "coste", "mensaje"], record)
    logp = os.path.join(folder, "revision_ta_log.csv")
    fresh = not os.path.exists(logp)
    with open(logp, "a", encoding="utf-8-sig" if fresh else "utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["fecha", "ta", "grupo", "codigo", "check", "antes", "despues", "fallo",
                                           "comentario", "motivo_anterior", "regla"])
        if fresh:
            w.writeheader()
        for code, r, cost in ok_rows + no_rows:
            w.writerow({"fecha": today, "ta": opt("--ta") or "", "grupo": groups[code],
                        "codigo": code, "check": r.get("bloque") or "", "antes": r.get("tipo"),
                        "despues": "confirmed (%s)" % cost if cost else "reversed", "fallo": "",
                        "comentario": r.get("mensaje", ""), "motivo_anterior": r.get("evidencia", ""), "regla": "copias"})
    print("correccion/copias.csv: %d row(s); aviso_ia.csv: %d group(s); mitad.csv: %d group(s); confirmations in "
          "correccion/%s: %d" % (len(cop), len(avi), len(half), CONFIRMED, len(record)))
    print("next: python ../../tools/finish_grading.py . rubrica.json --out correccion")


CONFIRMED = "copias_confirmadas.csv"


def cost_line(ps, rub, code, g, r, cost):
    """What a confirmed proposal costs this copy, from its graded file: the block's points before -> 0."""
    kind = r["tipo"].strip().upper()
    try:
        got = {c["id"]: c["puntos"] for c in json.load(open(os.path.join(jdir(ps), code + ".json"),
                                                            encoding="utf-8"))["checks"]}
    except (OSError, ValueError, KeyError, TypeError):
        got = {}
    pts = lambda b: (sum(got.get(c["id"], 0) for c in b["checks"]), sum(c["max"] for c in b["checks"]))
    bl = (r.get("bloque") or "").strip()
    if cost == "ejercicio":
        b = next(x for x in rub["bloques"] if x["id"] == bl)
        return "%s (%s) %s: block %s %s of %s -> 0 (and the checks that point to it)" % (
            code, g, kind, bl, fmt(pts(b)[0]), fmt(pts(b)[1]))
    if cost == "entrega":
        return "%s (%s) %s: every block -> 0 (%s)" % (code, g, kind, ", ".join(
            "%s %s -> 0" % (b["id"], fmt(pts(b)[0])) for b in rub["bloques"]))
    if cost == "mitad":
        return "%s (%s) %s: half of the grade (mitad.csv)" % (code, g, kind)
    return "%s (%s) %s: a note on page 1, no points lost" % (code, g, kind)


# ------------------------------------------------------------------ estado
def estado(ps, args):
    rub, specs, groups = load(ps)
    opt = lambda k: args[args.index(k) + 1] if k in args else None
    tas = tas_table(ps, opt("--tas"))
    flags, missing = {}, []
    for code in sorted(groups):
        f = os.path.join(jdir(ps), code + ".json")
        if not os.path.exists(f):
            missing.append(groups[code])
            continue
        d = json.load(open(f, encoding="utf-8"))
        fl = [c["id"] for c in d["checks"] if c.get("revisar")]
        if fl:
            flags[groups[code]] = fl
    total = sum(len(v) for v in flags.values())
    print("open flags: %d in %d group(s); copies without a graded JSON: %s" % (total, len(flags), ", ".join(missing) or "none"))

    def line(gs):
        return "; ".join("%s (%s)" % (g, ", ".join(flags[g])) for g in sorted(gs, key=lambda x: (x.split()[0], int(x.split()[1][1:]))))
    owned = set()
    for ta, sems in tas.items():
        mine = [g for g in flags if any(g.startswith(s) for s in sems)]
        owned.update(mine)
        print("  %s (%s): %d flag(s) in %d group(s)%s" % (ta, ", ".join(sems), sum(len(flags[g]) for g in mine), len(mine),
                                                     ": " + line(mine) if mine else ""))
    rest = [g for g in flags if g not in owned]
    if rest:
        by = {}
        for g in rest:
            by.setdefault(g.split()[0], []).append(g)
        for s in sorted(by):
            print("  %s: %d flag(s) in %d group(s): %s" % (s, sum(len(flags[g]) for g in by[s]), len(by[s]), line(by[s])))
    np_ = os.path.join(out_dir(ps), "notas.csv")
    if os.path.exists(np_):
        sus = []
        for r in read_csv(np_):
            top = max([int(r[k] or 0) for k in r if k.startswith("sosp_")] or [0])
            if top >= 2:
                sus.append("%s (%d)" % (r.get("grupo") or r.get("codigo"), top))
        print("suspicion 2 or 3 to look at (notas.csv): %s" % (", ".join(sus) or "none"))
    logp = os.path.join(out_dir(ps), "revision_ta_log.csv")
    if os.path.exists(logp):
        lg = read_csv(logp)
        print("decisions applied so far: %d (score changed in %d)" % (len(lg), sum(1 for x in lg if x["antes"] != x["despues"])))


def main():
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(__doc__)
        return
    espacio.check_options(args, flags=("--aceptar-vacios", "--dry-run", "--sin-propuesta", "--todo"),
                          values=("--decisiones", "--dir", "--grupos", "--regla", "--salida", "--seminario", "--ta",
                                  "--tas"))
    global JDIR
    if "--dir" in args:
        JDIR = args[args.index("--dir") + 1]
    cmds = {"exportar": exportar, "aplicar": aplicar, "estado": estado, "casos": casos, "aplicar-casos": aplicar_casos,
            "copias": copias, "aplicar-copias": aplicar_copias}
    if len(args) < 2 or args[0] not in cmds:
        sys.exit(__doc__)
    cmds[args[0]](args[1], args)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except FileNotFoundError as e:
        if os.environ.get("CORRECCION_DEBUG") == "1":
            raise
        # the file name only (a code, a table): no path, nothing from entregas/ or estudiantes/
        print("failed: file not found: %s (graded files of the first pass: add --dir correccion/pasada1)"
              % os.path.basename(str(e.filename or "")))
        sys.exit(1)
    except Exception as e:
        if os.environ.get("CORRECCION_DEBUG") == "1":
            raise
        print("failed: %s. Nothing else is shown (it could hold a name); CORRECCION_DEBUG=1 shows the details "
              "on this computer" % type(e).__name__)
        sys.exit(1)
