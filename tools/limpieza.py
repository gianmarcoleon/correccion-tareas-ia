"""After hand-back: delete the copies of the students' work that grading left behind.

Usage, from the task folder (tareas/<name>):
  python -I ../../tools/limpieza.py .                       dry run: lists what would go, deletes nothing
  python -I ../../tools/limpieza.py . --borrar              deletes the derived copies
  python -I ../../tools/limpieza.py . --borrar-registros    deletes this task's Claude Code transcripts
  options: --forzar          go ahead although final/moodle/ has no upload ready
           --conservar-json  keep the graders' files (Gnn.json) and their backups, to regrade later

Grading copies the students' work into several places. Once the grades and the PDFs are in Moodle
and the period for appeals is over, none of them is needed:
  - anonimizadas/, lectura/, lectura2/: the coded copies and the reading files (on the direct route
    the coded copies still carry the names);
  - in correccion/: recortes/ and every picture (.png, .jpg), the commented copies (*_comentado.pdf),
    the numeric pre-check (prechequeo/, it quotes the text), the copy signals with their excerpts
    (similitud.json, similitud.md), the graders' files (Gnn.json, they quote the answers) and the
    backups of them (backup_*/).
It keeps correccion/notas.csv, the rulings (decisiones*.md), the review tables (revision/, the logs,
copias.csv, aviso_ia.csv, propuestas_copia.csv, mitad.csv, tardias.csv), the rest of correccion/, the
task's own files, and entregas/, estudiantes/ and final/, which it never opens: it only checks that
final/moodle/calificaciones.csv exists (moodle.py --write made the upload). Without it, it stops,
unless --forzar.

Claude Code also keeps a transcript of every session on this computer (~/.claude/projects/), with
everything the session and the graders read: on the direct route, the names. The tool lists the
transcripts of this task, found as tools/espacio.py finds them (the sessions started in this task
folder, and the sessions started in the workspace that worked on this task), with the commands that
delete them. comprobar_omisiones.py needs them to check the graders' reading, so they go only after
hand-back. --borrar-registros deletes them; close Claude Code first, since the running session's
own transcript is among them. The transcripts of other tasks are not touched, nor Claude Code's
memory folder.

Every path it deletes, or would delete, is printed. It does not know where the Moodle download or
the e-mailed submissions were unzipped: delete those by hand.
"""
import argparse
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
import espacio  # noqa: E402

TOP_DIRS = ("anonimizadas", "lectura", "lectura2")
SESSION = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(\.jsonl)?$")


def count_files(path):
    return sum(len(fs) for _, _, fs in os.walk(path))


def derived(ps, keep_json):
    """[(path relative to the task folder, is a folder)] of what goes."""
    out = [(d, True) for d in TOP_DIRS if os.path.isdir(os.path.join(ps, d))]
    corr = os.path.join(ps, "correccion")
    if not os.path.isdir(corr):
        return out
    for root, dirs, files in os.walk(corr):
        rel = os.path.relpath(root, ps)
        for d in sorted(dirs):
            if d in ("recortes", "prechequeo") or (d.startswith("backup_") and not keep_json):
                out.append((os.path.join(rel, d), True))
        dirs[:] = [d for d in dirs if (os.path.join(rel, d), True) not in out]
        for f in sorted(files):
            low = f.lower()
            if (low.endswith((".png", ".jpg", ".jpeg")) or low.endswith("_comentado.pdf")
                    or (root == corr and f in ("similitud.json", "similitud.md"))
                    or (re.fullmatch(r"G\d{2,}\.json", f) and not keep_json)):
                out.append((os.path.join(rel, f), False))
    return out


def task_text(ps):
    """The strings that show a transcript worked on this task."""
    here = os.path.abspath(ps)
    name = os.path.basename(here)
    return {here, os.path.realpath(here), "tareas/%s" % name, "tareas\\%s" % name, "tareas\\\\%s" % name}


def mentions(path, needles):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if any(n in line for n in needles):
                    return True
    except OSError:
        pass
    return False


