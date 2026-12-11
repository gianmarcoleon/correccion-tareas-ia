"""Build the invented example assignment: statement, solution, the groups' submissions, the class
list, the grading worksheet and the Moodle group ids.

    python ejemplo/generar.py          (needs PyMuPDF: pip install pymupdf)

Everything it writes is invented: the course, the students, their e-mail addresses (@example.org),
their ID numbers and the Moodle ids. No real person or institution appears. Run it again after
changing the texts below; it overwrites only the files it makes, all inside ejemplo/.
"""
import csv
import os
import shutil

import fitz  # PyMuPDF

HERE = os.path.dirname(os.path.abspath(__file__))
A4 = fitz.paper_rect("a4")
MARGIN = 56
CSS = """
* { font-family: sans-serif; font-size: 11pt; line-height: 1.35; }
h1 { font-size: 16pt; margin-bottom: 6pt; }
h2 { font-size: 13pt; margin-top: 10pt; margin-bottom: 4pt; }
p { margin-top: 3pt; margin-bottom: 3pt; }
.small { font-size: 9pt; color: #555555; }
"""

# ---------------------------------------------------------------- the invented class
# (group label, Moodle group id, [(first name, surname(s), ID number)])
# The ids are deliberately not consecutive: in Moodle they never are, and they must never be guessed.
GROUPS = [
    ("S101 G1", "104512", [("Lucía", "Inventada Ruiz", "ej1001"), ("Marcos", "Ficticio Soler", "ej1002"),
                           ("Nora", "Ejemplar Vidal", "ej1003")]),
    ("S101 G2", "104498", [("Pablo", "Supuesto Lago", "ej1004"), ("Irene", "Imaginaria Paz", "ej1005"),
                           ("Hugo", "Probeta Mir", "ej1006")]),
    ("S102 G1", "104533", [("Elena", "Simulada Roca", "ej1007"), ("Tomás", "Hipotético Gil", "ej1008"),
                           ("Clara", "Ensayo Bosch", "ej1009")]),
    ("S102 G2", "104541", [("Diego", "Maqueta Font", "ej1010"), ("Sara", "Borrador Rey", "ej1011"),
                           ("Iván", "Boceto Cruz", "ej1012")]),
    ("S102 G3", "104507", [("Laura", "Patrón Mora", "ej1013"), ("Óscar", "Plantilla Vega", "ej1014")]),
]


def email(first, last):
    import unicodedata
    plain = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()
    return "%s.%s@example.org" % (plain(first), plain(last.split()[0]))


def members(label):
    return next(m for g, _, m in GROUPS if g == label)


def names_line(label):
    return ", ".join("%s %s" % (f, l) for f, l, _ in members(label))


# ---------------------------------------------------------------- PDF helpers
def page_html(doc, html, top=MARGIN):
    page = doc.new_page(width=A4.width, height=A4.height)
    rect = fitz.Rect(MARGIN, top, A4.width - MARGIN, A4.height - MARGIN)
    spare, scale = page.insert_htmlbox(rect, html, css=CSS, scale_low=0.6)
    if spare < 0:
        raise SystemExit("text does not fit on one page: " + html[:60])
    return page, rect.y1 - spare


