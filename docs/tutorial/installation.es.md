# Instalar la suite en Windows, paso a paso

*[Version française](installation.fr.md) · [English version](installation.en.md) · [Mac y Linux](installation.mac-linux.es.md)*

Esta página le lleva de cero a su primer vuelo dibujado en el mapa. **No necesita ninguna cuenta**, **ninguna
contraseña**, y **no escribe ningún comando**: como mucho pulsa la tecla **Intro**, a veces después de una **letra**, cuando una ventana negra le hace una pregunta. Estas preguntas terminan con dos letras entre corchetes, como `[S/n]`: **la letra en mayúscula es la respuesta que da la tecla Intro sola**. Cada paso es una sola cosa que hacer. Después, la página
dice qué debe ver y qué hacer si no lo ve.

Algunos pasos obligan a esperar. La página dice qué verá mientras espera. No da ninguna duración: el tiempo depende de su
ordenador y de su conexión a Internet, y nadie lo ha medido todavía.

## Qué necesita

- Un ordenador con **Windows 10 o Windows 11**. (Con Mac o Linux, lea mejor
  [esta página](installation.mac-linux.es.md).)
- Un **navegador**. Un navegador es el programa que sirve para visitar sitios web: Chrome, Edge, Firefox… La suite se
  abre en él. Probado con Chrome y Edge.
- Una **conexión a Internet**.
- Puede parar después de cualquier paso y volver más tarde, salvo en medio de una espera.

**Una sola cuenta a la vez.** La aplicación está hecha para un equipo en el que una sola cuenta a la vez hace funcionar la suite: mientras funciona, cualquier otra cuenta de la máquina puede alcanzar su dirección local (127.0.0.1) y leer o modificar lo que sirve. No es una separación entre cuentas.

## Paso 1. Descargar el archivo