def transcripts(ps):
    """[(path, why)] of this task's session files in Claude Code's log folders."""
    here = os.path.abspath(ps)
    needles = task_text(ps)
    out = []
    base = os.path.join(os.path.expanduser("~"), ".claude", "projects")
    ws = espacio._slug_dir(base, espacio.WORKSPACE, os.listdir(base)) if os.path.isdir(base) else None
    for d in espacio.log_dirs(ps):
        own = ws is None or not espacio.same(d, ws)
        for n in sorted(os.listdir(d)):
            if not SESSION.match(n):
                continue
            p = os.path.join(d, n)
            uid = n[:-6] if n.endswith(".jsonl") else n
            if own:
                out.append((p, "session started in the task folder"))
                continue
            main = os.path.join(d, uid + ".jsonl")
            sess = os.path.join(d, uid)
            if mentions(main, needles) or (os.path.isdir(sess) and espacio.mentions(sess, here)):
                out.append((p, "workspace session that worked on this task"))
    return out


def delete_cmd(path):
    if os.name == "nt":
        return ('rmdir /s /q "%s"' if os.path.isdir(path) else 'del "%s"') % path
    return 'rm -rf "%s"' % path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 usage="python -I ../../tools/limpieza.py . [--borrar] [--borrar-registros] "
                                       "[--forzar] [--conservar-json]")
    ap.add_argument("carpeta")
    ap.add_argument("--borrar", action="store_true")
    ap.add_argument("--borrar-registros", action="store_true")
    ap.add_argument("--forzar", action="store_true")
    ap.add_argument("--conservar-json", action="store_true")
    a = ap.parse_args()
    ps = a.carpeta
    if not os.path.exists(os.path.join(ps, "rubrica.json")) and not os.path.isdir(os.path.join(ps, "anonimizadas")):
        sys.exit("this is not a task folder: run it from tareas/<name>, with . as the folder")
    ready = os.path.isfile(os.path.join(ps, "final", "moodle", "calificaciones.csv"))
    acting = a.borrar or a.borrar_registros
    if not ready:
        print("final/moodle/ has no upload ready (moodle.py --write has not run).")
        if acting and not a.forzar:
            sys.exit("Nothing deleted: hand the grades back first, or add --forzar if they went back another way")
    items = derived(ps, a.conservar_json)
    print("\nDerived copies (%s):" % ("deleting" if a.borrar else "would delete, with --borrar"))
    for rel, is_dir in items:
        full = os.path.join(ps, rel)
        print("  %s%s" % (rel + (os.sep if is_dir else ""), " (%d files)" % count_files(full) if is_dir else ""))
        if a.borrar:
            shutil.rmtree(full) if is_dir else os.remove(full)
    if not items:
        print("  none")
    gone = {os.path.normcase(os.path.join(ps, rel)) for rel, _ in items}
    corr = os.path.join(ps, "correccion")
    kept = sorted(x + ("/" if os.path.isdir(os.path.join(corr, x)) else "") for x in
                  (os.listdir(corr) if os.path.isdir(corr) else [])
                  if os.path.normcase(os.path.join(corr, x)) not in gone)
    print("Kept in correccion/: %s" % (", ".join(kept) if kept else "nothing"))
    logs = transcripts(ps)
    print("\nClaude Code transcripts of this task (%s):" % ("deleting" if a.borrar_registros else
                                                          "would delete, with --borrar-registros"))
    for p, why in logs:
        print("  %s  (%s)" % (p, why))
        if a.borrar_registros:
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    if not logs:
        print("  none found")
    elif not a.borrar_registros:
        print("comprobar_omisiones.py reads them, so delete them only after hand-back. Close Claude Code first "
              "(the running session's own transcript is among them), then, from a terminal, this tool with "
              "--borrar-registros, or these commands:")
        for p, _ in logs:
            print("  " + delete_cmd(p))
    print("\nAlso delete by hand the unzipped Moodle download and any e-mailed submissions outside the workspace.")
    if not acting:
        print("Dry run: nothing deleted. Add --borrar (and --borrar-registros) to delete.")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:      # no path, no traceback: they could hold a student's name
        if os.environ.get("CORRECCION_DEBUG") == "1":
            raise
        sys.exit("limpieza.py failed: %s (CORRECCION_DEBUG=1 shows the details)" % type(e).__name__)