def graph_pixmap(labelled=True, dpi=150):
    """A supply-and-demand graph with the tax, drawn on a scratch page and rendered as a picture
    (as a student would paste a photo or a screenshot)."""
    tmp = fitz.open()
    w, h = 360, 260
    p = tmp.new_page(width=w, height=h)
    ox, oy = 40, h - 30                       # origin
    sx, sy = 4.6, 3.6                         # points per unit of Q and of P
    X = lambda q: ox + q * sx
    Y = lambda pr: oy - pr * sy
    p.draw_line((ox, oy), (w - 10, oy), width=1.2)
    p.draw_line((ox, oy), (ox, 10), width=1.2)
    p.draw_line((X(0), Y(60)), (X(66), Y(27)), color=(0.1, 0.2, 0.7), width=1.6)       # demand
    p.draw_line((X(0), Y(10)), (X(66), Y(32)), color=(0.7, 0.1, 0.1), width=1.6)       # supply
    p.draw_line((X(0), Y(15)), (X(60), Y(35)), color=(0.7, 0.1, 0.1), width=1.0, dashes="[4 3] 0")
    if labelled:
        tri = p.new_shape()
        tri.draw_polyline([(X(54), Y(33)), (X(60), Y(30)), (X(54), Y(28)), (X(54), Y(33))])
        tri.finish(fill=(1, 0.85, 0.3), color=(0.4, 0.3, 0), width=0.8)
        tri.commit()
        for txt, q, pr in (("D", 64, 26), ("O", 63, 34), ("O+t", 55, 37), ("PIE = 15", 58, 23)):
            p.insert_text((X(q), Y(pr)), txt, fontsize=9)
        p.insert_text((ox - 18, Y(33) + 3), "33", fontsize=8)
        p.insert_text((ox - 18, Y(28) + 3), "28", fontsize=8)
        p.insert_text((X(54) - 6, oy + 12), "54", fontsize=8)
        p.insert_text((X(60) - 2, oy + 12), "60", fontsize=8)
        p.insert_text((w - 22, oy - 4), "Q", fontsize=9)
        p.insert_text((ox + 4, 18), "P", fontsize=9)
    pix = p.get_pixmap(dpi=dpi)
    tmp.close()
    return pix


def scanned_page(doc, html, dpi=110):
    """A page that is only a picture of typed text, as a scan or a photo of a printed cover."""
    tmp = fitz.open()
    page_html(tmp, html, top=MARGIN + 30)
    pix = tmp[0].get_pixmap(dpi=dpi, colorspace=fitz.csGRAY)
    tmp.close()
    page = doc.new_page(width=A4.width, height=A4.height)
    page.insert_image(page.rect, pixmap=pix)
    return page


def save(doc, path, title):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    doc.set_metadata({"title": title, "author": "", "creator": "", "producer": ""})
    doc.save(path, garbage=3, deflate=True)
    doc.close()


# ---------------------------------------------------------------- statement and solution
HEAD = ("<p class='small'>Curso de ejemplo inventado · Microeconomía · Tarea de ejemplo · "
        "todo el material es ficticio</p>")

ENUNCIADO = HEAD + """
<h1>Tarea de ejemplo: un impuesto sobre un mercado competitivo</h1>
<p>Entrega en grupo, en un único PDF. Indiquen en la portada el seminario y el grupo (por ejemplo,
S101 G1) y los nombres de sus integrantes. Justifiquen cada resultado.</p>
<h2>Ejercicio 1 (4 puntos)</h2>
<p>En el mercado de un bien la demanda es Qd = 120 - 2P y la oferta es Qs = 3P - 30, donde P es el
precio en euros y Q la cantidad.</p>
<p>a) (1,5 puntos) Calculen el precio y la cantidad de equilibrio.</p>
<p>b) (1 punto) Calculen la elasticidad precio de la demanda en el equilibrio e interpreten el resultado.</p>
<p>c) (1,5 puntos) Calculen el excedente del consumidor y el excedente del productor en el equilibrio.</p>
<h2>Ejercicio 2 (5 puntos)</h2>
<p>El gobierno introduce un impuesto de 5 euros por unidad vendida, que pagan los productores.</p>
<p>a) (2 puntos) Calculen el nuevo equilibrio: el precio que pagan los consumidores, el precio que
reciben los productores y la cantidad intercambiada.</p>
<p>b) (1,5 puntos) ¿Qué parte del impuesto soportan los consumidores y qué parte los productores?
¿Cuánto recauda el gobierno?</p>
<p>c) (1,5 puntos) Calculen la pérdida irrecuperable de eficiencia y represéntenla en un gráfico de
oferta y demanda.</p>
<p>El punto restante (1 punto) corresponde a la completitud: haber respondido todos los apartados.</p>
"""

