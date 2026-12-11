# Guía del usuario

*English version: [USER_GUIDE.md](USER_GUIDE.md).*

Esta guía es para el profesor o el ayudante (en adelante, el TA) que va a corregir una tarea con este
paquete y no ha usado antes herramientas de IA. Explica qué hay que instalar, cómo preparar la carpeta
de una tarea, qué archivos bajar de Moodle y dónde ponerlos, cómo empezar la corrección, qué hace el
sistema en cada paso y cómo devolver las notas y los comentarios a Moodle.

La guía técnica completa es `GRADING_GUIDE.md` (en inglés). No hace falta leerla: la sigue la IA. Esta
guía cuenta lo que usted ve y lo que usted decide.

## 1. Qué hace y qué no hace

El paquete es una carpeta con instrucciones y programas. Usted pone en ella el enunciado, la solución,
los criterios de corrección y las entregas de los estudiantes. Después abre en esa carpeta un asistente
de IA, Claude Code, y le dice que siga la guía. El asistente:

- da a cada entrega un código (G01, G02…) y averigua su grupo;
- si usted lo pide, tapa los nombres de los estudiantes en las copias que va a leer la IA;
- redacta una rúbrica a partir de sus criterios, que usted revisa y aprueba;
- corrige primero un piloto de 8 a 10 copias, y solo cuando usted lo aprueba corrige el resto;
- le pregunta a usted, en una tabla, cada duda que no sabe resolver;
- prepara la hoja de calificaciones y los PDF comentados para subirlos a Moodle.

Lo que no hace: no sube nada a Moodle, no manda correos, no decide las políticas (retrasos, copias, uso
de IA) y no pone ninguna nota definitiva. Todas las notas son un borrador hasta que usted las revisa.
Nada sobre copia o uso de IA llega a un estudiante sin que un TA lo confirme.

Solo se ha probado con Claude Code. Antes de usarlo con entregas reales, conviene probarlo con la tarea
de ejemplo (sección 10).

## 2. Lo que hay que instalar (una sola vez)

1. **Claude Code.** Es la herramienta de Anthropic que lee la carpeta y ejecuta los programas. Lo más
   sencillo es la aplicación de escritorio de Claude (claude.ai/download), pestaña **Code**. Necesita
   una cuenta de Claude con acceso a Claude Code (un plan de pago, o una cuenta de la API).
   En la configuración de privacidad de su cuenta, desactive el uso de sus conversaciones para entrenar
   modelos.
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

   Desde entonces, el Python que hay que usar es `~/correccion-venv/bin/python` (en Windows,
   `%USERPROFILE%\correccion-venv\Scripts\python`). La sección 6 explica cómo decírselo a la IA.
3. **Tesseract** (opcional). Solo hace falta si va a anonimizar las copias: lee el texto de las páginas
   escaneadas y de las imágenes para encontrar nombres. En un Mac con Homebrew:
   `brew install tesseract tesseract-lang`.
4. **Word o LibreOffice** (opcional). Solo si los estudiantes entregan archivos .docx, que se convierten
   a PDF.

Después, descargue este paquete desde GitHub (botón **Code → Download ZIP**) y descomprímalo en su
ordenador. Esa carpeta es la plantilla: no corrija dentro de ella, haga una copia por tarea.

## 3. Preparar la carpeta de una tarea

Copie la plantilla y póngale el nombre de la tarea, por ejemplo `PS3`. Guárdela en su ordenador, fuera de
carpetas que se sincronizan con la nube (OneDrive, Dropbox, Google Drive), salvo que su universidad haya
aprobado una unidad compartida para trabajos de estudiantes. No hace falta copiar la carpeta `ejemplo/`.

Cuando esté lista, la carpeta tendrá esta forma. Lo que viene en la plantilla no se toca; lo marcado
"usted" lo añade usted:

```
PS3/
├── enunciado.pdf          usted: el enunciado de la tarea
├── solucion.pdf           usted: la solución
├── criterios.md           usted: los criterios de corrección
├── preguntas_core.md      usted: el texto exacto de los ejercicios del libro que cita el enunciado
├── preguntas_core/        usted: capturas de esos ejercicios (si hay)
├── politicas.md           usted: las reglas generales (sección 5)
├── curso.json             usted, opcional: ajustes del curso (sección 3.3)
├── entregas/              privada: aquí llegan las entregas (lo hace el programa)
├── estudiantes/           privada: la lista de clase y la hoja de calificaciones de Moodle
├── GRADING_GUIDE.md, ARRANQUE.md, AGENTS.md, CLAUDE.md, GEMINI.md, TA_START.md
├── .claude/               reglas y correctores de Claude Code (carpeta oculta)
└── tools/                 los programas
```

