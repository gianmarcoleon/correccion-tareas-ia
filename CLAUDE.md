@AGENTS.md

## Claude Code only

**Start every session with the `corregir` skill** (`.claude/skills/corregir/SKILL.md`), before
anything else, also when the user only says hello, "empezar" or "continuar". The user may also
type `/corregir`. It asks which assignment, sets up or resumes its task folder, and hands over to
`GRADING_GUIDE.md`.

Ask the user every question with the AskUserQuestion tool, as the skill says: every decision the
guide marks **TA**, and, when `politicas.md` says doubts are answered on screen, every case and
flag, with the grader's proposal as the recommended option.

`.claude/settings.json` blocks your file tools from `entregas/`, `estudiantes/` and `final/` in
every task folder, and blocks any shell command that names `entregas`, `estudiantes` or `final/`.
It works only when this folder, the workspace, is the session's working directory. If the session
started anywhere else (inside `tareas/<name>/`, or in a folder above the workspace), stop and ask
the user to open the workspace folder itself.

Never ask for access to a folder outside the workspace (no `/add-dir`, no extra working
directories), and never read a path outside it with your own tools. The folders the user names for
`--from`, and the other task folder for `--con`, go to the tools as arguments only. If a step seems
to need another folder, the path is wrong: rebuild it from the workspace's absolute path and the
task's name.
