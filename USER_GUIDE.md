# User guide

*Versión en castellano: [GUIA_USUARIO.md](GUIA_USUARIO.md).*

This guide is for the instructor or teaching assistant (from here on, the TA) who will grade an
assignment with this package and has not used AI tools before. It explains what to install, how to set
up the folder for one assignment, what to download from Moodle and where to put it, how to start the
grading, what the system does at each step, and how to hand the grades and comments back through Moodle.

The full technical guide is `GRADING_GUIDE.md`. You do not need to read it: the AI follows it. This guide
covers what you see and what you decide.

## 1. What it does and what it does not do

The package is a folder with instructions and programs. You put the statement, the answer key, the
grading criteria and the students' submissions in it. Then you open an AI assistant, Claude Code, in that
folder and tell it to follow the guide. The assistant:

- gives each submission a code (G01, G02…) and works out its group;
- if you ask for it, covers the students' names in the copies the AI will read;
- drafts a rubric from your criteria, which you review and approve;
- grades a pilot of 8 to 10 copies first, and grades the rest only once you approve the pilot;
- asks you, in a table, about every doubt it cannot settle;
- prepares the grading worksheet and the commented PDFs for upload to Moodle.

What it does not do: it uploads nothing to Moodle, sends no e-mail, decides no policy (late work, copying,
use of AI) and sets no final grade. Every grade is a draft until you have reviewed it. Nothing about
copying or AI use reaches a student unless a TA confirms it.

It has been tested only with Claude Code. Before using it on real submissions, try it on the example
assignment (section 10).

## 2. What to install (once)

1. **Claude Code.** Anthropic's tool that reads the folder and runs the programs. The simplest way is the
   Claude desktop app (claude.ai/download), **Code** tab. You need a Claude account with access to Claude
   Code (a paid plan, or an API account). In your account's privacy settings, turn off the use of your
   chats for training models.
2. **Python 3 and PyMuPDF.** Python runs the programs in `tools/`; PyMuPDF lets them read and write PDFs.
   The safest way is to install them in an environment of their own (a "virtual environment"), which does
   not depend on how the computer is set up. On a Mac, open the Terminal app and type these two lines, one
   at a time:

   ```bash
   python3 -m venv ~/correccion-venv
   ```

   ```bash
   ~/correccion-venv/bin/python -m pip install pymupdf
   ```

   If the Mac offers to install the developer tools, accept and repeat. On Windows, install Python from
   python.org (tick "Add Python to PATH") and type in the command prompt
   `python -m venv %USERPROFILE%\correccion-venv`, then
   `%USERPROFILE%\correccion-venv\Scripts\python -m pip install pymupdf`.

   From then on, the Python to use is `~/correccion-venv/bin/python` (on Windows,
   `%USERPROFILE%\correccion-venv\Scripts\python`). Section 6 explains how to tell the AI.
3. **Tesseract** (optional). Needed only if you anonymize the copies: it reads the text of scanned pages
   and images to find names. On a Mac with Homebrew: `brew install tesseract tesseract-lang`.
4. **Word or LibreOffice** (optional). Only if students submit .docx files, which are converted to PDF.

Then download this package from GitHub (**Code → Download ZIP**) and unzip it on your computer. That
folder is the template: do not grade inside it, make one copy per assignment.

## 3. Setting up the folder for one assignment

Copy the template and name it after the assignment, for example `PS3`. Keep it on your computer, outside
folders that sync with the cloud (OneDrive, Dropbox, Google Drive), unless your institution has approved a
shared drive for student work. You do not need to copy the `ejemplo/` folder.

When it is ready, the folder looks like this. What comes with the template is left alone; you add what is
marked "you":

