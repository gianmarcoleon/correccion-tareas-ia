# User guide

*Versión en castellano: [GUIA_USUARIO.md](GUIA_USUARIO.md).*

This guide is for the instructor who will grade a course's assignments with this package and has not
used AI tools before. Grading alone is the usual case; if you have teaching assistants, section 7.6 says
what changes. The guide explains what to install, where to keep the workspace, what to download from
Moodle and where to put it, how to start, what the system asks you at each step, how to hand the
grades and comments back through Moodle, and what to delete at the end.

The full technical guide is `GRADING_GUIDE.md`. You do not need to read it: the AI follows it. There
"TA" means the person grading, which is usually you. This guide covers what you see and what you
decide.

## 1. What it does and what it does not do

The package is a folder with instructions and programs, the workspace. You download it once and it
serves every assignment of the course. You open an AI assistant, Claude Code, in it and type
`/corregir`. The assistant asks you on screen which assignment you want to grade, creates a folder for
it and tells you which files to put inside: the statement, the answer key, the criteria, the class list
and the submissions. Then it:

- gives each submission a code (G01, G02…) and works out its group;
- if you ask for it, covers the students' names in the copies the AI will read;
- drafts a rubric from your criteria, which you review and approve;
- grades a pilot of 8 to 10 copies first, and grades the rest only once you approve the pilot;
- asks you about every doubt it cannot settle, with the page in front of you, on screen or in a table,
  as you prefer;
- gives you a list of copies to check by hand, in case a grader was wrong without doubting;
- prepares the grading worksheet and the commented PDFs for upload to Moodle.

What it does not do: it uploads nothing to Moodle, sends no e-mail, decides no policy (late work, copying,
use of AI) and sets no final grade. Every grade is a draft until you have reviewed it. Nothing about
copying or AI use reaches a student unless you confirm it.

It has been tested only with Claude Code. Before using it on real submissions, try it on the example
assignment (section 10).

## 2. What to install (once)

1. **Claude Code.** Anthropic's tool that reads the folder and runs the programs. The simplest way is the
   Claude desktop app (claude.ai/download), **Code** tab. You need a Claude account with access to Claude
   Code (a paid plan, or an API account).

   This process uses a lot of tokens. A Claude Pro account will probably not be enough; we recommend a
   Max account or an institutional account from your university (Team, Enterprise or Education).
   Institutional accounts also come under different data terms: the ones your university agreed with
   Anthropic (section 12).

   With a personal account (Pro or Max), turn off the use of your chats for training models in your
   account's privacy settings. The first time you use the workspace, the session asks which account you
   have (section 6.1).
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

   If you install it at those paths, the AI finds it by itself (section 6.3). Claude Code's privacy guard
   (section 12) uses Python too: the command `python3` or `python` must work in Terminal or the command
   prompt.
3. **Tesseract** (optional). Needed only if you anonymize the copies: it reads the text of scanned pages
   and images to find names. On a Mac with Homebrew: `brew install tesseract tesseract-lang`.
4. **Word or LibreOffice** (optional). Only if students submit .docx files, which are converted to PDF.

## 3. The workspace and the task folders

### 3.1. Download it once

Download this package from GitHub (**Code → Download ZIP**) and unzip it. The folder you get is your
workspace; you may rename it. Keep it on your own disk, outside folders that sync with the cloud
(OneDrive, Dropbox, Google Drive), unless your institution has approved a shared drive for student work:
the submissions of all your assignments will go inside it.

Do not download it again for each assignment, and do not make copies of it. Every assignment lives
inside it, each in its own folder.

### 3.2. What it looks like after two assignments

The assignments go in the `tareas/` folder, one folder per assignment ("tarea"). You do not create them:
the session does when you start a new assignment (section 6), and then opens that folder in Finder (Mac)
or File Explorer (Windows) so you can put your files in it.

This is the workspace after two assignments. What is marked "you" you add; the rest comes with the
package or is made by the session. The folders marked "private" hold students' names: the AI never
opens them.

```
correccion-tareas-ia/            the workspace
├── GRADING_GUIDE.md, ARRANQUE.md, README.md, AGENTS.md, CLAUDE.md, GEMINI.md…
├── curso.json                   course settings, for every assignment (section 3.4)
├── plantillas/politicas.md      the settings form copied into each new assignment
├── .claude/                     rules, start-up questions and graders (a hidden folder)
├── tools/                       the programs
├── ejemplo/                     the invented assignment (section 10)
└── tareas/
    ├── Tarea 1/
    │   ├── enunciado.pdf        you: the statement
    │   ├── solucion.pdf         you: the answer key
    │   ├── criterios.md         you: the grading criteria
    │   ├── preguntas_core.md    you: the textbook exercises the statement cites
    │   ├── preguntas_core/      you: screenshots of those exercises (if any)
    │   ├── politicas.md         this assignment's settings; the session writes your answers
    │   ├── estudiantes/         private. You: roster.csv and, at the end, hoja_calificaciones.csv.
    │   │                        The session adds grupos_moodle.txt when it brings the submissions in
    │   ├── entregas/            private: the submissions (the session brings them in)
    │   ├── anonimizadas/        the coded copies the AI reads
    │   ├── lectura/, lectura2/  the copies prepared for each pass
    │   ├── correccion/          rubric, rulings, grades, doubt tables
    │   └── final/               private: the graded originals and the files for Moodle
    └── Tarea 2/
        └── …                    the same
```

