# Mis vuelos

Todos sus vuelos pasados en un mismo lugar, una línea por vuelo, del más reciente al más antiguo: sus informes, el
diario del sitio de la aerolínea y sus conexiones IVAO o VATSIM, sin duplicados.

## Cómo usarlo

<a id="flightlog-totals"></a>**Los totales.** Arriba, tres casillas: el número de vuelos, las horas bloque y los vuelos que aún no tienen informe,
para el período elegido. Justo debajo, «Actividad» resume el mismo período: plegada, la aeronave más volada, sus ejercicios y sus tomas, este mes y el mes pasado; desplegada, las horas por mes (una frase y luego doce barras como máximo, el mes en curso rayado), y después sus vuelos por mes, por aeronave y por tipo (las horas y las tomas de cada uno). Toque una de estas líneas para limitar la lista de vuelos. Las tomas vienen de los archivos de aterrizajes del equipo o del elegido en «Más»; la completa que termina un ejercicio nunca se cuenta como toma. Cada ejercicio lleva al análisis de su vuelo (›). Sin archivo de aterrizajes, ni tomas ni ejercicios; un archivo ilegible, o vuelos sin hora UTC, se dicen en una línea.

<a id="flightlog-fleet"></a>**El estado de las aeronaves.** Plegado bajo « Actividad »: para cada aeronave de la flota de su compañía, el aeródromo donde está (el de su último informe, o el del sitio cuando el sitio la muestra en otro lugar en una fecha posterior, marcado « (sitio) »), el combustible a bordo anotado en ese informe, sus horas de vuelo y el tiempo hasta su próxima revisión cuando la ficha del tipo da el umbral. « Ninguna revisión registrada »: el umbral se ha pasado, pero no hay ninguna revisión anotada desde la que contar. Desplegado, muestra el mapa de los aeródromos; lo que no se conoce se dice (« combustible desconocido », « ningún vuelo registrado »); toque una marca para resaltar sus aeronaves; las filas se ordenan por aeródromo. El fondo del mapa viene de Internet (OpenFreeMap), pedido solo cuando el mapa está en pantalla; sin conexión, un fondo liso con los contornos de los países.

<a id="flightlog-tracks"></a>**Los trayectos de sus vuelos medidos.** El mapa del estado de las aeronaves (en el teléfono, despliegue su línea «Mapa») muestra los trayectos que el Fuel Phase Monitor ha registrado en X-Plane, más oscuros o vivos cuanto mayor es la altitud. Elija encima una aeronave y un periodo (30 días, 7 días, este año, todo). Para una zona, desplace o amplíe el fondo de mapa que viene de Internet: la lista conserva solo los vuelos en pantalla. Despliegue la lista y toque un vuelo, o su trayecto en el mapa: resalta y se abre su perfil, la altitud a lo largo de la ruta; tóquelo de nuevo para cerrarlo. Una aeronave ajena a la flota lleva «(fuera de la flota)».

<a id="flightlog-tracks-tilted"></a>**La vista inclinada.** El botón «3D», en el mapa, muestra los trayectos inclinados: una cortina sube desde el suelo hasta la altitud del vuelo, y la página dice cuánto se amplían las alturas. La aguja marcada «N» señala el norte. La vista es fija y se dibuja también sin el fondo de mapa de Internet; «2D» devuelve el mapa.

<a id="flightlog-tracks-journals"></a>**Los registros.** El Fuel Phase Monitor es el script de la suite para X-Plane (FlyWithLua) que escribe un registro de cada vuelo: fases, combustible, posición, altitud. Esos registros están en el equipo del simulador: con el lanzador en ese equipo, la página los lee en la carpeta Output de X-Plane. En otro equipo lo dice, y «Elegir registros» abre archivos FuelPhaseMonitor que usted haya copiado; el botón de carpeta, junto a las opciones, abre otros. Los trayectos no se guardan ni se envían.

<a id="flightlog-filters"></a>**Los filtros.** Elija el período (7 días, 31 días, 1 año, todo), busque un indicativo, un tipo, una matrícula, un
aeródromo, una misión o un número de informe (la búsqueda se lanza con Intro o al salir del campo), o marque «Sin informe» para ver solo los vuelos que esperan uno. Sus
elecciones se quedan en el dispositivo: en la visita siguiente, una pastilla las recuerda («1 año · LFRS ✕») y las
quita de un toque. Un «—» en lugar del bloque: un informe sin horas.

<a id="flightlog-list"></a>**La lista.** Una línea por vuelo: la fecha y, debajo, la hora de salida en UTC cuando se conoce («09:30Z»; nada para un informe sin horas ni para una línea del diario del sitio, cuyo huso horario no se conoce), el indicativo, la ruta y el tiempo de bloque; cuando vuela para más de una compañía, la compañía de cada informe. Un punto naranja marca un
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

<!-- fr: 57b886c6be2d -->
