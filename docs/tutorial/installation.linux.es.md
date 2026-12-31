# Instalar la suite en Linux con un paquete (.deb o .rpm)

*[Version française](installation.linux.fr.md) · [English version](installation.linux.en.md) · [Deutsch](installation.linux.de.md) · [Windows](installation.es.md) · [Mac, o Linux sin paquete](installation.mac-linux.es.md)*

> **No confirmado.** Los paquetes han sido instalados, iniciados y retirados por una máquina de pruebas, en solo dos
> sistemas: Ubuntu 24.04 para el `.deb`, Fedora para el `.rpm`. Ningún probador ha seguido todavía esta página, y nadie
> ha hecho clic todavía en una línea del menú. Si algo difiere de lo escrito aquí, díganos qué ve. Para decírnoslo: en la suite, abra **Ajustes**, grupo **Acerca de**, «Informar de un problema»; si la suite no arranca, vaya a la página del proyecto en GitHub (la de la página de descarga), abra la pestaña **Issues** y haga clic en **New issue**: para ello hace falta una cuenta de GitHub. Lo que escriba allí es público: no ponga ni contraseña, ni clave, ni ruta de su carpeta personal.

Un **paquete** es un archivo que su sistema sabe instalar por sí mismo, como instala sus propios programas. Usted no
descomprime nada: escribe **una línea** en un terminal, y la suite aparece en el menú de sus aplicaciones.

## Lo que el paquete instala, y dónde

- La suite, en la carpeta `/opt/sog-suite`, para todo el ordenador. Usted no tiene nada que hacer allí: la suite nunca
  escribe en ella.
- Tres líneas en el menú de sus aplicaciones: **SOG Piloto**, **SOG Compañía** y **SOG Mantenimiento**.
- **Lo que es suyo** (sus datos, sus ajustes, sus claves, los aparatos que emparejó) no está en esa carpeta: la suite
  lo guarda en su carpeta personal, en `~/.local/share/sog-suite`. Las copias de las cartas de aeródromo que ha abierto en el Mapa, que la suite sabe volver a buscar sola, están en `~/.cache/sog-suite`.

**Una sola cuenta a la vez.** La aplicación está hecha para un equipo en el que una sola cuenta a la vez hace funcionar la suite: mientras funciona, cualquier otra cuenta de la máquina puede alcanzar su dirección local (127.0.0.1) y leer o modificar lo que sirve. No es una separación entre cuentas.

**¿Ya usaba la suite desde un archivo `.zip`?** La suite instalada por el paquete empieza vacía, como en una primera
instalación: no recupera nada de su carpeta descomprimida, y no la toca. Su carpeta sigue siendo utilizable tal como
está.

Los instaladores de Windows y de Linux contienen un módulo compilado que hace más rápido el cálculo de las rutas, para los ordenadores con procesador Intel o AMD de 64 bits. Es un archivo compilado sin firmar: un antivirus puede retenerlo. Sin él, la suite calcula las mismas rutas, más despacio. En macOS, las rutas se calculan sin este módulo.

Los paquetes están hechos para un procesador Intel o AMD de 64 bits; en otro procesador, tome el archivo zip: [Instalar la suite en Mac o Linux](installation.mac-linux.es.md).

## Lo que necesita

- Un ordenador con **Linux**, y el paquete hecho para él:
  - el archivo **`.deb`** para Debian, Ubuntu, Linux Mint y los sistemas que instalan con `apt`;
  - el archivo **`.rpm`** para Fedora y los sistemas que instalan con `dnf`.

  Solo se han probado Ubuntu 24.04 y Fedora. En otro sistema (openSUSE, por ejemplo), no hay nada probado.
- **Su contraseña**, la de su sesión, en una cuenta que tenga derecho a administrar el ordenador: instalar un programa para todo el ordenador la pide.
- Una **conexión a Internet**: su sistema descarga por sí mismo, en su proveedor habitual, lo que la suite necesita y
  pudiera faltar (**Python**, el programa en el que está escrita la suite, versión 3.11 a 3.14, y **Git**).
