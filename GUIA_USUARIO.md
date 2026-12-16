# Guía del usuario

*English version: [USER_GUIDE.md](USER_GUIDE.md).*

Esta guía es para el profesor que va a corregir las tareas de su asignatura con este paquete y no ha
usado antes herramientas de IA. Lo normal es corregir solo; si tiene asistentes, la sección 7.6 cuenta
qué cambia. La guía explica qué instalar, dónde guardar el espacio de trabajo, qué archivos bajar de
Moodle y dónde ponerlos, cómo empezar, qué le pregunta el sistema en cada paso, cómo devolver las
notas y los comentarios por Moodle y qué borrar al terminar.

La guía técnica completa es `GRADING_GUIDE.md` (en inglés). No hace falta leerla: la sigue la IA. Allí
se llama «TA» a quien corrige, que normalmente es usted. Esta guía cuenta lo que usted ve y lo que usted
decide.

## 1. Qué hace y qué no hace

El paquete es una carpeta con instrucciones y programas, el espacio de trabajo. Se descarga una vez y
sirve para todas las tareas del curso. Usted abre en ella un asistente de IA, Claude Code, y escribe
`/corregir`. El asistente le pregunta en pantalla qué tarea quiere corregir, le crea una carpeta para
ella y le dice qué archivos poner dentro: el enunciado, la solución, los criterios, la lista de clase y
las entregas. Después:

- da a cada entrega un código (G01, G02…) y averigua su grupo;
- si usted lo pide, tapa los nombres de los estudiantes en las copias que va a leer la IA;
- redacta una rúbrica a partir de sus criterios, que usted revisa y aprueba;
- corrige primero un piloto de 8 a 10 copias, y solo cuando usted lo aprueba corrige el resto;
- le pregunta cada duda que no sabe resolver, con la página delante, en pantalla o en una tabla, como
  usted prefiera;
- le da una lista de copias para revisar a mano, por si un corrector se equivocó sin dudar;
- prepara la hoja de calificaciones y los PDF comentados para subirlos a Moodle.

Lo que no hace: no sube nada a Moodle, no manda correos, no decide las políticas (retrasos, copias, uso
de IA) y no pone ninguna nota definitiva. Todas las notas son un borrador hasta que usted las revisa.
Nada sobre copia o uso de IA llega a un estudiante sin que usted lo confirme.

Solo se ha probado con Claude Code. Antes de usarlo con entregas reales, pruébelo con la tarea de
ejemplo (sección 10).

## 2. Lo que hay que instalar (una sola vez)

1. **Claude Code.** Es la herramienta de Anthropic que lee la carpeta y ejecuta los programas. Lo más
   sencillo es la aplicación de escritorio de Claude (claude.ai/download), pestaña **Code**. Necesita
   una cuenta de Claude con acceso a Claude Code (un plan de pago, o una cuenta de la API).

   Este proceso consume muchos tokens. Con una cuenta Claude Pro probablemente no tendrá suficientes; se
   recomienda una cuenta Max o una cuenta institucional de su universidad (Team, Enterprise o
   Education). Las cuentas institucionales, además, se rigen por otras condiciones sobre los datos: las
   que su universidad acordó con Anthropic (sección 12).

   Con una cuenta personal (Pro o Max), desactive en la configuración de privacidad de su cuenta el uso
   de sus conversaciones para entrenar modelos. La primera vez que use el espacio de trabajo, la sesión
   le pregunta qué cuenta tiene (sección 6.1).
2. **Python 3 y PyMuPDF.** Python ejecuta los programas de la carpeta `tools/`; PyMuPDF les permite leer
   y escribir PDF. Lo más seguro es instalarlos en un entorno propio (un "entorno virtual"), que no
   depende de cómo esté configurado el ordenador. En un Mac, abra la aplicación Terminal y escriba estas
   dos líneas, una cada vez:

   ```bash
   python3 -m venv ~/correccion-venv
   ```

   ```bash
   ~/correccion-venv/bin/python -m pip install pymupdf
   ```

   Si el Mac pide instalar las herramientas de desarrollo, acepte y repita. En Windows, instale Python
   desde python.org (marque "Add Python to PATH") y escriba en la ventana de comandos
   `python -m venv %USERPROFILE%\correccion-venv` y después
   `%USERPROFILE%\correccion-venv\Scripts\python -m pip install pymupdf`.

   Si lo instala con esas rutas, la IA lo encuentra sola (sección 6.3). La protección de privacidad de
   Claude Code (sección 12) también usa Python: necesita que la orden `python3` o `python` funcione en
   Terminal o en la ventana de comandos.
3. **Tesseract** (opcional). Solo hace falta si va a anonimizar las copias: lee el texto de las páginas
   escaneadas y de las imágenes para encontrar nombres. En un Mac con Homebrew:
   `brew install tesseract tesseract-lang`.
4. **Word o LibreOffice** (opcional). Solo si los estudiantes entregan archivos .docx, que se convierten
   a PDF.

## 3. El espacio de trabajo y las carpetas de las tareas

### 3.1. Descargarlo una vez

Descargue este paquete desde GitHub (botón **Code → Download ZIP**) y descomprímalo. La carpeta que
sale es su espacio de trabajo; puede cambiarle el nombre. Guárdela en su propio disco, fuera de las
carpetas que se sincronizan con la nube (OneDrive, Dropbox, Google Drive), salvo que su universidad haya
aprobado una unidad compartida para trabajos de estudiantes: dentro irán las entregas de todas sus
tareas.

No la descargue de nuevo para cada tarea ni haga copias de ella. Todas las tareas viven dentro, cada
una en su carpeta.

### 3.2. Cómo queda después de dos tareas

Las tareas van en la carpeta `tareas/`, una carpeta por tarea. No las crea usted: las crea la sesión
cuando empieza una tarea nueva (sección 6), y después abre esa carpeta en Finder (Mac) o en el
Explorador de archivos (Windows) para que usted ponga en ella sus archivos.

Así queda el espacio de trabajo después de dos tareas. Lo marcado «usted» lo pone usted; lo demás viene
con el paquete o lo crea la sesión. Las carpetas marcadas «privada» contienen los nombres de los
estudiantes: la IA no las abre nunca.

```
correccion-tareas-ia/            el espacio de trabajo
├── GRADING_GUIDE.md, ARRANQUE.md, README.md, AGENTS.md, CLAUDE.md, GEMINI.md…
├── curso.json                   ajustes del curso, para todas las tareas (sección 3.4)
├── plantillas/politicas.md      el formulario de ajustes que se copia en cada tarea nueva
├── .claude/                     reglas, preguntas de arranque y correctores (carpeta oculta)
├── tools/                       los programas
├── ejemplo/                     la tarea inventada (sección 10)
└── tareas/
    ├── Tarea 1/
    │   ├── enunciado.pdf        usted: el enunciado
    │   ├── solucion.pdf         usted: la solución
    │   ├── criterios.md         usted: los criterios de corrección
    │   ├── preguntas_core.md    usted: los ejercicios del libro que cita el enunciado
    │   ├── preguntas_core/      usted: capturas de esos ejercicios (si hay)
    │   ├── politicas.md         los ajustes de esta tarea; la sesión escribe sus respuestas
    │   ├── estudiantes/         privada. Usted: roster.csv y, al final, hoja_calificaciones.csv.
    │   │                        La sesión añade grupos_moodle.txt al traer las entregas
    │   ├── entregas/            privada: las entregas (las trae la sesión)
    │   ├── anonimizadas/        las copias codificadas que lee la IA
    │   ├── lectura/, lectura2/  las copias preparadas para cada pasada
    │   ├── correccion/          rúbrica, decisiones, notas, tablas de dudas
    │   └── final/               privada: los originales corregidos y los archivos para Moodle
    └── Tarea 2/
        └── …                    lo mismo
```