SOLUCION_1 = HEAD + """
<h1>Solución de la tarea de ejemplo</h1>
<h2>Ejercicio 1</h2>
<p>a) En equilibrio la cantidad demandada es igual a la ofrecida: 120 - 2P = 3P - 30, de modo que
5P = 150. El precio de equilibrio es P* = 30 euros y la cantidad de equilibrio es Q* = 120 - 2·30 = 60 unidades.</p>
<p>b) La elasticidad precio de la demanda es e = (dQ/dP)·(P/Q) = -2·(30/60) = -1. En valor absoluto
es igual a uno: en el equilibrio la demanda tiene elasticidad unitaria, y una subida del precio del
1 % reduce la cantidad demandada un 1 %.</p>
<p>c) La demanda corta el eje de precios en P = 60 y la oferta en P = 10. El excedente del consumidor es
el área del triángulo entre la demanda y el precio: EC = ½·(60 - 30)·60 = 900 euros. El excedente del
productor es el área entre el precio y la oferta: EP = ½·(30 - 10)·60 = 600 euros.</p>
<h2>Ejercicio 2</h2>
<p>a) Con el impuesto, el precio que reciben los productores es el que pagan los consumidores menos el
impuesto: Pp = Pc - 5. El nuevo equilibrio cumple 120 - 2Pc = 3(Pc - 5) - 30, de donde 5Pc = 165.
Los consumidores pagan Pc = 33 euros, los productores reciben Pp = 28 euros y se intercambian
Q = 120 - 2·33 = 54 unidades.</p>
<p>b) Los consumidores pagan 33 - 30 = 3 euros más por unidad, el 60 % del impuesto; los productores
reciben 30 - 28 = 2 euros menos, el 40 %. Soporta más carga el lado del mercado menos elástico, aquí la
demanda. La recaudación es 5·54 = 270 euros.</p>
<p>c) La pérdida irrecuperable de eficiencia es el triángulo entre la demanda y la oferta, desde la
cantidad con impuesto hasta la de equilibrio: PIE = ½·5·(60 - 54) = 15 euros. El gráfico, en la página
siguiente, la muestra sombreada.</p>
"""

CRITERIOS = """# Criterios de corrección (tarea de ejemplo, inventada)

Nota sobre 10: completitud 1 punto, ejercicio 1 4 puntos, ejercicio 2 5 puntos. Se valora el
razonamiento: un resultado correcto sin ningún desarrollo vale la mitad del apartado.

## Completitud (1 punto)

- 0,5 por ejercicio si se responden todos sus apartados; 0,25 si falta uno; 0 si falta el ejercicio.

## Ejercicio 1 (4 puntos)

- **1a (1,5).** P* = 30 y Q* = 60. Planteamiento correcto con un error de cálculo: 0,75.
- **1b (1).** e = -1 en el equilibrio (también vale |e| = 1) e interpretación: demanda de elasticidad
  unitaria. Cálculo correcto sin interpretación, o interpretación correcta con un error de cálculo: 0,5.
- **1c (1,5).** EC = 900 y EP = 600. Solo uno de los dos correcto: 0,75.

## Ejercicio 2 (5 puntos)

- **2a (2).** Pc = 33, Pp = 28 y Q = 54. La cantidad correcta sin distinguir el precio que pagan los
  consumidores del que reciben los productores: 1.
- **2b (1,5).** Consumidores 3 por unidad (60 %), productores 2 (40 %); recaudación 270. Solo la
  recaudación, o solo el reparto: 0,75.
- **2c (1,5).** PIE = 15 y un gráfico con la demanda, la oferta antes y después del impuesto y el
  triángulo de la pérdida señalado. El valor correcto con un gráfico sin el triángulo o sin rótulos, o un
  gráfico correcto sin el valor: 0,75.

## Otras indicaciones

- Si un error de un apartado se arrastra a los siguientes y el procedimiento posterior es correcto, se
  penaliza solo en el apartado donde se cometió.
"""

PREGUNTAS_CORE = """# Ejercicios de libro citados por el enunciado

Ninguno (none). El enunciado de esta tarea de ejemplo no cita ejercicios de ningún libro: todas las
preguntas están escritas enteras en `enunciado.pdf`.
"""


