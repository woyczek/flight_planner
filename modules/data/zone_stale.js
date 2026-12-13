// V3 data — « voies et points périmés » : la phrase d'une zone lue à un cycle ancien (SOG-0735 (2), mots de l'ergonome du 30 nov. 2026), la même
// sur la fiche d'une zone de Données (un État, au singulier) et sous la route de Carburant (une ou plusieurs zones de la route). Une seule
// phrase écrite ici, dans les quatre langues : aucun écran n'en compose une seconde. Fichier PUR : aucun import, aucune page, aucun réseau ;
// l'appelant donne les noms d'État (SOG-0556) et les dates déjà écrits.
//
// Le fait vient d'AeroDB : `aerodb.staleOf(zone)` → { airways?, points?, navaids?, vrp? : « AAAA-MM-JJ » } | null — le cycle réellement lu pour
// chaque sorte que le cycle en vigueur de la zone porte vide (frame/aerodb/zone_older.js : le moteur de route lit la même base).
//
// API :
//   KINDS : les sortes qui retombent sur un cycle plus ancien ;
//   staleCycleOf(stale) → le cycle à dire pour une zone : le PLUS ANCIEN des cycles lus (un « AAAA-MM-JJ » valide) ; null sans sorte périmée
//     (stale null, vide ou illisible : une entrée non fiable, rien d'autre qu'une date n'est reprise) ;
//   dayIso(v) → LE lecteur d'une date de Données : « AAAA-MM-JJ » (les 10 premiers signes) d'un texte qui commence par un jour qui EXISTE (« 2026-10-01 » ou
//     « 2026-10-01T05:00:00Z ») ; null pour tout le reste, jamais une chaîne vide (décision de l'ergonome du 12 déc. 2026, SOG-0927 n° 8) ;
//   dayText(iso, lang) → « 01/10/2026 » : la date du cycle, ÉCRITE ICI pour les deux écrans (jour avant mois dans toutes les langues sauf l'allemand « 01.10.2026 » : fr-FR, en-GB, de-DE,
//     es-ES, jamais le mois d'abord de l'anglais américain) ; null pour autre chose qu'un « AAAA-MM-JJ » qui existe (jamais une chaîne vide) ;
//   itemText(name, date, tt) → « Maroc (cycle du 01/10/2026) » ;
//   staleText(items, tt) → « Voies et points périmés : Maroc (cycle du 01/10/2026), Italie (cycle du 01/10/2026) ; aucune source plus récente. »
//     (items : [{ name, date }] ; '' sans item) ; tt(rangée, variables) est le traducteur de l'écran.

export const KINDS = ['airways', 'points', 'navaids', 'vrp'];

export const TX = {
  stale: ['Voies et points périmés : {l} ; aucune source plus récente.',
    'Airways and points out of date: {l}; no more recent source.',
    'Luftstraßen und Punkte veraltet: {l}; keine neuere Quelle.',
    'Aerovías y puntos desactualizados: {l}; ninguna fuente más reciente.'
  ],
  item: ['{n} (cycle du {d})', '{n} (cycle of {d})', '{n} (Zyklus vom {d})', '{n} (ciclo del {d})']
};

const DAY = /^\d{4}-\d{2}-\d{2}$/;

export function staleCycleOf(stale) {
  if (!stale || typeof stale !== 'object') return null;
  const days = KINDS.map(k => Object.hasOwn(stale, k) ? stale[k] : null).filter(v => typeof v === 'string' && DAY.test(v) && !Number.isNaN(
    Date.parse(v)));
  return days.length ? days.sort()[0] : null;
}

const LOCALES = {
  fr: 'fr-FR',
  en: 'en-GB',
  de: 'de-DE',
  es: 'es-ES'
};

export function dayIso(v) {
  const m = typeof v === 'string' ? /^(\d{4})-(\d{2})-(\d{2})/.exec(v) : null;
  if (!m) return null;
  const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
  // un jour qui n'existe pas (2026-13-45, 2026-02-30) ne se lit pas : il ne roule pas sur le mois suivant
  return d.getUTCFullYear() === +m[1] && d.getUTCMonth() === +m[2] - 1 && d.getUTCDate() === +m[3] ? m[0] : null;
}

export function dayText(iso, lang) {
  const day = dayIso(iso);
  if (day === null || day !== iso) return null;
  const d = new Date(Date.parse(`${day}T00:00:00Z`));
  return d.toLocaleDateString(LOCALES[lang] || LOCALES.fr, {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    timeZone: 'UTC'
  });
}

export const itemText = (name, date, tt) => tt(TX.item, {
  n: name,
  d: date
});

export const staleText = (items, tt) => {
  const list = (items || []).filter(x => x?.name && x?.date).map(x => itemText(x.name, x.date, tt));
  return list.length ? tt(TX.stale, {
    l: list.join(', ')
  }) : '';
};
