# Instalar la suite en Windows con el instalador (.msi)

*[Version française](installation.windows.fr.md) · [English version](installation.windows.en.md) · [Deutsch](installation.windows.de.md) · [Windows, desde el archivo .zip](installation.es.md) · [Mac y Linux](installation.mac-linux.es.md)*

> **No confirmado.** El instalador ha sido instalado, iniciado y retirado por máquinas de pruebas, en GitHub, sin nadie delante de la pantalla: un Windows 11 en un procesador Arm, y un Windows Server 2025 en un procesador Intel o AMD, con una cuenta de administrador. Ningún probador ha seguido todavía esta página en su propio ordenador, nadie ha hecho clic todavía en las ventanas del instalador, y no se ha probado ningún Windows 11 en un procesador Intel o AMD, ni ninguna cuenta ordinaria en ese procesador. Si algo difiere de lo escrito aquí, díganos qué ve. Para decírnoslo: en la suite, abra **Ajustes**, grupo **Acerca de**, «Informar de un problema»; si la suite no arranca, vaya a la página del proyecto en GitHub (la de la página de descarga), abra la pestaña **Issues** y haga clic en **New issue**: para ello hace falta una cuenta de GitHub. Lo que escriba allí es público: no ponga ni contraseña, ni clave, ni ruta de su carpeta personal.

Un **instalador** es un archivo que Windows sabe instalar por sí mismo, como instala sus otros programas. Usted no
descomprime nada ni escribe ningún comando: abre el archivo, lee una ventana, hace clic en un botón, y la suite aparece
en el menú Inicio.

## Lo que el instalador instala, y dónde

- La suite, **solo para su cuenta**, sin ningún derecho de administrador, en la carpeta
  `AppData\Local\Programs\SOG Suite` de su cuenta. Usted no tiene nada que hacer allí: la suite nunca escribe en ella.
- Tres entradas en el menú Inicio: **SOG Piloto**, **SOG Compañía** y **SOG Mantenimiento**.
- **Lo que es suyo** (sus datos, sus ajustes, sus claves) no está en esa carpeta: la suite lo guarda en otra carpeta
  de su cuenta, `AppData\Local\sog-suite`. Se queda allí cuando se quita la suite.
- **Python no está en el instalador.** La suite lo necesita (Python es el programa en el que está escrita), versión
  3.11 a 3.14. Si falta, no se descarga nada durante la instalación: la pregunta se le hace en el primer inicio
  (paso 5).

**Una sola cuenta a la vez.** La aplicación está hecha para un equipo en el que una sola cuenta a la vez hace funcionar la suite: mientras funciona, cualquier otra cuenta de la máquina puede alcanzar su dirección local (127.0.0.1) y leer o modificar lo que sirve. No es una separación entre cuentas.

**Si otras personas tienen una cuenta en este ordenador.** Durante la prueba, otra cuenta ordinaria no pudo quitar la suite instalada para la suya. No hemos mirado lo que la lista de aplicaciones de Windows muestra a otra cuenta, ni hemos probado una cuenta de administrador. Además, Windows anota por sí mismo la ruta de la carpeta desde la que usted abrió el instalador, y las otras cuentas del ordenador pueden leer esa anotación; esa ruta contiene a menudo el nombre de su cuenta de Windows. Abra el instalador desde una carpeta de su propia cuenta, nunca desde una carpeta que otras cuentas puedan modificar (paso 1).

**¿Ya usaba la suite desde un archivo `.zip`?** La suite instalada por el instalador empieza vacía, como en una primera
instalación: no recupera nada de su carpeta descomprimida, y no la toca. Su carpeta sigue siendo utilizable tal como
está.

Los instaladores de Windows y de Linux contienen un módulo compilado que hace más rápido el cálculo de las rutas, para los ordenadores con procesador Intel o AMD de 64 bits. Es un archivo compilado sin firmar: un antivirus puede retenerlo. Sin él, la suite calcula las mismas rutas, más despacio. En macOS, las rutas se calculan sin este módulo.

## Lo que necesita

- Un ordenador con **Windows 11**. Solo se han probado Windows 11 y Windows Server 2025; en Windows 10, no hay nada probado.
- **Ninguna contraseña de administrador**: el instalador no la pide.
- Un **navegador**: el programa que sirve para visitar sitios web. La suite se abre en él. Probado con Chrome y Edge.
- Una **conexión a Internet** para obtener el archivo, para instalar Python si falta, y después para los datos que la
  suite descarga a medida que usted vuela. La suite misma arranca sin conexión.
- Ninguna cuenta, ninguna contraseña para la suite misma.

## Paso 1. Obtener el archivo y dejarlo en una carpeta suya

