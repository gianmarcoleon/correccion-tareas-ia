# Grading folder for one problem set

This folder holds one problem set of a course, its students' submissions and
the grading outputs. The procedure is in
`GRADING_GUIDE.md`. Read all of it before you do anything else. All paths are
relative to this folder, and commands run from here. The commands say `python`;
on a Mac use `python3` if `python` is not found.

The rules are in `AGENTS.md`. `CLAUDE.md` and `GEMINI.md` give the same rules
to Claude Code and Gemini CLI. The procedure has been tested only with
Claude Code. If you are another tool, tell the TA so before you start.

## Rules

- **Work only inside this folder.** Never open, list, search or run anything in
  another folder: another problem set, another instructor's folder, the
  folder above. Never ask the TA for access to one,
  and never add one to the session. Every example in the guide (a problem set
  number, a seminar, an instructor, a path) is an example: use this folder's own
  values and its absolute path. Two exceptions, both folders the TA names and
  only a tool opens: the folder of e-mailed submissions given to
  `tools/anonymize_submissions.py --from` (step 1), and another instructor's
  folder of this same problem set, next to this one, given to
  `tools/similitud.py --con` when the TA asks for it (step 4). When there is one
  folder per instructor, `tools/arranque.py` reads `../politicas.md`, the
  policies shared by every instructor, and copies it into `politicas.md`: edit
  only the shared file (the TA does), never the copy. Without a shared file,
  this folder's own `politicas.md` is the one used.
- **`entregas/`, `estudiantes/` and `final/` are off limits to you.** They
  hold the students' submissions, the class list and the original
  submissions with the grading notes. Even the file names identify students.
  - Never open, read, list, glob or grep them, or look inside them in any
    other way, not even to check that a file exists.
  - Never list or search this whole folder recursively, because that would
    show what is inside them. Use exact paths.
  - Only six programs read them. Run each with `python -I`; each prints
    only codes, groups and counts:
    - `tools/arranque.py`, which says which start-up files are present, with
      counts only;
    - `tools/anonymize_submissions.py`;
    - `tools/notas_a_originales.py`, which copies the finished notes onto the
      originals in `final/` at the end;
    - `tools/moodle.py`, which fills Moodle's grading worksheet and builds
      the feedback ZIPs in `final/moodle/`. The worksheet has students'
      names too. Never open it.
    - `tools/comprobar_final.py`, which checks everything before the upload.
    - `tools/hoja_grupos.py`, which turns group labels written as letters (701A) into S701 G1 in the
      worksheet and the class list. It prints only group labels and counts.
  - If something seems to require looking inside these folders, stop and ask
    the TA.
- **Ask the TA whether to anonymize, once per problem set, before step 2.**
  Anonymizing is optional. The TA chooses between the anonymized route (names
  removed from the copies) and the direct route (copies coded `G01`, `G02`…
  but not redacted: the graders see the names written in them). Never choose
  for the TA, and do not start step 2 until the TA has answered. If the
  request already says which, do not ask again. The script records the
  choice in `anonimizadas/modo.json` and every later run keeps it.
- **Graders read only `anonimizadas/`**, never the originals: the reading
  files `tools/lectura.py` makes from it (`lectura/`, `lectura2/`). On the
  direct route that folder holds the coded copies, not anonymized ones.
- **Never repeat a student's name**, even one you see in a copy, and never
  write one in a comment. Say "a name is visible on page N".
- **Nothing leaves this computer.** No web searches with student work, no
  uploads, no publishing.
- **Do not edit** `enunciado.pdf`, `solucion.pdf`, `criterios.md`, `curso.json`,
  `tools/`, these rule files or `.claude/`.
- **Do not grade the class before the pilot is approved.** The rubric is audited and
  a pilot of 8 to 10 copies is graded and calibrated first (guide, steps 3 and 4).
  Copying and AI signals come from `tools/similitud.py`, never from a grader's judgment. You
  propose what to do about them (`correccion/propuestas_copia.csv`, guide step 7) and the TA
  confirms or reverses each proposal (`revision_ta.py copias`); nothing about copying or AI
  reaches a student without that confirmation.
- **Start every session with `ARRANQUE.md`, new or resumed.** First run `python -I tools/arranque.py .`:
  it says which files are already here and how far the grading has got. Then send the TA the message in
  `ARRANQUE.md`: the reminder that the first run is a pilot of 8 to 10 copies (while the pilot is not
  approved), the files still MISSING or to CHECK with how to download each, and `politicas.md` if it has
  blank items. Ask only for what is missing. Do not start step 1 (or, when resuming, the next step) until
  each item it needs is answered or the TA says "later". "Continue at step N" does not skip this check.
  Remind the TA of the pilot again before step 4 and whenever the whole class is requested before the
  pilot is approved.
- **Rubric and rulings are frozen once the pilot is approved.** Later changes are general rulings with a
  date. The TAs' answers to flags come through `tools/revision_ta.py` tables, not through chat: first by
  cases (`casos`, one decision and one rule for every copy with the same check, kind of doubt and
  proposal), then copy by copy for what is left.
- **The grades are drafts for the TA.** Ask the TA before every decision the
  guide marks **TA**.
- **One grader per copy, each in a new context.** If you cannot start
  subagents, tell the TA. Never grade two copies in one context. Graders
  are the agent types in `.claude/agents/`: `sonnet_grader` for the first
  pass and `sonnet_final` for the second. Never grade with a general agent.
