"""Changes what a failure code is worth, or merges two codes, in every graded copy at once.

Usage, from the task folder (tareas/<name>) (dry run unless --aplicar):
  python -I ../../tools/recalibrar.py . <check> <fallo> --puntos 0.5            the code now scores 0.5
  python -I ../../tools/recalibrar.py . <check> <fallo> --a <otro_fallo>        copies with <fallo> now carry <otro_fallo>
  python -I ../../tools/recalibrar.py . <check> <fallo> --texto "New comment."  new text for the code
  options: --dir <folder>   the graders' JSON files (default correccion/pasada1)
           --aplicar        write the changes (a backup goes to correccion/backup_recalibrar_<time>/)

This is how a ruling from the calibration ("a wrong sign costs 0.5, not 1") reaches the
copies already graded without grading them again: the code's value changes in the rubric
and in each JSON that carries the code; the comment follows because finish_grading.py
builds it from the rubric's bank. Then run finish_grading.py again. A copy graded with
OTRO, or by a grader that did not use the code, is not touched: use the report of
finish_grading.py (resumen.md) to find those.
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    args = sys.argv[1:]
    if len(args) < 3 or args[0] in ("-h", "--help"):
        sys.exit(__doc__)
    P, check, code = Path(args[0]), args[1], args[2]
    opts, rest = {}, args[3:]
    folder, apply_ = P / "correccion" / "pasada1", False
    while rest:
        a = rest.pop(0)
        if a == "--aplicar":
            apply_ = True
        elif a == "--dir":
            folder = Path(rest.pop(0))
        elif a in ("--puntos", "--a", "--texto"):
            if not rest:
                sys.exit("%s needs a value (see --help)" % a)
            opts[a] = rest.pop(0)
        else:
            sys.exit("unknown option or extra word: %s. Nothing done (see --help)" % a)
    if not opts:
        sys.exit("Give --puntos, --a or --texto.")
    rpath = P / "rubrica.json"
    rubric = json.loads(rpath.read_text(encoding="utf-8"))
    spec = next((c for b in rubric["bloques"] for c in b["checks"] if c["id"] == check), None)
    if spec is None or code not in (spec.get("fallos") or {}):
        sys.exit("The rubric has no code %s for check %s." % (code, check))
    bank = spec["fallos"]
    new_points = None
    if "--puntos" in opts:
        new_points = float(opts["--puntos"])
        new_points = int(new_points) if new_points.is_integer() else new_points
        if new_points not in spec["valores"]:
            sys.exit("%s is not an allowed value for %s: %s" % (new_points, check, spec["valores"]))
    target = opts.get("--a")
    if target:
        if target not in bank:
            sys.exit("The rubric has no code %s for check %s." % (target, check))
        new_points = spec["max"] if target == "OK" else bank[target]["puntos"]
    files = sorted(folder.glob("G*.json"))
    hits = []
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        for c in d["checks"]:
            if c["id"] == check and c.get("fallo") == code:
                hits.append((f, d, c))
    print("%d of %d copies carry %s on %s: %s" % (len(hits), len(files), code, check, " ".join(f.stem for f, _, _ in hits)))
    for f, _, c in hits:
        after = new_points if new_points is not None else c["puntos"]
        if after != c["puntos"] or target:
            print("  %s: %s -> %s%s" % (f.stem, c["puntos"], after, " and fallo %s" % target if target else ""))
    if not apply_:
        print("Dry run: nothing written. Add --aplicar.")
        return
    backup = P / "correccion" / ("backup_recalibrar_" + time.strftime("%Y%m%d_%H%M%S"))
    backup.mkdir(parents=True)
    shutil.copy2(rpath, backup / "rubrica.json")
    for f, _, _ in hits:
        shutil.copy2(f, backup / f.name)
    if "--texto" in opts:
        bank[code]["texto"] = opts["--texto"]
    if new_points is not None and not target:
        bank[code]["puntos"] = new_points
    dump(rpath, rubric)
    for f, d, c in hits:
        if new_points is not None:
            c["puntos"] = new_points
        if target:
            c["fallo"] = target
        dump(f, d)
    for f in files:       # only the value of a code changed: the other copies are not out of date
        os.utime(f)
    print("Done (backup in %s). Run finish_grading.py again." % backup)


if __name__ == "__main__":
    main()
