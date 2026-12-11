---
name: corregir
description: Start or resume grading an assignment in this workspace. Use it at the start of every grading session, before anything else, and whenever the user types /corregir or says "empezar", "corregir", "comenzar", "continuar", "començar", "start", "start grading" or "resume", or names an assignment to grade. It asks which assignment (a folder in tareas/), creates its folder, says which files go where, checks them with arranque.py, asks the settings one screen at a time and writes them into the task's politicas.md, then hands over to GRADING_GUIDE.md.
---

# /corregir: start or resume the grading of one assignment

The user is usually an instructor who grades alone and has never used an AI tool. Make every
step a question on screen with clear options, say in plain words what you are doing, and never
ask them to type a command. This skill covers the start-up (GRADING_GUIDE.md, step 0, and the
route question before step 1). After it, follow GRADING_GUIDE.md, asking every decision it marks
**TA** as described in section 6 below.

If you have not read `GRADING_GUIDE.md` and `ARRANQUE.md` in full in this session, read them first
(AGENTS.md requires it). Do not show the user what you read.

## Rules that hold throughout

- **Privacy.** Every task folder `tareas/<name>/` has three private folders: `entregas/`,
  `estudiantes/` and `final/`. Never open, read, list, glob or grep them, never name them in a
  shell command, and never check whether a file inside them exists. Only the tools do that
  (`arranque.py` counts what is there). Never list or search `tareas/` or a task folder
  recursively (no `find`, `tree`, `ls -R`, `**` globs): to see which tasks exist, run
  `nueva_tarea.py --lista`; to see one task's state, run `arranque.py`. Read only exact paths you
  know, such as `tareas/<name>/politicas.md`.
- **One task at a time.** Once the user has chosen a task, never open another task's folder.
- **A folder the user names outside the workspace** (the unzipped Moodle download, e-mailed
  submissions) goes to `anonymize_submissions.py --from` as an argument only. Never list it or
  open anything in it: its file names identify students.
- **Never repeat a student's name**, even if the user writes one.
- **Commands.** From the workspace (the session's working directory) for `nueva_tarea.py` and
  `open`/`explorer`; every other tool runs from inside the task folder:
  `cd "tareas/<name>" && python -I ../../tools/<tool>.py . …`. Do not leave the shell inside the
  task folder: start each command from the workspace with its own `cd`.
- **Python.** The commands say `python`. Once per session, before the first tool, find the one
  with PyMuPDF. Try, in this order: the virtual environment the user guides recommend,
  `~/correccion-venv/bin/python -I -c "import fitz"` (Windows:
  `%USERPROFILE%\correccion-venv\Scripts\python -I -c "import fitz"`), then
  `python3 -I -c "import fitz"` (Mac, Linux), then `python -I -c "import fitz"`
  (Windows). If the user told you which Python to use, use that one. Use the first that works everywhere this skill and the guide say `python`. If none
  works, ask (header "Python", «Para corregir necesito Python con PyMuPDF y no lo encuentro.
  ¿Qué hacemos?»: «Tengo un entorno virtual con PyMuPDF» (then ask its path in chat and use its
  `python`) / «Ayúdame a instalarlo» (then walk them through README.md, Requirements, one command
  at a time, which they run themselves)).
- **politicas.md** holds the user's answers. Write each answer into it as soon as the user gives
  it (section 4 says how), never an answer the user did not give, and never change the wording
  before the colon of an item.

## How to ask

- Every question goes through the **AskUserQuestion** tool: up to 4 questions per call, 2 to 4
  options per question, a `header` of at most 12 characters, one choice per question
  (`multiSelect: false`). The tool adds "Otro" (Other) by itself: never add it as an option. An
  answer that comes through it is free text: read it, and ask again if it does not fit.
- When an option is recommended, put it first and end its label with "(Recomendado)" (Catalan
  "(Recomanat)", English "(Recommended)"). Where this skill marks no option as recommended, do not
  add one: those are the user's choices (anonymizing, above all).
- **Language.** Write to the user in the language they write in, castellano by default. The
  wording below is the Spanish one; if the user writes in Catalan or English, translate the
  question, the header and the options, keeping their meaning and order.
- Free text (a name, a path, a date) is asked in a plain chat message, not with AskUserQuestion,
  unless the question below says to use "Otro".
- Ask only what is still blank in `politicas.md`. Skip a question whose item already has an
  answer; skip a call whose questions are all answered.
- Plain words: "la carpeta de la tarea", "la lista de clase", "las entregas". Do not paste a
  tool's output unless the user asks; say what it means.

## 1. Which assignment (a)

From the workspace, run `python -I tools/nueva_tarea.py --lista`. It prints each task's folder
name, what is done and the likely next step (nothing from the private folders).

Ask (header "Tarea", «¿Con qué tarea quieres trabajar?»):

- With tasks: one option per task, «Continuar «<name>»», with its next step in plain words as the
  description («Va por el paso 4: el piloto»), at most three (if there are more, the three listed
  first, and the question says «Si es otra, escribe su nombre en «Otro».»), and «Empezar una tarea
  nueva» («Creo la carpeta y te digo qué archivos poner en ella»).
- With none: «Empezar una tarea nueva (Recomendado)» and «Ver antes el ejemplo inventado»
  («Recorre todo el proceso con datos inventados, sin tocar nada tuyo»). For the example, run
  `python ejemplo/probar.py`, tell the user in a few lines what each step did, then ask this
  question again.

**Continue a task:** go to section 7.

**New task:** ask in chat: «¿Qué nombre le damos a la tarea? Usa letras, números, espacios,
guiones (-) o guiones bajos (_), hasta 60 caracteres, por ejemplo «Tarea 3». No pongas nombres de
estudiantes, ni las palabras «entregas», «estudiantes» o «final».» (The block in
`.claude/settings.json` refuses any command that names those words, so a task called «Examen
final» could not be graded: propose another name, such as «Examen F».)

**Keep the decisions of an earlier task (from the second task on).** If `--lista` showed at least
one earlier task, offer to carry its decisions over (if `--decisiones`, below, says nearly all its
items are blank, try the next task, or skip the offer). Everything in its
`politicas.md` except the last section, `## Esta tarea` (deadline, grace, e-mail for this
assignment, individual or group, anything specific to it), carries over. From the workspace, run

```
python -I tools/nueva_tarea.py --decisiones "<earlier task>"
```

on the most recent task (the one furthest on, if you cannot tell). It prints the carried-over items
with their answers. Reading another task's `politicas.md` this way is allowed (it holds no student
data); nothing else of that task. Show the list on screen, grouped by section and in plain words,
then ask:

- header "Decisiones", «Estas son las decisiones de «<earlier task>». ¿Las mantenemos para la
  nueva tarea?»: «Mantenerlas todas (Recomendado)» / «Mantenerlas, pero cambiar algunas» /
  «Empezar de cero»;
- with more than one earlier task filled in, in the same call: header "Copiar de", «¿De qué tarea
  las copio?», with up to four tasks, the most recent first (show `--decisiones` of another one if
  the user picks it, and ask again).

With «Mantenerlas, pero cambiar algunas», ask which sections to ask again (header "Cambiar",
`multiSelect: true`, up to four options per question, two questions if needed): «Idioma y trato»,
«Anonimizar», «Quién corrige y cómo se contestan las dudas», «Escala y retrasos», «Copia e IA»,
«Reglas de corrección», «Comentarios», «Grupos». Then, from the workspace:

```
python -I tools/nueva_tarea.py "<name>" --desde "<earlier task>"     # keep (all or some)
python -I tools/nueva_tarea.py "<name>"                              # from blank, or no earlier task
```