Obtenga el instalador en [la página de descarga del proyecto](https://github.com/woyczek/flight_planner/releases): su nombre empieza por `sog-suite` y termina en `-windows.msi`. No lo obtenga en ningún otro sitio.

Windows anota la ruta de la carpeta desde la que se abre el instalador, y las otras cuentas de este ordenador pueden
leer esa anotación (véase más arriba). Esa ruta contiene a menudo el nombre de su cuenta de Windows: es el caso de la
carpeta **Descargas**. Abra el instalador desde una carpeta de su propia cuenta, como esa. No lo ponga en una carpeta
que otras cuentas puedan modificar (la carpeta que Windows comparte entre todas las cuentas, la raíz de un disco, una carpeta compartida): el
instalador no está firmado, y otra persona podría reemplazar allí el archivo antes de que usted lo abra.

**Debe ver** el archivo en una carpeta de su cuenta, casi siempre **Descargas**.

*Imagen pendiente: el archivo del instalador en su carpeta.*

## Paso 2. Abrir el archivo y leer lo que dice Windows

Haga **doble clic** en el archivo (dos clics rápidos con el botón izquierdo).

**El instalador no está firmado.** Una firma probaría quién hizo el archivo; aquí no hay nada que se lo demuestre. Por eso
Windows puede mostrar una advertencia que dice que el **editor es desconocido**, y preguntarle si quiere continuar. Esa
advertencia es correcta: es Windows quien vela por usted, y es usted quien decide. Continúe solo si obtuvo el archivo en
la página de descarga del proyecto; a la menor duda, rechace y vuelva a obtener el archivo en esa página.

El nombre de editor que lleva el instalador, «ASR – Aeronautics Software Resources», tampoco es una prueba: cualquier
archivo puede llevar ese nombre.

No hemos anotado las palabras exactas de esa advertencia: nadie ha abierto todavía el instalador a mano. Si Windows
dice otra cosa, díganos qué dice (cómo decírnoslo: al principio de esta página).

**Debe ver**, después de la advertencia de Windows si la hay, la ventana del instalador (paso 3).

*Imagen pendiente: la advertencia de Windows sobre el editor desconocido.*

## Paso 3. Leer la ventana del instalador y hacer clic en «Instalar»

Antes de copiar nada, el instalador abre **una** ventana que dice lo que va a hacer. Está escrita en el idioma de su
cuenta de Windows (español, inglés, francés o alemán; esta elección de Windows aún no se ha comprobado, la ventana
puede estar en inglés). En ella lee:

- lo que se instala: «Esto instala la suite SOG en este equipo: el lanzador y las páginas, con tres entradas en el menú
  Inicio»;
- dónde: «Se instala solo para su cuenta, sin ningún derecho de administrador», con el nombre de las dos carpetas;
- si Windows ya conoce un Python que sirva. Si conoce uno: «Python: hay un Python 3.11 a 3.14 registrado en este
  equipo.» Si no conoce ninguno: «Ahora no se descarga nada.», y la pregunta llegará en el primer inicio (paso 5);
- que el archivo no está firmado: «Este instalador no está firmado: nada prueba de dónde viene, salvo el lugar del que
  lo tomó.»

Haga clic en **Instalar**. El botón **Cancelar** lo detiene todo: entonces no se cambia nada en el ordenador.

**Debe ver** una ventana que dice «Se están copiando o quitando los archivos de la suite.», y luego la ventana final
(paso 4). Windows no debe pedirle ninguna contraseña de administrador.

**Si la ventana dice** «Ya hay instalada una versión más reciente de SOG Suite para esta cuenta. No se cambia nada.»:
usted ya tiene una suite más reciente que este archivo. No hay nada que hacer.

*Imagen pendiente: la primera ventana del instalador.*

## Paso 4. Hacer clic en «Finalizar»

La ventana final dice «La suite está instalada.», recuerda las tres entradas del menú Inicio, cómo detener la suite y
cómo quitarla. Haga clic en **Finalizar**.

**Debe ver**, en el menú Inicio, al escribir «SOG», las tres entradas **SOG Piloto**, **SOG Compañía** y
**SOG Mantenimiento**. Si la ventana del instalador estaba en inglés, se llaman **SOG Pilot**, **SOG Company** y
**SOG Maintenance**.

**Si la ventana dice** «La instalación se detuvo antes del final. Lo que se había copiado se ha quitado: la suite no
está instalada.»: no ha quedado nada en el ordenador. Díganos qué vio.

*Imagen pendiente: la ventana final y las tres entradas en el menú Inicio.*

## Paso 5. Iniciar la suite desde el menú Inicio

Abra el menú Inicio, escriba «SOG» y haga clic en **SOG Piloto**.

Se abre una ventana negra con texto blanco: el **lanzador**, el pequeño programa que inicia la suite por usted,
escribe en ella lo que hace (en francés, salvo la pregunta sobre Python, escrita en los cuatro idiomas a la vez: lea la del suyo). **Cerrar esta ventana detiene la suite.** Puede minimizarla. Otra forma de
detenerla, sin tocar esta ventana: en la suite, abra **Ajustes**, luego **Administración**, luego **Detener la suite**;
haga clic en el botón **Detener la suite** y confirme.

**Si la ventana negra hace una pregunta**, la hace antes de instalar nada. Se le responde con el teclado: la tecla **Intro** sola quiere decir sí (es la letra en mayúscula de `[S/n]`); **n** y luego **Intro** quiere decir no; **d** y luego **Intro** hace que la ventana diga qué se instalaría y de dónde vendría, y después vuelve la pregunta. Sin respuesta en dos minutos, no se instala nada.

- **Falta Python**: la ventana escribe «Falta Python en este equipo, o es demasiado antiguo: la suite lo necesita.», y luego «Instalarlo ahora con winget (Microsoft)? [S/n]  (d: detalles)». Si pulsa **Intro**, Windows instala Python por usted, solo para su cuenta; el comando acepta entonces por usted los acuerdos de Microsoft y del paquete (escriba **d** para leerlo antes).
  Si responde no, la ventana escribe «No se instalo nada.» y dice dónde obtener Python usted mismo
  (python.org; marque la casilla «Add python.exe to PATH» en su instalador); después repita este paso.
- **Lectura de los PDF**: el paso 5 de la [página de Windows](installation.es.md) dice lo que propone la pregunta y qué
  responder.

**Si su Python es más reciente que la versión 3.14**, la suite arranca igualmente, y la ventana negra lo dice ella
misma, en francés: «n'est pas encore pris en charge : la suite démarre, mais l'OCR des constructeurs de poste ne s'y
installe pas», después del número de su versión (esta versión aún no es compatible: la suite arranca, pero el OCR no
se instala en ella). El OCR es la lectura del texto en una imagen; el resto de la suite funciona.

**Debe ver**, en las últimas líneas, «Suite servie sur http://127.0.0.1:8000/» y luego «Laissez cette fenêtre ouverte
pendant l’utilisation». Su navegador se abre solo en una página de su propio ordenador.

Las otras dos entradas del menú abren la misma suite en otra aplicación: **SOG Compañía** (las misiones, el registro,
la flota) y **SOG Mantenimiento** (los datos, las bases de datos y los ajustes de la suite en este equipo).

*Imagen pendiente: la ventana negra del lanzador, con sus últimas líneas.*

## El resto

Continúe con el **paso 7** de la [página de Windows](installation.es.md): de la primera página de la suite a su primer
vuelo, es igual. La segunda parte de esa página (ver sus cartas de aeródromos, que requiere instalar bibliotecas) aún no
está descrita para una suite instalada por el instalador: pregúntenos (cómo decírnoslo: al principio de esta página).

## Actualizar

Cuando se ofrezca un instalador más reciente: detenga la suite (paso 5), obtenga el archivo nuevo y repita los pasos 1
a 4. El instalador nuevo reemplaza la versión antigua por la nueva. Lo que es suyo no se toca: está en la otra carpeta
de su cuenta, no en la de la suite.

Para comprobarlo, inicie la suite, abra **Ajustes** y luego el grupo **Acerca de**. **Debe ver** una línea que dice
**Versión**, seguida del número de la versión nueva y de su fecha.

**Si abre por error un instalador más antiguo** que la suite ya instalada, se niega a instalarse y no cambia nada: el paso 3 dice la
frase que muestra.

*Probado por la máquina de pruebas, sin nadie delante de la pantalla: un instalador más reciente reemplazó al antiguo, lo
que es suyo quedó sin cambios y la suite volvió a arrancar; un instalador más antiguo fue rechazado. La ventana que
Windows muestra durante el reemplazo, y la del rechazo, todavía no las ha visto nadie.*

## Quitar la suite

Detenga la suite (paso 5). Windows la tiene en su lista de aplicaciones, con el nombre
«SOG Suite»: desde allí se quita. No hemos leído en ninguna pantalla el camino exacto hasta esa lista, ni la palabra
del botón: esta página los dirá cuando se hayan leído.

**Debe ver** las tres entradas «SOG» desaparecer del menú Inicio, y desaparecer la carpeta de la suite. Python, si se
instaló para la suite, se queda: otros programas pueden usarlo.

**Lo que es suyo también se queda**, en la carpeta `AppData\Local\sog-suite` de su cuenta: quitar la suite nunca lo
borra. Si vuelve a instalar la suite, lo recupera. Para borrarlo todo, elimine usted mismo esa carpeta.

*Aún no probado a mano: la máquina de pruebas quita la suite con un comando de Windows, sin pasar por esa lista.*
