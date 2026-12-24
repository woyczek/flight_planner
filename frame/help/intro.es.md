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
  cuando no hay red, el número de llamadas meteorológicas del día (previsiones Open-Meteo, 10 000 permitidas al día), el fin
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
