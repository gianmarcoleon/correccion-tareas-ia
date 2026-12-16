---
name: corregir
description: Start or resume grading an assignment in this workspace. Use it at the start of every grading session, before anything else, and whenever the user types /corregir or says "empezar", "corregir", "comenzar", "continuar", "començar", "start", "start grading" or "resume", or names an assignment to grade. It asks which assignment (a folder in tareas/), creates its folder, says which files go where, checks them with arranque.py, asks the settings in one screen and a summary, writes them into the task's politicas.md, then hands over to GRADING_GUIDE.md.
---

# /corregir: start or resume the grading of one assignment

The user is usually an instructor who grades alone and has never used an AI tool. Make every
step a question on screen with clear options, say in plain words what you are doing, and never
ask them to type a command. This skill covers the start-up (GRADING_GUIDE.md, step 0). After it,
follow GRADING_GUIDE.md, asking every decision it marks **TA** as section 7 below says, and the
settings left for later at the step that needs them (section 6).

If you have not read `GRADING_GUIDE.md` and `ARRANQUE.md` in full in this session, read them first
(AGENTS.md requires it). Do not show the user what you read.

## Rules that hold throughout

- **Privacy.** Every task folder `tareas/<name>/` has three private folders: `entregas/`,
  `estudiantes/` and `final/`. Never open, read, list, glob or grep them, never name them in a
  shell command, and never check whether a file inside them exists. Only the tools do that
  (`arranque.py` counts what is there). Never list or search `tareas/` or a task folder
  recursively (no `find`, `tree`, `ls -R`, `**` globs): to see which tasks exist, run
  `nueva_tarea.py --lista`; to see one task's state, run `arranque.py`. Read only exact paths you
  know, such as `tareas/<name>/politicas.md`. A hook (`tools/guardia.py`) blocks recursive listings
  and searches into `tareas/`; if it blocks a command, do not look for a way around it: use the
  tool the guide names.
- **One task at a time.** Once the user has chosen a task, never open another task's folder.
- **A folder the user names outside the workspace** (the unzipped Moodle download, e-mailed
  submissions) goes to `anonymize_submissions.py --from` as an argument only. Never list it or
  open anything in it: its file names identify students.
