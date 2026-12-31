# Ajustes

Los ajustes de este dispositivo (⚙ arriba en la pantalla): su identidad, lo que la aplicación le muestra, cómo se
intercambian los datos y lo que el dispositivo guarda sin conexión. Se quedan en el dispositivo, nunca se sincronizan.

## Cómo usarlo

**El estado.** La pantalla se abre con el bloque «Estado», con el mismo punto que el botón ⚙ de la cabecera (verde: algo
nuevo; naranja: atención). Una línea por cosa, toque para actuar: el vuelo en curso (al Mapa), los informes por escribir (al
informe ya rellenado), el trigrama que falta (a «Identidad»), la base aeronáutica mientras no esté lista (a «Acceso a los
datos»), el estado de los datos y la vía de intercambio usada (a «Sincronización», o a los conflictos), el lanzador, «Sin
conexión» y, en un teléfono, la posición durante un vuelo.

**Un punto siempre tiene su frase.** Cuando un pliegue de los Ajustes lleva un punto (amarillo: atención; rojo: urgente), su resumen dice qué falla en lugar de su frecuencia («Acceso a los datos: el token caduca en 4 días») y la tarjeta en falta lleva el mismo punto antes de su título; el ⚙ de la cabecera dice lo mismo en su título. Un token no avisa antes de 5 días de su caducidad: amarillo de 5 a 2 días, rojo la víspera; una vez caducado, la frase está en rojo arriba de los Ajustes y bajo la cabecera hasta que se renueve.

**Los grupos.** En el nivel Descubrimiento, la pantalla muestra siete tarjetas como mucho, una debajo de otra:
Identidad, Acceso a los datos, Sincronización (cuando sirve), Usos, los datos sin conexión, la copia de seguridad (cuando no hay intercambio marcado: el dispositivo guarda entonces la única copia), Nivel, Diseño y Acerca de. La clave meteorológica, las fichas de Little Navmap y el acceso del equipo llegan en el nivel
Habitual. En los niveles Habitual y Completo la pantalla se ordena **por frecuencia de uso**: siempre visibles, el bloque «Estado», la visualización (nivel de uso, diseño) y la compañía del dispositivo; lo que se usa de vez en cuando está plegado, con su frecuencia a la derecha: Datos (una vez al mes), Sincronización (en caso de problema), Dispositivo; Administración es una línea «›» que abre su propia página (con «← Ajustes» para volver); lo que solo se usa una vez va abajo del todo, plegado, en «Puesta en marcha» (identidad, acceso, crear o unirse a una compañía); «Acerca de» cierra la pantalla. Toque un título plegado para abrirlo. Un grupo que requiere atención (un aviso, un error o la tarjeta a la que
lleva una línea naranja del estado) se abre solo, con un punto naranja; una línea del bloque «Estado» abre el grupo de su
tarjeta. Un grupo abierto a mano sigue abierto mientras la página está abierta. Las tarjetas de circunstancia (ajustes de
la V2 encontrados, configuración recibida, reanudación de la adhesión) van primero, en todos los niveles, y desaparecen
una vez atendidas. Una tarjeta abierta por su dirección (el botón «Datos sin conexión» del asistente «Unirse a la
aerolínea», por ejemplo) se muestra sola, sea cual sea el nivel; «← Ajustes» vuelve a la lista.

**Su identidad.** En «Identidad», escriba su trigrama y sus identificadores VID IVAO, CID VATSIM y SimBrief, luego
«Guardar». Las herramientas los usan para prerrellenar; con varios usuarios, el trigrama es necesario. El «Aeródromo habitual» (del que más sale) se queda en este dispositivo y nunca se sincroniza: elíjalo en la lista, solo se guarda un aeródromo conocido; su único efecto es preparar en segundo plano los datos de su país (sin cuenta); vaciarlo no quita ningún dato. La lista de aeródromos propuestos es la de OurAirports (dominio público), entregada con la suite; un código que no está ni en esta lista ni en su base no se guarda; el país nunca se adivina por las primeras letras del código.

**El nivel.** «Nivel» elige lo que muestra el menú: Descubrimiento, Habitual o Completo. Tres líneas: la del nivel elegido está abierta con su frase, las otras dos plegadas con la suya (toque junto al nombre para leerla sin elegir); la casilla redonda elige. En la frase del nivel elegido, la información «Menú:» dice qué herramientas muestra; una herramienta oculta sigue accesible por su dirección.

**El idioma.** «Idioma» elige el idioma de toda la suite: Automático (el del navegador), Français, English, Deutsch o Español. La elección se aplica a todas las pantallas y la pantalla se recarga enseguida. Es propia de ESTA dirección del navegador: localhost y 127.0.0.1 son dos espacios separados, cada uno con su propio idioma.

**El diseño.** «Diseño» muestra una miniatura por aspecto — Estándar, Gabinete, Robusto — y el tono: Automático
(como el sistema), Día o Noche. Un toque lo aplica en el acto, solo en este dispositivo. Un diseño reservado al
ordenador no se aplica en un teléfono: la tarjeta dice cuál se muestra en su lugar, y su miniatura está marcada; tocar
una miniatura sustituye esa elección.

**El espaciado.** «Espaciado» fija la densidad: Cómodo (el objetivo del dedo, 44 px) o Compacto (28 px, más líneas en pantalla; el texto conserva su tamaño). Es una elección del dispositivo, nunca una detección: se aplica en el acto, solo en una pantalla de 760 px de ancho o más; por debajo, la línea no se dibuja y nada cambia. La tarjeta de bienvenida lo ofrece una vez, tras su nota.

**Los usos.** La frase al principio de «Usos» indica cómo se intercambian los datos. Sin casilla marcada, está «Solo en
este dispositivo»: nada sale a otro lugar. Marque «Solo, en varios dispositivos» o «Varios usuarios (repositorio git de
datos)» para intercambiar. En un puesto servido por el lanzador, la aplicación ya lee y escribe la carpeta `data/`
del lanzador, incluso sin casilla marcada; un uso de intercambio la comparte además por git.

**El acceso a los datos.** En un teléfono o en el sitio, configure en «Acceso a los datos» el repositorio
(cuenta/repositorio), la rama y su token personal, luego «Probar» y «Guardar». En un puesto servido por el lanzador no
hay token; mientras `data/` no es un repositorio git, la tarjeta abre la vía para obtenerlo o retomarlo; su repositorio
remoto se configura en la tarjeta «Administración» (vea «Un repositorio git para data/»). En el equipo del lanzador, la tarjeta «Acceso a los datos» empieza con una línea «Repositorio de datos:» que da la dirección y la rama del repositorio remoto: la pantalla no la espera (el lanzador puede tardar varios segundos en leerlo), la línea muestra «…» y luego su valor, sin moverse; lo que depende del repositorio (el panel «Repositorio remoto» de la Administración, por ejemplo) aparece cuando llega. Un límite de solicitudes que persiste puede venir del token: el repositorio cuenta las solicitudes por usuario del token, y un token de proyecto suele servir a varios dispositivos. Un token por dispositivo, o un token renovado, lo levanta.

