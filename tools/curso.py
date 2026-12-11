"""
Course settings and Moodle column titles, shared by the tools.

    cd "tareas/<name>" && python -I ../../tools/curso.py .     prints the settings in force there

curso.json holds what changes from one course or institution to another. The workspace's own
curso.json (next to GRADING_GUIDE.md) is the default for every task; a task folder can have its
own curso.json, which is then used instead (the whole file, not key by key). Every key is
optional; a missing file, or a missing key, gives the default:

    {
      "course_name": null,           free text, shown by arranque.py; used for nothing else
      "student_id_pattern": null,    regex of the institution's student ID, e.g. "u\\d{6}" for
                                     IDs like u123456. The anonymizer removes every word that
                                     matches it whole (case ignored), whether or not the ID is on
                                     the roster. null: no pattern; the roster's own ID numbers and
                                     e-mail addresses are still removed.
      "moodle_zip_limit_mb": 500,    Moodle's upload limit per file, in MB (decimal). moodle.py
                                     keeps each feedback ZIP 4% under it (480 MB for 500).
      "moodle_decimal": null         the decimal separator of the grades moodle.py writes into the
                                     worksheet: "," or ".". null: moodle.py reads it from the
                                     worksheet itself (its grades and maximum grades, else the
                                     language of its column titles: Spanish or Catalan ",",
                                     English "."). A test upload of one group confirms it.
      "cuenta": null,                the Claude account used for grading, as the start-up's
                                     once-per-workspace question records it ("Max",
                                     "institucional", "Pro" or "API"). Used by no tool.
      "aprobacion_institucional": null   whether the university has approved using that account
                                     with students' work ("sí", "no lo sé" or "no"), from the
                                     same question. Used by no tool.
    }

The tools run with "python -I", which leaves the script's own folder off sys.path, so each tool
that imports this module first adds tools/ to sys.path itself.

Moodle column titles. The tools were tested with Moodle in Spanish. Moodle in English writes the
same exports with English titles; those are accepted as aliases (COLUMNS below), but that route
has not been tested on a real course. column() finds the title a file really uses, so a file is
always written back with its own original headers.
"""
import json
import os
import re
import sys

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the folder that holds tools/
DEFAULTS = {"course_name": None, "student_id_pattern": None, "moodle_zip_limit_mb": 500, "moodle_decimal": None,
            "cuenta": None, "aprobacion_institucional": None}
MARGIN = 0.96                       # 480 MB for Moodle's 500 MB: the margin the tools always kept

# Spanish title (what the tools were tested with) -> English titles Moodle uses for the same column.
COLUMNS = {
    # participants list (Participantes / Participants, downloaded as CSV)
    "Nombre": ["First name"],
    "Apellido(s)": ["Last name", "Surname"],
    "Grupos": ["Groups"],
    "Número de ID": ["ID number"],
    "Dirección de correo": ["Email address"],
    # offline grading worksheet (Descargar hoja de calificaciones / Download grading worksheet)
    "Identificador": ["Identifier"],
    "Nombre completo": ["Full name"],
    "Estado": ["Status"],
    "Grupo": ["Group"],
    "Calificación": ["Grade"],
    "Calificación máxima": ["Maximum Grade"],
    "La calificación puede ser cambiada": ["Grade can be changed"],
    "Última modificación (entrega)": ["Last modified (submission)"],
    "Última modificación (calificación)": ["Last modified (grade)"],
}

# Words of the worksheet's Estado / Status column that mean a late submission.
LATE = re.compile(r"retrasad|\blate\b", re.IGNORECASE)
# Values of "La calificación puede ser cambiada" / "Grade can be changed" that mean yes.
YES = ("sí", "si", "yes")


def _key(title):
    return re.sub(r"\s+", " ", (title or "").strip().lstrip("﻿")).lower()


def column(header, name):
    """The title in this header for the column Moodle calls `name` in Spanish (or one of its
    English aliases), exactly as the file writes it; None if the file has none of them."""
    want = {_key(t) for t in [name] + COLUMNS.get(name, [])}
    for title in header:
        if _key(title) in want:
            return title
    return None