`anonimizadas/`, `lectura/`, `lectura2/`, `correccion/` and `final/` appear by themselves during
grading.

### 3.3. What you put in each assignment's folder

File and folder names are in Spanish and cannot be changed: the programs look for them by name. When it
creates the assignment, the session gives you this same list.

At the start:

- `enunciado.pdf` and `solucion.pdf`: the version the students received and the full answer key, with
  exactly these names.
- `criterios.md`: what each part is worth and how partial credit works. It is a plain text file; any
  editor will do (TextEdit in plain-text mode, Notepad). If you have it in Word, put `criterios.docx` in
  the folder and the AI converts it. For example:

  ```
  Exercise 1 (4 points)
  a) Equilibrium (1 point): P = 30 and Q = 60. 0.5 if set up correctly but miscalculated.
  b) Elasticity (1 point): -1, with the formula. 0.5 without interpreting the result.
  ...
  ```

  The more concrete the criteria (what counts as a complete answer, what is worth half), the fewer doubts
  the AI will have.
- `preguntas_core.md`: if the statement says "do exercise 4.2 of the textbook", copy that exercise's exact
  wording here, with screenshots in the subfolder `preguntas_core/`. If it cites none, write "none".
- `estudiantes/roster.csv`: the class list, inside the subfolder `estudiantes/` (section 4).

You do not put the submissions in by hand. Unzip Moodle's download outside the workspace and the session
brings them into `entregas/` (section 4).

Optional: `solucion_anterior.pdf`, last year's answer key if it circulates among students, and the
assignment's own `curso.json` (section 3.4).

At the end, to hand the grades back: `estudiantes/hoja_calificaciones.csv`. The session asks for it when
it is needed.

### 3.4. Course settings (`curso.json`, optional)

The workspace's `curso.json` applies to every assignment. Its settings are optional: the course name; the
pattern of your institution's student IDs, covered when anonymizing (for example `"u\\d{6}"` for IDs like
u123456); the largest file your Moodle accepts (500 MB by default); and `moodle_decimal`, the decimal
comma or point of the grades in Moodle's worksheet, only if the one the program takes from the worksheet
itself is wrong (section 9). If unsure, leave it as it comes.

The first time, the session adds two keys, `cuenta` and `aprobacion_institucional`, with your answers
about the Claude account (section 6.1). No program uses them: they are there so the question is not
asked again.

An assignment that needs other settings can have its own `curso.json` in its folder, which then replaces
the workspace's whole.

## 4. What to download from Moodle and where to put it

You do the downloads, in the browser, never the AI. Before downloading, set Moodle to **Español** (user
menu → Language) if you can: the programs read the column titles in Spanish. English titles are accepted
but have not been tried on a real course. The menu names below are Moodle's Spanish ones, with the English
in parentheses. Files from the browser land in Downloads: move them into the assignment's folder with
Finder or File Explorer. If you do not know how to get a file, choose "I need help downloading them from
Moodle" on the files screen and the session walks you through them one at a time.

At the start you need two things:

1. **The submissions.** In the Moodle assignment: **Ver todos los envíos (View all submissions)** →
   **Acción de calificación (Grading action)** menu → **Descargar todas las entregas (Download all
   submissions)**. You get a ZIP with one folder per group. Unzip it **outside** the workspace (Downloads
   is fine). The session will ask for that folder's path: on a Mac, select it in Finder and press
   Option+Command+C; on Windows, Shift + right-click → "Copy as path". Paste the path into the chat; do
   not drag the folder into the window. The session brings the files into `entregas/` without
   duplicates.

   The names of the download's folders also give Moodle's group numbers, needed at the end: the session
   saves them in `estudiantes/grupos_moodle.txt`. If a group sent only files the programs cannot use
   (Moodle's online text, .pages, .zip…), it is noted in `anonimizadas/no_importados.csv` and the session
   tells you which group it is: convert them to PDF and the session brings them in again.

   Submissions that came by e-mail go in another folder, also outside, with no student's name in its
   path and the group in each file name ("S101G6 Tarea 3.pdf").
2. **The class list.** In the course: **Participantes (Participants)**, filter by the role Student, show
   all, and at the bottom of the table **Descargar datos de la tabla como (Download table data as)** →
   **Valores separados por comas (Comma separated values, .csv)**. Save it as `roster.csv` in the
   assignment's `estudiantes/` subfolder. It must have the columns for first name, last name and groups,
   and every student whose work you grade. If the seminars are in different Moodle courses, download it
   from each and join the files.

At the end, to hand the grades back, you need one more (the AI reminds you):

3. **The grading worksheet.** In the assignment's settings, turn on **Hoja de calificaciones fuera de
   línea (Offline grading worksheet)** and, as a feedback type, **Archivos de retroalimentación (Feedback
   files)**. Then: **Ver todos los envíos** → **Acción de calificación** → **Descargar hoja de
   calificaciones (Download grading worksheet)**. Save it as `hoja_calificaciones.csv` in the
   assignment's `estudiantes/` subfolder. Check that the maximum grade is your rubric's (usually 10).

And only if one is missing:

4. **A Moodle group number.** Moodle identifies each group by an internal number that is not in the class
   list. Normally they come from the download of the submissions and you do nothing. If one group's
   number is missing at the end (a group that submitted only by e-mail, say), the session asks you for
   it. Then, on **Participantes → Grupos (Participants → Groups)**, open the browser's console (in Chrome:
   Option+Command+J on a Mac, Ctrl+Shift+J on Windows; the first time, type `allow pasting`), paste this
   line and press Enter:

   ```
   [...document.querySelectorAll('#groups option')].map(o => o.value + ',' + o.text).join('\n')
   ```

   Copy the result into a file `grupos_moodle.txt` in the assignment's folder. Never work out a number from
   the others: a wrong number sends one group's PDF to another group.