```
PS3/
├── enunciado.pdf          you: the assignment's statement
├── solucion.pdf           you: the answer key
├── criterios.md           you: the grading criteria
├── preguntas_core.md      you: the exact wording of textbook exercises the statement cites
├── preguntas_core/        you: screenshots of those exercises (if any)
├── politicas.md           you: the general rules (section 5)
├── curso.json             you, optional: course settings (section 3.3)
├── entregas/              private: the submissions arrive here (the program does it)
├── estudiantes/           private: the class list and Moodle's grading worksheet
├── GRADING_GUIDE.md, ARRANQUE.md, AGENTS.md, CLAUDE.md, GEMINI.md, TA_START.md
├── .claude/               Claude Code's rules and graders (a hidden folder)
└── tools/                 the programs
```

More folders appear while grading: `anonimizadas/` (the coded copies the AI reads), `lectura/` and
`lectura2/` (the copies prepared for each pass), `correccion/` (rubric, rulings, grades and review tables)
and `final/` (private: the originals with the grading, and the files for Moodle).

File and folder names are in Spanish and cannot be changed: the programs look for them by name.

### 3.1. The three documents of the assignment

- `enunciado.pdf` and `solucion.pdf`: the version the students received and the full answer key, with
  exactly these names.
- `criterios.md`: what each part is worth and how partial credit works. It is a plain text file; any
  editor will do (TextEdit in plain-text mode, Notepad). If you have it in Word, put the .docx in the
  folder and ask the AI to convert it. For example:

  ```
  Exercise 1 (4 points)
  a) Equilibrium (1 point): P = 30 and Q = 60. 0.5 if set up correctly but miscalculated.
  b) Elasticity (1 point): -1, with the formula. 0.5 without interpreting the result.
  ...
  ```

  The more concrete the criteria (what counts as a complete answer, what is worth half), the fewer doubts
  the AI will have.
- `preguntas_core.md`: if the statement says "do exercise 4.2 of the textbook", copy that exercise's exact
  wording here, with screenshots in `preguntas_core/`. If it cites none, write "none".

### 3.2. The general rules

`politicas.md` is explained in section 5.

### 3.3. Course settings (`curso.json`, optional)

Three settings, all optional: the course name; the pattern of your institution's student IDs, covered when
anonymizing (for example `"u\\d{6}"` for IDs like u123456); and the largest file your Moodle accepts
(500 MB by default). If unsure, leave it as it comes.

## 4. What to download from Moodle and where to put it

You do the downloads, in the browser, never the AI. Before downloading, set Moodle to **Español** (user
menu → Language) if you can: the programs read the column titles in Spanish. English titles are accepted
but have not been tried on a real course. The menu names below are Moodle's Spanish ones, with the English
in parentheses.

At the start you need two things:

1. **The submissions.** In the Moodle assignment: **Ver todos los envíos (View all submissions)** →
   **Acción de calificación (Grading action)** menu → **Descargar todas las entregas (Download all
   submissions)**. You get a ZIP with one folder per group. Unzip it **outside** the assignment's folder
   (Downloads is fine) and tell the AI where it is: it brings the files into `entregas/` without
   duplicates. Submissions that came by e-mail go in another folder, also outside, with the group in the
   file name ("S101G6 Tarea 3.pdf").
2. **The class list.** In the course: **Participantes (Participants)**, filter by the role Student, show
   all, and at the bottom of the table **Descargar datos de la tabla como (Download table data as)** →
   **Valores separados por comas (Comma separated values, .csv)**. Save it as `estudiantes/roster.csv`.
   It must have the columns for first name, last name and groups, and every student whose work you grade.

At the end, to hand the grades back, you need two more (the AI reminds you):

3. **The grading worksheet.** In the assignment's settings, turn on **Hoja de calificaciones fuera de
   línea (Offline grading worksheet)** and, as a feedback type, **Archivos de retroalimentación (Feedback
   files)**. Then: **Ver todos los envíos** → **Acción de calificación** → **Descargar hoja de
   calificaciones (Download grading worksheet)**. Save it as `estudiantes/hoja_calificaciones.csv`. Check
   that the maximum grade is your rubric's (usually 10).
