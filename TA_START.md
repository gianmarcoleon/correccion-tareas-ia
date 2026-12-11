# Grading a problem set with AI: start here

This folder is a template for grading one problem set (assignment, *tarea*) of a course with an AI
assistant. Make one copy per problem set and rename it (`PSn`, with n the problem set's number; with
one folder per instructor, `PSn Smith`, `PSn Lee`…). This page lists what you, the TA, do.
`GRADING_GUIDE.md` has the full procedure, which the AI follows. "TA" here means whoever runs the
grading session: a teaching assistant, or the instructor.

## What is in the folder

| Item | What it is |
|---|---|
| `TA_START.md` | This page |
| `ARRANQUE.md` | What the AI asks you for before it starts: the files, with how to download each one from Moodle, and a reminder to run the pilot on a few copies first |
| `politicas.md` | A form for the decisions to take before the pilot: late work, e-mailed submissions, students without a group, copying and AI, groups named with letters. With one folder per instructor, keep one shared copy in the folder above the problem set's folders (`../politicas.md`); `arranque.py` copies it into each folder |
| `curso.json` | Optional course settings: the course's name, the pattern of your institution's student IDs (removed when anonymizing) and your Moodle's upload limit for feedback ZIPs. Every key is optional |
| `GRADING_GUIDE.md` | The procedure, step by step, for you and the AI |
| `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` | The rules the AI reads when it starts in this folder: the folders it must never look at, and how to grade. Codex reads the first, Claude Code the second and Gemini CLI the third |
| `.claude/settings.json` | Makes Claude Code refuse to open the private folders |
| `.claude/agents/` | The graders: `sonnet_grader` for the first pass and `sonnet_final` for the second, on Claude Sonnet 5.5 |
| `tools/` | Seventeen scripts. They check which start-up files are in the folder (`arranque.py`), code the submissions and, if you choose, anonymize them, pick the pilot copies, turn each copy into reading files for the graders, look for the expected numbers in the typed text (`prechequeo.py`), measure copying and AI traces (`similitud.py`), say which copies still need a grader (`estado.py`), check that no grader skipped anything, change what a failure code is worth (`recalibrar.py`), prepare the second pass, finish the grading, group each TA's flags into cases and apply the decisions, by case or copy by copy (`revision_ta.py`), copy the notes onto the originals, rewrite groups named with letters (`hoja_grupos.py`), prepare the upload to Moodle (`moodle.py`) and check everything before it. `medir_tokens.py` reports what the graders cost. `curso.py` reads `curso.json` for the others |
| `entregas/` | Empty. The submissions go here. Private |
| `estudiantes/` | Empty. The class list goes here. Private |
| `preguntas_core/` | Empty. Screenshots of the textbook questions the problem set cites go here |

The AI never opens `entregas/`, `estudiantes/` or `final/` (which is created at the end). Only the
scripts read them, and they print codes, groups and counts, never names. If the AI asks to look
inside one of them, say no.

File and folder names are in Spanish (`entregas/`, `estudiantes/`, `criterios.md`…) because every
tool depends on them. Keep them as they are.

## Conventions and limits

- **Moodle.** The upload and the downloads follow Moodle's assignment activity. The tools have been
  tested only with Moodle in Spanish. They read the column titles of its exports in Spanish, and
  accept the English titles as aliases, but that has not been tried on a real course: download the
  exports with Moodle set to Español where you can. The guide gives Moodle's menu names in Spanish,
  with the English names in parentheses.
- **Group labels** have the form `S101 G1`: a seminar (S and digits) and a group number. Every tool
  uses this form. If your course names groups another way (701A, or other labels),
  `tools/hoja_grupos.py` rewrites them (a mapping file, `--mapa`, covers other numberings).
- **Late work.** The tools apply one penalty, half the grade, to the groups listed in
  `correccion/tardias.csv`.
- **Claude Code.** The procedure has been tested only with Claude Code.

## Before the first problem set

- Install Python 3 with PyMuPDF (`pip install pymupdf`; on a Mac, `python3 -m pip install pymupdf`)
  and Claude Code. Any version of Claude Code works: the Code tab of the Claude desktop app, the
  extension for VS Code or a JetBrains IDE, or the terminal. For .docx submissions you need Word
  (Windows) or LibreOffice or Word (Mac). The commands in the guide say `python`; on a Mac type
  `python3`. If you installed PyMuPDF in a virtual environment, run every tool with that
  environment's `python`.
- Optional, and only if you anonymize: Tesseract OCR with the data for your students' language
  (Spanish is `spa.traineddata`; the anonymizer tries Spanish and English), so the anonymizer also
  finds typed names inside images (screenshots, pasted headers). On Windows, install it from the UB
  Mannheim build, put the language data in its data folder, and set `TESSDATA_PREFIX` to that
  folder. On a Mac, `brew install tesseract tesseract-lang`. It runs on your computer. Without it,
  you check every image by eye.
- Set up `curso.json` if you need it (see below).
- Use Claude Code: it is the only tool this has been tested with. Codex and Gemini CLI read the same
  rules, but nothing would block the private folders, and the grading would need its own
  calibration and testing.
- In your Claude account's privacy settings, turn off the use of your chats for training.
- Keep these folders on your computer, outside synced folders (OneDrive, Dropbox, Google Drive) and
  outside any git repository, unless your institution has approved a shared drive for student
  work. That is your institution's decision, not the template's.

### `curso.json`

JSON has no comments, so the keys are explained here. Every key is optional, and a missing file
means the defaults.

```json
{
  "course_name": "Introduction to Economics, autumn term",
  "student_id_pattern": null,
  "moodle_zip_limit_mb": 500
}
```

- `course_name`: free text, shown by `arranque.py`; nothing depends on it.
- `student_id_pattern`: a regular expression for your institution's student IDs, written as a
  JSON string (backslashes doubled): for IDs made of a letter and seven digits,
  `"[A-Za-z]\\d{7}"`. When you anonymize, any text that matches it is removed, whether or not the
  student is on the class list. Default `null`: no pattern, and only the class list's own IDs are
  removed.
- `moodle_zip_limit_mb`: the largest file your Moodle accepts for "Subir múltiples archivos de
  retroalimentación en un ZIP (Upload multiple feedback files in a zip)", in MB. Default 500;
  `moodle.py` keeps each ZIP 4% under it.

`python -I tools/curso.py .` prints the settings in force.

## What you do

0. **Start-up.** Tell the AI "Follow GRADING_GUIDE.md". It first runs `tools/arranque.py`, which
   sees which files are already in the folder, reads `ARRANQUE.md` and sends you the list of what
   is still missing, with the steps to download each file from Moodle, and a form (`politicas.md`)
   for the decisions to take with the instructor(s). It also reminds you that the first run is a
   **pilot with 8 to 10 copies**, never the whole class. The rubric and the rulings are then shared
   by every TA and frozen once the pilot is approved.
1. **Set up the folder.** Copy this template and rename it. Add:
   - `enunciado.pdf` and `solucion.pdf`, with these names;
   - `criterios.md`, the grading criteria as text. You can also put the .docx in the folder and ask
     the AI to convert it. Use the latest version;
   - `preguntas_core.md`, the exact wording of every textbook exercise the problem set cites by
     number, with screenshots in `preguntas_core/`. Grading follows what the questions ask, and the
     criteria sometimes ask for more.
2. **Download from Moodle.** Do this yourself, not through the AI.
   - Download the submissions ("Descargar todas las entregas (Download all submissions)") and unzip
     them into a folder outside this one; step 1 brings them into `entregas/`. Keep any that came by
     e-mail in a separate folder outside this one, with no student's name in its path. The
     anonymizer brings them in.
   - Save the participants list as `estudiantes/roster.csv`. It must have the column Grupos and
     include every student whose work you grade. The anonymizer removes only the names it knows.
3. **Start Claude Code in this folder.** In the desktop app's Code tab, start a local session on
   this folder. In an IDE, open this folder (File → Open Folder) and start Claude Code. In a
   terminal, go to this folder and run `claude`. It must be this folder itself, not one above it:
   the rules and the block load only from the folder where the session starts. Do not use Cowork or
   a chat with the folder attached, because they would see the private folders. Do not use a cloud
   session either (Claude Code on the web, or a remote session in the desktop app): the files would
   leave your computer. Tell the AI "Follow GRADING_GUIDE.md". Before it touches the submissions it
   asks you whether to anonymize them or not (see the next step). To resume after an interruption:
   "Follow GRADING_GUIDE.md and continue at step 5"; it checks the folder again first and asks only
   for what is missing. Say which seminars you grade, which questions count and how much each is
   worth, and how you like to write comments.