Durante la corrección aparecen más carpetas: `anonimizadas/` (las copias codificadas que lee la IA),
`lectura/` y `lectura2/` (las copias preparadas para cada pasada), `correccion/` (rúbrica, decisiones,
notas y tablas de revisión) y `final/` (privada: los originales con la corrección y los archivos para
Moodle).

Los nombres de archivos y carpetas están en castellano y no se pueden cambiar: los programas los buscan
por su nombre.

### 3.1. Los tres documentos de la tarea

- `enunciado.pdf` y `solucion.pdf`: la versión que recibieron los estudiantes y la solución completa,
  con esos nombres exactos.
- `criterios.md`: cuánto vale cada apartado y cómo se reparten los puntos parciales. Es un archivo de
  texto; se puede escribir en cualquier editor (TextEdit en modo texto, el Bloc de notas). Si lo tiene en
  Word, ponga el .docx en la carpeta y pídale a la IA que lo convierta. Un ejemplo:

  ```
  Ejercicio 1 (4 puntos)
  a) Equilibrio (1 punto): P = 30 y Q = 60. 0,5 si plantea bien pero se equivoca en la cuenta.
  b) Elasticidad (1 punto): -1, con la fórmula. 0,5 sin interpretar el resultado.
  ...
  ```

  Cuanto más concretos sean los criterios (qué cuenta como respuesta completa, qué vale la mitad), menos
  dudas tendrá la IA.
- `preguntas_core.md`: si el enunciado dice "haga el ejercicio 4.2 del libro", copie aquí el texto
  exacto de ese ejercicio, y las capturas en `preguntas_core/`. Si no cita ninguno, escriba "ninguno".

### 3.2. Las reglas generales

`politicas.md` se explica en la sección 5.

### 3.3. Ajustes del curso (`curso.json`, opcional)

Tiene tres datos, todos opcionales: el nombre del curso; el patrón del número de estudiante de su
universidad, que se tapa al anonimizar (por ejemplo `"u\\d{6}"` para números como u123456); y el tamaño
máximo de archivo que acepta su Moodle (500 MB por defecto). Si no sabe qué poner, déjelo como viene.

## 4. Qué bajar de Moodle y dónde ponerlo

Las descargas las hace usted en el navegador, nunca la IA. Antes de descargar, ponga Moodle en
**Español** (menú de usuario → Idioma): los programas leen los títulos de las columnas en castellano. Los
títulos en inglés se aceptan, pero no se han probado con un curso real. Abajo se dan los menús en
castellano, con el inglés entre paréntesis.

Al principio hacen falta dos cosas:

1. **Las entregas.** En la tarea de Moodle: **Ver todos los envíos (View all submissions)** → menú
   **Acción de calificación (Grading action)** → **Descargar todas las entregas (Download all
   submissions)**. Baja un ZIP con una carpeta por grupo. Descomprímalo **fuera** de la carpeta de la
   tarea (la carpeta Descargas sirve) y dígale a la IA dónde está: ella lo trae a `entregas/` sin
   duplicados. Las entregas que llegaron por correo van en otra carpeta, también fuera, con el grupo en el
   nombre del archivo ("S101G6 Tarea 3.pdf").
2. **La lista de clase.** En el curso: **Participantes (Participants)**, filtre por el rol Estudiante,
   muestre todos y, al final de la tabla, **Descargar datos de la tabla como (Download table data as)** →
   **Valores separados por comas (.csv)**. Guárdelo como `estudiantes/roster.csv`. Debe tener las
   columnas Nombre, Apellido(s) y Grupos, y a todos los estudiantes cuyas tareas corrige.

Al final, para devolver las notas, hacen falta otras dos (la IA se las recordará):

3. **La hoja de calificaciones.** En la configuración de la tarea, active **Hoja de calificaciones fuera
   de línea (Offline grading worksheet)** y, como tipo de retroalimentación, **Archivos de
   retroalimentación (Feedback files)**. Luego: **Ver todos los envíos** → **Acción de calificación** →
   **Descargar hoja de calificaciones (Download grading worksheet)**. Guárdela como
   `estudiantes/hoja_calificaciones.csv`. Compruebe que la calificación máxima es la de su rúbrica
   (normalmente 10).