def missing(header, names):
    """The Spanish names, among `names`, of the columns this header lacks in either language."""
    return [n for n in names if column(header, n) is None]


def described(names):
    """'Nombre (First name), Grupos (Groups)': a column named in both languages, for messages."""
    return ", ".join("%s (%s)" % (n, " / ".join(COLUMNS[n])) if COLUMNS.get(n) else n for n in names)


def source(ps, workspace=None):
    """The curso.json in force for the task folder `ps`: its own, else the workspace's; None if
    neither exists."""
    for folder in (ps, workspace or WORKSPACE):
        path = os.path.join(folder, "curso.json")
        if os.path.exists(path):
            return path
    return None


def load(ps, workspace=None):
    """The settings of the curso.json in force for the task folder `ps` (its own, else the
    workspace's), with the defaults for what it leaves out. Stops with a clear message if the
    file is not valid JSON or a value has the wrong type."""
    cfg = dict(DEFAULTS)
    path = source(ps, workspace)
    if not path:
        return cfg
    try:
        with open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
    except ValueError as e:
        sys.exit("%s is not valid JSON (line %s): fix it or delete it to use the defaults"
                 % (path, getattr(e, "lineno", "?")))
    if not isinstance(data, dict):
        sys.exit("curso.json must be one JSON object, {\"key\": value, ...}")
    unknown = sorted(k for k in data if k not in DEFAULTS and not k.startswith("_"))
    if unknown:
        print("curso.json: unknown key(s) ignored: %s" % ", ".join(unknown))
    for k in DEFAULTS:
        if data.get(k) is not None:
            cfg[k] = data[k]
    for k in ("course_name", "cuenta", "aprobacion_institucional"):
        if cfg[k] is not None and not isinstance(cfg[k], str):
            sys.exit("curso.json: %s must be text or null" % k)
    if cfg["student_id_pattern"] is not None:
        if not isinstance(cfg["student_id_pattern"], str) or not cfg["student_id_pattern"].strip():
            sys.exit("curso.json: student_id_pattern must be a regular expression in quotes, or null")
        try:
            re.compile(cfg["student_id_pattern"])
        except re.error as e:
            sys.exit("curso.json: student_id_pattern is not a valid regular expression (%s)" % e)
    lim = cfg["moodle_zip_limit_mb"]
    if isinstance(lim, bool) or not isinstance(lim, (int, float)) or lim <= 0:
        sys.exit("curso.json: moodle_zip_limit_mb must be a positive number of MB")
    if cfg["moodle_decimal"] not in (None, ",", "."):
        sys.exit('curso.json: moodle_decimal must be "," or "." (in quotes), or null')
    return cfg


def student_id(cfg):
    """The compiled student_id_pattern (matched whole, case ignored), or None."""
    p = cfg.get("student_id_pattern")
    return re.compile(p, re.IGNORECASE) if p else None


def zip_limit(cfg):
    """(Moodle's limit, the limit the ZIPs are built to), both in bytes."""
    hard = float(cfg.get("moodle_zip_limit_mb") or DEFAULTS["moodle_zip_limit_mb"]) * 1e6
    return hard, hard * MARGIN


if __name__ == "__main__":
    # python -I ../../tools/curso.py <task folder>: the settings in force there. No argument: this help.
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
    else:
        ps = os.path.abspath(sys.argv[1])
        cfg = load(ps)
        src = source(ps)
        print("curso.json: %s" % ("the task's own" if src and os.path.dirname(src) == ps else
                                  "the workspace's (%s)" % src if src else "none found: the defaults"))
        for k in DEFAULTS:
            print("  %-25s %s%s" % (k, json.dumps(cfg[k], ensure_ascii=False), "" if cfg[k] != DEFAULTS[k] else "  (default)"))
        print("  feedback ZIPs built to at most %.0f MB" % (zip_limit(cfg)[1] / 1e6))