**La caducidad del token de GitHub.** GitHub no da a una página la fecha de caducidad: una línea del bloque «Estado» se la pide y el campo opcional «Este token caduca el» de la tarjeta «Acceso» la guarda. Se queda en este dispositivo (nunca en el repositorio) y se le avisa 5 días antes, como con GitLab; la fecha se dice «declarada». Un token sin caducidad se indica con la casilla «Este token no caduca»: la línea desaparece. «Cortar el acceso» olvida la fecha.

**Sin acceso ni lanzador, no hay bases.** Un dispositivo sin acceso configurado y sin lanzador — el sitio abierto en un
teléfono por primera vez, por ejemplo — no tiene ni la base aeronáutica (espacios, aeródromos, radioayudas) ni la base
de aeronaves: «Datos sin conexión» lo dice. Dos vías: configure el acceso al repositorio de datos, incluso sin marcar
intercambio (entonces solo sirve para leer las bases); o, en un puesto con lanzador, indique su aeródromo habitual (Ajustes › Identidad › «Aeródromo habitual»): el país de ese aeródromo se construye solo, sin botón; otro país se construye cuando un vuelo lo pide (el botón «Añadir», seguido del país), y Mantenimiento › Datos sigue siendo el control completo (los demás dispositivos reciben después las bases con la sincronización). Tres estados distintos cuando falta la base: el bloque de estado dice «Base aeronáutica cargándose…» (la lectura no ha terminado: espere) y «Base aeronáutica no publicada» (el acceso funciona, nada está publicado en el repositorio); sin acceso configurado no dice nada (un dispositivo nunca configurado no está en error): la pantalla que necesita la base, Combustible por ejemplo, dice que falta (configure el acceso arriba; una aplicación añadida a la pantalla de inicio tiene su propio almacenamiento, nada de lo de Safari está allí).

**La sincronización.** La tarjeta «Sincronización» es el resumen de lo que aún no ha salido: arriba, un recuento por tipo (fichas de aeronaves, misiones, vuelos, flota; «Otros» solo si hay algo),
luego la última correcta, la red y el último error. Una lista plegada por tipo da lo que espera: el título legible (por ejemplo «Ficha A320 Navy», «Vuelo LFPO → LFBO del 3/11»), la fecha, ✕ para una
eliminación y, si la hay, el error que retiene la cola; siete elementos visibles como máximo, «… y n más» para el resto. Con el lanzador del puesto se añaden «modificado aquí» (aún no guardado en los datos) y
«para enviar» (guardado, aún no enviado). «Enviar todo» envía y recibe en el acto; si no, la sincronización se hace sola al inicio, cada 10 minutos en línea y al volver la red. La tarjeta aparece en cuanto se
marca un intercambio o algo espera. Debajo, una línea dice lo que acaba de salir («Enviado a las 18:04: Fichas de aeronaves: 2 · Misiones: 1», con «de ellos 1 rechazado(s)» si lo hay); desplegada, da los archivos uno a uno por su título legible, los rechazos primero con el motivo que dio el transporte, siete como máximo. Es la última sincronización que envió algo: un paso sin nada que enviar la deja como estaba, y antes del primer envío no se dice nada. En un puesto con lanzador, dos líneas dicen **cuánto tardó la sincronización**: la última y **la más larga de hoy** (guardada en este dispositivo), en segundos, paso a paso (ajuste, commit, recepción, envío…), con el número de comandos git y lo enviado («8 s — commit 1 s · recepción 2 s · envío 4 s · 12 comandos git (1 s) · 38 Ko enviados»); un paso más corto no sustituye al más largo, otro día lo borra.

**Envío detenido.** Cuando hay datos de uso personal (una base cuya licencia lo prohíbe) entre los cambios pendientes, la protección de publicación del lanzador detiene el envío de este equipo: no ha salido nada, ni vuelos ni fichas. La tarjeta «Sincronización» lo dice («Envío detenido: hay datos de uso personal entre los cambios pendientes. No se ha enviado nada.»), con una nota, y, solo en este equipo, ofrece «Quitar la base de los cambios pendientes». El botón no hace nada por sí mismo: lee el plan, abre una pregunta que nombra las zonas afectadas y dice que los archivos permanecen en este equipo, no se elimina nada, y que el estado anterior se conserva en este equipo y nunca se envía; solo con su acuerdo quita la base del envío y este gesto no envía nada: el envío sigue como de costumbre, automáticamente si el intercambio está marcado, o con «Enviar todo». Si la lista cambió entretanto, la relee y vuelve a preguntar; si una sincronización está en curso, dice que se vuelva a intentar. Un dispositivo emparejado no tiene este botón: el gesto se hace en el equipo del lanzador.

**La copia.** Solo en este dispositivo, «Hacer una copia» pone en un fichero sus datos, sus misiones y borradores, nunca un token ni una ruta del puesto: es la única copia. La tarjeta dice la última copia (la fecha y lo que escribió la V3: misiones, informes y borradores; lo que viene de las páginas antiguas se dice «De las páginas antiguas») y lo que ha cambiado desde entonces. Las misiones de la base del índice (incluso más de 2 MB) están en el fichero, sin el motivo de una indisponibilidad; recuperar solo AÑADE lo que falta, nunca sobrescribe ni borra, y no crea una base de misiones que aún no existe en el dispositivo. Los informes de las páginas antiguas (V2) también están en el fichero; recuperar no los repone (siguen en él: conserve el fichero). Los informes de la V3 son documentos, recuperados con los demás. Si la base de misiones no existe en el dispositivo, la pregunta lo dice: esas misiones no se recuperan, siguen en el fichero. Se ofrece en todos los niveles cuando no hay intercambio marcado, y solo en el nivel Completo cuando lo hay (los datos están entonces también en el repositorio). En el nivel Descubrimiento solo tiene «Hacer una copia» e «Recuperar una copia…» (lo bastante para retomar un dispositivo nuevo); «Reemplazar por un fichero…», el único que sobrescribe, llega en el nivel Habitual. Bajo los botones se enumeran los archivos de antes de un reemplazo (los 3 últimos), una fila cada uno: fecha y hora, número de archivos y, a la derecha, el símbolo de exportar (su nombre dice de qué archivo se trata) — para que ninguno se pierda con la nota que seguía al reemplazo. «Recuperar una copia…» añade lo que falta aquí y no sobrescribe nada; «Sustituir por un fichero…» borra primero lo que hay en el dispositivo, salvo lo que la copia no contiene: sin identidad, el trigrama y el acceso del dispositivo se quedan; con otro trigrama, este sustituye al de aquí y la pregunta lo dice.

**Vaciar las copias del repositorio.** Cuando algo parece raro, «Vaciar las copias del repositorio» (grupo «Dispositivo»; una línea del bloque «Estado» lleva allí) vacía las copias de los archivos del repositorio que el dispositivo puede volver a leer y las relee. Dice las cifras antes, hace una sola pregunta y envía primero lo que espera. Nunca sus envíos en espera, su perfil (trigrama, acceso), sus ajustes, sus borradores ni sus documentos. Sin red, o si el repositorio no responde, no se vacía nada: el dispositivo se quedaría sin bases hasta que vuelva la red.

