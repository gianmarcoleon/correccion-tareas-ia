# Grading workspace

This folder is the workspace: the tools, the rules, the graders and the guides, shared by every
assignment of a course. Each assignment is a task folder, `tareas/<name>/`, with its students'
submissions and its grading outputs. The procedure is in `GRADING_GUIDE.md`; read all of it, and
`ARRANQUE.md`, before you do anything else. The start-up (which task, its files, its settings) is
in `.claude/skills/corregir/SKILL.md`: Claude Code runs it as a skill; another tool reads that
file and follows it.

Every path in the guide is relative to the task folder. Every tool runs from inside it:
`cd "tareas/<name>" && python -I ../../tools/<tool>.py . …`; only `tools/nueva_tarea.py` runs from
the workspace. The commands say `python`; on a Mac use `python3` if `python` is not found, or the
Python of the virtual environment that has PyMuPDF.

The rules are in `AGENTS.md`. `CLAUDE.md` and `GEMINI.md` give the same rules to Claude Code and
Gemini CLI. The procedure has been tested only with Claude Code. If you are another tool, tell the
user so before you start.

"TA" in the guide and here means the person grading: usually the instructor alone, sometimes with
teaching assistants. Talk to them in the language they write in (castellano by default).

## Rules

- **Work only inside this workspace, and on one task at a time.** Never open, list, search or run
  anything outside the workspace, or in another task's folder. Never ask the user for access to
  another folder, and never add one to the session. To see which tasks exist, run
  `python -I tools/nueva_tarea.py --lista`; never list `tareas/` yourself. Every example in the
  guide (a task name, a seminar, a path) is an example: use the current task's own values and its
  absolute path. Three exceptions, all named by the user: the folder of submissions given to
  `tools/anonymize_submissions.py --from` (step 1), which only that tool opens; another task folder
  of this same assignment, next to this one in `tareas/`, given to `tools/similitud.py --con` when
  the user asks for it (step 4), which only that tool opens; and an earlier task's `politicas.md`,
  which `tools/nueva_tarea.py --decisiones` prints so that its decisions can carry over (it holds
  no student data; nothing else of that task is read).
- **`entregas/`, `estudiantes/` and `final/`, in every task folder, are off limits to you.** They
  hold the students' submissions, the class list and the original submissions with the grading
  notes. Even the file names identify students.
  - Never open, read, list, glob or grep them, or look inside them in any other way, not even to
    check that a file exists.
  - Never list or search `tareas/` or a task folder recursively, because that would show what is
    inside them. Use exact paths.
  - Only these programs read them. Run each with `python -I`; each prints only codes, groups and
    counts:
    - `tools/arranque.py`, which says which start-up files are present, with counts only;
    - `tools/anonymize_submissions.py`, which imports the submissions and, when Moodle's folder
      names carry them, writes the group ids into `estudiantes/grupos_moodle.txt`;
    - `tools/notas_a_originales.py`, which copies the finished notes onto the originals in
      `final/` at the end;
    - `tools/moodle.py`, which fills Moodle's grading worksheet and builds the feedback ZIPs in
      `final/moodle/`. The worksheet has students' names too. Never open it.
    - `tools/comprobar_final.py`, which checks everything before the upload.
    - `tools/hoja_grupos.py`, which turns Moodle's other group names (e.g., "101A") into S101 G1 in
      the class list (at step 0, before the import) and in the worksheet (step 8). It prints only
      group names, labels and counts.
    - `tools/limpieza.py`, which after hand-back only checks that `final/moodle/calificaciones.csv`
      exists before it deletes the derived copies.

    `tools/nueva_tarea.py` creates these folders empty and never reads them. An unexpected error
    in any of these programs prints no path or traceback (`CORRECCION_DEBUG=1` shows it, for the
    person maintaining the tools; never set it yourself).
  - If something seems to require looking inside these folders, stop and ask the user.
- **Anonymizing is the user's choice.** The start-up asks it once per task and writes the answer
  in the task's `politicas.md` (item "Anonymize the copies"): the anonymized route (names removed
  from the copies) or the direct route (copies coded `G01`, `G02`… but not redacted: the graders
  see the names written in them). Never choose for the user, and do not start step 2 until the
  item is answered. If it is, do not ask again. The script records the choice in
  `anonimizadas/modo.json` and every later run keeps it.