`anonimizadas/`, `lectura/`, `lectura2/`, `correccion/` y `final/` aparecen solos durante la
corrección.

### 3.3. Qué pone usted en la carpeta de cada tarea

Los nombres de archivos y carpetas están en castellano y no se pueden cambiar: los programas los buscan
por su nombre. Al crear la tarea, la sesión le da esta misma lista.

Al empezar:

- `enunciado.pdf` y `solucion.pdf`: la versión que recibieron los estudiantes y la solución completa,
  con esos nombres exactos.
- `criterios.md`: cuánto vale cada apartado y cómo se reparten los puntos parciales. Es un archivo de
  texto; se puede escribir en cualquier editor (TextEdit en modo texto, el Bloc de notas). Si lo tiene en
  Word, ponga `criterios.docx` en la carpeta y la IA lo convierte. Un ejemplo:

  ```
  Ejercicio 1 (4 puntos)
  a) Equilibrio (1 punto): P = 30 y Q = 60. 0,5 si plantea bien pero se equivoca en la cuenta.
  b) Elasticidad (1 punto): -1, con la fórmula. 0,5 sin interpretar el resultado.
  ...
  ```

  Cuanto más concretos sean los criterios (qué cuenta como respuesta completa, qué vale la mitad), menos
  dudas tendrá la IA.
- `preguntas_core.md`: si el enunciado dice "haga el ejercicio 4.2 del libro", copie aquí el texto
  exacto de ese ejercicio, y las capturas en la subcarpeta `preguntas_core/`. Si no cita ninguno,
  escriba "ninguno".
- `estudiantes/roster.csv`: la lista de clase, dentro de la subcarpeta `estudiantes/` (sección 4).

Las entregas no se ponen a mano. Descomprima la descarga de Moodle fuera del espacio de trabajo y la
sesión las trae a `entregas/` (sección 4).

Opcionales: `solucion_anterior.pdf`, la solución del año pasado si circula entre los estudiantes, y un
`curso.json` propio de la tarea (sección 3.4).

Al final, para devolver las notas: `estudiantes/hoja_calificaciones.csv`. La sesión se la pide cuando
hace falta.

### 3.4. Ajustes del curso (`curso.json`, opcional)

El `curso.json` del espacio de trabajo vale para todas las tareas. Sus datos son opcionales: el nombre
del curso; el patrón del número de estudiante de su universidad, que se tapa al anonimizar (por ejemplo
`"u\\d{6}"` para números como u123456); el tamaño máximo de archivo que acepta su Moodle (500 MB por
defecto); y `moodle_decimal`, la coma o el punto de las notas en la hoja de Moodle, solo si el que el
programa toma de la propia hoja no es el bueno (sección 9). Si no sabe qué poner, déjelo como viene.

La primera vez, la sesión añade dos datos, `cuenta` y `aprobacion_institucional`, con sus respuestas
sobre la cuenta de Claude (sección 6.1). Ningún programa los usa: sirven para no volver a preguntar.

Una tarea que necesite otros ajustes puede tener su propio `curso.json` en su carpeta, que sustituye
entero al del espacio de trabajo.

## 4. Qué bajar de Moodle y dónde ponerlo

Las descargas las hace usted en el navegador, nunca la IA. Antes de descargar, ponga Moodle en
**Español** (menú de usuario → Idioma): los programas leen los títulos de las columnas en castellano. Los
títulos en inglés se aceptan, pero no se han probado con un curso real. Abajo se dan los menús en
castellano, con el inglés entre paréntesis. Lo que baja el navegador llega a Descargas: muévalo a la
carpeta de la tarea con Finder o con el Explorador. Si no sabe cómo bajar algo, en la pantalla de los
archivos elija «Necesito ayuda para descargarlos de Moodle» y la sesión le guía archivo por archivo.

Al principio hacen falta dos cosas:

1. **Las entregas.** En la tarea de Moodle: **Ver todos los envíos (View all submissions)** → menú
   **Acción de calificación (Grading action)** → **Descargar todas las entregas (Download all
   submissions)**. Baja un ZIP con una carpeta por grupo. Descomprímalo **fuera** del espacio de trabajo
   (la carpeta Descargas sirve). La sesión le pedirá la ruta de esa carpeta: en el Mac, selecciónela en
   Finder y pulse Opción+Comando+C; en Windows, Mayúsculas + clic derecho → «Copiar como ruta». Pegue la
   ruta en el chat; no arrastre la carpeta a la ventana. La sesión trae las entregas a `entregas/` sin
   duplicados.

   De los nombres de las carpetas de la descarga salen también los números de grupo de Moodle, que
   hacen falta al final: la sesión los guarda en `estudiantes/grupos_moodle.txt`. Si un grupo solo
   envió archivos que los programas no pueden usar (texto en línea de Moodle, .pages, .zip…), queda
   anotado en `anonimizadas/no_importados.csv` y la sesión le dice qué grupo es: conviértalos a PDF y la
   sesión los trae otra vez.

   Las entregas que llegaron por correo van en otra carpeta, también fuera, sin ningún nombre de
   estudiante en su ruta y con el grupo en el nombre de cada archivo ("S101G6 Tarea 3.pdf").
2. **La lista de clase.** En el curso: **Participantes (Participants)**, filtre por el rol Estudiante,
   muestre todos y, al final de la tabla, **Descargar datos de la tabla como (Download table data as)** →
   **Valores separados por comas (.csv)**. Guárdelo como `roster.csv` en la subcarpeta `estudiantes/` de
   la tarea. Debe tener las columnas Nombre, Apellido(s) y Grupos, y a todos los estudiantes cuyas
   tareas corrige. Si los seminarios están en cursos de Moodle distintos, descárguela en cada uno y una
   los archivos.

Al final, para devolver las notas, hace falta una más (la IA se la recordará):

3. **La hoja de calificaciones.** En la configuración de la tarea, active **Hoja de calificaciones fuera
   de línea (Offline grading worksheet)** y, como tipo de retroalimentación, **Archivos de
   retroalimentación (Feedback files)**. Luego: **Ver todos los envíos** → **Acción de calificación** →
   **Descargar hoja de calificaciones (Download grading worksheet)**. Guárdela como
   `hoja_calificaciones.csv` en la subcarpeta `estudiantes/` de la tarea. Compruebe que la calificación
   máxima es la de su rúbrica (normalmente 10).