**Restablecer todo en este dispositivo.** Para volver al primer inicio: «Restablecer todo» (grupo «Dispositivo», bajo «Vaciar las copias del repositorio») borra el perfil, los ajustes, los documentos y las copias guardadas en este dispositivo, y reinicia la página con el tutorial. La ventana dice lo que se va y lo que se queda (los datos del equipo), se abre sobre «Cancelar», y su botón rojo solo actúa con el dedo o el ratón de la persona. Sin conexión, o con envíos en espera, no se borra nada. En un dispositivo emparejado se pide al equipo que lo olvide; si no responde, la ventana lo dice y usted quita el dispositivo en Mantenimiento › Dispositivos conectados. En una dirección compartida con otros sitios (github.io), solo se borra lo que la suite escribió en ella.

**Los datos sin conexión.** Cada zona publicada tiene su línea: su estado en este dispositivo, su ciclo y su tamaño.
«Guardar sin conexión» la descarga entera (mejor por wifi); «Liberar» devuelve el espacio. Con el lanzador, una línea «En este equipo (lanzador)» dice cuánto pesan los datos locales del equipo, incluidas las cartas que guarda el lanzador; es de solo lectura y no existe sin lanzador. Los tamaños se escriben en todas partes con las mismas unidades (KiB, MiB, GiB).

**Mantener mi base al día automáticamente.** Una casilla de la tarjeta «Datos sin conexión», marcada al principio y propia del dispositivo (nunca sincronizada). Desmarcada: su base solo se actualiza cuando usted lo pide y ya no se señala un ciclo más reciente. Los datos guardados siguen siendo utilizables. La meteorología y las rutas NAT del día no dependen de esta casilla.

**Los trabajos del lanzador.** En el equipo que tiene un lanzador, una tarjeta (en «Dispositivo») dice lo que el lanzador está haciendo ahora: cada trabajo en dos líneas — qué y desde cuándo («Base · Actualizar (fr) — 2 min»), luego quién lo pidió, desde qué pantalla y por qué («Usted (ABC), Combustible · para el nivel Auto»). Una tercera línea solo aparece ante una anomalía (parada solicitada, sin respuesta; en naranja) o una explicación («no se puede cortar: …», «Aparcado: …»; en gris). La cruz de un trabajo limpio abre una pregunta que dice lo que deja la parada; la de un trabajo que solo se detiene entre dos pasos pide la parada de inmediato; un trabajo que no se puede cortar no la tiene. «Cancelar todo» aparece a partir de dos trabajos y dice lo que queda. La línea «Trabajos del lanzador» de la tarjeta «Estado» da la cuenta («4 en curso · 2 en espera»). La tarjeta solo existe en el equipo, nunca desde un dispositivo emparejado. Mientras un trabajo corre, la pastilla de la cabecera lo dice en una línea con su cuenta y un hilo de avance («Procedimientos · Construir — 117 de 141»); en un teléfono es la banda bajo la cabecera, que cede ante cualquier aviso ya presente. Tocarla abre la tarjeta «Estado» de los ajustes, que dibuja los trabajos con «Detener»; «reanudada» aparece cuando un trabajo reanuda tras un reinicio del lanzador o un gesto, hasta que su cuenta avanza. Un trabajo que falla deja la pastilla en naranja hasta que se abre el detalle; el final de un trabajo se anota una vez, con la cuenta comprobada («Cartas · Leer: terminado — 2062 cartas leídas.»; «sin leer» solo se añade si el propio trabajo publica una cuenta de lecturas fallidas).

## La clave meteorológica

El METAR funciona sin clave. El TAF, en un dispositivo sin lanzador (teléfono, sitio), requiere una clave personal y
gratuita de avwx.rest: «Crear una clave en avwx.rest ↗» abre la página del proveedor. Péguela en «Clave meteorológica
(TAF, avwx.rest)», luego «Guardar»; «Probar» pide el TAF de un aeródromo, «Borrar» la quita. La clave se queda solo en
este dispositivo (guardada con su identidad: sobrevive al cierre del navegador), nunca en el repositorio ni en una copia, y nunca vuelve a mostrarse. En un puesto servido por el
lanzador es innecesaria: el lanzador proporciona el TAF.

## Fichas de Little Navmap

En un equipo servido por el lanzador, la tarjeta «Fichas de Little Navmap (.lnmperf)» exporta sus fichas de
rendimiento a los archivos .lnmperf de una carpeta. La ficha JSON es la única fuente: elija la carpeta (se propone la
de Little Navmap cuando se encuentra), «Guardar», y luego «Exportar las fichas» cuando quiera; no se hace nada en
segundo plano. Una ficha sin archivo recibe uno, una ficha cambiada reescribe el suyo; un archivo cambiado en Little
Navmap, o venido solo de Little Navmap, nunca se recoge en silencio ni se sobrescribe: la tarjeta lo lista, y se
importa por Aeronaves › «Importar un archivo», que muestra la ficha antes de escribirla. Un archivo nunca se borra: el
de una ficha retirada va a la subcarpeta `_removed`. «Detener» corta el vínculo. Las fichas a las que les falta un
valor requerido por Little Navmap se listan y no se escriben. En un teléfono, Combustible descarga la ficha en
.lnmperf.

## Las claves API de la aerolínea

En un puesto servido por el lanzador, en el nivel Completo, el botón «Claves API de la aerolínea (IVAO, EAD Basic)» de la tarjeta
«Administración» despliega el ajuste de la clave de la API IVAO: se queda en la carpeta `secrets/` del lanzador, nunca en
el navegador ni en los datos. «Probar» comprueba que IVAO responde; «Borrar» la quita.

Bajo la clave IVAO, el bloque «EAD Basic (EUROCONTROL)» recibe el usuario y la contraseña de su cuenta EAD Basic: los entrega una sola vez al lanzador de este equipo (carpeta `secrets/`), que los guarda; la página no los vuelve a mostrar nunca, solo dice si están guardados y cuándo. Es una cuenta personal, que usted crea en el sitio de EUROCONTROL, no una clave de la aerolínea. Sirven para «Leer los procedimientos de …» (un aeródromo por gesto) y, en Datos, para «Actualizar» y «Leer con el EAD». EAD Basic es una herramienta de demostración con datos no operativos, para usar solo en simulación (el aviso sigue visible). «Borrar» los quita del lanzador. Un identificador o una contraseña rechazados suspenden el acceso EAD durante 24 h: compruébelos antes de guardar.

<a id="settings-ivao-app"></a>Bajo el bloque EAD Basic, un enlace lleva al asistente «Aplicación IVAO (conexión de los pilotos)» (la tarjeta del mismo nombre, grupo «Administración», o `#settings?card=ivaoapp`). Permite a los pilotos conectarse a IVAO por el relé de la compañía o por este equipo; su secreto se queda en el lanzador (carpeta `secrets/`), nunca en la página ni en los datos.