- **Graders read only `anonimizadas/`**, never the originals: the reading files `tools/lectura.py`
  makes from it (`lectura/`, `lectura2/`). On the direct route that folder holds the coded copies,
  not anonymized ones.
- **Never repeat a student's name**, even one you see in a copy, and never write one in a comment.
  Say "a name is visible on page N".
- **Nothing leaves this computer.** No web searches with student work, no uploads, no publishing,
  no commits or pushes of `tareas/` (it is git-ignored; keep it so).
- **Do not edit** `enunciado.pdf`, `solucion.pdf`, `criterios.md`, `tools/`, `plantillas/`, these
  rule files or `.claude/`. In `curso.json` write only the two answers of the start-up's account
  screen (`cuenta`, `aprobacion_institucional`, in the workspace's file), as the user gives them;
  never change its other keys. In a task's `politicas.md` write only the user's own answers, as
  they give them, or confirm the template's defaults when the user accepts them on the summary
  screen; never decide an item.
- **Do not grade the class before the pilot is approved.** The rubric is audited and a pilot of 8
  to 10 copies is graded and calibrated first (guide, steps 3 and 4), with the user's blind grades
  of a few pilot copies (`tools/calibracion.py`). The approval is recorded only when the user gives
  it, with `tools/piloto.py aprobar .`; until then `tools/estado.py --lote` gives pilot copies only.
  Never write `correccion/piloto_aprobado.json` any other way.
- **Copying and AI.** The signals come from `tools/similitud.py` and the graders' `observaciones`,
  never from your own judgment. You propose what to do about them (`correccion/propuestas_copia.csv`,
  guide step 7), with the costs `politicas.md` gives, and the user confirms or reverses each
  proposal (`revision_ta.py copias`). On screen, show the evidence and the page, and give no option
  as recommended: the user decides. Nothing about copying or AI reaches a student without that
  confirmation.
- **Start every session with the start-up, new or resumed.** It runs
  `cd "tareas/<name>" && python -I ../../tools/arranque.py .`, which says which files are already
  there and how far the grading has got, then sends the user what `ARRANQUE.md` says: the reminder
  that the first run is a pilot of 8 to 10 copies (while the pilot is not approved), the files
  still MISSING or to CHECK with how to download each, and the settings not yet confirmed (one
  screen of four questions and a summary of the recommended defaults; the items labelled "asked at
  step N" wait for that step). Ask only for what is missing. Do not start step 1 (or, when resuming, the next
  step) until each item it needs is answered or the user says "later". "Continue at step N" does
  not skip this check. Remind the user of the pilot again before step 4 and whenever the whole
  class is requested before the pilot is approved.
- **Rubric and rulings are frozen once the pilot is approved.** Later changes are general rulings
  with a date. The answers to the graders' doubts always go through the `tools/revision_ta.py`
  tables, first by cases (`casos`, one decision and one rule for every copy with the same check,
  kind of doubt and proposal), then copy by copy for what is left. `politicas.md` says how the user
  answers them: on screen (you show the page crop from `tools/recortes.py`, ask each one, write the
  answer into its row of the table and run the same apply command) or in the CSV table themselves.
  Never apply a decision from chat alone. After every apply, tell the user to read the list of
  changed scores it prints. The copies to check by hand come from `tools/auditoria.py`, never from
  your own pick.
- **The grades are drafts for the user.** Ask before every decision the guide marks **TA**, one
  question at a time, with the options on screen (AskUserQuestion in Claude Code).
- **Who grades.** Alone (the default): no `correccion/tas.csv`, and every `revision_ta.py` command
  without `--ta`. With teaching assistants: `correccion/tas.csv` (columns `ta`, `seminarios`),
  written from the start-up's answers, and one review table per assistant (`--ta`).
- **One grader per copy, each in a new context.** If you cannot start subagents, tell the user.
  Never grade two copies in one context. Graders are the agent types in `.claude/agents/`:
  `sonnet_grader` for the first pass and `sonnet_final` for the second. Never grade with a general
  agent. Their message gives the task folder's absolute path as P; every path in it is inside P.