- Un **navegador**: el programa que sirve para visitar sitios web. Probado con Chrome y Edge.
- Ninguna cuenta, ninguna contraseña para la suite misma.

## Paso 1. Tomar el archivo

Tome el paquete de su sistema en [la página de descarga del proyecto](https://github.com/woyczek/flight_planner/releases): su nombre empieza por `sog-suite` y termina en `.deb` o en `.rpm`. No lo tome en ningún otro sitio.

**Debe ver** el archivo en la lista de descargas de su navegador, casi siempre en la carpeta **Descargas**.

## Paso 2. Abrir un terminal en la carpeta del archivo

Un **terminal** es una ventana donde se escribe una línea de texto y el ordenador hace lo que dice la línea.

En su gestor de archivos, abra la carpeta **Descargas** y elija «Abrir en el terminal» en el menú del clic derecho o en
el menú de la ventana (si el suyo no lo tiene, abra un terminal y escriba `cd ` seguido de la carpeta).

**Debe ver** una ventana con una línea que espera que usted escriba.

## Paso 3. Escribir la línea de instalación

Escriba la línea de su sistema, tal cual, y pulse **Intro**.

Con el archivo `.deb`:

```
sudo apt install ./sog-suite_*.deb
```

Con el archivo `.rpm`:

```
sudo dnf install ./sog-suite-*.rpm
```

La estrella sustituye el final del nombre del archivo: usted no tiene que copiarla. Si hay varios archivos `sog-suite`
en la carpeta, deje en ella solo el más reciente antes de escribir la línea.

Después responda a lo que su sistema pregunte:

- **Su contraseña**, la de su sesión. Escríbala y pulse **Intro**. No aparece nada mientras la escribe: es normal.
- **La lista de lo que se va a instalar.** Su sistema muestra la suite y, si faltaban, Python, Git y **pip** (la
  herramienta de Python que instala bibliotecas, que el paquete recomienda), a veces con otros paquetes que el propio pip
  recomienda, y luego pregunta si continúa. Acepte.

Si su sistema está configurado para no instalar los paquetes recomendados, pip no llega con la suite. La suite arranca
sin él: solo sirve para instalar las bibliotecas opcionales, para la lectura de PDF. Para tenerlo, instale el paquete `python3-pip` de su sistema.

El paquete recomienda de la misma manera el **módulo de ventanas de Python**: `python3-tk` con el archivo `.deb`, `python3-tkinter` con el archivo `.rpm`. Llega con la suite como pip y sirve para un solo botón, «Elegir la carpeta…», que abre una ventana para señalar una carpeta. Si falta, la suite arranca igualmente: ese botón está apagado, dice por qué («Ventana de elección no disponible: al Python de este equipo le falta su módulo de ventanas. Escriba la ruta en el campo.») y el campo de al lado sigue funcionando. Para tener la ventana, instale ese paquete.

**El paquete no está firmado**, y para un archivo tomado de una carpeta, su sistema no comprueba en general ninguna firma y probablemente no se quejará de ello. Una firma probaría quién hizo el archivo; aquí, nada lo prueba por usted. Continúe solo si tomó el archivo de la página de descarga del proyecto.

**Instale con esta línea, no con un doble clic en el archivo ni con `dpkg -i`.** Según lo que hemos comprobado, esta línea comprueba primero que su
sistema puede proporcionar Python 3.11 o más reciente, y no coloca ningún archivo si no puede.

**Debe ver** las líneas desfilar, y luego volver la línea que espera, sin mensaje de error. Una nota en inglés que dice que la descarga se hace sin aislamiento («unsandboxed») es normal para un archivo tomado de su carpeta; no es un error.

**Si su sistema se niega y nombra Python**: no ofrece ningún Python suficientemente reciente. No se ha instalado nada.
Díganos qué sistema tiene (cómo decírnoslo: al principio de esta página).

## Paso 4. Iniciar la suite desde el menú

Abra el menú de sus aplicaciones y busque «SOG». Haga clic en **SOG Piloto**.

Se abre sola una ventana de terminal: el **lanzador**, el programita que arranca la suite por usted, escribe en ella lo
que hace (en francés). **Cerrar esta ventana detiene la suite.** Puede minimizarla. Otra forma de detenerla, sin tocar
esta ventana: en la suite, abra **Ajustes**, luego **Administración**, luego **Detener la suite**; haga clic en el botón
**Detener la suite** y confirme.

**Debe ver**, al final de las líneas, «Suite servie sur http://127.0.0.1:8000/» y luego «Laissez cette fenêtre ouverte
pendant l’utilisation». Su navegador se abre solo en una página de su propio
ordenador.

Las otras dos líneas del menú abren la misma suite en otra aplicación: **SOG Compañía** (las misiones, el registro, la
flota) y **SOG Mantenimiento** (los datos, las bases y los ajustes de la suite en este equipo). Si la suite ya está
funcionando, solo abren su página.

## El resto

Continúe con el **paso 7** de la [página de Windows](installation.es.md): de la primera página de la suite a su primer
vuelo, es igual. La segunda parte de esa página (ver sus cartas de aeródromos, que pide instalar bibliotecas) aún no
está descrita para una suite instalada por un paquete: pregúntenos (cómo decírnoslo: al principio de esta página).

## Actualizar

Cuando se ofrezca un paquete más reciente: detenga la suite (paso 4), tome el archivo nuevo y repita
los pasos 2 y 3, con la misma línea. Su sistema reemplaza la versión antigua por la nueva. Lo que es suyo no se toca:
está en su carpeta personal, no en el paquete.

Para comprobarlo, inicie la suite, abra **Ajustes** y luego el grupo **Acerca de**. **Debe ver** una línea que dice
**Versión**, seguida del número de la versión nueva y de su fecha.

**Un paquete no puede rechazar por sí mismo un archivo más antiguo.** Si por error da un paquete más antiguo que la
suite instalada, su sistema lo anuncia como una vuelta atrás y pregunta si continúa. Responda que no: escriba **n** y
pulse **Intro**.

- `apt` escribe «The following packages will be DOWNGRADED» y luego pregunta «Do you want to continue? [Y/n]».
- `dnf` escribe «Downgrading» y luego pregunta «Is this ok [y/N]:».

La letra en mayúscula es la respuesta que toma el sistema si usted solo pulsa Intro: para `apt`, sería sí. Escriba,
pues, **n**.

**No añada la opción `-y` a la línea.** Con ella, `dnf` vuelve a la versión antigua sin preguntar nada.

*Probado por una máquina de pruebas, sin nadie delante de la pantalla, solo en Ubuntu 24.04 y Fedora 44: el paquete
siguiente reemplazó al anterior, y lo que es suyo quedó sin cambios. No se han probado ni `dpkg -i`, ni `rpm -U`, ni un
centro de software.*

## Retirar la suite

Detenga la suite (paso 4), abra un terminal, escriba la línea de su sistema y pulse **Intro**.

Con `apt`:

```
sudo apt remove sog-suite
```

Con `dnf`:

```
sudo dnf remove sog-suite
```

**Debe ver** las tres líneas «SOG» desaparecer del menú de sus aplicaciones.

**Con `dnf`, lea la lista antes de aceptar**: `dnf` quita con la suite lo que su instalación había traído y que nada
más pide, incluidos Python y Git si no estaban antes de ella. Si figura en ella un programa que usted usa, rechace.

**Con `apt`**, esta línea solo quita la suite: lo que su instalación había traído se queda en el ordenador.

**Lo que es suyo se queda**, en las dos carpetas `~/.local/share/sog-suite` y `~/.cache/sog-suite` de su
carpeta personal: retirar el paquete nunca las borra. Si vuelve a instalar la suite, las recupera. Para borrarlo todo,
elimine usted mismo esas dos carpetas.
