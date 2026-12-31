# Instalar la suite en Mac o Linux

*[Version française](installation.mac-linux.fr.md) · [English version](installation.mac-linux.en.md) · [Deutsch](installation.mac-linux.de.md) · [Windows](installation.es.md) · [Linux, con un paquete](installation.linux.es.md) · [Actualizar](update.mac-linux.es.md)*

> **No confirmado.** El lanzador para Mac y Linux se entrega, pero ningún probador ha seguido todavía esta página en un
> Mac o en Linux. Si algo difiere de lo escrito aquí, díganos qué ve. Para decírnoslo: en la suite, abra **Ajustes**, grupo **Acerca de**, «Informar de un problema»; si la suite no arranca, vaya a la página del proyecto en GitHub (la de la página de descarga), abra la pestaña **Issues** y haga clic en **New issue**: para ello hace falta una cuenta de GitHub. Lo que escriba allí es público: no ponga ni contraseña, ni clave, ni ruta de su carpeta personal.
> La página de Windows es la que está escrita para seguirse palabra por palabra.

En un Mac, usted arranca el lanzador con un doble clic, como en Windows. En Linux lo arranca desde un **terminal** y
escribe una sola línea, escrita más abajo. En cuanto se abre el navegador, el resto es igual que en Windows.

## Lo que necesita

- Un **Mac**, o un ordenador con **Linux**.
- Un **navegador**: el programa que sirve para visitar sitios web. Probado con Chrome y Edge. En Linux, la suite encuentra
  Chrome, Chromium y Edge en sus sitios habituales (el paquete de su distribución, `/opt`, snap); una versión Flatpak no
  se encuentra.
- Una **conexión a Internet**.
- Ninguna cuenta, ninguna contraseña para la suite. En Linux, instalar Python puede pedir su contraseña de administrador
  (vea el paso 4).

**Una sola cuenta a la vez.** La aplicación está hecha para un equipo en el que una sola cuenta a la vez hace funcionar la suite: mientras funciona, cualquier otra cuenta de la máquina puede alcanzar su dirección local (127.0.0.1) y leer o modificar lo que sirve. No es una separación entre cuentas.

## Paso 1. Descargar el archivo