def make_statement_and_solution():
    d = fitz.open()
    page_html(d, ENUNCIADO)
    save(d, os.path.join(HERE, "enunciado.pdf"), "Tarea de ejemplo - enunciado")
    d = fitz.open()
    page_html(d, SOLUCION_1)
    page, y = page_html(d, HEAD + "<h2>Ejercicio 2c: gráfico</h2><p>Mercado con el impuesto de 5 euros por "
                        "unidad. D: demanda; O: oferta; O+t: oferta con el impuesto. El triángulo sombreado "
                        "es la pérdida irrecuperable de eficiencia (15 euros).</p>")
    pix = graph_pixmap(labelled=True)
    page.insert_image(fitz.Rect(MARGIN, y + 10, MARGIN + 360 * 1.2, y + 10 + 260 * 1.2), pixmap=pix)
    save(d, os.path.join(HERE, "solucion.pdf"), "Tarea de ejemplo - solucion")
    for name, text in (("criterios.md", CRITERIOS), ("preguntas_core.md", PREGUNTAS_CORE)):
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as fh:
            fh.write(text)


# ---------------------------------------------------------------- the four submissions
def cover(label, extra=""):
    return ("<h1>Tarea de ejemplo: impuesto sobre un mercado competitivo</h1>"
            "<p><b>Seminario y grupo:</b> %s</p>"
            "<p><b>Integrantes:</b> %s</p>"
            "<p><b>NIA:</b> %s</p>%s"
            % (label, names_line(label), ", ".join(i for _, _, i in members(label)), extra))


# S101 G1: a good submission, everything right, with its own wording and a pasted graph.
GOOD_1 = """
<h2>Ejercicio 1</h2>
<p>a) Igualamos la cantidad demandada y la ofrecida: 120 - 2P = 3P - 30. Pasando términos, 150 = 5P,
así que el precio de equilibrio es P = 30 euros. Sustituyendo en la demanda, Q = 120 - 60 = 60 unidades
(en la oferta sale lo mismo: 3·30 - 30 = 60).</p>
<p>b) Con la fórmula puntual, e = (dQ/dP)·(P/Q) = (-2)·(30/60) = -1. Como el valor absoluto es 1, la
demanda tiene elasticidad unitaria en ese punto: el gasto de los consumidores no cambia ante pequeñas
variaciones del precio.</p>
<p>c) Nuestro grupo dibujó los dos triángulos para no confundirnos de base y altura. La demanda llega
al eje vertical en P = 60 y la oferta en P = 10. El excedente del consumidor es EC = ½·(60 - 30)·60 = 900
euros, y el del productor, EP = ½·(30 - 10)·60 = 600 euros.</p>
"""
GOOD_2 = """
<h2>Ejercicio 2</h2>
<p>a) El productor se queda con el precio menos el impuesto, Pp = Pc - 5. Sustituimos en la oferta:
Qs = 3(Pc - 5) - 30 = 3Pc - 45. Igualando a la demanda, 120 - 2Pc = 3Pc - 45, luego Pc = 33 euros.
El productor recibe Pp = 28 euros y la cantidad baja a Q = 54 unidades.</p>
<p>b) El consumidor paga 3 euros más que antes (de 30 a 33) y el productor recibe 2 euros menos (de 30 a
28): los consumidores soportan el 60 % del impuesto y los productores el 40 %. La recaudación es
5 · 54 = 270 euros. Esto ocurre porque la carga del impuesto no depende de quién lo paga legalmente, sino de las pendientes de las curvas: como en este mercado la demanda reacciona menos al precio que la oferta, los consumidores acaban soportando la mayor parte del impuesto aunque lo ingresen los productores.</p>
<p>c) La pérdida irrecuperable de eficiencia es el triángulo de base 60 - 54 = 6 unidades y altura 5
euros: PIE = ½·6·5 = 15 euros. La mostramos en el gráfico de abajo.</p>
"""

# S101 G2: a scanned cover (the names are only in a picture) and several mistakes.
ERR_1 = """
<h2>Ejercicio 1</h2>
<p>a) En el equilibrio 120 - 2P = 3P - 30, entonces 5P = 150 y P = 30. La cantidad es Q = 60.</p>
<p>b) e = -2 · 30/60 = -1.</p>
<p>c) Excedente del consumidor: ½ · (60 - 30) · 60 = 900. Excedente del productor: ½ · 30 · 60 = 900,
porque la oferta empieza en el origen.</p>
"""
ERR_2 = """
<h2>Ejercicio 2</h2>
<p>a) Con el impuesto la oferta pasa a ser Qs = 3(P - 5) - 30. Igualando, 120 - 2P = 3P - 45, P = 33 y
Q = 54. El nuevo precio de equilibrio del mercado es 33.</p>
<p>b) Como el impuesto lo pagan los productores, lo soportan ellos entero: 5 euros por unidad. El
gobierno recauda 5 · 54 = 270.</p>
<p>c) PIE = ½ · 5 · 6 = 15. Gráfico:</p>
"""