4. **Moodle's group numbers** (group assignments only). Moodle identifies each group by an internal number
   that is not in the class list. On **Participantes → Grupos (Participants → Groups)**, open the browser's
   console (in Chrome: Option+Command+J on a Mac, Ctrl+Shift+J on Windows; the first time, type
   `allow pasting`), paste this line and press Enter:

   ```
   [...document.querySelectorAll('#groups option')].map(o => o.value + ',' + o.text).join('\n')
   ```

   Copy the result into a file `grupos_moodle.txt` in the assignment's folder. Never work out a number from
   the others: a wrong number sends one group's PDF to another group.

Groups must be named like `S101 G1` (seminar and group number). If your course names them another way (701A,
for instance), the AI has a program that converts them; tell it at the start.

## 5. The general rules: `politicas.md`

Before the pilot, fill in `politicas.md` with what the instructor has decided. It is a form: every line that
ends in a colon waits for an answer. If something is not decided, write "undecided" and the AI will ask
again. The AI applies these rules; it never decides them.

| Section | What is decided |
|---|---|
| Late work | Deadline, grace period, penalty (the programs apply half the grade) and who excuses a late submission |
| Submissions by e-mail | Whether e-mailed submissions are accepted and how the group is identified |
| Students without a group | What to do with a student with no group, or in two |
| Copying and use of AI | What partial copying, an obvious AI copy-paste and a suspicion of AI use cost; who decides; the message students read |
| Comments students read | How to address the group, the tone, the length, words to avoid, whether a comment may give the right answer |
| General grading rules | Errors carried forward, results without working, rounding and units, graphs, illegible answers, partial credit |
| Groups named with letters | Whether groups are named with letters and how to convert them |
| Solo para esta carpeta | The comments' language and the standard message about AI |

The AI uses these answers to draft the rubric (how comments are written, which mistakes cost points), so
they save time in the pilot.

## 6. Starting the grading

1. Open the Claude app, **Code** tab, and start a **local** session by choosing the assignment's folder
   (`PS3`). It must be that folder, not the one above: the privacy rules load only from the folder where the
   session starts. Do not use a cloud session or an ordinary chat with the folder attached.
2. Type: **Follow GRADING_GUIDE.md. Use ~/correccion-venv/bin/python for every command.** (The second
   sentence tells it which Python has PyMuPDF; on Windows, use the path from section 2.)
3. The AI runs a start-up program and replies with:
   - a reminder that the first run is a pilot of 8 to 10 copies;
   - the list of missing files, with how to download each one from Moodle;
   - the items of `politicas.md` still blank.

   Answer what it asks, or say "later" for what can wait.
4. Before it touches the submissions, it asks whether you want to **anonymize** the copies (section 7.1).
5. Stop whenever you like. To continue another day, open a new session in the same folder and type:
   **Follow GRADING_GUIDE.md and continue at step N** (the step where you stopped). The AI checks the
   folder first.

**Permissions.** Claude Code asks for your permission before it runs each program. Normal commands look
like `python3 -I tools/lectura.py . lectura`: you can allow them. If the AI ever asks to open, list or
search inside `entregas/`, `estudiantes/` or `final/`, say no: only the programs in `tools/` may read those
folders, and they show only codes, groups and counts. The folder's settings already block that access, but
it is worth knowing.

You can write to the AI in plain language, as to a colleague: "grade only seminars S101 and S102",
"exercise 3 does not count", "explain this doubt to me".

## 7. How it works, step by step

The AI follows nine steps. Those that say **you** need your decision; the AI does not go on without it.

| Step | What happens | What you do |
|---|---|---|
| 0. Start-up | Checks which files are there and what is missing | Provide the files and fill in `politicas.md` |
| 1. Import | Brings the submissions from Moodle and e-mail into `entregas/`, without duplicates | Nothing, except saying where they are |
| 2. Code | Gives each submission a code and its group; anonymizes if you chose to | Choose whether to anonymize; fill in the groups it could not work out |
| 3. Rubric | Drafts the rubric and a report on the criteria (what is ambiguous, what is costly to grade) | Review and approve the rubric |
| 4. Pilot | Grades 8 to 10 varied copies and shows you the doubts | Rule on each doubt; adjust the comments; approve the pilot |
| 5. First pass | Grades the rest, one grader per copy, in waves | Nothing (it can take a while) |
| 6. Review and second pass | Sends you the doubts in tables; applies your rulings | Answer the tables |
| 7. Final review | Proposes what to do about possible copying and AI use; picks copies at random for you to check | Confirm or reverse each proposal |
| 8. Hand back | Prepares the grading worksheet and the ZIPs for Moodle, and checks everything | Upload the files to Moodle |

### 7.1. Anonymize or not

This is the first decision, taken once per assignment.

- **Without anonymizing (the direct route).** Copies get a code and a group but keep the names written in
  them. It is quicker and there is nothing to check by eye. The AI sees the names, although it never repeats
  them or writes them in comments.
- **Anonymizing.** A program covers the names, e-mails and student IDs it finds. When it finishes, it gives
  you a review PDF with the pages where a name could remain; you look through it and tell the AI where to
  cover what slipped through. The program cannot read handwriting.

Either way, the private folders stay closed to the AI.

### 7.2. The rubric

The AI turns your criteria into a list of checks. Each has its points and a short list of typical mistakes,
each mistake with its score and the sentence the student will read. Two copies with the same mistake get the
same score and the same comment. The AI also writes `correccion/auditoria.md`, a report on the criteria that
points out what is ambiguous and which questions will be costly to grade (graphs, handwriting). You review
the rubric and correct it where needed.

### 7.3. The pilot

The AI picks 8 to 10 copies that cover what the class will bring and grades them. It shows you every doubt
and every case the rubric did not foresee. You decide, and your decisions are kept as general rules in
`correccion/decisiones.md` ("in part 2b, judge against the group's own numbers"), not as loose grades.
After the pilot the rubric is frozen: a later change is a new rule, with a date, applied to everyone.

### 7.4. The first pass

Each copy is graded by a separate grader that starts from scratch and sees only that copy. Programs also
check three things: that the expected figures appear in the copies, that no grader skipped a part, and which
copies resemble each other or the answer key, or carry traces of AI. If the session is interrupted, the next
one picks up where it stopped.

### 7.5. Reviewing the doubts

Doubts come to you in tables (.csv files you open with Excel or LibreOffice), never through the chat:

1. **By case.** `correccion/revision/casos.csv` groups identical doubts: same part, same kind of doubt, same
   proposal. In the `decision` column write `ok` (accept the proposal), a score (`0.5`), `full`, `half` or
   `none`, or `copia` to decide that case copy by copy. If you change the proposal, write the general rule in
   `regla`, as a grader should apply it.
2. **Copy by copy.** What is left comes in a table with one row per doubt, filled in the same way.

Save the table and tell the AI to apply it. A program checks every row against the rubric before changing
anything and keeps a backup. If needed, the AI runs a second pass that applies the new rules to the copies
already graded; if not, it skips it.

With several TAs, each gets the table for their own seminars (`correccion/tas.csv` says who has which).

### 7.6. Copying and AI use

The AI accuses no one. It reviews the programs' signals and the pages, and proposes, group by group, one of
three things: `COPIA` (copied from another group or a solution), `COPIA_IA` (an obvious copy-paste from an
AI) or `AVISO_IA` (a suspicion of AI use; a note only, no points lost). Each TA confirms (`ok`) or reverses
(`no`) every proposal in a table. What each case costs is what `politicas.md` says. Students read only the
standard message in `politicas.md`, nothing more.

### 7.7. Options you can ask for

- Not anonymizing, or anonymizing (7.1).
- Skipping the second pass when your rulings change no grade already given.
- Grading only some seminars, or some copies.
- Comparing with another instructor's copies of the same assignment, when each has a folder.
- Halving the grade of late submissions (`correccion/tardias.csv`).
- Writing the grades on another scale when the Moodle assignment is not out of 10 (out of 100, say).
- Individual assignments instead of group ones (a format not yet tried in Moodle).

## 8. The result

At the end the folder holds:

- `correccion/notas.csv`: one row per copy, with the points of each block, the final grade and the marks
  (confirmed copying, AI notice, similar pairs).
- `correccion/resumen.md`: a summary of the grading (averages, doubts, rulings).
- `correccion/S101_G1_comentado.pdf` and so on: each copy with its grade and comments, on the coded copy,
  named after its group.
- `final/`: the original submissions with the grading on top, which is what students receive.
- `final/moodle/`:
  - `calificaciones.csv`, Moodle's grading worksheet with the grades filled in;
  - `retroalimentacion_prueba.zip`, with a single group, to test;
  - `retroalimentacion_1.zip` and so on, with the commented PDFs, under the size limit.

Before you upload anything, the AI runs a final check. It prints one line per check: OK, CHECK (something
you must confirm, such as a group set by hand) or FAIL (something to fix). Upload nothing while there is a
FAIL.

`final/` and `estudiantes/` hold students' names. You may open them; the AI may not.

## 9. Uploading to Moodle

In the Moodle assignment, **Ver todos los envíos** → **Acción de calificación**, in this order:

1. **The grades.** **Subir hoja de calificaciones (Upload grading worksheet)**, with the file
   `final/moodle/calificaciones.csv`. Tick **Permitir actualizar los registros que han sido modificados más
   recientemente en Moodle que en la hoja de cálculo (Allow updating records that have been modified more
   recently in Moodle than in the spreadsheet)**. Without it, Moodle silently skips many students. The
   preview must list only your groups' students.
2. **The test ZIP.** **Subir múltiples archivos de retroalimentación en un ZIP (Upload multiple feedback
   files in a zip)**, with `retroalimentacion_prueba.zip`. Before saving, Moodle shows who gets which file:
   check that they are the test group's students.
3. **The other ZIPs**, one after another.
4. **The check.** In **Ver todos los envíos**, see that every graded student has a grade and a file.

Uploading the same file twice does no harm.

## 10. Trying the example assignment first

The `ejemplo/` folder holds an invented assignment (a market with a tax), with four fictitious submissions,
an invented class list and an invented Moodle worksheet. Everything is invented: there is no real data. You
can try it in two ways:

- **Without AI, in a minute.** A program builds a test folder and runs every step with simulated grader
  answers. In Terminal, inside the package's folder:

  ```bash
  ~/correccion-venv/bin/python -I ejemplo/probar.py
  ```

  At the end it says where the test folder is, so you can look at the grades, the commented PDFs and the
  files for Moodle.
- **With the real AI.** Adding `--solo-preparar` to that command leaves the folder ready just before
  grading. Open Claude Code in that folder and type the same as in section 6. Grading the four copies costs
  little and shows what the questions, tables and permission prompts look like.

`ejemplo/README.md` has the details.

## 11. If something goes wrong

- **The AI says a file is missing.** Check its exact name and folder (section 3).
- **The session was cut off.** Open a new one in the same folder: "Follow GRADING_GUIDE.md and continue at
  step N". The grading already done is not lost.
- **Your account's usage limit ran out.** Wait and continue; the AI picks up the copies still to grade.
- **A group is missing or has the wrong group.** Fix it in `anonimizadas/grupos.csv`, writing in the
  `fuente` column how you know it ("a mano: Moodle, 5 Nov"), never a name.
- **You disagree with a grade.** Say so in the review of doubts; the decision is written as a rule and
  applied to every copy with the same case.

## 12. Privacy and limits

- The AI never opens `entregas/`, `estudiantes/` or `final/`. The folder's rules say so, and Claude Code
  blocks it with `.claude/settings.json`, but only when the session starts in the assignment's folder.
- The coded copies are sent to the model provider (Anthropic) to be graded. Without anonymizing, they carry
  the names the students wrote in them. Check your institution's rules before using it on real submissions.
- Graders make mistakes, especially with graphs and handwriting. That is why there is a pilot, review tables
  and your review.
- The copying and AI signals are leads, not proof.
- It has been tested only with Claude Code and with Moodle in Spanish.