Y solo si falta alguno:

4. **Un número de grupo de Moodle.** Moodle identifica cada grupo con un número interno que no aparece
   en la lista de clase. Normalmente salen de la descarga de las entregas y no tiene que hacer nada. Si
   al final falta el de algún grupo (uno que entregó solo por correo, por ejemplo), la sesión se lo
   pide. Entonces, en **Participantes → Grupos (Participants → Groups)**, abra la consola del navegador
   (en Chrome: Opción+Comando+J en Mac, Ctrl+Mayús+J en Windows; la primera vez, escriba
   `allow pasting`), pegue esta línea y pulse Intro:

   ```
   [...document.querySelectorAll('#groups option')].map(o => o.value + ',' + o.text).join('\n')
   ```

   Copie el resultado en un archivo `grupos_moodle.txt` en la carpeta de la tarea. Nunca deduzca un
   número a partir de los demás: un número equivocado manda el PDF de un grupo a otro.

Dentro de las herramientas, los grupos se llaman como `S101 G1` (seminario y número de grupo). Si en su
curso se llaman de otra forma, la comprobación del arranque lo ve en la lista de clase. Las letras (101A)
pasan a G1, G2… en el orden A, B… dentro de cada seminario. Cualquier otro nombre toma el seminario del
grupo de seminario que la lista de clase muestra para sus miembros; un nombre con un número conserva ese
número, y los demás se numeran por orden alfabético. Con otros nombres, la sesión le pide además la hoja de
calificaciones de la tarea desde el principio, porque su columna Grupo dice cuál de los grupos de cada
estudiante es su equipo. La sesión le enseña cómo los convertiría, le pregunta si es correcto y convierte
la lista de clase antes de traer las entregas. Al final convierte igual la hoja de calificaciones.

## 5. Los ajustes de la tarea: `politicas.md`

Cada tarea tiene su `politicas.md`, en su carpeta. Es un formulario: cada línea termina en dos puntos y,
detrás, la respuesta. No hace falta rellenarlo a mano. La mayoría de las líneas ya traen la respuesta
recomendada. Al empezar, la sesión le hace cuatro preguntas, le enseña el resto en un resumen y usted
cambia solo lo que no le convenga (sección 6.1). La IA aplica estas reglas; nunca las decide ella.

Tres tipos de línea:

- **La primera, «Values confirmed by the instructor (date)».** Queda en blanco hasta que usted contesta
  el resumen; entonces la sesión escribe la fecha. Mientras está en blanco, la comprobación del arranque
  dice «settings not confirmed yet» (ajustes aún sin confirmar).
- **Las que dicen «(asked at step N)».** Se dejan en blanco a propósito y se preguntan en ese paso,
  cuando usted tiene delante lo que hace falta: el plazo de entrega en el paso 8, por ejemplo. La
  comprobación del arranque las cuenta aparte y no las da por pendientes.
- **Las demás.** Si una queda en blanco, la sesión la pregunta.

También puede abrirlo y editarlo usted, con cualquier editor de texto. No toque lo que va antes de los
dos puntos. Si algo no está decidido, escriba "undecided" (sin decidir) y la sesión volverá a preguntar
en el piloto. Si cambia algo después del arranque, escriba la fecha al lado.

| Sección | Qué se decide | Valor recomendado, o cuándo se pregunta |
|---|---|---|
| Set-up | El idioma de los comentarios (castellano, català o English) y el trato; anonimizar o no; quién corrige (usted solo, o con asistentes y sus seminarios); cómo se contestan las dudas; la escala de la nota | Las cuatro primeras, en la primera pantalla; las dudas, en pantalla; la nota, sobre 10 |
| Comments students read | El tono, la extensión, qué dice el comentario de una respuesta correcta, si un comentario puede dar la respuesta, qué palabras no usar | Neutro y explicativo; una o dos frases; «Correcto.»; sí, con el valor correcto. Se confirma otra vez en el paso 3 |
| Late work | La penalización (los programas aplican solo una: la mitad de la nota) y quién excusa un retraso | La mitad de la nota; usted |
| Submissions by e-mail | Cómo se identifica el grupo de una entrega por correo | El grupo en el nombre del archivo |
| Students without a group, or in two groups | Qué hacer con un estudiante sin grupo o en dos | Se lo pregunta a usted cada vez |
| Copying and use of AI | Qué cuesta una copia, un copia y pega evidente de una IA y una sospecha de uso de IA; quién decide; el mensaje que leen los estudiantes | Una copia o un copia y pega de IA: un 0 en ese ejercicio; una sospecha: solo un aviso; decide usted. El mensaje, en el paso 7 |
| General grading rules | Errores arrastrados, resultados sin desarrollo, gráficos, respuestas ilegibles, redondeo y unidades, puntos parciales | Un error arrastrado se penaliza una vez; sin desarrollo, la mitad de los puntos; ilegible, se lo marca a usted. Los gráficos, en el paso 3 |
| Group names | Cómo se llaman los grupos en Moodle y cómo convertirlos | Como S101 G1; otros nombres se convierten en el paso 0 |
| Esta tarea | Lo que es solo de esta tarea: individual o en grupos, plazo, margen, si se aceptan entregas por correo y a qué buzón llegan, si se compara con otra carpeta de la misma tarea | Individual o en grupos y el correo, en el paso 1; plazo y margen, en el paso 8; no se compara |

Los títulos están en inglés, y la sesión escribe sus respuestas en inglés, breves. Si las edita usted,
puede escribirlas en castellano. Lo que cuesta cada caso de copia o de IA se escribe con estas palabras
(o su equivalente en castellano o catalán): `that exercise`, `the whole submission`, `half the grade`,
`a note only`. El programa que prepara las confirmaciones lee esas tres líneas y se para si una que
necesita está en blanco o dice otra cosa.

### 5.1. Qué pasa de una tarea a la siguiente

Desde la segunda tarea, la sesión le enseña en pocas líneas las decisiones de la tarea anterior y hace
una sola pregunta: «¿Mantenemos las decisiones de la tarea anterior?», con «Mantenerlas todas
(Recomendado)», «Cambiar algunas» o «Empezar de cero» (los valores recomendados de la plantilla, con la
primera pantalla). Si hay varias tareas anteriores, pregunta también de cuál copiarlas, y si corregía
con asistentes, si siguen siendo los mismos. Con «Cambiar algunas», usted marca qué grupos de preguntas
quiere repetir: idioma y trato, anonimizar, quién corrige, dudas, escala y retrasos, copia e IA,
comentarios y reglas de corrección, grupos y estudiantes sin grupo.

Pasa todo menos la última sección, `## Esta tarea`, que empieza siempre en blanco, y la fecha de la
confirmación, que se vuelve a escribir cuando usted contesta. Lo de `## Esta tarea` se pregunta en su
paso. De la tarea anterior solo se lee su `politicas.md`, que no tiene datos de estudiantes. La rúbrica
y las decisiones del piloto son de cada tarea y no pasan a la siguiente.

## 6. Empezar la corrección