# S102 G1: incomplete (2c missing), with a passage pasted from a chatbot and parts in the solution's own words.
INC_1 = """
<h2>Ejercicio 1</h2>
<p>a) En equilibrio la cantidad demandada es igual a la ofrecida: 120 - 2P = 3P - 30, de modo que
5P = 150. El precio de equilibrio es P* = 30 euros y la cantidad de equilibrio es Q* = 120 - 2·30 = 60 unidades.</p>
<p>b) ¡Claro! Aquí tienes la solución paso a paso. **Respuesta:** la elasticidad es
$\\varepsilon = \\frac{dQ}{dP}\\cdot\\frac{P}{Q} = -1$, por lo que la demanda tiene elasticidad unitaria.
Es importante destacar que este resultado depende del punto de la curva.</p>
<p>c) La demanda corta el eje de precios en P = 60 y la oferta en P = 10. El excedente del consumidor es
el área del triángulo entre la demanda y el precio: EC = ½·(60 - 30)·60 = 900 euros. El excedente del
productor es el área entre el precio y la oferta: EP = ½·(30 - 10)·60 = 600 euros.</p>
<h2>Ejercicio 2</h2>
<p>a) Con el impuesto, el precio que reciben los productores es el que pagan los consumidores menos el
impuesto: Pp = Pc - 5. El nuevo equilibrio cumple 120 - 2Pc = 3(Pc - 5) - 30, de donde 5Pc = 165.
Los consumidores pagan Pc = 33 euros, los productores reciben Pp = 28 euros y se intercambian
Q = 120 - 2·33 = 54 unidades.</p>
<p>b) Los consumidores pagan 3 euros más (el 60 %) y los productores reciben 2 euros menos (el 40 %).
Se recaudan 270 euros.</p>
"""

# S102 G2: sent by e-mail; one mistake, and two passages that also appear in S101 G1's copy.
MAIL_1 = """
<h2>Ejercicio 1</h2>
<p>a) De 120 - 2P = 3P - 30 sale P = 30 y, con la demanda, Q = 60.</p>
<p>b) e = (-2)(30/60) = -1: la demanda es de elasticidad unitaria en el equilibrio, así que un 1 % más
de precio reduce la cantidad un 1 %.</p>
<p>c) Nuestro grupo dibujó los dos triángulos para no confundirnos de base y altura. La demanda llega
al eje vertical en P = 60 y la oferta en P = 10. El excedente del consumidor es 900 euros y el del
productor es ½·30·60 = 900 euros.</p>
<h2>Ejercicio 2</h2>
<p>a) Pc = 33 euros (consumidores), Pp = 28 euros (productores), Q = 54.</p>
<p>b) Consumidores: 3 euros por unidad (60 %); productores: 2 euros (40 %). Recaudación: 270 euros. Esto ocurre porque la carga del impuesto no depende de quién lo paga legalmente, sino de las pendientes de las curvas: como en este mercado la demanda reacciona menos al precio que la oferta, los consumidores acaban soportando la mayor parte del impuesto aunque lo ingresen los productores.</p>
<p>c) PIE = ½·5·(60 - 54) = 15 euros, el triángulo sombreado del gráfico:</p>
"""


def with_graph(doc, html, labelled):
    page, y = page_html(doc, html)
    pix = graph_pixmap(labelled=labelled)
    page.insert_image(fitz.Rect(MARGIN, y + 8, MARGIN + 360 * 1.15, y + 8 + 260 * 1.15), pixmap=pix)