Como el paso 1 de la [página de Windows](installation.es.md): en [la página de descarga del proyecto](https://github.com/woyczek/flight_planner/releases), donde la versión más reciente está arriba, tome el archivo `xplane-web-suite-….zip`, no los dos que se
llaman «Source code».

## Paso 2. Descomprimir el archivo

- **Mac**: haga doble clic en el archivo zip en **Descargas**. Una carpeta `xplane-web-suite-…` aparece a su
  lado.
- **Linux**: en su gestor de archivos, haga clic derecho en el archivo zip y elija la línea que lo extrae («Extraer aquí»
  en la mayoría de los gestores).

**Debe ver** la carpeta nueva, con archivos dentro.

## Paso 3. Arrancar el lanzador

El **lanzador** es el programita que arranca la suite por usted.

- **Mac**: en la carpeta, haga **doble clic** en el archivo `lancer.command` (dos clics rápidos). Una ventana de
  **Terminal** se abre sola: un terminal es una ventana donde el ordenador escribe lo que hace, y donde se puede escribir
  una línea de texto.
- **Linux**: abra un terminal en esa carpeta: en su gestor de archivos, abra la carpeta y elija «Abrir en el terminal» en
  el menú del clic derecho o en el menú de la ventana (si el suyo no lo tiene, abra un terminal y escriba `cd ` seguido de
  la carpeta). Un terminal es una ventana donde se escribe una línea de texto y el ordenador hace lo que dice la línea.
  Escriba entonces esta única línea y pulse **Intro**:

  ```
  sh lancer.sh
  ```

  Es el único comando que escribe en toda la suite.

**Debe ver** líneas de texto aparecer en la ventana del Terminal (están escritas en francés). En un Mac, puede ver primero
una ventana de macOS: pase al paso 4.

## Paso 4. Responder a lo que su sistema pregunte, si pregunta

**Mac: el primer doble clic puede ser rechazado.** macOS retiene todo archivo venido de Internet y dice que el archivo
«no se puede abrir porque Apple no puede comprobar si contiene software malicioso». Abra **Ajustes del Sistema ›
Privacidad y seguridad**, baje hasta el mensaje sobre `lancer.command`, haga clic en **Abrir igualmente** y confirme. En
un macOS más antiguo: clic derecho en el archivo, **Abrir**, y de nuevo **Abrir**. Hágalo solo si tomó el archivo zip del
enlace oficial, y solo para este archivo. Se pide una sola vez. Si el archivo sigue sin abrirse, díganos qué ve.

**Python.** El lanzador busca **Python**, el programa en el que está escrita la suite (versión 3.11 a 3.14). Si falta:

- **Mac con Homebrew** (una herramienta para instalar programas): el lanzador escribe «Falta Python en este equipo, o es demasiado antiguo: la suite lo necesita.» y pregunta «¿Instalarlo ahora con Homebrew? [S/n]   (d: detalles)». Pulse **Intro**: ejecuta `brew install python@3.14`. Espere. Si escribe `n` y pulsa **Intro**, no se instala nada y el lanzador se detiene.
- **Mac sin Homebrew**: se abre la página python.org/downloads/macos. Descargue allí Python 3.14, abra el archivo y siga
  su instalador; después haga doble clic de nuevo en `lancer.command`.
- **Linux**: el lanzador escribe la misma frase y pregunta «¿Instalarlo ahora con el gestor de paquetes del sistema? [S/n]   (d: detalles)». Pulse **Intro**; escriba luego su **contraseña de administrador** (no aparece nada mientras la escribe: es normal) y pulse **Intro**. Instala Python con el gestor de paquetes de su distribución (apt, dnf, pacman o zypper). Si escribe `n` y pulsa **Intro**, no se instala nada y el lanzador se detiene.
- **La tecla Intro sola quiere decir sí**: es la letra en mayúscula de `[S/n]`. Para leer antes el comando exacto y de dónde viene el paquete, escriba `d` y pulse **Intro**: el lanzador lo dice y vuelve a hacer la pregunta. Python se instala entonces para todo el equipo, no solo para su cuenta. La pregunta está escrita en el idioma de su sistema (francés, inglés, alemán o español; en francés para cualquier otro idioma).
- **Lectura de PDF**: el lanzador puede escribir después «Faltan bibliotecas de Python para leer las cartas PDF (VAC, procedimientos).» y luego preguntar «¿Instalarlas ahora? [S/n]   (d: detalles)». Estas bibliotecas sirven para ver las cartas de los aeródromos en el Mapa: pulse **Intro** para instalarlas, o escriba `n` y pulse **Intro** para rechazar. Si rechaza, el final de esta página dice cómo instalarlas más tarde.
- **Python está, pero es demasiado antiguo**: el lanzador lo dice, dice qué instalar y se detiene. Instale Python 3.11 a
  3.14 y arranque de nuevo el lanzador.

Si no se pregunta nada, pase al paso 5.

## Paso 5. Esperar y dejar abierta la ventana del Terminal

Las líneas desfilan. **Cerrar la ventana del Terminal detiene la suite.** Puede minimizarla. Otra forma de detenerla,
sin tocar esta ventana: en la suite, abra **Ajustes**, luego **Administración**, luego **Detener la suite**; haga clic
en el botón **Detener la suite** y confirme.

**Debe ver**, al final, «Suite servie sur http://127.0.0.1:8000/» y «Laissez cette fenêtre ouverte pendant l’utilisation»
(el lanzador escribe estas dos líneas solo en francés). La suite funciona, y su navegador se abre solo.

## El resto

Continúe con el **paso 7** de la [página de Windows](installation.es.md): de la primera página de la suite a su primer
mapa, es igual. Una sola diferencia, para las cartas en PDF: en vez de hacer doble clic en
`installer_bibliotheques.cmd`, en un Mac, haga doble clic en `installer_bibliotheques.command` (macOS puede hacer la
misma pregunta que en el paso 4: respóndala de la misma manera); en Linux, escriba `sh installer_bibliotheques.sh` en
el terminal.

Cuando salga una versión más reciente, siga la página [Actualizar la suite en Mac o Linux](update.mac-linux.es.md).
