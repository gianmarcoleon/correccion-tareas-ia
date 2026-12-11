# correccion-tareas-ia

A workspace for grading university problem sets with an AI coding agent, with a person
reviewing every grade before students see it. You download it once and always open the AI session
in it. The session asks you, on screen, which assignment to work on, creates a folder for it
(`tareas/<name>/`), tells you which files to put there (the statement, the solutions, the grading
criteria, the students' submissions), checks them and asks your settings. Then it follows a written
procedure (`GRADING_GUIDE.md`): it codes the submissions, drafts a
rubric for you to confirm, grades a pilot of 8 to 10 copies, and only after you approve the pilot
grades the rest of the class. Each copy gets its own grader in a fresh context. Scripts, not the model,
check the numbers, flag possible copying and traces of AI, and prepare the grades and commented PDFs
for Moodle.

Created by Juan Carlos Cisneros Pinto and Gianmarco León Ciliotta.

It was built and used for a first-year course with several instructors and teaching assistants,
around 50 group submissions per instructor and problem set. It is meant for one person grading
alone, the instructor, and works with teaching assistants too. **It has been tested only with
[Claude Code](https://claude.com/claude-code).** The rule files for Codex (`AGENTS.md`) and Gemini CLI
(`GEMINI.md`) are there, but nobody has run the procedure with them, and they do not enforce the
privacy rules described below.

A short summary in Spanish is at the end ([Resumen en castellano](#resumen-en-castellano)).

**New to AI tools?** Start with the user guide, a step-by-step walk-through for instructors and TAs:
[USER_GUIDE.md](USER_GUIDE.md) (English) or [GUIA_USUARIO.md](GUIA_USUARIO.md) (castellano).

## What it does

- Imports submissions from Moodle's "download all submissions" ZIP or from a folder of e-mailed files,
  detects duplicates and late versions, and gives each copy a code (`G01`, `G02`…) and its seminar group,
  found from the students' names in the class list and from the group label.
- Optionally anonymizes the copies: names, e-mails and student IDs are redacted from the PDF text, and
  from scanned pages through OCR. Without anonymization (the "direct route"), the copies are only coded.
- Turns each copy into reading files (typed text plus page images) that a grader can read in one go.
- Drafts a rubric from your criteria: checks with points, a bank of failure codes with fixed scores, and
  the comment each code produces. You confirm it, and it is frozen after the pilot.
- Grades with two kinds of subagent defined in `.claude/agents/`: `sonnet_grader` (first pass) and
  `sonnet_final` (second pass, which applies your rulings). Each writes one JSON file per copy.
- Collects the graders' doubts into tables, first by case (one decision for every copy with the same
  doubt) and then copy by copy. You answer them on screen, one question at a time, or in a spreadsheet;
  either way your answers are written into the table and applied by a script, with a backup and a log.
- Checks for skipped files and skipped checks, compares copies with each other and with the answer key,
  and lists signals of AI use. The session proposes what to do about them; nothing about copying or AI
  reaches a student unless you confirm it.
- Writes the final grades and comments onto the original PDFs, fills Moodle's offline grading worksheet
  and builds the feedback ZIPs, then checks everything before you upload.

## Requirements

- An AI coding agent that can start subagents. Only Claude Code has been tried. The graders are set to
  Claude Sonnet 5.5 at high effort; the coordinating session can run on any model.
- Python 3 with [PyMuPDF](https://pymupdf.readthedocs.io/), best in a virtual environment:
  `python3 -m venv ~/correccion-venv && ~/correccion-venv/bin/python -m pip install pymupdf`. The tools run
  with `python -I`, which ignores packages installed with `pip install --user`; tell the session which
  interpreter to use.
- [Tesseract](https://github.com/tesseract-ocr/tesseract), only if you anonymize (it reads scanned pages
  to find names), with the data for your students' language (`spa`, `cat`, `eng`). With Homebrew:
  `brew install tesseract tesseract-lang`. On Windows, install the UB Mannheim build, put the language
  data in its data folder, and set `TESSDATA_PREFIX` to that folder. Without it, you check every image
  by eye.
- Microsoft Word or LibreOffice, only if students submit `.docx` files, which are converted to PDF.
- A Moodle course, for the last step. Any other LMS works up to the point where grades are handed back;
  the upload files are Moodle's formats.
- A Claude account with room for many tokens. This process uses a lot of tokens. A Claude Pro account
  will probably not be enough; we recommend a Max account or an institutional account from your
  university (Team, Enterprise or Education). Institutional accounts also come under different data
  terms (see [Privacy model](#privacy-model)). The start-up asks which account you use, once per
  workspace.
- On a personal account (Pro or Max), turn off the use of your chats for training in your Claude
  account's privacy settings.

In the course where this was developed, both grading passes together cost about $0.45 per copy at API
prices with Sonnet as the grader, against $1.40 to $1.60 with Opus. A benchmark on 20 copies found the
Sonnet graders as close to the TA-reviewed grades as Opus. Your figures will depend on the length of
the assignment and on how many answers are graphs or handwriting.

## Quick start

1. Get the workspace, once (or use GitHub's "Download ZIP" and unzip it):

   ```bash
   git clone https://github.com/<owner>/correccion-tareas-ia.git ~/correccion-tareas-ia
   ```

   Keep it on your own disk, not in a synced cloud folder (OneDrive, Dropbox, Google Drive), unless your
   institution says otherwise: its `tareas/` folder will hold students' work. `tareas/` is git-ignored,
   so nothing in it is ever committed; never push a copy of the workspace with its tasks.
2. Optionally, set `curso.json` (see [Configuration](#configuration)).
3. Open Claude Code **in the workspace folder** (not in a folder inside it or above it) and type
   `/corregir`, or just "empezar". The session asks which assignment to work on and creates its folder,
   `tareas/<name>/`, with `tools/nueva_tarea.py`. It opens that folder for you and says which file goes
   where: `enunciado.pdf` (statement), `solucion.pdf` (answer key), `criterios.md` (grading criteria),
   `preguntas_core.md`, the class list, and the submissions downloaded from Moodle, with how to get each.
4. It checks the files (`tools/arranque.py`), then asks four questions in one screen: the comments'
   language (castellano, català or English), whether to anonymize, whether you grade alone or with
   teaching assistants, and how the comments address the students. Everything else (how to answer the
   graders' doubts, late work, copying and AI, the comments' style, the general grading rules) starts
   with a recommended answer, shown in one summary that you accept or change. A few things are asked
   later, at the step that needs them (the deadline at step 8, say). From the second assignment on, one
   question keeps the earlier one's decisions. Everything goes into the task's `politicas.md`. The
   session applies it; it never decides it.
5. It reminds you that the first run is a pilot, and follows `GRADING_GUIDE.md`, asking you every
   decision on screen. To resume later, open Claude Code in the workspace again and type `/corregir`.

`GRADING_GUIDE.md` is the full procedure, written for both the person grading and the session.

To see the whole flow on invented data before using real submissions, run the example in
[`ejemplo/`](ejemplo/README.md).

## The procedure, step by step

| Step | Who | What happens |
|---|---|---|
| 0. Start-up | session asks, TA answers | `/corregir`: the task folder (`nueva_tarea.py`), the missing files (`arranque.py`) and the settings, written into the task's `politicas.md` |
| 1. Import | session | `anonymize_submissions.py --from <folder>` brings the Moodle download (or e-mailed files) into `entregas/`, without duplicates |
| 2. Code, and anonymize if chosen | session, then TA | Coded copies in `anonimizadas/`, each with its group. The TA chooses, once, between anonymizing and the direct route, and confirms the groups the names could not settle |
| 3. Rubric | session drafts, TA confirms | `rubrica.json` and an audit of the criteria (`correccion/auditoria.md`): what is ambiguous, what is expensive to grade |
| 4. Pilot | session grades 8 to 10 copies, TA rules | The TA grades three of them blind first (`calibracion.py`) and compares; rulings in `correccion/decisiones.md`; the rubric adjusted, then frozen. The approval (`piloto.py aprobar`) unlocks the rest of the class |
| 5. First pass | session | One `sonnet_grader` per copy, in waves that can be resumed; numeric pre-check, omission check, similarity and AI signals |
| 6. TA review and second pass | TA, then session | The TA answers the flags, on screen or in tables (`revision_ta.py`); `sonnet_final` reapplies the rulings where needed, or the pass is skipped |
| 7. Final review | TA | Copying and AI proposals confirmed or reversed, each with the page in front; the audit list (`auditoria.py`: unflagged copies, disagreements with the numeric pre-check, grades near the pass mark) checked; notes copied onto the originals in `final/` |
| 8. Hand back | session prepares, TA uploads | `moodle.py` fills the grading worksheet and builds the feedback ZIPs; `comprobar_final.py` checks them; the TA uploads to Moodle |
| After | session, then TA | `limpieza.py` deletes the copies of the students' work grading left behind, once the appeal period is over |

"TA" is the person grading: usually the instructor alone. The steps marked TA are decisions the session
must ask for, on screen. The grades the AI produces are drafts until a person has reviewed them.

### Moodle integration

`tools/moodle.py` writes into `final/moodle/`:

- the **offline grading worksheet** (`calificaciones.csv`), from the one downloaded from the assignment
  (`hoja_calificaciones.csv`) with "Hoja de calificaciones fuera de línea" (offline grading worksheet)
  turned on. The tool fills the grade column and keeps the rest of the file, including its headers, as
  Moodle wrote it. It checks the assignment's maximum grade against your scale.
- the **feedback ZIPs** for "Archivos de retroalimentación" (feedback files): one folder per student or
  group, named the way Moodle's own download names them, each with the commented PDF. Large classes are
  split into several ZIPs under the upload limit (500 MB by default), never splitting a group. A small
  test ZIP with a single group is built first so you can try the upload.

For group assignments the tool needs the Moodle ids of the groups (`grupos_moodle.txt`); `ARRANQUE.md`
explains how to get them. The exact columns and folder names are documented at the top of
`tools/moodle.py`. The tools were tested with Moodle in Spanish; the English column titles are accepted
too, but that has not been tried with a real course.

## Privacy model

Students' names are in three folders of every task folder: `entregas/` (submissions as received),
`estudiantes/` (the class list and the Moodle worksheet) and `final/` (the originals with the grading
notes, and the upload files). Even the file names there identify students. The model never opens, lists
or searches them, and never lists `tareas/` or a task folder as a whole (`nueva_tarea.py --lista` gives
the tasks' names and progress). Seven scripts
touch them and print only codes, groups and counts: `arranque.py`, `anonymize_submissions.py` (which
also records Moodle's group ids from the download), `notas_a_originales.py`, `moodle.py`,
`hoja_grupos.py` (the class list at step 0, the worksheet at step 8), `comprobar_final.py`, and
`limpieza.py`, which only checks that the upload file exists. The graders read only the coded copies in
`anonimizadas/`, through the reading files.

This is enforced at three levels. The rule files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`) tell the model
what it may not do. In Claude Code, `.claude/settings.json` also denies the model's file tools any path
in those folders, in every task, and refuses any shell command that names them. And a hook,
`tools/guardia.py`, wired in the same file, blocks the commands that would reach those files without
naming them: recursive listings and searches (`find`, `ls -R`, `grep -r`…), globs into `tareas/`, and
Glob or Grep inside it. The hook needs `python3` or `python` on the PATH; if neither is found it cannot
run.

Grading leaves copies of the students' work in the task folder (the coded copies, the reading files,
page pictures, the graders' files), and Claude Code keeps a transcript of every session on your
computer. After hand-back, `tools/limpieza.py` lists them and, once the appeal period is over, deletes
them (`--borrar`; `--borrar-registros` for this task's transcripts, run from a terminal with Claude Code
closed).

The account matters too. This process uses a lot of tokens. A Claude Pro account will probably not be
enough; we recommend a Max account or an institutional account from your university (Team, Enterprise
or Education). Personal accounts (Pro, Max) and institutional ones come under different data terms:
with a personal one, turn off training and check how long Anthropic keeps chats in its privacy policy;
with an institutional one, the terms are those your university agreed. Ask your university whether it
has approved the account for students' work.

All the student work is inside `tareas/`, which is git-ignored: the workspace can be a git clone and be
updated with `git pull` without any student file being committed. Keep the workspace out of synced
cloud folders unless your institution has approved one for student work.

Copying and AI decisions are proposals: the session writes them in a table and a TA confirms or
reverses each one. Every grade is a draft until the TA has gone through the flags.

### Limits

- The settings block works only when the Claude Code session starts in the workspace. Started in a task
  folder or in a folder above, the session loads none of it. A task's name must not contain `entregas`,
  `estudiantes` or `final` (`nueva_tarea.py` refuses such names), since the block refuses every command that names them.
- It cannot stop a program the session writes and runs, which is also how the seven scripts read the
  folders. The hook is a second line of defence, not a sandbox. The rules are instructions the model follows, not a sandbox. On Windows nothing blocks access
  at the operating-system level.
- The coded copies are sent to the model provider to be graded. On the direct route they keep the names
  written in them. Check your institution's rules and your agreement with the provider (data retention,
  training) before using it with real students' work. Anonymizing reduces what is sent; it does not
  guarantee that no name survives (`GRADING_GUIDE.md`, appendix B, lists what the anonymizer cannot see,
  such as names in handwriting or inside images).
- Graders disagree with each other and with themselves on borderline answers, especially graphs and
  handwriting. The pilot, the failure-code bank and the TA review exist because of this.
- The similarity and AI signals are leads, not proof.
- Group labels must have the form `S101 G1` (seminar and group). `tools/hoja_grupos.py` converts other
  labels, but courses organized differently will need changes in the tools.
- Cowork-style modes or a chat with the folder attached can see every subfolder and do not read these
  rules. Do not use them for this.

## Configuration

`curso.json`, in the workspace, applies to every task. A task that needs other settings can have its
own, `tareas/<name>/curso.json`, which then replaces the workspace's whole (not key by key). Every key
is optional, and a missing file means the defaults:

```json
{
  "course_name": null,
  "student_id_pattern": null,
  "moodle_zip_limit_mb": 500
}
```

- `course_name`: free text, shown at start-up; nothing depends on it.
- `student_id_pattern`: a regular expression for your institution's student IDs, written as a JSON
  string (backslashes doubled), redacted when anonymizing whether or not the student is on the class
  list: for IDs made of a letter and seven digits, `"[A-Za-z]\\d{7}"`. With `null`, IDs are not
  redacted beyond what the class list gives.
- `moodle_zip_limit_mb`: the largest file your Moodle accepts for "Subir múltiples archivos de
  retroalimentación en un ZIP (Upload multiple feedback files in a zip)", in MB. Default 500;
  `moodle.py` keeps each ZIP 4% under it.
- `moodle_decimal`: `","` or `"."`, the decimal separator of the grades written into the worksheet.
  Leave it out (or `null`) and `moodle.py` takes the one the worksheet itself uses.
- `cuenta` and `aprobacion_institucional`: written by the start-up, once per workspace, from your
  answers to the account question (which Claude account, and whether the university approved it).
  No tool uses them.

From inside a task folder, `python -I ../../tools/curso.py .` prints the settings in force there.

What the person grading decides goes in the task's `politicas.md`, copied from
`plantillas/politicas.md` (the form, with the recommended answers already in) and confirmed or changed
by the start-up; then in the rubric, and in `criterios.md`. Most of `politicas.md` carries over to the
next assignment (`nueva_tarea.py "<name>" --desde "<earlier task>"`, which the start-up offers); its
last section, "## Esta tarea" (individual or group, e-mail, deadline, grace), starts blank for every
task and is asked at the step that needs it.

## Folder and file names

The procedure was written in Spanish and the file names stayed in Spanish:

| Name | Meaning |
|---|---|
| `tareas/<name>/` | one assignment's task folder (git-ignored) |
| `plantillas/` | templates copied into new tasks (`politicas.md`) |
| `entregas/` | submissions as received (private) |
| `estudiantes/` | class list and Moodle worksheet (private) |
| `final/` | originals with grading notes, upload files (private) |
| `anonimizadas/` | coded copies, anonymized or not; the only copies graders read |
| `lectura/`, `lectura2/` | reading files for the first and second pass |
| `correccion/` | rubric, rulings, grader outputs, review tables, grades |
| `enunciado.pdf`, `solucion.pdf`, `criterios.md` | statement, answer key, grading criteria |
| `preguntas_core.md` | exact wording of textbook exercises the statement cites by number |
| `politicas.md` | the assignment's settings and policies |
| `decisiones.md` | rulings made during grading |
| `arranque`, `revision`, `pasada`, `notas`, `tardías` | start-up, review, pass, grades, late |

## Repository layout

```
├── README.md           this page
├── LICENSE             MIT
├── USER_GUIDE.md       step-by-step guide for users new to AI (GUIA_USUARIO.md in Spanish)
├── GRADING_GUIDE.md    the full procedure
├── ARRANQUE.md         what the session asks for at start-up
├── AGENTS.md           rules for the session (CLAUDE.md and GEMINI.md load the same rules)
├── curso.json          course settings, the default for every task
├── plantillas/
│   └── politicas.md    the policy form, copied into each new task
├── .claude/
│   ├── settings.json   denies the model access to the private folders; runs the guard hook
│   ├── skills/corregir the start-up questions (/corregir)
│   └── agents/         the two graders
├── tools/              the scripts (nueva_tarea.py creates a task)
├── tests/              tests of the scripts
├── ejemplo/            an invented assignment to try the flow end to end
└── tareas/             your assignments, one folder each (git-ignored; created by nueva_tarea.py)
```

## License

MIT: see [LICENSE](LICENSE). The example in `ejemplo/` is invented; it may be reused under the same terms.

## Resumen en castellano

Creada por Juan Carlos Cisneros Pinto y Gianmarco León Ciliotta.

Espacio de trabajo para corregir tareas universitarias con un agente de IA, con una persona que revisa
cada nota antes de que llegue a los estudiantes. Se descarga una vez y la sesión de IA se abre siempre en
él: con `/corregir` pregunta en pantalla qué tarea corregir, le crea una carpeta (`tareas/<nombre>/`),
dice qué archivos poner en ella, los comprueba y pregunta los ajustes en una pantalla de cuatro preguntas
(idioma de los comentarios, castellano, català o English; anonimizar o no; corregir solo o con
asistentes; el trato a los estudiantes). El resto viene con un valor recomendado, que se acepta o se
cambia en un resumen, y se conserva de una tarea a la siguiente. Después sigue `GRADING_GUIDE.md`: codifica las entregas (y las anonimiza si se
elige), redacta una rúbrica que se confirma, corrige un piloto de 8 a 10 copias y solo después del visto
bueno corrige el resto, con un corrector nuevo por copia. Unos scripts comprueban las cifras, las
omisiones y las señales de copia y de IA; las dudas de los correctores se contestan en pantalla, una a
una, o en una tabla. Al final se generan la hoja
de calificación y los ZIP de comentarios para Moodle.

Requisitos: Python 3 con PyMuPDF; Tesseract solo para anonimizar; Word o LibreOffice para entregas en
.docx. Solo se ha probado con Claude Code. Este proceso consume muchos tokens. Con una cuenta Claude Pro
probablemente no tendrá suficientes; se recomienda una cuenta Max o una cuenta institucional de su
universidad (Team, Enterprise o Education), que además tiene otras condiciones de uso de los datos.

Privacidad: `entregas/`, `estudiantes/` y `final/` de cada tarea quedan cerradas a la IA (las reglas de `AGENTS.md` y,
en Claude Code, las de `.claude/settings.json`); solo siete scripts las tocan y muestran únicamente códigos,
grupos y recuentos. Las notas de la IA son borradores para el TA, y nada sobre copia o IA llega a un
estudiante sin su confirmación. Todo el trabajo de los estudiantes está en `tareas/`, que git ignora. Límites: el bloqueo solo funciona si
la sesión empieza en el espacio de trabajo, no impide que la sesión ejecute un programa propio, y las copias codificadas se envían al proveedor
del modelo para corregirlas, así que conviene revisar las normas de la propia universidad antes de usarlo.
La guía paso a paso para quien no ha usado IA está en [GUIA_USUARIO.md](GUIA_USUARIO.md). Para probarlo con datos inventados, véase `ejemplo/`.