def make_submissions():
    out = os.path.join(HERE, "descarga_moodle")
    shutil.rmtree(out, ignore_errors=True)
    folder = lambda g: os.path.join(out, "%s_%s_assignsubmission_file" % (g, dict((x, i) for x, i, _ in GROUPS)[g]))

    d = fitz.open()                                            # S101 G1: good
    page_html(d, cover("S101 G1"))
    page_html(d, GOOD_1)
    with_graph(d, GOOD_2, labelled=True)
    save(d, os.path.join(folder("S101 G1"), "Tarea ejemplo.pdf"), "Tarea ejemplo")

    d = fitz.open()                                            # S101 G2: errors, scanned cover
    scanned_page(d, cover("S101 G2", "<p>Fecha de entrega: 3 de noviembre</p>"))
    page_html(d, ERR_1)
    with_graph(d, ERR_2, labelled=False)
    save(d, os.path.join(folder("S101 G2"), "Tarea ejemplo.pdf"), "Tarea ejemplo")

    d = fitz.open()                                            # S102 G1: incomplete, suspicious passage
    page_html(d, cover("S102 G1"))
    page_html(d, INC_1)
    save(d, os.path.join(folder("S102 G1"), "entrega_final_v2.pdf"), "entrega")

    mail = os.path.join(HERE, "por_correo")                    # S102 G2: by e-mail, no Moodle folder
    shutil.rmtree(mail, ignore_errors=True)
    d = fitz.open()
    page_html(d, cover("S102 G2"))
    with_graph(d, MAIL_1, labelled=True)
    save(d, os.path.join(mail, "S102G2 Tarea ejemplo.pdf"), "Tarea ejemplo")
    # S102 G3 sends nothing: it appears in the roster and the worksheet only.


# ---------------------------------------------------------------- Moodle exports
def make_moodle_files():
    est = os.path.join(HERE, "estudiantes")
    os.makedirs(est, exist_ok=True)
    # Participants (Participantes), downloaded as CSV with Moodle in Spanish.
    with open(os.path.join(est, "roster.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Nombre", "Apellido(s)", "Número de ID", "Dirección de correo", "Roles", "Grupos",
                    "Último acceso al curso"])
        for g, _, ms in GROUPS:
            for first, last, sid in ms:
                w.writerow([first, last, sid, email(first, last), "Estudiante", g, "hace 2 días"])
    # Offline grading worksheet (Descargar hoja de calificaciones), maximum grade 10.
    status = {"S101 G1": "Enviado para calificar", "S101 G2": "Enviado para calificar",
              "S102 G1": "Enviado para calificar", "S102 G2": "No entregado", "S102 G3": "No entregado"}
    sent = {"S101 G1": "martes, 3 de noviembre de 2026, 18:42", "S101 G2": "martes, 3 de noviembre de 2026, 21:07",
            "S102 G1": "martes, 3 de noviembre de 2026, 23:55"}
    with open(os.path.join(est, "hoja_calificaciones.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, quoting=csv.QUOTE_ALL)
        w.writerow(["Identificador", "Nombre completo", "Dirección de correo", "Estado", "Grupo", "Calificación",
                    "Calificación máxima", "La calificación puede ser cambiada", "Última modificación (entrega)",
                    "Última modificación (calificación)", "Comentarios de retroalimentación"])
        n = 5200100
        for g, _, ms in GROUPS:
            for first, last, sid in ms:
                n += 7
                w.writerow(["Participante %d" % n, "%s %s" % (first, last), email(first, last), status[g], g, "",
                            "10,00", "Sí", sent.get(g, "-"), "-", ""])
    # Group ids, as the browser console prints them from Participantes > Grupos (id,name).
    with open(os.path.join(HERE, "grupos_moodle.txt"), "w", encoding="utf-8") as fh:
        for g, gid, _ in sorted(GROUPS, key=lambda x: x[1]):
            fh.write("%s,%s\n" % (gid, g))


if __name__ == "__main__":
    make_statement_and_solution()
    make_submissions()
    make_moodle_files()
    print("written in %s: enunciado.pdf, solucion.pdf, criterios.md, preguntas_core.md, descarga_moodle/ "
          "(3 groups), por_correo/ (1 group), estudiantes/roster.csv, estudiantes/hoja_calificaciones.csv, "
          "grupos_moodle.txt" % HERE)