1. Abra la página de IVAO que indica el asistente (`https://developers.ivao.aero/create`; se necesita una cuenta IVAO).
2. Rellene el formulario: Name = el nombre de la compañía; App Type = Third Party; Active = Enabled.
3. Pulse «+ Add Redirect URL» una vez por cada dirección de retorno que lista el asistente, y péguela sin modificarla («Copiar» la da exacta).
4. Pulse Submit y copie en el asistente el Client ID y el Client Secret que muestra IVAO.

El lanzador escribe el Client ID y el Client Secret en `secrets/ivao_oauth.json`: no edita ningún archivo, y la página no los vuelve a mostrar nunca (solo dice si la aplicación está guardada y cuándo). «Probar» alcanza el documento de descubrimiento OpenID de IVAO; «Borrar» quita la aplicación. La clave API de la aplicación (`secrets/ivao.json`) es otro ajuste: la de una aplicación nueva se traslada a «Clave IVAO».

## La tableta junto al simulador

<a id="settings-lan-access"></a>Vuela en el equipo (X-Plane) y quiere el mapa en una tableta o un teléfono: en el equipo servido por el lanzador,
«Acceso del equipo» abre la aplicación Piloto a los dispositivos de la misma red local (o inicie `lancer.cmd --lan`).

1. **Abrir a los dispositivos de la red local**: la tarjeta muestra la dirección que abrir en el dispositivo, su
   código QR y un código de vinculación de 8 cifras. Windows puede pedir que autorice Python: acéptelo solo para
   redes privadas.
2. En la tableta, escanee el código QR con la cámara (o escriba la dirección) y luego introduzca el código. Se pide
   **una sola vez por dispositivo**.
3. La tableta ve entonces los datos del equipo, la posición del simulador en la insignia del vuelo y «Lanzador de
   <equipo>» arriba.

- **Solo en una red de confianza**: todo pasa por http, sin cifrado. En casa, sí; en una wifi pública o de hotel,
  nunca.
- El acceso se cierra con el lanzador, o con «Cerrar el acceso». Un dispositivo vinculado sigue vinculado; «Olvidar
  los dispositivos» vuelve a pedirles un código a todos (una tableta perdida, por ejemplo).
- En la tableta, la aplicación no funciona sin conexión y no usa su GPS: el navegador solo los concede en https. La
  posición viene del simulador del equipo.
- Un código sirve una sola vez y dura 10 minutos: «Código nuevo» da otro. 5 códigos erróneos desde un dispositivo:
  un minuto de espera; 30 en una hora: la vinculación se cierra hasta el siguiente «Código nuevo». «Olvidar», junto
  a un dispositivo (con su fecha de vinculación, en UTC), retira solo ese.
- Solo se abre la dirección principal del equipo; las demás (VPN, máquinas virtuales) solo con «Abrirlas también». Una
  dirección que no puede abrirse se nombra en la tarjeta; la ventana del lanzador dice por qué.

## Un repositorio git para data/

**¿GitHub o GitLab?** No es un ajuste: el proveedor se lee de la dirección del repositorio remoto y se muestra al principio de «Administración › Repositorio remoto de data/»; la tarjeta «Acceso a los datos» lleva allí.

En un puesto servido por el lanzador, en el nivel Completo, el botón «Repositorio remoto de data/» de la tarjeta
«Administración» muestra el repositorio remoto de `data/`: su dirección y su
rama. Para configurarlo o cambiarlo, escriba la dirección (`git@host:cuenta/repo.git` o `https://…`, sin contraseña ni
token dentro): «Comprobar» indica si el repositorio responde, «Guardar» lo configura. Hacia otra dirección distinta de la configurada, se abre una ventana Sí / No en el equipo, no en la página: la tarjeta lo dice antes del clic; respóndala (puede estar detrás de otras ventanas) y vuelva. Rechazada, cerrada o ya abierta: la tarjeta da el motivo y `data/` se queda tal cual. Es a propósito: una página trampa no debe poder enviar sus datos a otro lugar. Nada bloquea: un repositorio que no responde solo
se señala.

- **El acceso al repositorio** se configura en el equipo: una clave SSH para una dirección `git@…`, credenciales
  guardadas en Git para una dirección `https://…`.
- **El proveedor** de una configuración se elige (github o gitlab), nunca se adivina; el panel solo lee la dirección del repositorio remoto (GitHub, gitlab.com, framagit.org, o un GitLab autoalojado que la configuración del dispositivo nombra con el mismo host; si no, «Proveedor no reconocido»). En la parte superior del panel, «Proveedor: GitLab · proyecto grupo/proyecto» (el proyecto es un enlace a su página); para GitLab, el enlace «Tokens de los pilotos» lleva a la creación de los tokens de acogida; para GitHub, el panel propone introducir la dirección de un proyecto GitLab, porque la acogida por token de proyecto lo requiere. La página solo propone: cambiar de repositorio pasa, como siempre, por la ventana Sí / No del lanzador. La configuración exportada lleva siempre el proveedor (github o gitlab; un repositorio desconocido se rechaza, nunca se exporta como «other»), y el lado del piloto se abre sobre él. Una configuración antigua sin proveedor solo se acepta para github.com. Sin lanzador, una configuración GitLab se aplica en el dispositivo como una de GitHub.
- **Varios usuarios por git** necesitan este repositorio remoto: sin él, la casilla «Varios usuarios» no lleva a
  ninguna parte, y la tarjeta «Usos» lo recuerda.
- **Datos de este puesto ausentes o sin git**: la tarjeta «Acceso a los datos» abre una vía, en todos los niveles. Los datos de este puesto no forman parte del repositorio del código; se convierten en su propio repositorio git, enlazado al repositorio de datos. Escriba la dirección
  del repositorio de datos y, si hace falta, un usuario y una contraseña o token (nunca guardados por la página;
  «Recordar» los confía a Git en este equipo). Sin datos en este puesto, «Recuperar los datos» los clona; con datos que no están en un repositorio git, «Retomar los datos de este puesto en este repositorio» los enlaza al repositorio. La tarjeta sigue el trabajo
  y vuelve a leer el estado al final; un fallo se explica, nada se pierde.
- **Historial del repositorio reescrito** (por ejemplo para purgar archivos grandes): la sincronización de este equipo
  rechaza entonces toda fusión y lo dice; no se pierde nada. Aquí, «Retomar el nuevo historial» muestra primero lo que
  saldrá (sus commits, los archivos de datos trasladados), pregunta, guarda el estado anterior en una referencia local,
  traslada sus archivos de datos al nuevo historial y luego sincroniza. Un archivo fuera de los datos sincronizados
  nunca se vuelve a enviar.

## Crear una cuenta y un token

<a id="settings-github-token"></a>**Cuenta y token de GitHub (piloto).** ¿Aún sin cuenta de GitHub? Créela y luego cree su token para el repositorio de datos.