1. Abra la aplicación de Claude, pestaña **Code**, y empiece una sesión **local** eligiendo la carpeta
   del espacio de trabajo. Siempre esa carpeta: ni la de una tarea (dentro de `tareas/`), ni la de
   arriba. Las reglas de privacidad y las preguntas de arranque solo se cargan desde la carpeta donde
   empieza la sesión. No use una sesión en la nube, el modo Cowork ni un chat normal con la carpeta
   adjunta.
2. Escriba **/corregir**, o simplemente «empezar».
3. Lo demás se lo pregunta la sesión en pantalla. Cada pregunta trae de dos a cuatro opciones. Cuando
   hay una recomendada, va primero y dice «(Recomendado)». Siempre hay también «Otro», para escribir su
   propia respuesta. La sesión le habla en el idioma en que usted le escriba: castellano por defecto,
   también català o English.

### 6.1. Las primeras pantallas

En una primera tarea son unos siete clics, más el nombre de la tarea; desde la segunda, unos tres.

1. **La cuenta** (solo la primera vez en el espacio de trabajo). Dos preguntas, sin opción recomendada:
   con qué cuenta de Claude va a corregir («Max», «Una cuenta institucional de la universidad (Team,
   Enterprise, Education)», «Pro» o «API») y si su universidad ha aprobado usarla con trabajos de
   estudiantes («Sí», «No lo sé» o «No»). Las respuestas se guardan en `curso.json` y no se vuelven a
   preguntar. Según lo que conteste, la sesión le dice:
   - con Pro, que corregir una clase consume muchos tokens y probablemente no le bastará; le recomienda
     Max o una cuenta institucional;
   - con Pro o Max, que desactive el uso de sus conversaciones para entrenar modelos, en la
     configuración de privacidad de su cuenta. Anthropic guarda las conversaciones un tiempo limitado, y
     más tiempo si ese uso está activado; el plazo exacto está en la política de privacidad de Anthropic;
   - con una cuenta institucional o de la API, que se rige por las condiciones que su universidad (o
     quien tenga la cuenta) acordó con Anthropic;
   - con «No lo sé» o «No», que consulte a la oficina de protección de datos de su universidad antes de
     corregir trabajos reales, y que mientras tanto puede probar la tarea inventada. No le impide seguir:
     la decisión es suya.
2. **Qué tarea.** La primera vez, las opciones son «Empezar una tarea nueva (Recomendado)» y «Ver antes
   el ejemplo inventado», que recorre todo el proceso con datos inventados sin tocar nada suyo. Con
   tareas ya empezadas, aparece una opción por tarea, «Continuar «Tarea 1»», con el paso por el que va,
   y «Empezar una tarea nueva».
3. **El nombre** de una tarea nueva, que usted escribe en el chat. Puede llevar letras, números,
   espacios, guiones (-) y guiones bajos (_), hasta 60 caracteres, por ejemplo «Tarea 3». Ni nombres de
   estudiantes, ni las palabras «entregas», «estudiantes» o «final».
4. **Las decisiones de antes**, desde la segunda tarea: la pregunta de la sección 5.1. Con «Mantenerlas
   todas» no hay más ajustes que contestar ahora.
5. **Los archivos.** La sesión crea la carpeta `tareas/<nombre>/`, la abre en Finder o en el Explorador
   y le dice qué poner en ella y con qué nombre (sección 3.3). Después pregunta si ya están: «Sí, ya
   están», «Todavía no» (mientras tanto se hacen los ajustes, que no los necesitan) o «Necesito ayuda para
   descargarlos de Moodle».
6. **La comprobación.** Un programa mira qué archivos hay. La sesión le dice en palabras sencillas qué
   está, qué falta y qué puede esperar al final, y le recuerda que lo primero es un piloto de 8 a 10
   copias. Si falta algo que hace falta ya, pregunta: «Ya lo he puesto: compruébalo otra vez»,
   «Ayúdame a conseguirlo» o «Seguimos y lo pongo más tarde». También le pide la ruta de la carpeta
   donde descomprimió las entregas (sección 4). Si los grupos de la lista de clase no se llaman como
   S101 G1, aquí le pregunta si la conversión es correcta (sección 4).
7. **La primera pantalla de ajustes** (primera tarea): cuatro preguntas a la vez.
   1. El idioma de los comentarios (castellano, català o English); el recomendado es el idioma en que
      usted escribe.
   2. Anonimizar o no, sin opción recomendada: lo decide usted (sección 7.1).
   3. Corregir solo o con asistentes. Con asistentes, la sesión le pide después sus nombres y
      seminarios en el chat (sección 7.6).
   4. Cómo se dirigen los comentarios a los estudiantes: ustedes, vosotros, tú o usted; en catalán,
      vosaltres, vostès, tu o vostè. Si los comentarios van en inglés, no se pregunta.
8. **El resumen.** La sesión le enseña en palabras sencillas, agrupados, los valores recomendados de
   todo lo demás: las dudas se contestan en pantalla; la nota es sobre 10; una entrega tardía pierde la
   mitad, y decide usted si un retraso está justificado; una copia de un ejercicio, o un copia y pega
   evidente de una IA, deja ese ejercicio en 0, y una sospecha de IA es solo un aviso, sin restar
   puntos; los comentarios son neutros y explicativos, de una o dos frases, dicen «Correcto.» en una
   respuesta correcta y pueden dar el valor correcto; un error arrastrado se penaliza una vez; un
   resultado sin el desarrollo vale la mitad de los puntos; una respuesta ilegible se la marca a usted;
   un estudiante sin grupo se lo pregunta a usted; los grupos se llaman como S101 G1. Después pregunta
   «¿Usamos estos valores?»: «Sí (Recomendado)» o «Cambiar alguno». Con «Cambiar alguno», usted marca qué
   grupos quiere cambiar (dudas, escala y retrasos; copia e IA; comentarios y reglas de corrección;
   grupos y estudiantes sin grupo) y solo se le preguntan esos. Al contestar, la sesión escribe la fecha
   en `politicas.md` y pasa a traer las entregas.

Otras preguntas llegan después, en el paso que las necesita:

- **Paso 1, al traer las entregas:** si la tarea es individual o en grupos (la sesión lo deduce de la
  descarga de Moodle cuando puede, y solo pregunta si no), y si acepta entregas por correo, a qué buzón
  llegan y en qué carpeta las guardó.
- **Paso 3, con la rúbrica delante:** los comentarios y las reglas de corrección, para confirmarlos o
  cambiarlos, y cómo se tratan los gráficos (sin opción recomendada).
- **Paso 7, con la primera propuesta de copia o sospecha de IA:** el mensaje que leerán los estudiantes.
  La sesión lo redacta en el idioma de los comentarios y usted lo confirma.
- **Paso 8, al decidir los retrasos:** la fecha y hora límite y el margen que todavía cuenta como a
  tiempo.

### 6.2. Seguir otro día