4. **Los números de grupo de Moodle** (solo en tareas por grupos). Moodle identifica cada grupo con un
   número interno que no aparece en la lista de clase. En **Participantes → Grupos (Participants →
   Groups)**, abra la consola del navegador (en Chrome: Opción+Comando+J en Mac, Ctrl+Mayús+J en
   Windows; la primera vez, escriba `allow pasting`), pegue esta línea y pulse Intro:

   ```
   [...document.querySelectorAll('#groups option')].map(o => o.value + ',' + o.text).join('\n')
   ```

   Copie el resultado en un archivo `grupos_moodle.txt` en la carpeta de la tarea. Nunca deduzca un
   número a partir de los demás: un número equivocado manda el PDF de un grupo a otro.

Los grupos tienen que llamarse como `S101 G1` (seminario y número de grupo). Si en su curso se llaman de
otra forma (101A, por ejemplo), la IA tiene un programa que los convierte; dígaselo al empezar.

## 5. Las reglas generales: `politicas.md`

Antes del piloto, rellene `politicas.md` con lo que ha decidido el profesor. Es un formulario: cada línea
que termina en dos puntos espera una respuesta. Si algo no está decidido, escriba "sin decidir" y la IA
volverá a preguntar. La IA aplica estas reglas; nunca las decide ella.

| Sección | Qué se decide |
|---|---|
| Late work | Plazo, margen de gracia, penalización (los programas aplican la mitad de la nota) y quién excusa un retraso |
| Submissions by e-mail | Si se aceptan entregas por correo y cómo se identifica el grupo |
| Students without a group | Qué hacer con un estudiante sin grupo o en dos |
| Copying and use of AI | Qué cuesta una copia parcial, un copia y pega evidente de una IA y una sospecha de uso de IA; quién decide; el mensaje que leen los estudiantes |
| Comments students read | Cómo dirigirse al grupo (ustedes, vosotros, tú, usted), el tono, la extensión, qué palabras no usar, si el comentario puede dar la respuesta correcta |
| General grading rules | Errores arrastrados, resultados sin justificar, redondeo y unidades, gráficos, respuestas ilegibles, puntos parciales |
| Groups named with letters | Si los grupos se llaman con letras y cómo convertirlos |
| Solo para esta carpeta | El idioma de los comentarios y el mensaje estándar sobre IA |

Los títulos de las secciones están en inglés, pero las respuestas pueden ir en castellano. La IA usa
estas respuestas para redactar la rúbrica (cómo se escriben los comentarios, qué errores cuestan
puntos), así que ahorran tiempo en el piloto.

## 6. Empezar la corrección

1. Abra la aplicación de Claude, pestaña **Code**, y empiece una sesión **local** eligiendo la carpeta de
   la tarea (`PS3`). Tiene que ser esa carpeta, no la de arriba: las reglas de privacidad solo se cargan
   desde la carpeta donde empieza la sesión. No use una sesión en la nube ni un chat normal con la carpeta
   adjunta.
2. Escriba: **Sigue GRADING_GUIDE.md. Usa ~/correccion-venv/bin/python para todos los comandos.** (La
   segunda frase le dice qué Python tiene PyMuPDF; en Windows, ponga la ruta de la sección 2.)
3. La IA ejecuta un programa de arranque y le contesta con:
   - un recordatorio de que lo primero es un piloto de 8 a 10 copias;
   - la lista de archivos que faltan, con cómo bajar cada uno de Moodle;
   - los puntos de `politicas.md` que siguen en blanco.

   Conteste a lo que pida, o diga "después" para lo que puede esperar.
4. Antes de tocar las entregas le pregunta si quiere **anonimizar** las copias o no (sección 7.1).
5. Cuando quiera parar, pare. Para seguir otro día, abra una sesión nueva en la misma carpeta y escriba:
   **Sigue GRADING_GUIDE.md y continúa en el paso N** (el número del paso donde se quedó). La IA mira
   primero cómo está la carpeta.

**Los permisos.** Claude Code le pedirá permiso antes de ejecutar cada programa. Las órdenes normales se
parecen a `python3 -I tools/lectura.py . lectura`: puede permitirlas. Si alguna vez la IA pide abrir,
listar o buscar dentro de `entregas/`, `estudiantes/` o `final/`, diga que no: solo los programas de
`tools/` pueden leer esas carpetas, y solo muestran códigos, grupos y recuentos. La configuración de la
carpeta ya bloquea esos accesos, pero conviene saberlo.

Puede escribirle a la IA en castellano, como a un colega: "corrige solo los seminarios S101 y S102",
"el ejercicio 3 no cuenta", "explícame esta duda".

## 7. Cómo funciona, paso a paso