Inside the tools, groups are named like `S101 G1` (seminar and group number). If your course names them
another way, the start-up check sees it in the class list. Letters (101A) become G1, G2… in the order
A, B… within each seminar. Any other name takes its seminar from the seminar group the class list
shows for its members; a name that holds a number keeps it, and the rest are numbered in alphabetical
order. For other names, the session also asks you for the assignment's grading worksheet
at the start, because its Grupo column says which of a student's groups is their team. The session shows
you how it would convert them, asks whether that is right and converts the class list before bringing
the submissions in. At the end it converts the grading worksheet the same way.

## 5. The assignment's settings: `politicas.md`

Each assignment has its own `politicas.md`, in its folder. It is a form: each line ends in a colon, with
the answer after it. You do not have to fill it in by hand. Most lines already hold the recommended
answer. At the start, the session asks you four questions, shows you the rest in one summary, and you
change only what does not suit you (section 6.1). The AI applies these rules; it never decides them.

Three kinds of line:

- **The first, "Values confirmed by the instructor (date)".** It stays blank until you answer the
  summary; then the session writes the date. While it is blank, the start-up check says "settings not
  confirmed yet".
- **Those that say "(asked at step N)".** They are left blank on purpose and asked at that step, when you
  have what they need in front of you: the deadline at step 8, for instance. The start-up check counts
  them apart and does not treat them as missing.
- **The rest.** If one is blank, the session asks it.

You may also open it and edit it yourself, in any text editor. Do not touch what comes before the colon.
If something is not decided, write "undecided" and the session will ask again at the pilot. If you
change something after the start-up, write the date next to it.

| Section | What is decided | Recommended value, or when it is asked |
|---|---|---|
| Set-up | The comments' language (castellano, català or English) and how they address students; anonymizing or not; who grades (you alone, or with teaching assistants and their seminars); how doubts are answered; the grade scale | The first four, on the first screen; doubts, on screen; the grade, out of 10 |
| Comments students read | The tone, the length, what a comment on a correct answer says, whether a comment may give the right answer, words to avoid | Neutral and explanatory; one or two sentences; "Correcto."; yes, with the right value. Confirmed again at step 3 |
| Late work | The penalty (the programs apply only one: half the grade) and who excuses a late submission | Half the grade; you |
| Submissions by e-mail | How the group of an e-mailed submission is identified | The group in the file name |
| Students without a group, or in two groups | What to do with a student with no group, or in two | It asks you each time |
| Copying and use of AI | What copying, an obvious AI copy-paste and a suspicion of AI use cost; who decides; the message students read | Copying or an AI copy-paste: 0 on that exercise; a suspicion: a note only; you decide. The message, at step 7 |
| General grading rules | Errors carried forward, results without working, graphs, illegible answers, rounding and units, partial credit | An error carried forward is penalized once; without the working, half the points; illegible, flagged for you. Graphs, at step 3 |
| Group names | How groups are named in Moodle and how to convert them | Like S101 G1; other names are converted at step 0 |
| Esta tarea | What belongs to this assignment only: individual or group, deadline, grace, whether e-mailed submissions are accepted and which mailbox they reach, whether to compare with another folder of the same assignment | Individual or group and e-mail, at step 1; deadline and grace, at step 8; no comparison |

The titles are in English, and the session writes its answers in English, briefly. If you edit them
yourself, you may write them in Spanish. What each copying or AI case costs is written in these words (or
their Spanish or Catalan equivalent): `that exercise`, `the whole submission`, `half the grade`,
`a note only`. The program that prepares the confirmations reads those three lines and stops if one it
needs is blank or says something else.

### 5.1. What carries over to the next assignment

From the second assignment on, the session shows you the earlier assignment's decisions in a few lines and
asks one question: "Shall we keep the decisions of the earlier assignment?", with "Keep them all
(Recommended)", "Change some" or "Start from scratch" (the template's recommended values, with the first
screen). With several earlier assignments, it also asks which one to copy from, and if you graded with
teaching assistants, whether they are still the same. With "Change some", you tick which groups of
questions to ask again: language and address, anonymizing, who grades, doubts, scale and late work,
copying and AI, comments and grading rules, groups and students without a group.