Pare cuando quiera. Para seguir, abra una sesión nueva en el espacio de trabajo, escriba **/corregir**
y elija «Continuar «<nombre>»». Si tiene más de tres tareas y la suya no aparece, escriba su nombre en
«Otro». La sesión comprueba la carpeta, pregunta solo los ajustes que sigan en blanco (los de un paso
posterior esperan a ese paso), le dice por dónde va y pregunta: «Seguir en el paso N (Recomendado)»,
«Revisar antes los ajustes» o «Ver qué falta». Lo ya contestado no se vuelve a preguntar, y lo ya
corregido no se pierde.

### 6.3. Qué Python usa

Si instaló Python como en la sección 2, no tiene que decir nada: la sesión prueba primero
`~/correccion-venv/bin/python` (en Windows, `%USERPROFILE%\correccion-venv\Scripts\python`) y después
el Python del sistema. Si lo tiene en otro sitio, escriba al empezar, por ejemplo: «Usa
~/mi-entorno/bin/python para todos los comandos». Si no encuentra ninguno con PyMuPDF, pregunta: «Tengo
un entorno virtual con PyMuPDF» (y le pide la ruta) o «Ayúdame a instalarlo» (le guía, y usted escribe
cada orden en Terminal).

### 6.4. Los permisos

Claude Code le pide permiso antes de ejecutar una orden o de cambiar un archivo. Puede permitir:

- las órdenes que ejecutan los programas del paquete. Se parecen a `python -I tools/nueva_tarea.py
  --lista` o a `cd "tareas/Tarea 1" && python -I ../../tools/arranque.py .`; en lugar de `python`
  puede aparecer la ruta de su Python;
- la prueba de Python, que termina en `-c "import fitz"`;
- `open "tareas/Tarea 1"` (en Windows, `explorer`), que le abre la carpeta de la tarea, y la apertura de
  una tabla o de la plantilla de calibración;
- la orden que trae las entregas, con `--from` y la ruta que usted dio: solo el programa abre esa
  carpeta;
- los cambios en el `politicas.md` de la tarea, en `curso.json` (solo la primera vez, con su cuenta),
  en `correccion/tas.csv` y en las tablas de `correccion/revision/`;
- el arranque de los correctores, uno por copia.

Diga que no si la sesión pide:

- abrir, listar o buscar dentro de `entregas/`, `estudiantes/` o `final/`, en cualquier tarea;
- listar `tareas/` o una carpeta de tarea entera (con `ls`, `find` o `tree`, por ejemplo);
- abrir la carpeta de la descarga de Moodle o la de las entregas por correo, abrir cualquier otra
  carpeta fuera del espacio de trabajo o añadir una carpeta a la sesión;
- buscar en internet o subir algo.

La configuración del espacio de trabajo ya bloquea la mayoría de estos accesos (sección 12), pero
conviene saberlo.

Puede escribirle a la IA en castellano, como a un colega: "corrige solo los seminarios S101 y S102",
"el ejercicio 3 no cuenta", "explícame esta duda".

## 7. Cómo funciona, paso a paso

La IA sigue nueve pasos. Cada decisión suya le llega como una pregunta en pantalla, con sus opciones, y
la IA no avanza sin su respuesta.

| Paso | Qué pasa | Qué le pregunta a usted |
|---|---|---|
| 0. Arranque | Crea o retoma la carpeta de la tarea, comprueba los archivos, convierte los nombres de grupo de la lista de clase y hace los ajustes | Las pantallas de la sección 6.1 |
| 1. Importar | Trae las entregas de Moodle y del correo a `entregas/`, sin duplicados, y guarda los números de grupo de Moodle | Individual o en grupos, si no lo deduce; si acepta entregas por correo; qué hacer con un archivo apartado (mismo nombre, distinto tamaño) y con lo que señale la prueba previa |
| 2. Codificar | Da a cada entrega un código y su grupo; anonimiza si usted lo eligió | El grupo de cada copia que no pudo averiguar, y cómo lo sabe; los grupos de la lista sin entrega; si anonimiza, los nombres que usted vea sin tapar |
| 3. Rúbrica | Redacta la rúbrica y un informe sobre los criterios (qué es ambiguo, qué es costoso de corregir) | Una pregunta por cada punto del informe que necesite su decisión; los comentarios, las reglas y los gráficos; después, «¿Confirma la rúbrica?» |
| 4. Piloto | Elige 8 a 10 copias variadas; usted califica tres a ciegas; corrige el piloto y compara | Si le valen las copias elegidas; su nota en la plantilla de calibración; cada duda; la aprobación: «Apruebo: corregimos toda la clase», «Repetimos el piloto con la rúbrica corregida» o «Quiero revisar algo más» |
| 5. Primera pasada | Corrige el resto, un corrector por copia, por tandas | Nada (puede tardar) |
| 6. Segunda pasada | Solo si hace falta: aplica sus reglas nuevas a las copias ya corregidas | Hacerla o saltarla, con la razón de la opción recomendada |
| 7. Revisión final | Le pasa las dudas que quedan y la lista de auditoría, y propone qué hacer con las posibles copias y usos de IA | Cada duda y cada fila de la auditoría, con la página; cada propuesta de copia o IA, sin opción recomendada; el mensaje de IA, la primera vez; qué grupos entregaron tarde y pierden la mitad |
| 8. Devolución | Prepara la hoja de calificaciones y los ZIP para Moodle, y lo comprueba todo | La fecha límite y el margen; la escala si no es sobre 10; el grupo de prueba; cada línea CHECK; luego usted sube los archivos |
| Después | Borra las copias que dejó la corrección | Cuándo borrarlas (sección 9.1) |

### 7.1. Anonimizar o no

Es la segunda pregunta de la primera pantalla de ajustes, y se contesta una vez por tarea. No tiene
opción recomendada: lo decide usted.

- **Sin anonimizar (ruta directa).** Las copias reciben un código y un grupo, pero conservan los nombres
  escritos en ellas. Es más rápido y no hay que revisar nada a ojo. La IA ve los nombres, aunque nunca los
  repite ni los escribe en los comentarios.
- **Anonimizando.** Un programa tapa los nombres, correos y números de estudiante que encuentra. Al
  terminar, le da a usted un PDF de revisión con las páginas donde podría quedar un nombre; usted lo mira
  y le dice a la IA dónde tapar lo que se escapó. El programa no lee la letra manuscrita.

En los dos casos, las carpetas privadas siguen cerradas a la IA.

### 7.2. La rúbrica

La IA convierte sus criterios en una lista de comprobaciones ("checks"). Cada una tiene sus puntos y una
lista corta de errores típicos, cada error con su nota y la frase que leerá el estudiante. Así, dos copias
con el mismo error reciben la misma nota y el mismo comentario. La IA también escribe
`correccion/auditoria.md`, un informe sobre los criterios que señala lo ambiguo y las preguntas que
costará corregir (gráficos, letra manuscrita). Le pregunta cada punto que necesita su decisión. Con la
rúbrica delante, le enseña otra vez el estilo de los comentarios y las reglas de corrección de
`politicas.md`, para que los confirme o los cambie, y le pregunta cómo tratar los gráficos. Después, si
confirma la rúbrica.

### 7.3. El piloto

La IA elige 8 a 10 copias que cubren lo que va a traer la clase y le pregunta si le valen.