La IA sigue nueve pasos. Los que dicen **usted** necesitan su decisión; la IA no avanza sin ella.

| Paso | Qué pasa | Qué hace usted |
|---|---|---|
| 0. Arranque | Comprueba qué archivos hay y qué falta | Da los archivos y rellena `politicas.md` |
| 1. Importar | Trae las entregas de Moodle y del correo a `entregas/`, sin duplicados | Nada, salvo decir dónde están |
| 2. Codificar | Da a cada entrega un código y su grupo; anonimiza si usted lo eligió | Elige si anonimizar; completa los grupos que no se pudieron averiguar |
| 3. Rúbrica | Redacta la rúbrica y un informe sobre los criterios (qué es ambiguo, qué es costoso de corregir) | Revisa y aprueba la rúbrica |
| 4. Piloto | Corrige 8 a 10 copias variadas y le enseña las dudas | Decide cada duda; ajusta los comentarios; aprueba el piloto |
| 5. Primera pasada | Corrige el resto, un corrector por copia, por tandas | Nada (puede tardar) |
| 6. Revisión y segunda pasada | Le pasa las dudas en tablas; aplica sus decisiones | Contesta las tablas |
| 7. Revisión final | Propone qué hacer con las posibles copias y usos de IA; elige copias al azar para que las mire | Confirma o rechaza cada propuesta |
| 8. Devolución | Prepara la hoja de calificaciones y los ZIP para Moodle, y lo comprueba todo | Sube los archivos a Moodle |

### 7.1. Anonimizar o no

Es la primera decisión, y se toma una vez por tarea.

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
costará corregir (gráficos, letra manuscrita). Usted revisa la rúbrica y la corrige donde haga falta.

### 7.3. El piloto

La IA elige 8 a 10 copias que cubren lo que va a traer la clase y las corrige. Le enseña cada duda y cada
caso que la rúbrica no preveía. Usted decide, y sus decisiones se guardan como reglas generales en
`correccion/decisiones.md` ("en el apartado 2b se juzga con los números del propio grupo"), no como notas
sueltas. Después del piloto, la rúbrica queda congelada: un cambio posterior es una regla nueva, con
fecha, que se aplica a todos.

### 7.4. La primera pasada

Cada copia la corrige un corrector distinto, que empieza de cero y solo ve esa copia. Además, unos
programas comprueban tres cosas: que las cifras esperadas aparecen en las copias, que ningún corrector se
saltó un apartado, y qué copias se parecen entre sí o a la solución, o tienen rastros de IA. Si la sesión
se interrumpe, la siguiente continúa donde se quedó.

### 7.5. La revisión de dudas

Las dudas le llegan en tablas (archivos .csv que se abren con Excel o LibreOffice), nunca por el chat:

1. **Por casos.** `correccion/revision/casos.csv` agrupa las dudas iguales: mismo apartado, mismo tipo de
   duda, misma propuesta. En la columna `decision` escriba `ok` (acepta la propuesta), una nota (`0,5`),
   `full`, `half` o `none`, o `copia` para decidir ese caso copia por copia. Si cambia la propuesta,
   escriba en `regla` la regla general, tal como debería aplicarla un corrector.
2. **Copia por copia.** Lo que quede llega en una tabla con una fila por duda, que se rellena igual.

Guarde la tabla y dígale a la IA que la aplique. Un programa comprueba cada fila contra la rúbrica antes
de cambiar nada y guarda una copia de seguridad. Si hace falta, la IA hace una segunda pasada que aplica
las reglas nuevas a las copias ya corregidas; si no, se la salta.

Con varios TAs, cada uno recibe la tabla de sus seminarios (`correccion/tas.csv` dice quién lleva cada
uno).

### 7.6. Copias y uso de IA

La IA no acusa a nadie. Revisa las señales de los programas y las páginas, y propone, grupo por grupo,
una de tres cosas: `COPIA` (copiado de otro grupo o de una solución), `COPIA_IA` (copia y pega evidente
de una IA) o `AVISO_IA` (sospecha de uso de IA; solo una nota, sin perder puntos). Cada TA confirma (`ok`)
o rechaza (`no`) cada propuesta en una tabla. Lo que cuesta cada caso es lo que dice `politicas.md`. El
estudiante solo lee el mensaje estándar de `politicas.md`, nada más.

### 7.7. Opciones que puede pedir