Everything carries over except the last section, `## Esta tarea`, which always starts blank, and the
date of the confirmation, which is written again when you answer. What is in `## Esta tarea` is asked at
its step. Of the earlier assignment only its `politicas.md` is read, and it holds no student data. The
rubric and the pilot's rulings belong to each assignment and do not carry over.

## 6. Starting the grading

1. Open the Claude app, **Code** tab, and start a **local** session by choosing the workspace folder.
   Always that folder: not an assignment's folder (inside `tareas/`), and not the one above. The privacy
   rules and the start-up questions load only from the folder where the session starts. Do not use a
   cloud session, Cowork mode or an ordinary chat with the folder attached.
2. Type **/corregir**, or just "start" ("empezar").
3. The session asks the rest on screen. Each question has two to four options. When one is recommended, it
   comes first and says "(Recommended)". There is always "Other" as well, to write your own answer. The
   session talks to you in the language you write in: Spanish by default, also Catalan or English. The
   option names below are the English versions.

### 6.1. The first screens

A first assignment takes about seven clicks, plus its name; from the second one on, about three.

1. **The account** (only the first time in the workspace). Two questions, no recommended option: which
   Claude account you will grade with ("Max", "An institutional account from the university (Team,
   Enterprise, Education)", "Pro" or "API") and whether your university has approved using it with
   students' work ("Yes", "I don't know" or "No"). The answers are saved in `curso.json` and not asked
   again. Depending on what you answer, the session tells you:
   - with Pro, that grading a class uses many tokens and Pro will probably not be enough; it recommends
     Max or an institutional account;
   - with Pro or Max, to turn off the use of your chats for training models, in your account's privacy
     settings. Anthropic keeps chats for a limited time, and longer when that use is on; the exact period
     is in Anthropic's privacy policy;
   - with an institutional or API account, that it comes under the terms your university (or the account's
     holder) agreed with Anthropic;
   - with "I don't know" or "No", to ask your university's data-protection office before grading real
     work, and that meanwhile you can try the invented example. It does not stop you: the decision is
     yours.
2. **Which assignment.** The first time, the options are "Start a new assignment (Recommended)" and "See
   the invented example first", which runs through the whole process on invented data without touching
   anything of yours. With assignments already started, there is one option per assignment, "Continue
   'Tarea 1'", with the step it has reached, and "Start a new assignment".
3. **The name** of a new assignment, which you type in the chat. It may have letters, digits, spaces,
   hyphens (-) and underscores (_), up to 60 characters, for example "Tarea 3". No students' names, and
   none of the words "entregas", "estudiantes" or "final".
4. **The earlier decisions**, from the second assignment on: the question of section 5.1. With "Keep them
   all" there are no more settings to answer now.
5. **The files.** The session creates the folder `tareas/<name>/`, opens it in Finder or File Explorer
   and tells you what to put in it and under which name (section 3.3). Then it asks whether they are
   there: "Yes, they are there", "Not yet" (meanwhile the settings are done, since they do not need
   them) or "I need help downloading them from Moodle".
6. **The check.** A program looks at which files are there. The session tells you in plain words what is
   there, what is missing and what can wait until the end, and reminds you that the first run is a pilot
   of 8 to 10 copies. If something needed now is missing, it asks: "I've put it there: check again",
   "Help me get it" or "Let's go on and I'll add it later". It also asks for the path of the folder where
   you unzipped the submissions (section 4). If the class list's groups are not named like S101 G1,
   this is where it asks whether the conversion is right (section 4).
7. **The first settings screen** (first assignment): four questions at once.
   1. The comments' language (castellano, català or English); the recommended one is the language you
      write in.
   2. Anonymizing or not, with no recommended option: you decide (section 7.1).
   3. Grading alone or with assistants. With assistants, the session then asks for their names and
      seminars in the chat (section 7.6).
   4. How the comments address the students: for Spanish, ustedes, vosotros, tú or usted; for Catalan,
      vosaltres, vostès, tu or vostè. If the comments are in English, it is not asked.
8. **The summary.** The session shows you, in plain words and grouped, the recommended values of
   everything else: doubts are answered on screen; the grade is out of 10; a late submission loses half,
   and you decide whether a delay is excused; copying an exercise, or an obvious copy-paste from AI,
   sets that exercise to 0, and a suspicion of AI is a note only, with no points lost; comments are
   neutral and explanatory, one or two sentences, say "Correcto." on a correct answer and may give the
   right value; an error carried forward is penalized once; a result without the working gets half the
   points; an illegible answer is flagged for you; a student with no group is your call; groups are
   named like S101 G1. Then it asks "Shall we use these values?": "Yes (Recommended)" or "Change some".
   With "Change some", you tick which groups to change (doubts, scale and late work; copying and AI;
   comments and grading rules; groups and students without a group) and only those are asked. When you
   answer, the session writes the date in `politicas.md` and goes on to bring the submissions in.

Other questions come later, at the step that needs them:

- **Step 1, when the submissions come in:** whether the assignment is individual or in groups (the
  session reads it from Moodle's download when it can, and asks only if it cannot), and whether e-mailed
  submissions are accepted, which mailbox they reach and in which folder you saved them.
- **Step 3, with the rubric in front of you:** the comments and the grading rules, to confirm or change
  them, and how graphs are treated (no recommended option).
- **Step 7, at the first copying or AI proposal:** the message students will read. The session drafts it
  in the comments' language and you confirm it.
- **Step 8, when the late groups are decided:** the deadline and the grace that still counts as on time.

### 6.2. Continuing another day

Stop whenever you like. To continue, open a new session in the workspace, type **/corregir** and choose
"Continue '<name>'". If you have more than three assignments and yours is not listed, type its name in
"Other". The session checks the folder, asks only the settings still blank (those of a later step wait
for that step), tells you how far it has got and asks: "Continue at step N (Recommended)", "Review the
settings first" or "See what is missing". What is already answered is not asked again, and the grading
already done is not lost.

### 6.3. Which Python it uses

If you installed Python as in section 2, you need not say anything: the session tries
`~/correccion-venv/bin/python` first (on Windows, `%USERPROFILE%\correccion-venv\Scripts\python`), then
the system's Python. If yours is somewhere else, write at the start, for example: "Use
~/my-env/bin/python for every command". If it finds none with PyMuPDF, it asks: "I have a virtual
environment with PyMuPDF" (and then asks for its path) or "Help me install it" (it guides you, and you
type each command in Terminal).

### 6.4. Permissions

Claude Code asks for your permission before it runs a command or changes a file. You can allow:

- the commands that run the package's programs. They look like `python -I tools/nueva_tarea.py --lista`
  or `cd "tareas/Tarea 1" && python -I ../../tools/arranque.py .`; the path of your Python may appear
  instead of `python`;
- the Python test, which ends in `-c "import fitz"`;
- `open "tareas/Tarea 1"` (on Windows, `explorer`), which opens the assignment's folder for you, and the
  opening of a table or of the calibration template;
- the command that brings in the submissions, with `--from` and the path you gave: only the program opens
  that folder;
- changes to the assignment's `politicas.md`, to `curso.json` (only the first time, with your account),
  to `correccion/tas.csv` and to the tables in `correccion/revision/`;
- starting the graders, one per copy.

Say no if the session asks to:

- open, list or search inside `entregas/`, `estudiantes/` or `final/`, in any assignment;
- list `tareas/` or a whole assignment folder (with `ls`, `find` or `tree`, for instance);
- open the folder of the Moodle download or of the e-mailed submissions, open any other folder outside
  the workspace, or add a folder to the session;
- search the web or upload anything.

The workspace's settings already block most of these (section 12), but it is worth knowing.

You can write to the AI in plain language, as to a colleague: "grade only seminars S101 and S102",
"exercise 3 does not count", "explain this doubt to me".

## 7. How it works, step by step

The AI follows nine steps. Each of your decisions comes as a question on screen, with its options, and the
AI does not go on without your answer.

| Step | What happens | What it asks you |
|---|---|---|
| 0. Start-up | Creates or resumes the assignment's folder, checks the files, converts the class list's group names and does the settings | The screens of section 6.1 |
| 1. Import | Brings the submissions from Moodle and e-mail into `entregas/`, without duplicates, and saves Moodle's group numbers | Individual or group, if it cannot tell; whether e-mail is accepted; what to do with a file held back (same name, different size) and with anything the trial run reports |
| 2. Code | Gives each submission a code and its group; anonymizes if you chose to | The group of each copy it could not work out, and how you know it; the class-list groups with no submission; if you anonymize, any name you see left uncovered |
| 3. Rubric | Drafts the rubric and a report on the criteria (what is ambiguous, what is costly to grade) | One question per point of the report that needs your ruling; the comments, rules and graphs; then "Do you confirm the rubric?" |
| 4. Pilot | Picks 8 to 10 varied copies; you grade three blind; grades the pilot and compares | Whether the chosen copies will do; your scores in the calibration template; each doubt; the approval: "I approve: we grade the whole class", "We repeat the pilot with the corrected rubric" or "I want to review something else" |
| 5. First pass | Grades the rest, one grader per copy, in waves | Nothing (it can take a while) |
| 6. Second pass | Only if needed: applies your new rules to the copies already graded | Run it or skip it, with the reason for the recommended option |
| 7. Final review | Sends you the doubts left and the audit list, and proposes what to do about possible copying and AI use | Each doubt and each row of the audit, with the page; each copying or AI proposal, with no recommended option; the AI message, the first time; which groups were late and lose half |
| 8. Hand back | Prepares the grading worksheet and the ZIPs for Moodle, and checks everything | The deadline and grace; the scale if it is not out of 10; the test group; each CHECK line; then you upload the files |
| After | Deletes the copies grading left behind | When to delete them (section 9.1) |

### 7.1. Anonymize or not

This is the second question of the first settings screen, answered once per assignment. It has no
recommended option: you decide.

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
points out what is ambiguous and which questions will be costly to grade (graphs, handwriting). It asks you
about each point that needs your ruling. With the rubric in front of you, it shows you the comment style and
the grading rules of `politicas.md` again, for you to confirm or change, and asks how to treat graphs. Then
it asks whether you confirm the rubric.

### 7.3. The pilot

The AI picks 8 to 10 copies that cover what the class will bring and asks whether they will do.

