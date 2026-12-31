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
//   staleText(items, tt) → « Voies et points périmés : Maroc (cycle du 01/10/2026), Italie (cycle du 01/10/2026) ; relecture en cours. »
//     (items : [{ name, date, end?, day? }] ; '' sans item) ; tt(rangée, variables) est le traducteur de l'écran. UNE phrase par FIN (l'ergonome, 31 déc. 2026) : la tête
//     et les noms ne changent pas, la fin dit ce que la base sait (`end`, une clé de ENDS ; `day` : le jour de `asked`). Un item sans fin connue ne dit RIEN de plus que son
//     cycle (« … (cycle du 01/10/2026). ») : « aucune source plus récente » n'est écrit que pour `none-found`, ce que la base PROUVE ;
//   endKey(newer, o) → la clé de fin du code `newer` d'AeroDB (null : aucune fin) ; o : { place: 'route' | 'sheet', launcher, running, failed } ;
//   rereadText(names, tt) → « Voies et points relus : {noms}. La route affichée a été calculée sur l'ancien cycle. » (la phrase de la relecture finie, appelée par Carburant).

export const KINDS = ['airways', 'points', 'navaids', 'vrp'];

export const TX = {
  stale: ['Voies et points périmés : {l}{e}',
    'Airways and points out of date: {l}{e}',
    'Luftstraßen und Punkte veraltet: {l}{e}',
    'Aerovías y puntos desactualizados: {l}{e}'
  ],
  item: ['{n} (cycle du {d})', '{n} (cycle of {d})', '{n} (Zyklus vom {d})', '{n} (ciclo del {d})'],
  reread: ['Voies et points relus : {n}. La route affichée a été calculée sur l’ancien cycle.',
    'Airways and points read again: {n}. The route shown was computed on the old cycle.',
    'Luftstraßen und Punkte neu gelesen: {n}. Die angezeigte Route wurde mit dem alten Zyklus berechnet.',
    'Aerovías y puntos releídos: {n}. La ruta mostrada se calculó con el ciclo anterior.'
  ]
};

/** Les fins de la phrase, dans l'ORDRE où les phrases d'une même route s'écrivent ; la fin d'un item sans clé connue est '.' (rien d'affirmé). */
export const ORDER = ['reading', 'waiting', 'failed', 'by-hand', 'ead', 'not-personal', 'none-found', 'asked', 'no-launcher'];
export const ENDS = {
  reading: [' ; relecture en cours.', '; being read again.', '; wird neu gelesen.', '; relectura en curso.'],
  waiting: [' ; relecture en attente.', '; re-read waiting.', '; erneutes Lesen wartet.', '; relectura en espera.'],
  failed: [' ; la relecture a échoué.', '; the re-read failed.', '; erneutes Lesen fehlgeschlagen.', '; la relectura ha fallado.'],
  // les mots des raisons existantes de la fiche : `source-old` (« un fichier plus récent est à déposer »), `source-old-ead-end` (« à relire avec l’EAD »), la coche d'usage personnel
  'by-hand': [' ; un fichier plus récent est à déposer.', '; a newer file is to be dropped.', '; neuere Datei ablegen.',
    '; falta un archivo más reciente.'
  ],
  ead: [' ; à relire avec l’EAD.', '; read again with the EAD.', '; erneut mit dem EAD lesen.', '; releer con el EAD.'],
  'not-personal': [' ; en attente de la coche d’usage personnel.', '; waiting for the personal-use tick.',
    '; Warten auf das Häkchen für den persönlichen Gebrauch.', '; a la espera de la casilla de uso personal.'
  ],
  'none-found': [' ; aucune source plus récente.', '; no more recent source.', '; keine neuere Quelle.',
    '; ninguna fuente más reciente.'
  ],
  asked: [' ; rien de plus récent à la source le {d}.', '; nothing more recent at the source on {d}.',
    '; am {d} nichts Neueres an der Quelle.', '; nada más reciente en la fuente el {d}.'
  ],
  'no-launcher': [' ; à relire sur un poste avec le lanceur.', '; to be read again on a computer with the launcher.',
    '; auf einem Rechner mit Starter neu zu lesen.', '; a releer en un equipo con el lanzador.'
  ]
};
const NONE = ['.', '.', '.', '.'];

/** Vrai pour une fin qui demande un GESTE du pilote (un fichier à déposer, à relire avec l'EAD, la coche, une relecture échouée) : la fiche n'écrit alors pas « Rien à faire » sous cette ligne (31 déc. 2026, l'ergonome : deux phrases qui se contredisent) ; reading, waiting, asked, none-found ou sans fin : le pilote n'a rien à faire. */
export const asksGesture = end => end === 'by-hand' || end === 'ead' || end === 'not-personal' || end === 'failed';

/** La clé de fin d'un code `newer` d'AeroDB (frame/aerodb/flight_need.js `NEWER` + `asked`) ; null : aucune fin (code inconnu, ou la base ne dit rien). o.place : 'route' (un vol : `unknown` part
 *  d'office, donc « en attente ») ou 'sheet' (la fiche d'un pays : personne ne relit d'office, `unknown` ne dit rien) ; o.launcher faux : « à relire sur un poste avec le lanceur » ; o.running : un travail de
 *  la base lit la zone (« en cours »), même sans code ; o.failed : la relecture a échoué (`skipped` why `failed`). Le cas d'un lanceur absent passe avant tout (rien d'autre ne peut y être su). */
export function endKey(newer, o = {}) {
  if (o.launcher === false) return 'no-launcher';
  if (o.running || newer === 'reading') return 'reading';
  if (o.failed) return 'failed';
  if (newer === 'unknown') return o.place === 'route' ? 'waiting' : null;
  return Object.hasOwn(ENDS, newer) && !['reading', 'waiting', 'failed', 'no-launcher'].includes(newer) ? newer : null;
}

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
  const groups = new Map();
  for (const x of (items || []).filter(x => x?.name && x?.date)) {
    // `day` : le jour de `asked`, DÉJÀ écrit par l'appelant comme `date` ; sans lui, `asked` ne dit rien (jamais « le  »)
    const k = Object.hasOwn(ENDS, x.end) && (x.end !== 'asked' || (typeof x.day === 'string' && x.day)) ? x.end : '',
      key = k === 'asked' ? `${k}|${x.day}` : k;
    groups.set(key, [...(groups.get(key) || []), x]);
  }
  return [...groups.keys()].sort((a, b) => ORDER.indexOf(a.split('|')[0]) - ORDER.indexOf(b.split('|')[0]) || (a < b ? -1 : a > b ? 1 :
    0)).map(key => {
    const k = key.split('|')[0],
      xs = groups.get(key);
    return tt(TX.stale, {
      l: xs.map(x => itemText(x.name, x.date, tt)).join(', '),
      e: tt(k ? ENDS[k] : NONE, {
        d: xs[0].day
      })
    });
  }).join(' ');
};

/** « Voies et points relus : {noms}. La route affichée a été calculée sur l'ancien cycle. » ('' sans nom) : les noms d'État déjà écrits, joints par une virgule. */
export const rereadText = (names, tt) => {
  const list = (names || []).filter(n => typeof n === 'string' && n);
  return list.length ? tt(TX.reread, {
    n: list.join(', ')
  }) : '';
};
