# Start-up: what the session asks for before it begins

The session reads this page right after `GRADING_GUIDE.md`, at the start of every session, new or
resumed. In Claude Code the start-up questions are the `corregir` skill
(`.claude/skills/corregir/SKILL.md`, `/corregir`); this page is what they rely on. Once the task
is chosen (or created with `python -I tools/nueva_tarea.py "<name>"`, from the workspace), and
before the session touches any file of it, it runs, from the workspace:

```
cd "tareas/<name>" && python -I ../../tools/arranque.py .
```

(`python3` on a Mac.) The script lists each item below as OK, MISSING, CHECK or LATER, using counts
only, and says how far the grading has got. The session then tells the user, in the user's
language and in plain words, only the items marked MISSING or CHECK that the next steps need.
Items already in the task folder are not asked for again; LATER items are mentioned once and asked
for when their step comes. It does not start step 1 (or, in a resumed session, the next step)
until the user has answered each item asked or said "later". Every download is done by the user,
in the browser, never through the AI. Where an item says "from the instructor", the user asks
for it; when the user is the instructor, there is nobody to ask.

## 1. Remind the user of the pilot

Send this while the pilot is not approved, also in a resumed session:

> Remember how this works: first a **pilot of 8 to 10 copies** (guide, steps 3 and 4). I grade only
> those, you review them with me, and we fix the rubric and the rulings. Only then do I grade the
> whole class. Please do not ask me for the whole class before that. If you only want to try the
> tools, the pilot is the place to do it.

