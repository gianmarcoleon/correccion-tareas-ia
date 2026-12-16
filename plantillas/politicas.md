# Policies for this assignment

This file holds the decisions for one assignment. `tools/nueva_tarea.py` copies it into the task
folder (`tareas/<name>/politicas.md`), and the start-up (`/corregir`) fills it in: the session
writes each answer after the colon of its item as you give it. You can also edit it yourself in any
text editor. The session applies these policies; it never decides any of them.

How the start-up uses this file:

- Most items already hold the recommended answer. The start-up asks four questions in one screen
  (the comments' language, anonymizing, alone or with assistants, how the comments address the
  students), then shows every other answer in one summary and asks whether to use them. You change
  only the ones you want.
- The first item, "Values confirmed by the instructor (date)", stays blank until you answer that
  summary; the session then writes the date. Until then `tools/arranque.py` reports the settings
  as not confirmed.
- An item whose label says "(asked at step N)" is left blank on purpose: the session asks it at
  that step, when you have what it needs in front of you (the deadline at step 8, say).
- Any other item that ends with a colon and nothing after it counts as blank: `arranque.py`
  reports how many are left, and the start-up asks them. Write "undecided" for an item that is
  not settled yet, and the session asks again at step 4.

Most of these decisions carry over from one assignment to the next. Everything outside the last
section, "## Esta tarea", is kept when a new task is created from an earlier one
(`tools/nueva_tarea.py "<name>" --desde "<earlier task>"`, which the start-up offers from the
second task on), except the date of the confirmation, which comes blank. "## Esta tarea" holds what
belongs to this assignment only, and it starts blank in every new task. Keep that heading exactly
as written.

Write the date next to anything decided or changed after the start-up, so that whoever picks the
grading up later knows where it came from.

## Set-up

- Values confirmed by the instructor (date):
- Language of the comments students read (castellano, català or English; in the rubric es, ca or en):
- How the comments address the students (castellano: ustedes, vosotros, tu or usted; català: vosaltres, vostès, tu or vostè; English: none):
- Anonymize the copies (yes, route A; or no, the direct route B; guide, "Before step 1"):
- Who grades (only me; or me with teaching assistants):
- Teaching assistants and the seminars each one reviews (none; or one per assistant, as in correccion/tas.csv):
- How doubts are answered (on screen, one question at a time; or in a CSV table, in Excel or a spreadsheet): on screen
- Grade scale (out of 10; or another maximum, the one the assignment has in Moodle): out of 10

## Comments students read

The session drafts the rubric's comments from these answers (guide, step 3) and the pilot fine-tunes
them (step 4). The answers below are the recommended ones: the start-up shows them in its summary,
and at step 3 the session shows them again beside the drafted rubric, where you confirm or change
them. The rubric stores the language in `comentarios.idioma`, the address form in
`comentarios.tratamiento` and the words to avoid in `comentarios.prohibido`; `finish_grading.py`
warns when a comment breaks them.

- Tone (neutral and brief; explanatory, saying why the answer is wrong; encouraging): neutral and explanatory, saying why the answer is wrong
- Length of a comment on one check (one sentence; up to three): one or two sentences
- What a comment on a correct answer says (nothing; "Correcto."; a short confirmation): "Correcto." ("Correcte." in català, "Correct." in English)
- Whether a comment may give the right answer, or only say what is wrong: yes, with the right value
- Words or phrases never to use in comments: references to other groups or to past years
- The general comment at the end: two or three sentences

Never in a comment, whatever is decided above: a student's name, anything about copying or AI beyond
the standard message, other groups' work, last year's solution.

## Late work

The tools apply one penalty: the groups listed in `correccion/tardias.csv` (guide, step 8) get half
their grade in the worksheet. Moodle's own status column marks a submission late from the first
minute, so a grace period, if there is one, is applied when `tardias.csv` is written. The deadline
and the grace period are in "## Esta tarea", asked at step 8.

- Penalty for late work (half the grade, or none; anything else needs a change to the tools): half the grade
- Who decides that a late copy is excused (me; or each teaching assistant for their seminars): me

## Submissions by e-mail

They must be handled even when none are accepted, in case some arrive (step 1, `--from`). Whether
this assignment accepts them is in "## Esta tarea", asked at step 1.

