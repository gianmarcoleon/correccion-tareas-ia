# Policies for this assignment

This file holds the decisions for one assignment. `tools/nueva_tarea.py` copies it into the task
folder (`tareas/<name>/politicas.md`), and the start-up questions (`/corregir`) fill it in: the
session writes each answer after the colon of its item as you give it. You can also edit it
yourself in any text editor. The session applies these policies; it never decides any of them.

An item that still ends with a colon and nothing after it counts as blank: `tools/arranque.py`
reports how many are left at the start of every session, and the start-up asks only those. An item
that already has an answer here is the template's default: the start-up shows it in its summary,
and you change any you disagree with. Write "undecided" for an item that is not settled yet, and
the session asks again at step 4.

Most of these decisions carry over from one assignment to the next. Everything outside the last
section, "## Esta tarea", is kept when a new task is created from an earlier one
(`tools/nueva_tarea.py "<name>" --desde "<earlier task>"`, which the start-up offers from the
second task on); "## Esta tarea" holds what belongs to this assignment only, and it starts blank in
every new task. Keep that heading exactly as written.

Write the date next to anything decided or changed after the start-up, so that whoever picks the
grading up later knows where it came from.

## Set-up

- Language of the comments students read (castellano, català or English; in the rubric es, ca or en):
- How the comments address the students (castellano: ustedes, vosotros, tu or usted; català: vosaltres, vostes, tu or vosté; English: none):
- Anonymize the copies (yes, route A; or no, the direct route B; guide, "Before step 1"):
- Who grades (only me; or me with teaching assistants):
- Teaching assistants and the seminars each one reviews (none; or one per assistant, as in correccion/tas.csv):
- How doubts are answered (on screen, one question at a time; or in a CSV table, in Excel or a spreadsheet):
- Grade scale (out of 10; or another maximum, the one the assignment has in Moodle):

## Comments students read

The session drafts the rubric's comments from these answers (guide, step 3) and the pilot fine-tunes
them (step 4). The rubric stores the language in `comentarios.idioma`, the address form in
`comentarios.tratamiento` and the words to avoid in `comentarios.prohibido`; `finish_grading.py`
warns when a comment breaks them.

- Tone (neutral and brief; explanatory, saying why the answer is wrong; encouraging):
- Length of a comment on one check (one sentence; up to three):
- What a comment on a correct answer says (nothing; "Correcto."; a short confirmation):
- Whether a comment may give the right answer, or only say what is wrong:
- Words or phrases never to use in comments: references to other groups or to past years
- The general comment at the end: two or three sentences

Never in a comment, whatever is decided above: a student's name, anything about copying or AI beyond
the standard message, other groups' work, last year's solution.

## Late work

The tools apply one penalty: the groups listed in `correccion/tardias.csv` (guide, step 8) get half
their grade in the worksheet. Moodle's own status column marks a submission late from the first
minute, so a grace period, if there is one, is applied when `tardias.csv` is written.

- Penalty for late work (half the grade, or none; anything else needs a change to the tools):
- Who decides that a late copy is excused (me; or each teaching assistant for their seminars):

## Submissions by e-mail

They must be handled even when none are accepted, in case some arrive (step 1, `--from`). Whether
this assignment accepts them is in "## Esta tarea".

- How the group is identified: the group label in the file name ("S101G6 Tarea.pdf")

## Students without a group, or in two groups

- What to do (graded on their own; added to a group; not graded):

## Copying and use of AI

The kinds the tools know (guide, step 7): `COPIA`, copied from another group or from a solution;
`COPIA_IA`, an obvious copy-paste from an AI tool; `AVISO_IA`, an AI suspicion that is not an obvious
copy-paste. The session proposes one of them for a group, from the `similitud.py` signals and the
evidence on the pages, and the person grading confirms or reverses each proposal
(`revision_ta.py copias`). Nothing about copying or AI reaches a student without that confirmation.

How the tools apply a decision, whatever you choose below:

- A confirmed `COPIA` or `COPIA_IA` row for one block sets that block, and the completeness checks
  that point to it, to 0 (the rubric's `copia` rule can annul more checks, `anula_checks`). That is
  a 0 on that exercise, nothing more.
- A 0 on the whole submission is applied by giving that group one row for every block of the rubric
  in the copy proposal, all with the same `tipo` and message.
- A confirmed `AVISO_IA` adds a note on page 1 and costs no points.
- Groups that keep only half of their grade (plainly copied work, say) go in `correccion/mitad.csv`
  (columns `grupo`, `mensaje`).
- `revision_ta.py` takes the standard AI message from the first text in double quotes on the line
  of this file that mentions the message students read. Write that message only there, once, and
  write no other text in double quotes on that line.

Decide:

- Partial copying in one exercise (`COPIA`), what it costs (that exercise; the whole submission; half the grade):
- Obvious copy-paste from AI (`COPIA_IA`), what it costs (that exercise; the whole submission; a note only):
- AI suspicion that is not an obvious copy-paste (`AVISO_IA`), what it costs (a note only, or more):
- The message students read when a copy is flagged for AI (one sentence, in double quotes, in the comments' language):
- Who decides on a copy (me; or each teaching assistant for their seminars; or both):
- Copying in a late submission: treated as in a submission on time
- What counts as a signal: the `similitud.py` scores and the graders' `observaciones`
- Answers that use a past solution's values: the rubric's `copia` rule when it has one; otherwise a `COPIA` proposal, confirmed or reversed like any other
- Figures pasted from an answer key or a past solution: the graders note them in `observaciones` with the page (`similitud.py` reads only typed text), and the session proposes a `COPIA`

A figure reproduced from an answer key (the same image pasted in) is not the same as a graph the
group drew correctly and which therefore resembles it: a correct graph drawn by the group is never
copying, however close it looks. If figures in an answer key are not in the textbook, the rubric's
`notas` should say which, so the graders can tell.

The standard message is the only text about AI or copying that students read; nothing else about it
goes in a comment.

## General grading rules

Rules that hold for every exercise of this assignment. The session writes them into the rubric (its
codes, `casos` and `notas`), so the graders apply them without flagging; anything that comes up later
is a ruling in `correccion/decisiones.md` (guide, step 4).

- Errors carried forward (a wrong result used correctly in a later part: penalized once, or in every part):
- A correct result without the working or the justification the question asks for (full marks; part of the points; none):
- Graphs (axes and labels required or not; a graph described in words instead of drawn):
- Illegible or cut-off answers (flagged for me to decide; or 0):
- Rounding, units and currency: as the criteria say; where they are silent, a rounding difference or a missing unit costs nothing
- Answers in another order, in another language, or spread over several pages: graded wherever they are
- Partial credit where the criteria are silent: only the values the criteria give
- Anything the criteria ask for that the question does not: grade what the question asks (guide, step 3)

## Groups named with letters

The tools label groups `S101 G1` (seminar S plus digits, group G plus a number). If the course names
its groups another way (101A, 101B…), `tools/hoja_grupos.py` rewrites the labels in the worksheet and
the class list at step 8. Its default rule is A = G1, B = G2… within each seminar; another numbering
needs a `--mapa` file.

- Group labels in this course (already like `S101 G1`; or letters, like 101A; or another form):
- Mapping: the default rule, A = G1, B = G2…, shown by `hoja_grupos.py` and confirmed at step 8

## Esta tarea

What belongs to this assignment only. A task created from an earlier one gets this section blank.

- Individual or group assignment (individual; or groups, as Moodle's setting "Los estudiantes envían en grupos (Students submit in groups)" says):
- Deadline (date and time, as the assignment in Moodle sets it):
- Grace after the deadline that still counts as on time (none, or how long):
- Submissions by e-mail accepted for this assignment (yes or no):
- Mailbox for e-mailed submissions, and who collects them (or "not accepted"):
- Compare with another task folder of this same assignment (`similitud.py --con`; yes, naming it, or no): no
- Anything else decided for this assignment only: nothing so far
