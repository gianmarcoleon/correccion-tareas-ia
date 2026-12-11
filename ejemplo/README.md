# An invented example to try the whole procedure

Everything in this folder is invented: the course, the problem set, the four groups, the students'
names, e-mail addresses (`@example.org`), ID numbers and Moodle ids. No real person, course or
institution appears in it. Use it to see what each tool does before you use the template on a real
problem set, or to check that the tools still run after you change one.

## What it contains

| File or folder | What it is | Where the guide puts it |
|---|---|---|
| `enunciado.pdf`, `solucion.pdf` | A short problem set in Spanish: a market with linear demand and supply (equilibrium, elasticity, surpluses) and a per-unit tax (new equilibrium, incidence, deadweight loss with a graph). Two exercises of three parts each, 10 points with completeness | the folder itself |
| `criterios.md` | The grading criteria: points per part and partial credit | the folder itself |
| `preguntas_core.md` | Says that the statement cites no textbook exercise | the folder itself |
| `politicas.md` | The policies, filled in with invented decisions (late work, e-mail, copying and AI, with the standard message) | the folder itself |
| `rubrica.json` | The rubric, as step 3 would leave it: failure codes, numeric checks, cases, notes. It passes `finish_grading.py --check-rubric` | the folder itself |
| `curso.json` | Course settings: a course name and the pattern of the invented student IDs (`ej` and four digits) | the folder itself, over the template's |
| `descarga_moodle/` | Moodle's "Descargar todas las entregas (Download all submissions)", unzipped: three group folders `S101 G1_104512_assignsubmission_file/` and so on | outside the folder: step 1 brings it in with `--from` |
| `por_correo/` | One submission sent by e-mail, with the group in the file name | outside the folder: `--from` |
| `estudiantes/roster.csv` | Moodle's participants list in Spanish (Nombre, Apellido(s), Número de ID, Dirección de correo, Grupos...): 14 students in 5 groups | `estudiantes/` |
| `estudiantes/hoja_calificaciones.csv` | Moodle's offline grading worksheet for the same students, maximum grade 10 | `estudiantes/` |
| `grupos_moodle.txt` | The Moodle group ids (`id,name`), deliberately not consecutive | the folder itself |
| `correccion/tas.csv`, `correccion/tardias.csv` | Two TAs, one per seminar; no late groups (header only) | `correccion/` |
| `respuestas_simuladas/` | **Simulated** work of the AI and of the TA: the four graders' files (`S101_G1.simulado.json`...) written by hand in the exact format `sonnet_grader` writes, the pilot's rulings (`decisiones.md`), the session's proposal on copying and AI (`propuestas_copia.csv`) and the TA's note that one group sent nothing (`sin_entrega.csv`) | copied in by `probar.py` at the right step |
| `generar.py` | Makes the PDFs, the class list, the worksheet and the group ids. Run it again after changing a text | - |
| `probar.py` | The driver that runs the whole procedure on a test folder (below) | - |

The four submissions cover the usual cases:

- **S101 G1**: a good submission, everything right, with a pasted graph (10 points).
- **S101 G2**: a scanned cover (the names are only in a picture, so route A needs Tesseract to
  cover them), several mistakes, and an unlabelled graph that the grader flags (6,25).
- **S102 G1**: incomplete (part 2c missing), with a passage pasted from a chatbot and parts written
  in the solution's own words. `similitud.py` flags both; the simulated TA confirms a `COPIA` of
  exercise 1 and an AI notice (3,75).
- **S102 G2**: sent by e-mail; one mistake; two passages shared word for word with S101 G1, which
  `similitud.py` reports as a pair (9,25).
- **S102 G3** sent nothing and is listed in `sin_entrega.csv`.

## Run the driver

From the repository's folder:

```
python ejemplo/probar.py                      # route A (anonymized), test folder /tmp/correccion-ejemplo
python ejemplo/probar.py --ruta B             # route B (coded, not anonymized)
python ejemplo/probar.py --segunda-pasada     # run the second pass instead of skipping it
python ejemplo/probar.py --solo-preparar      # stop before grading, to try the real graders (below)
python ejemplo/probar.py ~/prueba-ejemplo     # another test folder
```

(`python3` instead of `python` on a Mac.)

It needs Python 3 with PyMuPDF. The tools run with the interpreter in the `PYTHON` environment
variable (`PYTHON=python3 python3 ejemplo/probar.py`), by default `~/.venvs/correccion/bin/python`
if it exists, otherwise the Python that runs the driver. Tesseract is optional (route A then also
reads the scanned cover); LibreOffice or Word are not needed, since the example has no .docx.

The driver deletes the test folder and builds it again, but only a folder it made itself. It copies
the template (`tools/`, `.claude/`, the rule files, `curso.json`) and the example's files to where
the guide puts them, then runs every step of `GRADING_GUIDE.md` in order and prints each one:
`arranque.py`; `anonymize_submissions.py` (dry run, the Moodle download, the e-mailed file, a last
run for the coverage); `finish_grading.py --check-rubric`; `piloto.py`; `prechequeo.py`;
`similitud.py`; `lectura.py`; `estado.py`; `comprobar_omisiones.py`; `finish_grading.py`;
`revision_ta.py casos`; `recalibrar.py` (dry run); `segunda_pasada.py saltar` (or `preparar` and
`comprobar`); `revision_ta.py copias`, `aplicar-copias`, `casos`, `aplicar-casos`, `exportar`,
`aplicar`, `estado`; `notas_a_originales.py`; `moodle.py` (dry run, then `--write`); and
`comprobar_final.py`. It stops at the first step that fails. At the end, `comprobar_final.py`
should say "READY once a person confirms the 1 CHECK line(s)": S101 G2's group comes from the
Moodle folder's label only, because its names are in a picture.

Two things are simulated, and the driver says so at each step marked SIMULATED:

- **The graders.** Instead of starting `sonnet_grader`, it copies the files in
  `respuestas_simuladas/` to `correccion/pasada1/`, giving each the code its group got in this run
  (codes are drawn at random). `comprobar_omisiones.py` reads Claude Code's session logs to see
  which files each grader read; the driver writes a simulated log in `registro_simulado/` and gives
  it to the tool as the session folder.
- **The TA's answers.** In every review table it writes `ok` (accept the proposal) and, for the
  `COPIA`, a message for the students.

Then look in the test folder at `correccion/resumen.md`, `correccion/notas.csv`,
`correccion/similitud.md` and the annotated copies `correccion/S101_G1_comentado.pdf` and so on.
`final/` holds the originals with the notes and what would be uploaded to Moodle; here it has only
invented names, so you may open it, which you would never do with a real class.

## Try the real AI graders on the example

1. Build the folder without any simulated grade: `python ejemplo/probar.py --solo-preparar` (add
   `--ruta B` for the direct route). It stops once the copies are coded and the reading files made.
2. Open the test folder itself in Claude Code (`cd /tmp/correccion-ejemplo && claude`, or a local
   session on that folder in the desktop app), never a folder above it.
3. Ask: "Follow GRADING_GUIDE.md. This is the invented example of the template: the copies are
   coded and the rubric is confirmed; grade the four copies as the pilot." The session runs
   `arranque.py`, reminds you of the pilot, and starts one `sonnet_grader` per copy. Its real
   `comprobar_omisiones.py` check then reads the session's own logs.
4. Compare its files in `correccion/pasada1/` with `respuestas_simuladas/`. The simulated grades are
   what a careful grader should give, so large differences point to the rubric or the instructions.

Four copies cost about as much as four real ones (see the guide for the price per copy).
