# Actualizar la suite en Mac o Linux

*[Version française](update.mac-linux.fr.md) · [English version](update.mac-linux.en.md) · [Deutsch](update.mac-linux.de.md) · [Windows](update.es.md)*

> **No confirmado.** Esta página está escrita a partir del código y de la manera en que se hace el archivo: ningún
> probador la ha seguido todavía en un Mac o en Linux. Si algo difiere de lo escrito aquí, díganos qué ve. Para decírnoslo: en la suite, abra **Ajustes**, grupo **Acerca de**, «Informar de un problema»; si la suite no arranca, vaya a la página del proyecto en GitHub (la de la página de descarga), abra la pestaña **Issues** y haga clic en **New issue**: para ello hace falta una cuenta de GitHub. Lo que escriba allí es público: no ponga ni contraseña, ni clave, ni ruta de su carpeta personal.

Esta página es para usted si instaló la suite desde un archivo `.zip` (la página
[Instalar la suite en Mac o Linux](installation.mac-linux.es.md)) y ha salido un archivo más reciente. No necesita
**ninguna cuenta**. Escribe **una sola línea** en un terminal, en el paso 4. En Linux, si instaló la suite con un
paquete `.deb` o `.rpm`, esta página no es la suya: vea «Actualizar» en la página
[Instalar la suite en Linux con un paquete](installation.linux.es.md).

## Antes de empezar: dos reglas

**Actualice la carpeta que ya usa. No vuelva a empezar nunca desde una carpeta nueva.** La suite guarda lo que es suyo
(sus claves, los aparatos que emparejó, su identidad, sus ajustes) en la carpeta desde la que la inició, y no solo en
su carpeta `data/`. Un lanzador iniciado desde otra carpeta no encuentra nada de eso: empieza como en una primera
instalación, y tendría que emparejar de nuevo sus aparatos.

**En un Mac, no copie nunca la carpeta nueva encima de la antigua con el Finder.** El Finder no fusiona dos carpetas:
«Reemplazar» borra toda la carpeta de destino, con lo que es suyo dentro. El paso 4 hace la copia de otra manera.

**Si tiene Git** y la suite es una carpeta Git, no necesita esta página: abra **Ajustes**, luego **Administración**, luego **Actualizar la suite**, elija el canal, haga clic en **Comprobar** y luego en **Actualizar**.

## Paso 1. Cerrar la ventana del Terminal

Si la ventana del Terminal donde escribe el lanzador está abierta, ciérrela. **Cerrar esta ventana detiene la suite**, y
es lo que hace falta aquí: no se reemplazan archivos mientras la suite los usa. Otra forma de detenerla, sin tocar esta
ventana: en la suite, abra **Ajustes**, luego **Administración**, luego **Detener la suite**; haga clic en el botón
**Detener la suite** y confirme. Si la ventana sigue ahí después, ciérrela.

**Debe ver** cómo desaparece la ventana. Su navegador puede mantener abierta la página de la suite: déjela.

## Paso 2. Descargar el archivo nuevo

Abra [la página de descarga del proyecto](https://github.com/woyczek/flight_planner/releases): la versión más reciente
está arriba de la página. Tome el archivo cuyo nombre empieza por `xplane-web-suite-` y termina en `.zip`, como en el
paso 1 de la instalación. **Tome este archivo, no los dos llamados «Source code».**

**Debe ver** el archivo en la lista de descargas de su navegador, casi siempre en la carpeta **Descargas**.

## Paso 3. Descomprimirlo, en un lugar que solo sirve de paso

- **Mac**: haga doble clic en el archivo zip nuevo en **Descargas**.
- **Linux**: en su gestor de archivos, haga clic derecho en el archivo zip y elija la línea que lo extrae («Extraer
  aquí» en la mayoría de los gestores).

**Debe ver** una carpeta nueva, con el nombre de la versión nueva, con archivos y carpetas dentro (o una sola carpeta
con el mismo nombre: ábrala, está dentro). La carpeta correcta es aquella donde ve el archivo `lancer.sh`. **Esta
carpeta nueva solo sirve de paso.** No inicie la suite desde ella.

## Paso 4. Copiar lo que contiene encima de la carpeta de su suite

Tiene dos carpetas: la **nueva** (la del paso 3) y **la suya** (aquella desde la que inicia la suite, con el nombre de
la versión antigua). En las dos, debe ver el archivo `lancer.sh`.

**Mac.** Abra la aplicación **Terminal** (en **Aplicaciones**, carpeta **Utilidades**). En su ventana:

1. escriba `ditto` y luego un espacio, sin pulsar Intro;
2. arrastre la carpeta **nueva** desde el Finder hasta la ventana del Terminal: su ubicación se escribe sola;
3. arrastre **su** carpeta de la suite de la misma manera;
4. pulse **Intro**.

La línea se parece a esto, con sus dos ubicaciones en lugar de las palabras:

```
ditto carpeta-nueva su-carpeta
```

`ditto` coloca los archivos nuevos uno a uno en su carpeta y reemplaza los que tienen el mismo nombre. No borra nada
más: lo que es suyo se queda en su sitio.

**Linux.** Abra un terminal **en la carpeta nueva** («Abrir en el terminal», como en el paso 3 de la instalación).
Escriba `cp -a . ` (un punto entre dos espacios, y un espacio al final), luego la ubicación de **su** carpeta de la
suite (en muchos terminales puede arrastrarla desde el gestor de archivos), y pulse **Intro**. La línea se parece a
esto:

```
cp -a . su-carpeta
```

**Respete el orden: primero la nueva, después la suya.** En el otro sentido, copiaría la versión antigua en la carpeta
nueva: su carpeta no ha perdido nada, pero la nueva ya no sirve. Borre la carpeta nueva, repita el paso 3 y después el paso 4 en el orden correcto.

**Debe ver** volver la línea que espera, sin ningún mensaje. Si la copia se detiene antes del final, empiece de nuevo el
paso 4: copiar dos veces los mismos archivos no hace ningún daño.

## Paso 5. Iniciar el lanzador, desde su propia carpeta

En **su carpeta de la suite** (no en la nueva), inicie el lanzador como en el paso 3 de la instalación: doble clic en
`lancer.command` en un Mac, `sh lancer.sh` en un terminal en Linux.

En un Mac, macOS puede rechazar de nuevo el primer doble clic: el archivo `lancer.command` acaba de ser reemplazado por
un archivo venido de Internet. Responda como en el paso 4 de la instalación.

**Debe ver** las líneas del lanzador desfilar, como la primera vez, y luego su navegador abriendo la suite.

## Paso 6. Comprobar la versión

En la suite, abra **Ajustes** y luego el grupo **Acerca de**.

**Debe ver** una línea que dice **Versión**, seguida del número de la versión nueva y de su fecha. Es el número del
nombre del archivo del paso 2. Si ve el número antiguo, los archivos no se reemplazaron: vuelva al paso 1 y, en el paso
4, compruebe el orden de las dos carpetas.

Si una nota dice **«Nueva versión de la aplicación lista»**, haga clic en **Recargar**. Su vuelo en curso y lo que
espera para escribirse se conservan.

## Después

Puede borrar la carpeta nueva y el archivo zip: ya no los necesita. Sus datos están donde estaban.
