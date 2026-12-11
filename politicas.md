# Policies for this problem set

Fill this in with the instructor(s) before the pilot (guide, step 0). The session applies these
policies; it never decides any of them. Every item that still ends with a colon and nothing after it
counts as blank: `tools/arranque.py` reports how many are left at the start of every session. Write
"undecided" for an item that is not settled yet, and the session asks again at step 4.

Where this file lives:

- **One folder** (one instructor, or one folder for the whole course): this file, in the problem
  set's folder, is the one used.
- **One folder per instructor** (optional): keep one shared copy in the folder that holds the
  problem set's folders (`../politicas.md`). At the start of every session `tools/arranque.py`
  copies it into each folder's `politicas.md`, keeping only that folder's own last section,
  "## Solo para esta carpeta". Edit the shared file, never the copies.

Write the date and who decided next to anything decided later, so the next TA knows where it came
from.

## Late work

The tools apply one penalty: the groups listed in `correccion/tardias.csv` (guide, step 8) get half
their grade in the worksheet. Moodle's own status column marks a submission late from the first
minute, so a grace period, if there is one, is applied by the TA when writing `tardias.csv`.

- Deadline (date and time, as the assignment in Moodle sets it):
- Grace after the deadline that still counts as on time (none, or how long):
- Penalty for late work (the tools support half the grade; anything else needs a change):
- Who decides that a late copy is excused (each TA for their seminars, the instructor):

## Submissions by e-mail

They must be handled even when none are accepted, in case some arrive (step 1, `--from`).

- Accepted (yes or no):
- Mailbox, and who collects them:
- How the group is identified (file name, subject line):

## Students without a group, or in two groups

- What to do (graded on their own, added to a group, not graded):

## Copying and use of AI

The kinds the tools know (guide, step 7): `COPIA`, copied from another group or from a solution;
`COPIA_IA`, an obvious copy-paste from an AI tool; `AVISO_IA`, an AI suspicion that is not an obvious
copy-paste. The session proposes one of them for a group, from the `similitud.py` signals and the
evidence on the pages, and the TA confirms or reverses each proposal (`revision_ta.py copias`).
Nothing about copying or AI reaches a student without that confirmation.

How the tools apply a decision, whatever you choose below:

- A confirmed `COPIA` or `COPIA_IA` row for one block sets that block, and the completeness checks
  that point to it, to 0 (the rubric's `copia` rule can annul more checks, `anula_checks`). That is
  a 0 on that exercise, nothing more.
- A 0 on the whole submission is applied by giving that group one row for EVERY block of the rubric
  in the copy proposal, all with the same `tipo` and message, so `finish_grading.py` sets every
  block, and the completeness checks that point to it, to 0.
- A confirmed `AVISO_IA` adds a note on page 1 and costs no points.
- Groups that keep only half of their grade (for instance, plainly copied work the TAs and the
  instructor agree on) go in `correccion/mitad.csv` (columns `grupo`, `mensaje`).
- `revision_ta.py` takes the standard AI message from the first message in double quotes it finds
  on a line of this file that mentions the message students read. So write that message only once,
  in double quotes, on its own item (with one folder per instructor, in each folder's own section
  at the end, so each can be in its folder's language), and write no other text in double quotes
  on such lines.

Decide:

- Partial copying in one exercise (`COPIA`), what it costs:
- Obvious copy-paste from AI (`COPIA_IA`), what it costs (that exercise, or the whole submission):
- AI suspicion that is not an obvious copy-paste (`AVISO_IA`), what it costs (a note only, or more):
- Copying in a late submission, if it is treated differently:
- What counts as a signal (the `similitud.py` scores and the graders' `observaciones`; anything else):
- Answers that use a past solution's values (the rubric's `copia` rule, or a `COPIA` proposal the TA confirms):
- Figures pasted from an answer key or a past solution (`similitud.py` reads only typed text, so the graders note them in `observaciones` with the page):
- Who decides on a copy (each TA for their seminars, the instructor, both):
- Compare with other instructors' folders of this same problem set (`similitud.py --con`; yes or no):

A figure reproduced from an answer key (the same image pasted in) is not the same as a graph the
group drew correctly and which therefore resembles it: a correct graph drawn by the group is never
copying, however close it looks. If figures in an answer key are not in the textbook, the rubric's
`notas` should say which, so the graders can tell.

The standard message is the only text about AI or copying that students read; nothing else about it
goes in a comment.

## Comments students read

The session drafts the rubric's comments from these answers (guide, step 3) and the pilot fine-tunes
them (step 4). The language goes in "Solo para esta carpeta", at the end, because it may differ by
folder. The rubric stores the address form in `comentarios.tratamiento` and the words to avoid in
`comentarios.prohibido`; `finish_grading.py` warns when a comment breaks them.

- How to address the group (Spanish: ustedes, vosotros, tú or usted; English: you):
- Tone (neutral and brief; explanatory, saying why the answer is wrong; encouraging):
- Length of a comment on one check (one sentence; up to three):
- What a comment on a correct answer says (nothing, "Correcto.", a short confirmation):
- Words or phrases never to use in comments (for example "obviously", references to other groups or years):
- Whether a comment may give the right answer, or only say what is wrong:
- The general comment at the end (two or three sentences, or none):

Never in a comment, whatever is decided above: a student's name, anything about copying or AI beyond
the standard message, other groups' work, last year's solution.

## General grading rules

Rules that hold for every exercise of this problem set. The session writes them into the rubric
(its codes, `casos` and `notas`), so the graders apply them without flagging; anything that comes
up later is a ruling in `correccion/decisiones.md` (guide, step 4).

- Errors carried forward (a wrong result used correctly in a later part: penalized once, or in every part):
- A correct result without the working or the justification the question asks for:
- Rounding, units and currency (how strict):
- Graphs (when one is required; axes and labels required or not; a described graph instead of a drawn one):
- Answers in another order, in another language, or spread over several pages:
- Illegible or cut-off answers (0, or a flag for the TA):
- Partial credit by default (only the values in the criteria, or half points where the criteria are silent):
- Anything the criteria ask for that the question does not (grade what the question asks, or what the criteria ask):

## Groups named with letters

The tools label groups `S101 G1` (seminar S plus digits, group G plus a number). If the course names
its groups another way (701A, 701B…), `tools/hoja_grupos.py` rewrites the labels in the worksheet and
the class list. Its default rule is A = G1, B = G2… within each seminar; another numbering needs a
`--mapa` file.

- Group labels in this course (already `S101 G1`, or letters, or another form):
- Mapping confirmed with the instructor (the default rule, or a `--mapa` file):

## Anything else decided for this problem set

- Route (anonymize the copies, route A, or not, route B; guide, "Before step 1"):
- Where the folders live (your computer only, or a shared drive your institution approves for student work):
- Other:

## Solo para esta carpeta

This last section is what may differ by folder when there is one folder per instructor;
`arranque.py` keeps it when it copies the shared file. Keep the heading exactly as written. In a
single folder, use it the same way.

- Language of the comments for this folder (Spanish, English…):
- The message students read when a copy is flagged for AI (one sentence, in double quotes, in this folder's language):
- Group labels in this folder, if they differ from the rest:
