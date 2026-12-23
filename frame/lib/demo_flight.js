// V3 frame/lib (propriétaire : frame) — le geste « Voir la démo » du tutoriel du premier démarrage : le vol d'exemple livré (frame/aerodb/demo_flight.json, lu par `aerodb.demoFlight()`)
// devient le vol en cours de CET appareil, marqué `example: true`, puis Carburant s'ouvre dessus et le calcule (aucun profil ni devis n'est livré).
//   – rien n'est posé d'office : le geste seul écrit, jamais un chargement de page ;
//   – un vol en cours qui porte déjà quelque chose (et n'est pas l'exemple) : la question du cadre vient d'abord, avec `danger` (le bouton plein est « Garder mon vol ») ;
//   – le vol d'exemple n'a AUCUNE immatriculation ; `by: 'demo'` (la marque que Carburant reconnaît : le vol passe par adoptForeignFlight, ses points gardés tels qu'écrits ; jamais 'maps' : la Carte en lirait un profil périmé) ;
//   – la couche de données ne l'envoie jamais et ne le compte pas (frame/store/frame_data.js : isExample) ; un vol qui arrive du dépôt le remplace en entier.
// Module ES, sans stockage ni réseau : tout vient de l'appelant (`ctx` de l'aide : t, ask, flightData, notify, aerodb).

export const TX = {
  ask: [
    'Le vol en cours sur cet appareil sera remplacé par le vol d’exemple.',
    'The flight in progress on this device will be replaced by the example flight.',
    'Der laufende Flug auf diesem Gerät wird durch den Beispielflug ersetzt.',
    'El vuelo en curso en este dispositivo será sustituido por el vuelo de ejemplo.'
  ],
  go: ['Voir la démo', 'See the demo', 'Die Demo ansehen', 'Ver la demo'],
  keep: ['Garder mon vol', 'Keep my flight', 'Meinen Flug behalten', 'Conservar mi vuelo'],
  failed: [
    'Le vol d’exemple n’a pas pu être posé sur cet appareil.',
    'The example flight could not be set on this device.',
    'Der Beispielflug konnte auf diesem Gerät nicht angelegt werden.',
    'No se pudo poner el vuelo de ejemplo en este dispositivo.'
  ]
};

/** Vrai si le vol en cours porte déjà quelque chose du pilote (le critère de « Nouveau vol ») : démarré, route, niveau ou mission ; jamais l'exemple lui-même. */
export const hasFlight = f => {
  if (!f || typeof f !== 'object' || f.example === true) return false;
  const r = f.route || {};
  return !!(f.started?.at || r.text || r.dep || r.arr || r.points?.length || f.level?.ft || f.mission);
};

/** Le document du vol en cours pour l'exemple lu (`example` : `aerodb.demoFlight().flight`) : la forme vide de Carburant, la route et l'appareil de l'exemple, SANS immatriculation. */
export const exampleDoc = (example, now = new Date().toISOString()) => ({
  schema: 1,
  aircraft: {
    type: example.aircraft.type,
    sheetId: example.aircraft.sheetId
  },
  route: {
    text: example.route.text,
    dep: example.route.dep,
    arr: example.route.arr,
    altn: '',
    points: example.route.points.map(p => ({
      id: p.id,
      lat: p.lat,
      lon: p.lon
    })),
    distanceNm: example.route.distanceNm,
    trackDeg: example.route.trackDeg
  },
  level: {
    ft: null
  },
  wind: null,
  isaDev: 0,
  planned_at: null,
  ofp: null,
  theme: '',
  series: '',
  example: true,
  by: 'demo',
  updated_at: now
});

/** Le geste. Rend 'placed' (le vol d'exemple est le vol en cours), 'kept' (le pilote garde son vol : rien n'a changé) ou 'failed' (rien n'est écrit ; la raison est dite). */
export async function run(ctx, {
  now
} = {}) {
  const t = (row, v) => ctx.t(row, v),
    said = () => ctx.notify?.(t(TX.failed), 'err');
  let example;
  try {
    const r = await ctx.aerodb?.()?.demoFlight?.();
    example = r?.ok === true ? r.flight : null;
  } catch {
    example = null;
  }
  if (!example) return said(), 'failed';
  const [data, path] = ctx.flightData();
  try {
    const cur = await data.get(path);
    if (hasFlight(cur) && !(await ctx.ask(t(TX.ask), {
        ok: t(TX.go),
        cancel: t(TX.keep),
        danger: true
      }))) return 'kept';
    await data.put(path, exampleDoc(example, now));
  } catch {
    return said(), 'failed';
  }
  return 'placed';
}
