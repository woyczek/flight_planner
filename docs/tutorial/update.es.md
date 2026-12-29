# Actualizar la suite en Windows, paso a paso

*[Version française](update.fr.md) · [English version](update.en.md) · [Deutsch](update.de.md)*

Esta página es para usted si instaló la suite desde un archivo `.zip` (la página [Instalar la suite en Windows](installation.es.md)) y ha salido un archivo más reciente. No necesita **ninguna cuenta** y **no escribe ningún comando**. Cada paso es una sola cosa que hacer. Después, la página dice qué debe ver.

## Antes de empezar: una regla

**Actualice la carpeta que ya usa. No vuelva a empezar nunca desde una carpeta nueva.** La suite guarda lo que es suyo (sus claves, los aparatos que emparejó, su identidad, sus ajustes) en la carpeta desde la que la inició, y no solo en su carpeta `data/`. Un lanzador iniciado desde otra carpeta no encuentra nada de eso: empieza como en una primera instalación y tendría que emparejar de nuevo sus aparatos.

**Si tiene Git** y la suite es una carpeta Git, no necesita esta página: abra **Ajustes**, luego **Administración**, luego **Actualizar la suite**, elija el canal, haga clic en **Comprobar** y luego en **Actualizar**.

*Aún no reproducido por un probador: esta página está escrita a partir del código y de la manera en que se hace el archivo. Si una ventana de Windows dice algo distinto de lo descrito, díganos qué dice.*

## Paso 1. Cerrar la ventana negra

Si la ventana negra del lanzador está abierta, ciérrela (la **×** arriba a la derecha). **Cerrar esta ventana negra detiene la suite**, y es lo que hace falta aquí: no se pueden reemplazar archivos mientras la suite los usa. Otra forma de detenerla, sin tocar esta ventana: en la suite, abra **Ajustes**, luego **Administración**, luego **Detener la suite**; haga clic en el botón **Detener la suite** y confirme. Si la ventana sigue ahí después, ciérrela.

**Debe ver** cómo desaparece la ventana negra. Su navegador puede mantener abierta la página de la suite: déjela.

## Paso 2. Descargar el archivo nuevo

Abra [la página de descarga del proyecto](https://github.com/woyczek/flight_planner/releases): la versión más reciente está arriba de la página. Haga clic en el archivo cuyo nombre empieza por `xplane-web-suite-` y termina en `.zip`, como en el paso 1 de la instalación. Su nombre contiene el número de la versión nueva. **Tome este archivo, no los dos llamados «Source code».**

**Debe ver** el archivo en la lista de descargas de su navegador, casi siempre en la carpeta **Descargas**.

## Paso 3. Descomprimirlo, en un lugar que solo sirve de paso

En **Descargas**, haga **clic con el botón derecho** en el archivo zip nuevo, elija **Extraer todo…** y haga clic en **Extraer**, como en el paso 2 de la instalación.

**Debe ver** cómo se abre sola una carpeta nueva, con el nombre de la versión nueva (`xplane-web-suite-` seguido de su número), con archivos y carpetas dentro (o una sola carpeta con el mismo nombre: es normal, el paso 4 dice qué hacer con ella). **Esta carpeta nueva solo sirve de paso.** No inicie la suite desde ella: empezaría desde una carpeta nueva, que es lo que prohíbe la regla de arriba.

## Paso 4. Copiar todo lo que contiene encima de la carpeta de su suite

En la carpeta nueva, **debe ver el archivo `lancer` en esta ventana.** Si solo ve una carpeta, ábrala: está dentro. Después pulse **Ctrl + A** (selecciona todo) y **Ctrl + C** (copia).

Abra luego la carpeta de su suite, la del doble clic en `lancer` para iniciarla (la carpeta del paso 3 de la instalación, con el nombre de la versión antigua). **Debe ver `lancer` aquí también.** Haga clic en un lugar vacío y pulse **Ctrl + V** (pega). Si aquí no ve `lancer` sino una sola carpeta, ábrala primero.

Windows dirá probablemente que algunos archivos **ya existen**. Elija la opción que **reemplaza** los archivos del destino. No elija la que los omite: conservaría la versión antigua sin saberlo.

**Deje que la copia llegue hasta el final.** Si se detiene antes (una ventana cerrada, el equipo en reposo), empiece de nuevo el paso 4 desde el principio, en la misma carpeta: copiar dos veces los mismos archivos no hace ningún daño.

**Debe ver** cómo termina y desaparece la ventana de copia, y su carpeta de la suite sigue con sus archivos y carpetas.

*Aún no reproducido por un probador: no hemos anotado las palabras exactas de la ventana de Windows en cada versión.*

## Paso 5. Iniciar el lanzador, desde su propia carpeta

En **su carpeta de la suite** (no en la nueva), haga **doble clic** en el archivo llamado `lancer`, como en el paso 3 de la instalación.

**Debe ver** la ventana negra con sus líneas blancas, como la primera vez, y luego su navegador abriendo la suite.

## Paso 6. Comprobar la versión

En la suite, abra **Ajustes** y luego el grupo **Acerca de**.

**Debe ver** una línea que dice **Versión**, seguida del número de la versión nueva y de su fecha. Es el número del nombre del archivo del paso 2. Si ve el número antiguo, los archivos no se reemplazaron: vuelva al paso 1 y, en el paso 4, elija la opción que reemplaza.

Si una nota dice **«Nueva versión de la aplicación lista»**, haga clic en **Recargar**. Su vuelo en curso y lo que espera para escribirse se conservan.

## Después

Puede borrar la carpeta nueva y el archivo zip: ya no los necesita. Sus datos están donde estaban.

## En Mac o Linux

Siga la página [Actualizar la suite en Mac o Linux](update.mac-linux.es.md). En Mac, **NO copie las carpetas encima con el Finder**: no fusiona carpetas, «Reemplazar» borra toda la carpeta de destino, con lo que es suyo dentro.
