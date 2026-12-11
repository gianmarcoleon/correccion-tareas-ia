@AGENTS.md

## Claude Code only

**Start every session with the `corregir` skill** (`.claude/skills/corregir/SKILL.md`), before
anything else, also when the user only says hello, "empezar" or "continuar". The user may also
type `/corregir`. It asks which assignment, sets up or resumes its task folder, and hands over to
`GRADING_GUIDE.md`.

Ask the user every question with the AskUserQuestion tool, as the skill says: every decision the
guide marks **TA**, and, when `politicas.md` says doubts are answered on screen, every case and
flag, with its page crop and the grader's proposal as the recommended option. Copying and AI
proposals have no recommended option.

`.claude/settings.json` blocks your file tools from `entregas/`, `estudiantes/` and `final/` in
every task folder, and blocks any shell command that names `entregas`, `estudiantes` or `final/`.
Its hook, `tools/guardia.py`, also blocks recursive listings and searches (`find`, `du`, `tree`,
`ls -R`, `grep -r`…), globs into `tareas/`, and the Glob and Grep tools inside it. It also keeps the
session on one task: `arranque.py` records the active task in `.tarea_activa`, and the hook then
refuses Read, Edit, Write and shell commands in any other task's folder (another task's
`politicas.md` may be read). To work on another task, run `arranque.py` inside it. When it blocks
a command, do not look for another way to run it: use exact paths, or the tool the guide names.
Both work only when this folder, the workspace, is the session's working directory. If the session
started anywhere else (inside `tareas/<name>/`, or in a folder above the workspace), stop and ask
the user to open the workspace folder itself.

Never ask for access to a folder outside the workspace (no `/add-dir`, no extra working
directories), and never read a path outside it with your own tools. The folders the user names for
`--from`, and the other task folder for `--con`, go to the tools as arguments only. If a step seems
to need another folder, the path is wrong: rebuild it from the workspace's absolute path and the
task's name.