After `--desde`, blank in the new `politicas.md` the items of the sections the user wants to change
(remove the answer after the colon, keep the label), so that section 4 asks them. With assistants
carried over, ask whether they and their seminars are still the same (header "Asistentes": «Sí,
los mismos (Recomendado)» / «Han cambiado»; if they changed, blank the item "Teaching
assistants…"), and write the new task's `correccion/tas.csv` from that item as section 4 says
after call 1.

`nueva_tarea.py` creates `tareas/<name>/` with `entregas/`, `estudiantes/`, `correccion/`,
`preguntas_core/` and `politicas.md` (from `plantillas/politicas.md`, or the earlier task's with
`--desde`), and prints the folder's absolute path and the files the user must add. If it refuses
the name, say why in plain words and ask again. If the task already exists, ask (header "Ya
existe", «Ya hay una tarea «<name>». ¿Qué hacemos?»: «Continuar esa tarea» → section 7 / «Elegir
otro nombre»).

## 2. Files in place (b)

Open the task folder for the user, from the workspace: `open "tareas/<name>"` on a Mac,
`explorer "tareas\<name>"` on Windows (Explorer reports an error code even when it worked; ignore
it), `xdg-open "tareas/<name>"` on Linux. Only the task folder itself, never a folder inside it.

Then tell the user, in their language, what goes where, from the list `nueva_tarea.py` printed and
`ARRANQUE.md` (section 2), for example:

> He abierto la carpeta de la tarea, `tareas/<name>`. Pon en ella, con estos nombres exactos:
> - `enunciado.pdf`: el enunciado de la tarea.
> - `solucion.pdf`: la solución oficial.
> - `criterios.md`: los criterios de corrección (o `criterios.docx`: lo convierto yo).
> - `preguntas_core.md`: el texto exacto de los ejercicios del libro que cita el enunciado, con
>   las capturas en la subcarpeta `preguntas_core/`. Si no cita ninguno, escribe «ninguno».
> - En la subcarpeta `estudiantes/`, `roster.csv`: la lista de clase de Moodle (Participantes →
>   Descargar como .csv, con la columna Grupos).
> - Las entregas: en Moodle, «Descargar todas las entregas». Descomprime el ZIP en una carpeta
>   **fuera** de esta (Descargas sirve); yo las traeré después.
>
> Al final harán falta también la hoja de calificaciones de Moodle y, si la tarea es en grupos,
> los números de grupo de Moodle. Ya te avisaré.

Ask (header "Archivos", «¿Están ya los archivos en la carpeta de la tarea?»):

- «Sí, ya están» → section 3.
- «Todavía no» («Mientras tanto podemos hacer los ajustes, que no los necesitan») → say «De
  acuerdo: cuando estén, dime «listo»», do the settings (section 4), then section 3 before the
  summary (section 5).
- «Necesito ayuda para descargarlos de Moodle» → go through the rows of `ARRANQUE.md`, section 2,
  one file at a time, in the user's language, with Moodle's menu names as given there (Spanish,
  English in parentheses) and the advice to set Moodle to Español first. The user downloads in
  the browser; you never do. Then ask this question again.

## 3. The check (c)

Run:

```
cd "tareas/<name>" && python -I ../../tools/arranque.py .
```

It marks each item OK, MISSING, CHECK or LATER (counts only) and ends with "Likely next". Tell the
user in plain words: what is already there, what is missing or needs a look and what to do about
each (from the note on its line and `ARRANQUE.md`), and that LATER items wait until their step.
While the pilot is not approved, add the pilot reminder of `ARRANQUE.md`, section 1, in the
user's language. An item `politicas.md` marked CHECK only means blank settings: section 4 handles
it, so do not list it as a missing file.

Step 1 needs the submissions and the class list; step 3 needs `enunciado.pdf`, `solucion.pdf`,
`criterios.md` and `preguntas_core.md`. If any of these is MISSING or CHECK, ask (header "Faltan",
«Falta: <the items, in plain words>. ¿Qué hacemos?»): «Ya lo he puesto: comprueba otra vez» (run
the check again) / «Ayúdame a conseguirlo» (as in section 2) / «Seguimos y lo pongo más tarde»
(go on; it is asked again when its step comes). Repeat until nothing step 1 needs is missing or
the user chooses later.

- `entregas/` MISSING is normal when the submissions are in a folder outside: ask in chat for its
  path: «¿En qué carpeta descomprimiste la descarga de Moodle? Copia su ruta y pégala aquí (en el
  Mac: selecciónala en Finder y pulsa Opción+Comando+C; en Windows: Mayúsculas + clic derecho →
  «Copiar como ruta»). No arrastres la carpeta a esta ventana.» Keep the path for step 1, as an
  argument only. If the session ends before step 1, ask again.
- With e-mailed submissions accepted (section 4), ask for that folder's path the same way.
- `criterios.md` CHECK because only `criterios.docx` is there: offer to convert it (guide, "The
  workspace and the task folder", row `criterios.md`).

## 4. The settings (d)

Read `tareas/<name>/politicas.md`. An item is blank when its line ends with a colon and nothing
after it. Ask the calls below in order, each with only its questions still blank.
With decisions carried over from an earlier task (section 1), that is usually only call 3 and
the sections the user chose to change.

**How to write an answer.** As soon as a call returns, edit `politicas.md` with the Edit tool:
replace the item's line, `- <label>:`, with `- <label>: <answer>`, keeping the label exactly. Write
the answer text this skill gives for the option chosen (short, in English, as the guide refers to
it). An answer typed in "Otro" goes in as the user wrote it. Never write another item, and never
reword one.

### Call 1 (four questions)

1. header "Idioma", «¿En qué idioma escribo los comentarios que leerán los estudiantes?»: the
   language the user writes in first, with "(Recomendado)", then the other two: «Castellano» /
   «Català» / «English». Item "Language of the comments students read": `castellano (es)`,
   `català (ca)` or `English (en)`.
2. header "Anonimizar", «¿Quieres anonimizar las copias antes de corregirlas?» (no recommended
   option):
   - «No: ruta directa» («Cada copia recibe un código (G01, G02…) y se corrige tal cual. Los
     correctores ven los nombres escritos en ella, pero nunca los repiten. No hay revisión a ojo.»)
     → `no: direct route B (--sin-anonimizar)`;
   - «Sí: anonimizar» («Se borran nombres, correos y números de estudiante; después revisas tú, a
     ojo, que no quede ninguno. Para las imágenes hace falta Tesseract.») → `yes: route A
     (--anonimizar)`.
   Item "Anonymize the copies".
3. header "Quién", «¿Corriges tú solo o con asistentes (TAs)?»: «Solo yo (Recomendado)» → `only
   me` / «Con asistentes» («Cada asistente revisa las dudas de sus seminarios en su propia tabla»)
   → `me with teaching assistants`. Item "Who grades".
4. header "Dudas", «Cuando los correctores tengan dudas (en el piloto y en la revisión final),
   ¿cómo prefieres contestarlas?»:
   - «En pantalla, una a una (Recomendado)» («Te pregunto aquí cada caso, con la propuesta del
     corrector como opción recomendada. Apunto tu respuesta en la tabla de revisión y la aplico con
     revision_ta.py: queda registro y copia de seguridad.») → `on screen`;
   - «En una tabla, en Excel» («Te preparo una tabla CSV; la rellenas en Excel u otra hoja de
     cálculo y me avisas.») → `CSV table`.
   Item "How doubts are answered".

After call 1:

- **Alone:** item "Teaching assistants and the seminars each one reviews": `none (I grade alone)`.
  Do not write `correccion/tas.csv`. Every later command goes without `--ta`.
- **With assistants:** ask in chat: «Escribe una línea por asistente con su nombre y sus seminarios,
  por ejemplo: Ana: S101, S102». Write the item as `Ana: S101, S102; Luis: S103` and write
  `tareas/<name>/correccion/tas.csv`:

  ```
  ta,seminarios
  Ana,S101;S102
  Luis,S103
  ```

  Seminars as the class list writes them (S and digits). If the user grades some seminars
  themselves, they get a row of their own.

### Call 2

1. header "Trato", «¿Cómo se dirigen los comentarios a los estudiantes?» (no recommended option;
   only for castellano and català). Castellano: «Ustedes» / «Vosotros» / «Tú» / «Usted» →
   `ustedes`, `vosotros`, `tu`, `usted`. Català: «Vosaltres» / «Vostès» / «Tu» / «Vostè» →
   `vosaltres`, `vostes`, `tu`, `vosté`. For English do not ask: write `none (English)`. Item "How
   the comments address the students". These are the values of the rubric's
   `comentarios.tratamiento` (step 3).
2. header "Escala", «¿Sobre cuánto se pone la nota?» (the question adds «Si es otra, escríbela en
   «Otro».»): «Sobre 10 (Recomendado)» → `out of 10` / «Sobre 100» → `out of 100`. Item "Grade
   scale".
3. header "Retraso", «¿Qué penalización tiene una entrega tardía? (Las herramientas aplican una
   sola: la mitad de la nota. Qué grupos la reciben se decide al final.)»: «La mitad de la nota
   (Recomendado)» → `half the grade` / «Ninguna» → `none`. Item "Penalty for late work".
4. Only with assistants: header "Excusas", «¿Quién decide si un retraso está justificado?»: «Yo» →
   `me` / «Cada asistente en sus seminarios» → `each teaching assistant for their seminars`.
   Alone, do not ask: write `me`. Item "Who decides that a late copy is excused".

### Call 3: this assignment only (section "## Esta tarea")

These four are asked for every task, also when the rest was carried over.

1. header "Entrega", «¿Esta tarea se entrega en grupo o individualmente?»: «En grupos» («En Moodle
   está activado «Los estudiantes envían en grupos»») → `groups` / «Individual» → `individual`.
   Item "Individual or group assignment".
2. header "Plazo", «¿Cuál es la fecha y hora límite de entrega, como la tiene Moodle? Escríbela en
   «Otro», por ejemplo 14/11 23:59.»: «La miro en Moodle y te la digo al final» → `to be given at
   step 8` / «No hay fecha límite» → `none`. Item "Deadline".
3. header "Margen", «¿Cuánto tiempo después de la hora límite cuenta todavía como a tiempo?»:
   «Ninguno» → `none` / «15 minutos» / «1 hora». Item "Grace after the deadline".
4. header "Correo", «¿Aceptas entregas por correo electrónico en esta tarea?»: «No» → item
   "Submissions by e-mail accepted for this assignment" `no`, and item "Mailbox for e-mailed
   submissions" `not accepted` / «Sí» → `yes`, then ask in chat «¿A qué buzón llegan y quién las
   recoge?» for the mailbox item (offer the earlier task's answer, if there was one).

The other two items of "## Esta tarea" have defaults (`no` for comparing with another task folder,
`nothing so far`); if a copied file left them blank, write those defaults and show them in the
summary.

### Call 4: copying and AI

Before the call, explain in a few lines, in the user's language: a script (`similitud.py`)
measures how close each copy is to the solution and to the other copies, and the traces of AI;
you then propose one of three kinds for a group, and nothing reaches a student until the user
confirms it: **COPIA** (copied from another group or from a solution), **COPIA_IA** (an obvious
copy-paste from an AI tool), **AVISO_IA** (a suspicion of AI that is not an obvious copy-paste).

1. header "Copia", «Si un grupo ha copiado un ejercicio de otro grupo o de una solución (COPIA),
   ¿qué le cuesta?»: «Un 0 en ese ejercicio (Recomendado)» → `0 on that exercise` / «Un 0 en toda la
   entrega» → `0 on the whole submission` / «La mitad de la nota» → `half the grade
   (correccion/mitad.csv)`. Item "Partial copying in one exercise".
2. header "Copia IA", «Si es un copia-pega evidente de una herramienta de IA (COPIA_IA), ¿qué le
   cuesta?»: «Un 0 en ese ejercicio (Recomendado)» / «Un 0 en toda la entrega» / «Solo un aviso,
   sin restar puntos» → `0 on that exercise`, `0 on the whole submission`, `a note only, no points
   lost`. Item "Obvious copy-paste from AI".
3. header "Sospecha IA", «Si solo hay sospecha de IA, sin copia-pega evidente (AVISO_IA), ¿qué
   pasa?»: «Solo un aviso en la nota, sin restar puntos (Recomendado)» → `a note only, no points
   lost` / «Nada: no se avisa» → `nothing: no AVISO_IA proposals`. Item "AI suspicion that is not
   an obvious copy-paste".
4. Only with assistants: header "Decide", «¿Quién decide sobre una posible copia?»: «Yo» → `me` /
   «Cada asistente en sus seminarios» / «Los dos» → `each teaching assistant for their seminars`,
   `both`. Alone, do not ask: write `me`. Item "Who decides on a copy".

### Call 5

1. header "Mensaje IA". Draft the standard message in the comments' language: one or two
   sentences, without double quotes, without the words the rubric always forbids (IA, AI,
   inteligencia artificial, intel·ligència artificial, Claude, ChatGPT, solucionario, solucionari),
   and neutral about points, since it is used both for COPIA_IA and for AVISO_IA. For example:
   - castellano: Algunos pasajes de esta entrega parecen escritos con una herramienta de
     generación automática de texto. El trabajo entregado debe ser propio.
   - català: Alguns passatges d'aquest lliurament semblen escrits amb una eina de generació
     automàtica de text. La feina lliurada ha de ser pròpia.
   - English: Some passages of this submission appear to have been written with an automatic
     text-generation tool. The work handed in must be your own.

   Ask «Este es el mensaje que leerán los estudiantes cuando confirmes una sospecha de IA:
   «<message>». ¿Lo usamos? (Si quieres otro, escríbelo en «Otro».)»: «Usar este texto
   (Recomendado)» / «Hazlo más breve» (then propose a shorter one and ask again). Write it in
   double quotes, with any double quotes the user typed removed: item "The message students read
   when a copy is flagged for AI". Skip this question if AVISO_IA and COPIA_IA were both answered
   with nothing that reaches students (then write `none`).
2. header "Sin grupo", «Un estudiante que no tiene grupo, o que aparece en dos:»: «Se corrige por
   su cuenta (Recomendado)» → `graded on their own` / «Se añade a un grupo (lo decido yo)» → `added
   to a group, decided by me` / «No se corrige» → `not graded`. For an individual assignment do
   not ask: write `not applicable (individual)`; a later task in groups that carries this answer
   over asks it again. Item "What to do".
3. header "Grupos", «¿Cómo se llaman los grupos en Moodle?»: «Como S101 G1 (Recomendado)» →
   `already like S101 G1` / «Con letras, como 101A» → `letters, like 101A (hoja_grupos.py at step
   8)`. Item "Group labels in this course".

### Call 6: general grading rules

1. header "Arrastre", «Un error que se arrastra (un resultado mal calculado que luego se usa bien):»:
   «Se penaliza una sola vez, donde se comete (Recomendado)» → `penalized once, where it is made` /
   «Se penaliza en cada apartado afectado» → `penalized in every part`. Item "Errors carried
   forward".
2. header "Desarrollo", «Un resultado correcto sin el desarrollo o la justificación que pide la
   pregunta:»: «Parte de los puntos, según los criterios (Recomendado)» → `part of the points, as
   the criteria say` / «Todos los puntos» → `full marks` / «Ningún punto» → `none`. Item "A correct
   result without the working".
3. header "Gráficos", «Los gráficos:» (no recommended option): «Ejes y etiquetas obligatorios; uno
   descrito solo con palabras no cuenta» / «Ejes y etiquetas obligatorios; uno descrito con
   palabras vale una parte» / «Basta con que la idea sea correcta» → `axes and labels required; a
   graph described in words does not count`, `…; a graph described in words earns part`, `the
   right idea is enough`. Item "Graphs".
4. header "Ilegible", «Una respuesta ilegible o cortada:»: «Se marca para que yo decida
   (Recomendado)» → `flagged for me to decide` / «Un 0» → `0`. Item "Illegible or cut-off answers".

### Call 7: the comments

1. header "Tono", «¿Qué tono tienen los comentarios?»: «Neutro y breve (Recomendado)» / «Explicativo:
   dicen por qué está mal» / «Alentador» → `neutral and brief`, `explanatory`, `encouraging`. Item
   "Tone".
2. header "Longitud", «¿Cuánto ocupa el comentario de cada apartado?»: «Una frase (Recomendado)» /
   «Hasta tres frases» → `one sentence`, `up to three sentences`. Item "Length".
3. header "Correctas", «¿Qué dice el comentario de una respuesta correcta?»: «Nada» / «Correcto.» /
   «Una confirmación breve» → `nothing`, `"Correcto."` (in the comments' language), `a short
   confirmation`. Item "What a comment on a correct answer says".
4. header "Solución", «¿Puede un comentario dar la respuesta correcta?»: «Sí, con el valor correcto
   (Recomendado)» → `yes, with the right value` / «No, solo dice qué está mal» → `no, only what is
   wrong`. Item "Whether a comment may give the right answer".

Any other item still blank (one the user emptied, say) is asked in chat, one at a time, with the
item's own options as the examples.

## 5. Summary and start (e)

If files were missing, run the check (section 3) again first. Then show the user a short summary
of `politicas.md`, in their language: every answer, with those carried over from an earlier task
marked as such, and the template's defaults marked as such too (rounding and units, answers in
another order, partial credit, comparing with another task folder, and the rest), and the missing
files, if any. Say that the summary is in `politicas.md` and can be changed
at any time. Then ask (header "Empezar", «¿Empiezo a traer las entregas?»): «Sí, empieza
(Recomendado)» / «Quiero cambiar algo» (ask which, change it, show the summary again) / «Todavía
no: lo dejamos aquí» (say how to resume: open Claude Code in the workspace and type /corregir).

On «Sí», hand over to `GRADING_GUIDE.md`: "Before step 1" takes the route from the item "Anonymize
the copies" (do not ask it again), then step 1 with the path the user gave, all from inside the
task folder (`cd "tareas/<name>" && python -I ../../tools/anonymize_submissions.py . --from "<path>"
--dry-run --explain`, and so on).

## 6. After the start-up: the decisions marked TA

Follow `GRADING_GUIDE.md` from here. "TA" there is the person grading, usually the user alone.
Ask every decision it marks **TA** with AskUserQuestion, never as a question buried in a long
message, with the option the guide or the evidence supports first and marked "(Recomendado)":

- step 1: a file held back (same name, different size), and anything the dry run reports;
- step 2: each group NOT FOUND, NOT DECIDED or shared by two copies (the user gives the group and
  how they know it; you write it in `anonimizadas/grupos.csv` with `fuente` «a mano: …», never a
  name), each roster group with no copy (find it, or `sin_entrega.csv`), and on route A every
  name the user reports (written in `anonimizadas/tapar.csv`);
- step 3: every check of the audit whose verdict needs a ruling (one question each), then «¿Confirmas
  la rúbrica?» (approve / change something);
- step 4: the pilot copies (keep / swap one / ten instead of nine), every case and flag of the pilot
  (as below), and the approval of the pilot («Apruebo: corregimos toda la clase» / «Repetimos el
  piloto con la rúbrica corregida» / «Quiero revisar algo más»). Remind the user that it is a
  pilot whenever they ask for the whole class before approving it;
- step 6: second pass or skip it, with the guide's reason for the recommended one; the optional
  stability check;
- step 7: every case and flag left (as below), every copying and AI proposal, the two or three
  unflagged copies picked at random, and the late groups for `correccion/tardias.csv`;
- step 8: the letter mapping of `hoja_grupos.py`, `--escalar` when the scale is not 10, the test
  group, and every CHECK line of `comprobar_final.py`, one question each.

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
   they may write, as the guide (step 7) says. Ask «Avísame cuando hayas guardado y cerrado la
   tabla» («Ya está» / «Todavía no»), then go to 4.
3. **On screen:** read the table the tool wrote (it is in `correccion/revision/`, with codes and
   group labels only). For each row, one question (up to four rows per call), in the user's
   language, with the check, the kind of doubt, how many copies, and the graders' reasons in a
   sentence:
   - a case: «Caso C01 · apartado 4b · gráfico · 5 copias. Los correctores proponen 0,25 (código
     SIGNO) porque … ¿Qué decides?»: «Aceptar la propuesta: 0,25 (Recomendado)» → `decision` `ok`;
     one or two other values or codes of the check → that score or `fallo` code; «Decidir copia por
     copia» → `copia`. A decision other than `ok` and `copia` needs a rule: draft it from the
     user's choice («un gráfico sin la curva pero con E bien marcado vale 0,5») and confirm it in
     the next call («Usar esta regla (Recomendado)» / write another in "Otro") → `regla`;
   - a flag on one copy: «Mantener <score> (Recomendado)» → `ok`; other values or codes → that
     score or code; «Dejar para luego» → `dejar`. With OTRO, or a check with no codes whose score
     changes, ask for the comment, proposing one → `comentario`;
   - a copying or AI proposal: «Confirmar» → `confirmar` `ok` / «Rechazar» → `no` / «Dejar para
     luego» (leave it blank), recommending what the evidence supports. For a confirmed COPIA,
     propose the message students read and confirm it → `mensaje`.

   Write each answer into that row's cells as soon as the call returns, and nothing else: keep
   every other cell, the row order, the `;` separator and the UTF-8 encoding (use Python's `csv`
   module with `delimiter=";"` and `encoding="utf-8-sig"` if the Edit tool cannot do it cleanly).
4. Apply with the same command either way: `aplicar-casos . correccion/revision/casos.csv`,
   `aplicar . correccion/revision/<table>.csv`, `aplicar-copias . correccion/revision/copias.csv`
   (with `--ta`/`--dir` as above). The tool checks every row and writes nothing if one is wrong:
   ask again the rows it names. Then run `finish_grading.py` as the guide says.

## 7. Resuming a task

1. Run the check (section 3) on the chosen task and read its `politicas.md`.
2. If items are blank, ask only those (section 4), with the same calls.
3. Tell the user, in plain words, how far the task has got (the "Progress" and "Likely next"
   lines) and, while the pilot is not approved, the pilot reminder. The pilot is approved when
   `correccion/decisiones.md` exists and the user approved it (guide, step 4.7); if "Likely next"
   says step 4 or 5 and you cannot tell, ask.
4. Ask (header "Seguir", «La tarea «<name>» va por <step, in plain words>. ¿Seguimos?»): «Seguir en
   el paso N (Recomendado)» / «Revisar antes los ajustes» (show the summary, section 5) / «Ver qué
   falta» (the check, in plain words). Anything step N needs that is MISSING is asked first, as in
   section 3; "continue at step N" never skips the check.
5. Then follow `GRADING_GUIDE.md` from step N, as in section 6.