Before grading them, it asks you to grade three of them yourself, blind. It prepares a table,
`correccion/calibracion/plantilla.csv`, with one row per copy and check, and opens it for you. You open
each copy (the column `archivo` says which), read what the check asks (`que`) and which scores it allows
(`valores`), and write your score in the column `mi_nota` (with a comma or a point: 0,75). The column
`nota_mia` is for a note of your own, if you want one. You do this before seeing anything the AI wrote:
that is what makes the comparison worth something. Save, close the table and say so. You may skip this
step, and then there is no comparison.

Then the AI grades the pilot and compares your scores with the graders': where you agree, and every
difference, telling apart those the grader flagged as a doubt and those it did not (the ones the review
would not see). It shows you every doubt and every case the rubric did not foresee. You decide, and your
decisions are kept as general rules in `correccion/decisiones.md` ("in part 2b, judge against the group's
own numbers"), not as loose grades.

The approval question gives the result of the comparison and the doubts left. When you approve, the
session records it (`correccion/piloto_aprobado.json`). Until then, the program that hands out the waves
gives only pilot copies and refuses the rest of the class. After the pilot the rubric is frozen: a later
change is a new rule, with a date, applied to everyone.

### 7.4. The first pass

Each copy is graded by a separate grader that starts from scratch and sees only that copy. Programs also
check three things: that the expected figures appear in the copies, that no grader skipped a part, and which
copies resemble each other or the answer key, or carry traces of AI. If the session is interrupted, the next
one picks up where it stopped.

Doubts do not cover everything: a grader can be wrong without doubting. So after the pass whose grades the
students receive, a program prepares an audit list (`correccion/revision/auditoria.csv`) of the copies worth
checking by hand: where the expected figures and the grade disagree, one example of each failure code used
on each check, a random sample of copies with no doubts, and the copies close to the pass mark. The session
takes you through it like the doubts, row by row with the page in front of you, and applies what you decide.

### 7.5. Doubts: on screen or in a table

The graders' doubts are answered twice: in the pilot and in the final review. First they come by case,
which groups identical doubts (same part, same kind of doubt, same proposal); then, copy by copy, what is
left. How you answer them is in `politicas.md`: on screen, by default.

- **On screen, one at a time.** Before each question, the session shows you the page of the copy it is
  about (a picture a program makes from the coded copy). Without anonymizing, these pictures carry the
  names written in the copy: the session tells you so once and never repeats a name. Then it asks you
  about each case: the part, the kind of doubt, how many copies, and the graders' reasons in a sentence.
  The options are to accept the proposal (the recommended one), another score, or "Decide copy by copy".
  If you choose anything other than accepting, the session drafts the general rule from your answer and
  asks you to confirm it. For a doubt on a single copy, the options are to keep the score (the recommended
  one), another score, or "Leave it for later".
- **In a table.** The session tells you where the file is (a .csv in `correccion/revision/`, which opens
  in Excel or LibreOffice) and offers to open it, and the pictures of the pages too. In the table of
  cases, in the `decision` column write `ok` (accept the proposal), a score (`0.5`), `full`, `half` or
  `none`, or `copia` to decide that case copy by copy; a failure code goes in `fallo`. If you change the
  proposal, write the general rule in `regla`, as a grader should apply it. The copy-by-copy table and the
  audit table are filled in the same way, with `decision`, `fallo` and, where the table asks for it,
  `comentario`. Save, close the table and tell the session.

Either way your answers are written into the table and a program applies them. It checks every row
against the rubric, changes nothing if one row is wrong (the session then asks you again about those
rows), and keeps a backup and a log. Then it prints every score it changed, with the old and the new
value: read that list. If nearly every row kept the grader's proposal, it warns you, and it is worth
looking at a few copies yourself. Nothing is decided through the chat alone.

### 7.6. Alone or with assistants

Grading alone is the usual case: there is one table of each kind and every decision is yours.

If you have teaching assistants, choose "With assistants" on the first settings screen and write one line
per assistant with their seminars, for example "Ana: S101, S102". If you take some seminars yourself, put
yourself on a line too. The session saves this in `correccion/tas.csv`. Then:

- each assistant gets their own tables, with the doubts of their seminars, and answers them on screen or
  in the table;
- the summary also says who excuses a late submission and who decides on possible copying (you, by
  default; you can change it to each assistant for their seminars, or both);
- the rubric and `decisiones.md` are the same for everyone, and are frozen after the pilot;
- no decision travels by e-mail or chat: they all go through the tables.

### 7.7. Copying and AI use

The AI accuses no one. It reviews the programs' signals and the pages, and proposes, group by group, one of
three things: `COPIA` (copied from another group or a solution), `COPIA_IA` (an obvious copy-paste from an
AI) or `AVISO_IA` (a suspicion of AI use; by default a note only, no points lost). You confirm or reverse
each proposal, on screen or in the table (column `confirmar`: `ok` or `no`). On screen you see the evidence
and the page it cites, and no option is marked as recommended: you decide from what you see.

What each case costs is what `politicas.md` says (section 5); the session tells you the cost before you
confirm. The first time it proposes a `COPIA_IA` or an `AVISO_IA`, it drafts the standard message in the
comments' language and asks you to confirm it. In the AI cases, students read only that message; for a
confirmed `COPIA`, the message you confirm. Every confirmation is recorded in
`correccion/copias_confirmadas.csv`, and the final check verifies that it was applied as `politicas.md`
says.

### 7.8. Options you can ask for

- Skipping the second pass when your rulings change no grade already given.
- Grading only some seminars, or some copies.
- Comparing the copies with those of another folder of the same assignment, when the assignment is graded
  in two folders (some seminars apart, say). By default there is no comparison.
- Halving the grade of late submissions (`correccion/tardias.csv`).
- Writing the grades on another scale when the Moodle assignment is not out of 10 (out of 100, say).
- Individual assignments instead of group ones (a format not yet tried in Moodle).

## 8. The result

At the end the assignment's folder (`tareas/<name>/`) holds:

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
you must confirm, such as a group set by hand) or FAIL (something to fix). The last one checks that every
copying or AI decision you confirmed was applied as `politicas.md` says. The session asks you about each
CHECK. Upload nothing while there is a FAIL.

