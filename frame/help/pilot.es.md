<!-- Fichier produit par frame/help/build_help.py : ne pas le modifier, modifier les sources (modules/<id>/help/). -->

# Piloto — manual

La aplicación Piloto reúne las herramientas para preparar y seguir un vuelo: combustible y nivel, mapa, informe, mis
vuelos, paso al sitio de la aerolínea. Funciona en un teléfono como en un ordenador, con o sin red.

## Primer inicio

- **Los verbos.** En un teléfono, la barra inferior ofrece cinco entradas: Preparar, Mapa, Meteo, Informe, Vuelos. Toque
  de nuevo una pestaña ya elegida cuando agrupa varias pantallas: se abre encima una pequeña lista (Preparar: Combustible y
  Fichas de rendimiento). En una pantalla, cada herramienta es un verbo de la columna izquierda. La dirección de una
  herramienta (`#fuel`, `#report`…) basta para volver a ella. Los Ajustes son el botón ⚙ de la cabecera. El nombre de la aplicación, arriba a la
  izquierda, abre la lista de aplicaciones: Piloto, Compañía (las misiones de la aerolínea) y, en el nivel Completo,
  Mantenimiento (el mismo avión en rojo); un toque pasa a ella.
- **Ver la demo.** En la primera tarjeta del tutorial, «Ver la demo» pone un vuelo de ejemplo (de Toulouse a Burdeos) como vuelo en curso de este dispositivo y abre Combustible sobre él: el cálculo, el mapa y el perfil, sin cuenta ni ajuste. Este vuelo se queda en este dispositivo: nunca se envía, y un vuelo que llega del depósito lo sustituye. «Nuevo vuelo» lo borra. El tutorial no está terminado: vuelve en el siguiente inicio.
- **Su identidad.** En ⚙ Ajustes, configure su trigrama y sus identificadores IVAO, VATSIM y SimBrief: las herramientas
  los usan para prerrellenar.
- **El nivel.** También en Ajustes, «Nivel» elige lo que muestra el menú: Descubrimiento, Habitual o Completo. Una
  herramienta oculta sigue accesible por su dirección.
- **La ayuda.** Cada herramienta tiene, bajo su contenido, un panel plegado «Cómo usarlo»; el botón ? de la cabecera (en un teléfono
  como en una pantalla) abre este manual en el capítulo de la pantalla en la que está.
- **El estado, en el botón ⚙.** En la cabecera, el botón ⚙ lleva un punto: verde cuando algo le espera (un vuelo
  iniciado, un informe por escribir), naranja (en un teléfono) cuando algo requiere atención: sin trigrama, escrituras
  pendientes, conflictos, un error de sincronización, sin conexión. Los Ajustes se abren con el bloque «Estado», que da el
  detalle: el vuelo en curso (toque para ir al Mapa), los informes por escribir de sus vuelos pasados (toque para abrir el
  informe ya rellenado), el trigrama que falta (toque para definirlo), el estado de los datos (última sincronización,
  escrituras pendientes, vía de intercambio usada), la base aeronáutica mientras no esté lista, el lanzador, «Sin conexión»
  cuando no hay red, la parte de la cuota meteorológica de 24 h utilizada (previsiones Open-Meteo), el fin
  del ciclo AIRAC cuando la base aeronáutica o los procedimientos publicados van por detrás del ciclo en vigor y, en un teléfono, la fuente de la posición durante un vuelo. En un teléfono, la cabecera se reduce al
  nombre, el botón ? y el botón ⚙. Si el lanzador del puesto desaparece con la página abierta, una notificación lo dice una vez («Lanzador sin respuesta») y, a su vuelta, «El lanzador responde de nuevo.».
- **Pantalla completa.** En el mapa (las herramientas de vista fija), un botón redondo al final de la columna de botones
  sobre el mapa oculta la cabecera y la barra inferior para dejar todo el sitio al mapa; el mismo botón o Esc los devuelven.
- **Teléfono en horizontal.** Girado de lado, el teléfono coloca la barra inferior como un carril de iconos a la izquierda (las
  mismas cinco entradas; un segundo toque en Preparar abre sus herramientas a la derecha del carril), conserva la cabecera, pone
  el bloque de datos del mapa como una columna a la derecha (toque su primera línea, o arrástrela hacia la izquierda, para
  ensancharla o estrecharla) y da al mapa toda la altura que queda. En pantalla completa, la columna se queda.

## Datos y sincronización

- **Posición y traza del vuelo.** Con el uso «varios usuarios», la posición real y la traza de su vuelo en curso (un punto
  por milla náutica o por minuto, con unos 100 m de precisión) se comparten con el grupo y quedan en el historial del
  repositorio; nunca van a un servicio externo sin un gesto suyo.
- **Primero sin conexión.** Todo lo que hace se guarda en el dispositivo y funciona sin red.
- **Solo en este dispositivo.** Sin intercambio marcado en Ajustes, nada sale a otro lugar: exporte de vez en cuando la
  copia del dispositivo (un fichero), es la única copia.
- **Varios dispositivos, o varios usuarios.** Marque el uso en Ajustes y configure el acceso (repositorio GitHub y token
  personal, o el lanzador de un puesto). Sus escrituras salen juntas en la sincronización: al inicio, cada 10 minutos en
  línea, o con el botón de estado arriba en la pantalla.
- **Conflictos.** Un fichero cambiado aquí y en otro lugar a la vez conserva su versión más reciente; la otra sigue
  disponible (botón de estado, luego «Conflictos») y puede recuperarse; «Visto» quita un conflicto de la lista y del recuento, «Marcar
  todo como visto» lo hace con todos a la vez.
- **El lanzador pregunta antes de enviar lo que borra.** En el equipo del lanzador, un paso que enviaría el **borrado** de un archivo seguido, o **más de veinte archivos cambiados a mano**, se detiene y le pregunta: una ventana lista los archivos, con «Enviar» (van a todos los pilotos, borrados incluidos), «Dejar como en el repositorio» (los archivos seguidos recuperan su estado del repositorio; un archivo nuevo nunca se borra) o «Más tarde» (no se envía nada, la lista no se vuelve a preguntar hasta que cambie). Las altas y las modificaciones se envían solas, como antes. Bajo los tres botones, «Descartar todo y tomar el repositorio» deja todos los archivos seguidos como en el repositorio, tras mostrarle lo que se perdería; nunca borra ni sobrescribe un archivo no seguido, y el estado anterior queda guardado en el repositorio local del equipo. Un dispositivo emparejado nunca recibe la pregunta: la respuesta pertenece al equipo. «Dejar como en el repositorio» guarda antes sus cambios en el repositorio local del equipo. Con el gesto «Sincronizar», la reconstrucción de una zona entera de la base aeronáutica (más de veinte archivos) también plantea la pregunta.

## Informar de un problema o hacer una petición

En la Ayuda, «Informar de un problema o hacer una petición»: elija un tipo (error, regresión, ergonomía, rendimiento, petición), escriba un título y lo que pasó (5000 signos); la pantalla de la que venía, el tamaño, el diseño, el idioma y la versión se anotan solos (nunca datos de vuelo ni claves) y se pueden desmarcar. En el puesto de la ergonomía, el informe se escribe de inmediato en el archivo de informes de la suite, con hasta tres capturas de pantalla (se quedan en ese puesto, no se publica nada); en cualquier otro dispositivo sale hacia el repositorio de la compañía con el próximo envío agrupado, sin correo. En un dispositivo sin lanzador (un teléfono, el sitio publicado) se pueden elegir o pegar hasta tres fotos o capturas (Ctrl+V; la frase que lo dice no se muestra en una pantalla táctil): cada una se ve como miniatura con su «×» antes del envío, una cuarta no se adjunta y una notificación lo dice, y cada foto se reduce en el dispositivo (1 600 px, posición GPS retirada) antes de ir al repositorio, legible por los pilotos de la compañía. Cuando el lanzador de un puesto no responde o es demasiado antiguo, el botón «Elegir archivos…» sigue mostrado, apagado, con su causa. Un toque o un clic en la miniatura de una captura adjunta, o en el puesto en la foto de un piloto, la abre en grande (nunca más allá de su tamaño real); «×», Escape o un toque al lado la cierra. «Mis informes», bajo el formulario, es la lista: un solo campo de búsqueda (sin importar acentos ni mayúsculas, cada palabra como inicio de una palabra; las palabras encontradas se resaltan) y, en el puesto de la ergonomía, los grupos Ahora, Después, Más tarde y Por clasificar, siete filas cada uno («Ver los n siguientes» para el resto); la búsqueda muestra también las fichas de la hoja de ruta que coinciden, con el número de informes vinculados. Una fila indica el tipo, el título, el estado en palabras, con color cuando dice algo («Ficha SOG-nnnn» en azul, «Hecho · SOG-nnnn» en verde, «Rechazado» en rojo; «enviado», «leído por la ergonomía» o «Sin ficha» quedan neutros; en el puesto, un informe «no enviado» está en amarillo: sale al abrir de nuevo esta pantalla; un informe de piloto por retomar dice «por comprobar» en amarillo), la fecha, la pantalla y la prioridad. Una fila abre la ficha del informe en la misma pantalla («← Mis informes» o el botón Atrás del navegador vuelven a la lista, el borrador del formulario se conserva): el contexto anotado, el texto, la ficha vinculada («Abrir en la hoja de ruta») y la respuesta de la ergonomía; en el puesto, la prioridad — la gravedad (Bloqueante, Molesto, Menor) y la frecuencia (Siempre, A menudo, Rara vez), elección suya, de la que se deriva el grupo: Ahora = Bloqueante, o Molesto y Siempre; Después = Molesto y A menudo, o Menor y Siempre; Más tarde = el resto — y los comentarios (5000 signos, «Añadir»). Un piloto ve los diez últimos informes de este dispositivo, su estado, la ficha vinculada y la respuesta, sin prioridad ni comentarios. Sin acceso, el informe se queda en el dispositivo («no enviado») y sale al volver el acceso.

<!-- chapter: fuel -->
# Combustible y nivel

Preparar el combustible de un vuelo y elegir su nivel: una aeronave, una ruta, un nivel, y sale el cálculo — rodaje,
combustible de viaje, reserva, combustible de bloque, tiempo de vuelo e inicio del descenso.

![El cálculo de combustible: el resultado en el paso 4, con combustible en calzos, combustible del trayecto, tiempo y comienzo del descenso](manual/img/fuel-quote.es.png)

## Cómo usarlo

<a id="fuel-quote"></a>La preparación sigue cinco pasos, en el orden en que se prepara un vuelo:
**1 Vuelo, 2 Ruta, 3 Meteorología, 4 Resultado, 5 Salida**. En un teléfono, la barra superior muestra un paso cada vez
(toque un número para ir a él, «Siguiente» al pie de cada paso); en una pantalla ancha, los cinco pasos están uno debajo
de otro. Todo se recalcula con cada cambio: corrija la ruta, y la meteorología, el cálculo y el viento siguen, sin botón
que pulsar. El resultado (combustible de bloque, combustible de viaje, tiempo, inicio del descenso) sigue visible abajo
en la pantalla en cada paso, con la procedencia del viento («viento: METAR LFRS», «viento: previsión ICON FL060»,
«viento introducido»). En un teléfono esta barra ocupa tres líneas: el contexto
(«FA50 · F-GXXX · Bloque · FL060→090→110→070 · viento ARPEGE FL060»: primero la aeronave del cálculo, «estimación del tipo» cuando ninguna ficha sirve, y un toque sobre ella abre la elección de la aeronave; luego la unidad del combustible, «lb · lb/h»; completo al tocar la línea), el combustible de bloque y tres teselas
«Trayecto», «Tiempo» y «TOD» (inicio del descenso). La pantalla se abre siempre en la pestaña «Cálculo»; las fichas se abren
con la pestaña «Fichas». Una ✓ marca un paso completado. Los niveles se escriben igual en todas partes: en FL a partir de
5000 ft (FL060), en pies por debajo (3500 ft).

**La misión.** Un vuelo preparado desde una misión lleva, arriba en la pantalla, la etiqueta «Misión <ID>»: abre la ficha de la misión sobre el paso (primero los riesgos, luego el resumen, los objetivos, los equipos y las zonas, cada una en el mapa), sin salir del paso; la cruz la cierra.

**Puntos impuestos por la misión.** Los encuentros, el objetivo y la fuente (carga de agua) de una misión son puntos impuestos de la ruta: en la lista de puntos llevan «impuesto por la misión» y no se suben, bajan ni quitan; si el texto de la ruta pierde uno, se vuelve a poner al salir del campo. Los demás puntos (tránsito) son suyos: añada o quite libremente los suyos entre ellos.

**Vuelo nuevo.** El botón «Nuevo vuelo», arriba en la pantalla, borra el vuelo en preparación (salida, llegada, ruta, procedimientos, nivel, OFP), tras una pregunta si ya contiene algo o está iniciado; la aeronave se queda. Cambiar un aeródromo por otro a más de 150 NM, o cambiar la salida y la llegada, también forma un par nuevo: se borran la ruta, los procedimientos y el OFP del vuelo anterior, y la pantalla lo dice. Un aeródromo cercano (una corrección) solo sustituye al anterior en la ruta.

<a id="fuel-step-1"></a>**1 Vuelo.** La aeronave va primero en el paso: sin ella no se calcula nada. La salida, la llegada y la alternativa (códigos OACI), la fecha del vuelo si quiere la previsión (TAF) en
lugar de la observación, la aeronave y el nivel de crucero (en FL); «Auto», junto al nivel, toma el que menos combustible consume en la ruta entre los niveles de la regla semicircular (hasta el techo de la ficha), dice «auto» y el tiempo de vuelo bajo el campo, y lo sigue cuando cambian la ruta, la aeronave o el viento, hasta que escriba un nivel. Si «Auto» está apagado, la línea bajo el nivel dice por qué: sin ficha de la aeronave (una estimación del tipo), «Crear la ficha» abre su creación; si la ficha existe pero le falta un campo (la velocidad verdadera de crucero, el consumo de crucero), la frase nombra ese campo tal como lo escribe la pantalla de fichas y «Completar la ficha» abre esa ficha en él. El cálculo hace lo mismo cuando falta alguno de ellos. No se inventa ninguna velocidad: sin velocidad verdadera leída (ficha, tabla, catálogo, SimBrief, estimación) no hay cálculo ni tiempo de vuelo; el plan de navegación conserva las distancias y las rutas, sus tiempos «—», y el mensaje OACI no se copia mientras falte la velocidad. Bajo cada código, una línea fija da el nombre del aeródromo para comprobarlo (« LFPO — Paris-Orly »; « desconocido » si el código no corresponde a nada). «⇄», entre la salida y la llegada, las invierte: es un nuevo par de aeródromos, se borran la ruta, los procedimientos y el OFP del vuelo de ida. Desde dos caracteres, un código, el comienzo de un nombre, una ciudad o un país (« LFP », « orly », « stockholm », « suecia », « usa »), el campo propone siete aeródromos como máximo: ↑ ↓ para elegir, Intro para validar, Esc para cerrar, o un toque; la lista se cierra al salir del campo, y escribir el código entero a mano funciona siempre. También se encuentra un helipuerto, por su código de lista (« LF418 ») o su nombre. El nombre puede escribirse entero («toulouse»): solo un código elegido o tecleado entra en la ruta, y un campo que se deja sin elegir vuelve al aeródromo guardado. La fecha del vuelo (introducida en la hora local del dispositivo) es un único valor, guardado en el vuelo actual: la meteorología del cálculo (TAF de los aeródromos, vientos y temperaturas en altura) se lee a esa fecha, el ETA del mapa parte de ella mientras el vuelo no ha empezado, y el deslizador de Meteo parte de ella; vacío significa ahora. La aeronave cabe en una línea: la aeronave elegida,
su matrícula, su indicativo y de dónde viene. Un vuelo nuevo toma la última aeronave elegida en este
dispositivo; sin elección, el cálculo espera. «Cambiar», justo después de la aeronave, abre la búsqueda (la última elegida primero): escriba una ficha, una matrícula, un indicativo
o un tipo. Los resultados llegan en este orden: sus fichas de rendimiento, las aeronaves de la aerolínea (su flota,
luego las conocidas por su diario), los tipos publicados y, en último lugar, el código tal como se escribió. Una
aeronave de la aerolínea toma su propia ficha si la tiene, si no la de su tipo, si no una estimación del tipo — el
cálculo la marca entonces «aproximado». La matrícula y el indicativo elegidos siguen al vuelo hasta el informe. Una matrícula francesa que la suite no conoce («F-BHHH») se busca en el registro francés cuando sale del campo (Intro, o al volver a él), nunca mientras escribe: cada tipo de la base que corresponde da una línea «registro francés» que se elige; la elección pone la aeronave en el vuelo y la guarda en su compañía «Personal» (nunca en la flota de una compañía), donde el campo la vuelve a encontrar, marcada «personal». Sin tipo reconocido, la línea del registro y «Crear F-BHHH — Compañía › Flota»; sin registro en este equipo, «Registro francés no depositado en este equipo.» una vez, con el enlace a Datos. En el teléfono responde el registro publicado en el repositorio de datos. La línea
«Crucero» indica de dónde viene el consumo; leído en la tabla régimen / consumo de la ficha, dice las dos filas de régimen y, cuando la tabla tiene varias altitudes, las dos curvas entre las que se interpola el nivel («2400 rpm entre 2300 y 2500 rpm, entre las curvas de 4000 y 8000 ft»). La tabla solo sirve si dos de sus filas con consumo enmarcan el régimen de crucero (o una fila está en ese régimen): si no, cuenta el consumo de crucero escrito en la ficha, nunca la fila más cercana prolongada.

Junto a la fecha, el reloj «+30» pone el vuelo dentro de 30 min (redondeado a 5 min; cada pulsación añade 30 min) y
«Ahora» vuelve a la hora actual: la meteorología de los aeródromos (el TAF si cubre esa hora) y los vientos en altura se
vuelven a leer en el acto.

<a id="fuel-theme"></a>**Familia y serie.** Bajo la fecha, «Familia» y «Serie» dicen lo que va a hacer: un vuelo de carga, de pasajeros, de ensayo, una misión SAR… Opcionales, las rellena la misión que prepara y solo proponen las familias de su compañía (una compañía comercial: CAT · Transporte aéreo comercial). El informe las toma y puede cambiarlas: olvidadas aquí, se eligen allí.

<a id="fuel-step-2"></a>**2 Ruta.** Escriba la ruta en el campo «Ruta» (Intro la valida), siempre visible: los puntos, las aerovías y los Un tramo directo se vuela a rumbo: su distancia y su rumbo son los de la loxodrómica, la línea recta del mapa. Cuando un directo a rumbo supera en más de un 2 % el círculo máximo (un trayecto largo en un solo tramo), una línea bajo la ruta lo dice: añada puntos intermedios, por ejemplo con «Calcular A → B». Cada punto de la lista puede llevar un tiempo en zona (⏱, en minutos): el presupuesto lo cuenta, una línea por punto, al consumo de espera de la ficha (si no, al crucero del nivel del punto), y las horas de los puntos siguientes se desplazan otro tanto. Preparado desde una misión, se toma el tiempo en zona de sus puntos; un intervalo («5 a 40 min») cuenta su máximo por defecto, y usted cambia el valor; una duración que la misión escribe de otro modo se dice («duración no leída»).
niveles, como en un plan de vuelo («LFBO/32L TOU UN460 NTS/F280 LFRN/28»). También puede pegar ahí un plan de vuelo OACI o la
lista de un OFP. Al salir del campo, la ruta se pone en limpio: en mayúsculas en una línea, sin DCT ni grupos
velocidad-nivel, la salida y la llegada en los extremos, un cambio de nivel escrito «/F280» tras el punto donde empieza.
Las aerovías siguen escritas (el cálculo sigue los puntos). Los puntos desconocidos se quedan en su sitio y se señalan
justo debajo; las coordenadas se escriben a la manera OACI («4530N00030E»). La línea siguiente da la distancia y el
rumbo verdadero, y de dónde vienen (la ruta, el OFP de SimBrief). Si la ruta no se resuelve, «Introducir a mano» abre
los dos campos. Con su identificador SimBrief configurado (⚙), «Último OFP de SimBrief» retoma de una vez la ruta, el
nivel, el viento medio y la aeronave de su último plan.

<a id="fuel-fpl"></a>**Copiar para Eurocontrol.** En el paso Ruta, «Copiar para Eurocontrol» copia el plan de vuelo del vuelo en formato OACI, listo para pegar en la validación de Eurocontrol; nada sale por la red, usted lo pega. El pliegue «Plan de vuelo OACI (revisión)» lo muestra: la ruta está convertida (sin los aeródromos, «DCT» entre dos puntos fuera de aerovía, «54/50» escrito «54N050W», un grupo velocidad-nivel al principio y en cada cambio de nivel, nunca dos veces el mismo, su nivel de diez en diez («F205» escrito «F200», y el pliegue lo dice); una STAR sigue a su punto de entrada sin «DCT»; nunca un guion: un tramo que la fuente nombra con dos aerovías unidas por un guion, el mismo trazado, se escribe con el primer designador, y el pliegue lo dice). El texto sirve para comprobar la ruta: la identificación es neutra por defecto («CHECK01», un campo la cambia, guardada solo mientras dure la página) y el equipo es supuesto (SDGRWY/S, PBN/B2D2, sin enlace de datos: puede quedar un error CPDLC). La salida es la hora del vuelo, si no ahora redondeada a los cinco minutos siguientes, dicho. No se inventa ninguna SID ni STAR: sin procedimiento, el pliegue dice que la conexión directa la juzga Eurocontrol; las rutas NAT, las rutas norteamericanas y los puntos del Atlántico Norte se dicen no comprobados por Eurocontrol. Un mensaje cuya forma falla (aeródromo, nivel, velocidad, ruta vacía, elemento de ruta fuera de la forma OACI, nombrado…) no se copia, y el pliegue dice por qué. La matrícula de la ficha de la aeronave va en la casilla 18 (REG/): Eurocontrol la exige; si la ficha no da ninguna, se escribe una matrícula neutra (CHECK01) y el pliegue lo dice. Un helipuerto sin indicador OACI («LF418») se escribe ZZZZ, y su lugar (posición y nombre dados por la base) va en la casilla 18: DEP/, DEST/ o ALTN/. En una ruta oceánica, la radio HF es obligatoria y el equipo supuesto no la lleva: la notificación de la copia lo dice, no se inventa nada. El campo « Tratamiento especial (STS/) » del pliegue elige UN solo motivo entre los del Doc 4444 (cada opción dice su código y un significado corto, y el significado completo se dice bajo el campo; « Ninguno » por defecto, nada se rellena de antemano, ni siquiera para una misión sanitaria): se guarda con el vuelo, se escribe STS/ al principio de la casilla 18, y « Nuevo vuelo » lo vacía.

<a id="fuel-networks"></a>**Presentar en IVAO o VATSIM.** En el paso Salida, bajo «Iniciar», «Presentar en IVAO ↗» y «Presentar en VATSIM ↗» abren la página de presentación de la red en una pestaña nueva, con el plan de vuelo prerrellenado (con su identificador de esa red en ⚙ Ajustes › Identidad); usted inicia sesión allí y valida: nada se presenta sin usted. Para VATSIM, el plan también se copia: péguelo si la página no lo ha recogido; demasiado largo para la dirección, la página se abre vacía y el plan queda copiado. Un campo rechazado por el control apaga el botón de VATSIM, con su causa; una ruta caducada sale tal cual, y la línea bajo el botón lo dice.