Say it again when step 3 ends ("the rubric is confirmed: next is the pilot with a few copies, not
the whole class") and again if the user asks to start step 5 before the pilot is approved.

## 2. Ask for the missing files, with how to get each one

Give the user the list with the instructions, only for the items `arranque.py` did not mark OK.
Every file goes into the task folder, `tareas/<name>/`, with exactly the name shown; the session
opens that folder for the user (Finder on a Mac, File Explorer on Windows). The tools have been
tested only with Moodle in Spanish. Before downloading from Moodle, set its language to **Español**
(user menu → Idioma (Language)) if your site offers it: the scripts read the Spanish column titles
(the English ones are accepted too, but untested), and the menu names below are the Spanish ones,
with the English names in parentheses. Files from the browser land in Downloads; move them into
the task folder with Finder or File Explorer.

| What | Where it goes | How to get it |
|---|---|---|
| Assignment statement, solutions, grading criteria | `enunciado.pdf`, `solucion.pdf`, `criterios.md` (or `criterios.docx`, which the session converts) | From the instructor, the latest version. Ask whether the criteria changed after the first version went out. |
| Last year's solution, if it circulates | `solucion_anterior.pdf` (optional) | From the instructor. The rubric then lists it in `referencias_copia`. |
| Textbook exercises the statement cites | `preguntas_core.md` and `preguntas_core/` | Screenshots or the exact wording of each exercise cited by number (Mac: Shift+Command+4; Windows: Win+Shift+S). If none is cited, write "none" in the file. |
| Course settings (optional) | nothing, or the task's own `curso.json` | The workspace's `curso.json` applies to every task (README.md, Configuration). Only a task that needs other settings (another course's student-ID pattern, say) gets its own `curso.json`, which replaces the workspace's whole. |
| The submissions | `entregas/` | Moodle → the course → the assignment → **Ver todos los envíos (View all submissions)** → drop-down **Acción de calificación (Grading action)** → **Descargar todas las entregas (Download all submissions)**. The download is a ZIP with one folder per group (`<label>_<id>_assignsubmission_file/`). Unzip it into a folder **outside** the workspace (Downloads is fine), and give the session that folder's path (copy it: on a Mac, select it in Finder and press Option+Command+C; on Windows, Shift + right-click → "Copy as path"; do not drag the folder into the chat). Step 1 brings the files in with `--from`. If you unzip into `entregas/` yourself, move the files out of the group folders so they sit directly in `entregas/`. |
| Submissions that came by e-mail | A folder outside the workspace, with no student's name in its path | Only if `politicas.md` says they are accepted for this assignment. Forward them to one mailbox, put the group in each file name ("S101G6 Tarea n.pdf") and save them in that folder. Step 1 brings them in with `--from`. |
| The class list | `estudiantes/roster.csv` | Moodle → the course → **Participantes (Participants)**. Filter by the role **Estudiante (Student)**, show all of them, and at the bottom of the table choose **Descargar datos de la tabla como (Download table data as): Valores separados por comas (.csv) (Comma separated values)**. It must have the columns **Nombre**, **Apellido(s)** and **Grupos** (First name, Last name, Groups), and every student whose work this task grades. If the seminars are in different Moodle courses, do it for each and join the files. |
| The grading worksheet (step 8; can wait) | `estudiantes/hoja_calificaciones.csv` | In the assignment's settings, turn on **Hoja de calificaciones fuera de línea (Offline grading worksheet)** (some sites call it "externa") and, under feedback types, **Archivos de retroalimentación (Feedback files)**. Then **Ver todos los envíos (View all submissions)** → **Acción de calificación (Grading action)** → **Descargar hoja de calificaciones (Download grading worksheet)**. Check that the column Calificación máxima (Maximum grade) is the grade scale in `politicas.md`, normally 10 (otherwise the guide's step 8 explains `--escalar`). Never open it in the session. |
| Group ids (group assignments only; step 8, can wait) | `grupos_moodle.txt` | Moodle → **Participantes (Participants)** → **Grupos (Groups)** (the groups page, with the list of groups on the left). Open the browser's JavaScript console (Chrome on a Mac: Option+Command+J; on Windows: Ctrl+Shift+J or F12; the first time, type `allow pasting`), paste `[...document.querySelectorAll('#groups option')].map(o => o.value + ',' + o.text).join('\n')`, press Enter and copy the result to `grupos_moodle.txt`. One line per group: the id, a comma, the group's name. If the course names its groups with letters (101A…), say so: the ids are still the same. Never guess an id from the numbering. |
| Which seminars each teaching assistant reviews (only with assistants) | `correccion/tas.csv` | Nothing to download: the session writes it from the start-up's answers (columns `ta`, `seminarios`, the seminars separated by `;`). Grading alone, there is no such file and every review command runs without `--ta`. |
| Late groups with the penalty (step 8; can wait) | `correccion/tardias.csv` | One column, `grupo`; only the header if none. Decided at the end, with `politicas.md` (deadline, grace, who excuses). |
| Another task folder of this same assignment (optional) | nothing to copy | Only if this assignment is graded in two task folders (some seminars apart, say) and the user wants copies compared across them (`similitud.py --con`, step 4): the name of that task, next to this one in `tareas/`. Never a task of another assignment. |

If the seminars are in different Moodle courses (different ids, different worksheets), ask for each
of these files once per course.

## 3. Ask for the settings

The settings and policies of the task are in its `politicas.md`, copied by `nueva_tarea.py` from
`plantillas/politicas.md`, or from an earlier task with `--desde` (then every section except the
last, "## Esta tarea", keeps the earlier task's answers). The start-up asks every item still blank,
one screen at a time, and writes each answer into the file as the user gives it: the comments'
language and address form, anonymizing or not, who grades, how doubts are answered, the grade
scale, late work, e-mailed submissions, students without a group, copying and AI with the standard
message, the general grading rules, the comments' style, groups named with letters, and, for this
assignment only, individual or group, deadline and grace. If `arranque.py` says items are blank,
they are asked before the pilot. If an item is not decided, the answer is "undecided", and it is
asked again at step 4.

## 4. With teaching assistants, agree on one thing for the whole team

Grading alone, skip this.

- **One rule set.** The rubric and `decisiones.md` are shared by every assistant. After the pilot
  is approved they are frozen: from then on a change is a ruling written with its date, applied to
  everyone, not a decision on one copy.
- **One table per assistant.** In the final review (step 7) each assistant gets a table of the
  flags of their seminars (`tools/revision_ta.py … --ta "<name>"`), answers it on screen or in the
  table, and the session applies it. No decision travels by e-mail or chat.