- **Never repeat a student's name**, even if the user writes one, or one you see in a page crop.
- **Commands.** From the workspace (the session's working directory) for `nueva_tarea.py` and
  `open`/`explorer`; every other tool runs from inside the task folder:
  `cd "tareas/<name>" && python -I ../../tools/<tool>.py . …`. Do not leave the shell inside the
  task folder: start each command from the workspace with its own `cd`. A tool that fails prints
  only the kind of error; `CORRECCION_DEBUG=1` before the command shows the full trace, on this
  computer only.
- **Python.** The commands say `python`. Once per session, before the first tool, find the one
  with PyMuPDF. Try, in this order: the virtual environment the user guides recommend,
  `~/correccion-venv/bin/python -I -c "import fitz"` (Windows:
  `%USERPROFILE%\correccion-venv\Scripts\python -I -c "import fitz"`), then
  `python3 -I -c "import fitz"` (Mac, Linux), then `python -I -c "import fitz"`
  (Windows). If the user told you which Python to use, use that one. Use the first that works
  everywhere this skill and the guide say `python`. If none works, ask (header "Python", «Para
  corregir necesito Python con PyMuPDF y no lo encuentro. ¿Qué hacemos?»: «Tengo un entorno virtual
  con PyMuPDF» (then ask its path in chat and use its `python`) / «Ayúdame a instalarlo» (then walk
  them through README.md, Requirements, one command at a time, which they run themselves)).
- **politicas.md** holds the user's answers. Write each answer into it as soon as the user gives
  it (section 5 says how), never an answer the user did not give, and never change the wording
  before the colon of an item. The template's own answers are recommendations the user accepts in
  the summary screen; they are not yours to change.

## How to ask

- Every question goes through the **AskUserQuestion** tool: up to 4 questions per call, 2 to 4
  options per question, a `header` of at most 12 characters, one choice per question
  (`multiSelect: false`) unless this skill says otherwise. The tool adds "Otro" (Other) by itself:
  never add it as an option. An answer that comes through it is free text: read it, and ask again
  if it does not fit.
- When an option is recommended, put it first and end its label with "(Recomendado)" (Catalan
  "(Recomanat)", English "(Recommended)"). Where this skill marks no option as recommended, do not
  add one: those are the user's choices (anonymizing, and every copying and AI confirmation).
- **Language.** Write to the user in the language they write in, castellano by default. The
  wording below is the Spanish one; if the user writes in Catalan or English, translate the
  question, the header and the options, keeping their meaning and order. The questions address the
  user as "usted" (Catalan "vostè"); if the user writes with "tú", follow them. The options are the
  user's own replies, so they may speak to you with "tú" («Ayúdame…»).
- Free text (a name, a path, a date) is asked in a plain chat message, not with AskUserQuestion,
  unless the question below says to use "Otro".
- Ask only what is still blank in `politicas.md`. Skip a question whose item already has an
  answer; skip a call whose questions are all answered.
- Plain words: "la carpeta de la tarea", "la lista de clase", "las entregas". Do not paste a
  tool's output unless the user asks; say what it means.

## 1. The account (once per workspace, the first time only)

Read the workspace's `curso.json` (next to `GRADING_GUIDE.md`). If it has the keys `cuenta` and
`aprobacion_institucional` with a value, skip this section. Otherwise, before anything else, ask
one call with two questions (no recommended option in either):

1. header "Cuenta", «¿Con qué cuenta de Claude va a corregir?»: «Max» / «Una cuenta institucional de
   la universidad (Team, Enterprise, Education)» / «Pro» / «API» → `Max`, `institucional`, `Pro`,
   `API`.
2. header "Aprobación", «¿Ha aprobado su universidad que se use esa cuenta con trabajos de
   estudiantes?»: «Sí» / «No lo sé» / «No» → `sí`, `no lo sé`, `no`.

Write both into the workspace's `curso.json` with the Edit tool, as two more keys of the object
(`"cuenta": "Max", "aprobacion_institucional": "no lo sé"`), keeping every other key as it is.
`tools/curso.py` knows these two keys; no tool uses them. These are the only keys of `curso.json`
you ever write. Then tell the user, in a few lines, whichever of these applies:

- **Pro:** grading a class uses many tokens, and a Pro account will probably run out before the
  class is done. Recommend a Max account or an institutional one.
- **Pro or Max (consumer plans):** recommend turning off the use of their chats for training, in the
  privacy settings of their Claude account. Say that Anthropic keeps chats for a limited time, and
  longer when that setting is on, and that the period is in Anthropic's privacy policy: they should
  check it there. Give no figure of your own.
- **Institutional or API:** these come under different data terms, the ones the university (or the
  holder of the API account) agreed with Anthropic; the university can say what they allow.
- **«No lo sé» or «No»:** recommend asking the university's data-protection office before grading
  real students' work, and offer the invented example meanwhile (section 2 offers it). Never refuse
  to go on: it is the user's decision.

On the direct route the copies sent to the model keep the names written in them; say so here only
if the user asks, since section 5 explains the routes.

## 2. Which assignment (a)

From the workspace, run `python -I tools/nueva_tarea.py --lista`. It prints each task's folder
name, what is done and the likely next step (nothing from the private folders).

Ask (header "Tarea", «¿Con qué tarea quiere trabajar?»):

- With tasks: one option per task, «Continuar «<name>»», with its next step in plain words as the
  description («Va por el paso 4: el piloto»), at most three (if there are more, the three listed
  first, and the question says «Si es otra, escriba su nombre en «Otro».»), and «Empezar una tarea
  nueva» («Creo la carpeta y le digo qué archivos poner en ella»).
- With none: «Empezar una tarea nueva (Recomendado)» and «Ver antes el ejemplo inventado»
  («Recorre todo el proceso con datos inventados, sin tocar nada suyo»). For the example, run
  `python ejemplo/probar.py`, tell the user in a few lines what each step did, then ask this
  question again.

**Continue a task:** go to section 8.

**New task:** ask in chat: «¿Qué nombre le damos a la tarea? Use letras, números, espacios, guiones
(-) o guiones bajos (_), hasta 60 caracteres, por ejemplo «Tarea 3». No ponga nombres de
estudiantes, ni las palabras «entregas», «estudiantes» o «final».» (The block in
`.claude/settings.json` refuses any command that names those words, so a task called «Examen
final» could not be graded: propose another name, such as «Examen F».)

**First task (no earlier task, or the user starts blank):** from the workspace,

```
python -I tools/nueva_tarea.py "<name>"
```

which copies `plantillas/politicas.md`, with its recommended answers already in. The settings come
in section 5.

**From the second task on.** If `--lista` showed at least one earlier task, run, from the
workspace, on the most recent one (the one furthest on, if you cannot tell):

```
python -I tools/nueva_tarea.py --decisiones "<earlier task>"
```

It prints the items that carry over, with their answers: everything in its `politicas.md` except
the last section, `## Esta tarea`. Reading another task's `politicas.md` this way is allowed (it
holds no student data); nothing else of that task. If nearly all its items are blank, try the next
task, or treat this as a first task. Show the decisions on screen in a few grouped lines, in plain
words, then ask one call:

- header "Decisiones", «¿Mantenemos las decisiones de la tarea anterior («<earlier task>»)?»:
  «Mantenerlas todas (Recomendado)» / «Cambiar algunas» / «Empezar de cero» («Los valores
  recomendados de la plantilla, con la pantalla de inicio»);
- only with more than one earlier task filled in: header "Copiar de", «¿De qué tarea las copio?»,
  with up to four tasks, the most recent first (if the user picks another, show its `--decisiones`
  and ask again);
- only if the earlier task graded with assistants: header "Asistentes", «¿Siguen los mismos
  asistentes, con los mismos seminarios?»: «Sí, los mismos (Recomendado)» / «Han cambiado».

Then, from the workspace:

```
python -I tools/nueva_tarea.py "<name>" --desde "<earlier task>"     # keep all, or change some
python -I tools/nueva_tarea.py "<name>"                              # start blank
```

`--desde` copies every section but `## Esta tarea`, which comes blank, and leaves the item "Values
confirmed by the instructor (date)" blank.