- How the group is identified: the group label in the file name ("S101G6 Tarea.pdf")

## Students without a group, or in two groups

- What to do (ask me each time; graded on their own; added to a group; not graded): ask me each time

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
- With "the whole submission", `revision_ta.py aplicar-copias` writes one row for every block of the
  rubric: every block scores 0.
- A confirmed `AVISO_IA` adds a note on page 1 and costs no points.
- With "half the grade", the group goes in `correccion/mitad.csv` (columns `grupo`, `mensaje`) and
  keeps half of its grade.
- `revision_ta.py copias` reads what each kind costs from the three items below, and stops if the
  item of a kind it has to show is blank or says something else. Write one of: that exercise, the
  whole submission, half the grade, a note only (Spanish and Catalan work too).
- `revision_ta.py` takes the standard AI message from the first text in double quotes on the line
  of this file that mentions the message students read. Write that message only there, once, and
  write no other text in double quotes on that line. The session drafts it at step 7, in the
  comments' language, when it first proposes a `COPIA_IA` or an `AVISO_IA`, and you confirm it.

Decide:

- Partial copying in one exercise (`COPIA`), what it costs (that exercise; the whole submission; half the grade): that exercise
- Obvious copy-paste from AI (`COPIA_IA`), what it costs (that exercise; the whole submission; a note only): that exercise
- AI suspicion that is not an obvious copy-paste (`AVISO_IA`), what it costs (a note only, or more): a note only
- The message students read when a copy is flagged for AI (one sentence, in double quotes, in the comments' language) (asked at step 7):
- Who decides on a copy (me; or each teaching assistant for their seminars; or both): me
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
is a ruling in `correccion/decisiones.md` (guide, step 4). As with the comments, the answers below are
the recommended ones, and the session shows them again at step 3, beside the drafted rubric.

- Errors carried forward (a wrong result used correctly in a later part: penalized once, or in every part): penalized once, where it is made
- A correct result without the working or the justification the question asks for (full marks; half the check's points; none): half the check's points
- Graphs (axes and labels required or not; a graph described in words instead of drawn) (asked at step 3):
- Illegible or cut-off answers (flagged for me to decide; or 0): flagged for me to decide
- Rounding, units and currency: as the criteria say; where they are silent, a rounding difference or a missing unit costs nothing
- Answers in another order, in another language, or spread over several pages: graded wherever they are
- Partial credit where the criteria are silent: only the values the criteria give
- Anything the criteria ask for that the question does not: grade what the question asks (guide, step 3)

## Group names

The tools label groups `S101 G1` (seminar S plus digits, group G plus a number). If the course names
its groups another way (101A, or any other name), `tools/hoja_grupos.py` rewrites the labels: in
the class list at step 0, as soon as it is in the task folder (`arranque.py` says when it is
needed), and in the worksheet at step 8. Its default rules: A = G1, B = G2… within each seminar; a
name with a number keeps it as the group's number; the other names are numbered in alphabetical order. A
team's seminar is its members' seminar group in the class list. Names other than 101A need the
assignment's grading worksheet at step 0 too, to tell the teams from the seminars. Another
numbering needs a `--mapa` file.

- Group labels in this course (already like `S101 G1`; or letters, like 101A; or another form): already like S101 G1
- Mapping: the default rules, shown by `hoja_grupos.py` and confirmed at step 0

## Esta tarea

What belongs to this assignment only. A task created from an earlier one gets this section blank. The
session asks each item at the step its label names: individual or group and e-mail at step 1, when
the submissions come in (individual or group is read from Moodle's download when it can be, and asked
only when it cannot), and the deadline and grace at step 8, when the late groups are decided.

- Individual or group assignment (individual; or groups, as Moodle's setting "Los estudiantes envían en grupos (Students submit in groups)" says) (asked at step 1):
- Deadline (date and time, as the assignment in Moodle sets it) (asked at step 8):
- Grace after the deadline that still counts as on time (none, or how long) (asked at step 8):
- Submissions by e-mail accepted for this assignment (yes or no) (asked at step 1):
- Mailbox for e-mailed submissions, and who collects them (or "not accepted") (asked at step 1):
- Compare with another task folder of this same assignment (`similitud.py --con`; yes, naming it, or no): no
- Anything else decided for this assignment only: nothing so far