4. **Choose whether to anonymize, then check the copies** (guide, "Before step 1" and step 2).
   Anonymizing is optional, and the AI asks you once per problem set.
   - **Do not anonymize (route B).** The copies get a code and a seminar group and keep the names
     written in them, so the graders see them. There is nothing to check by eye: go to the two
     points about groups at the end of this step.
   - **Anonymize (route A).** The AI runs the anonymizer. Its report ends with a list "TO CHECK BY
     EYE", most likely names first. Open `entregas/revisar_anonimizadas.pdf` and
     `entregas/revisar_imagenes.pdf` (only the images where a name could be) yourself and go down
     that list. The anonymizer cannot read handwriting. For each name it missed, tell the AI where
     it is: the copy, the page, and the image or the part of the page. The AI covers that area
     without opening the copy.

   On both routes:
   - Fill in any group the script could not find in `anonimizadas/grupos.csv`, with how you know it
     in the `fuente` column ("a mano: Moodle, 5 Nov"), never with a student's name.
   - Groups on the class list with no copy are listed too. Find their work, or add them to
     `anonimizadas/sin_entrega.csv` once you know they sent nothing.

   From here on, the AI sees only the coded copies in `anonimizadas/`: without names on route A,
   with the names written in them on route B.
5. **Rubric and audit** (guide, step 3). The AI drafts the rubric with failure codes, the numbers
   to look for and the edge cases decided in advance, and writes `correccion/auditoria.md`: whether
   the rubric is detailed enough, which questions are cheap or costly to grade (a graph-heavy
   question against one with numbers that are easy to find), and whether to swap the questions you
   chose. Confirm the rubric, the failure codes and their texts, and describe your comment style.
6. **Round 1: pilot calibration** (guide, step 4). The AI picks 8 to 10 copies that cover what the
   class will bring, grades them, and shows you the flags and every case the rubric did not cover.
   You rule on them and rewrite the comments you would phrase differently. Your rulings go in
   `correccion/decisiones.md` and the rubric is adjusted, before anyone else is graded. Your calls
   on single copies go in the table of calls the guide describes.
7. **First pass** (guide, step 5). The AI grades every copy in waves, each grader applying your
   rulings. Scripts check the numbers, the copying and the traces of AI, and a script checks that
   no grader skipped anything (flags starting "OMISIÓN"). If the session stops, a new one picks up
   where it left off.
8. **Round 2: final review** (guide, steps 6 and 7). You review what is still flagged, every
   suspicion of copying or of AI use, and two copies picked at random. A ruling that applies to
   everyone goes into `decisiones.md`. The AI applies it to the copies already graded (a second
   pass, only if needed). Then the AI copies the notes onto the original submissions, in `final/`.
9. **Grades to Moodle** (guide, step 8). Once per assignment, turn on "Hoja de calificaciones fuera
   de línea (Offline grading worksheet)" and "Archivos de retroalimentación (Feedback files)" in its
   settings. Download the grading worksheet ("Descargar hoja de calificaciones (Download grading
   worksheet)") as `estudiantes/hoja_calificaciones.csv`. For a group assignment, copy the group
   ids into `grupos_moodle.txt`; the guide explains how. Never guess an id from the numbering. List
   the late groups that get the penalty in `correccion/tardias.csv` (column `grupo`; only the
   header if none). The AI fills in the worksheet. Before you upload anything, it runs
   `tools/comprobar_final.py`: go through every CHECK line it prints, and upload only when no line
   says FAIL. Upload the worksheet with "Permitir actualizar los registros que han sido modificados
   más recientemente en Moodle que en la hoja de cálculo (Allow updating records that have been
   modified more recently in Moodle than in the spreadsheet)" ticked, or Moodle skips many
   students.
10. **PDFs to Moodle** (guide, step 8). The AI builds the feedback ZIPs in `final/moodle/`. Upload
    the test ZIP first ("Subir múltiples archivos de retroalimentación en un ZIP (Upload multiple
    feedback files in a zip)"). Check on the confirmation screen that the file goes to the right
    students, then upload the rest.

Every grade is a draft until you have reviewed it.

## Optional: one folder per instructor

When several instructors grade the same problem set, each can have a folder of their own, side by
side in one folder for the problem set:

```
PSn/
├── politicas.md      shared by every instructor's folder (from the template's politicas.md)
├── CLAUDE.md         optional: a short note for a session started here by mistake
├── PSn Smith/        a full copy of the template
└── PSn Lee/          another one
```

Each folder works on its own, with its own rubric, rulings and comments' language. `arranque.py`
copies the shared `politicas.md` into each folder at the start of every session, keeping only that
folder's section "## Solo para esta carpeta". Copies can be compared across the folders with
`similitud.py --con` if the TA asks for it (guide, step 4). Without a shared file, each folder's own
`politicas.md` is used.

A session must always start inside one instructor's folder: the rules and the block load only from
there. A `CLAUDE.md` in the folder above can say so, for example: "This folder holds one problem
set, with one folder per instructor. If the session started here, stop and ask the TA to open an
instructor's folder itself. If it started inside one, follow that folder's `AGENTS.md` and work
only inside it." A choice that applies to every folder of that problem set (for example, not
anonymizing) goes in the shared `politicas.md`, with the date.
