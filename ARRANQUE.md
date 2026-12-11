# Start-up: what the session asks for before it begins

The session reads this page right after `GRADING_GUIDE.md`, at the start of every session, new or
resumed. Before it touches any file it runs

```
python -I tools/arranque.py .
```

(`python3` on a Mac). The script lists each item below as OK, MISSING, CHECK or LATER, using counts
only, and says how far the grading has got. The session then sends the TA the message below, in the
TA's language, with only the items marked MISSING or CHECK that the next steps need. Items already in
the folder are not asked for again; LATER items are mentioned once and asked for when their step
comes. It does not start step 1 (or, in a resumed session, the next step) until the TA has answered
each item asked or said "later" for it. Every download is done by the TA, in the browser, never
through the AI. Where an item says "from the instructor", the TA forwards the request (when the TA
is the instructor, there is nobody to ask).

## 1. Remind the TA of the pilot

Send this while the pilot is not approved, also in a resumed session:

> Remember how this works: first a **pilot of 8 to 10 copies** (guide, steps 3 and 4). I grade only
> those, you review them with me, and we fix the rubric and the rulings. Only then do I grade the
> whole class. Please do not ask me for the whole class before that. If you only want to try the
> tools, the pilot is the place to do it.

Say it again when step 3 ends ("the rubric is confirmed: next is the pilot with a few copies, not
the whole class") and again if the TA asks to start step 5 before the pilot is approved.

## 2. Ask for the missing files, with how to get each one

Give the TA the list with the instructions, only for the items `arranque.py` did not mark OK. Every
file goes into this folder (the problem set's own folder) with exactly the name shown. The tools have
been tested only with Moodle in Spanish. Before downloading from Moodle, set its language to
**Español** (user menu → Idioma (Language)) if your site offers it: the scripts read the Spanish
column titles (the English ones are accepted too, but untested), and the menu names below are the
Spanish ones, with the English names in parentheses.
On a Mac the files land in Downloads; move them into the folder with Finder. On Windows, with File
Explorer.

| What | Where it goes | How to get it |
|---|---|---|
| Problem set statement, solutions, grading criteria | `enunciado.pdf`, `solucion.pdf`, `criterios.md` (or `criterios.docx`, which the session converts) | From the instructor, the latest version. Ask whether the criteria changed after the first version went out. |
| Last year's solution, if it circulates | `solucion_anterior.pdf` (optional) | From the instructor. The rubric then lists it in `referencias_copia`. |
| Textbook exercises the statement cites | `preguntas_core.md` and `preguntas_core/` | Screenshots or the exact wording of each exercise cited by number (Mac: Shift+Command+4; Windows: Win+Shift+S). If none is cited, write "none" in the file. |
| Course settings (optional) | `curso.json` | Copy it from the template and set what applies: `course_name`, `student_id_pattern` (the pattern of your institution's student IDs, removed when anonymizing) and `moodle_zip_limit_mb` (your Moodle's upload limit). Every key is optional. |
| The submissions | `entregas/` | Moodle → the course → the assignment → **Ver todos los envíos (View all submissions)** → drop-down **Acción de calificación (Grading action)** → **Descargar todas las entregas (Download all submissions)**. The download is a ZIP with one folder per group (`<label>_<id>_assignsubmission_file/`). Unzip it into a folder **outside** this one (Downloads is fine) and tell the session where it is: step 1 brings the files in with `--from`. If you unzip into `entregas/` yourself, move the files out of the group folders so they sit directly in `entregas/`. |
| Submissions that came by e-mail | A folder outside this one, with no student's name in its path | Ask the instructor to forward them to one mailbox and to say which groups sent by e-mail. Put the group in the file name ("S101G6 Tarea n.pdf"). Step 1 brings them in with `--from`. |
| The class list | `estudiantes/roster.csv` | Moodle → the course → **Participantes (Participants)**. Filter by the role **Estudiante (Student)**, show all of them, and at the bottom of the table choose **Descargar datos de la tabla como (Download table data as): Valores separados por comas (.csv) (Comma separated values)**. It must have the columns **Nombre**, **Apellido(s)** and **Grupos** (First name, Last name, Groups), and every student whose work this folder grades. If the seminars are in different Moodle courses, do it for each and join the files. |
| The grading worksheet (step 8; can wait) | `estudiantes/hoja_calificaciones.csv` | In the assignment's settings, turn on **Hoja de calificaciones fuera de línea (Offline grading worksheet)** (some sites call it "externa") and, under feedback types, **Archivos de retroalimentación (Feedback files)**. Then **Ver todos los envíos (View all submissions)** → **Acción de calificación (Grading action)** → **Descargar hoja de calificaciones (Download grading worksheet)**. Check that the column Calificación máxima (Maximum grade) equals the rubric's total, normally 10 (otherwise the guide's step 8 explains `--escalar`). Never open it in the session. |
| Group ids (group assignments only; step 8, can wait) | `grupos_moodle.txt` | Moodle → **Participantes (Participants)** → **Grupos (Groups)** (the groups page, with the list of groups on the left). Open the browser's JavaScript console (Chrome on a Mac: Option+Command+J; on Windows: Ctrl+Shift+J or F12; the first time, type `allow pasting`), paste `[...document.querySelectorAll('#groups option')].map(o => o.value + ',' + o.text).join('\n')`, press Enter and copy the result to `grupos_moodle.txt`. One line per group: the id, a comma, the group's name. If the course names its groups with letters (701A…), say so: the ids are still the same. Never guess an id from the numbering. |
| Which seminars each TA reviews | `correccion/tas.csv` | Columns `ta`, `seminarios` (S101;S102). Needed for the review tables (step 7). With one TA, one row. |
| Late groups with the penalty (step 8; can wait) | `correccion/tardias.csv` | One column, `grupo`; only the header if none. Decided at the end, with `politicas.md` (deadline, grace, who excuses). |
| Other instructors' folders of this same problem set (optional) | nothing to copy | Only with one folder per instructor, and only if the TA wants copies compared across them (`similitud.py --con`, step 4): the names of those folders, which sit next to this one. Never a folder of another problem set. |

If the seminars are in different Moodle courses (different ids, different worksheets), ask for each
of these files once per course.

## 3. Ask for the policies, in writing

The policies are in `politicas.md`, a form to fill in with the instructor(s): late work, e-mailed
submissions, students without a group, copying and AI, groups named with letters. With a single
folder, the folder's own `politicas.md` is the one used. With one folder per instructor (optional),
there is one shared file, `../politicas.md`, in the folder that holds the problem set's folders
(start it from the template's `politicas.md`); `arranque.py` copies it into this folder at the start
of every session and keeps only this folder's section "## Solo para esta carpeta" (what differs by
folder, such as the comments' language). Changes then go into the shared file, never into the copy.
If `arranque.py` says it has blank items, ask the TA to fill them in before the pilot. If an item is
not decided, write "undecided" and ask again at step 4.

## 4. Agree on one thing for the whole team

- **One rule set.** The rubric and `decisiones.md` are shared by every TA. After the pilot is
  approved they are frozen: from then on a change is a ruling written with its date, applied to
  everyone, not a decision on one copy.
- **One table per TA.** In the final review (step 7) each TA gets a table of their flags
  (`tools/revision_ta.py`), answers in it, and the session applies it. No decision travels by
  e-mail or chat.
