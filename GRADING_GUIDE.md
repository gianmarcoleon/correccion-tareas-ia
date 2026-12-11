# Grading an assignment with AI: the procedure

This guide works for any assignment (problem set, *tarea*) of a course. "TA" in it means the
person grading: usually the instructor alone, sometimes with teaching assistants, each of whom
then reviews the doubts of their own seminars. It has two readers. You, the TA, make the
decisions marked **TA** and review what the AI is unsure about. The AI session you open on the
workspace does the rest. In Claude Code it starts with the start-up questions (the `corregir`
skill, `/corregir`) and then follows this guide; it asks you every decision on screen, with the
options to choose from.

The procedure has been tested only with Claude Code. Codex and Gemini CLI
read the same rules (`AGENTS.md`, `GEMINI.md`), but nobody has tried them
with it. With either, nothing enforces the privacy rules (see Privacy), the
questions come as plain text, and each copy has to be graded in a run of its
own. The calibration and the figures quoted in this guide do not carry over
to another model: test it with its own calibration and a stability check
before you rely on it.

The graders run on Claude Sonnet 5.5 at high effort (set in
`.claude/agents/`). In the course where this was developed, the first problem
sets were graded with Claude Opus 5.5, and a benchmark on 20 copies found the
Sonnet graders as close to the TA-reviewed grades as Opus. Both passes together
cost about $0.45 per copy there, against $1.40–1.60 for Opus (API prices). The
session that coordinates the graders can stay on Opus. Every figure this guide
quotes from "the course where this was developed" comes from that one course;
yours will differ.

**The workspace and the task folders.** You download the template once: that folder is the
workspace, and you always open Claude Code in it. Each assignment is a task folder inside it,
`tareas/<name>/` (`tareas/Tarea 3/`, say), which `tools/nueva_tarea.py` creates. Every path in this
guide is relative to the task folder, and every command runs from inside it:

```
cd "tareas/<name>" && python -I ../../tools/<tool>.py . …
```

The commands below show only the second half (`python -I ../../tools/<tool>.py . …`); the session
always runs them from inside the task folder. Where an example shows an assignment's name, a
seminar or a person, it is only an example: use the current task's. The session works on one task
at a time. It never opens, lists or asks for access to another task's folder or to a folder
outside the workspace.

The commands say `python`. On a Mac, where the command is usually `python3`,
type `python3` instead; everything else is the same on Mac and Windows. If
PyMuPDF is installed in a virtual environment, use that environment's `python`
for every command.

A person reviews every grade before it reaches students.

**How it works, in brief.** The settings and the files are settled once, at
the start (step 0), and most settings carry over to the next assignment. The
rubric is audited and a pilot of 8 to 10 copies is graded and calibrated
before the whole class (steps 3 and 4). Graders mark a failure code per check,
and the comment students read is built from a bank of texts you approved (step
3). Scripts, not graders, check the numbers, the copying and the traces of AI
(step 5). The run goes in waves that can be resumed (step 5). Grades and
commented PDFs go back to students through Moodle (step 8). The tools have
been tested only with Moodle in Spanish.

## The workspace and the task folder

```
workspace/                    the template, downloaded once
├── GRADING_GUIDE.md          this guide
├── ARRANQUE.md               what the session asks for at start-up
├── AGENTS.md                 the rules the session reads first
├── CLAUDE.md, GEMINI.md      the same rules, for Claude Code and Gemini CLI
├── README.md, USER_GUIDE.md, GUIA_USUARIO.md
├── curso.json                course settings, the default for every task (README.md)
├── plantillas/politicas.md   the form of a task's policies, copied into each new task
├── .claude/settings.json     Claude Code refuses to open the private folders of any task
├── .claude/skills/corregir/  the start-up questions (/corregir)
├── .claude/agents/           the graders, sonnet_grader (first pass) and sonnet_final
│                             (second pass)
├── tools/                    nueva_tarea.py, arranque.py, anonymize_submissions.py,
│                             lectura.py, prechequeo.py, similitud.py, piloto.py, estado.py,
│                             recalibrar.py, comprobar_omisiones.py, segunda_pasada.py,
│                             finish_grading.py, revision_ta.py, notas_a_originales.py,
│                             moodle.py, hoja_grupos.py, comprobar_final.py, auditoria.py,
│                             calibracion.py, recortes.py, limpieza.py, medir_tokens.py,
│                             guardia.py (the privacy hook), and curso.py, espacio.py and
│                             tablas.py (shared by the others)
└── tareas/                   one folder per assignment; git-ignored, never committed
    └── <name>/               a task folder:
        ├── enunciado.pdf             the assignment
        ├── solucion.pdf              the official solution
        ├── criterios.md              the grading criteria, as text
        ├── preguntas_core.md         the textbook questions word for word (screenshots in
        │                             preguntas_core/)
        ├── solucion_anterior.pdf     optional: last year's solution, if it circulates
        ├── politicas.md              the task's settings and policies (step 0)
        ├── curso.json                optional: this task's own course settings
        ├── estudiantes/roster.csv    the class roster          (off limits to the AI)
        ├── entregas/                 the students' submissions (off limits to the AI)
        │
        ├── anonimizadas/             made in step 2: the coded copies (without names on route A,
        │                             unchanged on route B), modo.json (which route), grupos.csv,
        │                             and sin_entrega.csv (the groups known to have sent nothing)
        ├── rubrica.json              made in step 3 (with correccion/auditoria.md)
        ├── lectura/, lectura2/       made in steps 4 to 6: the reading files the graders read
        │                             (deleted when grading is over)
        ├── correccion/               made in steps 3 to 7: audit, pilot, pre-check, copy signals,
        │                             grades, annotated PDFs, review tables, report; tas.csv
        │                             (with teaching assistants only); tardias.csv (step 8)
        ├── final/                    made in steps 7 and 8: the originals with the notes, and the
        │                             Moodle uploads (off limits to the AI)
        ├── estudiantes/hoja_calificaciones.csv   step 8: Moodle's grading worksheet
        └── grupos_moodle.txt         step 8, group submissions only: Moodle's group ids
```

| File | Notes |
|---|---|
| `enunciado.pdf`, `solucion.pdf` | Keep these names, so the session finds them. |
| `criterios.md` | The instructor's criteria as plain text. They usually come as a .docx: paste the text into a .md file, or ask the session to convert it. Always use the current .docx, because the criteria get revised. If an older .md is around, the session compares the two and shows you every difference. |
| `preguntas_core.md` | The assignment often cites textbook exercises only by number. Copy their exact wording here, with screenshots in `preguntas_core/`, so the grading checks answers against what the students saw. Where the solution or the criteria ask for more than the question does, the question wins, and the ruling goes in `decisiones.md`. |
| `politicas.md` | Copied from `plantillas/politicas.md` (or from an earlier task, keeping the decisions that carry over) and filled in by the start-up questions. Its last section, "## Esta tarea", is what belongs to this assignment only. |
| `estudiantes/roster.csv` | The participants export from Moodle ("Participantes (Participants)"; `ARRANQUE.md` says how), with the columns Nombre, Apellido(s), Número de ID and Grupos ("S101 G4"). It must include every student whose work you grade. The anonymizer removes only the names it knows: in the course where this was developed, a roster with 95 of the 186 students let names through in 11 copies. The Grupos column is what names every output by group (`S101_G4_comentado.pdf`). |
| `entregas/` | The submissions as downloaded, PDF or .docx. Step 1 brings them in from the folder where you unzipped Moodle's download, and those that came by e-mail from another. |

Before the first assignment, install Claude Code and Python 3 with PyMuPDF
(`pip install pymupdf`). Any version of Claude Code works: the Code tab of the
Claude desktop app, the extension for VS Code or a JetBrains IDE, or the
terminal. You need Word (Windows) or LibreOffice or Word (Mac) only for .docx
submissions. Tesseract OCR is optional:
with it and the data for your students' language (`spa.traineddata` for
Spanish, `cat.traineddata` for Catalan, `eng.traineddata` for English, in the
folder that `TESSDATA_PREFIX` names), the anonymizer also reads typed names
inside images. It runs locally.

Start the session in the workspace itself, never in a task folder or in a
folder above the workspace: a local session on the workspace in the desktop
app, the workspace opened as the folder in an IDE, or `claude` run from inside
it in a terminal. The rules, the start-up questions and the permission block
load only from the folder where the session starts. Never use a cloud session
(Claude Code on the web, or a remote session in the desktop app), because the
files would leave your computer.

## Privacy

Three folders of every task folder are off limits to the AI: `entregas/`,
`estudiantes/` and `final/`. They hold students' names, and so do the names of
the files inside them. The session never opens, lists or searches them. It
never lists or searches `tareas/` or a task folder as a whole either, since that
would show what is inside them; `tools/nueva_tarea.py --lista` gives the tasks'
names and progress instead. Seven programs touch the private folders, and
each prints only codes, groups and counts:

- `tools/arranque.py`, which says which start-up files are in the task folder,
  with counts only (step 0, and at the start of every session);
- `tools/anonymize_submissions.py`, the anonymizer (steps 1 and 2), which also
  writes Moodle's group ids, read from the folder names of the download, to
  `estudiantes/grupos_moodle.txt`;
- `tools/notas_a_originales.py`, which copies the finished notes onto the
  original submissions (end of step 7);
- `tools/moodle.py`, which prepares the upload to Moodle (step 8);
- `tools/hoja_grupos.py`, which rewrites groups named with letters: the class
  list at step 0, the worksheet at step 8;
- `tools/comprobar_final.py`, the check before the upload (step 8);
- `tools/limpieza.py`, the cleanup after hand-back, which of the private
  folders only checks that `final/moodle/calificaciones.csv` exists.

The other tools (`lectura.py`, `prechequeo.py`, `similitud.py`, `piloto.py`, `estado.py`,
`recalibrar.py`, `comprobar_omisiones.py`, `segunda_pasada.py`, `finish_grading.py`,
`revision_ta.py`, `auditoria.py`, `calibracion.py`, `recortes.py`, `medir_tokens.py`) read only
`anonimizadas/`, the rubric and the graders' own files (`medir_tokens.py` and
`comprobar_omisiones.py` also read Claude Code's transcripts of the workspace and of the task
folder, and `limpieza.py` lists and deletes them). `nueva_tarea.py` creates the private folders empty and never
reads them.