1. Vaya a https://github.com/signup, verifique la dirección de correo, elija un nombre de usuario sencillo.
2. Dé ese nombre al administrador: él le invita al repositorio de datos.
3. Acepte la invitación recibida por correo (https://github.com/<repositorio>/invitations).

**Repositorio de un usuario** (GitHub no permite un token de grano fino limitado a él): un token «clásico».

1. Inicie sesión en GitHub con la cuenta invitada al repositorio.
2. Abra https://github.com/settings/tokens/new?scopes=repo&description=SOG%20Pilote (un token «clásico», ya rellenado; o: su avatar › «Settings» › «Developer settings» › «Personal access tokens» › «Tokens (classic)» › «Generate new token (classic)»).
3. «Note»: SOG Pilot.
4. «Expiration»: «Custom», dentro de un año.
5. «Select scopes»: solo «repo» (ya marcada).
6. «Generate token» y cópielo enseguida: GitHub lo muestra solo una vez.
7. Péguelo en «Token personal». No lo envíe nunca en un mensaje.

Este token clásico abre todos los repositorios de su cuenta: si esa cuenta tiene otros, cree mejor una cuenta de GitHub dedicada al vuelo.

**Repositorio de una organización**: un token de grano fino.

1. Inicie sesión en GitHub con la cuenta que tiene acceso al repositorio.
2. Abra https://github.com/settings/personal-access-tokens/new.
3. «Token name»: SOG Pilot.
4. «Expiration»: «Custom», dentro de un año.
5. «Resource owner»: la organización.
6. «Repository access»: «Only select repositories» y luego el repositorio.
7. «Permissions» › «Repository permissions» › «Contents»: «Read and write» («Metadata» en lectura viene sola).
8. «Generate token» y cópielo enseguida: GitHub lo muestra solo una vez.
9. Péguelo en «Token personal». No lo envíe nunca en un mensaje.

Cuando caduque, cree otro de la misma manera. La organización debe aceptar los tokens de grano fino (ajustes de la organización › Personal access tokens).

<a id="settings-gitlab-pilot-token"></a>**Token de un piloto en GitLab, a mano (administrador).** Un token de proyecto por piloto; con el lanzador, «Crear su token» (pantalla «Tokens de los pilotos») lo crea por usted.

1. Abra la página de tokens de acceso del proyecto (Settings › Access tokens).
2. «Token name»: el trigrama del piloto.
3. «Expiration date»: 90 días aconsejados, 365 como máximo, nunca sin fecha.
4. «Role»: Developer.
5. «Scopes»: api, nada más.
6. Pulse «Create project access token» y copie el token enseguida: GitLab lo muestra solo una vez.
7. Compruebe que la rama de datos deja enviar a los Developers (Settings › Repository › Protected branches: «Allowed to push and merge» = «Developers + Maintainers», force push desactivado); si no, las escrituras fallan con un error 403.

Para retirar el acceso de un piloto: Settings › Access tokens › Revoke, en la línea de su trigrama.

## Configurar un piloto

**Preparar la configuración (administrador).** En la tarjeta « Administración » (nivel « Completo »), « Añadir un piloto » prepara la configuración de un piloto (véase « Añadir un piloto (administrador) » más abajo). Da **tres formas de la misma configuración**: el archivo sog-config-<TRI>.json, el enlace y su código QR; envíe la que quiera. El piloto escanea el código QR con la cámara de su teléfono: abre el enlace, que lleva al asistente. Contienen la aerolínea, el repositorio de datos, el trigrama y el modo de empleo del token, nunca un token ni un secreto; el propietario del repositorio (usuario u organización) figura en ellos, decide qué token crear. Para un repositorio GitHub, invite primero el nombre GitHub del piloto en el repositorio, con el derecho Write (el enlace lleva a la página de colaboradores del repositorio).

**Unirse a la aerolínea (piloto).** El código QR (escaneado con la cámara del teléfono: abre el enlace), el enlace, «Unirse a la aerolínea…» (tarjeta «Acceso a los datos»: el asistente sin configuración pide pegar el enlace recibido, o elegir el archivo) y la tercera tarjeta del tutorial del primer inicio abren el asistente «Unirse a la
aerolínea», una pantalla por paso: la configuración recibida; la cuenta (crearla si hace falta, con el enlace de
registro) y el nombre de usuario; la invitación que aceptar; el token, paso a paso (clásico para el repositorio de un
usuario, de grano fino para el de una organización); el token pegado y probado; los identificadores de red; por último
«Terminar y sincronizar», y luego los datos sin conexión. Las casillas marcadas quedan en el dispositivo: una tarjeta de
los ajustes propone retomar donde lo dejó. El tutorial «Unirse a la aerolínea» sigue los mismos pasos.

**Unirse a un proyecto GitLab (piloto).** Cuando la configuración recibida es un proyecto GitLab, no crea nada: ni cuenta, ni invitación, ni token. El asistente tiene solo tres pantallas: la configuración leída (aerolínea, proyecto), luego « Pegar el token » — pegue el token que el administrador le envió aparte (nunca en el enlace); su trigrama se lee de la configuración, no lo escribe — y « Terminar y sincronizar ». Sus identificadores VID, CID y SimBrief se rellenan más tarde en Ajustes › Identidad. Antes de aceptar el token, la aplicación pregunta a GitLab de qué token se trata. Un token personal (vale para todos sus proyectos) da una pregunta: prefiera el token de proyecto pedido al administrador; si responde « No », no se guarda nada. Un token sin fecha de caducidad (o a más de un año), o con más derechos de los necesarios, se señala con una línea de aviso, sin bloquearle. La tarjeta « Acceso a los datos » dice lo mismo de un token personal, sin pregunta: solo con su propio repositorio, un token personal es el adecuado.

**Nada más que el archivo.** Solo se configura lo que contiene la configuración, y el acceso solo se guarda una vez
probado el token; «Probar» dice qué falla: invitación aún no aceptada, token mal copiado o caducado, token sin derecho
sobre el contenido. Un token clásico abre todos los repositorios de la cuenta: para el repositorio de un usuario, se
aconseja una cuenta de GitHub dedicada al vuelo. Un archivo de otro formato se rechaza con un mensaje. La aerolínea solo
se escribe en el repositorio si aún no tiene una. En un puesto cuyo data/ ya sigue este repositorio, el asistente se
salta la cuenta y el token. Sin lanzador, la aplicación llega a un repositorio de GitHub o a un proyecto en una
instancia GitLab (gitlab.com): pegue la dirección del proyecto (https://gitlab.com/grupo/proyecto) y el token
de acceso de proyecto que le dio el administrador; el token solo se envía a esa instancia. Cuando la configuración recibida o el acceso del dispositivo es un proyecto GitLab, la tarjeta «Acceso a los datos» espera la dirección del proyecto y describe el token de proyecto (rol Developer, `write_repository`).

## Administración

**Las páginas de administración.** En el nivel «Completo» (tarjeta «Nivel»), la tarjeta «Administración», bajo «Acerca
de», reúne las páginas de administración y de prueba, **un botón por página**, cada una con una frase; en los demás niveles no aparece, y nada del administrador está en las demás tarjetas. En la
aplicación: el botón «Ajuste de los umbrales del mapa» (`#maps?tune=1`, solo lectura en un teléfono; abre la página de ajuste: para cada elemento del mapa y cada modo, los zooms en que aparece, guardados para la aerolínea, `airline/map_profiles.json`; un modo que nunca guardó toma los umbrales de un modo ajustado, la página lo dice; el control «Complejidad» del mapa solo desplaza el zoom), vuelta con la flecha de retroceso; el botón «Límite de la zona del vuelo», que despliega una casilla
«Mostrar la línea del límite de la zona del vuelo» (guardada al instante para la aerolínea, con los umbrales, en `airline/map_profiles.json`,
clave `edge`; la línea se muestra mientras no ajuste nada); el botón «Umbrales de pista en el mapa», que despliega una lista de 8 a 16: el zoom a partir del cual el mapa dibuja los umbrales de pista (guardado al instante para la aerolínea, mismo archivo, clave `runwayZoom`; 11 mientras no ajuste nada); el botón «Costes y mantenimiento», que despliega los valores por defecto de la aerolínea: el intervalo de la revisión menor y el de la revisión general (en horas), la moneda (elegida en una lista), el coste horario, el precio del combustible (por litro o por kilo) y la densidad del queroseno y de la gasolina de aviación; cada valor se guarda al salir de su campo, para toda la aerolínea; un campo vacío no tiene valor por defecto (en una densidad, el valor en gris es el que usa la suite), la ficha del tipo manda siempre, y cambiar la moneda no convierte nada; el botón «Añadir un piloto» (véase más abajo); en un puesto servido por el
lanzador, los botones «Repositorio remoto de data/» y «Claves API de la aerolínea (IVAO, EAD Basic)», que despliegan su ajuste (véase
«Un repositorio git para data/» y «Las claves API de la aerolínea»);
la hoja de ruta (`#roadmap`, que se abre en «Plan»: un total «n capacidades entregadas de m», un recuadro naranja que cuenta las preguntas por definir (cada una en una línea, al tocar), seis bloques plegados (Vuelo, Base, Misiones, Análisis, Equipo, Marco) con su «n entregadas de m», como máximo 7 líneas por función (en curso, anunciadas, por definir, luego entregadas); una capacidad en curso, anunciada o por definir, y una entregada que tiene una ficha abierta, llevan una temperatura, Frío, Templado o Caliente: tocar su línea la abre en tres botones de 44 px y un comentario («por qué esta temperatura»), escritos por el lanzador en `organisation/PRIORITES.json` o, sin lanzador, guardados en el dispositivo («no enviado»); como máximo 7 capacidades calientes, la octava está apagada con su causa escrita debajo; «Prioridades» muestra primero las capacidades calientes (abiertas), luego los seis bloques plegados en el orden del plan, luego las frías (plegadas), los errores bajo su capacidad, una enmienda bajo cada ficha); la recepción (`#recette`): una prueba funcional por ficha entregada, con «Válido», «Rechazado» y un comentario (obligatorio en un rechazo), escritos por el lanzador en `organisation/RECETTE.json`; un defecto ya conocido dice «en curso, no volver a probar»; una segunda pestaña «Por decidir (n)» plantea los puntos por decidir como test con campo libre (respuestas escritas por el lanzador en `organisation/DECISIONS_REPONSES.json`; sin lanzador, en el teléfono, o en un equipo cuyo lanzador no tiene carpeta `organisation/`, las respuestas y los veredictos salen por el repositorio de datos, y el equipo que tiene esa carpeta los añade sin gesto a sus archivos, ganando el más reciente («del teléfono»), y una entrada fechada más de 5 min en el futuro se ignora y se cuenta; una respuesta o un veredicto que no sale lo dice con una notificación, con su motivo); una pestaña «Lectores por corregir (n)», presente cuando hay observaciones sobre los lectores, las enumera una por línea (el archivo, la observación, «Se espera: …» y, si procede, «Bloquea: …») con dos gestos, «Tenido en cuenta» y «Entregado de nuevo», escritos como la respuesta a un punto por decidir; la línea se queda hasta que quede resuelta (la cierra el relevo una vez comprobada la entrega), y el número de la pestaña cuenta las que aún no se han entregado de nuevo; cada sección dice arriba lo que pide: probar, decidir, corregir; y el diagnóstico de la tarjeta «Acerca de».

**El asistente del administrador.** El botón « Asistente del administrador » (tarjeta « Administración », o la dirección `#settings?card=assistant`) lleva al administrador de la mano: seis pasos, en orden, cada uno con su estado leído de la instalación (hecho, por hacer, opcional, desconocido), una frase y un botón hacia la tarjeta que ajusta el paso. El primer paso por hacer tiene el botón de color. El repositorio de datos (un repositorio remoto para data/ y, con GitLab, su token de administrador en este puesto), la aerolínea (su nombre, en el módulo Sitio; su trigrama está en Ajustes › Identidad), la base aeronáutica (al menos una zona publicada), el primer piloto (« Añadir un piloto »), luego, opcionales, los dispositivos y las claves (IVAO, EAD). El estado de la instalación, tal como lo da el marco, está al final. El asistente no escribe nada: cada botón abre la tarjeta que ya existe.

**Añadir un piloto (administrador).** En el nivel « Completo », el botón « Añadir un piloto » de la tarjeta « Administración » (donde la exportación es posible) lo prepara todo para un piloto que aún no tiene nada. Escriba su trigrama, su nombre si quiere saludarlo, el idioma del mensaje y la dirección de la aplicación publicada, y pulse « Preparar »: obtiene el archivo, el enlace y el código QR (tres formas de la misma configuración), sus pasos y un mensaje listo para copiar, en el idioma elegido. Para un repositorio GitLab, sus pasos son: crear el token de proyecto del piloto (uno por piloto, nombre = su trigrama, rol Developer, ámbito `api`, fecha de caducidad 90 días aconsejados y 365 como máximo, nunca sin fecha), copiarlo enseguida (GitLab lo muestra solo una vez), comprobar que la rama de datos deja enviar a los Developers, y saber revocar (Settings › Access tokens › Revoke). Con el lanzador, « Crear su token » abre la pantalla « Tokens de los pilotos » con el trigrama ya escrito: el lanzador crea el token con el del administrador; los pasos a mano quedan plegados debajo. Sin lanzador, están abiertos. **Envíe el token aparte del mensaje** (otro canal, o péguelo delante del piloto): nunca va en el enlace ni en el mensaje. Para un repositorio GitHub, los pasos son los de la exportación.

<a id="settings-sources"></a>**Fuentes de datos.** El botón «Fuentes de datos» (`#sources`, nivel Completo) enumera las fuentes de datos aeronáuticos que la suite utiliza, considera o ha descartado: para cada una, lo que da, su licencia, su estado y un enlace que se abre en una pestaña nueva; para las que cambian con cada ciclo AIRAC (SIA, VAC, eAIP, CIFP), el enlace es el del ciclo vigente, escrito arriba de la pantalla. La pantalla no descarga nada. Bajo el botón de la tarjeta Administración, la dirección absoluta de la pantalla, para abrirla o guardarla en favoritos («Copiar el enlace»). Sustituye al laboratorio de datos, retirado el 28 de octubre de 2026.

**Los bancos, en un puesto.** Servidos por el lanzador, solo se abren en un puesto con lanzador (en otros sitios se
nombran sin enlace); rutas relativas a la raíz de la suite: `frame/aerodb/bench.html` y `frame/aerodb/offline_bench.html` (base aeronáutica, en línea y sin conexión),
`frame/store/test/` (capa de datos, contra el GitHub falso) y `modules/maps/test/render.html` (renderizado del mapa).

**Las páginas V2.** Ya no hay ningún botón en esta tarjeta: todas las páginas de la versión antigua (Ajustes › Mantenimiento, Primer inicio, estudio cartográfico…) están en la pantalla «Páginas antiguas (V2)» (`#legacy`), la última entrada de la columna de navegación de cada aplicación, en el nivel Completo.

## Conviene saber

- **Cuenta IVAO**: la tarjeta «Cuenta IVAO» vincula este dispositivo a su cuenta IVAO por el relé de la aerolínea (o
  el lanzador del puesto): «Iniciar sesión en IVAO» abre la página de IVAO y luego vuelve aquí. El relé guarda el secreto
  de la aplicación de la aerolínea; su token se queda en este dispositivo, renovado solo, nunca en una copia de
  seguridad. «Desvincular» lo borra y pide a IVAO que retire el acceso; si IVAO no puede, la suite le dice
  que lo retire en su cuenta IVAO. Sin aplicación IVAO configurada, el botón está apagado y la tarjeta dice dónde falta: en este
  puesto, Administración › «Aplicación IVAO» la configura (da la dirección de retorno que se declara en IVAO); en el relé,
  la configura el administrador.
- **Dispositivos**: una sola pantalla, Mantenimiento › «Dispositivos», para todos los dispositivos de los pilotos, vengan
  de la red local o del relé de la aerolínea (cuando el lanzador funciona como relé, detrás del proxy inverso del NAS, en
  https). Un piloto vincula cada dispositivo una vez con un código de 8 cifras que el administrador pide allí para su
  trigrama (una vez, 10 minutos, en uno u otro canal); sus escrituras llevan ese trigrama. Cada línea dice el canal del
  dispositivo; la de un dispositivo vinculado con el código de la consola dice «código de consola», y «Nombrar» le pone un
  trigrama. Un dispositivo perdido, o todos los de un piloto que se va, se revocan allí.
- **Actualizar la suite** (Administración, con el lanzador): elegir un canal — estable, preversiones o seguimiento del
  desarrollo —, «Comprobar» dice lo que cambiaría sin tocar nada, luego «Actualizar» (tras una pregunta). Nunca un paso atrás;
  rechazado si se modificaron archivos de la suite en este equipo, y mientras haya un trabajo del módulo Datos o una
  sincronización en curso (inténtelo de nuevo cuando termine). Los datos no se tocan. La versión que se toma es la que anuncia
  el repositorio de la suite: sus etiquetas no están firmadas, la confianza es la misma que la de una actualización hecha a
  mano con git. Es la que «Comprobar» mostró: si el canal cambió entretanto, no se escribe nada y el panel pide comprobar
  de nuevo.
  Después, cierre la ventana del lanzador y vuelva a ejecutar lancer.cmd.
- **Carpetas de este equipo** (Administración, con el lanzador): dónde están la suite, los datos, las descargas, las bases
  y fichas de Little Navmap en este equipo, la ruta en solo lectura y de dónde viene; «Abrir» muestra la carpeta en el
  explorador de archivos. Una ruta se cambia donde se indica, nunca aquí; X-Plane es desconocido para el lanzador.
- **Sitios que la suite puede contactar** (Administración, con el lanzador): los sitios que las páginas de la suite pueden
  llamar, solo lectura, ordenados por su origen (el código, la configuración, cada módulo, las páginas de herramienta, los
  que usted añadió), cada uno en un pliegue cerrado que dice cuántos sitios tiene (solo «Añadidos por usted» está abierto), todos por https; un sitio que el lanzador llama en lugar de la página lleva la mención «pasa por el lanzador». Un sitio
  se quita en Mantenimiento, nunca aquí.
  Un último pliegue, «Leído por el lanzador», dice lo que el lanzador lee por sí mismo, para qué sirve cada sitio y cuándo se lee (automáticamente, cuando un vuelo lo necesita, al abrir una pantalla que la línea nombra, o a petición suya).

<!-- generated:launcher-sites:begin (tools/help_sites.py --write ; do not edit by hand) -->
<!-- generated:launcher-sites:end -->
- **Tokens de los pilotos (GitLab)**: en la aplicación Maintenance, en el equipo del lanzador, «Tokens de los pilotos»
  crea un token de acceso de proyecto por piloto (con su trigrama, rol Developer, un año como máximo) y lo revoca. Tras
  «Crear el token», la pantalla solo muestra ese token, arriba: cópielo enseguida (no se volverá a mostrar), con lo que
  hay que decir al piloto y el enlace a su mensaje («Añadir un piloto»); la lista «Tokens existentes» queda plegada
  debajo, el nuevo figura en ella como «creado ahora mismo». El lanzador usa allí el token del administrador, que nunca muestra: un token de acceso personal de
  su cuenta de GitLab (Preferences › Access tokens), alcance api, con caducidad (un año como máximo), siendo esta cuenta
  Maintainer u Owner del proyecto. Péguelo en «Token del administrador», bajo la lista; «Probar el token del
  administrador» indica la cuenta, su rol, sus alcances y su caducidad; el título del bloque dice si hay un token puesto (su fecha, la
  instancia, el proyecto, la hora de la última prueba), nunca su valor. Un rechazo de GitLab se indica por su causa:
  token rechazado (ausente, caducado o sin api), cuenta que no es Maintainer, proyecto no encontrado. La rama de
  datos debe estar protegida, abierta al rol Developer y sin envío forzado (en gitlab.com la rama por defecto está
  reservada a los Maintainers): la
  pantalla lo comprueba, y «Abrir la rama a los Developers» lo hace tras una pregunta, planteada también antes del primer
  token. Un piloto cuyo token se rechaza al escribir lee «la rama main del proyecto no está abierta a los Developers».
- **Caducidad de los tokens (GitLab)**: la lista «Tokens existentes» dice de cada token «caduca el … · en 12 días» (nada antes de 5 días, naranja de 5 a 2 días, rojo la víspera, «caducó el …» una vez pasada la fecha); la fecha se vuelve a leer en GitLab cada vez que se abre la pantalla, no se guarda nada. En el equipo del lanzador, el bloque «Estado» de los Ajustes dice «2 tokens de piloto caducan pronto (el más próximo: …)»: el número y la fecha más próxima, releídos como mucho una vez al día, nunca un nombre. Para su propio token, el dispositivo guarda solo la fecha de caducidad que da GitLab (nunca el token), la relee como mucho una vez al día, la dice en el bloque «Estado» y, bajo 5 días (rojo la víspera; una vez caducado, la frase está arriba de los Ajustes y bajo la cabecera), una vez al día en una notificación. Un token rechazado solo se dice «caducó el …» cuando esa fecha conocida ya pasó: GitLab responde igual a un token caducado, revocado o desconocido. Con GitHub no se lee ninguna fecha (el navegador no puede leer la cabecera que la lleva).
- **El token**: en github.com, un token de grano fino, solo sobre el repositorio de datos, «Contents» lectura y
  escritura, 90 días como máximo; en GitLab, un token de acceso de proyecto (uno por piloto, con su trigrama), creado por
  el administrador. Nunca se vuelve a mostrar; no lo pegue en ningún mensaje.
- **Sus ajustes se quedan al cerrar el navegador**: la identidad, el token y la clave meteorológica se guardan en el mismo
  sitio del dispositivo, nunca sincronizados ni en una copia. Si Safari se los hizo perder igualmente (borra el almacenamiento
  de un sitio poco visitado), añada la aplicación a la pantalla de inicio: allí está mejor guardada. El diagnóstico
  («Copiar») dice si el navegador prometió no borrar (`storage.persisted`).
- **Cortar el acceso**: borra el token de este dispositivo; sus escrituras pendientes se quedan y saldrán cuando el
  acceso vuelva a configurarse. Teléfono perdido o robado: borre también el token en el alojamiento (github.com, gitlab.com…).
- **Ajustes de la V2**: si este navegador ya se usó para la V2, la tarjeta «Ajustes de la V2 encontrados» propone una
  vez retomar su identidad y su acceso.
- **Acerca de**: enlaces a esta ayuda y a la hoja de ruta (lo entregado, en curso, previsto), luego el
  diagnóstico, plegado: transporte, última sincronización, errores, árbol del repositorio, bases de referencia y base
  aeronáutica, línea por línea; «Copiar» lo pone todo en el portapapeles, para pegarlo en su mensaje y señalar un
  problema. El token
  nunca figura en él.

**La compañía.** En el nivel Completo (o con #settings?card=company), la tarjeta «Compañía» lista las compañías de data/airline/index.json y «Personal»: el nombre, el código, las redes (IVAO, VATSIM, sin conexión) y el número de aeronaves de la flota. La tarjeta se llama «Compañía de este dispositivo»: una lista de botones de opción, una línea por compañía (el nombre, el código, el tipo dicho con palabras —«Comercial», «Escuadrón SO» o «Personal»—, las redes y la flota). Tocar una línea la convierte en la compañía actual de este dispositivo (la elección es por dispositivo): solo cambian los botones de opción, la lista no se redibuja. Mientras el marco no sepa aún guardar esta elección, los botones están en gris y la tarjeta lo dice. Debajo, la ficha de la compañía elegida (las demás no tienen), desplegada: el **tipo** (dos botones de opción, una frase cada uno) y las **familias de misiones** (una casilla por familia: la sigla y el nombre), marcados según el tipo mientras no se marque nada; marcar o desmarcar escribe themes.json, al menos una familia queda marcada. **Añadir una familia** (una sigla de 2 a 8 letras o cifras, un nombre de 1 a 40 caracteres; ocho como máximo; se propone una **letra** libre para numerar los informes de la familia, rechazada con sus motivos si ya la tiene una familia de la tabla, M, D, X u otra familia añadida; una familia añadida antes de las letras recibe una letra libre propuesta, escrita solo cuando se fija) y **Añadir una serie** (una familia de la lista, un nombre; veinte por familia): el nombre escrito en el idioma de la pantalla se copia en los cuatro idiomas; la familia o la serie se quita con «Quitar». Siguen tres gestos, en este orden: «Crear una compañía» abre un **asistente en la misma pantalla**: el paso **Identidad** (el nombre; el código, propuesto según el nombre y editable, 2 a 8 letras minúsculas o cifras, nunca uno ya en uso; el **tipo**, Comercial o Escuadrón SO, Comercial preelegido; las redes) luego el paso **Familias de vuelos** (las del tipo, marcadas de antemano: desmarque lo que no vuela; si no toca nada no se escribe nada para las familias) luego el paso **Flota** («Flota · 2 aeronaves»: busque un tipo en la base de fichas, escriba la matrícula, «Añadir la aeronave»; «Quitar»; «Más tarde» si prefiere añadir las aeronaves desde Aeronaves) y después el **Resumen** en palabras («Rennes Motoculture · Comercial · IVAO · 1 familia · 2 aeronaves»). «Atrás» conserva todo lo escrito. **No se escribe nada antes de «Crear la compañía»**: entonces los ajustes, la flota (vacía) y, al final, la inscripción en la lista (una compañía solo aparece completa); un archivo existente nunca se sobrescribe. Si la creación se interrumpe, el mensaje dice qué está hecho y «Reanudar» termina sin sobrescribir nada. Al final, «Volar para esta compañía» la elige y abre Misiones. Si el código escrito ya tiene su carpeta pero la compañía falta en la lista, el asistente lo dice y ofrece **«Recuperar esta compañía»**: vuelve a la lista, no se escribe nada más. Veinte compañías como máximo; todo lo que se lee de data/airline/ se trata como texto no fiable. «Unirse a una compañía» abre otro asistente: pegue la página «Flota» del sitio de la compañía (o «Leer el portapapeles») y luego «Leer la página»; la pantalla muestra **lo que se ha leído** («4 aeronaves · 3 operadores»), el nombre y el código propuestos, el tipo («Escuadrón SO» por defecto), las redes y la dirección del sitio (opcional, https) **antes de escribir nada**; «Unirse» escribe entonces los ajustes, la flota leída y, al final, la inscripción en la lista. El paso «lo leído» dice también **cuántas misiones del registro ya tienen este código** («Registro: 2 misiones ya con este código») y sigue el código que escribe. Una compañía que ya está en la lista no se vuelve a unir: su flota se actualiza pegando en la pantalla del sitio de la compañía. En el equipo del lanzador, mientras su compañía siga en la raíz de data/airline/, la tarjeta ofrece **migrarla**: un código opcional (propuesto según el nombre), «Ver lo que se haría» (el nombre, la carpeta data/airline/<code>/, los archivos y su tamaño, la flota que estará vacía allí) y después «Migrar a «<code>»». No se borra ni se sobrescribe nada: los archivos actuales quedan como copia. En la ficha: sin tipo todas las familias vienen marcadas y la ficha invita a elegir el tipo; una compañía comercial tiene la familia Comercial (carga, pasajeros, vuelo en vacío, VIP, entrenamiento, tránsito, vuelos de prueba), un escuadrón las dieciséis familias militares. «Personal» (todas las familias) no tiene nada que ajustar.

<!-- fr: 8d65a88bd77f -->