**Calcular y comprobar la ruta.** En un puesto cuyo lanzador lleva el cálculo de ruta, aparecen dos botones bajo el campo (si el lanzador se ha detenido desde entonces, el toque lo dice, «Disponible con el lanzador del puesto (no responde)», con «Reintentar»): «Calcular A → B» propone itinerarios de un aeródromo al otro (los puntos que escribió son pasos impuestos), con su longitud, el FL mantenido y el número de desviaciones de las reglas; tocar un itinerario lo muestra (resaltado aquí y en el Mapa, su detalle desplegado) sin tomarlo; «Elegir» escribe su ruta, su SID y su STAR. «Comprobar» analiza la ruta escrita tal cual: los segmentos erróneos se ponen en rojo en la lista de puntos con su motivo (RAD, FRA, suelo, techo…), y su número aparece en la barra de resultado; «N desviaciones de las reglas» se despliega en una línea por desviación: el segmento, la regla (el identificador RAD o FRA) y la frase del motor. Un itinerario cuyo control está incompleto por falta de datos se marca «control incompleto»: no está validado ni en desviación. Cada itinerario dice también su parte controlada: «controlado 22 % · incompleto 65 % · respaldo 14 %» («respaldo»: un tramo que el motor unió sin poder controlarlo), y un pliegue lista sus tramos por capa (SID, FRA, aerovías, STAR). Cuando no se puede calcular ningún itinerario, lo que el motor encontró viene aparte, bajo «Propuestas no validadas»: nunca dichas controladas, a verificar si toma una. La lista se abre entonces con «Ninguna ruta calculada» y la razón que da el motor; cada propuesta dice su parte controlada y se toma con «Tomar esta propuesta». Cada tramo dice su naturaleza con el trazo del Mapa: aerovía (continuo), DCT (discontinuo), FRA (punteado), SID, STAR, aproximación; «Leyenda», bajo la lista, las muestra todas. Los itinerarios se dibujan en el Mapa: junto al Combustible en una pantalla grande, o con «En el mapa»; tocar un trazado también lo muestra, la lista se queda. Su escritura nunca se sustituye sin «Elegir». Sin RAD importado en el puesto, un enlace lleva a su línea en Datos para importarlo. Es un precontrol de simulación, no una validación IFPS. «Elegir» toma el itinerario y cambia la ruta: las demás propuestas desaparecen al instante, aquí y en el mapa, y una línea dice el itinerario elegido. Desde la pulsación, los dos botones quedan ocupados y «Calculando…» cuenta los segundos a partir de dos; una segunda pulsación no lanza nada. Un cálculo de más de 3 s se indica bajo la lista, con su mayor parte («Calculado en 7,4 s — de ellos 6,8 s en el lanzador») y «Copiar el diagnóstico»: las duraciones, en milisegundos, para adjuntar a un aviso. Sin nivel en el vuelo, el motor calcula a su nivel por defecto: una línea lo dice en cabeza de la ruta («Nivel no indicado: ruta calculada a FL180 por defecto») con «Indicar el nivel», que lleva al campo Nivel del paso Vuelo; el FL de la línea de ruta lleva entonces «por defecto». El cálculo se hace al nivel del vuelo, si no al del presupuesto; un vuelo sin nivel toma el que usó el cálculo (el nivel de referencia de la ficha del avión, si no FL180 por defecto), escrito en el vuelo — el campo Nivel del paso Vuelo lo muestra — y dicho, para que el presupuesto y el plan de vuelo lleven el nivel de la ruta. Un itinerario tomado conserva el texto del motor tal cual. Solo los puntos que usted teclea (o añade a mano) y los que la misión bloquea son pasos impuestos al cálculo: una ruta que ya está en el campo o un itinerario tomado no impone ninguno. Una línea bajo los botones los nombra; bórrelos del campo para dejar el cálculo libre. El cálculo y la comprobación reciben las velocidades de su aeronave, tomadas del presupuesto: la TAS de crucero, y las tasas medias de ascenso hasta el nivel y de descenso desde él; son ellas las que dicen cuándo se alcanza el nivel, y por tanto qué aerovías y qué reglas de nivel se aplican. Sin prestaciones conocidas para la aeronave, la línea «Velocidades por defecto del motor» lo dice: sus niveles se juzgan entonces como los de un avión rápido.

**Primero la ruta principal.** «Calcular» muestra primero la ruta principal (unos segundos), con «Buscando variantes…»; las variantes se añaden debajo cuando el puesto las encuentra, la ruta principal no se mueve. Si la búsqueda falla o se detiene, la ruta principal se queda y la línea lo dice; «No se encontró otra variante» cuando no hay. Cambiar la salida, la llegada, el nivel o los puntos durante la búsqueda la detiene y vuelve a calcular. Un resultado ya calculado en este puesto vuelve enseguida: «De la caché, calculado a las 14:32Z» (y «Variantes de la caché» para las variantes). Sin el lanzador del puesto (el sitio publicado), el paso lo dice: «El cálculo de ruta necesita el lanzador del puesto.»

**Las propuestas se quedan.** Las rutas propuestas por «Calcular A → B», y aquella cuyo detalle está abierto, se quedan al pasar al Mapa, cambiar de pantalla o recargar la página, sin nuevo cálculo; se dice su hora («Calculado a las 14:32Z»). Se van al tomar una ruta, tocar «Cerrar las propuestas», lanzar un nuevo cálculo o cambiar la salida, la llegada o la aeronave. Cuando la base aeronáutica cambió desde entonces, al día siguiente para una ruta por los NAT o al cambiar el ciclo AIRAC, se dicen «caducadas» con la causa que ha jugado («Caducado (calculado a las 14:32Z): nuevo AIRAC»), y «Recalcular» donde el motor de rutas del lanzador responde, sin desaparecer. Si el ciclo vigente aún no está publicado, recalcular daría el mismo resultado: dicen «Base de un ciclo pasado: el ciclo vigente aún no está publicado.», sin «Recalcular». El texto de una ruta es el del lanzador, aerovía por aerovía, incluido un nombre de aerovía compuesto como las rutas norteamericanas («LUGEN N12A-N34B NEPIX»); «Elegir» lo escribe tal cual en el vuelo.

