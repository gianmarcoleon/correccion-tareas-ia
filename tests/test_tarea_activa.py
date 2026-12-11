"""The privacy hook keeps a session inside the active task (tools/guardia.py, .tarea_activa).

Builds an invented workspace in a temporary folder: two task folders, no student data.
Run: python -I tests/test_tarea_activa.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), "tools")
fails = []


def check(what, ok):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        fails.append(what)


ws = tempfile.mkdtemp(prefix="ws_activa_")
try:
    shutil.copytree(TOOLS, os.path.join(ws, "tools"))
    for t in ("Tarea 1", "Tarea 2"):
        os.makedirs(os.path.join(ws, "tareas", t, "correccion"))
        open(os.path.join(ws, "tareas", t, "politicas.md"), "w").write("# x\n")
    env = dict(os.environ, CLAUDE_PROJECT_DIR=ws)

    def hook(tool, **inp):
        data = json.dumps({"tool_name": tool, "tool_input": inp, "cwd": ws})
        r = subprocess.run([sys.executable, "-I", os.path.join(ws, "tools", "guardia.py")], input=data,
                           capture_output=True, text=True, env=env)
        return r.returncode

    f1 = os.path.join(ws, "tareas", "Tarea 1", "correccion", "notas.csv")
    f2 = os.path.join(ws, "tareas", "Tarea 2", "correccion", "notas.csv")
    check("no active task: a task file is refused", hook("Read", file_path=f1) == 2)
    check("no active task: politicas.md may be read", hook("Read", file_path=os.path.join(
        ws, "tareas", "Tarea 2", "politicas.md")) == 0)
    check("no active task: arranque.py may run in a task",
          hook("Bash", command='cd "tareas/Tarea 1" && python -I ../../tools/arranque.py .') == 0)
    open(os.path.join(ws, ".tarea_activa"), "w").write("Tarea 1\n")
    check("active task: its own file is read", hook("Read", file_path=f1) == 0)
    check("active task: its own file is written", hook("Write", file_path=f1, content="x") == 0)
    check("active task: another task's file is refused", hook("Read", file_path=f2) == 2)
    check("active task: editing another task's file is refused", hook("Edit", file_path=f2) == 2)
    check("active task: another task's politicas.md may be read",
          hook("Read", file_path=os.path.join(ws, "tareas", "Tarea 2", "politicas.md")) == 0)
    check("active task: names compared without case", hook("Read", file_path=f1.replace("Tarea 1", "tarea 1")) == 0)
    check("Bash in the active task", hook("Bash", command='cd "tareas/Tarea 1" && python -I ../../tools/estado.py .') == 0)
    check("Bash into another task is refused", hook("Bash", command='cd "tareas/Tarea 2" && cat rubrica.json') == 2)
    check("Bash naming another task's file is refused", hook("Bash", command='cat "tareas/Tarea 2/rubrica.json"') == 2)
    check("arranque.py in another task switches (allowed)",
          hook("Bash", command='cd "tareas/Tarea 2" && python -I ../../tools/arranque.py .') == 0)
    check("nueva_tarea.py --decisiones of another task is allowed",
          hook("Bash", command='python -I tools/nueva_tarea.py --decisiones "Tarea 2"') == 0)
    check("a file outside tareas/ is not affected", hook("Read", file_path=os.path.join(ws, "tools", "guardia.py")) == 0)
    sys.path.insert(0, os.path.join(ws, "tools"))
    import espacio
    espacio.set_active(os.path.join(ws, "tareas", "Tarea 2"))
    check("espacio.set_active writes the task's name",
          open(os.path.join(ws, ".tarea_activa"), encoding="utf-8").read().strip() == "Tarea 2")
    check("after switching, the old task is refused", hook("Read", file_path=f1) == 2)
finally:
    shutil.rmtree(ws, ignore_errors=True)

print("ALL OK" if not fails else "%d FAILED" % len(fails))
sys.exit(1 if fails else 0)
