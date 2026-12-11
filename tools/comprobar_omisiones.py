"""Did a grader skip anything? Checks a pass and flags what it finds.

Usage, from the task folder (tareas/<name>):
  python -I ../../tools/comprobar_omisiones.py . correccion/pasada1 lectura --sin-dec --marcar   (first pass)
  python -I ../../tools/comprobar_omisiones.py . correccion lectura2 --marcar                    (second pass)
  ... [session-folder]
  ... --todas             read the logs of every session of the workspace and this folder, newest last (when
                          grading spanned sessions); otherwise only the newest, or the one given

<P> holds rubrica.json, <out> one <Gnn>.json per submission, <lec> the reading
folder made by lectura.py (with <Gnn>/leer.txt and <Gnn>/paginas.json). The logs
are those of the most recent Claude Code session, started in the workspace root
(the usual case) or in this task folder, whose graders wrote to <out> (they are
found from the two folders' own paths), or of the session folder given.

For each submission it looks for five kinds of omission:
  ESTRUCTURA  checks missing, repeated or out of order, scores the rubric does
              not allow, or fields missing. The flag cannot hold this: the
              grader must run again.
  LECTURA     (graders are found in the logs by the folder after "<OUT> =" in
              their message, which must be <out> as an absolute path)
              a file of the reading list (or rubric, criteria, questions, or
              the rulings unless --sin-dec, or the numeric pre-check
              correccion/prechequeo/<code>.json when it exists) that the grader
              never read, according to the logs.
  AUSENTE     a check with no page: the grader found no answer. A person
              should confirm that the answer really is missing.
  EVIDENCIA   a check whose evidence has fewer than 3 words.
  PAGINA      a page number beyond the length of the submission.

With --marcar it writes these into the JSON files as flags: "revisar": true,
with "motivo_revisar" starting "OMISIÓN (kind):". A LECTURA omission flags
every check of that submission. Without --marcar it only reports.

Prints only codes, check ids and counts. Exit code 1 if any submission needs
to run again (ESTRUCTURA or LECTURA).
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
import espacio
import tablas

SHARED = ("rubrica.json", "criterios.md", "preguntas_core.md")
FIELDS = ("id", "puntos", "pagina", "evidencia", "revisar", "motivo_revisar", "medio")   # plus "fallo" or "comentario"
MIN_WORDS = 3


def tail(path):
    return "/".join(re.split(r"[\\/]+", path.strip().lower())[-2:])


def required(lec, code):
    out = []
    for line in open(os.path.join(lec, code, "leer.txt"), encoding="utf-8"):
        if line.startswith("OPTIONAL"):
            break
        if line.strip() and not line.startswith("REQUIRED"):
            out.append(tail(line))
    return out


def newest_session(P, lec, out_dir):
    """The newest session whose graders wrote to out_dir, among the sessions started in the task
    folder or in the workspace root (espacio.py)."""
    found = espacio.sessions(P)
    if not found:
        sys.exit("No Claude Code session with subagents in the logs of this task folder or of the workspace "
                 "(%s), under %s. Run from the task folder, or give the session folder."
                 % (espacio.WORKSPACE, os.path.join(os.path.expanduser("~"), ".claude", "projects")))
    for s in reversed(found):
        if reads_by_code(s, lec, out_dir):
            return s
    return found[-1]


def message_path(text, name):
    """The path after "<name> =" in a grader's message. A "<P>" in it is replaced by the
    path after "P =" in the same message, so a message copied from the guide still works."""
    flat = " " + text.replace("\n", " ")
    end = r"(?:\.\s|\.$|\s<|$)"
    m = re.search(re.escape(name) + r"\s*=\s*(.+?)" + end, flat)
    if not m:
        return ""
    path = m.group(1).strip()
    p = re.search(r"\sP\s*=\s*(.+?)" + end, flat)
    if "<P>" in path and p:
        path = path.replace("<P>", p.group(1).strip())
    return path


def same_path(a, b):
    if not a:
        return False
    # realpath: the same folder reached through a link (on a Mac /tmp is /private/tmp) is still the same
    return os.path.normcase(os.path.realpath(a.rstrip(".,;"))) == os.path.normcase(os.path.realpath(b))


def reads_by_code(session, lec, out_dir):
    """{code: (files read, base names read)}, from the last grader of each code that wrote to out_dir."""
    out = {}
    for f in sorted(glob.glob(os.path.join(session, "subagents", "*.jsonl")), key=os.path.getmtime):
        codes, reads, mine = None, [], False
        for line in open(f, encoding="utf-8"):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            m = e.get("message") or {}
            if codes is None and e.get("type") == "user":
                c = m.get("content")
                t = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c if isinstance(x, dict))
                codes = list(dict.fromkeys(tablas.CODE.findall(t.split("\n")[0])))
                mine = same_path(message_path(t, "<OUT>"), out_dir) if "<OUT>" in t else False
            if e.get("type") == "assistant":
                for x in m.get("content") or []:
                    if isinstance(x, dict) and x.get("type") == "tool_use" and x.get("name") == "Read":
                        inp = x.get("input") or {}
                        if not inp.get("pages"):
                            reads.append(str(inp.get("file_path", "")))
        for code in (codes or []) if mine else []:
            if os.path.exists(os.path.join(lec, code, "leer.txt")):
                out[code] = ({tail(r) for r in reads}, {os.path.basename(r).lower() for r in reads})
    return out


def main():
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        return
    espacio.check_options(sys.argv[1:], flags=("--todas", "--marcar", "--sin-dec"))
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 3:
        sys.exit(__doc__)
    P, out, lec = args[:3]
    if "--todas" in sys.argv:
        sessions = espacio.sessions(P)
    else:
        sessions = [args[3] if len(args) > 3 else newest_session(P, lec, out)]
    mark, with_dec = "--marcar" in sys.argv, "--sin-dec" not in sys.argv
    r = json.load(open(os.path.join(P, "rubrica.json"), encoding="utf-8"))
    ids = [c["id"] for b in r["bloques"] for c in b["checks"]]
    allowed = {c["id"]: c["valores"] for b in r["bloques"] for c in b["checks"]}
    reads = {}
    for session in sessions:                 # the newest session's graders win over older ones
        reads.update(reads_by_code(session, lec, out))
    rerun, totals = [], {}
    for path in sorted(glob.glob(os.path.join(out, "G*.json"))):
        code = os.path.basename(path)[:-5]
        found = []                       # (kind, check id or None, note)
        try:
            doc = json.load(open(path, encoding="utf-8"))
            checks = doc["checks"]
        except (OSError, ValueError, KeyError):
            print(f"{code}: ESTRUCTURA unreadable file")
            rerun.append(code)
            continue
        got = [c.get("id") for c in checks]
        if got != ids:
            missing = [i for i in ids if i not in got]
            extra = [i for i in got if i not in ids or got.count(i) > 1]
            found.append(("ESTRUCTURA", None, f"missing {missing}, extra or repeated {extra}"
                          if missing or extra else "out of order"))
        for c in checks:
            lack = [k for k in FIELDS if k not in c]
            if "fallo" not in c and "comentario" not in c:
                lack.append("fallo or comentario")
            if lack:
                found.append(("ESTRUCTURA", c.get("id"), f"fields missing {lack}"))
            if c.get("id") in allowed and c.get("puntos") not in allowed[c["id"]]:
                found.append(("ESTRUCTURA", c["id"], f"score {c.get('puntos')} not allowed"))
        info_path = os.path.join(lec, code, "paginas.json")
        n_pages = len(json.load(open(info_path, encoding="utf-8"))) if os.path.exists(info_path) else None
        for c in checks:
            if c.get("pagina") in (None, "", 0):
                found.append(("AUSENTE", c.get("id"), "no page: confirm the answer is missing"))
            elif n_pages and isinstance(c.get("pagina"), int) and c["pagina"] > n_pages:
                found.append(("PAGINA", c.get("id"), f"page {c['pagina']} of {n_pages}"))
            if len((c.get("evidencia") or "").split()) < MIN_WORDS:
                found.append(("EVIDENCIA", c.get("id"), "evidence too thin"))
        if code not in reads:
            found.append(("LECTURA", None, "no grader for this code in the logs"))
        else:
            files, names = reads[code]
            miss = [x for x in required(lec, code) if x not in files]
            miss += [s for s in SHARED if s not in names]
            if with_dec and not any(re.fullmatch(r"decisiones.*\.md", n) for n in names):
                miss.append("decisiones*.md")
            if os.path.exists(os.path.join(P, "correccion", "prechequeo", code + ".json")) \
                    and f"prechequeo/{code.lower()}.json" not in files:
                miss.append(f"prechequeo/{code}.json")
            if miss:
                found.append(("LECTURA", None, f"{len(miss)} files not read: {' '.join(miss[:6])}"))
        for kind, _, _ in found:
            totals[kind] = totals.get(kind, 0) + 1
        if any(k in ("ESTRUCTURA", "LECTURA") for k, _, _ in found):
            rerun.append(code)
        for kind, cid, note in found:
            print(f"{code}: {kind} {cid or ''} {note}")
        if mark and found and not any(k == "ESTRUCTURA" for k, _, _ in found):
            by_id = {c["id"]: c for c in checks}
            for kind, cid, note in found:
                targets = list(by_id.values()) if cid is None else [by_id[cid]]
                for c in targets:
                    c["revisar"] = True
                    if not c.get("tipo_duda"):   # so revision_ta casos can group the flag
                        c["tipo_duda"] = {"LECTURA": "LECTURA", "AUSENTE": "INCOMPLETO"}.get(kind, "OTRO")
                    reason = f"OMISIÓN ({kind}): {note}"
                    if reason not in (c.get("motivo_revisar") or ""):
                        c["motivo_revisar"] = (reason + ". " + (c.get("motivo_revisar") or "")).strip()
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, ensure_ascii=False, indent=1)
    n = len(glob.glob(os.path.join(out, "G*.json")))
    print(f"{n} submissions; omissions by kind: {totals or 'none'}")
    if rerun:
        print(f"run again: {' '.join(rerun)}")
    sys.exit(1 if rerun else 0)


if __name__ == "__main__":
    espacio.guard(main)