**Puntos NAT.** Un punto de las rutas del Atlántico norte se escribe como en el mensaje del día: «51/20» (51° N 020° W), «5030/30» (50° 30' N 030° W); se lee como una coordenada y se guarda tal como está escrito. Fuera del Atlántico norte, la barra conserva su sentido habitual (un punto y su nivel o su pista). Una ruta propuesta que toma las rutas NAT lo dice bajo su parte controlada («vía NAT A»), y en ámbar «caducada: rutas NAT del 13/11» cuando el cálculo tomó las rutas de otro día: vuelva a calcular con el mensaje del día. Cuando la salida y la llegada están a ambos lados del Atlántico norte, una línea encima de «Calcular A → B» dice el estado de las rutas NAT («Rutas NAT del 14/11, válidas hasta las 19:00Z», o «no leídas hoy»); en el puesto, «Leer las rutas NAT del día» hace que el lanzador las lea: la línea dice la lectura mientras se hace, luego las rutas leídas, o lo que la impidió (el puesto ocupado, un nuevo intento posible a una hora dicha tras un fallo, un mensaje sin rutas más recientes). Leídas las rutas, la línea dice los sentidos presentes y su ventana («Rutas NAT del 17/11: hacia el oeste 11:30–19:00Z; ninguna hacia el este») y, en el puesto, «Releer las rutas NAT» está siempre: la relectura dice lo que aportó («Releído a las 14:05Z: 8 rutas añadidas hacia el este.» o «mensaje del 17/11 sin cambios»), un minuto como mínimo entre dos relecturas logradas (dicho); nunca desde un teléfono emparejado. La línea dice también la hora de la última lectura, y al abrir la pantalla se releen las rutas leídas hace más de una hora. En cuanto se leen rutas más recientes, se retira una ruta propuesta por rutas NAT de un mensaje más antiguo (caducadas, o que empiezan antes del mensaje leído), con «Recalcular»; una ruta hacia el este de la noche, válida al día siguiente, es del mensaje leído y se queda. En el campo Ruta, el nombre de una ruta NAT entre dos puntos («NATG») y el nombre de la SID o la STAR elegida en Procedimientos («PARCH4») se conservan tal como están escritos: nunca «desconocidos». Los puntos que el motor situó para un itinerario tomado son conocidos por el campo, aunque la base que lee la página no los tenga. Cuando las rutas NAT del día están leídas y una ruta escrita en el campo no figura en ellas, una línea discreta lo dice («Ruta NAT G: ausente de las rutas del 16/11»). Sin el lanzador (el sitio publicado, un teléfono), la línea dice la fecha de la copia publicada desde el puesto, sin gesto: se actualiza desde el puesto.

**Travesía por una ruta NAT.** Una ruta NAT escrita entre su entrada y su salida («MALOT NATG 54/50») sigue, en el Mapa y en la distancia y el cálculo, los puntos de la ruta G del día leída, entre esos dos puntos. Cuando las rutas del día no están leídas, o la entrada o la salida no está en la ruta del día, la travesía queda trazada en directo y una línea lo dice («Ruta NAT G: rutas del día no leídas, travesía trazada en directo»). Para un vuelo que cruza el océano (un extremo al oeste de 35° W, el otro al este de 15° W), la búsqueda de «Calcular A → B» puede tardar hasta 20 segundos: la línea de espera lo dice. Una aerovía escrita que la base no une (una aerovía de una zona no construida, por ejemplo) queda como tramo directo, dicho por una línea fija bajo la ruta: «Aerovía N260B-N271B: no unida en la base, tramo trazado en directo». Para un vuelo así, la ruta calculada dice bajo su trazado de dónde viene cada una de sus secciones: «DOGAL–54/50: publicada, ruta NAT E del 16/11» para la travesía tomada tal como se publica, «EIDW–DOGAL: calculada» para una sección que buscó el motor. Cuando ninguna ruta NAT del día conviene, el motor crea una ruta libre entre la entrada y la salida: la línea dice «DOGAL–54/50: ruta libre, creada», luego, en un pliegue cerrado («6 rutas NAT del día descartadas»), cada ruta NAT descartada y por qué; sin hora de salida, una línea dice «Hora de salida no indicada: validez horaria de las rutas NAT no comprobada». Una línea en cabeza de la ruta, sin pliegue, dice entonces por qué, según las rutas NAT en el sentido del vuelo: la hora («Ruta libre: ninguna ruta NAT válida en la entrada al océano hacia las 09:21Z (rutas hacia el oeste: 11:30–19:00Z)»), el nivel, o ambos con su número; para un vuelo sin hora, termina con la hora de salida tomada, «Salida tomada a las 07:57Z (ahora).» Cuando el nivel está en causa y una ruta NAT descartada por el nivel pasa dentro de su ventana horaria, «Recalcular a FL340» (el nivel ofrecido más cercano al calculado) cambia el nivel del vuelo y vuelve a calcular; si no, no hay botón. Bajo «Calculado a las …», una línea gris dice lo que el control de simulación comprobó y lo que no (« Control de simulación: condiciones RAD comprobadas: 412, no comprobadas: 37, espacios desconocidos: 2 — no es una validación ») y cada itinerario dice «0 desviaciones controladas»; el pliegue «Lo que el control no cubre» lista, al abrirse, los espacios desconocidos de la base y las condiciones por examinar. Una ruta descartada por la hora por menos de una hora lo dice, con la hora límite de salida («por 9 min: salir no antes de las 07:31Z»). Las rutas NAT se juzgan en su paso por 30° oeste, como dice su mensaje: la línea de ruta libre lo dice entonces («a 30° oeste hacia las 13:10Z»).

El botón «Auto» junto al campo «Ruta» inscribe las aerovías entre los puntos: para cada pareja de puntos con nombre que se
siguen sin aerovía entre ellos, busca el camino más corto por las aerovías de la base publicada, abiertas al nivel previsto
(suelo y techo de cada tramo, con 100 ft de margen; sin nivel previsto, 6 500 ft, y una notificación lo dice), con entrada y
salida directas a 60 NM como máximo y sin desvío de más del 40 %. El texto pasa a «LFRS TSA01 UT460 TSA05 LFML»; los puntos
intermedios de la aerovía, que el texto no escribe, se guardan en los puntos (la distancia, el mapa y el perfil los siguen).
Una notificación da el resultado («3 aerovías inscritas, 254 NM») o «Ninguna aerovía útil entre X y Y». Límites: las aerovías
se toman en los dos sentidos (la base aún no lleva el sentido único), sin restricción fina de nivel ni SID / STAR; la ruta
sigue por verificar. «Auto» parte siempre de los puntos fijados —la salida, el final de la SID elegida, los puntos que usted escribió, la entrada de la STAR, la llegada— y sustituye lo que un «Auto» anterior había escrito: dos «Auto» seguidos dan el mismo texto, nunca una ruta que crece en bucle. Un tramo que pasaría dos veces por un punto, o que alargaría demasiado el conjunto, queda directo, y la notificación dice por qué («ninguna aerovía cerca de LACOU», «desvío de más del 40 %»). Cuando el nombre de la SID está en el texto, su final se escribe después («LFBO LACOU7B LACOU …») y el tramo del final al primer punto se rutea. Una aerovía que usted escribe entre dos puntos («GILUX A3 MOTAL») se lee siempre como aerovía, nunca como un punto del mismo nombre en otro lugar; solo se sigue si une de verdad esos dos puntos; si no, el tramo queda directo y una línea lo dice («A3 no une GILUX con MOTAL: tramo directo»). El texto de la ruta sigue sus procedimientos, en forma OACI: el nombre de la SID y luego su final tras la salida, la entrada y luego el nombre de la STAR antes de la llegada, «DCT» entre dos puntos sin aerovía («LFRS NTS1A NT102 DCT LUGEN … MEN01 MEN1A LFML»); la aproximación nunca aparece. Cuando el final de la SID no está en su ruta, una línea dice que se une por un directo («NTS1A sale por NT102: NT102 DCT LUGEN»). En sentido inverso, el texto se relee: escribir el nombre de una SID de la salida o de una STAR de la llegada la elige, borrarlo quita la elección. En la lista «Puntos (N)», cada procedimiento elegido es una sola fila plegada, en su color del mapa («SID NTS1A · 2 puntos», «STAR MEN1A via NEPIX · 4 puntos»): sus fijos se muestran con un toque, nunca al nivel de los puntos que usted escribió; el número cuenta sus puntos y estas filas. Cuando una aerovía une dos puntos pero no está abierta al nivel del tramo, la línea la nombra con su banda abierta, para que usted decida («A34 une LACOU con LMG, cerrada a FL260 (abierta de 6 500 ft a FL195): tramo directo»); «Auto» nunca la sigue de todos modos. Al escribir en el campo, desde dos caracteres de la palabra bajo el cursor, una lista propone (siete como máximo) las SID de la salida y las STAR de la llegada, las aerovías alrededor del punto anterior, los puntos y radioayudas de la base: ↑ ↓ y Intro, o un toque, escriben la palabra en el cursor; Escape cierra la lista. Las listas del paso se quedan, para el teclado y los lectores de pantalla.

El desplegable «Puntos» enumera los puntos reconocidos, de la salida a la llegada. Las flechas suben o bajan un punto en
la lista (la salida y la llegada solo cambian por sus campos), la cruz lo quita; el campo de abajo añade uno antes de la llegada: un identificador (radioayuda, punto,
aeródromo) o «NOMBRE latitud longitud». Cada punto intermedio tiene un campo de nivel opcional, en FL: es el nivel
mantenido a partir de ese punto, para un ascenso o un descenso por escalones. Un punto sin nivel continúa el anterior
(mostrado en gris); el vuelo sale al nivel del plan. El cálculo cuenta cada escalón (su ascenso o su descenso, luego el
crucero a ese nivel), el resultado muestra la sucesión de niveles (FL100 → FL120), y el descenso parte del último nivel.
Cada cambio reescribe el campo «Ruta» y se transmite de inmediato al mapa; una aerovía escrita se mantiene mientras los
dos puntos que la enmarcan sigan siendo vecinos y en su sitio.

«Mostrar el mapa» muestra el vuelo en el mapa: en un teléfono se abre el Mapa (el botón de la cabecera devuelve aquí);
en una pantalla ancha se abre al lado y sigue cada cambio. «Editar la ruta» en el mapa devuelve a este paso, con el
campo de la ruta listo para escribir. En una pantalla ancha, pasar el puntero sobre un punto de la lista de la ruta lo resalta en el mapa con sus dos tramos, sin mover el mapa.

**Pista, SID, STAR y aproximación.** Al final del paso Ruta, una tarjeta «Procedimientos» lleva un lado Salida y un lado Llegada, uno solo abierto a la vez. La cabecera de un lado nombra el aeródromo («Salida LFPO Paris-Orly») y lleva un solo gesto, «Elegir en el mapa» (bajo el nombre en un teléfono): el Mapa se abre sobre los procedimientos del aeródromo; lo que allí se elige —pista, procedimiento, aproximación— vuelve aquí de una vez, aplicado como una elección hecha aquí y anunciado en una sola línea; una familia que el Mapa no toca queda como estaba. Plegado, un lado se lee en una frase y una marca: «✓ pista 13R · MEN1A · ILS 13R» (completo), «!» mientras una línea espera su elección, «caducado» cuando todo está elegido sobre procedimientos de un ciclo pasado. Abierto, tiene tres líneas —Pista, Salida (SID) o Llegada (STAR), y Aproximación en la llegada—, cada una con su valor en palabras («13R — de cara 12 kt · cruzado 1 kt», nunca una flecha sola), su fuente en pequeño («METAR de las 13:54 Z, 130° / 12 kt», el enlace «Carta» del procedimiento elegido cuando la base conoce su carta oficial) y un botón «Cambiar» a la derecha, que abre la lista de esa línea solamente, en su sitio («Cerrar» la cierra). En la línea de un procedimiento, «Carta» abre su carta dibujada y «Datos» su página de datos (la tabla del AIP) cuando la base la conoce; una «carta» que solo es la página de datos no se llama «Carta». La aproximación se dice en palabras («ILS 13R», aunque la base la llame «I13R»), con el indicativo y la frecuencia de su radioayuda cuando la base los tiene («TST 110,30», la línea completa —eje, DME— al pasar el puntero). La lista de pistas pone en cabeza la mejor orientada («la mejor orientada»), luego las demás por viento de cara decreciente, marca el viento de cola («viento de cola») y deja al final una pista que ninguna salida (llegada) publicada sirve («ninguna salida publicada»). Cuando la pista elegida tiene viento de cola, su línea pasa a aviso («31L — de cola 12 kt») con «Tomar la 13R (viento de cara)»; una pista con viento de cara que no es la mejor orientada mantiene una línea tranquila, con la mejor orientada propuesta debajo. Una aproximación se lee en palabras, RNAV y RNP incluidas («H01LZ»: «RNP AR 01L Z»). Al pie, plegado, «Fuente y cartas»: la fecha de la lectura («leído el 29/10 16:53Z») y «Releer», las páginas sin leer, la lectura del suelo, «Todas las cartas del aeródromo» (la página del aeródromo en el AIP oficial de su Estado —eAIP del SIA, ENAIRE, AirNav Ireland— en una pestaña nueva; nada para un Estado cuyo AIP la base no conoce). Un aeródromo sin procedimiento leído muestra su línea de lectura, siempre visible. La misma tarjeta una vez iniciado el vuelo, en el paso Salida. Cada lista viene de aerodb y muestra todos los procedimientos del aeródromo en una sola lista ordenada por pista y luego por nombre (la pista figura en el texto solo si no hay pista elegida y el procedimiento sirve solo una: «OPALE 2E» una vez elegida la pista). Nada está prohibido: un procedimiento en conflicto con su elección se marca con ⚠ (una SID, STAR o aproximación que no sirve a la pista elegida; sin pista elegida, una STAR que no sirve a ninguna pista de la aproximación elegida; el motivo está en la información emergente — una STAR que no enlaza con la aproximación no es un conflicto: el Mapa las une con un trazo discontinuo) y aun así puede elegirlo — el ⚠ y la información emergente bastan, ninguna notificación lo repite. «caducado» (gris) al final de una etiqueta significa leído bajo un ciclo pasado, ⚠ (naranja) en conflicto. En cada lista, lo compatible con su elección va primero y los ⚠ después; en la lista de pistas van primero las de la SID o la aproximación ya elegida. Un procedimiento que la fuente no supo leer bien (sin nombre o dudoso) nunca se ofrece: la línea discreta del lado dice cuántos no se leen («3 sin leer»: las páginas no leídas y los procedimientos por verificar del archivo leído). Si los datos del aeródromo no traen ninguna ficha de pista, las pistas ofrecidas son las que nombran sus procedimientos. Cada pista lleva el viento del METAR conocido del aeródromo (el del paso Salida): «13R — ↓ 12 kt · ← 6 kt»: la flecha muestra hacia dónde sopla el viento, con la pista vista hacia arriba como en final (↓ de frente, ↑ de cola, ← viento de la derecha, → viento de la izquierda). En verde un viento de frente; en naranja un viento de cola de hasta 5 kt o un cruzado de más de 10 kt; en rojo un viento de cola de más de 5 kt o un cruzado de más de 20 kt (o del límite de la ficha de la aeronave cuando la tiene); la razón en la información emergente. Sin METAR, no se muestra nada. El título de cada lado termina con el resumen de la elección, el mismo texto que el panel del Mapa: «13R · ↑ 12 kt», «MEN1A via NEPIX», «I13R» («SID ninguna» para una salida sin SID). Elegir una STAR o una aproximación que sirve una sola pista fija esa pista; una STAR ofrece sus transiciones, una aproximación sus transiciones de aproximación. Una aproximación se lee corta, su tipo y su pista («ILS 06», «RNP 06»; el nombre publicado en la información emergente). Una aproximación ILS dice, bajo la lista, la ayuda que la base lleva: «ILS 25 · DO 109.35 · eje 246° · DME» (indicativo, frecuencia, eje); nada cuando la base no la lleva; el resumen plegado de la llegada conserva su indicativo y su frecuencia («I13R · TST 110.30»). Los segmentos de aproximación inicial que el SIA publica aparte («INA RNAV RWY 06») nunca son filas: son las transiciones de todas las finales de su pista, «via ODILO 1A» (el IAF y luego el nombre publicado), y «—» sigue siendo el directo al IF. La primera opción, «—», significa «no elegido»; «ninguna» es una elección real (una salida directa, sin SID). Un procedimiento del respaldo X-Plane del puesto va el último, marcado «X-Plane, local»; uno leído en un ciclo anterior termina en «caducado» (volver a leer). En un aeródromo sin procedimiento publicado, la línea discreta lo dice («ningún procedimiento publicado · Leer los procedimientos de LFXX»): un aeródromo por gesto, nunca en silencio. Si el Estado no publica sus procedimientos en tablas (imágenes, solo etiquetas…), la línea lo dice y propone Navigraph y ChartFox en lugar de una lectura abocada al fracaso; un Estado legible bajo demanda ofrece «Leer bajo demanda». Cuando falta la zona de la base (no instalada, por reconstruir, o sin puntos ni aerovías), la misma línea lo dice, ofrece «Añadir» o «Actualizar» en Datos y cita los recursos de este equipo: Little Navmap si está, Navigraph, ChartFox. Un aeródromo que ya tiene procedimientos muestra, en esa misma línea, la fecha de su última lectura («leído el 29/10 16:53Z», seguido de «caducado» si es de un ciclo anterior) y luego «Releer»: el mismo gesto, que sustituye el archivo leído. La misma línea dice cómo está el suelo del aeródromo (calles de rodaje y estacionamientos, leídos con sus procedimientos, para el Mapa): «Leyendo el suelo…», «Suelo leído», o «Suelo no leído» y por qué, con «Reintentar», que vuelve a leer solo el suelo; son las palabras del panel Suelo del Mapa. Un aeródromo francés se lee en el eAIP del SIA, sin cuenta; un Estado cuyo AIP publica tablas de procedimientos, en EAD Basic (credenciales configuradas en el puesto); para cualquier otro Estado, el mensaje dice que no hay ninguna tabla publicada. Sin lanzador, o en un dispositivo emparejado con el puesto, la lectura se hace en el puesto —el mensaje lo dice— y el OFP de SimBrief sigue siendo la fuente del vuelo. Una vez elegidas la SID y la STAR, el cálculo corre sobre el camino «ruta + procedimientos» (con la distancia de la SID y la STAR) y el Mapa los traza con sus altitudes y velocidades; sus restricciones de altitud no entran en los escalones del cálculo, se leen en el perfil vertical, que mantiene el crucero hasta que debe empezar el descenso y ya no vuelve a subir una vez empezado. «Último OFP de SimBrief» propone su SID y su STAR solo para los lados que aún no ha elegido («ninguna» es una elección): nunca sustituye su elección y dice lo que ha rellenado, una línea por lado («Llegada: STAR — → LERG1R»). Las elecciones hechas seguidas se escriben una sola vez, un momento después de la última. La tarjeta se abre plegada, para leerse sin desplazarse: una línea de resumen por lado («Salida LFRS · 03 · NTS1A», con «En el mapa»); un toque en la línea, o en ▸, despliega sus listas y su línea secundaria («Releer», «Cartas»), un lado a la vez. Un lado sin procedimientos queda desplegado: su línea ofrece la lectura. Con un METAR de viento dirigido (3 kt o más), la pista del viento de cara más fuerte se dice primero — «Pista probable: 31L (METAR 1230Z, viento 310/12)» — con «Tomar la pista probable»; nunca se pone sola, y no se dice nada con viento en calma o variable. Cuando la compañía vuela en IVAO o VATSIM y usted tiene su identificador en esa red, el ATIS del aeródromo se lee al abrir el paso (y con «Leer la meteorología de los aeródromos»): su línea lo lleva todo, primero: «ATIS F · VATSIM · pista 25 · QNH 1016 · 130° / 12 kt · 1655Z», con «Tomar la pista del ATIS» cuando su pista no es la del vuelo; es entonces el único gesto propuesto (la elección del control): la sugerencia por el viento del METAR solo aparece sin pista de ATIS. Solo se toman la pista, la letra, el QNH, el viento y la hora, y solo de una expresión reconocida («ARR RWY 25», «RWY IN USE 25», «QNH 1016», «ALTIMETER 2992» convertido a hPa, «WIND 130/12KT»…); un ATIS de más de 90 min, o que se contradice, no se dice. En la llegada, la línea «Aeródromo» da la altitud del aeródromo (la base) y el QNH: primero el del ATIS, el del METAR con su hora cuando difiere («Altitud 69 ft · QNH 1016 (ATIS IVAO K) · QNH 1015 (METAR de las 14:25 Z)»); sin METAR ni ATIS, «QNH desconocido». Estos valores se guardan en el vuelo, con su hora y su fuente, para el seguimiento y el informe — solo cuando lee la meteorología de los aeródromos, inicia el vuelo o vuelve a leer los procedimientos, nunca solos; mientras tanto la pantalla puede mostrar valores más recientes. La ruta también se puede pegar en el formato de los planes de vuelo de las herramientas, con la pista: «LFPO/07 OPAL2E OPALE DCT … LFML/31R» fija la pista de salida, la SID, la STAR y la pista de llegada; una pista elegida se escribe igual tras su aeródromo. Una pista que el aeródromo no tiene se indica y no se elige nada; borrar «/07» quita la pista, y se dice. Un grupo de velocidad y nivel al principio («N0450F350») se ignora, y se dice: el nivel sigue siendo el del paso Vuelo.

**Procedimientos a comprobar.** Una SID, una STAR o una aproximación cuya lectura es dudosa (filas o valores de la tabla de codificación no leídos, una geometría que no cuadra…) se propone igualmente, marcada «⚑ a comprobar», su razón en la información emergente: puede elegirla a mano, nada la elige por usted. Una ficha sin nombre no se ofrece nunca. Las aproximaciones que el AIP solo da como carta (sin tabla de codificación) se dicen bajo las listas, «Solo carta en el AIP», cada una con su carta. Un procedimiento leído en parte lo dice en su línea: «leído en parte, no contado en la distancia: ver la carta» cuando nada de su trazado está leído (ni trazado ni contado), «leído en parte: el resto se lee en la carta» cuando su trazado está leído (trazado y contado), «leído en parte, tramo no leído contado en línea recta: ver la carta» cuando un tramo no está leído (trazado en la carta, contado en línea recta). Elegido, un procedimiento a comprobar dice su motivo en una línea bajo su lista, y el resumen plegado del lado lleva «⚑» después; la carta lo traza punteado. Tras las aproximaciones codificadas, cada aproximación que el AIP solo da en carta tiene su línea («NDB RWY 13L — solo carta en el AIP · carta»), leída con la lista abierta, y se puede elegir: la línea Aproximación dice entonces «VOR 31R — por su carta: ni trazado ni distancia» con su carta, y para un ILS o un LOC el indicativo y la frecuencia leídos en la base al mostrarse (nunca guardados en el vuelo). Elegir una aproximación codificada la sustituye, y al revés; una carta que ya no está en la base se dice («su carta ya no está en la base»), nada se borra. Una aproximación de la que la base solo tiene el tramo final (FAF y umbral) se dice «— solo tramo final». «Ninguna aproximación publicada» solo se dice cuando el AIP realmente no publica ninguna.

**Procedimientos leídos de Little Navmap.** Un procedimiento leído en la base de Little Navmap de este equipo lleva «Little Navmap, leída en este equipo» en la lista; elegido, una línea de aviso lo repite bajo las listas («⚠ Leída de Little Navmap en este equipo, para su uso personal») y la línea de resumen del lado lleva «⚠ Little Navmap», también plegada. Ya antes de cualquier elección, un lado cuyos procedimientos vienen de Little Navmap lo dice bajo sus líneas, y las líneas Llegada, Salida o Aproximación llevan «Little Navmap, leída en este equipo». Mientras la pista está «por elegir», la línea Pista dice el METAR en cuanto se lee y propone la pista mejor orientada: un METAR del aeródromo ausente de la última lectura se vuelve a pedir solo (cada 15 s como mucho, cuatro veces). Un aeródromo cuyos procedimientos aún no están lo dice en su lado: «Leyendo los procedimientos de LFML…», y tras unos segundos «aún no leídos; se leen desde el puesto» o, cuando GitLab limita las solicitudes, la misma frase que la banda; el otro lado y lo ya leído siguen en pantalla. Se queda en este equipo: el vuelo solo guarda su nombre, ninguno de sus puntos. Los archivos para X-Plane y MSFS lo llevan como los demás procedimientos.

**Puntos leídos en X-Plane.** Un punto que la base no conoce puede encontrarse en la carpeta de X-Plane de este equipo («Añadir un punto», el campo Ruta, «Directo a un punto»): se coloca y cuenta en la distancia y el cálculo como los demás, pero su posición se queda en este equipo. El vuelo escrito para el grupo solo guarda su nombre: en otro equipo, este punto no tiene posición mientras ninguna fuente oficial la dé.

**Leer desde Little Navmap.** Para un aeródromo sin ningún procedimiento en la base (KDEN, por ejemplo), en un equipo donde el lanzador encontró una base de Little Navmap, «Leer desde Little Navmap» lee sus procedimientos en esa base, a través del lanzador. Antes hay que marcar el uso personal en Datos › Fuentes con licencia personal; si no, una línea lo recuerda y no se lee nada.

**Salidas del Reino Unido.** Para una salida de un aeródromo del Reino Unido (EGLL, por ejemplo), en el puesto del lanzador, «Fuente y cartas» ofrece «Leer las salidas en el paquete del Reino Unido»: el lanzador lee el paquete eAIP de NATS que usted descargó y descomprimió en Descargas (uso personal marcado en Datos). La respuesta se dice en la línea: el número de SID leídas, el uso personal por marcar, el paquete no encontrado o la razón de un fallo. Lo que el equipo tiene se sigue diciendo tras recargar («2 SID leídas en parte el 16/11 09:00Z»), y el gesto pasa a ser «Volver a leer las salidas en el paquete del Reino Unido». Estas SID se leen en parte (punto de salida, pista, niveles): se eligen como las demás, marcadas «en parte», y su línea dice «trazado no leído, ver la carta». Otro procedimiento leído en parte (una STAR, una aproximación) se elige igual, y su línea dice «leído en parte, no contado en la distancia: ver la carta»: tampoco está trazado en el Mapa; una lectura cuyo ciclo no pudo fecharse dice «ciclo desconocido». Bajo la línea SID (salida) y la línea STAR (llegada), «Cartas SID del AIP» y «Cartas STAR del AIP» enumeran las cartas que publica el AIP del aeródromo, cada una por su rótulo («AD 2.EGLL-7-1») y abierta en una pestaña nueva: no se eligen, nada se lee de ellas. La pista y la SID elegidas tienen su carta en su línea, y la página del aeródromo aparece en «Fuente y cartas» una vez leído el paquete.

**Niveles y puntos de los procedimientos.** Cuando los puntos de la ruta llevan un nivel («/F180») y el plan otro, una línea bajo el nivel lo dice con el ascenso y el crucero que resultan («Puntos a FL180, plan a FL320: 0:36 de ascenso para 0:09 de crucero»); «Alinear los puntos con el plan» quita los niveles de los puntos. En la lista de puntos, cada punto de una SID, una STAR o una aproximación elegida tiene su campo de nivel: un nivel puesto lo sigue el perfil (y el Mapa); por encima del techo de la ficha, o demasiado pronunciado para alcanzarlo, se rechaza y la pantalla dice por qué. Un nombre de la ruta que ninguna base conoce pero que lleva el procedimiento elegido (BEPAN de la BEPA4E) toma la posición del procedimiento; si sigue desconocido cerca de un aeródromo en torno al cual la base no tiene ningún punto publicado, la línea lo dice. Un nombre que llevan varios puntos (homónimos) toma el más cercano al punto anterior (un código de aeródromo sigue siendo el aeródromo), y la línea bajo la ruta lo dice, igual que un salto de más de 1 000 NM de un punto al siguiente. Un nombre cuyo único lugar conocido está muy lejos de la ruta (más del doble de la distancia directa, más 400 NM) no se coloca: la línea lo dice, y la base de su zona quizá esté incompleta. Un punto desconocido dice el estado de su zona: base no instalada («Añadir»), falta el archivo del ciclo («Actualizar») o una fuente sin puntos ni aerovías. Una STAR publicada una vez por pista sigue la pista elegida.

**Un aeródromo nunca es un punto de la ruta.** Si el texto de la ruta empieza todavía por la antigua salida tras un cambio de aeródromo (o termina con la antigua llegada), ese aeródromo no se lista, «Auto» no lo enruta ni se vuelve a escribir: el vuelo sale siempre de su salida. Otro aeródromo en medio de la ruta se queda (una ruta VFR puede pasar por uno). En la lista de puntos, un nombre de la ruta que ninguna base conoce se queda en su sitio, sin posición, con su motivo («desconocido en la base», o «ningún punto publicado alrededor de EIDW» cuando falta la zona): la lista muestra toda la ruta, nunca menos.

<a id="fuel-step-3"></a>**3 Meteorología.** El viento (dirección e intensidad) y la desviación ISA. Sin dirección, o sin viento alguno, el
combustible de bloque se da como horquilla. El viento se cuenta tramo a tramo, con el rumbo de cada uno (el viento previsto en sus dos extremos cuando se ha leído, si no el del vuelo), con la deriva: un fuerte viento cruzado también frena; la barra de resultado dice «viento por tramo». «Leer la meteorología de los aeródromos» muestra la salida, la llegada, el
alternativo y los aeródromos a lo largo de la ruta: todos los que están a menos de 10 NM a cada lado de la ruta (radio
ajustable en los ajustes del cálculo) y tienen un METAR o un TAF; los demás se ignoran. Cada aeródromo indica su
distancia desde la salida (el alternativo, desde la llegada); si son más de dos, los aeródromos intermedios quedan
plegados bajo la salida, la llegada y el alternativo. Para cada uno, lo que cuenta para el vuelo: la categoría (VFR,
MVFR, IFR, LIFR, en color), el viento y sus componentes de cara y de costado en la pista principal del aeródromo (el
sentido más cercano al viento), el techo de nubes, la visibilidad, la temperatura y el QNH, y un aviso cuando se
anuncian CB o TCU; el mensaje bruto está plegado. Con una fecha de vuelo, responde el TAF si cubre esa hora (y sus
cambios temporales), si no el METAR. Marque «Meteorología real» para que el viento del cálculo pase a ser la media de
los vientos de los aeródromos de la ruta (salida, aeródromos intermedios, llegada), tramo por tramo y ponderada por su
longitud — una aproximación a partir del viento en superficie, indicada bajo los campos. Sin conexión, los últimos
valores leídos siguen mostrados con su hora.

«ISA ±» es la desviación de temperatura respecto a la atmósfera estándar, en °C: cambia la potencia disponible, la
velocidad verdadera y el techo. Una vez leída la meteorología, la línea de debajo la calcula a partir del METAR de la
salida — su temperatura menos la temperatura estándar del aeródromo (15 − 1,98 × elevación del aeródromo en miles de
pies) — y «Usar ISA …» la lleva al campo. La desviación elegida se guarda en sus ajustes: el vuelo siguiente parte de la
misma. Una vez leída la previsión en altura, una segunda línea propone la desviación al nivel planificado, promediada a
lo largo de la ruta («ISA −5 a FL060 según la previsión ARPEGE»); con «Meteorología real», el cálculo toma esa, como el
viento. «Leer la meteorología de los aeródromos» dice «Leyendo…» durante las consultas.

«Leer la meteorología de los aeródromos» lee también la previsión en altura (Open-Meteo, sin clave, con o sin lanzador)
en los puntos de la ruta: la tarjeta «Vientos y temperaturas en altura» da, para cada punto, el nivel planificado
(incluidos sus escalones), el viento, la temperatura y la desviación ISA a ese nivel, con el modelo (Météo-France AROME
/ ARPEGE sobre Francia, ICON en el resto de Europa, GFS más allá), la hora prevista (la fecha del vuelo, si no ahora) y
la hora de la pasada. Con «Meteorología real», el viento del cálculo pasa a ser la media de esos vientos al nivel
planificado, a lo largo de la ruta, en lugar del viento en superficie de los METAR; la línea bajo los campos lo indica.
Los mismos vientos van al Mapa, que los dibuja como flechas. Sin conexión, se mantiene la última previsión leída. Cuando
cambian la ruta o la hora, el viento en altura anterior se mantiene, marcado «previsión en curso…», hasta la nueva
previsión; si no llega, el viento en superficie de los METAR toma el relevo y se indica («previsión en altura no
disponible»).

<a id="fuel-wx-hours"></a>**La meteorología a la hora de paso.** Con la meteorología real, el viento en altitud se lee, para cada punto de la ruta, a la hora en que el vuelo pasa por él: la tabla de vientos tiene una columna «Hora». Cada aeródromo se lee a su hora: la salida a la hora del vuelo, un aeródromo a lo largo de la ruta a la hora en que el vuelo pasa por su través, la llegada a su hora prevista, el alternativo después de ella; su línea dice «para las» seguido de la hora. El viento de pista de la llegada sigue la misma lectura. El crucero toma también la temperatura prevista de cada tramo: cuando difiere en 3 °C o más entre la salida y la llegada, la línea de crucero del detalle lo dice («ISA … °C a la salida, … °C a la llegada»). La cifra del cálculo cambia, pues, en un vuelo largo o tardío: el viento y la temperatura contados son los del momento en que usted estará allí, ya no los de la hora de salida. El ascenso, el descenso y el alternativo conservan la desviación ISA media.

<a id="fuel-sigmet"></a>**Los SIGMET del vuelo.** Bajo la meteorología de los aeródromos, la tarjeta «SIGMET» solo muestra los que afectan a su vuelo: primero aquellos cuya zona cruza la ruta, a su nivel y a su hora de paso, con un margen de 30 minutos («En su ruta, a su nivel y a su hora.»); después los cercanos, algo por encima o por debajo de su nivel, algo antes o después de su paso; por último, plegados, los que no tienen zona trazada. Cada línea dice el fenómeno, sus niveles, la distancia tras la salida y la hora a la que pasa por allí. Los SIGMET nunca se leen solos: «Leer la meteorología de los aeródromos» los lee, y abrir el brief también, como mucho una vez cada media hora. Mientras nada se haya leído, la tarjeta dice «SIGMET: aún sin leer», nunca «Ningún SIGMET». Se leen en las 12 horas anteriores a la salida: antes, la tarjeta dice «demasiado pronto para este vuelo». Un SIGMET en la ruta pasa a ser un punto de atención del brief. Fuente: aviationweather.gov.

<a id="fuel-step-4"></a>**4 Resultado.** El dibujo muestra, para cada nivel, el combustible del trayecto (línea continua) y su duración (guiones).
El punto verde marca el nivel más económico, el cuadrado naranja el más rápido; la zona gris, los niveles que no se
pueden mantener en este trayecto. La línea roja es el límite de ascenso calculado, nombrado en el gráfico («Límite de ascenso calculado: FL…»); la curva se detiene en ella; más allá, hasta el techo declarado de la ficha, una banda tintada: el cálculo se cifra ahí (los rombos y la línea «Plan: …» dan sus cifras) y un toque ahí elige un nivel; por encima del techo declarado, nada se cifra. El punto y el cuadrado nunca bajan del suelo de «Auto» (FL030, la restricción más alta de los procedimientos elegidos, el relieve de la ruta), trazado con «Mínimo: FL…»; un nivel tocado por debajo se toma, y las mismas palabras lo dicen bajo el campo Nivel. Cada nivel se calcula como el cálculo, con el viento previsto a ese nivel cuando el tiempo real
está activado: en el nivel elegido, la curva y el cálculo dan la misma cifra. En una ruta con escalones, cada punto de la curva es un vuelo a nivel constante en su nivel, sin los escalones: el rombo negro marca el cálculo real del plan (con los escalones de la ruta y el viento del plan), indicado bajo el dibujo («Plan: FL160, 856 kg, 0:54»); su distancia a la curva es el coste de los escalones. El eje del combustible sigue la unidad elegida (kg o lb). Toque la curva para elegir un nivel, o use los botones «Usar FL…» (ausentes cuando el plan ya está en ese nivel). «Ascenso» elige la forma
de subir: económico, mejor régimen, rápido, a la velocidad de la ficha, o manual (usted da velocidad y régimen de
ascenso).

El desplegable «Altitud de densidad» muestra, con la desviación ISA en abscisas, la altitud de densidad de cada altitud
de presión (una recta por cada mil pies): es la altitud que «sienten» el rotor, las hélices y el motor. La línea
vertical es la desviación del vuelo, la horizontal el techo de la ficha; su cruce indica a qué altitud de presión la
aeronave alcanza su techo ese día (recta en negrita). Un punto marca la salida según el METAR (temperatura y QNH).
Importante para los helicópteros: con mucho calor o en altura, el techo real puede caer muy por debajo del de la ficha.

Bajo el ábaco, «Atmósfera real en la salida» muestra la temperatura prevista a cada altitud sobre la salida (línea
continua) frente a la atmósfera tipo (guiones): donde la curva se aparta de ella, la desviación ISA cambia con la
altitud, y las capas de inversión (la temperatura que sube con la altitud) se resaltan y se indican debajo. La línea de
lectura da, al nivel planificado, la temperatura, la desviación ISA y la altitud de densidad reales.

El título de «Consignas de ascenso» dice el régimen de ascenso de la ficha («Ascenso: 8000 rpm») cuando lo tiene. Despliéguelas para seguir el ascenso hasta el nivel: potencia, régimen, velocidad, régimen de
ascenso, flujo, Mach, tiempo y combustible acumulados en cada escalón, con el perfil dibujado. El resultado da
combustible de bloque, combustible de viaje, tiempo de vuelo y distancia del inicio del descenso antes de la llegada.
«Detalle del cálculo» lo desglosa fase por fase.

«Abrir en» prepara el mismo vuelo en otro lugar, en una pestaña nueva: SimBrief (opciones del vuelo prerrellenadas, se
requiere sesión en SimBrief), SkyVector (la ruta trazada, con velocidad y nivel), Navigraph y ChartFox (las cartas de
los aeródromos de salida y llegada, se requiere sesión). Una entrada en gris indica lo que le falta (aeródromo, tipo de
aeronave). No se envía nada que no esté ya en el vuelo. Los ajustes del cálculo (rodaje, reserva, margen, corredor
meteorológico, unidades, consumo de este vuelo) son el primer desplegable del paso Resultado, plegado; su título dice la unidad del combustible («Ajustes del cálculo · lb/h»).

<a id="fuel-alternate"></a>**Combustible de alternativa.** El combustible de bloque cuenta ahora la alternativa: rodaje + trayecto + contingencia + alternativa + reserva final. En el «Detalle del presupuesto», la alternativa se lee en tres partes y luego su total: el motor y al aire en el destino (un tanto alzado de 5 min al consumo de subida), el trayecto en línea recta de la llegada a la alternativa (su distancia, su nivel, su naturaleza — «media de la ficha» o «subida, crucero, descenso calculados» — y el viento, el de la ruta cerca de la llegada o «viento desconocido»), luego la aproximación en la alternativa (un tanto alzado de 10 min al consumo de espera). Una ficha puede fijar ambos tantos alzados; se dicen entonces «tanto alzado de la ficha». El total de un vuelo con alternativa es por tanto mayor que antes de estos dos tantos alzados. Sin alternativa introducida, o sin su posición, la línea lo dice y no se añade nada. El bloque de un vuelo con alternativa es por tanto mayor que antes: es lo previsto.

<a id="fuel-altn-check"></a>**Comprobar el alternativo.** Bajo los aeródromos del paso Vuelo, una línea dice si el alternativo conviene: un signo y una frase, el detalle en el pliegue «Criterios del alternativo». Tres criterios: la PISTA (la longitud mínima de pista de la ficha de la aeronave frente a la pista más larga de la superficie adecuada del aeródromo), los MEDIOS (una aproximación instrumental en la base; ninguna: «solo visual») y la METEOROLOGÍA (la peor categoría del TAF entre una hora antes y una hora después de la llegada al alternativo, grupos TEMPO y PROB incluidos: VFR o MVFR verde, IFR naranja, LIFR rojo). Cuatro estados: verde, naranja (utilizable, con reserva), rojo (no conviene) y gris «no comprobado» cuando falta un dato, diciendo cuál — nunca una marca verde sobre lo que no se pudo comprobar. La meteorología es un indicador (categorías de la FAA), nunca la conformidad con los mínimos del aeródromo; viene de la meteorología de los aeródromos ya leída (paso Meteorología), sin otra llamada a la red, y necesita la fecha del vuelo. «Proponer un alternativo» busca los aeródromos entre 30 y 300 NM de la llegada cuya pista no es demasiado corta, y muestra los tres más cercanos — primero aquellos cuya pista y medios están comprobados; un aeródromo cuya pista o procedimientos la base no da se propone igualmente, «pista no comprobada» o «medios no comprobados» con su distancia y su combustible de alternativa; su meteorología se lee solo para ellos (un TAF LIFR: rojo, sin «Tomar»). Hasta siete se destacan en el mapa; un aeródromo tocado en el mapa vuelve como «Propuesto: … — Tomar». Nada se escribe en el campo Alternativo sin «Tomar».

<a id="fuel-policy"></a>**Las reglas del combustible.** El detalle del cálculo dice, en cada línea, qué regla se aplicó. La reserva de ruta es un porcentaje de la etapa (el de la ficha si lo tiene), pero nunca menos de 5 min de espera: en un vuelo corto, la línea dice «5 min de espera (mínimo…)» y lo que habría dado el porcentaje. La reserva final es de 45 min para un motor de pistones y de 30 min para una turbina, salvo su ajuste, que prevalece y se dice «su ajuste». El «Combustible extra» viene de la ficha o se introduce para este vuelo; su línea dice de dónde viene. Bajo el detalle, el bloque «Referencias» da tres cantidades que conviene tener presentes: el combustible mínimo al despegue, el combustible previsto al aterrizaje y el combustible mínimo del desvío en destino. El plan de navegación da también el combustible de cada tramo. La cifra del cálculo cambia, pues, en un vuelo corto (la reserva de ruta sube al mínimo) y para un avión de pistones sin ajuste de reserva (45 min).

<a id="fuel-load"></a>**Carga: pasajeros y combustible embarcado.** En el paso Vuelo, dos controles deslizantes dicen lo que lleva la aeronave: «Pasajeros» y «Combustible embarcado», cada uno con una casilla para teclear el valor exacto. El combustible embarcado sigue al cálculo mientras no lo toque; «Volver al cálculo» se lo devuelve. Un control se pone rojo, con su frase, cuando el combustible embarcado está por debajo del cálculo, cuando los pasajeros hacen superar la masa máxima sin combustible, o cuando el combustible hace superar la masa máxima al despegue o al aterrizaje. La barra del resultado se pone roja cuando el cálculo supera la capacidad: el menor del combustible máximo del tipo y del combustible utilizable de la ficha. Un valor tecleado más allá del límite queda mostrado y marcado; el cálculo solo toma la capacidad. Nada se bloquea: la pantalla avisa, usted decide. Un pasajero cuenta 100 kg, a tanto alzado.

<a id="fuel-mass"></a>**Masas.** En cuanto se conoce la masa en vacío del tipo (SimBrief, EUROCONTROL o Airframe DB: se dice la fuente), el detalle del cálculo muestra un bloque «Masas»: sin combustible, al despegue, al aterrizaje, cada una frente a su límite cuando se conoce, y luego la carga. El consumo de crucero y el de la reserva final se corrigen entonces con la masa de la aeronave, si existen sus masas límite y un modelo de prestaciones: una aeronave ligera consume menos de lo que dice su ficha, una pesada más, y la cifra del cálculo cambia en consecuencia. El ascenso y el descenso no se corrigen. Sin masa en vacío conocida, el bloque dice por qué faltan las masas y el cálculo sigue siendo el de la ficha.

<a id="fuel-step-5"></a>**5 Salida.** Un resumen de una página: la aeronave, la ruta tal como se presentará, el nivel (y sus escalones), el

**Directo a un punto.** En un vuelo iniciado, cuando el control da un directo, escriba el nombre del punto en «Directo a…» del paso Salida (o toque «Directo a este punto» en el Mapa) y luego «Preparar el directo». El panel dice desde dónde parte el directo (su posición de menos de dos minutos, si no la posición prevista, si no el último punto pasado), los puntos omitidos y la diferencia (distancia, tiempo y combustible estimados); nada se escribe antes de «Aplicar el directo». Un punto fuera de la ruta se inserta y la ruta se reanuda en el punto siguiente (se puede elegir otro). Un punto impuesto por la misión que se omite se dice en rojo y pide una segunda confirmación; su tiempo en zona se retira del cálculo y el informe dirá «no sobrevolado: directo del control». Un punto de la ruta se pide por su nombre o por su nombre de misión («PT4»). Un punto fuera de la ruta se permite, aunque esté lejos: un aviso dice su distancia a la ruta. Solo se rechaza un punto ya pasado. «Deshacer el directo» devuelve la ruta anterior mientras nada más haya cambiado.

**Enviar este vuelo a mis dispositivos.** El vuelo en curso se guarda al momento en este dispositivo, pero no sale con el envío agrupado de los datos (cada cinco minutos como mucho): sus otros dispositivos (teléfono, tableta) solo lo reciben cuando lo envía. Mientras espera, el resumen lo dice y ofrece «Enviar este vuelo a mis dispositivos»; sale enseguida, y la línea dice «Vuelo enviado a sus dispositivos a las 17:52». «Sincronizar» también lo envía. Si no sale (sin conexión), una nota lo dice: queda en este dispositivo.

**Radioayudas.** Bajo el resumen, «Radioayudas» da de un vistazo el ILS de la aproximación elegida (pista, indicativo, frecuencia, eje, DME) y luego, plegados, los VOR / DME de la ruta en el orden del vuelo, cada uno con su frecuencia y el tramo donde sirve. Nada se inventa: sin ayuda en la base, la tarjeta lo dice.
viento y su fuente, el combustible de bloque. «Iniciar el vuelo» lanza el plan de vuelo (puesta en marcha, retroceso,
rodaje…). Queda apagado, con su razón, mientras falte la salida, la llegada o una ruta de dos puntos. La preparación puede tener varios días: por eso empieza rehaciéndolo todo a la hora real — la fecha del vuelo
vuelve a ahora, la meteorología de los aeródromos y los vientos en altura se vuelven a leer, el cálculo se rehace — y
dice en una línea lo que ha cambiado («viento 273°/35 kt → 284°/44 kt · bloque 684 → 644 kg · llegada prevista 15:03Z (17:03)»);
sin conexión, lo dice y arranca con el último cálculo. Después anota la hora de salida, que pasa a ser la puesta en
marcha del informe. En un teléfono abre el Mapa, en una pantalla grande se queda aquí con el Mapa a la derecha. Cambiar
después el aeródromo de salida es preparar otro vuelo: la hora de salida se borra. Cambiar la llegada después de la
salida es un desvío: la hora se conserva y el desvío queda anotado.

Plan de vuelo para el simulador: bajo el resumen, tres botones — «.fms (XP 11/12)», «.fms (XP 10)» y «.pln (MSFS)» — descargan la ruta y los procedimientos elegidos (pista, SID, STAR, aproximación y sus transiciones) para X-Plane o Microsoft Flight Simulator, en un archivo llamado «LFPO-EIDW_2026-10-30.fms». La ruta necesita al menos dos puntos situados. Después copie el archivo en la carpeta «Output/FMS plans» de X-Plane (el envío directo llegará con el lanzador).

Una vez iniciado el vuelo, este paso lleva una tarjeta «Procedimientos»: nada está bloqueado: los lados Salida y Llegada siguen modificables en todo momento (otra salida es una salida nueva). Un cambio no rehace el cálculo: el combustible de bloque, el de trayecto y las reservas siguen siendo los de la salida; solo las horas en los puntos, el perfil vertical y la distancia restante siguen el nuevo camino. El botón «Cambiar» del Mapa abre Combustible en la línea de Llegada (`#fuel?focus=arr`): el paso Ruta antes del arranque, el paso Salida después.

Una vez iniciado el vuelo, el resultado al pie de la pantalla dice «Vuelo iniciado a las 11:14Z (13:14) · desde hace 1 h 10». Las horas están en UTC
(«Z»); la hora del dispositivo se añade entre paréntesis en la salida, el despegue y la llegada previstos. Un
vuelo iniciado termina al escribir su informe: al guardarlo, Combustible vuelve a la preparación y Mis vuelos quita «en
curso». Para volver a la preparación sin informe, «Anular la salida» (tras confirmación). La tarjeta «Progreso previsto»
muestra dónde debería estar el vuelo, en teoría: la hora prevista de paso por cada punto (rodaje, ascenso, crucero tramo
por tramo con su viento, descenso), el próximo punto resaltado, la distancia recorrida y la restante y el combustible
restante previsto. Sigue la hora, minuto a minuto, hasta el informe o la anulación, y pasa al Mapa con el vuelo. El
vuelo preparado aquí — aeronave, ruta, nivel, perfil de ascenso y de descenso — se comparte: Mapa e Informe ya lo
tienen.

<a id="fuel-brief"></a>**El brief del vuelo.** En el paso Salida, el botón «Brief» abre una página para leer antes de salir; el paso Resultado también lleva a ella, por la línea «Ver el brief del vuelo». Ambos solo existen cuando hay un cálculo. El brief no calcula ni lee nada nuevo: reúne lo que la pantalla ya sabe. Arriba, «No leído para este vuelo» nombra lo que no lee (NOTAM, SIGMET, actividad real de las zonas), que debe verificarse en otro sitio antes de salir. Después vienen los «Puntos de atención», el rojo antes que el naranja, cada uno con su fuente; luego el cálculo, las masas, la meteorología de cada aeródromo a su hora con el METAR y el TAF en bruto, la ruta, las horas y el plan de navegación. Un grupo PROB de un TAF dice su cifra («probabilidad 30 %»). Bajo las horas, «Autonomía» dice cuánto tiempo dura en el aire el combustible cargado y hasta qué hora: el tiempo de vuelo y luego el tiempo de espera posible en la llegada con lo que queda, al consumo de la reserva final; sin viento conocido es la cifra prudente, y la línea lo dice. La autonomía cuenta TODO el combustible cargado al despegue, reserva final incluida: no es la hora hasta la que se puede volar. Bajo la ruta, « Relieve de la ruta » da la MORA más alta de las casillas que la ruta atraviesa, leída en la base de este dispositivo (« leída en parte » cuando la base no tiene todas las casillas); un nivel de vuelo más bajo pasa a ser un punto de atención, nunca un rechazo. El plan de navegación del briefing la da también tramo por tramo, en su última columna, « MORA ft »: cada línea da la casilla más alta del tramo que lleva a ella, y una línea TOC o TOD la del tramo entero que corta; « ≥ » significa que a la base le faltan casillas del tramo. Una aeronave con motor de pistones en crucero por encima de 10 000 ft recibe un punto de atención sobre el oxígeno; marcar « Cabina presurizada » en la ficha de la aeronave lo silencia. Bajo el METAR de cada aeródromo, el brief dice en claro el alcance visual en pista (RVR) y la tendencia («por momentos», «cambiando») cuando el mensaje los lleva; una tendencia que anuncia IFR a la hora en que la aeronave está en el aeródromo se convierte en un punto de atención cuando no se ha leído ningún TAF para ese aeródromo. La salida, la llegada y el alternativo siguen la misma regla: IFR a su hora, por el TAF primero, si no por el METAR. «Sol en» da para la salida y para la llegada el alba, la salida y la puesta del sol y la noche (en UTC; la noche empieza al final del crepúsculo civil), y «Día y noche del vuelo» dice si el vuelo se hace de día, de noche, o a qué hora anochece en ruta y durante cuánto tiempo se vuela de noche. Estas horas se calculan a partir de la fecha y las posiciones: no se descarga nada. «Imprimir» imprime el brief solo, en A4; «Copiar» pone el mismo brief como texto en el portapapeles, para pegarlo en un mensaje o una nota (si el dispositivo rechaza la copia, el texto se muestra para copiarlo a mano); Escape o «Cerrar el brief» lo cierra.

## Fichas de rendimiento <a id="fuel-sheets"></a>

La pestaña «Fichas» empieza con la misma búsqueda de aeronave que el paso Vuelo (el campo «Ficha, matrícula, indicativo o tipo»: un resultado tocado pasa a ser la aeronave del vuelo). Luego lista las fichas de la compañía (primero las de los tipos de la flota de la compañía actual, las demás plegadas en «Otras fichas»; la búsqueda también da primero sus matrículas), compartidas con todos sus dispositivos, **en solo lectura**: se
modifican en Mantenimiento › Fichas. Están ordenadas por categoría (helicópteros, turbohélices,
reactores, pistón, otros); cada tipo que usa la compañía (flota, referencia) y aún no tiene ficha figura también,
«rendimientos por completar», con «Crear en Mantenimiento». Cada ficha dice lo que le falta, por familia («Por completar:
regímenes, velocidades, crucero, rodaje, pista»); «completa» cuando no falta nada; la del vuelo lleva «usada para este vuelo».

- **Usar**: elige esta ficha para el vuelo y vuelve al cálculo.
- **Modificar en Mantenimiento**: el nombre de la ficha y este botón abren su editor en la misma pestaña. Ahí se hacen la
  importación (archivo, texto pegado, respuesta de ChatGPT), los complementos EUROCONTROL, la vista previa campo por campo
  antes de escribir, el origen y la fecha de cada campo, las exportaciones `.lnmperf` y JSON y la eliminación.

## Ajustes y unidades

En «Ajustes del cálculo»: minutos de rodaje y de reserva, porcentaje de contingencia, y un flujo de crucero propio de
este vuelo (sustituye al de la ficha), escrito en la unidad del cálculo que dice su etiqueta («lb/h»). «Unidades mostradas» cambia el combustible (kg o lb), la velocidad, las
altitudes y las distancias en pantalla; los niveles siguen siendo niveles de vuelo, y nada cambia en las fichas. Las unidades mostradas y el radio meteorológico son ajustes de este dispositivo: no siguen en sus otros dispositivos (un teléfono puede mostrar km, el ordenador NM).

## Casos particulares

- **Sin base aeronáutica, o con una base caducada**: un bloque arriba del cálculo lo dice y propone lo que este
  equipo permite.
  - En el equipo que lleva el lanzador, sin aeródromo habitual: «Indicar mi aeródromo habitual», que abre Ajustes › Identidad.
  - Con un aeródromo habitual, o una base de un ciclo pasado: «Actualizar mi base», la misma actualización que en
    Mantenimiento › Datos, para el país de ese aeródromo; la línea de abajo nombra los sitios consultados. Si indicó
    su aeródromo habitual en el primer arranque, esta construcción empieza sola cuando hace clic en «Preparar un vuelo».
  - Mientras trabaja, el bloque dice «Base aeronáutica en construcción…» y propone «Detener». Tras un fallo, indica la
    causa y propone «Reintentar».
  - Las fuentes que se toman a mano aparecen bajo el botón, con la página donde obtenerlas.
  - En un dispositivo sin lanzador (un teléfono emparejado, por ejemplo), el bloque solo dice «Ninguna base aeronáutica:
    se construye en un equipo con el lanzador.»
  - Mientras falte la base, el paso Ruta cuenta el vuelo en línea recta, de la salida a la llegada.
- En la versión en línea (sin lanzador ni acceso configurado), la pantalla dice «Versión en línea: el cálculo funciona aquí, en línea recta. Para calcular una ruta, con las aerovías, las salidas y las llegadas, instale la suite en un ordenador.» y propone «Cómo instalar la suite (en inglés)», la guía de instalación, en una pestaña nueva.
- **Sin ficha**: el cálculo se basa en una estimación del tipo, marcada «aproximado»; importe o cree una ficha en
  cuanto pueda.
- **Sin consumo conocido**: el cálculo lo dice en lugar de mostrar un cero engañoso.
- **Ruta desconocida**: se enumeran los puntos no reconocidos; la distancia y el rumbo verdadero se escriben a mano.
- **Sin conexión**: todo se calcula en el dispositivo, a partir de las fichas ya recibidas. Solo SimBrief y la
  meteorología esperan a la red; el último OFP y la última meteorología se quedan guardados en el dispositivo.
- **Meteorología sin lanzador** (un teléfono, una tableta): los METAR vienen entonces de metar.vatsim.net, sin nada que
  configurar. Los TAF (útiles cuando da una fecha de vuelo) vienen de avwx.rest, con su clave meteorológica personal,
  introducida una vez en el dispositivo en Ajustes, tarjeta «Clave meteorológica (TAF, avwx.rest)»; sin clave, la
  tarjeta lo dice y responde el METAR en su lugar. La tarjeta meteorológica indica de dónde vienen los mensajes. Sin red
  alguna, muestra la última meteorología guardada, con su hora.

<!-- fr: c9162cb4895f -->

<!-- chapter: maps -->
# Mapa

Ver su vuelo en una carta aeronáutica y su perfil vertical, o los mapas de una misión: espacios aéreos, aeródromos,
radioayudas, aerovías, altitudes mínimas. La ruta del vuelo también se modifica en el mapa.

## Cómo usarlo

**El vuelo previsto.** El mapa muestra el vuelo preparado en Combustible: salida, puntos de la ruta, llegada, y el
aeródromo alternativo en guiones grises. La pista, la SID, la STAR y la aproximación elegidas en Combustible se trazan sobre la ruta (SID en verde, STAR en naranja, aproximación en azul), con su nombre como en Combustible («ROYAN6P», «ILS 06»). Su resumen (nivel, distancia, previsto o en vuelo) no se escribe sobre el dibujo (el dibujo lo muestra): el texto emergente del asa del bloque de datos bajo el mapa lo da, con salida y llegada, alternativa y tipo de aeronave. Cuando el vuelo cambia en Combustible, el mapa lo sigue por sí solo.

**El mapa y lo que muestra.** Alrededor de la ruta: los espacios aéreos que atraviesa o roza (zonas restringidas,
peligrosas, prohibidas, espacios controlados), las aerovías bajas o altas según su nivel, los aeródromos (no uno cerrado, salvo si es un aeródromo de su vuelo o su ficha está abierta: su etiqueta dice entonces «cerrado», como su línea en la ruta, el plan de navegación y el título del vuelo; «Añadir a la ruta» sigue ofrecido) y las
radioayudas, y en cada cuadro de un grado la altitud mínima de seguridad (la cifra marrón, en miles y centenas de pies:
«3⁵» quiere decir 3500 ft). Las pequeñas cifras violetas a lo largo de la ruta son las distancias desde la salida, en
millas náuticas. Deslice el mapa con un dedo, separe dos dedos para hacer zoom (durante el gesto el mapa conserva solo sus trazos — espacios, aerovías,
ruta con la SID y la STAR elegidas, aeródromos y radioayudas en pequeños círculos, los mismos que muestra en reposo — y sus nombres vuelven en cuanto se detiene); «Recentrar» (la diana, arriba a la derecha del mapa) vuelve a toda la ruta. El
mapa se queda donde usted lo puso, aunque la ruta cambie: solo «Recentrar» (u otro vuelo) lo reencuadra. Al volver al mapa (desde Combustible, o tras «Terminar»), recupera su encuadre
mientras la ruta y los procedimientos elegidos no hayan cambiado; si no, el vuelo se reencuadra, procedimientos incluidos. El mapa de la misión que mostraba (mapa suministrado, ventana arriba a la izquierda) también se recupera, del mapa junto a Combustible al mapa entero y a la inversa, para el mismo vuelo y la misma misión, durante 12 horas; la dirección de un mapa de misión tiene prioridad. Mientras «Solo alrededor
del vuelo» esté marcada (Capas), los espacios y aerovías solo se leen cerca del vuelo, de lejos; desmárquela o acérquese
para verlo todo.

**La ruta ortodrómica.** En cuanto se conocen la salida y la llegada, el mapa traza el camino más corto entre ellas (el círculo máximo) con una línea de puntos fina, en el tono atenuado de la ruta y debajo de ella: la diferencia con su ruta se ve de un vistazo. Pase el ratón o toque la línea de puntos: la burbuja da su longitud en NM.

**Un directo del control.** Tras un «Directo a…» (Combustible), el mapa conserva la ruta original: la parte abandonada sigue en violeta, en trazo fino y pálido, y el directo se traza con un trazo continuo en oro oscuro con la etiqueta «DCT» (nunca punteado: los puntos son el círculo máximo). El perfil sigue el directo. Al pasar el puntero por el nombre de un punto bajo el perfil (o tocarlo), el mapa resalta ese punto y sus dos tramos, como la lista de la ruta de Combustible.

**Las alternativas propuestas.** Cuando Combustible propone aeródromos de alternativa para el destino del vuelo, el mapa los destaca: **siete como máximo**, un aro **verde** con ✓ (adecuado) o **naranja** con ! (a comprobar), con su indicativo solo (el nombre está en la ficha), nunca rojo ni gris; la vista conserva el destino y esos aeródromos. Tocar un aeródromo abre su ficha (estado, distancia al destino, motivos, combustible de alternativa) y «Proponer a Combustible» lo devuelve a Combustible, que lo **propone**: nada se toma por sí solo, usted pulsa «Tomar» en Combustible. Una casilla «Alternativas propuestas» del panel de capas las oculta (desmarcada, sigue así hasta la propuesta siguiente). La lista viene solo de este dispositivo (nunca del repositorio) y solo se dibuja para el destino del vuelo mostrado.
**Un punto cuya posición es desconocida en este dispositivo.** Un punto leído en el X-Plane del equipo (el recurso de la búsqueda de puntos) no tiene posición en el vuelo depositado: nunca sale de ese equipo. En ese equipo el mapa la encuentra y lo traza como los demás (su información emergente dice «X-Plane, local»); en otro dispositivo nunca traza como cierto lo que no sabe: el tramo que lleva a ese punto va en **punteado gris**, una nota dice «Posición de ALLRY desconocida en este dispositivo», y el perfil y el corte meteorológico están «no disponibles en este dispositivo» (nada se dibuja a través del hueco). Las marcas NM se reanudan tras el hueco con la distancia del vuelo calculada por Combustible. Las horas de paso se reanudan igual tras el hueco (si no, ninguna: nunca una hora falsa).

**Las rutas propuestas.** Cuando Combustible calcula o comprueba una ruta («Calcular A → B», «Comprobar»), el mapa dibuja las rutas propuestas: la elegida en trazo continuo, las demás atenuadas, la que pasa por encima en la lista más gruesa, los tramos con falta en rojo. En un mapa solo, la lista pequeña muestra enseguida la primera ruta (trazo resaltado, fila marcada): toque otro trazo u otra fila para cambiar esa elección, y «Elegir esta ruta» (siempre activo) la toma: Combustible la toma como su botón «Tomar». El mapa de otro vuelo no dibuja nada. Cuando el motor dice lo que ha comprobado de un tramo, el trazo lo muestra: continuo = comprobado, rayas = incompleto, puntos = sustituto, rojo = error; la lista pequeña da la leyenda. El trazo tiene el grosor de la ruta del vuelo: la elegida continua, las demás atenuadas. Dice la naturaleza del tramo cuando Combustible la da: una aerovía continua con su nombre a lo largo del trazo, un directo (DCT) a rayas, una ruta libre (FRA) punteada, una SID, una STAR o una aproximación con el tono de los procedimientos, una falta en rojo y un trazo más fino cuando el tramo no está comprobado por completo. Los puntos de la ruta elegida están marcados y nombrados (entrada, salida y cambios de aerovía siempre, los demás si hay sitio). Una leyenda plegable está en la lista y en la leyenda del mapa; pasar el cursor sobre un trazo del mapa lo resalta.

**El detalle y la edad de las propuestas.** La ventana de las rutas propuestas es la misma junto a Combustible y en el mapa solo: conserva la fila cuyo detalle abrió (ruta, distancia, nivel, desviaciones), en la pantalla en que la mire, y dice la hora del cálculo («Calculado a las 14:32Z»); dice «Caducado» con «Recalcular» (en vez de desaparecer) cuando cambió el ciclo AIRAC, la base o —en una ruta por el NAT— al día siguiente. Junto a Combustible, es el botón «Elegir» de Combustible el que toma la ruta.

**Las rutas NAT que el vuelo no puede tomar.** Con un vuelo, el mapa atenúa (más pálidas, sin los niveles) las rutas NAT del día que no puede seguir: una ruta del otro sentido (sus niveles van hacia el oeste y el vuelo hacia el este, o al revés), o cuya ventana de validez no contiene la hora a la que el vuelo llega a su entrada (el extremo oeste en un vuelo hacia el este, el extremo este hacia el oeste). Una ruta que el vuelo sigue nunca se atenúa. Cuando el itinerario mostrado lleva la lista de las rutas que el cálculo descartó, el mapa atenúa exactamente esas (una sola verdad con Combustible); sin esa lista juzga por sí mismo: la hora es la de la salida que tomó el cálculo (las rutas propuestas), si no la del vuelo; sin ninguna, solo cuenta el sentido; una ventana que no se lee solo suprime el criterio de la hora; sin vuelo, nada cambia.

<a id="maps-procs"></a>**La pista y los procedimientos elegidos.** Lo que eligió en Combustible (pista, SID, STAR, aproximación) se traza sobre la ruta, con su color y su grosor: la SID, la STAR y la aproximación, desde el umbral de la pista de salida hasta el primer punto de la ruta, y desde el último punto de la ruta hasta el umbral de la pista de llegada. Las transiciones van a trazos; la aproximación frustrada aparece solo de cerca, con los nombres de los puntos de la aproximación: en puntos grises, su nombre, «aproximación frustrada», escrito encima; cuando el final de la STAR y el inicio de la aproximación no se unen (ningún punto común), ninguna línea los une y las notas de la hoja lo dicen («Ningún enlace publicado entre …»), y sus dos extremos se nombran a toda escala; un procedimiento cuyo orden de puntos se desconoce no se traza, sus puntos se dibujan solos con su código; un tramo sin punto (un ascenso en un rumbo, por ejemplo) es un trazo corto a lo largo de su rumbo y luego trazos hasta el punto siguiente; un viraje de radio constante es un arco. Cuando la SID no llega a un punto de la ruta, una recta a trazos la une a la ruta (igual para la STAR). Un procedimiento leído en parte cuyo trazado se conoce se dibuja y cuenta en la distancia: lo que no se leyó, en particular el tramo hasta la pista, va a trazos y se cuenta en línea recta; sus puntos no entran en el archivo del plan de vuelo escrito para el simulador. Leído en parte sin trazado, no se dibuja. Un procedimiento que no eligió no se dibuja nunca, y la lista de capas no tiene casilla para él. Los nombres de los aeródromos y los recuadros de las radioayudas se escriben por encima de estos trazados; una etiqueta nunca se coloca donde el trazado la cruzaría. El nombre del procedimiento se escribe solo sobre su trazo, seguido, en gris, de UN estado como máximo: «por verificar» (una aproximación dudosa) o, si no, «desactualizado» (un dato guardado tras su ciclo); el origen de sus datos (X-Plane, Little Navmap) se lee en la ficha del aeródromo. Los puntos de la SID y de la STAR de su vuelo se nombran a cualquier escala, como los de la ruta, cuando hay sitio: primero el punto donde el procedimiento se une a la ruta (salvo que la ruta ya lo nombre), luego el otro extremo, luego los puntos intermedios en el orden de la traza, nunca un nombre del medio solo; ningún nombre sobre el aeródromo mismo, que ya tiene el suyo; estos nombres dejan siempre legibles el nombre y el anillo de los aeródromos de su vuelo, los puntos de la ruta, TOC y TOD, con un espacio visible, y se deslizan a lo largo de la traza hasta un sitio libre (sin sitio, el nombre va al final de la traza, del lado de la unión); la aproximación conserva la regla del zoom. Desde la vista regional (ajustable en la página de umbrales), cada punto lleva sus restricciones; el nombre del procedimiento se escribe a todas las escalas, por encima de lo demás, como en las cartas de procedimientos: una altitud **subrayada** significa «como mínimo», **sobrerrayada** «como máximo», las dos «exactamente», «5000–7000» «entre las dos»; «≤ 220 kt» es la velocidad que no hay que superar. Bajo el perfil vertical, los puntos de la SID y de la STAR de su vuelo se nombran como los de la ruta, después de ellos, donde queda sitio (cuando falta: primero un punto con una restricción dibujada, luego la unión con la ruta, el otro extremo, los puntos intermedios); el nombre del procedimiento se escribe en su tramo, como el de una aerovía; los puntos de la aproximación no se nombran allí. El perfil vertical sigue el mismo camino y muestra estas restricciones como escalones (flecha hacia arriba: como mínimo, hacia abajo: como máximo, punto: exactamente, barra: entre dos altitudes); su texto toma un lugar libre o ninguno, nunca sobre el nombre de un espacio, TOC / TOD o un escalón; las distancias, las horas estimadas y el cursor se miden a lo largo de ese camino. El mapa nunca cambia esta elección: toque un aeródromo de la ruta y su ficha da la pista y los procedimientos elegidos, con un botón «Cambiar» que abre Combustible en la línea que hay que modificar; un enlace «Fuente» abre en una pestaña nueva la página publicada del procedimiento (eAIP del SIA), un enlace «Carta SID» (salida), «Carta STAR» y «Carta APP» (llegada) abre la carta publicada del procedimiento (PDF) para comprobar la traza, y para un procedimiento leído en otro sitio el nombre de su documento aparece al pasar sobre la línea.

<a id="maps-rwy"></a>**Las pistas.** De cerca, cada pista de cada aeródromo dibujado tiene su número detrás de su umbral y una pequeña flecha más allá, en el eje, apuntando al umbral (nunca sobre la pista; si cayera sobre el símbolo de una radioayuda, retrocede a lo largo del eje hasta dejarlo libre), y el aeródromo muestra su nombre junto al código («LFPO Paris-Orly»); en la vista VFR, una pista cuyo sentido de circuito se conoce solo tiene su número, la flecha de mano lo dice; la pista elegida en Combustible en negrita con el color de la ruta, en la salida como en la llegada, las demás finas. Solo aparecen a partir del zoom fijado por la aerolínea (Ajustes › Administración, «Zoom de los umbrales de pista», 11 sin ajuste); por debajo, nada. En «Elegir en el mapa», todas las pistas del aeródromo se dibujan así, la elegida en negrita; los dibujos de la elección pasan por encima de las etiquetas del fondo, atenuadas.

**El sentido de una aerovía.** Un tramo de aerovía de sentido único conserva su cartela con una punta en el sentido permitido, a cualquier zoom: la punta prolonga la cartela y la separa una línea blanca; un tramo de doble sentido, o cuya fuente no dice nada, no lleva ninguna. La ayuda del nombre de la aerovía dice «sentido único LMG → NEPIX» o «doble sentido».

<a id="maps-choose"></a>**Elegir en el mapa.** El botón «En el mapa» de un lado de Combustible (salida o llegada) abre el mapa sobre ese aeródromo —como «Elegir en el mapa» en la ficha del aeródromo de salida o de llegada (toque su símbolo; a todo el ancho en un teléfono)—: la hoja se abre desplegada («Terminar» queda al pie, siempre visible), el mapa de fondo y las capas se atenúan y la vista se ajusta al aeródromo y a sus procedimientos compatibles con su elección, a 40 NM a su alrededor, el aeródromo en el centro (las entradas lejanas quedan fuera del encuadre; un procedimiento elegido que sale de la vista la amplía solo a él); desde la entrada, se dibuja cada procedimiento (SID, o STAR y aproximaciones), cada uno con su **número** en un disco sobre su trazado y sobre su línea, y su tono (los ocho tonos en orden, el noveno toma el primero): **un toque elige**, en el trazado, el disco o la línea. El procedimiento elegido toma el color de la ruta y su línea dice «elegida para el vuelo»; tocar otro de la familia lo reemplaza; solo se retira con «Ninguna» (los demás siguen dibujados, atenuados). En las pistas, la primera línea es «Todas»; una pista elegida deja solo los procedimientos que la sirven (los números no cambian), y cambiarla conserva las elecciones que sirven la nueva pista y retira las demás, con una línea por cada retirada; elegir un procedimiento que sirve una sola pista elige esa pista («Pista 27 · la de BRAVO 3A»). Arriba del bloque de datos, su selección en una línea por familia («Pista 31 · ↑ 12 kt», «OKRI5L», «I31 vía IAF1»); tocar el nombre de una familia («Pista», «STAR», «Aproximación») lleva a su grupo y lo despliega. Debajo, las tres familias a la vez —la pista, la SID (salida) o la STAR, la aproximación (llegada)— en líneas apretadas: tres toques en el orden que prefiera. Cada elección reduce las otras dos familias a lo que le es compatible; el resto queda plegado bajo una línea fina «N más · Todas», que lo despliega marcado con ⚠ (se puede elegir igualmente). Las SID que salen y las STAR que entran en la ruta que ha escrito vienen primero, bajo «Hacia su ruta»; las demás siguen, marcadas «salida LACOU» o «entrada OKRIX». En una ruta directa (ningún punto ni aerovía entre los dos aeródromos), nada de eso: se ordenan por su dirección hacia el otro aeródromo, «Hacia LFPO» encima de las mejor orientadas (a menos de 60°), una pequeña flecha en el sentido del vuelo en cada fila. «Ninguna» se ofrece bajo cada título mientras no sea su elección; elegida, pasa a ser un estado («Ninguna · elegida para el vuelo», sin botón) que un procedimiento elegido después reemplaza. Los procedimientos que solo difieren por la pista (OKRI5L, OKRI5R) forman una línea «OKRI5» con sus pistas en pequeñas etiquetas: tocarla elige la familia y reduce las pistas, tocar una pista elige el procedimiento. Las aproximaciones se leen por su etiqueta corta («ILS 06», «RNP 06», sin etiqueta de pista porque la etiqueta ya la dice, la misma en el mapa; el nombre publicado al pasar por encima); bajo la aproximación elegida, «Sin transición» y luego sus transiciones, entre ellas los segmentos de aproximación inicial que el SIA publica para toda la pista («via ODILO 1A»), en el tono de su final; una STAR elegida solo deja las transiciones que parten de uno de sus puntos (si no, la transición vuelve a «Ninguna»); una transición que no se une a la final en un punto común se enlaza con una línea discontinua. Cuando la aproximación elegida no retoma el final de la STAR elegida, la lista lo dice debajo, con la frase de la nota bajo el perfil: «Ningún enlace publicado entre … y …». Cada procedimiento escribe su nombre junto a su disco si hay sitio. El procedimiento elegido toma el color y el grosor de la ruta y conserva su número; su línea es un estado («elegida para el vuelo») sin botón: se cambia de opinión eligiendo otro, o «Ninguna». El procedimiento sobrevolado o tocado pasa por encima de todo, con su nombre completo; pasar sobre una línea de cualquier familia resalta su trazado, pasar sobre un trazado resalta su línea; «desactualizado» (gris): leído en un ciclo anterior. El código del aeródromo queda escrito por encima de los procedimientos; los números de pista toman su lugar antes que las radioayudas, que les ceden; un número que caería sobre una etiqueta no se escribe (la flecha queda). Cada pista lleva el viento del METAR ya conocido, dicho con palabras: «de cara 12 kt · cruzado 6 kt», o «de cola 12 kt» (subrayado), en verde, naranja o rojo según el viento de cola y el cruzado; la pista mejor orientada (más viento de cara, luego menos cruzado) va primero, el viento de cola después; la información emergente da el detalle y el lado de donde viene el viento (← de la derecha, → de la izquierda); sin METAR, nada y el orden habitual. Un toque en una pista la fija (en negrita); un toque en un procedimiento, en su línea o en el mapa (el trazado más cercano dentro del área del dedo, incluso donde varios trazados convergen), lo elige; todavía no se escribe nada. Un procedimiento que sirve una sola pista la elige si no hay ninguna; si no, una línea bajo el grupo propone la corrección, con un toque: «OPAL2E sirve a la 25 — Pasar a la 25», o «OKRIX5A no sirve a la 07 — Elegir OKRIX5B». «Terminar», la cruz ✕ o Escape le devuelven a Combustible con todo lo elegido; Combustible lo escribe y dice qué ha cambiado; el mapa no escribe nada. Para renunciar sin devolver nada: «← Combustible» arriba.

<a id="maps-consult"></a>**Ver los procedimientos de otro aeródromo.** En la ficha de un aeródromo donde nada se puede escribir en el vuelo —su alternativo, o cualquier aeródromo distinto de la salida y la llegada—, la ficha ofrece «Ver en el mapa»; una vez mostrado un procedimiento, la línea «Alternativo» o «Consulta» lo nombra; nunca «Cambiar» ni «Elegir en el mapa». El botón abre la misma lista que «Elegir en el mapa», sobre ese aeródromo: un toque **muestra** un procedimiento, y uno solo a la vez (mostrar otro retira el anterior, sea cual sea su aeródromo); no se escribe nada en el vuelo ni se devuelve nada a Combustible. Tras «Terminar», el procedimiento sigue dibujado, en el tono de su número, bajo una banda en lo alto del mapa: «Consulta: LFMT · ILS 30R — alternativo», o «— fuera de su vuelo» para otro aeródromo. No entra en ningún cálculo (combustible, perfil vertical, tiempos). La ✕ de la banda lo retira; también cerrar o soltar la ficha del aeródromo, o fijar otra. El botón «Suelo» está en la ficha del alternativo, y en la de otro aeródromo en cuanto se conoce su suelo; abre la lista de las calles de rodaje, y la capa lo dibuja de cerca como el de la salida.

**El circuito de tránsito.** Los circuitos vienen de la carta VAC del aeródromo en este puesto: sus trazados revisados, si no los trazados encontrados por el lector, dibujados en los mismos aeródromos que sus puntos de notificación y bajo su propia casilla «Circuitos VFR» (desmarcada de origen en la vista IFR, como la de los puntos), y las manos leídas, en flechas; un aeródromo sin trazado revisado ni encontrado solo muestra sus manos. El Mapa ya no lee ningún archivo de extracción. Los trazados siguen el zoom: los circuitos, sus puntas, las flechas de mano y las etiquetas solo aparecen a partir del zoom de los umbrales de pista; por debajo, los itinerarios quedan en trazo fino con los puntos de notificación, y más lejos no se dibuja nada VFR, salvo para el aeródromo que ha fijado o sobrevuela con el puntero: conserva sus puntos de notificación, sus enlaces y sus itinerarios en trazo fino. Los trazados pasan bajo los aeródromos, las pistas, las radioayudas y la ruta; todos los textos pasan por encima, sobre su fondo claro; la etiqueta del aeródromo solo se coloca cuando un elemento VFR de ese aeródromo está dibujado en la vista. Todo trazado es una línea continua: gruesa para un circuito de tránsito, fina para un itinerario; negra para los aviones, verde para los helicópteros, violeta para una salida, sea cual sea el ala. Cuando se elige una pista para el vuelo, los circuitos de las demás pistas son grises, bajo los de la pista elegida («circuito de otra pista» en la leyenda, tras un punto gris); «pista 05» conserva 05L y 05R. La flecha de mano de otra pista también es gris. El DME de un ILS dibujado no tiene recuadro propio: el del ILS dice «(D)» y el indicativo, la burbuja del DME da su canal. Si la esquina del ILS está ocupada (número de pista, flecha), su recuadro va más lejos a lo largo del eje de la pista, hacia fuera. Lleva una etiqueta, «función · cota» («salida», «llegada · 1100 ft (1000)»); el tipo de aeronave es un signo (helicóptero, avión, planeador, remolcador, ultraligero) con la tinta del trazado, de 22 px de alto, tendido a lo largo de su línea, con la nariz en el sentido del circuito cuando se conoce (mano leída; una salida con la nariz hacia su extremo lejos del aeródromo, una llegada hacia el aeródromo), si no derecho; sin fondo, puesto sobre la línea; el trazado para todos los tipos queda desnudo, puesta donde se lee, por encima de las líneas, nunca sobre un número de pista, una flecha, una franja de pista ni otra etiqueta; la de un circuito se pone a caballo de su propia línea, el signo sobre la línea y el texto al lado (también « départ »), a lo largo de su tramo a favor del viento si es posible; sin sitio, se desliza por su línea, luego queda solo el signo sin texto, y la ficha da la cota; si queda por verificar, la etiqueta del aeródromo lo dice («VFR, a verificar»), y la leyenda bajo «Circuitos VFR» nombra lo que está dibujado (las tintas en tres puntos: negro, verde, violeta). Un trazado encontrado lleva su cota cuando el lector la ha leído («1100 ft (1000)»: la altitud, luego la altura), y la ficha le da una línea; sin ninguna cota conocida, la ficha dice una vez «Altitud del circuito de tránsito no leída. Consulte la VAC.»; cuando dos leyendas de un mismo trazado, para tipos de aeronave distintos, llevan cotas distintas, no se muestra ningún número y la ficha dice «Altitud del circuito de tránsito: varios valores según el tipo de aeronave, lea la carta.». Cuando la altura leída supera la altitud leída, tampoco se muestra ningún número: el par se conserva en duda, no se corrige nada, lea la carta. Un trazado que la carta interrumpe bajo el triángulo de un punto de notificación o bajo un pictograma se dibuja de una sola pieza cuando sus dos extremos caen dentro del símbolo y sale de él en la misma dirección; si no (un codo marcado, un cruce), queda cortado. En el contenido del aeródromo: si su carta VAC no está en este equipo, «Circuito de tránsito no leído para este aeródromo. Consulte la VAC.», donde «Consulte la VAC» abre la VAC: el lanzador la guarda, la lee y la georreferencia, y sus manos llegan con la lectura, sin otro gesto; durante la lectura, «Circuito de tránsito no leído para este aeródromo: VAC guardada en este equipo, calibrando.»; guardada y no leída, la línea dice su estado y su causa, los mismos que en Mantenimiento › Cartas («lectura fallida» y su motivo, «aún sin leer», o la lectura de PDF ausente del lanzador y qué hacer); el gesto está en la línea de la VAC en «Cartas», y en la línea del circuito solo cuando la VAC no tiene línea allí; leída sin ninguna mano encontrada (o con una disposición del circuito no reconocida), «Mano del circuito de tránsito no encontrada en la VAC de este aeródromo. Consulte la VAC.», con el mismo enlace; leída, sin mano ni trazado, «Circuito de tránsito no leído para este aeródromo. Consulte la VAC.»: el mapa no concluye por sí mismo un circuito por la izquierda. Sin lanzador no se dibuja nada. El mapa nunca inventa un circuito. **Trazados revisados del autor (SOG-0889 (a)).** Cuando el autor ha revisado la carta VAC del aeródromo en este puesto (lanzador), el Mapa dibuja sus trazados tal como están publicados: subtrazados abiertos, nunca unidos, cerrados ni suavizados, con las flechas que el autor colocó (ninguna se inventa) y la altitud en el circuito de tránsito cuando está publicada; la línea del contenido del aeródromo dice « revisado en la VAC », la mano (izquierda o derecha, solo cuando la VAC la publica), la pista, la altitud y la altura. Para ese aeródromo el trazado revisado prevalece sobre los trazados encontrados: nunca los dos. Una VAC que ha cambiado desde la revisión no da ningún trazado revisado. El aviso de la ficha y la etiqueta del mapa hablan de lo que está dibujado: si para el aeródromo solo se muestran trazados revisados, « La carta VAC es la que vale. » y « VFR, revisado »; si también se muestra un elemento extraído (secuencia, punto, trazado encontrado), se quedan la frase entera « Extraído de las cartas VAC, a verificar… » y « VFR, a verificar » (prevalece lo más prudente); si no hay nada extraído ni revisado, ninguno de los dos. « Revisado » no significa « garantizado »: la VAC es la que vale en todos los casos. **Aeródromos de Bosnia y Herzegovina:** el circuito de tránsito ESCRITO en la hoja AD 4 que depositó se dice en una línea: el lado publicado (« lado norte »: un lado no es una mano), la prohibición de viraje y la altura, en la unidad publicada, y luego « otras instrucciones en el texto publicado » cuando no todo se pudo clasificar; bajo la línea, la fuente con la enmienda de la página leída, y el pliegue « Texto publicado » con la frase tal como está impresa (en inglés, nunca traducida). Un texto sin dato legible dice « instrucción que leer en el texto publicado » y su pliegue está abierto. No es una garantía del AIP: consúltelo. **Lectura de la VAC (en curso, a verificar).** Cuando la VAC del aeródromo está leída en este puesto, la ficha da la mano de cada pista: « Circuito de tránsito: 32 por la izquierda · 28 por la derecha · 14 no leído (lectura en curso, a verificar en la VAC). Consulte la VAC. », la pista de su vuelo primero; dos manos publicadas: « preferentemente por la izquierda, por la derecha posible », o « por la izquierda y por la derecha ». Cuando el lector ha leído las entradas del circuito de una pista al menos, la ficha muestra una línea por pista, todas las pistas, bajo « Circuito de tránsito (lectura en curso, a verificar en la VAC) »: « 23 por la izquierda: planeador 1400 ft (1000) · ultraligero 800 ft (700) », luego « 05 por la derecha » para una pista sin entradas: el tipo de aeronave y luego la altitud y la altura cuando se han leído; la mano se dice una sola vez; una pista con las dos manos tiene una línea por mano (« 23 por la izquierda: planeador 1500 ft (1400) », luego « 23 por la derecha: avión con motor 1100 ft (1000) »), y cuando se lee una preferencia, cada línea la dice (« 23 por la izquierda, preferente: … », « 23 por la derecha, posible: … »); varias entradas se separan con « · ». Los tipos son los que nombra la carta: avión con motor, planeador, ultraligero, remolcador, ala rotatoria, reactor, turbohélice, todas las aeronaves. « categoría sin leer »: el lector ha leído la entrada sin poder decir a qué tipo de aeronave se dirige; puede valer solo para uno de ellos, lea la VAC. Una entrada recibida mal formada nunca se muestra con un valor adivinado: la lectura del aeródromo no se muestra entonces. Esta lectura no dibuja nada: la VAC no da trazado. Sin ninguna carta publicada para el aeródromo, la ficha da la mano izquierda reglamentaria: « (reglamentario, nada publicado) ». Esta mano procede de SERA.3225 c) (Reglamento de Ejecución (UE) n.º 923/2012, consolidado el 15/02/2024): véase [Textos de referencia](#references-air). En el mapa, en la vista VFR, una flecha curva corta dibuja el último viraje de cada pista leída: desde el lado de la mano, termina en el eje apuntando al umbral, y solo aparece donde la pista está dibujada; dos manos: dos flechas llenas, la preferida se lee en la ficha. Es un símbolo, no un trazado: su tamaño no cambia con el zoom. El lector de las VAC tiene varias versiones: una versión validada en aeródromos de referencia da el sentido sin reserva («Circuito de tránsito: 05 por la izquierda»); una versión legible pero aún no validada lo da con «(lectura en curso, a verificar en la VAC)»; una VAC leída por un lector más reciente que la suite no se muestra: «Circuito de tránsito no mostrado: la VAC la leyó un lector más reciente que la suite. Consulte la VAC.». «Circuito de tránsito no leído para este aeródromo.» solo se dice de una VAC realmente no leída. La etiqueta del aeródromo en el mapa habla de todo lo dibujado en VFR (puntos, secuencias, trazados, sentidos): «VFR, a verificar» en cuanto un elemento viene de una lectura automática no validada; «VFR, revisado» cuando todo lo revisó una persona; ninguna etiqueta cuando el sentido viene de un lector validado, solo o con trazados revisados.

<a id="maps-ground"></a>**El suelo de un aeródromo.** El botón «Suelo» de la ficha del aeródromo, o el botón «Suelo: buscar una calle de rodaje, un puesto, un punto de espera» (una lista) de la columna de botones del mapa (aparece cuando la vista muestra la salida o la llegada del vuelo, desde el zoom 11), abre la lista de sus calles de rodaje, puestos y puntos de espera: un campo filtra por nombre (sin mayúsculas ni acentos), las etiquetas eligen el tipo, y pasar el puntero o tocar una fila la resalta en el mapa (el toque la encuadra). En el mapa, tocar una calle o un puesto abre su fila; tocar en otro lugar del aeródromo (entre las pistas y las calles) abre la ficha del aeródromo, y la salida y la llegada del vuelo se tocan sin apuntar: la zona sensible mide 44 px de ancho a cualquier zoom y va antes que cualquier otra cosa bajo el dedo. La capa se dibuja de cerca (calles y sus nombres, esperas (cartel rojo, letras blancas) desde el zoom 13, puestos a 16); un nombre sin sitio se marca «no dibujado» en la lista. El suelo se lee con los procedimientos del aeródromo: mientras no estén leídos, el panel lo dice y enlaza a los procedimientos; una vez leído, indica la fecha. Datos © colaboradores de OpenStreetMap, ODbL. Si no se pudo leer el suelo, el panel lo dice con el motivo y ofrece «Reintentar» (solo el suelo, sin volver a leer los procedimientos). La pista es lo más fuerte del aeródromo: una banda ancha y opaca de umbral a umbral (negra de día, blanca de noche, con el eje discontinuo invertido), pintada encima de las calles de rodaje y debajo de su ruta y del nombre del aeródromo; las calles de rodaje son más finas y más pálidas, y su nombre nunca se coloca sobre la banda ni sobre la barra roja de un punto de espera (se desplaza a lo largo de su calle y solo se omite por falta de sitio: el punto de espera va antes que el nombre).

**La lupa: buscar un lugar.** La lupa de la columna de botones abre un campo: escriba un código o el principio de un nombre («LFMT», «toul»), y el mapa propone aeródromos (cada uno con su naturaleza si la base la sabe, «plataforma de ultraligeros» por ejemplo, una palabra nunca cortada: en una pantalla estrecha, es el nombre el que se acorta; un aeródromo cerrado solo se propone por su código o su nombre completos, con «cerrado»), helipuertos, radioayudas, puntos y ciudades de la base. Una elección centra el mapa en el lugar y pone allí una marca roja; «Ficha del aeródromo» abre la ficha de un aeródromo, «Añadir a la ruta» (con un vuelo) lo inserta donde menos alarga la ruta; un lugar que ya está en la ruta (su salida, su llegada, uno de sus puntos) deja ese botón apagado, con la razón escrita debajo. Esc, o la cruz, cierra la lupa y quita la marca. Sin base aeronáutica en este equipo, la lupa lo dice, con el mismo gesto que Combustible, en lugar de «Ningún lugar encontrado». Los espacios (R, D, P) todavía no se buscan.

<a id="maps-coverage"></a>**Cobertura.** La capa «Cobertura» (en la lista de capas, apagada al principio, encendida solo por su casilla) colorea los aeródromos según lo que este dispositivo puede dar de sus procedimientos: **verde**, se tienen (publicados, introducidos a mano o leídos en este equipo); **naranja**, se tienen pero leídos en parte (páginas sin leer, fichas por revisar: la ficha del aeródromo dice cuántas) o se leen a petición (Francia mediante el eAIP del SIA, un Estado cuyas tablas se pueden leer, un aeródromo de la base local de Little Navmap); **rojo**, nada legible (solo imágenes, texto en prosa, nada en este equipo). La leyenda (la pastilla «i» del bloque de datos) da una línea por color mientras la capa se muestra. Solo se consultan los aeródromos visibles. Toque un aeródromo: su ficha añade una línea con la pastilla, el nivel y el motivo («desactualizado» si los procedimientos que se tienen son de un ciclo anterior, y luego cuántas SID, STAR y aproximaciones se tienen). Cuando el dispositivo no puede dar esta información, la capa no se ofrece.

<a id="maps-weather"></a>**El perfil y el cursor.** En el bloque de datos bajo el mapa, el perfil vertical corta la ruta de punta a punta: el relieve, los espacios
aéreos en los que entra a la altitud prevista, y la trayectoria del vuelo en violeta. Deslice el dedo por el perfil: un
cursor azul lo sigue, y el mismo cursor se coloca en el mapa. Toque la ruta en el mapa para colocarlo allí. La línea
bajo el perfil dice lo que hay bajo el cursor: distancia desde la salida, altitud prevista y altitud del relieve (ambas sobre el nivel del mar, AMSL), altura sobre el suelo (su diferencia), y el
espacio aéreo en el que está en ese momento. Bajo el mapa, este bloque de datos muestra el perfil; la lista de los
espacios de un punto o los puntos de notificación de un aeródromo se abren en su lugar cuando los pide, y el perfil
vuelve al cerrarlos. La pastilla con forma de nube, (las tres pastillas — perfil, nube, «i» — están siempre en la línea superior, a la derecha; la que no tiene nada que mostrar solo se atenúa), lo sustituye (la pastilla del perfil lo devuelve) por el corte
meteorológico a lo largo de la ruta (viento, temperatura, nubes, engelamiento) a la altitud del vuelo; el corte sigue el mismo cursor, y un toque sobre
él lo mueve. El botón «Meteo de la ruta» es la única acción: muestra la previsión ya guardada y, si no hay, la lee; después nombra el modelo elegido por el medio de la ruta («Meteo de la ruta · AROME 12 h»); si la pasada tiene más de 12 h (previsión guardada en el dispositivo, sin conexión), su edad se dice con palabras, en alerta («AROME, pasada del 29/11 a las 12 h UTC (hace 28 h)»); este nombre se escribe en una línea sobre el corte, no solo en la información del botón; desde el toque, la hoja dice «Leyendo el tiempo de la ruta…» con los segundos transcurridos y el botón queda ocupado (diez toques son una lectura); la lectura se detiene a los 20 s; el final siempre se dice: el corte, o el motivo (sin conexión, límite del día, más de 20 s, respuesta HTTP, nada recibido, vuelo sin nivel) con «Reintentar». La última pastilla, «i» (atenuada mientras el dibujo no tiene leyenda), abre sobre el perfil su leyenda (qué es cada trazo, banda y marca); arrastrar el dedo sobre el corte mueve el cursor como en el perfil. El perfil y el corte se dibujan a la altura exacta del bloque, con su eje de distancias siempre a la vista: en un bloque bajo quitan etiquetas de niveles, nunca el eje.

<a id="maps-profile-spaces"></a>**Los espacios del perfil.** El perfil solo muestra los espacios en los que entra la trayectoria vertical prevista (con 500 ft de margen); los sectores de una misma familia que se solapan (las CTA de Dublín) forman allí una sola envolvente, nombrada por la familia; el espacio de ruta libre (FRA) y las zonas W o de investigación meteorológica solo aparecen con la capa «Otros espacios» encendida; como mucho se nombran siete espacios, los demás en la lista de abajo. Las aerovías que sigue la ruta son allí bloques con nombre (« UN460 », suelo – techo): donde un espacio de clase superior (A a D) las cubre, se dibuja ese espacio, no la aerovía; un espacio de clase F no cubre nada. Los espacios de clase E, F y G se dibujan con un fondo claro y se nombran los últimos, para no ocultar el resto.

**Los espacios según el zoom y la complejidad.** La visualización solo depende del zoom y del nivel de complejidad: todos los espacios, las grandes familias (FIR y UIR, TMA y CTA, CTR) incluidas, se leen en el corredor del vuelo mientras «Solo alrededor del vuelo» está marcada, en toda la vista si no (las notas lo dicen y cómo ver más); cada familia aparece en su umbral de zoom, que un nivel de complejidad desplaza un nivel. El tamaño de la hoja no cambia nada. Los FIR solo existen en las bases publicadas para Francia.

**La ficha de un espacio.** Toque un espacio —su bloque en el perfil, o su fila en la lista de los espacios de un punto del mapa (sin pasar el ratón: un dedo no lo tiene, y las condiciones ocupan varias líneas)— y se abre su ficha: nombre y tipo (una P dice «prohibido»), límites, la activación publicada (AZBA, NOTAM), horarios y condiciones del AIP cuando la base los lleva, organismo y frecuencia, fuente y fecha. Queda una línea franca para las zonas R, D, TSA y TRA: «actividad real no conocida: solo horarios publicados (ni NOTAM ni AZBA leídos)». Siete líneas, luego «n más». La base actual del SIA aún no lleva los horarios ni las observaciones: la ficha lo dice. En el perfil, un primer toque en un bloque lo elige (se resalta, su nombre y sus límites aparecen sobre el perfil con un botón «Ficha»); un segundo toque en ese bloque, o el botón, abre la ficha; un toque en otro sitio no elige nada: el perfil nunca se sustituye sin un gesto explícito. La ficha conserva la pila de los espacios del punto: bloques suelo → techo sobre la escala de niveles, encuadrada en sus límites (nunca vacía), el elegido resaltado; un toque en un bloque cambia la ficha. Está junto a la pila en vista ancha, debajo en el teléfono, donde la pila queda arriba mientras la ficha se desplaza.

**En la ficha de una zona R, D o P.** Junto al código, el nombre usual tal como se publica («R 12 — MONT SAINT MICHEL»); después, cuando la base los lleva, la naturaleza del peligro y el organismo con las condiciones de penetración (ENR 5.1 del AIP de Francia: francés y luego inglés en la misma celda, tal como se publican, nunca traducidos), los horarios, las condiciones y observaciones del AIP, el organismo y la frecuencia, y la fuente con el ciclo del texto. Una zona de openAIP se dice «mantenida por la comunidad». Un campo que la fuente no da no muestra nada: nunca se inventa un horario.

<a id="maps-profile-zoom"></a>**Ampliar el perfil.** Para leer el perfil con precisión, ciérrelo sobre una parte del vuelo: pellizque con dos dedos (el centro de los dedos se queda en su sitio) y arrastre con dos dedos para mover la ventana; un solo dedo sigue siendo el cursor de lectura. La escala de altitudes se reajusta a lo que muestra la ventana (de ahí viene la precisión), las marcas de distancia (NM) se estrechan con ella, y los puntos fuera de la ventana no se dibujan. Un doble toque vuelve al vuelo entero, igual que el botón «Vuelo entero», que aparece en la línea superior mientras el perfil está ampliado. En pantalla: la rueda amplía alrededor del puntero (con Ctrl siempre; sin Ctrl, salvo que el perfil se desplace con la página; el panel lateral de Combustible se queda en su sitio, la rueda amplía allí también), la rueda horizontal mueve la ventana ajustada, arrastrar también (con el vuelo entero, arrastrar es el cursor de lectura), Mayús + arrastrar traza un rectángulo sobre las distancias y lo amplía, un doble clic vuelve al vuelo entero. La ampliación se conserva mientras la página siga abierta y la ruta no cambie; nunca se guarda. El corte meteorológico se amplía de la misma manera (mismos gestos, mismo botón «Vuelo entero») y la ventana es la misma para los dos: amplíe uno, pase al otro con la ficha y encontrará la misma parte del vuelo; el corte también reajusta su escala de altura a lo que muestra.

**La misión del vuelo.** Cuando el vuelo lleva una misión, la ficha «Misión <identificador>» está en la línea de la hoja, a la derecha de «Capas»: un toque abre la ficha de la misión en Combustible (la misma ficha que en el encabezado de Combustible). Un vuelo sin misión no tiene ficha.

**Una pantalla fija.** Nada entre el encabezado y el mapa: el mapa y el bloque de datos llenan la pantalla, y nada se desplaza salvo el contenido del bloque. Los botones están sobre el mapa: a la derecha, de arriba abajo, «Editar la ruta» (el lápiz), «Recentrar», el modo de mapa, «Editar en el mapa» (las cuatro flechas) y, al final, la pantalla completa (Esc sale de ella). «Capas» está en la línea de la hoja, a la izquierda de su asa, junto a lo que abre; sin nada que dibujar, la hoja se reduce a esa línea. El bloque es una hoja: arrastre su línea superior (la barrita; a su altura normal la línea no lleva título sobre un perfil o un corte, solo las tres pastillas) hacia arriba para
ampliarlo, hacia abajo para reducirlo a esa línea, lo que deja toda la altura al mapa; un toque en la línea lo reduce o
lo devuelve a su altura normal.

**Seis modos de mapa.** El botón del modo, a la derecha del mapa, muestra el modo elegido; tóquelo para ver los seis
modos. «IFR bajo»: aerovías inferiores, espacios aéreos, altitudes mínimas y radioayudas. «IFR alto»: aerovías
superiores (UN…, UM…), espacios por encima del FL195. «VFR»: fondo topográfico con las ciudades, los espacios útiles en
VFR, los puntos de notificación y los obstáculos. «Topo»: el fondo OpenTopoMap (relieve y curvas de nivel en sus teselas; «© OpenTopoMap, © OpenStreetMap» bajo la «i»), solo con los aeródromos, las ciudades y los obstáculos, sin hipódromos ni RTBA; la casilla «Curvas de nivel» está atenuada en ese fondo (lleva las suyas); si sus teselas no llegan, el Mapa lo dice («fondo topográfico no disponible: fondo de reserva») y recupera el fondo anterior con el relieve sombreado y nuestras curvas (cada 500 ft o 100 m según su unidad, las directoras numeradas), la casilla actúa entonces; una casilla «Curvas de nivel» marcada que no muestra nada dice que solo aparecen desde el zoom 9. La casilla «Relieve sombreado» apaga el relieve en las vistas que lo tienen (VFR de un mapa de misión, fondo de reserva), y el marco graduado (grados de latitud y longitud) está marcado en las vistas VFR y topográfica. «CAM»: vuelo
militar, el IFR de su nivel más las pistas de reabastecimiento, los tracks NAT del día, las zonas R, D, P, TSA, TRA, CBA
y la red de vuelo bajo a todos los niveles. «Auto» elige según el nivel de su vuelo (IFR alto desde el FL195). El modo
se conserva en este dispositivo.

**Cuanto más se acerca, más dice.** De lejos, el mapa solo muestra los grandes aeródromos, las aerovías y sus nombres.
Más cerca: los puntos de las aerovías (triángulos y radioayudas), el nivel mínimo de cada aerovía («F195»), luego la
distancia del tramo, su rumbo («097°»), los puntos de notificación y los obstáculos. De cerca, cada obstáculo lleva su
altura sobre el suelo, y la altitud de su cima entre paréntesis («434 AGL (771)»). Un aeródromo se dibuja según lo que dice la base: un aeródromo de hierba es un aeródromo, uno cuyo estado no está publicado se dibuja como los demás; las plataformas ULM y los aeródromos de uso restringido aparecen de cerca, y se pueden tocar en cuanto están dibujados. Cuando falta sitio, el código de un aeródromo cede a los puntos de la ruta, a los puntos de notificación y a las radioayudas: no se escribe a ese zoom, su símbolo se queda y un toque abre su ficha.

<a id="maps-layers"></a>**Las capas.** El botón de capas, a la izquierda del mapa, abre en el bloque de datos, en lugar del perfil, la lista de lo que dibuja (la cruz ✕ devuelve el perfil). Primero, bajo la elección del vuelo, el control «Complejidad»: actúa como si el zoom fuera otro, un nivel de zoom por paso (de −4 a +4) — menos detalles hacia la izquierda, más hacia la derecha. Lo que muestra cada zoom lo fija el administrador (Ajustes, tarjeta «Administración»). Luego la línea «Aeródromos», sin casilla: los aeródromos siempre están visibles; debajo, sus cinco signos, cada uno con su palabra: pista pavimentada, sin pista pavimentada conocida, superficie de agua, militar o privado, helipuerto. Luego las familias de espacios (TMA /
CTR, D / R / P, FIR, otros), aerovías inferiores y superiores, radioayudas, puntos de aerovía, puntos de notificación
VFR, obstáculos, altitudes mínimas, ciudades, retícula, alternativo, nombres de los espacios, nombres de las aerovías.
Marque o desmarque: el mapa sigue, y su elección se conserva para este ajuste en este dispositivo. «Restablecer todo»
vuelve a la elección de origen. Arriba del todo, «Solo alrededor del vuelo (más rápido)», marcada de origen en IFR, limita
espacios y aerovías a la cercanía del vuelo: el título del panel termina entonces con «alrededor del vuelo», y el chip «i»
dice que fuera del corredor no se lee nada; desmarcada («si no, toda la vista»), se lee toda la vista, con la misma
densidad en todas partes, filtrada solo por la complejidad — salvo una vista de más de 3 000 NM de ancho, leída alrededor
del vuelo de todos modos (el chip «i» lo dice). De cerca, todo se dibuja de todos modos. Cada elemento del mapa tiene su rango de zoom: los puntos de notificación VFR solo aparecen
muy cerca, los CTR de cerca, las TMA en vista media, las FIR de lejos. El tamaño del mapa también cuenta: en un marco
pequeño (teléfono, panel de la vista doble) muestra menos elementos que en uno grande con el mismo zoom, como si
estuviera más lejos (el zoom se corrige con la media del alto y del ancho del marco, 900 px sin corrección). Bajo su umbral, una capa marcada lo dice en la línea bajo su casilla: «Capa oculta a este zoom: acerque.» (las aerovías superiores; las ciudades, bajo el umbral de las ciudades medianas). La línea sigue al zoom; su lugar se mantiene mientras la capa esté marcada.

<a id="maps-airspaces"></a>**Toque o pase por encima para saber más.** Toque, haga clic o pase sobre el nombre de una aerovía, la etiqueta de un
espacio o una barba de viento: una pequeña burbuja da lo esencial en dos líneas — para una aerovía, el tramo (punto →
punto), su distancia, sus rumbos, su límite inferior y superior; para un espacio, su nombre y sus límites en notación
AIP («TMA 8 AQUITAINE 2000|FL145 D»). Tocado en otro punto dentro de un espacio, el bloque de datos bajo el mapa muestra
los espacios bajo el dedo, uno o varios, en lugar del perfil: un gráfico de niveles, como el perfil vertical (una
columna numerada por espacio, de su límite inferior al superior), y luego la lista numerada con sus límites, leída como el eje vertical: lo más alto arriba (el número 1 es el espacio de techo más alto, a la izquierda del gráfico), lo más bajo abajo. Las FIR, UIR, SIV y sectores de control sin límites, como todo espacio de la superficie al techo, no se dibujan ni se cuentan (no se atraviesan): sus nombres se leen en una línea plegada «También aquí (n)» bajo la lista y en una última línea gris del globo de paso del ratón («También aquí: FIR PARIS · SIV POITIERS»), la FIR o el SIV a llamar, sin columna. La cruz ✕,
Esc o un toque en un lugar vacío del mapa lo cierran y el perfil vuelve, otro toque sobre espacios lo reemplaza; mover
el mapa lo deja. El mapa no se mueve ni cambia de tamaño. El globo de paso del ratón sigue el puntero, dura 5 segundos,
cede el sitio al siguiente y se cierra con un toque en otra parte o un movimiento del mapa. Sobre una radioayuda, el
globo da su tipo, su indicativo y su frecuencia; cuando varias están en el mismo sitio, el mapa guarda la más útil (VOR,
TACAN o DME, luego NDB, luego ILS) y el globo nombra las demás («también aquí: ILS 25L BG 109.9»). En el perfil, el dedo
o el ratón dan igualmente los espacios atravesados.

<a id="maps-vfr"></a>**Los puntos de notificación VFR de un aeródromo.** Pase el ratón sobre un aeródromo: sus puntos de notificación y las
secuencias tomadas de sus cartas VAC se iluminan (círculos con nombre, líneas entre los puntos). En el mapa, un punto de
notificación solo lleva su código corto («NA», «E», «SE»…), para que el mapa siga siendo legible; el nombre largo está
en el globo y en la lista. Toque el aeródromo: el mapa se acerca a sus puntos si están apretados, y el bloque de datos (su línea dice el código, luego la naturaleza del aeródromo si la base la sabe —«cerrado», «altipuerto», «plataforma de ultraligeros»…—, luego el nombre)
bajo el mapa, en lugar del perfil, da la lista de puntos (código, nombre largo, restricciones), las secuencias (con la
página de la VAC) y luego las instrucciones de la VAC, plegadas página por página; se desplaza si el contenido es largo.
Sigue abierto mientras mueve el mapa: la cruz ✕ o Esc lo cierran y el perfil vuelve, otro aeródromo lo reemplaza. Tocar
un punto de notificación abre igualmente el contenido de su aeródromo, ese punto primero. En modo VFR, los puntos de los
aeródromos de salida y de llegada se muestran de oficio. Una secuencia es una línea continua y fina, leída por el análisis o revisada por el autor (la ruta revisada sustituye entonces las secuencias leídas del aeródromo); una simple recta entre dos puntos de notificación, cuando no se ha leído ningún trazado, es más fina y pálida; el trazo discontinuo queda para las variantes. Estos datos se extraen automáticamente de las VAC: están
marcados «por verificar» y no son la ruta publicada; la carta VAC prevalece. Cuando el aeródromo se ha analizado a mano,
el bloque lo dice, las rutas llevan su nombre, sus pistas y sus condiciones, un trazado leído sigue la carta VAC
y una flecha marca una ruta de sentido único. Los puntos de notificación de la base siempre están, en
negro para los aviones y en verde para los helicópteros; las secuencias y las instrucciones de las VAC se añaden una vez
importadas por el administrador (Ajustes › Mantenimiento). Un punto de notificación es una sola línea en la lista y una sola etiqueta en el mapa, aunque la base y la carta VAC
lo nombren a la vez: la línea conserva la descripción y la posición publicada de la base, y dice «posición VAC a 1,2 NM» cuando la carta VAC
lo sitúa a más de media milla de allí. Cuando un aeródromo tiene en este equipo su carta de aproximación visual (VAC) y su carta para helicópteros (VACH), se leen juntas: los puntos de notificación de ambas están en la misma lista y en el mapa. Dos puntos cercanos que las cartas nombran con dos códigos distintos siguen siendo dos puntos. Un punto que solo da la carta para helicópteros lo dice tras su nombre: « HA (helicópteros) ». Una carta que llega después de la otra en el mismo ciclo hace que el aeródromo se lea de nuevo, sin ningún gesto por su parte. Esto vale para los aeródromos con código de cuatro letras; la lectura sigue siendo parcial: lo que el lector no ha leído no se muestra, las cartas prevalecen.

<a id="maps-started"></a>**En vuelo.** Una vez iniciado el vuelo en Combustible, el mapa muestra dónde debería estar (avión hueco, «previsto
14:32Z») y dónde está (avión lleno, orientado a su rumbo, con la traza volada punteada, desde la salida, conservada al cambiar de pestaña). En las notas del bloque de datos, bajo el perfil, una línea da la diferencia: adelantado o retrasado (minutos y NM), a cuántas NM de la ruta, y su altitud frente a
la prevista; el perfil muestra las dos altitudes. De cerca, cada punto lleva su hora estimada (ETA) bajo su nombre, sin tapar nunca un aeródromo, en UTC («14:52Z»), la hora local entre paréntesis en la salida y la llegada. «Seguir» mantiene
el mapa en su posición; mover el mapa lo detiene. Solo se muestra cuando la posición es conocida y aparece sin pulsar: el mapa nunca se mueve solo bajo su dedo (única excepción: llega por la línea «Vuelo en curso › Mapa» del estado, se activa entonces en cuanto la posición es conocida, si no ha movido el mapa). Si la posición se pierde y vuelve, regresa pulsado solo si lo estaba y no ha movido el mapa entretanto. «Seguir» nunca cambia el zoom: cuando el aparato y su posición prevista (el avión hueco «previsto 14:32Z») caben juntos en la vista, el mapa se centra entre los dos; si no, en el aparato, que siempre tiene prioridad. Sin posición (GPS o red no activados) no hay botón «Seguir» (ni atenuado: solo aparece cuando la posición es conocida), una notificación lo dice una vez, la línea queda en las notas con un botón «Activar la posición»; una posición de más de 2 minutos aparece en gris. La línea termina con la fuente de la posición: GPS, red,
IVAO, VATSIM, X-Plane o Little Navmap. Las horas estimadas también se muestran para un vuelo fechado en Combustible, antes de su salida. Una vez llegado, la nota «Llegado» sustituye a la línea y «Seguir» desaparece; un desvío se indica en las notas.

**El seguimiento del vuelo.** Durante un vuelo iniciado, un seguimiento se coloca DEBAJO del mapa (nunca encima: no oculta ni el avión ni la ruta): en el teléfono una línea —«LUGEN 5 min → 124°», el próximo punto, el tiempo hasta él y la derrota que sigue, la del plan de navegación—, que se toca para abrirla (empieza plegada; desplegada, pliega la hoja inferior a su asa, y abrir la hoja la pliega a su línea: un solo panel desplegado a la vez, el mapa conserva al menos la mitad de la altura); en una pantalla de 1 000 px o más, una columna de 340 px a la derecha del mapa, que se estrecha. Abierto: PRÓXIMO PUNTO (el tiempo y la distancia, «luego derrota … a …»), después tres casillas: DESCENSO (el tiempo y la distancia antes del inicio del descenso, o «en descenso»), PREVISTO EN EL PUNTO (la hora prevista y el combustible restante) y SEGURIDAD. Sin posición real, la línea dice «Según el plan — GPS o red no activados». No se inventa ninguna velocidad: sin velocidad respecto al suelo real ni velocidad verdadera en la ficha, la línea da el punto, su distancia y la ruta («NEPIX 62 NM → 125°»), sin tiempo; desplegado, el seguimiento dice por qué, con «Completar la ficha», y el adelanto o el retraso se dice en NM. El plan de navegación conserva entonces sus tramos, distancias y rutas, sus tiempos «—», y dice la causa una vez, al principio (no cuando el seguimiento desplegado al lado ya la dice); en el teléfono, la ruta ocupa la columna del rumbo (en una pantalla ancha tiene su propia columna). «Previsto en el punto» solo da combustible para un vuelo con cálculo. Cuando el vuelo ha empezado pero el seguimiento no tiene nada que decir, la línea lo dice en su lugar, sin gesto: «Seguimiento del vuelo no disponible: se muestra un mapa de misión / el vuelo ha llegado / la ruta tiene menos de dos puntos / ni posición ni presupuesto de Combustible / posición desconocida.»; y si el vuelo en curso es otra ruta que la del mapa: «Vuelo en curso: A → B. El mapa muestra otra ruta.» (dicho solo si el trayecto difiere de verdad: si solo difiere el inicio o la fase, el mapa recupera por sí mismo el vuelo del marco, fuera de la edición de la ruta, y el seguimiento vuelve sin frase) **El marcador en vivo.** En tierra, con el simulador, el mapa pide al marco una posición cada 2 s y dibuja el marcador del avión y su traza entre dos escrituras del vuelo, sin redibujar el mapa; solo se mueve a partir de 2 m o 3°, y en reposo no se redibuja nada; sin posición desde hace 20 s, vuelve el marcador escrito en el vuelo.

**Vientos en altura.** Cuando Combustible tiene la previsión del viento al nivel del vuelo, el mapa la muestra en barbas
a lo largo de la ruta: en cada punto, y cada 50 NM entre dos puntos. El asta señala de dónde viene el viento; un
banderín vale 50 kt, una barba 10 kt, media barba 5 kt. Toque una barba (o pase el ratón por encima): la burbuja da la
dirección, la fuerza, la temperatura, el nivel y la hora de la previsión. Las barbas nunca se posan sobre el trazo de la
ruta: se desplazan, una a la izquierda del sentido de vuelo, la siguiente a la derecha, a 48 puntos de pantalla como
mínimo una de otra. La capa «Vientos en altura» las oculta.
Las barbas se leen de la misma previsión que el corte meteorológico (no se pide nada más): si el corte tiene viento, el mapa también. Donde el modelo elegido no cubre la ruta (el medio de la ruta lo elige) no hay flecha: la burbuja dice «Sin viento aquí (fuera de ARPEGE)»; nunca la misma flecha repetida. El gesto «Meteo de la ruta» lee entonces el modelo que cubre (GFS) para esos huecos, y cada barba dice su modelo en la burbuja. En una vista de más de 3 000 NM de ancho (una ruta a otro continente) las barbas están ocultas y las notas lo dicen: acerque para verlas.

**Controladores en línea.** La capa «Controladores en línea (IVAO / VATSIM)» (apagada al principio) lee los flujos públicos de las dos redes cada 90 s mientras está encendida. Cada controlador es una pequeña pastilla en su aeródromo, del color de su red (IVAO cian, VATSIM naranja), su letra y su borde en blanco, de día como de noche; tocarla da las posiciones, sus frecuencias y su red. El perímetro de un controlador en línea lleva por dentro una banda del color de su red, solo en su contorno exterior: para una torre, la CTR que contiene su aeródromo; para una aproximación, toda la familia de TMA que cubre su aeródromo; para un centro, la FIR de su código. Cuando varias familias están sobre el aeródromo, la base no dice cuál: solo queda la pastilla, y su burbuja dice «Perímetro no conocido en la base.». Durante un vuelo iniciado, el seguimiento dice «Dentro: ZZEX_APP 120.500 (IVAO)» cuando el avión está en el perímetro a su altitud, y «Pronto: … · 2 min» cuando entra en los próximos 2 minutos o 5 NM (plegado, su línea lo dice en corto: «ZZEX_APP 2 min»); cada línea va precedida de la pastilla de la red, la del mapa, y «Pronto» se escribe en la tinta de aviso; una nota lo dice una vez por controlador y se cierra sola a los 8 s; tocarla muestra el espacio. Una altitud fuera de los límites del espacio no dice nada. El aviso de entrada se da mientras el Mapa está abierto.

![Las pastillas de los controladores en línea en un aeródromo, de noche y de día: torre y ATIS de IVAO en cian, rodadura de VATSIM en naranja, letra y borde blancos](manual/img/atc-pastilles.png)

**Escalones.** Si la ruta fija un nivel en algunos puntos en Combustible, el perfil dibuja los escalones: ascenso,
nivel, nuevo ascenso o descenso, con el final del ascenso y el inicio del descenso calculados de nuevo. Los puntos de
giro de la ruta también se marcan en el perfil.

**Ascenso y descenso.** Los rombos violetas marcan el final del ascenso (TOC) y el inicio del descenso (TOD), tanto en
el mapa como en el perfil. Vienen del cálculo de Combustible; sin él, el mapa los estima con regímenes de ascenso y de
descenso habituales, y escribe entonces « ≈ » antes de TOC / TOD en el mapa (« ≈ TOC ») y después en el perfil (« TOC ≈ 62 NM »). Cuando falta sitio, el mapa escribe primero el nombre del aeródromo, luego los números de pista,
las radioayudas, los procedimientos, la ruta (nombres, horas, TOC / TOD) y por último lo demás; una hora estimada o el
nombre de TOC / TOD se desliza a lo largo de la ruta antes de callarse (el rombo queda).

**Un vuelo que nombra una misión.** El mapa sigue siendo el del vuelo, con todo lo que sabe hacer (meteo, procedimientos, edición de la ruta, casillas de Capas, rutas propuestas); la misión se dibuja encima: sus zonas, sus puntos con función (salida, llegada, objetivo…) y, arriba a la izquierda, una ventana con su título, identificador, familia y dos listas: «Mapa suministrado» («Vuelo» primero, luego los mapas de la misión: elegir uno lo muestra en el sitio, Combustible sigue al lado, «Vuelo» vuelve al vuelo) y «Vista».

**Los mapas de misión.** Una misión se abre desde Misiones («Ver en el mapa»), o desde la ventana de un vuelo que la nombra; una ventana arriba a la izquierda del mapa es el único lugar para elegir la misión, su mapa suministrado (vista de conjunto, objetivo, detalle…) y su vista; la pestaña Capas solo ajusta lo que se muestra.
Cada
mapa se redibuja como en el estudio: mismo marco, mismo perfil de visualización, con los puntos de la misión, sus zonas
rayadas y su recorrido. El perfil vertical muestra entonces el de la misión.
Un mapa suministrado (elegido en la ventana de un vuelo, o «Ver en el mapa» desde Misiones) muestra: una banda arriba da su título, su identificador, su familia, el mapa suministrado mostrado y, si hay varios, su elección (siete como máximo). Las zonas son una mancha ligera con su nombre, los puntos llevan su función (salida, llegada, objetivo…) y la leyenda («i») las nombra. La lista de vistas de la banda depende de la familia de la misión: civil, VFR, IFR y solo fondo; militar, VFR, topográfica, IFR y tránsito a baja altitud (RTBA y reabastecimiento); rescate, búsqueda, aduanas, VFR, topográfica, IFR bajo e IFR alto. El guion «−» de la banda la pliega (no se abandona nada: un botón de la columna, a la derecha del mapa, la vuelve a abrir). La cruz de la banda de una misión en preparación pregunta primero: «¿Abandonar la preparación de la misión?»; si se rechaza, nada cambia; si se acepta, se van la banda, el mapa elegido y los puntos que impone la misión (sus otros puntos se quedan) y se vuelve al vuelo con todas sus capas; otra misión se elige en la lista de capas. El mapa se abre en la vista de su uso: el perfil que lleva el YAML del mapa tiene prioridad; si no, los mapas de objetivo, detalle, cita y zona de una misión operativa (SAR, MEDEVAC, FIRE, LE, ISR, COMBAT, MARITIME, AAR, AIRLIFT, COMMAND: todo salvo comercial) se abren en VFR topo (relieve, obstáculos, VRP, aeródromos VFR, espacios bajos), el mapa general y una misión comercial mantienen la vista del vuelo. La banda ofrece «Vista»: VFR topo, IFR o Solo fondo; la elección se recuerda para ese mapa en el dispositivo, y quitar la banda devuelve la vista del vuelo.

**Una misión en varias partes.** El mapa solo muestra lo que el piloto puede ver: lo que pertenece a una parte aún no abierta (un lugar, una zona, el objetivo) no se dibuja ni se nombra, nada dice siquiera que existe; cuando la parte se abre en vuelo, sus lugares aparecen. El estado de las partes abiertas es el que «Asignación de misiones» guarda en este dispositivo: si falta, o si la misión no es la suya, el mapa se queda en la parte visible. Una misión sin parte oculta se dibuja como siempre.

<a id="maps-edit"></a>**Modificar la ruta en el mapa.** Toque «Editar en el mapa» (las cuatro flechas, a la derecha del mapa; un pliegue «Cómo hacerlo», arriba a la izquierda del mapa, da la ayuda del modo): los puntos de giro se rodean de un
círculo. Arrastre un punto sobre un fijo, una radioayuda o un aeródromo: se coloca allí (soltado en otro lugar, se
vuelve un punto libre, nombrado por sus coordenadas, como 4530N00030E). Para añadir un punto, toque «+» (en la misma columna)
y luego el lugar deseado (o mantenga pulsado medio segundo): sobre un fijo, una radioayuda o un aeródromo se coloca
allí, en otro lugar es un punto libre; se añade al tramo más cercano. Un toque simple no añade nada: muestra la burbuja.
Toque un punto de la ruta: su tarjeta da su nivel y propone «Quitar». Un punto que la misión impone (encuentro, objetivo, fuente; cuadrado lleno, «impuesto por la misión» en su tarjeta) no se mueve ni se quita: el piloto conserva los demás puntos. La salida y la llegada no se mueven aquí. En el
perfil, arrastre un nivel hacia arriba o hacia abajo: el nivel cambia desde el punto que abre ese tramo, en pasos de
FL10 (en el primer tramo, es el nivel del vuelo); en la tarjeta de un punto, «−» y «+» hacen lo mismo. «Deshacer»
deshace el último gesto. Cada cambio se guarda enseguida en el vuelo, y Combustible rehace el cálculo; el perfil sigue.
Volver a tocar el botón (o Esc) cierra el modo, y el mapa vuelve a moverse con el dedo. Para escribir la ruta en texto, el lápiz arriba de la columna derecha («Editar la ruta») abre
el paso Ruta de Combustible. Mientras el modo está activo, la columna derecha solo conserva «Editar en el mapa», «+», «Deshacer», «Recentrar» y la pantalla completa.

**Superponer una carta.** En «Cartas del vuelo» y en la sección «Cartas» de un aeródromo, una carta georreferenciada en este equipo lleva el botón «Superponer»: se coloca sobre el mapa, una sola a la vez, y la vista no se mueve: tocar el título de su banner lleva la vista a ella; colocada del todo fuera de la pantalla, la nota «Carta superpuesta fuera de la pantalla.» lo propone con «Ver». El plano del aeródromo de una página de VAC tiene su propia línea, justo debajo de la de su página: «… · plano del aeródromo». Una VAC de varias páginas tiene una línea por página georreferenciada, nombrada por su número de página en el PDF, el de Mantenimiento › Cartas: «Aproximación visual (VAC) · página 2»; ese nombre no cambia cuando otra página se georreferencia. Bajo sus hojas georreferenciadas, una línea agrupada indica las demás páginas de la VAC aún no georreferenciadas, «2 páginas más de esta VAC no están georreferenciadas.», con enlace a esta VAC en Mantenimiento › Cartas; una página juzgada «no es un plano» no se cuenta, y la línea se calla en cero. Una carta georreferenciada automáticamente, una VAC o una carta de procedimiento (aproximación, salida, llegada) georreferenciada por sus graduaciones, lleva «georreferenciación automática, por verificar» en el banner de la carta colocada; una carta georreferenciada a mano o publicada georreferenciada no la lleva. El banner dice qué es la carta, el aeródromo, el tipo y su nombre (para un procedimiento, su designación, sin repetir su tipo: «LFXC · IAC · RNP RWY 05», «LFXC · SID · RWY 21 — LUGEN 1A»; un título leído del editor queda entero), y luego qué hoja: «LFXC · VAC · página 2» (el nombre de una VAC que solo repite su tipo se omite), «LFXC · VAC» para una VAC de una sola hoja. Cuando ambos no caben en una línea, la hoja pasa entera a la línea siguiente: «LFXC · IAC · RNP RWY 05» y debajo «página 2 · plano del aeródromo»; la línea de la hoja en la lista hace lo mismo, con el nombre entero: «Aproximación RNP RWY 05». Solo se corta lo que es la carta, primero el aeródromo, la designación al final, nunca la hoja. Una aproximación de varias páginas georreferenciadas tiene una línea por página. Una carta de procedimiento (aproximación, salida, llegada) se superpone por su carta: leída y georreferenciada en este equipo, ofrece «Superponer», aunque ninguna ficha de procedimiento la cite; una carta con varios procedimientos tiene una sola línea y se coloca una sola vez. Una carta de aproximación que no se puede superponer dice en su línea su causa y qué hacer: «Carta IAC aún no en este equipo: ábrala y el lanzador la guarda y la lee.» (durante la lectura: «guardada en este equipo, calibrando», hasta que termina la lectura, incluso al volver a abrir el aeródromo, nunca «aún no en este equipo»; en cuanto el lanzador ha dicho que guarda la carta, su línea dice «guardada en este equipo», luego lo que leyó de ella, sin volver a abrir la ficha; si se niega o no responde, el original se abre en su sitio y la línea conserva «aún no en este equipo»; ofrece «Superponer» una vez leída); para una carta de un ciclo pasado, cuando este equipo se quedó en el ciclo antiguo, «Carta IAC de un ciclo pasado: este equipo no tiene el ciclo vigente. Actualice la base en Datos.», «Datos» abre la cabecera de la página, y, cuando este equipo está al día, «Carta IAC citada por el vuelo: ya no se publica en el ciclo vigente.»; «IAC no superponible: su georreferenciación automática ha fallado. Calibrar a mano» (la calibración a mano de esta carta en Mantenimiento › Cartas; atenuado con su motivo por debajo del nivel Habitual o lejos del lanzador), el enlace abre Cartas en su página. Una carta de salida o de llegada (SID, STAR) se georreferencia como una aproximación, por las graduaciones del marco de su plano; leída en este equipo y no georreferenciada, dice su causa como una aproximación: «SID no superponible: su georreferenciación automática ha fallado.», seguido de «Calibrar a mano» (la calibración de esta carta en Mantenimiento › Cartas; atenuado con su motivo por debajo del nivel Habitual o lejos del lanzador). Ausente de este equipo, una carta de salida o de llegada dice su causa como una aproximación: «Carta SID aún no en este equipo: ábrala y el lanzador la guarda y la lee.» (durante la lectura: «guardada en este equipo, leyéndose»). Una carta guardada y no leída dice su estado bajo su título, en gris («lectura fallida» y su motivo, «aún sin leer»); cuando cada carta no leída del aeródromo lo dice así, «Cartas aún no leídas.» ya no se escribe. Mientras el lanzador lee las cartas, la línea del aeródromo dice «Lectura de las cartas de este equipo en curso.». Cuando varias cartas de un grupo comparten la causa, cada línea la dice en pocas palabras y la frase se escribe una sola vez, al pie del grupo. Si el original de la carta falta en este equipo cuando la superpone, su línea lo dice: «original ausente de este equipo: vuelva a abrir la carta»; «vuelva a abrir» abre la carta, el lanzador la guarda de nuevo y «Superponer» sigue disponible. Una carta que el lector de PDF no dibuja dice «Carta ilegible: no se superpone.». Si el lanzador no responde, el aviso del marco lo dice: «El lanzador del puesto no responde: vuelva a iniciarlo y reintente.», una sola vez aunque fallen varias cartas; «Reintentar», cuando el lanzador vuelve a responder, coloca la última de esas cartas sin otro gesto. Una carta cuyos datos de lectura rechaza la suite lo dice en su línea, «lectura fallida, datos rechazados», con «Reintentar»; su enlace se queda, sin «Superponer», y las demás cartas del aeródromo siguen disponibles.

**Lo que cubre la carta superpuesta.** La carta superpuesta se coloca encima de lo que dibuja la base (espacios, aerovías, radioayudas, aeródromos y sus pistas, puntos de notificación, trazados leídos en las VAC, el suelo) y debajo de lo que es del vuelo: la ruta y sus procedimientos, sus nombres, distancias y rumbos, TOC y TOD, la pista elegida, la alternativa, los vientos, los controladores en línea, la misión, la posición de la aeronave. Se superpone al 100 %; el cursor de su etiqueta la vuelve transparente y deja ver lo que hay debajo. Fuera de su marco, nada cambia. Un toque sobre la carta superpuesta toma el objeto de la base que hay debajo, y la ventana o la ficha dice su nombre: si la carta está mal georreferenciada, no es el objeto dibujado en la carta en ese lugar.

**Ruta sin guardar.** Si el almacenamiento del dispositivo rechaza la escritura (lleno, averiado), el Mapa lo dice una vez y conserva su edición en memoria, aunque salga del Mapa sin guardar nada, por ejemplo para liberar espacio en Ajustes › Datos sin conexión: al volver, el Mapa la escribe de nuevo y la ruta modificada está en pantalla. También lo reintenta en cada gesto. Lo mismo vale para la cruz de la ventana de una misión.

## Sin conexión

**Lo que funciona sin conexión.** El mapa, los espacios aéreos, los aeródromos, las radioayudas y el perfil siguen
disponibles sin conexión para las zonas ya consultadas, y para las guardadas en Ajustes › Datos sin conexión. Guarde
allí la zona de su vuelo antes de salir: todo estará allí, incluso sin conexión.

**El mapa de fondo.** El fondo (carreteras, ciudades, relieve en color) viene de Internet. Sin conexión, el mapa se
dibuja sobre un fondo liso con el contorno de los países, y una línea lo indica; todo lo demás está allí.

**El relieve del perfil.** El relieve del perfil también viene de Internet. Sin conexión, el perfil muestra en su lugar
la altitud mínima de seguridad de cada cuadro atravesado (en guiones marrones), y una línea lo indica.

## Casos particulares

**Sin vuelo.** Sin vuelo preparado, una tarjeta arriba del mapa propone «Abrir Combustible» (salvo si Combustible ya está al lado) y dice, debajo, el estado de la base aeronáutica de este equipo. El mapa se abre en su aeródromo habitual (Ajustes › Identidad), en el centro de la parte visible; tocarlo abre su ficha. Sin aeródromo habitual, la tarjeta propone «Indicar mi aeródromo habitual». Los mapas de misión siguen accesibles desde la lista de las capas.

**Vuelo que cruza la línea de cambio de fecha.** Un vuelo que cruza el meridiano 180° (de Siberia a Alaska, por ejemplo) se dibuja de una sola pieza: el mapa continúa al otro lado de la línea, las marcas de distancia, el perfil y el corte meteorológico siguen la ruta, que sigue guardada con longitudes entre −180° y 180°.

**Base aeronáutica ausente.** Si la base aeronáutica todavía no ha sido publicada por un dispositivo de la aerolínea,
el mapa solo muestra la ruta, y lo dice una vez (notificación, luego nota del bloque de datos).

**Zona no guardada.** Sin conexión, sobre una zona nunca consultada ni guardada, el mapa no tiene nada que mostrar; el
botón «Datos sin conexión» abre los ajustes para guardarla la próxima vez.

**Ciclo distinto.** Cada mapa de misión conserva el ciclo de datos con el que se hizo. Si la base actual es de otro
ciclo, una línea lo dice: los espacios aéreos pueden haber cambiado desde entonces.

**Misión antigua.** Una misión guardada antes de esta versión no lleva su perfil de visualización. El mapa toma
entonces el perfil habitual del tipo de mapa (detallado para un objetivo o un detalle, simplificado si no) y lo indica.
Basta con abrir la misión en el estudio y guardarla para que conserve después el suyo.

<!-- fr: ff4c3341b041 -->

<!-- chapter: atmosphere -->
# Meteo

La atmósfera a lo largo del vuelo preparado en Combustible: un mapa meteorológico al nivel elegido, el corte vertical de
la ruta, el corte de un punto, a la hora de salida o más tarde.

## Cómo usarlo

<a id="atmosphere-flight"></a>**El vuelo.** Meteo muestra siempre el vuelo preparado en Combustible (ruta, nivel, fecha del vuelo). Sin vuelo previsto,
la página lo dice y lleva a Combustible; «Ver el ejemplo» muestra un vuelo de demostración, marcado como tal en el
asa.

<a id="atmosphere-load"></a>**Cargar la previsión.** El botón de carga (la flecha hacia abajo, a la derecha del mapa) lee la previsión a lo largo de
la ruta y alrededor de ella. No se pide nada al abrir: la página muestra lo que el aparato ya ha guardado, y el botón dice de antemano lo que
costaría la carga, como parte de la cuota de 24 h («Cargar (≈ 5 % de la cuota de 24 h)»; «Cargar» a secas por debajo del 1 %, o «ya en el dispositivo»). Fuera de la
zona del vuelo, el mapa muestra el sinóptico mundial publicado con la aplicación, sin pedir nada.

<a id="atmosphere-map"></a>**El mapa meteorológico.** Isobaras, isotermas, nubes, viento, corriente en chorro y convección, al nivel elegido con la
pastilla del nivel («Suelo», el nivel solicitado, la trayectoria calculada o una altitud fija). La pastilla de capas, a la izquierda del asa de la
hoja, abre un panel sobre el mapa, justo encima de la hoja: elige lo que se dibuja en el mapa y en el perfil, y el corte sigue visible
abajo, redibujado con cada casilla; la cruz o Escape lo cierra. Toque un punto ya leído del mapa (un lugar de la ruta o un punto de la rejilla, con sus barbas) para abrir su corte: un dedo toma el punto en un radio de 22 px (gana el más cercano), un ratón en 8 px; un toque en el mapa vacío no lee nada.

<a id="atmosphere-zones"></a>**La zona del vuelo y el mundo.** Una línea fina rodea la zona del vuelo: dentro, la previsión fina cargada para el vuelo
(Météo-France AROME 1,3 km y ARPEGE 0,1° sobre Francia, ICON en Europa); fuera, el sinóptico mundial (GFS de la NOAA,
publicado con una malla de 5°). Los dos modelos no dicen exactamente lo mismo: un salto de las líneas al cruzar la línea
es normal. El panel de capas nombra los dos modelos y su malla. Sin sinóptico mundial, o con uno de más de 12 h, la primera línea de la hoja inferior lo dice y ofrece «Construir (2 min)»: el lanzador de este equipo lo calcula (GFS de la NOAA, sin clave) y la capa llega al mapa; sin lanzador, la línea dice dónde hacerlo.

<a id="atmosphere-date"></a>**La fecha del vuelo.** El cursor bajo el asa adelanta la hora de 0 a 72 horas desde la salida prevista: el mapa, el
corte y los cortes de punto siguen. Cuando una parte del cursor queda fuera de la previsión leída (una salida prevista ya
pasada, días aún no cargados), una banda bajo el cursor muestra las horas cubiertas; fuera de ellas se muestra la hora más
cercana, ⚠ lo indica en la línea del cursor y en el asa, y aparece un aviso.

<a id="atmosphere-cut"></a>**El corte y los cortes de punto.** Bajo el mapa, el corte muestra la ruta de un extremo a otro, del suelo hasta por
encima del nivel del vuelo. Tóquelo para abrir el corte del punto más cercano (el perfil vertical de la atmósfera allí);
◀ y ▶ pasan al corte vecino, ✕ vuelve al corte de la ruta. El dibujo cabe siempre en el bloque, con su eje de distancias
visible; amplíe el bloque para ver más detalle.

<a id="atmosphere-zoom"></a>**Ampliar el corte.** Pellizque el corte con dos dedos (o Ctrl + rueda) para mostrar solo una parte, y deslícelo con dos
dedos; las distancias, los puntos, los vientos y la escala de alturas siguen la parte mostrada. Un solo dedo conserva su
papel (abrir un corte de punto, mover el bloque). «Vuelo entero», en la línea del asa, un doble toque o un doble clic
vuelven a la ruta entera; un cambio de ruta también.

<a id="atmosphere-details"></a>**Los detalles.** El botón de la lista, a la derecha del mapa, muestra en el bloque el resumen
del vuelo (distancia, perfil, ascenso, viento medio y desviación de la atmósfera tipo en crucero, isoterma de 0 °C), los
aeródromos (METAR y TAF) y la tabla a lo largo de la trayectoria calculada; toque una fila de la tabla para abrir el corte
de ese lugar.

<a id="atmosphere-settings"></a>**Vuelo y ajustes.** El botón del avión, a la derecha del mapa, abre el vuelo mostrado: su
origen (el vuelo actual de Combustible, el ejemplo, un archivo `current_flight.json` o una ruta escrita), la salida (UTC),
el nivel solicitado, la velocidad de crucero, los datos (previsión Open-Meteo o demostración sin conexión) y la cuadrícula
del mapa. Un segundo toque en el botón vuelve al corte.

<a id="atmosphere-legend"></a>**La leyenda.** La pastilla «i», en la línea del asa a la derecha (después de ◀ y ▶), muestra la leyenda de lo dibujado;
un toque en la leyenda, en la pastilla o Escape la cierra.

- Corte: trayectoria calculada (continua: ascenso, crucero, descenso), nivel previsto (guiones), nivel solicitado
  (puntos), fin del ascenso e inicio del descenso (TOC, TOD), nubes (gris, más oscuro: más cubierto), isotermas cada
  5 °C (0 °C azul grueso), inversiones y engelamiento (rayado), viento (barbas: media 5 kt, entera 10, banderín 50),
  base estimada de los cúmulos (puntos grises), relieve, puntos de la ruta (líneas verticales); en un bloque alto, las
  bandas inferiores: nubosidad baja, media, alta, precipitación, visibilidad inferior a 8 km.
- Corte de punto: temperatura (rojo), punto de rocío (verde), atmósfera tipo (guiones), los tres niveles del vuelo en
  ese lugar, inversiones, nubes (columna a la derecha), viento, relieve.

## Conviene saber

- La previsión viene de Open-Meteo (Météo-France AROME y ARPEGE sobre Francia, ICON en Europa, GFS en otros lugares);
  el sinóptico mundial viene de GFS (NOAA), cada 3 horas hasta 72 horas.
- Lo cargado se queda en el aparato y sirve sin conexión, en la reserva meteorológica que comparten Combustible, el
  Mapa y Meteo; el Mapa reutiliza su corte meteorológico. La parte de la cuota de 24 h de Open-Meteo ya utilizada en este dispositivo se
  indica en la línea de estado de Meteo y en el bloque de estado de Ajustes; cuando se alcanza, la pantalla da la hora a
  la que será posible una nueva solicitud.

<!-- fr: 914b8ea90c72 -->

<!-- chapter: report -->
# Informe

Escribir el informe de un vuelo en unos pocos toques, con o sin misión: el módulo retoma lo que ya sabe de su vuelo,
usted completa, guarda — y, si lo desea, el vuelo se registra en el sitio de la aerolínea en el mismo gesto.

## Cómo usarlo

<a id="report-steps"></a>**Tres pasos.** Bajo el título, «Informe para …» dice la compañía y su tipo (sin compañía nombrada en el equipo, no hay línea); mientras el informe no está guardado, «Cambiar» al lado propone las compañías y «Personal»: la elección se hace ahí mismo, el borrador queda tal cual; una vez guardado conserva la suya, y la cabecera dice «AAA ≠ BBB» cuando la compañía actual no es la suya. El informe se rellena en tres pasos: Vuelo, Misión, Resultado. En un teléfono, un paso cada vez
(«Siguiente» abajo); en un ordenador, los tres uno al lado del otro. Nada es obligatorio: lo que falta se indica en el
último paso, sin bloquear nunca el guardado.

<a id="report-step-1"></a>**El último vuelo.** Si su identificador IVAO (o VATSIM) está ajustado (⚙) y el dispositivo está en línea, una tarjeta
propone su último vuelo en la red: «Usar» rellena la aeronave, el indicativo, el trayecto y las horas sacadas de la
traza. El vuelo preparado en Combustible o Mapa se propone de la misma forma («Vuelo actual»); si se ha iniciado en
Combustible («Iniciar el vuelo»), aparece primero, «Vuelo iniciado a las hh:mm». La tarjeta dice en una línea todo lo
que se va a retomar, incluso lo que un tipo de misión no tiene casilla para mostrar (distancia, nivel). «Usar» rellena
también la hora de puesta en marcha (la hora de salida en Combustible) y el combustible a la salida (el combustible de
bloque del cálculo), todo recordado en la línea «Rellenado desde: …» bajo el título de la tarjeta. Guardar el informe termina el vuelo iniciado: Combustible vuelve a
la preparación, Mis vuelos quita «En curso», y el vuelo ya no se propone.

**Un vuelo de otra compañía.** Un vuelo preparado para una compañía y retomado cuando el dispositivo ha pasado a otra conserva la suya: la cabecera lo dice, la lista de familias es la suya y el informe se guarda para ella. Su familia y su serie vienen del paso Vuelo de Combustible (rellenadas por la misión); si se olvidaron en la salida, elíjalas aquí: el informe tiene la última palabra.

**Las otras fuentes.** Despliegue «Otras fuentes» para retomar su último vuelo IVAO o VATSIM, su plan de vuelo
SimBrief, o un texto pegado: un plan de vuelo OACI, la página de un vuelo del tracker IVAO o de StatSim, un METAR. Solo
se rellenan los campos vacíos; la línea «Rellenado desde: …» bajo el título de la tarjeta dice de dónde vienen. Si una fuente da otra cosa para campos ya rellenados, un
botón propone sustituirlos.

<a id="report-hard"></a>**Aterrizaje duro.** Bajo las horas, marque « Aterrizaje duro » tras un aterrizaje brusco y diga en una línea lo ocurrido. Mantenimiento lo lee: la revisión general de la aeronave pasa a ser debida. Sin marcar, nada se anota.

<a id="report-step-2"></a>**La misión.** En el segundo paso: la familia, dicha por su sigla y luego su nombre («SAR · Recuperación de personal», propuesta según su último informe), la serie, el identificador de la
misión si el vuelo sigue una, y después los bloques propios de la familia. Algunos bloques solo aparecen para una serie
(por ejemplo VIP o traslado en las misiones especiales). Mientras no abra este paso, aparece «por ver» en lugar
de ✓: la familia y la serie de un informe nuevo se toman por defecto. La serie por defecto es la primera de la familia, salvo en Comercial: «Pasajeros». Una familia añadida por la compañía numera sus informes con la letra que recibió en Ajustes.

<a id="report-step-3"></a>**El resultado.** En el último paso: el resultado, sus observaciones, la tripulación (usted primero, como comandante) y
el combustible a la salida y al aterrizaje. Las incoherencias — horas desordenadas, fecha futura, combustible que
aumenta — se señalan. El vuelo de una misión tomado con «Vuelo en curso» trae sus aterrizajes de precisión: el nivel (excelente,
perfecto, logrado, parcial) y la distancia al punto buscado, recalculados del cuaderno de la misión con la regla del archivo de la
misión; «Cuaderno de la misión» dice de dónde vienen. Solo cuentan los aterrizajes de este vuelo (desde su salida). Una distancia
corregida vuelve a juzgar el nivel; el nivel sigue siendo modificable y nada se envía sin usted. Un cuaderno modificado a mano repite
un nivel, no lo prueba.

<a id="report-load"></a>**Carga.** «Usar» toma la familia y la serie del vuelo; puede cambiarlos, el informe tiene la última palabra. Una serie que transporta (Carga, Pasajeros, VIP) añade, en el último paso, la tarjeta «Carga» con un solo campo: la carga embarcada en kg o el número de pasajeros. Cualquier otra serie no añade nada.

<a id="report-measures"></a>**Mediciones.** Al final del último paso, «Mediciones» lee los registros del Fuel Phase Monitor («Elegir registros», o «Desde la carpeta Output» en el puesto) y propone el vuelo que salió del aeródromo de salida de este informe y llegó a su llegada, a sus horas UTC con una hora de margen — nunca por la matrícula, la de una librea de X-Plane no es la suya; si varios vuelos encajan, se listan y usted elige; «Guardar este vuelo» pone su combustible consumido, su duración y sus fases en el informe, guardados con él, junto con su trayectoria reducida a 100 puntos: toda la aerolínea puede leerla, y la pantalla lo dice antes del toque. Una trayectoria demasiado larga o fragmentada no se guarda (su línea lo dice); sus mediciones sí. «Quitar» retira el vuelo y su trayectoria del informe. Nada más del registro se guarda.

<a id="report-save"></a>**Guardar.** El botón de abajo guarda el informe y le da su número en el primer guardado. Mientras no haya guardado, lo
introducido se conserva en el dispositivo y se recupera la próxima vez que lo abra.

**Registrar en el sitio.** «Guardar y registrar en el sitio» guarda y abre, en el mismo gesto, el formulario «Añadir un
vuelo» del sitio de la aerolínea con su vuelo. Inicie sesión en el sitio si hace falta, lance el marcador «→ Vol»:
rellena el formulario sin enviarlo; revíselo y envíelo en el sitio. El botón está en gris mientras la dirección del
sitio no esté ajustada (módulo Sitio).

**Mis últimos informes.** Plegados al final del primer paso, una línea por informe: toque uno para reabrirlo y
modificarlo. «Nuevo informe» vuelve a empezar con un informe en blanco; si lo escrito no está guardado (igual al abrir otro informe), la pantalla pregunta antes si se descarta.

## El prerrelleno en detalle

- **IVAO y VATSIM**: los vuelos de los últimos siete días de su identificador. Un vuelo cortado por desconexiones
  cuenta como un solo vuelo. La puesta en marcha y la parada corresponden a la conexión y a la desconexión cuando la
  traza empieza y termina en tierra; el despegue y el aterrizaje vienen de la traza.
- **Las horas** están en UTC, marcadas «(Z)» en los campos; el vuelo iniciado y la red las rellenan en UTC. Un
  informe más antiguo, introducido en la hora del dispositivo, se muestra convertido con la hora introducida en la línea bajo el título de la tarjeta
  («Despegue introducido 18:30 local»); solo se reescribe en UTC si lo guarda.
- **SimBrief**: su último plan (identificador ajustado en ⚙) — aeronave, ruta, nivel, velocidad, combustible previsto,
  METAR y TAF.
- **Desde Mis vuelos**: «Escribir el informe» de un vuelo abre un informe nuevo, ya rellenado con ese vuelo y su fecha;
  «Abrir el informe» reabre el que existe.

## Los números de informe

Con un identificador de misión, el número sigue la misión y cuenta los intentos (CRM-016-1, CRM-016-2…). Sin misión,
cada familia tiene su propia serie (CRM-A01-0, CRM-A02-0… para HEMS). Los números ya usados, incluidos los de los
informes de la suite completa, nunca se reutilizan.

## El marcador «→ Vol»

Despliegue «En el sitio de la aerolínea» en el último paso y arrastre el enlace «→ Vol» a la barra de marcadores de su
navegador. Solo sirve en el sitio: en la lista de aeronaves, abre la de su vuelo; en su página, «Añadir un vuelo»; en
el formulario, rellena los campos y señala las diferencias. En un teléfono, donde los marcadores son incómodos,
«Copiar los campos» pone la línea del vuelo en el portapapeles.

## Casos particulares

- **Sin conexión**: todo se escribe y se guarda en el dispositivo; el informe sale en la próxima sincronización. Solo
  las fuentes de red (IVAO, VATSIM, SimBrief) esperan a la red.
- **Sin lanzador**: IVAO y VATSIM solo son accesibles a través del lanzador de un ordenador; en otro lugar, pegue la
  página del vuelo (tracker IVAO, StatSim) en «Otras fuentes».
- **Sin trigrama**: el informe se escribe de todos modos; ajuste su trigrama (⚙) para que esté a su nombre.

<!-- fr: 50ded63b1de9 -->

<!-- chapter: flightlog -->
# Mis vuelos

Todos sus vuelos pasados en un mismo lugar, una línea por vuelo, del más reciente al más antiguo: sus informes, el
diario del sitio de la aerolínea y sus conexiones IVAO o VATSIM, sin duplicados.

## Cómo usarlo

<a id="flightlog-totals"></a>**Los totales.** Arriba, tres casillas: el número de vuelos, las horas bloque y los vuelos que aún no tienen informe,
para el período elegido. Justo debajo, los tres tipos de aeronave que más ha volado.

<a id="flightlog-fleet"></a>**El estado de las aeronaves.** Plegado bajo « Actividad »: para cada aeronave de la flota de su compañía, el aeródromo donde está (el de su último informe, o el del sitio cuando el sitio la muestra en otro lugar en una fecha posterior, marcado « (sitio) »), el combustible a bordo anotado en ese informe, sus horas de vuelo y el tiempo hasta su próxima revisión cuando la ficha del tipo da el umbral. « Ninguna revisión registrada »: el umbral se ha pasado, pero no hay ninguna revisión anotada desde la que contar. Desplegado, muestra el mapa de los aeródromos; lo que no se conoce se dice (« combustible desconocido », « ningún vuelo registrado »); toque una marca para resaltar sus aeronaves; las filas se ordenan por aeródromo. El fondo del mapa viene de Internet (OpenFreeMap), pedido solo cuando el mapa está en pantalla; sin conexión, un fondo liso con los contornos de los países.

<a id="flightlog-tracks"></a>**Los trayectos de sus vuelos medidos.** El mapa del estado de las aeronaves (en el teléfono, despliegue su línea «Mapa») muestra los trayectos que el Fuel Phase Monitor ha registrado en X-Plane, más oscuros o vivos cuanto mayor es la altitud. Elija encima una aeronave y un periodo (30 días, 7 días, este año, todo). Para una zona, desplace o amplíe el fondo de mapa que viene de Internet: la lista conserva solo los vuelos en pantalla. Despliegue la lista y toque un vuelo, o su trayecto en el mapa: resalta y se abre su perfil, la altitud a lo largo de la ruta; tóquelo de nuevo para cerrarlo. Una aeronave ajena a la flota lleva «(fuera de la flota)».

<a id="flightlog-tracks-tilted"></a>**La vista inclinada.** El botón «3D», en el mapa, muestra los trayectos inclinados: una cortina sube desde el suelo hasta la altitud del vuelo, y la página dice cuánto se amplían las alturas. La aguja marcada «N» señala el norte. La vista es fija y se dibuja también sin el fondo de mapa de Internet; «2D» devuelve el mapa.

<a id="flightlog-tracks-journals"></a>**Los registros.** El Fuel Phase Monitor es el script de la suite para X-Plane (FlyWithLua) que escribe un registro de cada vuelo: fases, combustible, posición, altitud. Esos registros están en el equipo del simulador: con el lanzador en ese equipo, la página los lee en la carpeta Output de X-Plane. En otro equipo lo dice, y «Elegir registros» abre archivos FuelPhaseMonitor que usted haya copiado; el botón de carpeta, junto a las opciones, abre otros. Los trayectos no se guardan ni se envían.

<a id="flightlog-filters"></a>**Los filtros.** Elija el período (7 días, 31 días, 1 año, todo), busque un indicativo, un tipo, una matrícula, un
aeródromo, una misión o un número de informe, o marque «Sin informe» para ver solo los vuelos que esperan uno. Sus
elecciones se quedan en el dispositivo: en la visita siguiente, una pastilla las recuerda («1 año · LFRS ✕») y las
quita de un toque. Un «—» en lugar del bloque: un informe sin horas.

<a id="flightlog-list"></a>**La lista.** Una línea por vuelo: la fecha, el indicativo, la ruta y el tiempo de bloque; cuando vuela para más de una compañía, la compañía de cada informe. Un punto naranja marca un
vuelo sin informe. En un ordenador, la línea muestra también la aeronave y el número del informe.

<a id="flightlog-detail"></a>**El detalle de un vuelo.** Toque una línea para desplegarla: de dónde viene el vuelo (informe, diario del sitio, red
IVAO o VATSIM), su hora, la aeronave, la misión y las observaciones. Un vuelo hecho en una aeronave de la flota de la aerolínea da
también su coste: las horas de calzos por el coste por hora, más el combustible consumido por su precio, calculados como en la ficha
de la aeronave (sin el mantenimiento, que pertenece a la aeronave). «al menos» dice que falta una parte, y por qué. No se da nada para
un vuelo personal o de otra aerolínea, ni cuando la aerolínea no ha ajustado ni coste por hora ni precio del combustible.

<a id="flightlog-debrief"></a>**El análisis del vuelo.** Un vuelo cuyo informe guardó las mediciones del Fuel Phase Monitor ofrece
«Análisis del vuelo» en su detalle: el aterrizaje encontrado en los archivos de aterrizaje y el combustible consumido. Bajo el
combustible, «Fases y combustible»: una casilla por fase del vuelo (rodaje, despegue, ascenso, crucero, descenso, aproximación,
aterrizaje) con su duración, y luego el detalle por fase, duración y combustible, plegado en un teléfono. «al menos» marca una fase
de la que una parte no tiene flujo conocido; «Otras fases» lleva el combustible fuera de estas siete, para que la tabla dé el total.
Por último, la altitud a lo largo de la trayectoria, cuando el informe guardó la trayectoria. Un informe guardado antes de las fases
no tiene esta parte.

<a id="flightlog-report"></a>**Escribir o abrir el informe.** En un vuelo que no lo tiene, «Escribir el informe» abre un informe nuevo, ya rellenado
con este vuelo — fecha, aeronave, indicativo, aeródromos — y una familia de misión propuesta. En un vuelo que lo tiene,
«Abrir el informe» lo vuelve a abrir para modificarlo.

<a id="flightlog-current"></a>**El vuelo en curso.** Un vuelo iniciado en Combustible («Iniciar el vuelo») y aún sin informe aparece en cabeza, «En
curso — iniciado a las hh:mm» (se señala el desvío), incluso antes de que el diario del sitio lo conozca. «Escribir el
informe» abre el informe, que propone este vuelo en primer lugar; una vez guardado el informe, la línea desaparece.

<a id="flightlog-more"></a>**Más.** Despliegue «Más» para exportar la lista filtrada en CSV (hoja de cálculo) o releer sus conexiones IVAO y
VATSIM.

## De dónde vienen los vuelos

- **Sus informes**: los que ha escrito, incluidos los de la suite completa. Un informe de la suite completa se abre en
  la suite completa.
- **El diario del sitio**: sus líneas del «Log des vols» de la aerolínea, recogidas por el módulo Sitio (pegado, o
  lectura por el lanzador).
- **La red**: sus conexiones IVAO y VATSIM de los últimos siete días (identificadores configurados en ⚙). Se muestran,
  nunca se guardan como vuelos.
- **Sin duplicados**: un mismo vuelo (misma fecha, mismo indicativo, misma matrícula) aparece una sola vez. El informe
  va antes que el diario, el diario antes que la red; un informe sin horas toma el tiempo de bloque del diario. Dos vuelos del mismo día con la misma aeronave (ida y vuelta) siguen siendo dos líneas:
  un informe cubre una sola línea del diario o de la red, en el orden de los vuelos del día.

## Casos particulares

- **Sin conexión**: se muestran los informes y el diario ya recibidos; la red espera a la conexión.
- **Sin lanzador**: IVAO y VATSIM solo se releen a través del lanzador de un equipo.
- **Sin trigrama**: configúrelo (⚙); es él quien elige sus informes y sus líneas del diario.

<!-- fr: f33fff2b054c -->

<!-- chapter: website -->
# Sitio de la aerolínea

El enlace entre la aplicación y el sitio de la aerolínea, que no tiene interfaz para aplicaciones: su diario de vuelos y
su flota llegan copiando y pegando (o a través del lanzador de un ordenador), y la dirección del sitio se ajusta aquí,
una sola vez para toda la aerolínea.

## Cómo usarlo

**Mi diario de vuelos.** En el sitio, abra la página «Log des vols» (el enlace «Abrir la página» lleva a ella),
seleccionar todo, copiar, luego pegue en la zona de la tarjeta y «Leer». Solo se conservan sus filas, las de su
trigrama; alimentan Mis vuelos.

**Flota de la aerolínea.** El mismo gesto con la página «Flotte» del sitio: las aeronaves, sus indicativos, su base y
su ubicación. El informe y el mapa la usan.

**Nada se escribe sin usted.** Tras «Leer», una vista previa dice lo que cambia: filas o aeronaves nuevas, modificadas,
sin cambios (y, para el diario, las filas de los otros pilotos, ignoradas). «Guardar» escribe, «Cancelar» lo deja todo
como antes.

**Leer a través del lanzador.** En un ordenador donde el lanzador sirve la aplicación, «Leer a través del lanzador» va a
buscar la página del sitio por usted, sin pegar, y luego muestra la misma vista previa, con **el host del que vienen los datos** («Leído del sitio: …»). Si ese host ya no es el de la última importación guardada, la vista previa lo señala: la dirección del sitio está en el ajuste de la aerolínea, que cualquier piloto puede cambiar. Donde el sitio no es accesible
(teléfono sin lanzador), el botón desaparece y pegar sigue siendo la vía.

**La aerolínea.** La tarjeta Aerolínea da el nombre, la dirección del sitio y la ruta de sus páginas («Registrar mi vuelo», diario, flota, página de una aeronave). Se modifica en una pantalla de ordenador y se muestra en solo lectura en
un teléfono. Este ajuste es común a toda la aerolínea; es el que activa «Guardar y registrar en el sitio» en el
informe.

## Conviene saber

- **La aplicación nunca escribe en el sitio** y nunca conoce su contraseña: usted inicia sesión en el sitio, y el
  marcador «→ Vol» del informe rellena el formulario sin enviarlo.
- **Pegar el HTML**: copiar la página desde el navegador conserva los enlaces de las aeronaves; «Pegar desde el
  portapapeles» los lee directamente cuando el navegador lo permite.
- **El diario se completa**: las filas que la página del sitio ya no muestra (páginas anteriores) se siguen
  conservando.
- **La flota se fusiona**: una aeronave de la página sustituye a la ya conocida (sus indicativos adicionales se
  conservan); las que no están en la página se quedan.

## Casos particulares

- **Sin trigrama**: el diario no puede elegir sus filas; ajústelo (⚙).
- **Dirección sin ajustar**: los enlaces a las páginas y el registro del vuelo esperan a la tarjeta Aerolínea.
- **Sin conexión**: pegar siempre funciona; lo guardado sale en la próxima sincronización.

<!-- fr: 34561ef000c6 -->

<!-- chapter: settings -->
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
Leídos por el lanzador, sin pasar por una página (lista calculada a partir de sus tablas cerradas de sitios; para cada sitio, para qué sirve y luego qué inicia la lectura: «automáticamente»: el lanzador la hace solo, dentro del límite indicado; «cuando un vuelo lo necesita»: un vuelo, o la necesidad de un aeródromo o de un ciclo, la pide, nunca por sí solo; «al abrir …»: la pantalla nombrada la pide al abrirse; «a petición suya»: un botón, un clic o una importación):

- `aeronav.faa.gov`: base aeronáutica de un país; a petición suya.
- `aim-prod.avinor.no`: sitio de un editor de eAIP; a petición suya.
- `aim.eans.ee`: sitio de un editor de eAIP; a petición suya.
- `aip.dfs.de`: base aeronáutica de un país; a petición suya.
- `aip.enaire.es`: base aeronáutica de un país; a petición suya.
- `airframedb.com`: tipos de aeronaves; a petición suya.
- `ais.lgs.lv`: sitio de un editor de eAIP; a petición suya.
- `ais.nav.pt`: sitio de un editor de eAIP; a petición suya.
- `api.github.com`: sectores de los controladores (VATSpy); a petición suya.
- `atc-bookings.vatsim.net`: reservas ATC de VATSIM; a petición suya.
- `cfapps.icao.int`: tipos de aeronaves; a petición suya.
- `doc8643.icao.int`: tipos de aeronaves; a petición suya.
- `eaip.avians.is`: base aeronáutica de un país; a petición suya.
- `eaip.eans.ee`: sitio de un editor de eAIP; a petición suya.
- `eaip.isavia.is`: base aeronáutica de un país; a petición suya.
- `eaip.lvnl.nl`: sitio de un editor de eAIP; a petición suya.
- `en.wikipedia.org`: tipos de aeronaves; a petición suya.
- `files.pythonhosted.org`: bibliotecas Python opcionales; a petición suya.
- `learningzone.eurocontrol.int`: tipos de aeronaves; a petición suya.
- `nfdc.faa.gov`: base aeronáutica de un país; a petición suya.
- `nms.aim.faa.gov`: rutas NAT del día (Atlántico Norte, FAA); al abrir el Mapa.
- `nms.aim.faa.gov`: rutas NAT del día (Atlántico Norte, FAA); cuando un vuelo lo necesita.
- `nomads.ncep.noaa.gov`: meteorología mundial (previsión global); automáticamente, como máximo una vez cada 6 h.
- `overpass-api.de`: plano del suelo de un aeródromo: calles de rodaje, puestos, puntos de espera (OpenStreetMap); cuando un vuelo lo necesita, como máximo una vez por ciclo AIRAC para cada aeródromo; tras un fallo, ningún nuevo intento antes de 10 min; antes de 1 h tras 3 fallos; antes de 6 h tras 6 fallos.
- `pypi.org`: bibliotecas Python opcionales; a petición suya.
- `raw.githubusercontent.com`: sectores de los controladores (VATSpy); a petición suya.
- `s3.openaip.net`: base aeronáutica de un país; a petición suya.
- `services6.arcgis.com`: base aeronáutica de un país; a petición suya.
- `www.aidu.mod.uk`: base aeronáutica de un país; a petición suya.
- `www.airnav.ie`: base aeronáutica de un país; a petición suya.
- `www.ais.fi`: sitio de un editor de eAIP; a petición suya.
- `www.aurora.nats.co.uk`: cartas que abre el mapa; a petición suya.
- `www.aviationfanatic.com`: tipos de aeronaves; a petición suya.
- `www.ead.eurocontrol.int`: base aeronáutica EAD, con su cuenta; a petición suya.
- `www.faa.gov`: base aeronáutica de un país; a petición suya.
- `www.lvnl.nl`: sitio de un editor de eAIP; a petición suya.
- `www.navcanada.ca`: base aeronáutica de un país; a petición suya.
- `www.nm.eurocontrol.int`: RAD de EUROCONTROL (restricciones de ruta); a petición suya.
- `www.sia.aviation-civile.gouv.fr`: base aeronáutica de un país; a petición suya.
- `www.sia.aviation-civile.gouv.fr`: cartas que abre el mapa; a petición suya.
- `www.sia.aviation-civile.gouv.fr`: procedimientos de un aeródromo (SIA); cuando un vuelo lo necesita, como máximo una vez por ciclo AIRAC para cada aeródromo o archivo leído.
- `www.simbrief.com`: tipos de aeronaves; a petición suya.
- `www.wikidata.org`: tipos de aeronaves; a petición suya.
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

<!-- chapter: references -->
# Textos de referencia

## Los textos citados

<a id="references-intro"></a>Los textos de los que la suite toma una regla, con la versión citada: le corresponde comprobar que sigue siendo la última. La suite no los lee; el enlace abre el texto en una pestaña nueva.

<a id="references-air"></a>**Reglas del aire.**

- **SERA**, Reglamento de Ejecución (UE) n.º 923/2012, art. SERA.3225 c). El artículo exige efectuar todos los virajes a la izquierda en la aproximación para aterrizar y después del despegue, salvo instrucciones o indicaciones contrarias del ATC. Lo que la suite toma de él: la mano izquierda por defecto, cuando no hay nada publicado para una pista. Versión consolidada del 15/02/2024. [Texto oficial consolidado en EUR-Lex (español)](https://eur-lex.europa.eu/legal-content/ES/TXT/HTML/?uri=CELEX:02012R0923-20240215)

<a id="references-fire"></a>**Incendios forestales y carga de agua.** Direcciones recogidas el 15/12/2026; pueden cambiar.

- Ordre national d’opérations feux de forêt et d’espaces naturels (ONO FDF) 2024, Ministerio del Interior (en francés): zonas de carga de agua, misiones de incendio. [ONO FDF 2024 (PDF, en francés, copia en enasis.fr)](https://enasis.fr/pluginfile.php/106177/mod_resource/content/6/ONO%20FDF%202024.pdf).
- Préfecture maritime de la Méditerranée, orden n.º 059/2021 del 01/04/2021 (en francés): ejes de carga de agua. [Orden (PDF, en francés)](https://www.premar-mediterranee.gouv.fr/uploads/mediterranee/arretes/4e33402666a06f854853da46481bbe5e.pdf).
- Préfecture maritime de l’Atlantique, orden n.º 2024/031 del 15/03/2024 (en francés): carga de agua en el Atlántico, texto en vigor. [Orden (PDF, en francés)](https://www.premar-atlantique.gouv.fr/uploads/atlantique/arretes/a0a173662bf5cf5a136d6b02ffd7f72b.pdf).
- Préfecture maritime de l’Atlantique, orden n.º 2023/092 del 14/06/2023 (en francés) — derogada por la orden 2024/031. La suite toma de ella los ejes de carga de agua del Atlántico. [Orden (PDF, en francés)](https://www.premar-atlantique.gouv.fr/uploads/atlantique/arretes/16de290b4cdbe5cab8fb7067e60d78e8.pdf).

<!-- fr: 4fae08d6bb25 -->