The graders read only the copies in `anonimizadas/`, through the reading
files `tools/lectura.py` makes from them. On route A (anonymization, see step
2) the copies have no names, and a grader that still sees one reports "a name
is visible on page N" and never repeats it. On route B (no anonymization) the
copies keep the names and student numbers written in them, which the graders
read like the rest of the copy; they never repeat or write one, and their
comments carry none. Either way `entregas/`, `estudiantes/` and `final/` stay
closed to the AI.

Nothing leaves your computer: no web searches with student work and no
uploads. The workspace may be a git clone, but `tareas/` is git-ignored, so no
student work is ever committed; do not change that, and do not push a copy of
the workspace with its tasks anywhere. Keep the workspace on your computer, out
of synced folders (OneDrive, Dropbox, Google Drive), unless your institution
has approved a shared drive for student work; that is its decision, not the
template's.

### What enforces these rules

The rules in `AGENTS.md`, `CLAUDE.md` and `GEMINI.md` are instructions. The
model follows them, but nothing forces it to. In Claude Code,
`.claude/settings.json` adds a block: Claude cannot open files in the three
folders of any task with its own tools, and it refuses any shell command that
names them. (So a task's name must not contain `entregas`, `estudiantes` or
`final`; `nueva_tarea.py` refuses such names.) A hook wired in the same file,
`tools/guardia.py`, runs before every shell command and every Glob or Grep and
blocks those that would reach the files without naming them: recursive
listings and searches (`find`, `tree`, `ls -R`, `grep -r` and the like), globs
into `tareas/`, and Glob or Grep inside it. It needs `python3` or `python` on
the PATH; if neither is found it cannot run. The block has three limits:

- it applies only when the session starts in the workspace;
- it cannot stop a program the session writes and runs, which is also how the
  seven tools above read the folders; the hook is a second line of defence, not
  a sandbox;
- on Windows, nothing blocks access at the level of the operating system.

**The account.** The coded copies go to the model provider to be graded, and
on route B they keep the names written in them. Personal accounts (Pro, Max)
and institutional ones (Team, Enterprise, Education) come under different data
terms. On a personal account, turn off the use of chats for training; Anthropic
keeps chats longer when it is on, and its privacy policy gives the period. Ask
the university whether it has approved the account for students' work. The
start-up asks both things once per workspace (step 0) and never blocks. This
process uses a lot of tokens: a Pro account will probably not be enough for a
class.