`final/` and `estudiantes/` hold students' names. You may open them; the AI may not.

## 9. Uploading to Moodle

The grades go into the worksheet with the decimal comma or point the worksheet itself uses (10,00 or
10.00). The program says which one it used and why. If it is wrong for your Moodle, the session can set it
with `moodle_decimal` in `curso.json` (section 3.4). The test ZIP is also how you check it.

In the Moodle assignment, **Ver todos los envíos** → **Acción de calificación**, in this order:

1. **The grades.** **Subir hoja de calificaciones (Upload grading worksheet)**, with the assignment's file
   `final/moodle/calificaciones.csv`. Tick **Permitir actualizar los registros que han sido modificados más
   recientemente en Moodle que en la hoja de cálculo (Allow updating records that have been modified more
   recently in Moodle than in the spreadsheet)**. Without it, Moodle silently skips many students. The
   preview must list only your groups' students, with the grades read right (8,5 and not 85).
2. **The test ZIP.** **Subir múltiples archivos de retroalimentación en un ZIP (Upload multiple feedback
   files in a zip)**, with `retroalimentacion_prueba.zip`. Before saving, Moodle shows who gets which file:
   check that they are the test group's students.
3. **The other ZIPs**, one after another.
4. **The check.** In **Ver todos los envíos**, see that every graded student has a grade and a file.

Uploading the same file twice does no harm.

### 9.1. Cleaning up at the end

Grading leaves copies of the students' work in several places. Once the grades and the PDFs are in Moodle
and the appeal period is over, they are not needed. The session first runs a trial that deletes nothing and
shows you the list of what it would delete. Then it asks: "Later, when the appeal period is over
(Recommended)" or "Yes, delete them now".