Antes de corregirlas, le pide que califique usted tres de ellas a ciegas. Prepara una tabla,
`correccion/calibracion/plantilla.csv`, con una fila por copia y apartado, y se la abre. Usted abre cada
copia (la columna `archivo` dice cuál), lee qué pide el apartado (`que`) y qué notas admite (`valores`),
y escribe su nota en la columna `mi_nota` (con coma o con punto: 0,75). La columna `nota_mia` es para una
nota suya, si quiere. Lo hace antes de ver nada de lo que escribió la IA: por eso la comparación vale
algo. Guarde, cierre la tabla y avise. Si prefiere saltarse este paso, puede, y entonces no hay
comparación.

Después la IA corrige el piloto y compara sus notas con las de los correctores: en qué apartados
coinciden y cada diferencia, separando las que el corrector marcó como duda de las que no (esas son las
que la revisión no vería). Le enseña cada duda y cada caso que la rúbrica no preveía. Usted decide, y sus
decisiones se guardan como reglas generales en `correccion/decisiones.md` ("en el apartado 2b se juzga
con los números del propio grupo"), no como notas sueltas.

La pregunta de aprobación trae el resultado de la comparación y las dudas que quedan. Al aprobar, la
sesión lo deja anotado (`correccion/piloto_aprobado.json`). Hasta entonces, el programa que reparte las
tandas solo da copias del piloto y se niega a dar el resto de la clase. Después del piloto, la rúbrica
queda congelada: un cambio posterior es una regla nueva, con fecha, que se aplica a todos.

### 7.4. La primera pasada

Cada copia la corrige un corrector distinto, que empieza de cero y solo ve esa copia. Además, unos
programas comprueban tres cosas: que las cifras esperadas aparecen en las copias, que ningún corrector se
saltó un apartado, y qué copias se parecen entre sí o a la solución, o tienen rastros de IA. Si la sesión
se interrumpe, la siguiente continúa donde se quedó.

Las dudas no lo cubren todo: un corrector puede equivocarse sin dudar. Por eso, después de la pasada
cuyas notas reciben los estudiantes, un programa prepara una lista de auditoría
(`correccion/revision/auditoria.csv`) con las copias que conviene mirar a mano: donde las cifras
esperadas y la nota no cuadran, un ejemplo de cada código de error usado en cada apartado, una muestra al
azar de copias sin dudas y las copias que se quedan cerca del aprobado. La sesión se la pasa como las
dudas, fila a fila y con la página delante, y aplica lo que usted decida.

### 7.5. Las dudas: en pantalla o en una tabla

Las dudas de los correctores se contestan dos veces: en el piloto y en la revisión final. Primero van
por casos, que agrupan las dudas iguales (mismo apartado, mismo tipo de duda, misma propuesta); después,
copia por copia, lo que quede. Cómo contestarlas está en `politicas.md`: por defecto, en pantalla.

- **En pantalla, una a una.** Antes de cada pregunta, la sesión le enseña la página de la copia de la que
  trata (una imagen que hace un programa a partir de la copia codificada). Sin anonimizar, esas imágenes
  llevan los nombres escritos en la copia: la sesión se lo avisa una vez y nunca repite un nombre. Luego
  le pregunta cada caso: el apartado, el tipo de duda, cuántas copias y las razones de los correctores en
  una frase. Las opciones son aceptar la propuesta (la recomendada), otro valor o «Decidir copia por
  copia». Si elige algo distinto de aceptar, la sesión redacta la regla general a partir de su respuesta y
  le pide que la confirme. Para una duda de una sola copia, las opciones son mantener la nota (la
  recomendada), otro valor o «Dejar para luego».
- **En una tabla.** La sesión le dice dónde está el archivo (un .csv en `correccion/revision/`, que se
  abre con Excel o LibreOffice) y se ofrece a abrirlo, y también las imágenes de las páginas. En la tabla
  de casos, en la columna `decision` escriba `ok` (acepta la propuesta), una nota (`0,5`), `full`,
  `half` o `none`, o `copia` para decidir ese caso copia por copia; un código de error va en `fallo`. Si
  cambia la propuesta, escriba en `regla` la regla general, tal como debería aplicarla un corrector. La
  tabla copia por copia y la de auditoría se rellenan igual, con `decision`, `fallo` y, donde la tabla lo
  pida, `comentario`. Guarde, cierre la tabla y avise a la sesión.

En los dos casos sus respuestas quedan escritas en la tabla y las aplica un programa. El programa
comprueba cada fila contra la rúbrica, no cambia nada si una fila está mal (la sesión le vuelve a
preguntar por esas filas) y guarda una copia de seguridad y un registro. Después escribe cada nota que ha
cambiado, con su nota anterior y la nueva: léala. Si casi todas las filas mantuvieron la propuesta del
corrector, avisa, y conviene mirar usted unas cuantas copias. Nada se decide solo por el chat.

### 7.6. Solo o con asistentes

Corregir solo es lo normal: hay una tabla de cada tipo y todas las decisiones son suyas.

Si tiene asistentes, elija «Con asistentes» en la primera pantalla de ajustes y escriba una línea por
asistente con sus seminarios, por ejemplo «Ana: S101, S102». Si usted lleva algunos seminarios, póngase
también en una línea. La sesión lo guarda en `correccion/tas.csv`. Entonces:

- cada asistente recibe sus propias tablas, con las dudas de sus seminarios, y las contesta en pantalla
  o en la tabla;
- el resumen dice también quién excusa un retraso y quién decide sobre una posible copia (usted, por
  defecto; puede cambiarlo a cada asistente en sus seminarios, o los dos);
- la rúbrica y `decisiones.md` son los mismos para todos, y quedan congelados después del piloto;
- ninguna decisión viaja por correo ni por chat: todas pasan por las tablas.

### 7.7. Copias y uso de IA

La IA no acusa a nadie. Revisa las señales de los programas y las páginas, y propone, grupo por grupo,
una de tres cosas: `COPIA` (copiado de otro grupo o de una solución), `COPIA_IA` (copia y pega evidente
de una IA) o `AVISO_IA` (sospecha de uso de IA; por defecto, solo una nota, sin perder puntos). Usted
confirma o rechaza cada propuesta, en pantalla o en la tabla (columna `confirmar`: `ok` o `no`). En
pantalla ve la evidencia y la página citada, y ninguna opción viene marcada como recomendada: decide
usted a partir de lo que ve.

Lo que cuesta cada caso es lo que dice `politicas.md` (sección 5); la sesión le dice cuánto cuesta antes
de que confirme. La primera vez que propone un `COPIA_IA` o un `AVISO_IA`, redacta el mensaje estándar en
el idioma de los comentarios y le pide que lo confirme. En los casos de IA, el estudiante solo lee ese
mensaje; en una `COPIA` confirmada, el mensaje que usted confirma. Cada confirmación queda anotada en
`correccion/copias_confirmadas.csv`, y la comprobación final verifica que se aplicó como dice
`politicas.md`.

### 7.8. Opciones que puede pedir

- Saltarse la segunda pasada si sus decisiones no cambian notas ya puestas.
- Corregir solo unos seminarios, o unas copias.
- Comparar las copias con las de otra carpeta de la misma tarea, si la tarea se corrige en dos carpetas
  (unos seminarios aparte, por ejemplo). Por defecto no se compara.
- Penalizar entregas tardías con la mitad de la nota (`correccion/tardias.csv`).
- Escribir las notas en otra escala si la tarea de Moodle no es sobre 10 (por ejemplo, sobre 100).
- Tareas individuales en lugar de por grupos (formato todavía no probado en Moodle).

## 8. El resultado

Al terminar, la carpeta de la tarea (`tareas/<nombre>/`) tiene:

- `correccion/notas.csv`: una fila por copia, con los puntos de cada bloque, la nota final y las marcas
  (copia confirmada, aviso de IA, parejas parecidas).
- `correccion/resumen.md`: un resumen de la corrección (medias, dudas, decisiones).
- `correccion/S101_G1_comentado.pdf` y siguientes: cada copia con la nota y los comentarios, sobre la
  copia codificada, con el nombre de su grupo.
- `final/`: las entregas originales con la corrección encima, que son las que reciben los estudiantes.
- `final/moodle/`:
  - `calificaciones.csv`, la hoja de calificaciones de Moodle con las notas puestas;
  - `retroalimentacion_prueba.zip`, con un solo grupo, para probar;
  - `retroalimentacion_1.zip` y siguientes, con los PDF comentados, por debajo del límite de tamaño.

Antes de que usted suba nada, la IA ejecuta una comprobación final. Imprime una línea por comprobación:
OK, CHECK (algo que usted debe confirmar, como un grupo puesto a mano) o FAIL (algo que hay que arreglar).
La última comprueba que cada copia o aviso de IA que usted confirmó se aplicó como dice `politicas.md`. La
sesión le pregunta por cada CHECK. No suba nada mientras haya un FAIL.

`final/` y `estudiantes/` tienen los nombres de los estudiantes. Puede abrirlas usted; la IA no.

## 9. Subirlo a Moodle

Las notas van en la hoja con la coma o el punto decimal que usa la propia hoja (10,00 o 10.00). El
programa dice cuál ha usado y por qué. Si no es el bueno para su Moodle, la sesión puede fijarlo con
`moodle_decimal` en `curso.json` (sección 3.4). El ZIP de prueba sirve también para comprobarlo.

En la tarea de Moodle, **Ver todos los envíos** → **Acción de calificación**, en este orden:

1. **Las notas.** **Subir hoja de calificaciones (Upload grading worksheet)**, con el archivo
   `final/moodle/calificaciones.csv` de la tarea. Marque **Permitir actualizar los registros que han
   sido modificados más recientemente en Moodle que en la hoja de cálculo (Allow updating records that
   have been modified more recently in Moodle than in the spreadsheet)**. Sin esa casilla, Moodle se salta
   a muchos estudiantes sin avisar. La vista previa debe mostrar solo a los estudiantes de sus grupos, y
   las notas bien leídas (8,5 y no 85).
2. **El ZIP de prueba.** **Subir múltiples archivos de retroalimentación en un ZIP (Upload multiple
   feedback files in a zip)**, con `retroalimentacion_prueba.zip`. Antes de guardar, Moodle muestra
   quién recibe cada archivo: compruebe que son los estudiantes del grupo de prueba.
3. **El resto de ZIP**, uno tras otro.
4. **La comprobación.** En **Ver todos los envíos**, mire que cada estudiante corregido tiene su nota y
   su archivo.

Subir dos veces el mismo archivo no hace daño.

### 9.1. Limpiar al terminar

La corrección deja copias del trabajo de los estudiantes en varios sitios. Cuando las notas y los PDF ya
están en Moodle y ha pasado el plazo de reclamaciones, no hacen falta. La sesión ejecuta primero una
prueba que no borra nada y le enseña la lista de lo que borraría. Después pregunta: «Más adelante, cuando
acabe el plazo de reclamaciones (Recomendado)» o «Sí, bórralas ya».

- **Lo que se borra:** las copias codificadas y los archivos de lectura (`anonimizadas/`, `lectura/`,
  `lectura2/`; sin anonimizar, las copias codificadas llevan los nombres), y en `correccion/` las imágenes
  de las páginas, las copias comentadas, la comprobación de cifras y las señales de copia (citan el texto
  de las copias) y los archivos de los correctores con sus copias de seguridad (citan las respuestas).
- **Lo que se queda:** `correccion/notas.csv`, las decisiones, las tablas de revisión y de copias, el
  resto de `correccion/`, los archivos de la tarea y `entregas/`, `estudiantes/` y `final/`, que el
  programa no abre. Si no encuentra la hoja ya preparada para Moodle, se para.
- **Los registros de Claude Code.** Claude Code guarda en el ordenador una transcripción de cada sesión,
  con todo lo que leyeron la sesión y los correctores; sin anonimizar, también los nombres. Hacen falta
  durante la corrección (con ellas se comprueba que ningún corrector se saltó nada), así que se borran
  solo después. La sesión le da la orden, con `--borrar-registros`, y usted la ejecuta en Terminal con
  Claude Code cerrado, porque la transcripción de la sesión abierta está entre ellas. Solo se borran las
  de esta tarea.

La carpeta donde descomprimió la descarga de Moodle y la de las entregas por correo no las conoce el
programa: bórrelas usted.

## 10. Probar primero con la tarea de ejemplo

La carpeta `ejemplo/` trae una tarea inventada (un mercado con un impuesto), con cuatro entregas
ficticias, una lista de clase y una hoja de Moodle inventadas. Todo es inventado: no hay datos reales.

El programa `ejemplo/probar.py` monta un espacio de trabajo de prueba aparte, en una carpeta temporal
(`/tmp/correccion-ejemplo` en un Mac, `%TEMP%\correccion-ejemplo` en Windows), sin tocar el suyo. Allí
crea la tarea `ejemplo` como lo haría la sesión, pone en ella los archivos inventados y ejecuta todos los
pasos. Las respuestas de los correctores y las suyas están simuladas (acepta todas las propuestas). Cada
vez que se ejecuta, borra y rehace esa carpeta, pero solo si la creó él.

Hay dos formas de probarlo:

- **Sin correctores de IA, en un minuto.** En la pantalla de la tarea de `/corregir`, elija «Ver antes
  el ejemplo inventado»: la sesión ejecuta el programa y le cuenta qué hizo cada paso. También puede
  ejecutarlo usted en Terminal, dentro del espacio de trabajo:

  ```bash
  ~/correccion-venv/bin/python -I ejemplo/probar.py
  ```

  Al final dice dónde está la carpeta de la tarea de prueba, para que mire las notas, los PDF comentados
  y los archivos para Moodle. Admite estas opciones: `--ruta B` (sin anonimizar; por defecto anonimiza),
  `--solo` (una persona corrige sola; por defecto hay dos asistentes inventados), `--segunda-pasada` (hace
  la segunda pasada en lugar de saltarla) y una carpeta propia en lugar de la temporal, por ejemplo
  `~/prueba-ejemplo`.
- **Con la IA de verdad.** Con `--solo-preparar`, el programa se detiene cuando las copias están
  codificadas, justo antes de corregir. Por ejemplo:

  ```bash
  ~/correccion-venv/bin/python -I ejemplo/probar.py ~/prueba-ejemplo --solo-preparar
  ```

  Abra Claude Code en esa carpeta de prueba (el espacio de trabajo de prueba, no la carpeta de la tarea
  que hay dentro) y escriba: "Continúa la tarea ejemplo. Es el ejemplo inventado de la plantilla: las
  copias están codificadas y la rúbrica confirmada; corrige las cuatro copias como piloto." Cuesta lo
  que cuatro copias reales y enseña cómo son las preguntas, las tablas y los permisos.

`ejemplo/README.md` lo explica con más detalle.

## 11. Si algo sale mal

- **La sesión no acepta el nombre de la tarea.** Use solo letras, números, espacios, guiones y guiones
  bajos, hasta 60 caracteres, empezando por una letra o un número. El nombre no puede contener
  «entregas», «estudiantes» ni «final»: las reglas de privacidad bloquean toda orden que lleve esas
  palabras, así que una tarea llamada «Examen final» no se podría corregir. Póngale otro, como
  «Examen F».
- **Ya existe una tarea con ese nombre.** La sesión pregunta si quiere «Continuar esa tarea» o «Elegir
  otro nombre». Dos nombres que solo se distinguen por las mayúsculas cuentan como el mismo.
- **Abrió Claude Code en la carpeta equivocada.** Si la sesión empezó en una carpeta de tarea, en la
  carpeta de arriba o en otra, las reglas de privacidad no se cargan. La sesión debería avisarle y
  pararse. Ciérrela y abra una sesión local nueva eligiendo la carpeta del espacio de trabajo. No se
  pierde nada.
- **La IA dice que falta un archivo.** Revise el nombre exacto y la carpeta (sección 3.3), y elija «Ya
  lo he puesto: compruébalo otra vez».
- **La orden que trae las entregas se bloquea.** Si la ruta de la carpeta donde descomprimió la descarga
  contiene «entregas», «estudiantes» o «final/», las reglas de privacidad rechazan la orden. Cambie el
  nombre de esa carpeta y dé la ruta nueva.
- **Un grupo envió archivos que no se pueden usar.** La sesión le dice qué grupo (queda en
  `anonimizadas/no_importados.csv`). Convierta sus archivos a PDF, déjelos en una carpeta fuera del
  espacio de trabajo y la sesión los trae.
- **El programa que reparte las tandas no da el resto de la clase.** Es lo esperado mientras el piloto
  no esté aprobado (sección 7.3).
- **El programa de copias e IA se para.** Una de las líneas de coste de `politicas.md` está en blanco o
  dice algo que no entiende. La sesión se la pregunta (sección 5).
- **Un programa falla con un error.** Por privacidad, solo dice el tipo de error. Para ver el detalle,
  pida a la sesión que repita la orden con `CORRECCION_DEBUG=1` delante; el detalle se queda en su
  ordenador.
- **La protección de privacidad bloquea una orden.** Es lo que tiene que hacer con un listado o una
  búsqueda en las carpetas de las tareas. La sesión debe usar el programa que indica la guía, no buscar
  otra forma.
- **La sesión se cortó.** Abra una nueva en el espacio de trabajo, escriba /corregir y elija «Continuar».
  Las correcciones hechas no se pierden.
- **Se acabó el límite de uso de su cuenta.** Espere y continúe; la IA retoma las copias que faltan. Si
  le pasa a menudo con una cuenta Pro, vea la sección 2.
- **Un grupo no aparece o sale con el grupo equivocado.** Dígaselo a la sesión, con cómo lo sabe. Ella lo
  escribe en `anonimizadas/grupos.csv` de la tarea, con la fuente en la columna `fuente` ("a mano:
  Moodle, 5 nov"), nunca con un nombre.
- **No está de acuerdo con una nota.** Dígaselo a la IA en la revisión de dudas; la decisión queda escrita
  como regla y se aplica a todas las copias con el mismo caso.

## 12. Privacidad y límites

- La IA nunca abre `entregas/`, `estudiantes/` ni `final/`, en ninguna tarea. Lo dicen las reglas del
  espacio de trabajo, y Claude Code lo bloquea con `.claude/settings.json`, pero solo si la sesión empieza
  en el espacio de trabajo.
- Además, antes de cada orden y de cada búsqueda, Claude Code pasa por un programa de guardia
  (`tools/guardia.py`). Bloquea los listados y las búsquedas que recorren carpetas enteras (`find`,
  `tree`, `ls -R`, `grep -r` y parecidos), los comodines (`*`) dentro de `tareas/` y las búsquedas de la
  propia IA dentro de `tareas/`. También mantiene la sesión en una sola tarea: al arrancar una tarea,
  `arranque.py` la apunta como activa (en el archivo `.tarea_activa`), y el guardia no deja leer, cambiar
  ni ejecutar nada en la carpeta de otra tarea (salvo leer su `politicas.md`, que no tiene datos de
  estudiantes). Para pasar a otra tarea, la sesión ejecuta `arranque.py` dentro de ella. No corrija dos
  tareas a la vez en dos sesiones del mismo espacio de trabajo. Necesita que `python3` o `python` funcione en el ordenador; si no
  encuentra ninguno, no puede ejecutarse y esa protección no actúa (quedan las demás).
- Estos bloqueos no impiden que la sesión escriba y ejecute un programa propio, y en Windows nada lo
  bloquea a nivel del sistema. Las reglas son instrucciones que la IA sigue, no una caja cerrada.
- Todo el trabajo de los estudiantes está en `tareas/`. Si usa git, esa carpeta está excluida y nunca se
  sube.
- Las copias codificadas se envían al proveedor del modelo (Anthropic) para corregirlas. Sin anonimizar,
  llevan los nombres que los estudiantes escribieron en ellas. Consulte las normas de su universidad antes
  de usarlo con entregas reales; si no sabe si lo permiten, pregunte a su oficina de protección de datos.
- Este proceso consume muchos tokens. Con una cuenta Claude Pro probablemente no tendrá suficientes; se
  recomienda una cuenta Max o una cuenta institucional de su universidad (Team, Enterprise o
  Education). Las cuentas institucionales se rigen por las condiciones sobre los datos que su universidad
  acordó con Anthropic. Las personales (Pro, Max) se rigen por las condiciones de consumidor: desactive
  el uso de sus conversaciones para entrenar modelos; Anthropic guarda las conversaciones más tiempo si
  está activado, y el plazo está en su política de privacidad.
- Al terminar quedan copias de los trabajos en el ordenador, también en los registros de Claude Code.
  Bórrelas cuando acabe el plazo de reclamaciones (sección 9.1).
- Los correctores se equivocan, sobre todo con gráficos y letra manuscrita. Por eso existen el piloto, la
  calibración, las dudas, la auditoría y su revisión.
- Las señales de copia y de IA son pistas, no pruebas.
- Solo se ha probado con Claude Code y con Moodle en castellano.