- No anonimizar, o anonimizar (7.1).
- Saltarse la segunda pasada si sus decisiones no cambian notas ya puestas.
- Corregir solo unos seminarios, o unas copias.
- Comparar con las copias de otro profesor de la misma tarea, si cada uno tiene su carpeta.
- Penalizar entregas tardías con la mitad de la nota (`correccion/tardias.csv`).
- Escribir las notas en otra escala si la tarea de Moodle no es sobre 10 (por ejemplo, sobre 100).
- Tareas individuales en lugar de por grupos (formato todavía no probado en Moodle).

## 8. El resultado

Al terminar, la carpeta tiene:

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
No suba nada mientras haya un FAIL.

`final/` y `estudiantes/` tienen los nombres de los estudiantes. Puede abrirlas usted; la IA no.

## 9. Subirlo a Moodle

En la tarea de Moodle, **Ver todos los envíos** → **Acción de calificación**, en este orden:

1. **Las notas.** **Subir hoja de calificaciones (Upload grading worksheet)**, con el archivo
   `final/moodle/calificaciones.csv`. Marque **Permitir actualizar los registros que han sido
   modificados más recientemente en Moodle que en la hoja de cálculo (Allow updating records that have
   been modified more recently in Moodle than in the spreadsheet)**. Sin esa casilla, Moodle se salta a
   muchos estudiantes sin avisar. La vista previa debe mostrar solo a los estudiantes de sus grupos.
2. **El ZIP de prueba.** **Subir múltiples archivos de retroalimentación en un ZIP (Upload multiple
   feedback files in a zip)**, con `retroalimentacion_prueba.zip`. Antes de guardar, Moodle muestra
   quién recibe cada archivo: compruebe que son los estudiantes del grupo de prueba.
3. **El resto de ZIP**, uno tras otro.
4. **La comprobación.** En **Ver todos los envíos**, mire que cada estudiante corregido tiene su nota y
   su archivo.

Subir dos veces el mismo archivo no hace daño.

## 10. Probar primero con la tarea de ejemplo

La carpeta `ejemplo/` trae una tarea inventada (un mercado con un impuesto), con cuatro entregas ficticias,
una lista de clase y una hoja de Moodle inventadas. Todo es inventado: no hay datos reales. Hay dos
formas de probarla:

- **Sin IA, en un minuto.** Un programa monta una carpeta de prueba y ejecuta todos los pasos con
  respuestas de corrector simuladas. En Terminal, dentro de la carpeta del paquete:

  ```bash
  ~/correccion-venv/bin/python -I ejemplo/probar.py
  ```

  Al final dice dónde está la carpeta de prueba, para que mire las notas, los PDF comentados y los
  archivos para Moodle.
- **Con la IA de verdad.** Añadiendo `--solo-preparar` a esa orden, la carpeta queda lista justo antes
  de corregir. Abra Claude Code en esa carpeta y escriba lo mismo que en la sección 6. Corregir las
  cuatro copias cuesta poco y enseña cómo son las preguntas, las tablas y los permisos.

`ejemplo/README.md` lo explica con más detalle.

## 11. Si algo sale mal

- **La IA dice que falta un archivo.** Revise el nombre exacto y la carpeta (sección 3).
- **La sesión se cortó.** Abra una nueva en la misma carpeta: "Sigue GRADING_GUIDE.md y continúa en el
  paso N". Las correcciones hechas no se pierden.
- **Se acabó el límite de uso de su cuenta.** Espere y continúe; la IA retoma las copias que faltan.
- **Un grupo no aparece o sale con el grupo equivocado.** Corríjalo en `anonimizadas/grupos.csv`,
  escribiendo en la columna `fuente` cómo lo sabe ("a mano: Moodle, 5 nov"), nunca un nombre.
- **No está de acuerdo con una nota.** Dígaselo a la IA en la revisión de dudas; la decisión queda escrita
  como regla y se aplica a todas las copias con el mismo caso.

## 12. Privacidad y límites

- La IA nunca abre `entregas/`, `estudiantes/` ni `final/`. Lo dicen las reglas de la carpeta, y Claude
  Code lo bloquea con `.claude/settings.json`, pero solo si la sesión empieza en la carpeta de la tarea.
- Las copias codificadas se envían al proveedor del modelo (Anthropic) para corregirlas. Sin anonimizar,
  llevan los nombres que los estudiantes escribieron en ellas. Consulte las normas de su universidad antes
  de usarlo con entregas reales.
- Los correctores se equivocan, sobre todo con gráficos y letra manuscrita. Por eso existen el piloto, las
  tablas de dudas y su revisión.
- Las señales de copia y de IA son pistas, no pruebas.
- Solo se ha probado con Claude Code y con Moodle en castellano.