- «Mantenerlas todas»: write today's date in that item (section 5, "How to write an answer").
- «Cambiar algunas»: ask which (header "Cambiar", `multiSelect: true`, two questions in one call:
  «Idioma y trato» / «Anonimizar» / «Quién corrige» / «Dudas, escala y retrasos»; then «Copia e IA» /
  «Comentarios y reglas de corrección» / «Grupos y estudiantes sin grupo»). Ask only the questions
  of the sections chosen (section 5: screen 1 for the first three, the list "Changing a value" for
  the rest), write each answer over the old one, then write today's date in the confirmation item.
- «Empezar de cero»: the first-task flow, section 5.
- Assistants «Han cambiado»: blank the item "Teaching assistants…" and ask it in chat as section 5
  says. With assistants kept, write the new task's `correccion/tas.csv` from that item (section 5).

Nothing else is asked now: the items of `## Esta tarea` come at their steps (section 6).

`nueva_tarea.py` creates `tareas/<name>/` with `entregas/`, `estudiantes/`, `correccion/`,
`preguntas_core/` and `politicas.md`, and prints the folder's absolute path and the files the user
must add. If it refuses the name, say why in plain words and ask again. If the task already exists,
ask (header "Ya existe", «Ya hay una tarea «<name>». ¿Qué hacemos?»: «Continuar esa tarea» →
section 8 / «Elegir otro nombre»).

## 3. Files in place (b)

Open the task folder for the user, from the workspace: `open "tareas/<name>"` on a Mac,
`explorer "tareas\<name>"` on Windows (Explorer reports an error code even when it worked; ignore
it), `xdg-open "tareas/<name>"` on Linux. Only the task folder itself, never a folder inside it.

Then tell the user, in their language, what goes where, from the list `nueva_tarea.py` printed and
`ARRANQUE.md` (section 2), for example:

> He abierto la carpeta de la tarea, `tareas/<name>`. Ponga en ella, con estos nombres exactos:
> - `enunciado.pdf`: el enunciado de la tarea.
> - `solucion.pdf`: la solución oficial.
> - `criterios.md`: los criterios de corrección (o `criterios.docx`: lo convierto yo).
> - `preguntas_core.md`: el texto exacto de los ejercicios del libro que cita el enunciado, con
>   las capturas en la subcarpeta `preguntas_core/`. Si no cita ninguno, escriba «ninguno».
> - En la subcarpeta `estudiantes/`, `roster.csv`: la lista de clase de Moodle (Participantes →
>   Descargar como .csv, con la columna Grupos).
> - Las entregas: en Moodle, «Descargar todas las entregas». Descomprima el ZIP en una carpeta
>   **fuera** de esta (Descargas sirve); yo las traeré después.
>
> Al final hará falta también la hoja de calificaciones de Moodle. Ya le avisaré.

Ask (header "Archivos", «¿Están ya los archivos en la carpeta de la tarea?»):

- «Sí, ya están» → section 4.
- «Todavía no» («Mientras tanto hacemos los ajustes, que no los necesitan») → say «De acuerdo:
  cuando estén, dígame «listo»», do the settings (section 5), then section 4.
- «Necesito ayuda para descargarlos de Moodle» → go through the rows of `ARRANQUE.md`, section 2,
  one file at a time, in the user's language, with Moodle's menu names as given there (Spanish,
  English in parentheses) and the advice to set Moodle to Español first. The user downloads in
  the browser; you never do. Then ask this question again.

## 4. The check (c)

Run:

```
cd "tareas/<name>" && python -I ../../tools/arranque.py .
```

It marks each item OK, MISSING, CHECK or LATER (counts only) and ends with "Likely next". Tell the
user in plain words: what is already there, what is missing or needs a look and what to do about
each (from the note on its line and `ARRANQUE.md`), and that LATER items wait until their step.
While the pilot is not approved, add the pilot reminder of `ARRANQUE.md`, section 1, in the
user's language.

The line `politicas.md` is not a missing file. It says "settings not confirmed yet" until the
summary screen of section 5 is answered, how many items are still blank, and how many are "asked
later, at their step": those are asked at the step their label names (section 6), never now.

Step 1 needs the submissions and the class list; step 3 needs `enunciado.pdf`, `solucion.pdf`,
`criterios.md` and `preguntas_core.md`. If any of these is MISSING or CHECK, ask (header "Faltan",
«Falta: <the items, in plain words>. ¿Qué hacemos?»): «Ya lo he puesto: compruébalo otra vez» (run
the check again) / «Ayúdame a conseguirlo» (as in section 3) / «Seguimos y lo pongo más tarde»
(go on; it is asked again when its step comes). Repeat until nothing step 1 needs is missing or
the user chooses later.

- `entregas/` MISSING is normal when the submissions are in a folder outside: ask in chat for its
  path: «¿En qué carpeta descomprimió la descarga de Moodle? Copie su ruta y péguela aquí (en el
  Mac: selecciónela en Finder y pulse Opción+Comando+C; en Windows: Mayúsculas + clic derecho →
  «Copiar como ruta»). No arrastre la carpeta a esta ventana.» Keep the path for step 1, as an
  argument only. If the session ends before step 1, ask again.