- **What goes:** the coded copies and the reading files (`anonimizadas/`, `lectura/`, `lectura2/`; without
  anonymizing, the coded copies carry the names), and in `correccion/` the page pictures, the commented
  copies, the numeric pre-check and the copy signals (they quote the copies' text), and the graders' files
  with their backups (they quote the answers).
- **What stays:** `correccion/notas.csv`, the rulings, the review and copying tables, the rest of
  `correccion/`, the assignment's own files, and `entregas/`, `estudiantes/` and `final/`, which the
  program never opens. If it does not find the worksheet already prepared for Moodle, it stops.
- **Claude Code's transcripts.** Claude Code keeps a transcript of every session on the computer, with
  everything the session and the graders read; without anonymizing, the names too. They are needed while
  grading (they are how the program checks that no grader skipped anything), so they go only afterwards.
  The session gives you the command, with `--borrar-registros`, and you run it in Terminal with Claude
  Code closed, since the open session's transcript is among them. Only this assignment's are deleted.

The program does not know the folder where you unzipped Moodle's download, or the one with the e-mailed
submissions: delete those yourself.

## 10. Trying the example assignment first

The `ejemplo/` folder holds an invented assignment (a market with a tax), with four fictitious submissions,
an invented class list and an invented Moodle worksheet. Everything is invented: there is no real data.

The program `ejemplo/probar.py` builds a separate test workspace in a temporary folder
(`/tmp/correccion-ejemplo` on a Mac, `%TEMP%\correccion-ejemplo` on Windows), without touching yours.
There it creates the assignment `ejemplo` as the session would, puts the invented files in it and runs
every step. The graders' answers and yours are simulated (every proposal is accepted). Each run deletes
and rebuilds that folder, but only if the program made it.

You can try it in two ways:

- **Without AI graders, in a minute.** On the assignment screen of `/corregir`, choose "See the invented
  example first": the session runs the program and tells you what each step did. You can also run it
  yourself in Terminal, inside the workspace:

  ```bash
  ~/correccion-venv/bin/python -I ejemplo/probar.py
  ```

  At the end it says where the test assignment's folder is, so you can look at the grades, the commented
  PDFs and the files for Moodle. It takes these options: `--ruta B` (no anonymizing; by default it
  anonymizes), `--solo` (one person grades alone; by default there are two invented assistants),
  `--segunda-pasada` (runs the second pass instead of skipping it), and a folder of your own instead of
  the temporary one, for example `~/prueba-ejemplo`.
- **With the real AI.** With `--solo-preparar`, the program stops once the copies are coded, just before
  grading. For example:

  ```bash
  ~/correccion-venv/bin/python -I ejemplo/probar.py ~/prueba-ejemplo --solo-preparar
  ```

  Open Claude Code in that test folder (the test workspace, not the assignment folder inside it) and
  type: "Continue the task ejemplo. This is the invented example of the template: the copies are coded and
  the rubric is confirmed; grade the four copies as the pilot." It costs as much as four real copies and
  shows what the questions, tables and permission prompts look like.

`ejemplo/README.md` has the details.

## 11. If something goes wrong

- **The session refuses the assignment's name.** Use only letters, digits, spaces, hyphens and
  underscores, up to 60 characters, starting with a letter or a digit. The name may not contain
  "entregas", "estudiantes" or "final": the privacy rules block every command with those words, so an
  assignment called "Examen final" could not be graded. Give it another, such as "Examen F".
- **An assignment with that name already exists.** The session asks whether to "Continue that
  assignment" or "Choose another name". Two names that differ only in capitals count as the same.
- **You opened Claude Code in the wrong folder.** If the session started in an assignment's folder, in the
  folder above or anywhere else, the privacy rules do not load. The session should warn you and stop.
  Close it and start a new local session by choosing the workspace folder. Nothing is lost.
- **The AI says a file is missing.** Check its exact name and folder (section 3.3), and choose "I've put
  it there: check again".
- **The command that brings in the submissions is blocked.** If the path of the folder where you unzipped
  the download contains "entregas", "estudiantes" or "final/", the privacy rules refuse the command.
  Rename that folder and give the new path.
- **A group sent files that cannot be used.** The session tells you which group (it is noted in
  `anonimizadas/no_importados.csv`). Convert its files to PDF, put them in a folder outside the workspace
  and the session brings them in.
- **The program that hands out the waves will not give the rest of the class.** That is expected while
  the pilot is not approved (section 7.3).
- **The copying and AI program stops.** One of the cost lines of `politicas.md` is blank or says something
  it does not understand. The session asks you for it (section 5).
- **A program fails with an error.** For privacy, it says only the kind of error. To see the details, ask
  the session to run the command again with `CORRECCION_DEBUG=1` in front; the details stay on your
  computer.
- **The privacy guard blocks a command.** That is its job with a listing or a search in the assignments'
  folders. The session should use the program the guide names, not look for another way.
- **The session was cut off.** Open a new one in the workspace, type /corregir and choose "Continue". The
  grading already done is not lost.
- **Your account's usage limit ran out.** Wait and continue; the AI picks up the copies still to grade. If
  it happens often with a Pro account, see section 2.
- **A group is missing or has the wrong group.** Tell the session, and how you know. It writes it in the
  assignment's `anonimizadas/grupos.csv`, with the source in the `fuente` column ("a mano: Moodle, 5
  Nov"), never with a name.
- **You disagree with a grade.** Say so in the review of doubts; the decision is written as a rule and
  applied to every copy with the same case.

## 12. Privacy and limits

- The AI never opens `entregas/`, `estudiantes/` or `final/`, in any assignment. The workspace's rules say
  so, and Claude Code blocks it with `.claude/settings.json`, but only when the session starts in the
  workspace.
- Before every command and every search, Claude Code also runs a guard program (`tools/guardia.py`). It
  blocks listings and searches that walk whole folders (`find`, `tree`, `ls -R`, `grep -r` and the like),
  wildcards (`*`) inside `tareas/`, and the AI's own searches inside `tareas/`. It also keeps the session
  on one task: when a task starts, `arranque.py` records it as active (in the file `.tarea_activa`), and
  the guard then refuses to read, change or run anything in another task's folder (except reading its
  `politicas.md`, which holds no student data). To move to another task, the session runs `arranque.py`
  inside it. Do not grade two tasks at once in two sessions of the same workspace. It needs `python3` or
  `python` to work on the computer; if it finds neither, it cannot run and that protection is off (the
  others remain).
- These blocks cannot stop the session from writing and running a program of its own, and on Windows
  nothing blocks access at the level of the operating system. The rules are instructions the AI follows,
  not a sealed box.
- All the students' work is in `tareas/`. If you use git, that folder is excluded and never pushed.
- The coded copies are sent to the model provider (Anthropic) to be graded. Without anonymizing, they carry
  the names the students wrote in them. Check your institution's rules before using it on real
  submissions; if you do not know whether they allow it, ask your data-protection office.
- This process uses a lot of tokens. A Claude Pro account will probably not be enough; we recommend a Max
  account or an institutional account from your university (Team, Enterprise or Education).
  Institutional accounts come under the data terms your university agreed with Anthropic. Personal ones
  (Pro, Max) come under the consumer terms: turn off the use of your chats for training models; Anthropic
  keeps chats longer when it is on, and the period is in its privacy policy.
- At the end, copies of the work stay on the computer, in Claude Code's transcripts too. Delete them when
  the appeal period is over (section 9.1).
- Graders make mistakes, especially with graphs and handwriting. That is why there is a pilot, the
  calibration, the doubts, the audit and your review.
- The copying and AI signals are leads, not proof.
- It has been tested only with Claude Code and with Moodle in Spanish.
