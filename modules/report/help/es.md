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

<!-- fr: 5af6b1c1e325 -->