- `criterios.md` CHECK because only `criterios.docx` is there: offer to convert it (guide, "The
  workspace and the task folder", row `criterios.md`).
- `estudiantes/roster.csv (groups)` CHECK: no group in the class list is written like S101 G1 (they
  are letters, like 101A, or other names). This is step 0, before the import:
  run `cd "tareas/<name>" && python -I ../../tools/hoja_grupos.py .` (a dry run that prints the
  mapping, group names, labels and counts only). If it says that no student's groups say which one
  is their team, it needs the assignment's grading worksheet to tell the teams from the seminars:
  ask the user to download it now (`ARRANQUE.md`, row "The grading worksheet"), save it as
  `estudiantes/hoja_calificaciones.csv` without opening it, and run the dry run again. Show the
  mapping and ask (header "Grupos", «Los grupos de Moodle no se llaman como S101 G1. Los convierto
  así: <two or three lines of the mapping>. ¿Es correcto?»: «Sí, es correcto (Recomendado)» / «No: la
  numeración es otra» (then ask in chat for the real one, write it in the task folder as `mapa.csv`,
  columns `moodle` and `grupo`, and add `--mapa mapa.csv` to both runs)). A PROBLEM line (a team with
  no seminar, two teams with one label) is settled the same way, in `mapa.csv`. On «Sí», run it again
  with `--write`, and write item "Group labels in this course" `letters, like 101A (hoja_grupos.py at
  step 0)` or `other names (hoja_grupos.py at step 0)` and item "Mapping" `the default rules,
  confirmed <date>` (or `the --mapa file, confirmed <date>`).

## 5. The settings (d)

Read `tareas/<name>/politicas.md`. An item is blank when its line ends with a colon and nothing
after it. Most items already hold the recommended answer. With decisions carried over (section 2)
this section is already done, except what the user chose to change.

**How to write an answer.** As soon as a call returns, edit `politicas.md` with the Edit tool:
replace the item's line, `- <label>: <old answer, if any>`, with `- <label>: <answer>`, keeping
the label exactly. Write the answer text this skill gives for the option chosen (short, in English,
as the guide refers to it). An answer typed in "Otro" goes in as the user wrote it. Never write
another item, and never reword one. The date in "Values confirmed by the instructor (date)" is
today's, as `2026-12-11`.

### Screen 1: four questions (first task only)

One call, the questions whose item is still blank:

1. header "Idioma", «¿En qué idioma escribo los comentarios que leerán los estudiantes?»: the
   language the user writes in first, with "(Recomendado)", then the other two: «Castellano» /
   «Català» / «English». Item "Language of the comments students read": `castellano (es)`,
   `català (ca)` or `English (en)`.
2. header "Anonimizar", «¿Quiere anonimizar las copias antes de corregirlas?» (no recommended
   option):
   - «No: ruta directa» («Cada copia recibe un código (G01, G02…) y se corrige tal cual. Los
     correctores ven los nombres escritos en ella, pero nunca los repiten. No hay revisión a ojo.»)
     → `no: direct route B (--sin-anonimizar)`;
   - «Sí: anonimizar» («Se borran nombres, correos y números de estudiante; después revisa usted, a
     ojo, que no quede ninguno. Para las imágenes hace falta Tesseract.») → `yes: route A
     (--anonimizar)`.
   Item "Anonymize the copies".
3. header "Quién", «¿Corrige usted solo o con asistentes (TAs)?»: «Solo yo (Recomendado)» → `only
   me` / «Con asistentes» («Cada asistente revisa las dudas de sus seminarios en su propia tabla»)
   → `me with teaching assistants`. Item "Who grades".
4. header "Trato", «¿Cómo se dirigen los comentarios a los estudiantes?» (no recommended option),
   with the forms of the language recommended in question 1. Castellano: «Ustedes» / «Vosotros» /
   «Tú» / «Usted» → `ustedes`, `vosotros`, `tu`, `usted`. Català: «Vosaltres» / «Vostès» / «Tu» /
   «Vostè» → `vosaltres`, `vostes`, `tu`, `voste`. When the recommended language is English, leave
   this question out (the call has three). Item "How the comments address the students". These are
   the values of the rubric's `comentarios.tratamiento` (step 3).

Then:

- **Another language than the one recommended** in question 1: ask question 4 again with that
  language's forms, or, for English, write `none (English)` without asking.
- **Alone:** item "Teaching assistants and the seminars each one reviews": `none (I grade alone)`.
  Do not write `correccion/tas.csv`. Every later command goes without `--ta`.
- **With assistants:** ask in chat: «Escriba una línea por asistente con su nombre y sus seminarios,
  por ejemplo: Ana: S101, S102». Write the item as `Ana: S101, S102; Luis: S103` and write
  `tareas/<name>/correccion/tas.csv`:

  ```
  ta,seminarios
  Ana,S101;S102
  Luis,S103
  ```

  Seminars as the class list writes them (S and digits). If the user grades some seminars
  themselves, they get a row of their own.

### Screen 2: the summary

Show every other item that carries over, in plain words, grouped, in the user's language. For the
template's answers, for example:

> Para todo lo demás uso los valores recomendados:
> - **Dudas y nota:** le pregunto las dudas de los correctores aquí, en pantalla, una a una. La nota,
>   sobre 10.
> - **Retrasos:** una entrega tardía se queda con la mitad de la nota; decide usted si un retraso
>   está justificado. La fecha límite se la pregunto al final.
> - **Copia e IA:** si un grupo copia un ejercicio (de otro grupo o de una solución), ese ejercicio
>   vale 0; un copia-pega evidente de una herramienta de IA, lo mismo; una simple sospecha de IA,
>   solo un aviso en la nota, sin restar puntos. Decide usted cada caso; nada llega al estudiante
>   sin su confirmación.
> - **Comentarios:** tono neutro y explicativo (dicen por qué algo está mal), de una o dos frases;
>   en una respuesta correcta, «Correcto.»; pueden dar el valor correcto.
> - **Reglas de corrección:** un error arrastrado se penaliza una sola vez, donde se comete; un
>   resultado sin el desarrollo vale la mitad de los puntos; una respuesta ilegible me la marca para
>   que usted decida.
> - **Grupos:** se llaman como S101 G1; un estudiante sin grupo, o en dos, se lo pregunto a usted.
>
> Los comentarios y las reglas se los vuelvo a enseñar con la rúbrica (paso 3). Todo está en
> `politicas.md` y se puede cambiar en cualquier momento.

With assistants, add who decides on a late copy and on a copy (`me` by default). Show the answers
the file really holds, not this example, if any differ. Then ask (header "Valores", «¿Usamos estos
valores?»): «Sí (Recomendado)» / «Cambiar alguno».

- «Sí»: write today's date in "Values confirmed by the instructor (date)".
- «Cambiar alguno»: ask which (header "Cambiar", `multiSelect: true`): «Dudas, escala y retrasos» /
  «Copia e IA» / «Comentarios y reglas de corrección» / «Grupos y estudiantes sin grupo». Ask only
  the questions of those sections (below), write each answer, then write today's date.

Then, if files were missing, run the check (section 4) again, and go to step 1 of
`GRADING_GUIDE.md` (section 6 first asks what step 1 needs). If the user wants to stop here, say
how to resume: open Claude Code in the workspace and type /corregir.

### Changing a value

Each question puts the current answer first, marked "(Recomendado)" where this skill recommends
it, and writes the item named.

**Dudas, escala y retrasos**
- header "Dudas", «Cuando los correctores tengan dudas, ¿cómo prefiere contestarlas?»: «En
  pantalla, una a una (Recomendado)» («Le pregunto aquí cada caso, con la página delante. Apunto su
  respuesta en la tabla de revisión y la aplico con revision_ta.py: queda registro y copia de
  seguridad.») → `on screen` / «En una tabla, en Excel» («Le preparo una tabla CSV; la rellena en
  Excel u otra hoja de cálculo y me avisa.») → `CSV table`. Item "How doubts are answered".
- header "Escala", «¿Sobre cuánto se pone la nota? (Si es otra, escríbala en «Otro».)»: «Sobre 10
  (Recomendado)» → `out of 10` / «Sobre 100» → `out of 100`. Item "Grade scale".
- header "Retraso", «¿Qué penalización tiene una entrega tardía? (Las herramientas aplican una
  sola: la mitad de la nota.)»: «La mitad de la nota (Recomendado)» → `half the grade` / «Ninguna» →
  `none`. Item "Penalty for late work".
- only with assistants: header "Excusas", «¿Quién decide si un retraso está justificado?»: «Yo» →
  `me` / «Cada asistente en sus seminarios» → `each teaching assistant for their seminars`. Item
  "Who decides that a late copy is excused".

**Copia e IA**
- header "Copia", «Si un grupo ha copiado un ejercicio de otro grupo o de una solución (COPIA), ¿qué
  le cuesta?»: «Un 0 en ese ejercicio (Recomendado)» → `that exercise` / «Un 0 en toda la entrega» →
  `the whole submission` / «La mitad de la nota» → `half the grade`. Item "Partial copying in one
  exercise".
- header "Copia IA", «Si es un copia-pega evidente de una herramienta de IA (COPIA_IA), ¿qué le
  cuesta?»: «Un 0 en ese ejercicio (Recomendado)» / «Un 0 en toda la entrega» / «Solo un aviso, sin
  restar puntos» → `that exercise`, `the whole submission`, `a note only`. Item "Obvious copy-paste
  from AI".
- header "Sospecha IA", «Si solo hay sospecha de IA, sin copia-pega evidente (AVISO_IA), ¿qué
  pasa?»: «Solo un aviso en la nota, sin restar puntos (Recomendado)» → `a note only` / «Nada: no se
  avisa» → `nothing: no AVISO_IA proposals`. Item "AI suspicion that is not an obvious copy-paste".
- only with assistants: header "Decide", «¿Quién decide sobre una posible copia?»: «Yo» → `me` /
  «Cada asistente en sus seminarios» / «Los dos» → `each teaching assistant for their seminars`,
  `both`. Item "Who decides on a copy".

`revision_ta.py copias` reads these three costs and stops if one it needs is blank or not one of
"that exercise", "the whole submission", "half the grade", "a note only": write them in those
words.

**Comentarios y reglas de corrección** (asked again at step 3 in any case)
- header "Tono": «Neutro y explicativo (Recomendado)» / «Neutro y breve» / «Alentador» → `neutral and
  explanatory, saying why the answer is wrong`, `neutral and brief`, `encouraging`. Item "Tone".
- header "Longitud": «Una o dos frases (Recomendado)» / «Una frase» / «Hasta tres frases». Item
  "Length".
- header "Correctas", «¿Qué dice el comentario de una respuesta correcta?»: «Correcto.
  (Recomendado)» / «Nada» / «Una confirmación breve» → `"Correcto."` (in the comments' language),
  `nothing`, `a short confirmation`. Item "What a comment on a correct answer says".
- header "Solución", «¿Puede un comentario dar la respuesta correcta?»: «Sí, con el valor correcto
  (Recomendado)» → `yes, with the right value` / «No, solo dice qué está mal» → `no, only what is
  wrong`.
- header "Arrastre": «Se penaliza una sola vez, donde se comete (Recomendado)» → `penalized once,
  where it is made` / «Se penaliza en cada apartado afectado» → `penalized in every part`.
- header "Desarrollo", «Un resultado correcto sin el desarrollo que pide la pregunta:»: «La mitad de
  los puntos del apartado (Recomendado)» → `half the check's points` / «Todos los puntos» → `full
  marks` / «Ningún punto» → `none`.
- header "Ilegible": «Se marca para que yo decida (Recomendado)» → `flagged for me to decide` / «Un 0»
  → `0`.

**Grupos y estudiantes sin grupo**
- header "Sin grupo", «Un estudiante que no tiene grupo, o que aparece en dos:»: «Me lo pregunta
  cada vez (Recomendado)» → `ask me each time` / «Se corrige por su cuenta» → `graded on their own` /
  «No se corrige» → `not graded`. Item "What to do".
- header "Grupos", «¿Cómo se llaman los grupos en Moodle?»: «Como S101 G1 (Recomendado)» → `already
  like S101 G1` / «Con letras, como 101A» → `letters, like 101A (hoja_grupos.py at step 0)` / «Con
  otros nombres» → `other names (hoja_grupos.py at step 0)`. Item
  "Group labels in this course". With letters or other names, section 4 converts the class list.

Any other item still blank (one the user emptied, say), and not marked "(asked at step N)", is
asked in chat, one at a time, with the item's own options as the examples.

## 6. Settings asked at their step

These items are blank in the template, with the step in their label. Ask each when its step comes,
not before, and write it as section 5 says.

- **Step 1, before the import.**
  - "Individual or group assignment": run the dry run first (guide, step 1). If it prints «Moodle
    group ids in the folder names: N group(s)», the download is a group assignment: write `groups
    (from Moodle's download)` without asking. Otherwise ask (header "Entrega", «¿Esta tarea se
    entrega en grupo o individualmente?»: «En grupos» («En Moodle está activado «Los estudiantes
    envían en grupos»») → `groups` / «Individual» → `individual`). For an individual assignment,
    also write item "What to do" (students without a group) as `not applicable (individual)`.
  - "Submissions by e-mail accepted for this assignment" (header "Correo", «¿Acepta entregas por
    correo electrónico en esta tarea?»): «No» → `no`, and item "Mailbox…" `not accepted` / «Sí» →
    `yes`; then ask in chat «¿A qué buzón llegan y quién las recoge?» for the mailbox item, and the
    path of the folder where they are saved (as in section 4), for `--from`.
- **Step 3, with the drafted rubric on screen.** Show the comments' items and the general grading
  rules as `politicas.md` holds them, next to the rubric, and ask (header "Estilo", «Así quedarán
  los comentarios y las reglas. ¿Los dejamos así?»: «Sí (Recomendado)» / «Cambiar alguno» (then the
  questions of «Comentarios y reglas de corrección», section 5)). In the same call, the blank item
  "Graphs" (header "Gráficos", «Los gráficos:», no recommended option): «Ejes y etiquetas
  obligatorios; uno descrito solo con palabras no cuenta» / «Ejes y etiquetas obligatorios; uno
  descrito con palabras vale una parte» / «Basta con que la idea sea correcta» → `axes and labels
  required; a graph described in words does not count`, `…; a graph described in words earns
  part`, `the right idea is enough`.
- **Step 7, at the first `COPIA_IA` or `AVISO_IA` proposal**, before `revision_ta.py copias`, if the
  item "The message students read when a copy is flagged for AI" is blank. Draft it in the
  comments' language: one or two sentences, without double quotes, without the words the rubric
  always forbids (IA, AI, inteligencia artificial, intel·ligència artificial, Claude, ChatGPT,
  solucionario, solucionari), and neutral about points, since it serves both kinds. For example:
  - castellano: Algunos pasajes de esta entrega parecen escritos con una herramienta de
    generación automática de texto. El trabajo entregado debe ser propio.
  - català: Alguns passatges d'aquest lliurament semblen escrits amb una eina de generació
    automàtica de text. La feina lliurada ha de ser pròpia.
  - English: Some passages of this submission appear to have been written with an automatic
    text-generation tool. The work handed in must be your own.

  Ask (header "Mensaje IA", «Este es el mensaje que leerán los estudiantes si confirma una sospecha
  de IA: «<message>». ¿Lo usamos? (Si quiere otro, escríbalo en «Otro».)»): «Usar este texto
  (Recomendado)» / «Hazlo más breve» (then propose a shorter one and ask again). Write it in double
  quotes, with any double quotes the user typed removed.
- **Step 8, when the late groups are decided.** "Deadline" (header "Plazo", «¿Cuál es la fecha y
  hora límite de entrega, como la tiene Moodle? Escríbala en «Otro», por ejemplo 14/11 23:59.»: «No
  había fecha límite» → `none`) and "Grace after the deadline" (header "Margen", «¿Cuánto tiempo
  después de la hora límite cuenta todavía como a tiempo?»: «Ninguno» → `none` / «15 minutos» / «1
  hora»), in one call.

## 7. After the start-up: the decisions marked TA

Follow `GRADING_GUIDE.md` from here. "TA" there is the person grading, usually the user alone.
Ask every decision it marks **TA** with AskUserQuestion, never as a question buried in a long
message, with the option the guide or the evidence supports first and marked "(Recomendado)",
except where this skill says no option is recommended:

- step 1: a file held back (same name, different size), and anything the dry run reports. A group
  in `anonimizadas/no_importados.csv` sent only files the tools cannot use: tell the user which
  group (label only) and ask them to convert the files to PDF and bring them in with `--from`;
- step 2: each group NOT FOUND, NOT DECIDED or shared by two copies (the user gives the group and
  how they know it; you write it in `anonimizadas/grupos.csv` with `fuente` «a mano: …», never a
  name), each roster group with no copy (find it, or `sin_entrega.csv`), and on route A every
  name the user reports (written in `anonimizadas/tapar.csv`);
- step 3: every check of the audit whose verdict needs a ruling (one question each), the comments
  and rules (section 6), then «¿Confirma la rúbrica?» (approve / change something);
- step 4: the pilot copies (keep / swap one / ten instead of nine), the blind calibration, every
  case and flag of the pilot (as below), and the approval (below). Remind the user that it is a
  pilot whenever they ask for the whole class before approving it;
- step 6: second pass or skip it, with the guide's reason for the recommended one; the optional
  stability check;
- steps 5 or 6, and 7: the rows of the audit list (below), every case and flag left, every copying
  and AI proposal (no recommended option), and the late groups for `correccion/tardias.csv`;
- step 8: `--escalar` when the scale is not 10, the test group, and every CHECK line of
  `comprobar_final.py`, one question each;
- after hand-back: the cleanup (below).

**The pilot, step 4.**

1. Right after the pilot copies are chosen (`piloto.py .`), and before any pilot grader starts, run
   `cd "tareas/<name>" && python -I ../../tools/calibracion.py preparar . --n 3`. Open
   `correccion/calibracion/plantilla.csv` for the user (`open` / `explorer` on that one file) and say
   which columns to fill: for each row (a copy and a check), `mi_nota`, the score they would give,
   after reading the coded copy named in `archivo`; `nota_mia` is an optional note. The columns
   `que`, `max` and `valores` say what the check asks and which scores it allows. They grade before
   seeing anything the AI wrote: that is what makes the comparison worth something. Ask (header
   "Calibración", «Avíseme cuando haya guardado y cerrado la tabla.»): «Ya está» / «Prefiero
   saltarla» («La comparación no se hará»). Start the pilot graders only after the answer.
2. After the pilot pass (and its `finish_grading.py`), with the table filled, run
   `cd "tareas/<name>" && python -I ../../tools/calibracion.py comparar .`, and keep its summary (the
   agreement per check, and every difference the graders did not flag) for the approval question.
3. Cases and flags of the pilot, on screen or in a table, as below, with `--dir correccion/pasada1`.
4. The approval (header "Piloto"): the question gives, in two or three sentences, the calibration's
   result (or that it was skipped), the flags and `OTRO` left, and asks «¿Aprueba el piloto?»:
   «Apruebo: corregimos toda la clase» / «Repetimos el piloto con la rúbrica corregida» / «Quiero
   revisar algo más». Recommend the first only when the guide's rule of thumb (step 4.4) is met. On
   «Apruebo», run `cd "tareas/<name>" && python -I ../../tools/piloto.py aprobar .`, which writes
   `correccion/piloto_aprobado.json`. Until it exists, `estado.py --lote` gives only the pilot's
   copies and refuses the rest of the class, and `arranque.py` says the next step is still step 4.

**The audit, steps 5 or 6, and 7.** After the pass whose grades go to the students, run
`cd "tareas/<name>" && python -I ../../tools/auditoria.py .` (with `--dir correccion/pasada1` while
`correccion/` has no grades yet). It lists the copies a person checks by hand: where the numeric
pre-check and the grade disagree, one example per check and failure code, a random sample of
unflagged copies, and the copies close to the pass mark. Go through its rows as doubts are
answered (below), each with its page, and apply them with
`revision_ta.py aplicar . correccion/revision/auditoria.csv`. A blank decision stays pending.

**Doubts, as `politicas.md` says ("How doubts are answered").** Both ways use the same tables and
the same commands, so every decision is in a file, applied by `revision_ta.py`, with its backup and
log. Without assistants, never add `--ta`; with them, one table per assistant: `--ta "<name>"`, and
for `casos`, `--salida correccion/revision/casos_<name>.csv` as well, so that the tables do not
overwrite each other. In the pilot add `--dir correccion/pasada1` to `casos`, `exportar`,
`aplicar-casos` and `aplicar`.

1. Run the export: `cd "tareas/<name>" && python -I ../../tools/revision_ta.py casos .` (then
   `exportar .` for what is left, and `copias .` for copying and AI).
2. **CSV table:** tell the user the file's path, offer to open it (`open`/`explorer` on that one
   file), say which columns to fill (`decision`, `fallo`, `comentario`, `regla` for cases;
   `decision`, `fallo`, `comentario` per copy; `confirmar`, and `mensaje` for a COPIA) and what
   they may write, as the guide (step 7) says. Offer the page crops too (below), as files they can
   open. Ask «Avíseme cuando haya guardado y cerrado la tabla» («Ya está» / «Todavía no»), then go
   to 4.
3. **On screen:** read the table the tool wrote (it is in `correccion/revision/`, with codes and
   group labels only). Before each question, render the page it is about:
   `cd "tareas/<name>" && python -I ../../tools/recortes.py . <code> --pagina N` (or, for a whole
   table at once, `recortes.py . --desde-tabla correccion/revision/<table>.csv`), and show the PNG
   it prints (read it with the Read tool and say which page it is). On the direct route the crops
   show the names written in the copy: say so once, the first time, and never repeat a name. Then
   one question per row (up to four rows per call), in the user's language, with the check, the
   kind of doubt, how many copies, and the graders' reasons in a sentence:
   - a case: «Caso C01 · apartado 4b · gráfico · 5 copias. Los correctores proponen 0,25 (código
     SIGNO) porque … ¿Qué decide?»: «Aceptar la propuesta: 0,25 (Recomendado)» → `decision` `ok`;
     one or two other values or codes of the check → that score or `fallo` code; «Decidir copia por
     copia» → `copia`. A decision other than `ok` and `copia` needs a rule: draft it from the
     user's choice («un gráfico sin la curva pero con E bien marcado vale 0,5») and confirm it in
     the next call («Usar esta regla (Recomendado)» / write another in "Otro") → `regla`;
   - a flag on one copy, or a row of the audit list: «Mantener <score> (Recomendado)» → `ok`; other
     values or codes → that score or code; «Dejar para luego» → `dejar` (in the audit list, leave it
     blank). With OTRO, or a check with no codes whose score changes, ask for the comment,
     proposing one → `comentario`;
   - a copying or AI proposal, with the evidence and the crop of the page cited: «Confirmar» →
     `confirmar` `ok` / «Rechazar» → `no` / «Dejar para luego» (leave it blank). **No option is
     recommended**: the user decides from the evidence. Say what a confirmation costs (the column
     `que_supone`). For a confirmed COPIA, propose the message students read and confirm it →
     `mensaje`.

   Write each answer into that row's cells as soon as the call returns, and nothing else: keep
   every other cell, the row order, the `;` separator and the UTF-8 encoding (use Python's `csv`
   module with `delimiter=";"` and `encoding="utf-8-sig"` if the Edit tool cannot do it cleanly).
4. Apply with the same command either way: `aplicar-casos . correccion/revision/casos.csv`,
   `aplicar . correccion/revision/<table>.csv`, `aplicar-copias . correccion/revision/copias.csv`
   (with `--ta`/`--dir` as above). The tool checks every row and writes nothing if one is wrong:
   ask again the rows it names. It then prints every score it changed (code, group, check, old and
   new): tell the user to read that list, and show it in a few lines. If it warns that 95% or more
   of the rows kept the proposal, say so and offer to look at a few copies together. Then run
   `finish_grading.py` as the guide says.

**Copying and AI, step 7.** What each kind costs comes from `politicas.md`; if `copias` stops
because an item is blank or unreadable, ask that item (section 5, «Copia e IA»). Confirmations are
recorded in `correccion/copias_confirmadas.csv`, which `comprobar_final.py` checks (its line 9).

**Step 8.** Groups with other names (101A, say) were converted at step 0; run `hoja_grupos.py .`
again once the worksheet for the upload is in (with `--mapa mapa.csv` if step 0 used it): it applies
the mapping recorded then, already confirmed. The group ids come from the import
(`grupos_moodle.txt` in the private class-list folder, written at step 1); ask for the browser
console method of `ARRANQUE.md` only if `moodle.py` says a graded group has no id (a group whose
work came by e-mail, say). `moodle.py` takes the decimal separator from the worksheet (or from
`moodle_decimal` in `curso.json`) and says which; the test upload of one group confirms it.

**After hand-back.** Once the grades are in Moodle, run
`cd "tareas/<name>" && python -I ../../tools/limpieza.py .`, a dry run that lists what would be
deleted, and tell the user in a few lines what it is and why (the copies of the students' work
that grading left behind; on the direct route they carry the names). Ask (header "Limpieza",
«¿Borro ya estas copias?»): «Más adelante, cuando acabe el plazo de reclamaciones (Recomendado)» /
«Sí, bórralas ya». On «Sí», run it with `--borrar`. Claude Code's own transcripts of this task are
deleted with `--borrar-registros`, which the user runs from a terminal with Claude Code closed
(the running session's transcript is among them): give them the command, do not run it yourself.

## 8. Resuming a task

1. Run the check (section 4) on the chosen task and read its `politicas.md`.
2. If the settings are not confirmed yet, do section 5 with only the questions still blank. Items
   marked "(asked at step N)" wait for their step (section 6), unless that step is already here.
3. Tell the user, in plain words, how far the task has got (the "Progress" and "Likely next"
   lines) and, while the pilot is not approved ("pilot approved no"), the pilot reminder.
4. Ask (header "Seguir", «La tarea «<name>» va por <step, in plain words>. ¿Seguimos?»): «Seguir en
   el paso N (Recomendado)» / «Revisar antes los ajustes» (show the summary of section 5) / «Ver qué
   falta» (the check, in plain words). Anything step N needs that is MISSING is asked first, as in
   section 4; "continue at step N" never skips the check.
5. Then follow `GRADING_GUIDE.md` from step N, as in section 7.