**What stays on the computer.** Grading copies the students' work into several
places of the task folder (the coded copies, the reading files, the page
crops, the graders' files), and Claude Code keeps a transcript of every session
under `~/.claude/projects/`. After hand-back, `tools/limpieza.py` deletes them
(see "After hand-back").

Codex and Gemini CLI have only the rules. Do not use Claude's Cowork mode or
a chat with the folder attached: they can see every subfolder, and their
documentation does not say that they read these rules.

## The steps

You review the AI's work in two rounds: the pilot calibration (step 4) and the
final review (step 7). Before the pilot you also confirm the rubric (step 3).

| Step | Who | Result |
|---|---|---|
| 0. Start-up | session asks, **TA** answers | The task folder, the files (with how to download each), the settings in `politicas.md`, the pilot reminder (`/corregir`, `ARRANQUE.md`) |
| 1. Collect | session | Every submission in `entregas/`, no duplicates |
| 2. Code the copies; anonymize and check them (route A only) | session, then **TA** | Coded copies (without names on route A, unchanged on route B); each copy's seminar group |
| 3. Rubric and audit | session drafts, **TA** confirms | `rubrica.json` (with failure codes, numeric checks and documented cases) and `correccion/auditoria.md`: is the rubric detailed enough, and which questions are cheap or costly to grade |
| 4. Pilot calibration (round 1) | session grades 8 to 10 copies, **TA** grades three blind and rules | `correccion/calibracion/`: your grades against the graders'; `correccion/decisiones.md`: rulings, comment style, calls on single copies; the rubric adjusted; `correccion/piloto_aprobado.json`, which the rest of the class waits for |
| 5. First pass | session | Grades, comments and flags for every copy, in waves; numeric pre-check, copy and AI signals from scripts |
| 6. Second pass | session | Only if needed: the rulings applied to copies already graded |
| 7. Final review (round 2) | **TA** | Flags, copying and AI proposals and the audit list checked, each with its page; notes copied onto the originals |
| 8. Hand back | session prepares, **TA** uploads | Grades and commented PDFs in Moodle |
| After hand-back | session, then **TA** | The copies grading left behind deleted (`limpieza.py`) once the appeal period is over |

### How the TA answers

**Decisions.** Every decision marked **TA** comes as a question on screen (in Claude Code, the
AskUserQuestion tool): two to four options, the one the guide or the evidence supports first and
marked "(Recomendado)", and always a box to write your own answer. One decision per question, in
the language you write in. Nothing marked **TA** is decided without your answer.

**Doubts.** The graders' doubts (the flags) are answered twice: in the pilot (step 4) and in the
final review (step 7). `politicas.md` says how ("How doubts are answered"), and both ways use the
same tables and the same commands, so every answer is in a file, applied by
`tools/revision_ta.py`, with a backup of every changed grade and a line in
`correccion/revision_ta_log.csv`:

- **On screen.** The session runs the export (`revision_ta.py casos`, then `exportar` for what
  is left, and `copias` for copying and AI), reads the table it wrote in `correccion/revision/`,
  and asks you one question per row: the check, the kind of doubt, how many copies, the graders'
  reasons in a sentence, and the options. For a case, the graders' proposal comes first as the
  recommended option (`ok`), then one or two other scores or failure codes of the check, then
  "decide copy by copy" (`copia`); a decision other than `ok` and `copia` comes with a rule for
  next time, which the session drafts from your answer and you confirm (`regla`). For a single
  flag, keeping the grader's score is recommended (`ok`), with other scores or codes, and "later"
  (`dejar`). For a copying or AI proposal: confirm (`ok`), reverse (`no`) or later (blank), with no
  option recommended, since you decide from the evidence; and the message students read for a
  confirmed `COPIA`. Every question shows the page it is about: the session renders it with
  `python -I ../../tools/recortes.py . <code> --pagina N` (or every row of a table at once with
  `--desde-tabla`), into `correccion/recortes/`. On route B the picture shows the names written in
  the copy; the session says so once and never repeats one. It writes each answer into that row's
  cells, changes nothing else in the table, and then runs the same apply command as below.
- **CSV table.** The session runs the same export and tells you the table's path; you fill in the
  columns the step describes in Excel or any spreadsheet, save it, close it, and tell the session,
  which runs the apply command.

The apply commands are `revision_ta.py aplicar-casos`, `aplicar` and `aplicar-copias`. Each checks
every row against the rubric and writes nothing if one row is wrong; the session then asks you
again about the rows it names. After it applies, it prints every score it changed (code, group,
check, old and new): read that list. It also warns when 95% or more of the rows kept the
proposal.

**Alone or with teaching assistants.** Alone, every `revision_ta.py` command runs without `--ta`
and makes one table. With teaching assistants, `correccion/tas.csv` (columns `ta`, `seminarios`,
the seminars separated by `;`) says which seminars each reviews; the session writes it from the
start-up's answers, and each assistant gets their own tables (`--ta "<name>"`; for `casos`, also
`--salida correccion/revision/casos_<name>.csv`, so that one assistant's cases do not overwrite
another's).

### 0. Start-up

In Claude Code the start-up is the `corregir` skill (`.claude/skills/corregir/SKILL.md`), which
the session runs at the start of every session, new or resumed. It asks, in this order:

1. **Which assignment**: a new one or one to continue (from `python -I tools/nueva_tarea.py
   --lista`, run in the workspace). A new one gets its name and, from the second assignment on,
   the offer to keep the decisions of an earlier task (`--decisiones "<earlier task>"` lists them;
   `nueva_tarea.py "<name>" --desde "<earlier task>"` copies every section of its `politicas.md`
   except "## Esta tarea", which starts blank). `nueva_tarea.py "<name>"` creates
   `tareas/<name>/`.
2. **The files**: the session opens the task folder for you (Finder or Explorer), says which file
   goes where and how to get each from Moodle (`ARRANQUE.md`), and asks whether they are in place.
3. **The check**: `python -I ../../tools/arranque.py .`, from inside the task folder, says which
   files are there (OK), missing (MISSING), to look at (CHECK) or needed only later (LATER), and how
   far the grading has got. The session tells you in plain words and asks again until what step 1
   needs is there or you say "later".
   If the class list writes its groups with letters (101A), the check says so, and the session
   converts them now, before the import: `python -I ../../tools/hoja_grupos.py .` prints the
   mapping, you confirm it, and the same command with `--write` rewrites the class list.
4. **The settings**, written into `politicas.md` as you answer. The template already holds the
   recommended answer of most items. On the first task, one screen of four questions: the
   comments' language (castellano, català or English), anonymizing or not, alone or with teaching
   assistants (and then their names and seminars, in chat), and how the comments address the
   students (not asked for English).
5. **A summary** of everything else, in plain words: doubts answered on screen, grades out of 10,
   half the grade for late work, what copying and AI cost (a 0 on that exercise for `COPIA` and
   `COPIA_IA`, a note only for `AVISO_IA`), who decides (you), students without a group (asked each
   time), groups like S101 G1, the comments' style and the general grading rules. "Use these
   values?": yes, or change some, by section. The answer writes the date in the item "Values
   confirmed by the instructor (date)". Until then `arranque.py` says "settings not confirmed yet".

From the second task on, steps 4 and 5 are one question: keep the decisions of the earlier task
(`nueva_tarea.py "<name>" --desde "<earlier task>"`), change some, or start blank.

Once per workspace, the first time only, the start-up also asks which Claude account will be used
(Max, an institutional account of the university, Pro, or API) and whether the university has
approved using it with students' work, and writes the answers in the workspace's `curso.json`
(`cuenta`, `aprobacion_institucional`). With Pro it warns that the tokens will probably run out;
on a consumer plan it recommends turning training off; without an approval it recommends asking
the university's data-protection office first and offers the invented example. It never blocks.

Some items are asked later, at the step that needs them, and stay blank in the template with the
step in their label ("(asked at step 8)"); `arranque.py` counts them apart:

- step 1: individual or group (read from Moodle's download when it can be) and e-mailed
  submissions;
- step 3: the comments' style and the general grading rules, shown again beside the drafted rubric,
  and the rule for graphs, which has no default;
- step 7: the standard message students read about AI, drafted at the first `COPIA_IA` or
  `AVISO_IA` proposal;
- step 8: the deadline and the grace period.

With another tool, the session follows the same file by hand. Either way it does not start step 1
until you have answered each item it needs or said "later". These questions are asked once, at
the start or at their step, not copy by copy: in the course where this was developed, settling them
copy by copy caused most of the back and forth in an earlier problem set.

A resumed session ("continue at step 5") runs `arranque.py` too. It skips what is done, asks only
what is still blank, still asks for anything missing that the next step needs, and repeats the pilot
reminder if the pilot is not approved yet.

### Before step 1: anonymize or not

Anonymizing is optional. The start-up asks you once per task, and the answer
is the item "Anonymize the copies" of `politicas.md` (the session does not ask
again once it is there):

- **Route A, anonymize.** Names, student numbers and e-mail addresses are
  removed from the copies, and you check by eye that none is left (step 2).
  The graders never see who wrote a copy.
- **Route B, do not anonymize.** Each submission gets a code (`G01`, `G02`…)
  and its seminar group, and nothing is removed. The graders read the names
  and student numbers written in the copies. There is no review by eye, no
  review files and no `tapar.csv`, so step 2 is much shorter.

Everything else is the same on both routes: the codes, the key linking each
code to its file, the groups, the coverage and duplicate reports, the rubric,
the grading and the hand-back. The AI never opens `entregas/`, and neither
route lets a grader repeat a name or write one in a comment.

The choice goes to the scripts as `--anonimizar` (route A) or
`--sin-anonimizar` (route B) and is written in `anonimizadas/modo.json`. Every
later run keeps it, and a run with the other flag stops. To change route in a
folder that has copies, run with `--again` (every copy redone, same codes) or
`--all` (new codes); it is worth doing only before the pilot. The folder keeps
the name `anonimizadas/` on route B so that every tool works unchanged.

### 1. Collect

Submissions normally arrive on Moodle, and some come by e-mail. If they
are all in `entregas/` already, skip this step: step 2 checks for duplicates.
Otherwise the session brings them in from the folder where you saved them:

```
python -I ../../tools/anonymize_submissions.py . --from <folder> --dry-run --explain
python -I ../../tools/anonymize_submissions.py . --from <folder> <route>
```

`<route>` is `--anonimizar` or `--sin-anonimizar`, as you chose. The second
command also codes the copies, which is why it needs the route. The first
command changes nothing and does not need one.

**TA, before the second command:** whether the assignment is individual or in
groups, and whether it accepts submissions by e-mail (`politicas.md`, "## Esta
tarea"). If the dry run prints "Moodle group ids in the folder names", the
download is a group assignment and the session writes that without asking. The
import records those ids in `estudiantes/grupos_moodle.txt` for step 8. Files
the tools cannot use (Moodle's online text, `.pages`, `.zip`…) are reported by
group; a group none of whose files could be brought in goes to
`anonimizadas/no_importados.csv`, so it is never taken for a group that sent
nothing. Convert its files to PDF and bring them in with `--from`.

The first command reports which files are already in
`entregas/`, either as the same file or as the same text under another name.
It also reports, by code only, copies that name two or more of the same
roster students. One shared student is almost always a common first name read
twice, so it is not reported. A file with the same name as one already there
but a different size is held back for you to decide.

Before it changes anything, the anonymizer checks the code key against the
files and stops in two cases:

- a code whose copy exists but whose file is no longer in `entregas/`
  (renamed or moved out). A new file with that name would otherwise take the
  code, and the group's notes would land on another group's work. Put the
  file back under its old name, or, if the copy should go, delete
  `anonimizadas/<code>.pdf`;
- with `--from`, files in `entregas/` that have no code yet. Run the
  anonymizer without `--from` first, or move them out.

An incoming file with the name of a file already coded is held back. Many
files share names such as "Tarea.pdf": rename the held one, for example
with its group ("S101G6 Tarea.pdf"), and import it again.

An empty or cut-off file means the download failed. The anonymizer skips
empty files, and a truncated PDF has no `%%EOF` at the end. Ask the group for
the file again.

If a path "does not exist" although the file is there, an accented letter in
its name may be stored in another Unicode form. The session asks you to
rename the file without accents.

### 2. Code the copies; anonymize and check them (route A)

```
python -I ../../tools/anonymize_submissions.py . --anonimizar        # route A
python -I ../../tools/anonymize_submissions.py . --sin-anonimizar    # route B
```

Use the route you chose. Without a flag the script takes the folder's
`anonimizadas/modo.json`, and in a folder with neither it stops and asks.

**Route B.** It writes `anonimizadas/G01.pdf`, `G02.pdf` and so on: each
submission unchanged under its code (a .docx is converted to PDF), and
`anonimizadas/grupos.csv`, which gives each code's seminar group. In
`entregas/` it writes only the code key. The report gives the seminar groups,
the coverage, the possible duplicates and, last, the groups not confirmed by
the students' names. It reads no images and removes nothing, so there is
nothing to look for by eye. Do the two "TA" parts below on the groups and the
missing groups, and skip the rest of this step.

**Route A.** It writes `anonimizadas/G01.pdf`, `G02.pdf` and so on, with names
and student IDs removed, and `anonimizadas/grupos.csv`, which gives each
code's seminar group. If Tesseract is installed, it also reads the text inside images and
covers the names it finds there, pixels included. In `entregas/` it writes
the code key and two review files for you: `revisar_anonimizadas.pdf`, every
copy, and `revisar_imagenes.pdf`, only the image areas where a name could be
(every image on page 1, page headers, the top of scanned pages, and the
names OCR covered) of the copies made in this run, each labelled with its
code, page and image number.

The report then gives, by code only:

- the seminar groups, with the source of each (see below);
- coverage: the roster's groups that have no copy;
- possible duplicates: pairs of copies with nearly the same text, or with two
  or more of the same students;
- a closing list, "TO CHECK BY EYE", most likely names first:
  1. words of the copy's own students (those it names) still in the copy,
     such as a surname in a footer: probably real names;
  2. names covered inside images by OCR: check that the cover is complete;
  3. page 1 with no name found in its text, and an image or little text;
  4. other roster words kept alone on their line: usually ordinary words;
  5. groups not confirmed by the students' names.

On route A the session stops and tells you if the report shows any of these
(on route B only a failure or FIX line, a group that is NOT FOUND, NOT DECIDED
or the same as another copy's, a roster group with no copy, and possible
duplicates apply):

- a failure, or a line starting with FIX;
- anything under `left-after-check` or `near-removed` (the second counts
  capitalized words right beside a removed name, which may be part of a name
  spelled differently from the roster);
- anything in items 1 to 5 of the closing list;
- copies where no names were found, because the names may be handwritten
  (OCR reads handwriting badly);
- copies whose group is NOT FOUND, NOT DECIDED or the same as another copy's;
- a roster group with no copy;
- possible duplicates.

**TA, route A only:** open `entregas/revisar_imagenes.pdf` and
`entregas/revisar_anonimizadas.pdf` yourself and go down the closing list.
For each name the script missed, tell the session where it is: the copy, the
page, and either the image ("imagen 1", as the report and the image review
number them) or the area of the page ("the top fifth of page 1"). The
session does not open the copy to look for the names. It writes the area in
`anonimizadas/tapar.csv` and runs the anonymizer again for that copy:

```
codigo,pagina,zona
G07,1,imagen 1
G12,1,0 0 1 0,2
```

A zona is either "imagen N" or "x0 y0 x1 y1": fractions of the page as you
see it, from its top left corner, so "0 0 1 0,2" is the top fifth. The area
is blacked out on every later run, the image's own pixels included. Check
the copy again in the review file afterwards.

**TA, the groups.** `anonimizadas/grupos.csv` has a `fuente` column saying
where each group comes from: `nombres` (the roster's students named in the
copy), `etiqueta` (a label such as "S101 G2" in the file name or text), or
`nombres y etiqueta`. Fill in the empty `grupo` cells and correct any wrong
group there, and write in `fuente` how you know it, starting with
`a mano:`, for example `a mano: Moodle, entrega de S101 G6, 5 Nov`.
Never write a student's name there: the session can read this file, and the
report flags a `fuente` that seems to contain one. Every later run keeps a
group decided by hand. One changed without a reason is kept too, as
`a mano (sin motivo)`. Delete the file to have every group worked out again.
Every group not confirmed by names stays on the closing list, so check each
against Moodle before the copies are graded.

**TA, the missing groups.** For each roster group listed with no copy, find
its work (an e-mail, a draft left in Moodle) and bring it in with
`--from`, or, once you know it sent nothing, add it to
`anonimizadas/sin_entrega.csv`:

```
grupo,motivo
S101 G9,no entrega en Moodle ni por correo
```

If some copies belong to seminars graded by someone else, list the seminars
of this task in the rubric (step 3), and only those are graded.

### 3. Rubric

The session reads `enunciado.pdf`, `preguntas_core.md`, `solucion.pdf` and
`criterios.md`, and drafts `rubrica.json`. Each check follows what the
question asks. Where the solution or the criteria ask for more, the session
points it out. In one problem set of the course where this was developed that
happened three times: the criteria asked for a budget line the question did not
ask for, for two countries where the
question asked for "algún país", and for an explanation through the model
where any plausible explanation answered the question.

```json
{
  "tarea": "Tarea n",
  "seminarios": ["S101", "S102", "S103"],
  "comentarios": {"idioma": "es", "tratamiento": "ustedes"},
  "imagenes": {"detalles": "auto", "max_detalles_por_copia": 6},
  "bloques": [
    {"id": "comp", "nombre": "Completitud", "peso": 1,
     "checks": [{"id": "comp.1", "max": 1, "valores": [0, 0.5, 1], "ejercicio": "ej1",
                 "que": "Ejercicio 1: apartados a–c respondidos"}]},
    {"id": "ej4", "nombre": "Ejercicio 4", "peso": 1, "encabezado": "ejercicio\\s*4\\b|4\\.\\s",
     "checks": [{"id": "4b", "max": 0.5, "valores": [0, 0.25, 0.5], "apartados": ["b"],
                 "que": "Apartado b: N* = 100 y w* = 1.000 €",
                 "numerico": [{"etiqueta": "N*", "valor": 100, "cerca": "N\\*|empleo"},
                              {"etiqueta": "w*", "valor": 1000}],
                 "fallos": {"OK": {"texto": "Correcto."},
                            "SIGNO": {"puntos": 0.25, "texto": "Hay un error en la condición de primer orden."},
                            "NADA": {"puntos": 0, "texto": "No se calcula el óptimo de la empresa."}}}]}
  ],
  "casos": ["4b: maximizing over w instead of N and reaching the same point earns full marks."],
  "copia": {"bloque": "ej4", "minimo": 2, "anula_checks": ["comp.4"]},
  "referencias_copia": ["solucion_anterior.pdf"],
  "excluir_similitud": ["ejercicios_libro.pdf"],
  "notas": ["…"]
}
```

The fields:

- `seminarios` lists the seminars you grade. Leave it empty (`[]`) to grade
  every copy.
- `peso` is how much a block counts: the final grade adds up, block by block,
  `peso` times the points in the block. Four exercises worth 1,5 each, of
  which two are drawn by lot, give on average the same as `peso` 0,5 on each,
  without the luck of the draw. The simplest choice for you and the students
  is one check per question, scored at its real value out of 10, with `peso`
  1 and the blocks in the problem set's order. A note then reads "0,6 / 0,75"
  with no conversion.
- `encabezado` (on a block) and `apartados` (on a check) are optional. They
  tell `finish_grading.py` where to put each note. `encabezado` is a regular
  expression that finds the exercise's heading as students write it, such as
  `3\\.1\\b|ejercicio\\s*1\\b`. `apartados` lists the labels a group may use
  for that part, such as `["a", "1"]`. A completeness check points to its
  exercise with `"ejercicio": "ej1"`. Where these are missing or not found,
  for instance on photographed pages, the notes on the page are spaced
  evenly.
- `copia` is optional. It is for a rule such as "a check that uses last
  year's values scores 0; two or more such checks in the block set the block
  to 0 and flag the group".
- `referencias_copia` is optional: past years' solutions the graders may
  compare answers against. `solucion.pdf` is always used. Add last year's
  solution when it circulates among students, as it usually does for textbook
  exercises.
- `notas` are instructions for the graders. The session writes them after
  reading the problem set, and always looks for three things:
  1. Parts whose answer depends on the student's own choices ("draw your own
     indifference curve", "choose a point"). These are graded against the
     group's own choice, never against the solution's example values.
     Matching the example exactly is only a flag.
  2. Textbook exercises repeated every year. Past solutions circulate, so
     wording that follows the official solution closely is a suspicion
     signal, not proof.
  3. Last year's numbers and points, which would reveal a copied solution.

- `comentarios.idioma` is `"es"` (castellano), `"ca"` (català) or `"en"` (English): the
  language of the comments students read, from `politicas.md`. Every text a tool writes for
  students (the summary note on page 1, `Correcto.` / `Correcte.` / `Correct.`) follows it.
  What the AI writes for you (`evidencia`, `motivo_revisar`) is always English.
  `tratamiento` says how to address the students: `ustedes`, `vosotros`, `tu` or `usted` in
  castellano; `vosaltres`, `vostes`, `tu` or `voste` in català (vostès, vostè); none in English
  (leave it out).
  `finish_grading.py` warns about words that break the address form, decimal points and a
  currency before the number (castellano and català), and the words always forbidden in that
  language (IA, inteligencia artificial or intel·ligència artificial, Claude, ChatGPT,
  solucionario or solucionari; their English equivalents for `"en"`), plus those in
  `prohibido`.
- `fallos` (on a check) is the **bank of failure codes**. Besides `OK` (full marks,
  optional text) it lists the two to five mistakes that cost points on that check:
  the score each is worth and the sentence students read. The grader chooses the
  code of the first mistake that costs points, and may add one short sentence of
  specifics (`detalle`); the comment is built from the bank. `OTRO` is always
  allowed for a mistake no code describes, and then the grader writes the comment
  itself. A code's value must be one of the check's `valores`. The session writes
  the bank from the solution and the criteria; **you** confirm or change it in the
  audit (below) and again after the pilot. A check with no `fallos` gets the
  grader's own comment.
- `numerico` (on a check) lists the numbers a correct answer contains, for
  `tools/prechequeo.py`: `etiqueta`, `valor` (or `valores`, for alternative routes),
  optionally `tol_rel`, `tol_abs` and `cerca` (a regular expression that must
  appear within 100 characters of the number; use it for small or common values).
  Choose derived numbers, not values the statement gives.
- `casos` are the edge cases decided in advance, each written so that a grader can
  apply it without flagging: a second valid route, a total instead of a per-hour
  figure, a diagram the official solution also lacks. The audit proposes them; the
  pilot adds more.
- `imagenes` is optional and sets the image budget of the reading files
  (`detalles`: `"auto"`, `"siempre"` or `"nunca"`; `max_detalles_por_copia`;
  `max_imagenes_por_copia`; `lado_max`). The default `"auto"` makes close-ups only
  of a picture that covers a large part of a page that has almost no typed text.
- `excluir_similitud` is optional: PDFs whose wording students copy into their
  answers (the textbook's exercise, say). `similitud.py` ignores it, together with
  `enunciado.pdf`.

Comment style is not a rubric field. Comments follow your own style: how you
address the group, your tone and length, and what you point out. Describe it
when you confirm the rubric; the pilot (step 4) then fixes it with examples
in `decisiones.md`, and the texts of the failure codes are written to match. Whatever the style, comments never mention AI or
solutions manuals, and `finish_grading.py` warns if one does.

**Audit of the rubric.** Before you confirm anything, the session reads the
rubric as a grader would and writes `correccion/auditoria.md`, in the language
you write in. Its purpose is to find the doubts now, while they cost a sentence,
instead of after the whole class has been graded. It covers, for every check:

1. **Is it detailed enough?** What separates each pair of allowed scores, and
   whether the solution and the criteria say it. Places where two graders would
   score differently: a total against a per-hour figure, two valid routes to the
   answer, a part the question does not ask for, a diagram the official solution
   does not have. Each one becomes a rubric `caso` or a question for you.
2. **Failure codes.** The proposed bank for each check, in a table, with the score
   and the text of every code.
3. **Numbers to look for.** The `numerico` entries, marking any number the
   statement already gives (finding it proves nothing).
4. **What it costs to grade.** How each answer is expected to arrive and how likely
   it is to be flagged: a number or a short typed statement (cheap: the pre-check
   finds it); a typed explanation (moderate: the grader must judge it); a graph, a
   drawing or a table (costly: the grader must read images, and graph-heavy checks
   produced most of the flags in an earlier problem set). Add the number of pictures the
   questions are likely to bring. For every graph worth more than the smallest step,
   propose to score its elements instead of the whole picture: one check (or one failure
   code each) for the axes and labels, the curve or line asked for, the point or numbers
   asked for, and the shift between situations. A grader then says what is there instead
   of judging how good the graph is, which is what produced most flags in an earlier problem set.
5. **Questions to swap.** If you choose the questions to grade at random, or have
   not fixed them yet, the audit says which questions to prefer and which to avoid,
   with the reason, and what the swap changes (coverage, weights). This is free to
   do now and impossible later.
6. **Verdict** per check: ready, ready with the changes listed, or needs your
   ruling before grading.

Then it runs `python ../../tools/finish_grading.py . rubrica.json --check-rubric`, which
checks the rubric itself: allowed values, failure codes and their scores, numeric
entries and the style of the code texts.

The session takes from `politicas.md` what the TA has already decided: the
comments' language and how to address the students (section "Set-up"), the tone
and length and the words to avoid (section "Comments students read"), which
become `comentarios.idioma`, `tratamiento` and `prohibido`, and the
general grading rules (section "General grading rules": errors carried forward,
missing justification, rounding, graphs and the rest), which become failure
codes, `casos` and `notas`. It asks only about what those sections leave blank,
and says where a rule of `politicas.md` contradicts `criterios.md`.

**TA:** read the audit and the rubric, and confirm or correct the seminars, the
weights, the questions to grade, the failure codes and their texts, the cases, the
copy rule and the notes. The session shows again, beside the rubric, the comments'
style and the general grading rules that `politicas.md` holds (the template's
recommended answers, unless you changed them), for you to keep or change, and asks
the rule for graphs, which has no default. Grading does not start before this.

### 4. Pilot calibration (round 1)

The calibration comes before the class is graded, not after. A rubric is tested
only when it meets real answers, and a ruling is cheap to make on nine copies and
expensive to repeat on a hundred and sixty.

1. **The pilot.** `python -I ../../tools/piloto.py .` picks nine copies (`--n 10` for
   ten) from `anonimizadas/` only: the copy with the most typed text, the one with
   the least, the one most covered by pictures, the longest, and others far from
   those in the same four measures, from as many seminar groups as possible. It
   writes `correccion/piloto.txt`. You may swap a copy, or add one you already
   know is hard.

   **Blind calibration.** Right after, `python -I ../../tools/calibracion.py preparar . --n 3`
   picks three pilot copies and writes `correccion/calibracion/plantilla.csv`, one row per copy
   and check. **TA:** open each copy named in `archivo` (the coded copy) and write in `mi_nota`
   the score you would give each check, before you see anything the graders wrote (`nota_mia` is
   an optional note). The pilot graders start once you have saved and closed the table. If you
   skip it, there is no comparison.
2. **The scripts that cost nothing.** Run them for the whole class now:

   ```
   python -I ../../tools/prechequeo.py .
   python -I ../../tools/similitud.py .
   ```

   Read `correccion/prechequeo/resumen.md`: a number found in none or very few of
   the typed copies means the rubric's value or its formats are wrong (or the
   answer is usually handwritten); a number found in all of them is probably given
   by the statement. Fix the `numerico` entries before the pilot is graded.
   Comparing with another task folder is optional, and only when the TA asks for it
   (item "Compare with another task folder" of `politicas.md`): when the same
   assignment is graded in two task folders (some seminars apart, say), students may
   share work across them. The TA names the folder (the session does not look for
   it), and it must be a task folder of this same assignment, next to this one in
   `tareas/`: add `--con "../<other task>"`, once per folder. Never give it a folder
   of another assignment; the script refuses a folder that is not next to this one,
   has no `anonimizadas/` or has another `enunciado.pdf`.
3. **Grade the pilot.** Build the reading files for the pilot codes only
   (`python -I ../../tools/lectura.py . lectura G07 G12 …`) and start one `sonnet_grader`
   per pilot copy, exactly as in step 5 but with no rulings file yet: the message
   says "Rulings: none yet" and the omission check runs with `--sin-dec`. Then
   check and finish the pilot alone:

   ```
   python -I ../../tools/comprobar_omisiones.py . correccion/pasada1 lectura --sin-dec
   python ../../tools/finish_grading.py . rubrica.json --out correccion/pasada1 --parcial
   python -I ../../tools/calibracion.py comparar .
   ```

   The last command compares your blind grades with the graders': how often they agree on each
   check, every difference, and whether the grader had flagged it (a difference the review would
   catch) or not (a confident difference, the kind it would miss). It refuses if the comparison
   cannot be blind. Its summary goes into the approval question (4.7).
4. **Review with the TA.** The session shows, in this order:
   - *Is the rubric detailed enough?* For each check: how many pilot copies got each
     failure code, every `OTRO` (each one is a code missing or a criterion unclear),
     the flags and their reasons, and where the numeric pre-check and the grader
     disagree.
   - The comments of the two or three copies with the most flags and of one typical
     copy.
   - Anything the graders noted in `observaciones`.
   - The flags grouped into cases: `python -I ../../tools/revision_ta.py casos . --dir correccion/pasada1`.
     A case is one check, one kind of doubt (`tipo_duda`) and the grader's proposal. A
     case seen in two or more pilot copies will come back across the class: rule on it now,
     as a rule (below), not copy by copy. The TA answers on screen or in the table, as
     `politicas.md` says ("How the TA answers", above), and the session applies the answers
     with `python -I ../../tools/revision_ta.py aplicar-casos . correccion/revision/casos.csv
     --dir correccion/pasada1`, which writes each rule into `correccion/decisiones.md`
     (created if missing). Flags left after the cases go the same way, with `exportar` and
     `aplicar`, also with `--dir correccion/pasada1`.

   As a guide, if more than about one check in six is flagged, or more than one in
   twenty is `OTRO`, fix the rubric and grade the pilot again before going on:
   running the whole class would repeat the problem in every copy. In the course where
   this was developed, a problem set graded without a pilot ended, in one folder of 50
   copies, with one flag in four checks, most of them about reading a graph or about two
   valid readings of the same part.

   Stop rule: a check flagged in more than a third of the pilot copies is not graded for
   the class until it has a rule, a `caso` or a new failure code.

   **TA:** for each case, each remaining flag and each `OTRO`, rule on the score and say why. Say which
   code should exist, which case should be written into `casos`, what a code is
   worth if you disagree with it, and which comments you would phrase differently:
   rewrite them as you would send them.
5. **The session writes `correccion/decisiones.md`** and updates `rubrica.json`
   (new codes, new `casos`, changed values, new `notas`). The file holds:
   - your rulings, as general rules, each with the checks it affects. For example
     "2.2 and 2.3: judged against the group's own point and curve", not "S101 G4
     gets 0,5". A ruling that the rubric can hold (a code, a `caso`) goes in the
     rubric as well, so graders apply it without flagging;
   - where a ruling departs from the written criteria, a note saying so;
   - if the scale changes (new check values, a new split of points), every ruling
     restated in the new values, with a check that none still uses the old ones;
   - your comment style: 3 to 6 before-and-after examples and any general
     preference (length, tone, what to leave out);
   - your calls on single copies, for the flags you ruled on one by one, in a table
     with the columns Group, Code, Check, Decision and Why:

     | Group | Code | Check | Decision | Why |
     |---|---|---|---|---|
     | S101 G3 | G07 | 2b, 2c | 0,25 | Right formula, wrong quantity carried from 2a. |
     | S101 G5 | G12 | 1c / comp.1 | 0 / full | Words only, no graph drawn; the words count as an attempt. |

     A Decision is a score ("0,25"), or "full", "half" or "none" of the check's
     points. A cell may list several checks with one decision, or pair them with
     "/". A row whose Decision is not a score (a case not decided yet) is left to
     the grader. The second pass (step 6), if one is needed, applies these scores
     as they are.

   Every file in `correccion/` whose name starts with `decisiones` and ends in
   `.md` counts as a rulings file, old versions included. With one rulings file, it
   applies to every copy. With more, the CSV below decides, so an old version left
   in `correccion/` must either be moved out or be left out of the CSV. When each TA
   keeps a file of their own (`decisionesS1.md`, `decisionesS2.md`…), also write
   `correccion/decisiones_por_copia.csv`, with one row per copy and the columns
   `codigo` and `decisiones`:

   ```
   codigo,decisiones
   G01,decisionesS2.md
   G02,decisionesS1.md
   ```

   Before a ruling changes grades, the session reads the page of each affected
   copy, not only the graders' evidence. Rulings added or changed later carry
   their date.
6. **Close the pilot.** If only what a code is worth changed, apply it to the pilot
   without grading again: `python -I ../../tools/recalibrar.py . 4b SIGNO --puntos 0`
   shows what would change, and `--aplicar` writes it (a backup first); then run
   `finish_grading.py` again. Otherwise set the pilot copies aside with
   `python -I ../../tools/estado.py . --reabrir G07 G12 …` and they are graded again in
   step 5 with everyone else, now reading the rulings.
7. **TA:** approve `decisiones.md` and the rubric. The first pass does not start
   before this. The session asks it on screen, with the calibration's result: approve and grade
   the whole class, grade the pilot again with the corrected rubric, or look at something else
   first. On approval it runs `python -I ../../tools/piloto.py aprobar .`, which writes
   `correccion/piloto_aprobado.json` (the date, the pilot's codes and a fingerprint of the
   rubric). Until that file exists, `estado.py --lote` gives only the pilot's copies and refuses
   the rest of the class, and `arranque.py` says the next step is still step 4. If the rubric
   changes after the approval, both say so. From here the
   rubric and the rulings are **frozen** (and, with teaching assistants, shared by all of
   them): a change is a general ruling with its date, applied to everyone (`recalibrar.py` or
   the second pass), never a decision on one copy that would not be made for another. The
   session reminds you that this step is a pilot of a few copies, not the whole class.

### 5. First pass

First, the reading files:

```
python -I ../../tools/lectura.py . lectura
```

Each copy becomes a few PDF files of at most ten pages, in `lectura/Gnn/`. Every
page of the copy keeps its typed text. After each page come its pictures (photos,
scans, screenshots) and, where a page is mostly a scan or photo of handwriting or
a graph, their close-ups, each on a page of its own, labelled with the copy's page
number ("Página 5 · imagen 1 · detalle 2 de 4"). The rubric's `imagenes` sets how
many pictures and close-ups each copy may bring: they are most of what a copy
costs to grade. `lectura/Gnn/leer.txt` lists what the grader must read: the
solution, any past solution in `referencias_copia`, the copy's reading files and
its typed text. Reading a copy in a few files instead of dozens of images is what
stops graders from skipping parts of it.

Each copy then gets its own grader, so that one group's work cannot colour
another's. It is a subagent of type `sonnet_grader` (`.claude/agents/`): Claude
Sonnet 5.5, with only the tools to read and to write, and the instructions described
in Appendix A. Do not set its model or effort when starting it. The message to each
grader is:

> Your code is Gnn. P = <P>. <LEC> = <P>/lectura.
> <OUT> = <P>/correccion/pasada1. Rulings: <P>/correccion/decisiones.md.
> Pre-check: <P>/correccion/prechequeo/Gnn.json. Comments: <language, and
> the TA's style as described in step 3>. Names: the copies are not anonymized; never
> repeat or write a name.

`<P>` stands for the absolute path of the task folder: the session's working directory
(the workspace) followed by `tareas/<name>`. Write it out in full every time, and the
real code instead of Gnn. On a Mac it starts at `/` and uses `/` between folders; on
Windows it starts with the drive (`C:`) and uses `\`. Either way it ends with
`tareas/<name>`, this task's own name. Build it from the session's own working directory
(`pwd` on a Mac, `cd` on Windows), never from an example or from another task. Every
path a grader reads or writes is inside `<P>`. The omission check below finds each grader in the logs by its `<OUT>`
path. Leave out "Pre-check" if the rubric has no `numerico` entries, and leave out
"Names" on route A. The second-pass message gets the same "Names" sentence on route B.

**In waves.** Run the graders in waves of at most ten. `python -I ../../tools/estado.py . --lote 10`
prints the copies that still need a grader: those with no JSON file yet, or with a
broken one. After a wave, run it again, and start only the codes it lists. It also
counts the copies already done, so a new session picks up exactly where the last one
stopped (`correccion/estado.json` records it). Never start a grader for a code whose
file is valid. Until the pilot is approved (`correccion/piloto_aprobado.json`, step 4.7) it
lists only the pilot's copies, and once those are graded it lists none and says the class
waits for the approval.

**When something fails.** A grader can end without a file: the service was busy (a
429 or "overloaded" error), it ran out of time, or it wrote a file that breaks the
rubric. Do not retry at once or in a loop. Wait a minute, run `estado.py` and
start only what it lists. A file that fails the checks is listed as invalid with
the first reason; `python -I ../../tools/estado.py . --mover-invalidos` renames each one
to `Gnn.json.invalido` so that a new grader can write the file again. The grader's
short reply is not evidence of anything: only the files are. If a copy fails twice,
tell the TA which and why instead of trying a third time.

Each grader writes `correccion/pasada1/Gnn.json`. For each check it records a
**failure code** (OK, a code of the rubric's bank, or OTRO) and a short `detalle` if
one helps; the comment students read is built from the bank by `finish_grading.py`.
It also records the pages its answer uses and how the answer arrived: typed, or as an
image (a graph, a drawing, handwriting, a photo or a scan), which the second pass
routes by. It flags a check only where another reading would change the score, and
applies the rulings and the rubric's `casos` without flagging them.

Then, in the same session, check that no grader skipped anything:

```
python -I ../../tools/comprobar_omisiones.py . correccion/pasada1 lectura --marcar
```

It reads the session's logs and each grader's file, and reports five kinds of
omission:
- a file the grader did not read: the reading list, the rubric, the criteria, the
  questions, the rulings, and its pre-check file when there is one;
- a check missing, repeated or out of order, a score the rubric does not allow, or a
  field missing;
- an answer the grader reports absent;
- almost no evidence for a check;
- a page number beyond the end of the copy.

The first two mean the grader must run again (`estado.py --mover-invalidos` for a file
that is broken; for a file that is valid but reads too little, run the grader again by
hand). If it lists every copy under "no grader for this code in the logs", the
messages did not give `<OUT>` as written above: fix that, not the graders. The check
reads the newest session's logs; if grading spans sessions, add `--todas` to read all
the project's sessions together. The rest it writes into the grades, with `--marcar`,
as flags starting "OMISIÓN", so you see them with the rest. Then run:

```
python ../../tools/finish_grading.py . rubrica.json --out correccion/pasada1
```

(`finish_grading.py` is shown with plain `python`. It also works with `python -I`:
it adds your user's packages, where PyMuPDF often is and which `-I` would hide.)

It checks every file against the rubric: check ids, allowed points, failure codes
and the points each is worth, reasons for flags, pages and the copy rule. It warns
about the number format in comments and about any mention of AI or a solutions
manual. Then it writes the annotated PDFs, with each note beside the part it comments
on and the general note at the top of page 1; `notas.csv`; and `resumen.md`, with the
spread of scores per check, how often each failure code was used (and every `OTRO`),
the signals below and every flag.

Fix every error before going on. Look at each warning about decimal points: many are
thousands separators (3.250 h) or exercise numbers (3.1).

Take grades only from `notas.csv` or the JSON files. The short reply each grader sends
back often adds up its own points wrongly; the files are right.

#### Copy and AI signals (scripts)

The graders do not score these. Two scripts do, on the typed text of the
copies, and `finish_grading.py` reads their result:

| Script | What it measures |
|---|---|
| `tools/prechequeo.py` | For each number a correct answer contains, whether it is in the copy's typed text, with the page and a few words of context. Reads formats (39.900, 39,900, 39900; 7,31, 7.31, 7'31; 12,5 %; 3/4). A number not found proves nothing: the answer may be handwritten. |
| `tools/similitud.py` | `solucionario`: the share of the copy's 6-word sequences that appear in the solution or a past solution, and the longest stretch copied. `ia`: raw chatbot formatting pasted into the text (`**bold**`, `###`, LaTeX source, emoji ticks), stock chatbot phrases, equation debris. Pairs of copies that share word sequences nobody else has. Statement text and sequences used by many copies are ignored. |

Each suspicion is scored 0 to 3 (1 weak, 2 moderate, 3 strong) with the pages and the
evidence, in `correccion/similitud.md` and in `resumen.md`. `notas.csv`
gets `sosp_solucionario`, `sosp_ia` and `pares_similares`. A copy with almost no typed
text scores 0 with "not measured": the script cannot see handwriting or pictures. The
signals never change a grade and never appear in a comment to students. They are leads
for you. The graders only note, in `observaciones`, concrete oddities a script cannot
see (chat text addressed to the user, a change of language, a pasted passage).

The thresholds in `similitud.py` come from a first calibration in the course where this
was developed and sit at the top of the script. If the pilot shows it is loud or silent,
tell the session to move them.

### 6. Second pass

Most problem sets do not need this step: the first pass already reads the rulings,
and `recalibrar.py` (step 4) changes what a code is worth without grading again. Run
it when the review of the first pass produces rulings that apply to many copies already
graded and a code cannot express them (a judgment about graphs, say), or when you want
the table of calls on single copies applied as written.

**Without a second pass**, the later steps still need the grades in `correccion/`
(the review tables, the notes on the originals, the Moodle upload and the final check
read them there). Copy them once, then rebuild the outputs:

```
python -I ../../tools/segunda_pasada.py saltar .
python ../../tools/finish_grading.py . rubrica.json --out correccion
```

It refuses to overwrite a grade in `correccion/` that is newer than its first-pass
file, since that would lose a hand correction (`--forzar` replaces it, with a backup).

The second pass applies the rulings to every copy. It does not grade each
copy from scratch: it starts from the first pass and looks again only where
it needs to. First:

```
python -I ../../tools/segunda_pasada.py preparar .
```

It sorts every check of every copy into one of three routes:
- **fixed**: the TA's calls on that copy (the table in step 4). Their score
  is applied as written.
- **image**: every check whose answer, in that copy, came as a graph, a
  drawing or diagram, handwriting, a photo or a scan, whatever the question
  asked. This is decided copy by copy, from what the first-pass grader
  recorded ("medio"), plus any answer on a page that is mostly a scan or
  photo, or has almost no typed text. Nothing is decided in advance for a
  question.
- **text**: typed answers, even on a page that also holds a graph.

For each copy it writes `lectura2/Gnn/tarea.json` (the routes and the rulings
file) and reading files with only the pages of its image-route answers, plus
the typed text of every page.

Each copy then gets a grader of type `sonnet_final`, with this message:

> Your code is Gnn. P = <P>. <DEC> = <P>/correccion/decisiones.md.
> <P1> = <P>/correccion/pasada1/Gnn.json. <TAREA> =
> <P>/lectura2/Gnn/tarea.json. <LEC> = <P>/lectura2.
> <OUT> = <P>/correccion.

As in step 5, write every path in full, with the current folder's absolute path for
`<P>` and the separator of the computer you are on. `<DEC>` is the file named in the
"decisiones" field of the copy's `tarea.json`, which is the TA's file for that
copy when each TA keeps their own.

It applies every general ruling to the first-pass grades, judging typed
answers on their text and the rest on the images. It writes the comments in
the TA's style, and writes `correccion/Gnn.json`. Then:

```
python -I ../../tools/comprobar_omisiones.py . correccion lectura2
python -I ../../tools/segunda_pasada.py comprobar .
python ../../tools/finish_grading.py . rubrica.json --out correccion
```

The first line checks for omissions, as in step 5. Rerun any grader it lists,
then run it again with `--marcar` at the end. The second line sets any fixed
score a grader changed, and says so. It also counts, by route, the scores that
changed from the first pass.

The rulings files may name other copies' codes, in their table of calls. A
grader may repeat such a code in its notes for the TA. That comes from the
rulings, not from reading another copy.

The session compares the two passes: which scores changed, for which groups
and why, and how many flags remain. This goes into the report.

Optionally, the session runs a stability check: the second-pass graders
again, with the same messages but with `<OUT>` set to
`<P>/correccion/estabilidad`. It then compares the checks scored differently,
the totals that changed and the suspicion scores. It costs as much as a
second pass and shows how much of each grade depends on the grader. In the
course where this was developed, a re-run with Opus changed 2% of checks and
no total by more than 0,25 (out of 10); in the benchmark on 20 copies, two
Sonnet first passes differed on 3% of checks and by 0,12 points per copy on
average. A check that changes often needs a
clearer ruling, and hand corrections from step 7 that the re-run does not
reproduce are missing from `decisiones.md`.

### 7. Final review (round 2)

**TA**, in this order:

1. Every flag still listed in `correccion/resumen.md`.
2. Copying and AI. The session goes through every suspicion of 2 or 3 in `resumen.md`
   (they come from `similitud.py`) and every pair of similar copies, looks at the evidence
   on the pages cited, and proposes what to do as `politicas.md` says, one row per group in
   `correccion/propuestas_copia.csv` (columns `grupo`, `tipo`, `bloque`, `evidencia`):
   `COPIA` (copied from another group or a solution), `COPIA_IA` (an obvious copy-paste
   from AI) or `AVISO_IA` (AI suspicion that is not an obvious copy-paste). What each kind
   costs is in `politicas.md` (by default a 0 on that exercise for `COPIA` and `COPIA_IA`,
   and a note only, no points lost, for `AVISO_IA`); `revision_ta.py copias` reads it, and
   stops if the item of a kind it has to show is blank or is not one of "that exercise",
   "the whole submission", "half the grade" or "a note only". At the first `COPIA_IA` or
   `AVISO_IA` proposal, the session drafts the standard message students read, in the
   comments' language, and asks you to confirm it; it goes into `politicas.md`. A signal is a
   lead, not proof; some pairs are two groups copying the textbook's statement (the start of
   the shared text is printed).
   The TA then confirms or reverses each proposal, on screen or in the table ("How the TA
   answers"):

   ```
   python -I ../../tools/revision_ta.py copias .          # correccion/revision/copias.csv
   python -I ../../tools/revision_ta.py aplicar-copias . correccion/revision/copias.csv
   ```

   With teaching assistants, each confirms the proposals for their seminars: add
   `--ta "<name>"` to both (the table is then `copias_<name>.csv`). The answer is `ok` or
   `no` in `confirmar`; a blank row waits. The message students
   read comes from `politicas.md` for the AI cases and is written by the TA for a `COPIA`.
   `aplicar-copias` applies each confirmed row as `politicas.md` says, and prints what it
   costs: that exercise and the whole submission go to `correccion/copias.csv` (one row, or one
   per block), half the grade to `correccion/mitad.csv`, a note only to `correccion/aviso_ia.csv`.
   `finish_grading.py` applies those files: the block, the completeness checks that point to it
   and the copy rule's `anula_checks` score 0, with the message as their comment, and the AI
   notice goes into the note on page 1. Every confirmation is also recorded in
   `correccion/copias_confirmadas.csv`, which `comprobar_final.py` checks (check 9). The
   graders' files do not change, so reversing a decision later only takes the group out of
   those files.
3. The audit list. Graders can be wrong with confidence: a misread criterion
   produces no flags at all. In one re-run in the course where this was
   developed, 6 of 840 checks changed without being flagged. After the pass whose
   grades go to the students (the first, or the second if there was one), the
   session runs:

   ```
   python -I ../../tools/auditoria.py .
   python -I ../../tools/revision_ta.py aplicar . correccion/revision/auditoria.csv
   ```

   The first writes `correccion/revision/auditoria.csv`: every check where the
   numeric pre-check and the grade disagree, one example copy per check and
   failure code (a misread criterion repeats in every copy with that code), a
   seeded random sample of copies with no flag at all, and the copies close to
   the pass mark. **TA:** go through its rows, each with its page, on screen or
   in the table, and write `ok` or the right score in `decision`; a blank
   decision stays pending. The second applies them, like any review table.

A correction that applies to every group goes into `decisiones.md`, dated. If it
only changes what a failure code is worth, `recalibrar.py` applies it to every copy
(step 4); otherwise the second pass runs (step 6) for the affected copies. A
correction to one group goes into the table of calls in `decisiones.md`, so
that a later run keeps it, or, at the very end, straight into its JSON file.
Then run `finish_grading.py` again.

Two rounds were enough for the first problem set graded this way. Add a third
if the review changed many grades, or if a stability check (step 6) changes
more than about 3% of checks or moves any total by more than 0,25. There, the
rulings added after the first stability check cut the checks that changed
between runs from 3,8% to 2,0%.

**Review by cases, then copy by copy.** The flags of one check and one kind of doubt are
usually the same question many times: in an earlier problem set, five checks held 60–65% of each folder's
flags. So the TA first rules on cases, then on what is left, one copy at a time, on screen or in the
table ("How the TA answers"):

```
python -I ../../tools/revision_ta.py casos .            # correccion/revision/casos.csv
python -I ../../tools/revision_ta.py aplicar-casos . correccion/revision/casos.csv
```

With teaching assistants, each has their own table: `casos . --ta "<name>" --salida
correccion/revision/casos_<name>.csv`, then `aplicar-casos . correccion/revision/casos_<name>.csv --ta
"<name>"`.

Each row of `casos.csv` is a case: the check, the kind of doubt (`tipo_duda`, which the
grader gives with each flag), the grader's proposal, how many copies, which groups, and three
of the graders' reasons. The TA writes one `decision` for the whole case: `ok` to accept the
graders' proposal, a score, `full`, `half` or `none`, or a failure code in `fallo`; or `copia`
to decide that case copy by copy. With any decision other than `ok` and `copia`, the TA writes
the general rule in `regla`, as a grader should apply it next time. The rule goes into the
TA's rulings file (`decisiones.md`, or theirs when each TA keeps one, with `--decisiones`), so
the graders apply it from then on without flagging, and the second pass applies it to the
copies already graded. If the TA's file already has a rule for the same check and kind, the
script shows it, so the TA keeps to their own earlier ruling. A blank decision is pending.

The flags left (cases marked `copia`, in `correccion/revision/por_copia.csv`, and single
flags) are decided one by one:

```
python -I ../../tools/revision_ta.py exportar .         # correccion/revision/todos.csv
python -I ../../tools/revision_ta.py aplicar  . correccion/revision/todos.csv
python -I ../../tools/revision_ta.py estado   .         # what is still open (per TA, with assistants)
```

(With teaching assistants: `exportar . --ta "<name>"`, which writes `correccion/revision/<name>.csv`,
and `aplicar . correccion/revision/<name>.csv --ta "<name>"`.)

The TA fills in `decision` (a score, `full`, `half`, `none`, or `ok` to keep the grader's score), a failure
`fallo` code if the check has a bank, and a `comentario` where the table says it is needed. A blank
decision is left pending. The script checks every row against the rubric, writes nothing if one row is
wrong, keeps a backup, adds the call to the table of calls in `decisiones.md` (so a rerun keeps it) and logs
it in `correccion/revision_ta_log.csv`. With teaching assistants, each one's seminars come from
`correccion/tas.csv` (columns `ta`, `seminarios`). Copies the TA decides are plainly copied and keep only half
of their grade are listed in `correccion/mitad.csv` (columns `grupo`, `mensaje`): they keep their points,
and the grade is half, in the note on page 1 (which says so with the message) and in the worksheet (step 8).

The session then writes `correccion/informe.md` for you, in English:

- how it ran: dates, number of copies, time, problems met;
- submissions: groups graded, groups missing, duplicates found;
- results: final grades (range, mean), average per block, possible copies;
- changes from the first pass to the second, if there was one;
- suspicions: how many copies score 1, 2 and 3 on each signal (from
  `similitud.py`), and every copy at 2 or 3 and every pair of similar copies, with the
  evidence;
- anything else you should look at first;
- ambiguities in the criteria worth fixing for next year;
- `resumen.md`, attached at the end.

Once the grades are final, the session copies the notes onto the originals:

```
python -I ../../tools/notas_a_originales.py .
```

It writes `final/S101_G4_comentado.pdf` and so on: each group's original
submission, names included, with the same notes in the same places. It
prints only codes, groups and counts, converts .docx originals to PDF first
(Word on Windows; LibreOffice or Word on a Mac), and skips, with a message, any copy whose pages differ from its
original's. Hand back only these PDFs, never any other file.

The reading folders `lectura/` and `lectura2/`, and the other copies of the
students' work, are deleted after hand-back with `limpieza.py` (see "After
hand-back").

### 8. Hand back through Moodle

The grades go in through the assignment's grading worksheet and the PDFs
through its feedback files. Students find both in Moodle, with no e-mail.

The tools have been tested only with Moodle in Spanish. The menu names below
are Moodle's Spanish ones, with the English names in parentheses. The scripts
read the worksheet's Spanish column titles (Identificador, Nombre completo,
Estado, Grupo, Calificación…); the English titles are accepted as aliases but
have not been tried on a real course, so download it with Moodle set to Español
where your site allows it.

**TA, once per assignment:** in its settings, turn on "Hoja de calificaciones
fuera de línea (Offline grading worksheet)" (some sites show it as "Hoja de
calificaciones externa") and "Archivos de retroalimentación (Feedback files)"
as feedback types. If your role cannot, ask the course's lead teacher.
Everything below happens inside the assignment, under "Ver todos los envíos
(View all submissions)" → "Acción de calificación (Grading action)". Never use
the course's "Calificaciones → Importar (Grades → Import)": it does not match
groups.

**TA, the files:**

1. The worksheet. In "Ver todos los envíos (View all submissions)", choose
   "Descargar hoja de calificaciones (Download grading worksheet)" and save the
   file as `estudiantes/hoja_calificaciones.csv` without opening it in the
   session. It has every student's name. If the course names its groups with
   letters (101A…), the class list was converted at step 0; the session now runs
   `python -I ../../tools/hoja_grupos.py .` again (a dry run, with the mapping
   already confirmed, and `--mapa` if one was used), then adds `--write`. It
   rewrites the Grupo column of the worksheet as S101 G1 and keeps the original.
2. Check that the item "Individual or group assignment" of `politicas.md`
   matches the setting "Los estudiantes envían en grupos (Students submit in
   groups)". The ZIP format depends on it: `--grupos` for groups,
   `--individual` for an individual assignment (below).
3. For a group submission, the group ids. Moodle matches feedback to a group
   by an internal id, a number such as 102782, which is in neither the roster
   nor the worksheet. Step 1 read them from the folder names of Moodle's
   download and wrote them to `estudiantes/grupos_moodle.txt`, which `moodle.py`
   reads first, so there is usually nothing to do. Only if `moodle.py` says a
   graded group has no id (a group whose work came only by e-mail, say), copy
   the ids from the course's "Participantes → Grupos (Participants → Groups)"
   page, in one of two ways:
   - open the page source (Ctrl+U on Windows, Option+Command+U on a Mac) and copy the
     `<option value="…">S101 G1</option>` lines of the left-hand list, which
     lists the groups. Never copy the right-hand one, which lists their
     members' names;
   - or paste this in the browser console (F12 on Windows, Option+Command+J in
     Chrome on a Mac; the first time, type `allow pasting`):
     `[...document.querySelectorAll('#groups option')].map(o => o.value + ',' + o.text).join('\n')`.

   Save them as `grupos_moodle.txt` in the task folder; `moodle.py` merges
   it with the ids from the import and stops if two disagree. Never work out
   an id from the numbering: in the course where this was developed, one group's id sat
   between ids of other seminars, and a wrong id sends one group's PDF to
   another group's students. "Descargar todas las entregas (Download all
   submissions)" has no folder for groups that sent their work by e-mail, and
   large downloads get cut off without warning, which is why some ids may be
   missing. Such a ZIP can still cross-check the ids (`--moodle-zip`, below).

4. The late groups. The session asks now the deadline and the grace period
   (items of "## Esta tarea" left for this step). Decide which late groups get
   the penalty, as `politicas.md` says (deadline, grace, who excuses), and list them in
   `correccion/tardias.csv`, one column, `grupo`. With none, leave only the
   header. Late submissions and their excuses come in at any time, so this is
   decided here, at the end. The tools support one penalty: half the grade.
   The grades stay out of 10 everywhere else; only the worksheet is halved.

**The session** runs:

```
python -I ../../tools/moodle.py . --grupos grupos_moodle.txt
python -I ../../tools/moodle.py . --grupos grupos_moodle.txt --write
```

Options:

- `--sin-pdf` leaves out of the ZIPs a group whose commented PDF is missing
  (its original has not arrived), while its grade still goes in the
  worksheet, and the PDF is uploaded later on its own.
- `--prueba "S101 G1"` chooses the group for the test ZIP (default: the first
  graded one).
- `--escalar`: if the assignment's maximum grade is not the rubric's total
  (say 100 against 10), the grades are written on the assignment's scale.
  Without it, a different maximum stops the write.
- `--moodle-zip <file>`: a "Descargar todas las entregas" ZIP, to cross-check
  the group ids.

The groups in `correccion/mitad.csv` (step 7) get half of their grade in the
worksheet, as in the note on page 1.

The first command is a dry run. It prints counts per seminar, the rows it
would fill, the rows it would leave blank and why, and the size of the ZIPs.
It also prints the late groups it halves, and compares them with the Estado
(Status) column of the worksheet, where Moodle marks a late submission
("retrasada"): a late group graded in full, or a halved group that was not
late, is listed for you to confirm. It stops without `correccion/tardias.csv`.
It works out each grade out of 10 again from the block points, so a row
halved by hand in `notas.csv` is never halved twice.
For an individual submission, use `--individual` instead of `--grupos`: one
folder per student, named with the participant number from the worksheet.
That format has not been tried in Moodle yet, so the test ZIP matters even
more. With `--write`, it creates in `final/moodle/`:

- `calificaciones.csv`: the worksheet with the grade of each student in a
  graded group, unrounded. Moodle shows it rounded. Every other row and field
  stays as it was. The decimal separator is the one the worksheet itself uses
  (its grades and maximum grades, else the language of its column titles), or
  `moodle_decimal` in `curso.json` if set; the dry run says which. The test
  upload of one group confirms it (8,5 and not 85).
- `retroalimentacion_1.zip` and so on: the PDFs, each ZIP under the upload
  limit (`moodle_zip_limit_mb` in `curso.json`, default 500 MB, with a margin;
  each Moodle site sets its own), a group never split across two ZIPs. For a
  group submission there is one folder per group,
  `S101 G1_<group id>_assignsubmission_file/`, and its PDF reaches every
  member, including groups that sent their work by e-mail.
- `retroalimentacion_prueba.zip`: one group only, for a first test.

**The session**, last, runs the check before the upload:

```
python -I ../../tools/comprobar_final.py .
```

It takes seconds and prints one line per check, OK, CHECK or FAIL, with the
codes or groups concerned:

1. key and files: every code's file is in `entregas/`, no file without a code;
2. groups: every copy has one, none twice; those not confirmed by names;
3. coverage: every roster group has a copy or is in `sin_entrega.csv`;
4. grading: every copy graded, no open flag, `notas.csv` rebuilt after the
   last change to a JSON;
5. commented PDFs: `correccion/` and `final/` rebuilt after the grades;
6. originals: each original is the same work as its copy, by
   pages and text, so a wrong file under a code shows here;
7. late groups: `tardias.csv` against the worksheet's Estado. Only a status
   with "retrasada" counts as late; whether a submission a few minutes late
   is excused is a grace-period case, settled by the policy in `politicas.md`;
8. Moodle: the worksheet's grades equal `notas.csv`, halved for the late
   groups; the worksheet and the ZIPs are newer than the grades; the ZIPs are
   sound;
9. copying and AI: every confirmation in `correccion/copias_confirmadas.csv`
   was applied as `politicas.md` says (its block at 0, the grade at 0, half
   the grade, or a note only), and no row of `copias.csv` or `aviso_ia.csv`
   lacks a confirmation.

A FAIL is fixed, and everything after it rebuilt, before anything is
uploaded. **TA:** confirm each CHECK line (a group set by hand, a late group
graded in full). Run it again after any change.

**TA, the uploads, in this order:**

1. The grades: "Subir hoja de calificaciones (Upload grading worksheet)", with
   "Permitir actualizar los registros que han sido modificados más
   recientemente en Moodle que en la hoja de cálculo (Allow updating records
   that have been modified more recently in Moodle than in the spreadsheet)"
   ticked. Without it, Moodle skips every student whose group submitted in
   Moodle, because the worksheet has no grading date for them and Moodle's
   record counts as newer. In the course where this was developed it skipped
   42 of 86 students. Uploading the same file again does no harm. The preview
   must list only your groups' students.
2. The test ZIP: "Subir múltiples archivos de retroalimentación en un ZIP
   (Upload multiple feedback files in a zip)". Before anything is saved, the
   confirmation screen lists who gets which file. Check that the names belong
   to the test group.
3. The other ZIPs, one after another. Then check in "Ver todos los envíos
   (View all submissions)" that every graded student has a grade and a file.

### After hand-back

Grading copies the students' work into several places of the task folder, and
on route B those copies keep the names. Once the grades and the PDFs are in
Moodle and the period for appeals is over, none of them is needed:

```
python -I ../../tools/limpieza.py .
python -I ../../tools/limpieza.py . --borrar
```

The first is a dry run: it lists every path it would delete and deletes
nothing. **TA:** say when the appeal period is over; the second then deletes
`anonimizadas/`, `lectura/` and `lectura2/`, and in `correccion/` the page
crops and other pictures, the commented copies, the numeric pre-check, the
copy signals with their excerpts, the graders' files and their backups
(`--conservar-json` keeps the graders' files, to regrade later). It keeps
`notas.csv`, the rulings, the review tables and logs, the copying and late
files, the task's own documents, and `entregas/`, `estudiantes/` and `final/`,
which it never opens. It refuses while `final/moodle/calificaciones.csv` does
not exist (no upload prepared), unless `--forzar`.

Claude Code also keeps a transcript of every session on the computer, with
everything the session and the graders read. The dry run lists this task's
transcripts. `python -I ../../tools/limpieza.py . --borrar-registros` deletes them;
run it from a terminal with Claude Code closed, since the running session's
own transcript is among them. The omission check needs them, so they go only
after hand-back. Neither command knows where the Moodle download or the
e-mailed submissions were unzipped: delete those folders by hand.

## Appendix A: the graders

The graders' instructions are in `.claude/agents/`, one file per kind of
grader. Claude Code loads them when a session starts in the workspace. After editing
one, start a new session. Each file sets the model (Sonnet 5.5) and the
effort (high), and gives the grader only the tools to read and to write: it
cannot list folders or run commands, and needs to do neither. Never set the
model or the effort when starting a grader, and never grade with a general
agent instead.

| File | Pass | Reads | Writes |
|---|---|---|---|
| `sonnet_grader.md` | first (steps 4 and 5) | the rubric, the criteria, the questions, any file the rubric's notes name, the rulings, the copy's pre-check, then everything in `lectura/Gnn/leer.txt` | `correccion/pasada1/Gnn.json` |
| `sonnet_final.md` | second (step 6) | the rubric, the criteria, the questions, the rulings, the copy's first-pass file and `tarea.json`, then everything in `lectura2/Gnn/leer.txt` | `correccion/Gnn.json` |

Both follow the same rules on grading, failure codes and comments that
the steps above describe. Both write one JSON file per copy:

| Field | What it holds |
|---|---|
| `codigo` | The copy's code |
| `checks` | One entry per rubric check, in the rubric's order (below) |
| `posible_copia`, `motivo_copia` | Whether the copy rule applies, and why |
| `observaciones` | Optional: a concrete oddity a script cannot see (chat text addressed to the user, a change of language), with the page |
| `comentario_general` | Two or three sentences for the group (first pass), or as `decisiones.md` says (second pass) |

Each check holds:

| Field | What it holds |
|---|---|
| `id`, `puntos` | The check and its score, one of the rubric's values |
| `fallo`, `detalle` | The failure code (`OK`, a code of the check's bank, or `OTRO`) and an optional short sentence of specifics. The score must be the one the code is worth |
| `pagina` | The page of the copy where the answer starts, or null if absent |
| `paginas` | Every page the answer uses |
| `medio` | `texto` if the answer is only typed; `imagen` if any of it is a graph, drawing or diagram, handwriting, a photo, a scan or a pasted picture |
| `evidencia` | What the page shows, in English, for the TA |
| `comentario` | Only for `OTRO` and for checks with no failure codes: the comment for the group, in their language. Otherwise it is built from the bank |
| `tipo_duda` | With a flag only: GRAFICO, LECTURA, JUSTIFICACION, INCOMPLETO, ILEGIBLE, CRITERIO or OTRO. It groups the flags into cases for the TA |
| `revisar`, `motivo_revisar` | The flag and its reason, in English. "GRÁFICO:" marks a doubt about reading a graph, "IMAGEN:" a typed-route doubt that needs the image, and "OMISIÓN" a flag set by `comprobar_omisiones.py` |
| `copia` | Only on checks under the copy rule |

They serve every task of the workspace: the message gives each grader its task
folder as `P`, and every path it reads or writes is inside it.

## Appendix B: known pitfalls

### Names the anonymizer cannot see

(Route A only. On route B nothing is removed.) The anonymizer removes what it can recognize in the text: roster names and
IDs, any text that matches the institution's student-ID pattern when `curso.json`
gives one (`student_id_pattern`), and capitalized words
right beside a name on a line of names. With Tesseract, it reads typed text
inside images too. It cannot see handwritten names that OCR misses, or
names of students missing from the roster, which is why you check the
copies in step 2. A roster that covers only some seminars
lets through every other seminar's names. Graders report any name they still
see. Add its area to `anonimizadas/tapar.csv` (step 2) and run the anonymizer
again for that copy (`--again --only G07`).

### The Read tool and PDFs

Claude's Read tool refuses many PDFs, saying "password-protected" for files
that are not encrypted, or "too large", or "too many pages". It refuses the
reading files too whenever it is asked for a range of pages, but reads a
file of up to ten pages whole without trouble. That is why `lectura.py`
splits each copy into files of at most ten pages and the graders read them
whole. If a grader still cannot read one, the omission check reports it.

`lectura.py` builds each copy in a process of its own and tries twice,
because PyMuPDF crashes now and then on large files. If a copy still fails,
it says which: run it again for that code. Delete `lectura/` and `lectura2/`
when grading is over.

### Skipped work

Graders can skip part of their reading and still report that they read
everything. In the benchmark on 20 copies this happened to half the graders that
read pages as separate images, and to none of those reading the files
described above. A grader that handled three copies at once twice left a
check out. `comprobar_omisiones.py` (steps 5 and 6) catches both cases in the
session's logs and the grades. It also catches page numbers beyond the end
of a copy, which would put a note on the wrong page of the original.

### Concurrency

At most 20 subagents run at once. Start the rest as slots free up.

### Graders do not agree with each other

One grader per copy keeps copies apart, but graders apply the same check
differently, for example on whether "approximate readings" need numbers.
Calibration and `decisiones.md` exist to fix that. The spread per check in
`resumen.md` shows where it happened.

### Copy and AI signals

They come from `similitud.py`, which sees only typed text, so a handwritten copy
scores 0 ("not measured"). A solutions-manual score is only as good as the solutions the
script sees: add last year's as `solucion_anterior.pdf` and list it in
`referencias_copia`. Text copied from the textbook's statement makes two copies look
alike: list the textbook PDF in `excluir_similitud`. The graders used to score these
signals by judging the style, and in an earlier problem set they gave a 1 or more to nearly
every copy;
the script is quieter and each score has its evidence. It does not see stylistic cues a
reader would (a change of language, text addressed to the user): the graders note those
in `observaciones`.

### Rate limits and interrupted runs

Waves of at most ten graders, and `estado.py` between them, keep a busy service from
costing a whole run. A grader that fails leaves no valid file, so rerunning exactly the
codes `estado.py` lists is always safe. The omission check reads the logs of the
newest session unless you add `--todas`.

### Groups stay as written

`anonimizadas/grupos.csv` keeps every group a person decided (`fuente`
starting with `a mano`), so a later run, even with a different roster,
cannot change it. Delete the file to have every group worked out again.

### A file that leaves `entregas/`

The key links each code to a file name. If a coded file is renamed or moved
out and a new file with the same name arrives, the new file would take the
old code, and the notes of one group would land on another group's work. In
the course where this was developed that happened once, with a file of the same
common name from another group. The anonymizer stops when a coded file is gone, and holds back an incoming
file with a coded file's name. `comprobar_final.py` compares every original
with its copy before the upload.

### Open files

A PDF open in Acrobat cannot be replaced. The tools say so: close the file
and run them again.

### When a tool fails

An unexpected error prints only its kind, never a path or a name. To see the
full trace, on this computer only, run the same command again with the
environment variable `CORRECCION_DEBUG=1` set.