Abra [la página de descarga del proyecto](https://github.com/woyczek/flight_planner/releases): la versión más reciente está arriba de la
página. Busque en ella el archivo cuyo nombre empieza por `xplane-web-suite-` y termina en `.zip` (entre los dos, el número
de la versión). Haga clic en él. Su navegador
lo guarda, casi siempre en la carpeta **Descargas** (una carpeta es un lugar donde los archivos se guardan juntos).

Un archivo `.zip` es una carpeta aplastada en un solo archivo, como la ropa prensada en una bolsa.

**Coja este archivo, no los dos que se llaman «Source code».** La página también lista «Source code (zip)» y «Source code
(tar.gz)»: no son la suite y no arrancarán.
El archivo correcto termina en `.zip`, sin nada detrás: los demás archivos de la página (los que terminan en `.sha256` o
en `.txt`, y aquel cuyo nombre empieza por `dispos-module-`) no le sirven. Si la lista de archivos está plegada, haga
clic en **Assets**.

**Debe ver** el archivo en la lista de descargas de su navegador. Si su navegador pregunta si debe conservarlo,
consérvelo. Si no lo encuentra: abra el **Explorador de archivos** (el icono de carpeta de la barra de la parte inferior
de la pantalla), después **Descargas** en la columna de la izquierda.

## Paso 2. Descomprimir el archivo

«Descomprimir» quiere decir sacar la carpeta de su bolsa. En **Descargas**, haga **clic con el botón derecho** en el
archivo zip (un clic con el botón derecho del ratón), elija **Extraer todo…** y haga clic en **Extraer**.

**Debe ver** cómo se abre sola una carpeta nueva llamada `xplane-web-suite-…`, con archivos y carpetas
dentro. **Debe ver el archivo `lancer` en esta ventana.** Si solo ve una carpeta (del mismo nombre),
ábrala: está dentro.

Si solo ve el archivo zip y una ventana que parece una carpeta pero todavía se llama «Carpeta comprimida (en zip)», ha
abierto la bolsa sin sacar nada: vuelva atrás y elija **Extraer todo…**. No arranque nada desde el interior de la bolsa:
el lanzador del paso siguiente no encontraría sus otros archivos.

## Paso 3. Arrancar el lanzador

El **lanzador** es el programita que arranca la suite por usted. En la carpeta que acaba de abrir, busque el archivo
llamado `lancer` (Windows puede ocultar su final `.cmd`; su tipo dice «Script de comandos de Windows»). Haga **doble
clic** en él (dos clics rápidos con el botón izquierdo).

**Debe ver** una ventana negra con texto blanco (pase al paso 5) o una ventana de Windows que hace una pregunta (pase al
paso 4).

Si no pasa nada al cabo de unos segundos, haga doble clic una sola vez más: dos ventanas negras se estorbarían.

## Paso 4. Responder a Windows, si pregunta

Su archivo viene de Internet, así que Windows puede preguntar si confía en él. Es Windows cuidando de usted. El archivo
es el que descargó en el paso 1.

- Si una ventana dice que Windows **protegió su PC**: haga clic en **Más información** y después en **Ejecutar de todas
  formas**.
- Si una ventana pregunta si quiere abrir o ejecutar este archivo: haga clic en **Abrir** o **Ejecutar**.
- Si ninguna ventana pregunta nada, pase al paso 5.

No hemos anotado las palabras exactas en cada versión de Windows. Si su ventana dice otra cosa, díganos qué dice.

## Paso 5. Responder a la ventana negra, si pregunta

La ventana negra muestra líneas de texto blanco: es el lanzador trabajando. En dos casos, **se detiene y le hace una
pregunta**, antes de instalar nada. Si no hace ninguna, pase al paso 6. Esto es lo que debe responder:

- **Python** (la pregunta habla de Python y de winget): pulse **Intro**. La suite lo necesita.
- **Lectura de PDF** (la pregunta habla de las cartas PDF): pulse **Intro** si quiere ver las cartas de los aeródromos
  en el Mapa. Si no, escriba **n** y pulse Intro.

A una ventana negra no se le hace clic: se le responde con el teclado. La pregunta termina con `[S/n]`: la tecla **Intro** sola quiere decir **sí**. Para rechazar, escriba **n** y pulse Intro. Para leer antes qué se instalaría y de dónde vendría, escriba **d** y pulse Intro: la ventana lo dice y vuelve a hacer la pregunta. Si no responde en dos minutos, no se instala nada.

**Si su ordenador no tiene Python.** La suite necesita un programa llamado Python (es el lenguaje en el que está escrita la suite). Si falta, la ventana escribe «Falta Python en este equipo, o es demasiado antiguo: la suite lo necesita.» y después la pregunta «Instalarlo ahora con winget (Microsoft)? [S/n]  (d: detalles)». Escribe la frase y la pregunta cuatro veces, una por idioma: lea las de su idioma. Si pulsa Intro, Windows instala Python por usted, solo para su cuenta. El comando acepta entonces por usted los acuerdos de Microsoft y del paquete: escriba **d** para leerlo antes de responder.

**Para la lectura de PDF.** Si faltan los programitas que leen los archivos PDF, la ventana escribe «Faltan bibliotecas de Python para leer las cartas PDF (VAC, procedimientos).» (una carta VAC es la carta de aproximación visual de un aeródromo, un archivo PDF) y después hace la pregunta «¿Instalarlas ahora? [S/n]   (d: detalles)». Si pulsa Intro, dice qué instala y de dónde viene (PyPI, la tienda pública de programas Python) y lo instala. Si responde **n**, escribe «No se instala nada. Más tarde: lance installer_bibliotheques.»; si no responde, «Sin respuesta: no se instala nada.». En ambos casos, la propuesta no se repite: la segunda parte de esta página le permite instalar la lectura de PDF más tarde.

**Debe ver**, después de su respuesta, líneas que se desplazan. Si la ventana acaba con un
error en lugar de continuar, copie lo que dice y díganoslo.

> **Si respondió que no para Python.** La ventana escribe «No se instalo nada.», y después dónde tomar Python usted
> mismo (python.org). En esa página, haga clic en **Download Python**, abra el archivo que se descarga, **marque la
> casilla «Add python.exe to PATH»** de abajo de la primera ventana de su instalador, haga clic en **Install Now** y
> vuelva a empezar en el paso 3.

## Paso 6. Esperar y dejar abierta la ventana negra

No haga nada. Deje pasar las líneas: están escritas en francés, y la página que va a usar sigue el idioma de su
navegador. Si Python acaba de instalarse, pasan muchas líneas durante un rato: es normal. El lanzador no pide ninguna
contraseña.

**Cerrar esta ventana negra detiene la suite.** Puede hacer clic en otra ventana o minimizar esta (el botón «–» arriba a
la derecha), pero no la cierre mientras use la suite. Otra forma de detenerla, sin tocar esta ventana: en la suite, abra
**Ajustes**, luego **Administración**, luego **Detener la suite**; haga clic en el botón **Detener la suite** y
confirme.

**Debe ver**, al final de las líneas, «Suite servie sur http://127.0.0.1:8000/» y después «Laissez cette fenêtre ouverte
pendant l'utilisation». La suite está en marcha. Estas dos líneas se escriben solo en francés: las dejamos tal cual.

## Paso 7. Encontrar la primera página

Su navegador se abre solo en una página de su propio ordenador, cuya dirección empieza por
`http://127.0.0.1:8000/frame/`. Nada sale de su ordenador para mostrarla.

**Debe ver** una tarjetita colocada sobre la página, que dice «Bienvenido a Piloto» y, arriba a la derecha, «Tarjeta 1
de 3». Tiene un menú «Idioma» (el de su navegador ya está elegido), tres frases cortas y dos botones: **Omitir** y
**Siguiente**. Para cambiar de idioma, elíjalo en el menú: la página se recarga en ese idioma, en la misma tarjeta.
Cuando el idioma le convenga, haga clic en **Siguiente**.

![La primera tarjeta del primer inicio: el idioma, tres líneas, dos botones](img/install_07_card1.es.png)

Si no se abrió ningún navegador: tome la dirección escrita después de «Suite servie sur» en la ventana negra, escríbala en
la barra de arriba de su navegador y añada `frame/` al final. El número después de los dos puntos puede no ser 8000: si
otro programa ya lo usa, el lanzador toma el siguiente número libre (8001, 8002…) y lo escribe en la ventana negra.

Si hace clic en **Omitir**, la tarjeta se va y la página queda libre: el botón «?» de arriba de la página la vuelve a
abrir más tarde («Volver a ver el tutorial»).

## Paso 8. Dar su trigrama

Aparece la tarjeta «Su trigrama» («Tarjeta 2 de 3»). Un **trigrama** es el pequeño código de tres letras que le
representa (el suyo, o el que le han dado, por ejemplo `ABC`). Escríbalo en el campo «Trigrama» y haga clic en
**Siguiente**.

**Debe ver** bajo el campo: «Tres letras que firman sus documentos. Sin él se quedan en este dispositivo. Puede
indicarlo más tarde: ⚙ Ajustes › Identidad.» ¿Todavía no tiene trigrama? Deje el campo vacío y haga clic en
**Siguiente**: no se pierde nada. Si la tarjeta dice «De dos a cinco letras o cifras.», lo que escribió no tiene la
forma correcta: escríbalo de nuevo.

![La segunda tarjeta: el campo del trigrama, rellenado con ABC](img/install_08_card2.es.png)

## Paso 9. Elegir su aeródromo habitual y luego «Preparar un vuelo»

La tarjeta «Su aeródromo habitual» («Tarjeta 3 de 3») dice: «Los aeródromos y una lista de aeronaves ya están, sin
cuenta: escriba un código o un nombre y elija en la lista.» En el campo «Aeródromo habitual», escriba el **código OACI**
del aeródromo del que sale con más frecuencia (cuatro letras, por ejemplo `LFRN`) y pulse la tecla **Tab** para salir del campo. También puede escribir su nombre (`Rennes`) y después **hacer clic en la línea** que lo acompaña en la lista.

**Debe ver** bajo el campo el nombre del aeródromo que ha elegido y después una frase que dice lo que está
pasando: «Los datos de … se están descargando desde … y luego se preparan en segundo plano, sin cuenta.» Dice dónde va la
suite a buscar los datos de ese país (sus aeródromos, sus espacios aéreos, sus radioayudas): en sitios públicos, sin
cuenta. La preparación arranca sola, en cuanto se elige el aeródromo: no tiene nada más que lanzar. Para este tutorial, dé un aeródromo: es el que dice
qué país preparar.

![La tercera tarjeta: el aeródromo LFRN elegido, con la frase sobre los datos de su país](img/install_09_card3.es.png)

Haga clic en **Preparar un vuelo**. La tarjeta se va y la página se abre en **Piloto › Combustible**.

Si la línea bajo el campo dice «Aeródromo desconocido: elíjalo en la lista.», lo que escribió no es un aeródromo de la
lista: haga clic en una de las líneas propuestas.

> **Punto de etapa: la suite está abierta.** Si para aquí, no se pierde nada: está en la página «Combustible y nivel»,
> lista para recibir un vuelo.

## Paso 10. Elegir su aeronave

**No tiene nada que construir antes de preparar un vuelo.** Los aeródromos del mundo, una lista de aeronaves y fichas
de ejemplo vienen con la suite, y el plan de combustible funciona enseguida. La **base aeronáutica** (espacios aéreos,
aerovías y radioayudas) se completa después con sus vuelos: cuanto más usa la suite, más completa está.

Arriba de la página Combustible, el bloque de la base aeronáutica dice «Base aeronáutica en construcción…», con un botón
**Detener**: es la preparación que acaba de lanzar; no tiene nada que hacer, no haga clic en **Detener**. El bloque dice
después «Base aeronáutica en construcción: … de … países…» (el primer número es el de los países ya hechos). La suite
prepara los datos de su país **en segundo plano**: continúe, los pasos 10 a 15 no la necesitan.

Si omitió la tarjeta 3, el bloque dice «Base aeronáutica aún no construida en este equipo.» y ofrece **Indicar mi
aeródromo habitual**: haga clic en él, elija su aeródromo y vuelva aquí. Si su aeródromo está indicado pero la
preparación no pudo arrancar, el bloque ofrece **Actualizar mi base**: haga clic en él. Si dice «La base no se
construyó: no hay red.» o «La actualización de la base no se completó.», suele ser por falta de conexión a Internet:
haga clic en **Reintentar** cuando vuelva; el resto de esta página se sigue sin la base.

Bajo «Vuelo», la línea bajo el campo **Aeronave** dice «Ninguna aeronave: búsquela.» Haga clic en el campo (dice «Ficha,
matrícula, indicativo o tipo»), escriba `C172` y haga clic en la línea «C172 — Cessna 172S Skyhawk SP · ejemplo». Es una
**ficha de ejemplo**: se entrega con la suite, no tiene nada que descargar ni que construir.

**Debe ver** la línea «Ninguna aeronave: búsquela.» sustituida por la palabra «ejemplo» bajo su aeronave. La lista
propone también «C172 — Cessna 172 Skyhawk · tipo publicado»: es una estimación, no una ficha; tome la línea «ejemplo».
Con la suite se entregan otras fichas de ejemplo (un Airbus A319, un Robin DR400, un helicóptero H145…).

![El campo de la aeronave con la ficha de ejemplo C172 elegida](img/install_10_aircraft.es.png)

## Paso 11. Escribir los dos aeródromos

En **Salida**, escriba las cuatro letras del aeródromo que deja, por ejemplo `LFRN`. En **Llegada**, escriba el
aeródromo al que va, por ejemplo `LFRS`.

**Debe ver** que los dos campos conservan sus letras cuando hace clic en otro sitio. Si un aeródromo es desconocido para
la suite, el paso siguiente no puede medir la ruta: compruebe las letras.

## Paso 12. Escribir un nivel y luego hacer clic en «Siguiente · Ruta»

En **Nivel (FL)**, escriba un nivel de vuelo: la altura a la que vuela, en centenares de pies. Para una aeronave ligera,
`060` es un buen primer intento. Haga clic después en **Siguiente · Ruta**.

Si su ventana es muy ancha, las cinco partes del vuelo se muestran en una sola página y no hay botón **Siguiente**:
rellénelas de arriba abajo y salte los clics en «Siguiente» de los pasos 12 a 15.

**Debe ver** el paso **Ruta**: un campo llamado «Ruta (puntos, aerovías, niveles: LFBO/32L TOU UN460 NTS/F280 LFRN/28)»,
ya rellenado por la suite con `LFRN LFRS` (en cuanto se conocen la salida y la llegada), y tres botones **apagados**: **Auto**,
**Calcular A → B** y **Comprobar**. Siguen apagados mientras la base aeronáutica no esté construida (el bloque de la parte
superior de la página lo dice) y se encienden solos después: no intente pulsarlos. Una ruta calculada se toma más tarde
(véase «Para ir más lejos»).

## Paso 13. Leer la ruta directa y luego hacer clic en «Siguiente · Meteorología»

No hay nada que escribir. Sin ruta calculada, la suite cuenta el vuelo en línea recta de un aeródromo al otro: bajo **Auto**,
la página dice «Sin base, el vuelo se cuenta en línea recta de LFRN a LFRS.» Es una ruta **directa**.

**Debe ver** bajo el campo la línea «55 NM · derrota verdadera 175° · según la ruta» (esas cifras son las de LFRN a
LFRS; las suyas dependen de sus aeródromos) y el pliegue **Puntos (2)**. Haga clic después en **Siguiente · Meteorología**.

## Paso 14. Marcar la meteorología real y luego hacer clic en «Siguiente · Resultado»

En el paso **Meteorología**, con su conexión a Internet, marque **Meteorología real: viento a lo largo de la ruta**: los
campos del viento toman el viento previsto en su nivel. Haga clic después en **Siguiente · Resultado**.

**Debe ver** los campos del viento rellenos y, debajo, una línea por aeródromo del trayecto (su viento en la pista, su
techo, su visibilidad). Si no se rellena nada, no tiene conexión a Internet: escriba usted mismo un viento en los
campos, o continúe. Sin conexión, la línea de cada aeródromo dice «sin METAR ni TAF».

## Paso 15. Leer su resultado y luego hacer clic en «Siguiente · Salida»

El paso **Resultado** es su plan de combustible: el combustible que hay que embarcar, la duración del vuelo y dónde
empezar el descenso.

**Debe ver** un dibujo (el combustible en trazo continuo y el tiempo a trazos, para cada nivel, un punto verde marca el
más económico) y, abajo en la pantalla, una barra con el combustible en calzos, el combustible del trayecto, la
duración del vuelo y dónde empieza el descenso. Léala y haga clic en **Siguiente · Salida**.

## Paso 16. Hacer clic en «Iniciar el vuelo»

El último paso da un resumen en una sola ficha. Haga clic en **Iniciar el vuelo**.

**Debe ver cómo se abre el Mapa sobre su ruta directa.** Lo que el Mapa muestra alrededor depende de la construcción
de los datos de su país (paso 9), que puede haber terminado o no:

- **Si ha terminado** (el bloque dice «Base aeronáutica al día…»), el Mapa muestra los espacios aéreos, los aeródromos y
  las radioayudas: es su primer mapa.
- **Si no ha terminado**, el Mapa solo muestra su ruta. Su bloque de datos dice «Base aeronáutica en construcción…» (o
  «Base aeronáutica aún no construida en este equipo.» si omitió la tarjeta 3) y, debajo: «El mapa
  solo muestra la ruta.» Espere a que acabe la construcción; no tiene nada que rehacer para su vuelo.

La primera parte ha terminado; la segunda, más abajo, añade las cartas de los aeródromos, y «Para ir más lejos» habla
de las rutas calculadas.

## Segunda parte: ver las cartas de sus aeródromos

Para ver en el Mapa las **cartas** de los aeródromos (la VAC, carta de aproximación visual, que es un archivo PDF), la
suite necesita los programitas que leen los PDF. Si aceptó en el paso 5, ya están ahí: pase al paso 21. Si
no, esta parte los instala.

## Paso 17. Abrir la carpeta de la suite y hacer doble clic en «installer_bibliotheques»

En el **Explorador de archivos**, abra la carpeta de la suite (la del paso 3) y haga doble clic en el archivo
**`installer_bibliotheques.cmd`**.

**Debe ver** que se abre una ventana negra. Windows no pide la contraseña del administrador. La ventana escribe dónde está Python y luego hace una pregunta: es el paso 18. Si la ventana
dice que no encuentra Python, haga primero doble clic en `lancer.cmd` (propone instalarlo) y vuelva a este paso.

## Paso 18. Responder a la pregunta: pulsar Intro

La ventana negra escribe «Faltan bibliotecas de Python para leer las cartas PDF (VAC, procedimientos).» y luego hace la pregunta «¿Instalarlas ahora? [S/n]   (d: detalles)»: la misma que en el paso 5. Esta pregunta es **su acuerdo** para la descarga: no se descarga nada antes de que diga que sí. Pulse **Intro**.

Para leer antes la lista de los paquetes y de dónde vienen, escriba **d** y pulse Intro: la ventana lo dice y vuelve a hacer la pregunta. Para rechazar, escriba **n** y pulse Intro.

**Debe ver**, cuando haya pulsado Intro, la línea «Grupo «lectura de PDF»» seguida de la lista de los paquetes, una línea que dice que los paquetes vienen de `https://pypi.org/simple` (PyPI, la tienda pública de programas Python) y después líneas que se desplazan.

## Paso 19. Esperar «listo»

La ventana muestra ahora el trabajo del instalador, con líneas como «Downloading…» y luego «Successfully
installed…». **Espere a que la ventana escriba que el grupo «lectura de PDF» está listo.** Después enumera las
versiones que ve.

Si, con Python 3.11 o 3.12, la ventana hace una **segunda pregunta**, sobre el grupo «OCR», no sirve para ver las cartas, y termina con `[s/N]`: pulse solo **Intro**, lo que responde que no.

**Debe ver** la línea «Grupo «lectura de PDF»: listo.» y después la frase «Si el lanzador ya está en marcha, cierre su
ventana y vuelva a lanzarlo (lancer.cmd en Windows, lancer.command en macOS): lee las versiones al abrir la página.» Lo
que la ventana dice del OCR no cuenta para este tutorial. Si la ventana acaba con un error, copie lo que dice y
díganoslo.

## Paso 20. Pulsar una tecla y volver a iniciar la suite

Abajo en la ventana negra, «Presione una tecla para continuar . . .»: pulse una tecla y la ventana se cierra. Cierre
ahora la **primera** ventana negra, la de la suite (la que dejó abierta desde el paso 6). Haga después doble clic de
nuevo en **`lancer.cmd`**.

**Debe ver** que la suite se abre de nuevo en su navegador, en la página que había dejado.

## Paso 21. Abrir la carta de su aeródromo de salida

En el Mapa, en el panel de su vuelo, busque **Cartas del vuelo**. Abra el pliegue **Salida**: la carta VAC del
aeródromo es la primera línea. Haga clic en su título.

**Debe ver** que la carta se abre en una pestaña nueva de su navegador. Si el panel dice «Cartas VAC aún no en este
equipo: abra una y el lanzador la guarda.», es lo que acaba de hacer: la suite guarda la carta para la próxima vez.
Vuelva a la pestaña de la suite.

Si no hay ninguna línea de cartas para su aeródromo, la suite no tiene ninguna carta para él: díganos cuál.

## Paso 22. Hacer clic en «Superponer»

Tras un momento, el lanzador ha leído la carta y ha encontrado dónde se coloca sobre la Tierra. La línea de la carta
muestra entonces un botón **Superponer** (dos cuadrados, uno sobre otro). Haga clic en él.

**Debe ver** la carta colocada sobre el mapa del mundo, en el sitio correcto, con un control deslizante para su
opacidad. Una carta calada por la propia suite lleva las palabras «georreferenciación automática, por verificar»:
compruebe que la pista de la carta está sobre la pista del Mapa. **Esa es su carta en el Mapa.** Ha terminado.

![Una carta puesta sobre el mapa. El dibujo amarillo es una carta de ejemplo inventada: en su caso, será la carta real de su aeródromo.](img/install_22_laid.es.png)

Si el botón **Superponer** no aparece, la línea dice el motivo con palabras: siga lo que dice.

## Para ir más lejos

- **Rutas calculadas** (una ruta que sigue las rutas aéreas publicadas, en lugar de una línea recta): piden más datos,
  que la suite no toma sola. Al final de la construcción de los datos de su país, el bloque de la base (arriba de
  **Combustible**, y en el **Mapa**) los enumera bajo «Queda por tomar a mano»: cada línea dice cuáles son y cómo
  tomarlos. Sin ellas, las partes anteriores de esta página quedan como están.
- **Una ficha a mano para una aeronave**, con las cifras de su manual de vuelo: se crea en Mantenimiento › Fichas, en el
  nivel Habitual (⚙ Ajustes).
- **Más tipos de aeronave**, para una aeronave que falta en la lista incluida: Mantenimiento › Datos, grupo «Aeronaves»,
  en el nivel Completo (⚙ Ajustes). La suite descarga entonces su descripción desde estos sitios, y solo desde ellos:
  doc8643.icao.int, cfapps.icao.int, learningzone.eurocontrol.int, www.wikidata.org, en.wikipedia.org, www.simbrief.com, airframedb.com, www.aviationfanatic.com.
  Se presenta con su nombre real y solo envía el tipo de aeronave buscado.
- **Las cartas en PDF** (cartas VAC y eAIP, planos de tierra, procedimientos), **adjuntar un repositorio**,
  **notificar un defecto**, **los sitios que contacta la suite** y **apagar la meteorología al arrancar**:
  el apartado 9 del archivo `INSTALL.md`, en la carpeta de la suite (en inglés).
- **Su nombre y su idioma**: la rueda dentada de arriba de la página (**Ajustes**) contiene su trigrama y el idioma (la
  suite sigue a su navegador); el botón «?» vuelve a abrir el tutorial de la primera página («Volver a ver el
  tutorial»).
- **¿Se une a una aerolínea?** El enlace «¿Se une a una aerolínea? Empiece aquí» está en la tarjeta «Su aeródromo
  habitual» de la primera página y, mientras la base no está, bajo el bloque de la base, arriba de **Combustible**.
- **Sus próximos vuelos**: el botón «?» de arriba de la página abre el manual y los tutoriales cortos, entre ellos
  «Preparar un vuelo».
