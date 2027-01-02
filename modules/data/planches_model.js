// V3 data — calcul pur de Maintenance › Cartes, volet « Planches » : la file (puces, type, recherche, groupes par terrain, ordre), les
// mots d'une carte et la carte suivante. Aucun accès à la page, au réseau ni au stockage ; les textes viennent de planches_texts.js.
// La forme d'une carte est celle du contrat de données avec AeroDB (modules/data/SPEC.md, « Planches »).
import {
  plural
} from '../../frame/lib/plural.js';
import {
  isInsetSheet,
  sheetPieces,
  visualWords
} from '../../frame/lib/kept_charts.js';

/** Les puces de la file, dans l'ordre de l'écran. */
export const CHIPS = ['pending', 'uncalibrated', 'verified', 'refused', 'reissued'];
/** Le second groupe de puces, l'ÉTAT DES TRACÉS trouvés par le lecteur (le tour des tracés, à part du calage : une page est dans l'un et dans l'autre) : à juger, jugés bons, jugés faux. */
export const TRACK_CHIPS = ['tracks-todo', 'tracks-good', 'tracks-bad'];
/** Cette puce est-elle de l'état des tracés ? */
export const isTrackChip = k => TRACK_CHIPS.includes(k);
/** Les types du menu et les sortes de cartes qu'ils couvrent ('all' : toutes). */
export const TYPES = {
  all: null,
  vac: ['VAC', 'VACH'],
  iac: ['IAC'],
  sid: ['SID'],
  star: ['STAR'],
  ground: ['ADC', 'APDC', 'GMC'],
  other: ['OTHER']
};
const METHODS = ['grid', 'publisher', 'points', 'runway', 'manual'];
/** Les trois états d'un verdict de la carte vis-à-vis de la livraison (contrat : `delivery`) et les verdicts qu'une carte porte. */
const DELIVERY = ['todo', 'exported', 'delivered', 'local-only'];
const VERDICTS = ['good', 'bad', 'manual', 'not-a-map'];
/** L'état d'un retrait de verdict livré (contrat : `withdrawal`) ; les deux causes d'un verdict livré non appliqué (contrat : `notApplied`). */
const WITHDRAWALS = ['todo', 'exported'];
const NOT_APPLIED = ['edition', 'print', 'no-airport', 'too-far'];
/** La phrase de chaque cause d'un verdict livré non appliqué (texte de TXP) : elle se lit seule, sans titre au-dessus. */
const WHY = {
  edition: 'otherEditionWhy',
  print: 'notAppliedPrintWhy',
  'no-airport': 'noAirportWhy',
  'too-far': 'tooFarWhy'
};
/** Les trois causes d'un verdict du pilote qui reste sur ce poste (contrat : `localOnly` de la carte, un texte). */
const LOCAL_ONLY = ['not-exportable', 'no-airport', 'too-far'];
/** Une carte qui a un verdict livrable : son état de livraison et son verdict, tous deux dans le vocabulaire fermé du contrat. */
const shipped = c => DELIVERY.includes(c.delivery) && VERDICTS.includes(c.verdict);
/** Le verdict de la carte vient-il de la livraison ? Le champ `source` le dit ('delivered') : l'écran ne le déduit jamais. */
const fromSuite = c => c.source === 'delivered';

/** Le gabarit dont chaque {clé} est remplacée par vars[clé] (le texte brut : c'est l'appelant qui l'échappe). */
export const fill = (template, vars = {}) => String(template).replace(/\{(\w+)\}/g, (m, k) => Object.hasOwn(vars, k) ? String(vars[k]) : m);

/** La carte est-elle le plan du terrain d'une page VAC, sa seconde feuille ? Le champ `drawing` (AeroDB, SPEC § 5 octies) a une liste fermée, `plan` ; un champ absent
 *  est la page, ce qui couvre tout l'existant. */
export const isPlan = c => c?.drawing === 'plan';

/** Le genre sous lequel une carte cherche ce que les tables par genre donnent (calques de l'aide, échelle de départ du calage à la main) : le plan du terrain d'une VAC
 *  montre la plate-forme, il suit la table d'une carte de sol (ADC), non celle d'une VAC (repères VFR, circuit). */
export const tableKind = c => isPlan(c) ? 'ADC' : c.kind;

/** La clé d'une carte à l'écran : son PDF, sa page, son terrain et sa feuille (la page n'ajoute rien à la clé, le plan y met « :plan »). */
export const keyOf = c => `${c.sha256}:${c.page}:${c.icao}${isPlan(c) ? ':plan' : ''}`;

/** La clé d'une entrée du plan de livraison (`sha`, `page`, `icao`, `drawing`) : celle de la carte qu'elle dit. */
export const entryKey = e => keyOf({
  sha256: e.sha,
  page: e.page,
  icao: e.icao,
  drawing: e.drawing
});

/** Ce que les verbes d'AeroDB prennent pour désigner une carte : son PDF, sa page, son terrain et, pour le plan seulement, `drawing: 'plan'`. Un verdict sur le plan
 *  ne juge jamais la page, ni l'inverse. */
export const idOf = c => ({
  sha256: c.sha256,
  page: c.page,
  icao: c.icao,
  ...(isPlan(c) ? {
    drawing: 'plan'
  } : {})
});

/** La base nomme-t-elle la page comme une carte ? `sight` (AeroDB, SOG-1030 : « approche à vue », « atterrissage à vue », l'en-tête imprimé d'une VAC ou VACH). */
const namedChart = c => c.sight === 'approach' || c.sight === 'landing';

/** La page attend-elle sous le pli « n pages sans grille », hors de tout compte (SOG-1051, l'ergonome, 2 janv. 2027) ? Une page d'un fichier VAC ou VACH que rien ne
 *  cale (sans grille, ou non calée sans aucune cause) et que la base ne nomme pas comme une carte : du texte, un dessin. Nommée, elle reste « à caler ». Une page
 *  sans grille d'une autre sorte y attend comme avant ; une feuille « plan du terrain » est nommée par son dessin. Jamais un tri par numéro de page. */
export const folded = c => {
  const sheetFile = (c.kind === 'VAC' || c.kind === 'VACH') && !c.drawing;
  if (c.status === 'nogrid') return !(sheetFile && namedChart(c));
  return c.status === 'uncalibrated' && sheetFile && c.sightRead === true && !c.cause && !c.readFailed && !namedChart(
    c); // `sightRead` : jamais une page pas encore lue par le lecteur qui pose `sight`
};

/** La page sous le pli a-t-elle été lue sans qu'un titre de carte y soit reconnu ? Elle n'est pas dite « sans grille » : rien n'a lu cela (l'ergonome, 2 janv. 2027). */
export const untitled = c => folded(c) && c.status === 'uncalibrated';

/** La puce sous laquelle une carte se range : une page sous le pli attend sous « À vérifier », une page sans grille nommée comme une carte est « non calée », une page
 *  écartée (« pas un plan ») est jugée. */
export const chipOf = c => folded(c) ? 'pending' : c.status === 'nogrid' ? 'uncalibrated' : c.status === 'not-a-map' ? 'verified' : c
  .status;

/** La puce de l'état des tracés sous laquelle une carte se range, ou rien : le verdict sur ses tracés (`tracks`), sinon « à juger » quand la file dit que le lecteur en a trouvé (`tracksFound`).
 *  Une page sans grille, ou la feuille d'un plan, n'a pas de tracés à juger ici. */
export const trackChipOf = c => c.status === 'nogrid' || c.drawing ? null : c.tracks === 'good' ? 'tracks-good' : c.tracks === 'bad' ?
  'tracks-bad' : c.tracksFound === true ? 'tracks-todo' : null;

/** Une carte est-elle sous cette puce (de l'un ou de l'autre groupe) ? */
const inChip = (c, chip) => isTrackChip(chip) ? trackChipOf(c) === chip : chipOf(c) === chip;

/** Le nombre de cartes sous chaque puce, SELON LES FILTRES posés (le type, et le terrain cherché : `type`, `q`, `airfields`, comme `groups`) ; les pages sous le
 *  pli (`folded`) ne comptent sous aucune puce de calage (elles ont leur ligne repliée). Sans filtre : le total de la file. */
export function counts(cards, filters = {}) {
  const n = Object.fromEntries([...CHIPS, ...TRACK_CHIPS].map(k => [k, 0])),
    pass = passes(filters);
  for (const c of cards) {
    if (!pass(c)) continue;
    if (!folded(c) && Object.hasOwn(n, chipOf(c))) n[chipOf(c)]++;
    if (trackChipOf(c)) n[trackChipOf(c)]++;
  }
  return n;
}

/** Un texte comparable : sans accents ni casse. */
const plain = s => String(s ?? '').normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().trim();

/** Le filtre du type et du terrain cherché, commun à la liste et aux comptes des puces : une carte le passe-t-elle ? `q` cherche dans le code OACI et le nom. */
function passes({
  type = 'all',
  q = '',
  airfields = []
} = {}) {
  const names = new Map(airfields.map(a => [a.icao, a.name || ''])),
    kinds = TYPES[type] || null,
    want = plain(q);
  return c => !(kinds && !kinds.includes(c.kind)) && !(want && !plain(c.icao).includes(want) && !plain(names.get(c.icao) || '').includes(
    want));
}

/** Les cartes du choix, groupées par terrain : [{ icao, name, badge: 'dep' | 'arr' | '', cards, noGrid }]. Le départ du vol en cours
 *  d'abord, puis son arrivée, puis les autres par code OACI ; dans un terrain, l'ordre de la réponse. `airfields` : [{ icao, name }].
 *  `q` cherche dans le code OACI et le nom du terrain. */
export function groups(cards, {
  chip = 'pending',
  type = 'all',
  q = '',
  flight = null,
  airfields = []
} = {}) {
  const names = new Map(airfields.map(a => [a.icao, a.name || ''])),
    pass = passes({
      type,
      q,
      airfields
    }),
    out = new Map();
  for (const c of cards) {
    if (!inChip(c, chip) || !pass(c)) continue;
    const name = names.get(c.icao) || '';
    let g = out.get(c.icao);
    if (!g) out.set(c.icao, g = {
      icao: c.icao,
      name,
      badge: flight?.dep === c.icao ? 'dep' : flight?.arr === c.icao ? 'arr' : '',
      cards: [],
      noGrid: []
    });
    (folded(c) && !isTrackChip(chip) ? g.noGrid : g.cards).push(
      c); // sous une puce des tracés, une page à tracés est une ligne comme une autre
  }
  const rank = g => g.badge === 'dep' ? 0 : g.badge === 'arr' ? 1 : 2;
  return [...out.values()].sort((a, b) => rank(a) - rank(b) || (a.icao < b.icao ? -1 : a.icao > b.icao ? 1 : 0));
}

/** Les cartes dans l'ordre où l'écran les montre : les lignes d'un terrain, puis ses pages sans grille si son pli est ouvert. */
export const visible = (grouped, open = new Set()) => grouped.flatMap(g => open.has(g.icao) ? [...g.cards, ...g.noGrid] : g.cards);

/** La carte qui suit `key` dans la liste montrée (la première après la dernière), ou la première quand `key` n'y est pas ; null sans
 *  autre carte. */
export function after(list, key) {
  if (!list.length) return null;
  const i = list.findIndex(c => keyOf(c) === key);
  if (i < 0) return list[0];
  const n = list[(i + 1) % list.length];
  return keyOf(n) === key ? null : n;
}

/** La piste est-elle déjà dite par ce titre (le numéro en mot entier, « RWY 14R », « 14R » ou « ILS 14R Z » : jamais le début d'un autre mot) ? */
const saysRunway = (name, r) => new RegExp(`(^|[^0-9A-Za-z])${String(r).replace(/[^0-9A-Za-z]/g, '')}($|[^0-9A-Za-z])`, 'i').test(name);

/** Les pages de chaque document d'une file, gardées par liste (la liste change à chaque lecture de la file, pas à chaque ligne dessinée). */
const SHEETS = new WeakMap();
/** Le document `sha` a-t-il plusieurs pages ? Compté sur les cartes de TOUTE la file, jamais sur la liste filtrée : le plan d'une page est sur la page, il n'en fait pas une de plus.
 *  PROVISOIRE (DECISIONS) : le nombre de pages du PDF, `pages`, servi par AeroDB, le remplacera ; d'ici là une feuille seule dans la file d'un document de plusieurs pages ne dit pas
 *  la sienne. Un document que la file ne montre pas : `unknown` (faux ; une ligne qui doit nommer sa feuille sans connaître son document dit sa page, `true`). */
export function severalOf(cards, sha, unknown = false) {
  if (!Array.isArray(cards)) return unknown;
  if (!SHEETS.has(cards)) {
    const seen = new Map();
    for (const c of cards) {
      if (!c || typeof c.sha256 !== 'string') continue;
      (seen.get(c.sha256) || seen.set(c.sha256, new Set()).get(c.sha256)).add(c.page);
    }
    SHEETS.set(cards, seen);
  }
  const pages = SHEETS.get(cards).get(sha);
  return pages ? pages.size > 1 : unknown;
}

/** Le titre d'une carte, UNE échelle (SOG-0954) : le titre écrit sur la page (`titleFrom` 'page', ou absent : tel que l'index le porte, un nom propre jamais
 *  traduit) ; un nom fait du nom de fichier publié (`titleFrom` 'file', mots d'une liste fermée, sans la piste) précédé de la sorte (« Approche ILS Z LOC ») ;
 *  sinon la sorte seule. La piste se montre TOUJOURS quand elle est connue (« · RWY 14R »), sauf à côté d'un titre qui la dit déjà ; sans titre ni piste,
 *  une carte de procédure dit « titre non lu » (jamais « Approche » seul : vingt lignes pareilles ne se distinguent pas). Puis la feuille (sheetPieces : « page n »
 *  seulement quand le document a plusieurs pages, `several`, puis « plan du terrain »). La sorte d'une carte à vue vient de la règle commune avec la Carte
 *  (visualWords, SOG-1043) : ce que dit sa page (`sight`) quand la file le porte. `t` traduit un texte [fr, en, de, es], `T` = TXP. */
export function titleOf(c, t, T, several = false) {
  const rwy = c.runway ? fill(t(T.runway), {
      r: c.runway
    }) : '',
    kind = t(visualWords(c.kind, c.sight) || T.kinds[c.kind] || T.kinds.OTHER),
    base = !c.name ? kind : c.titleFrom === 'file' ? `${kind} ${c.name}` : c.name,
    // une carte de procédure sans titre ni piste : rien ne la distingue de ses sœurs, la phrase le dit
    unread = !c.name && !rwy && ['IAC', 'SID', 'STAR'].includes(c.kind) ? t(T.titleUnread) : '',
    title = [base, c.name && saysRunway(c.name, c.runway) ? '' : rwy, unread].filter(Boolean).join(' · ');
  return [title, ...sheetPieces(c, several, t)].join(' · ');
}

/** La clé de la cause d'une carte non calée dans les tables de mots : « contradicted » dit des graduations de grille, le plan du terrain n'en a pas (ses contrôles sont la
 *  barre d'échelle et la seconde piste), il a ses mots (`contradicted-plan`). */
const causeOf = c => c.cause === 'contradicted' && isPlan(c) ? 'contradicted-plan' : c.cause === 'no-thresholds' && isInsetSheet(c) ?
  'no-thresholds-inset' : c.cause || 'unread';

/** Le mot court à droite d'une ligne : l'état de livraison du verdict (« à exporter », « dans l'export », « livré ») quand la carte en a
 *  un, sinon la méthode du calage, la cause d'une carte non calée, « rééditée », « pas un plan ». */
export function wordOf(c, t, T) {
  if (WITHDRAWALS.includes(c.withdrawal)) return t(T.withdrawWord[c.withdrawal]);
  if (shipped(c)) return t(T.delivery[c.delivery]);
  if (folded(c)) return ''; // le pli dit pourquoi : « n pages sans grille »
  if (c.status === 'nogrid') return t(T.badges.nogrid); // nommée comme une carte : une ligne « non calée », sa cause
  if (c.status === 'uncalibrated') return c.readFailed ? t(T.readFailedWord) : T.causesShort[causeOf(c)] ? t(T.causesShort[causeOf(c)]) :
    '';
  if (c.status === 'reissued') return t(T.wordReissued);
  if (c.status === 'not-a-map') return t(T.wordNotMap);
  return METHODS.includes(c.method) ? t(T.methods[c.method]) : '';
}

/** La date d'un jour « AAAA-MM-JJ » (ou d'un instant qui commence ainsi) en « JJ/MM » ; '' si elle ne se lit pas. */
export const dayMonth = d => {
  const m = /^\d{4}-(\d{2})-(\d{2})/.exec(String(d ?? ''));
  return m ? `${m[2]}/${m[1]}` : '';
};

/** Un nombre écrit dans la langue, à `digits` décimales. */
export const num = (v, lang, digits = 1) => Number(v).toLocaleString(lang, {
  maximumFractionDigits: digits,
  minimumFractionDigits: 0
});

/** Les raisons qu'AeroDB donne à un point écarté (`card.droppedWhy`) et la clé du texte de chacune, dans l'ordre où l'écran les dit. */
const POINT_REASONS = [
  ['scale-break', 'pointReasonScale'],
  ['contradicts', 'pointReasonOdd']
];

/** Ce que les points nommés ont donné à une carte que la grille n'a pas calée (`card.tried`, d'un fichier non fiable) : { n, need, close } ou null ; `n` est un entier de 0 à 500,
 *  `need` un entier de 1 à 20, `close` un booléen, et rien d'autre ; toute autre forme est ignorée sans un mot (la cause de la grille reste dite seule). */
const triedOf = c => {
  const x = c?.tried;
  return x && typeof x === 'object' && !Array.isArray(x) && Object.keys(x).sort().join() === 'close,n,need' && Number.isInteger(x.n) && x
    .n >= 0 && x.n <= 500 && Number.isInteger(x.need) &&
    x.need >= 1 && x.need <= 20 && typeof x.close === 'boolean' ? {
      n: x.n,
      need: x.need,
      close: x.close
    } : null;
};

/** La ligne de fait d'une carte : { tone: 'info' | 'warn' | 'err' | 'mute', text, sub: [lignes] }. `was` : le verdict livré que le plan dit retiré
 *  (la carte dont le retrait est demandé ne porte plus de verdict : il se lit dans le plan), ou null. */
export function factOf(c, t, T, lang, was = null, hand = true) {
  const sub = [],
    dated = dayMonth(c.dated) ? fill(t(T.dated), {
      d: dayMonth(c.dated)
    }) : '';
  let tone = 'info',
    text = '';
  if (WITHDRAWALS.includes(c.withdrawal)) {
    // le retrait d'un verdict livré : la carte n'en porte plus (elle revient à son calage) ; le verdict retiré se lit dans le plan, absent une fois écrit
    return {
      tone,
      text: t(T.withdrawFact[c.withdrawal]),
      sub: VERDICTS.includes(was) ? [fill(t(T.withdrawSub), {
        v: t(T.verdicts[was])
      })] : []
    };
  }
  if (shipped(c)) {
    // un verdict à exporter, dans l'export ou livré : l'état, puis ce que le verdict est ; la carte n'est plus « à vérifier » (son état la suit)
    const v = t(T.verdicts[c.verdict]);
    if (c.delivery === 'local-only') {
      // un verdict qui ne peut pas partir : une phrase par cause (le verdict en paramètre), et ce que le verdict livré de la page devient
      text = fill(t(T.localOnlyFact[LOCAL_ONLY.includes(c.localOnly) ? c.localOnly : 'not-exportable']), {
        v
      });
      tone = 'warn';
      if (c.deliveredBehind) sub.push(t(T.deliveredBehind));
      return {
        tone,
        text,
        sub
      };
    }
    text = c.delivery === 'delivered' ? fill(t(T.deliveryFact.delivered), {
      v
    }) : t(T.deliveryFact[c.delivery]);
    // livré : « Si vous la calez… » ne s'écrit que si « Caler à la main » est dessiné (`hand`) ; l'écran ne promet jamais un geste qu'il n'offre pas
    const [why, how] = c.verdict === 'not-a-map' ? [T.deliveredAsideWhy, T.deliveredAsideHand] : [T.deliveredWhy, T.deliveredHand];
    sub.push(c.delivery !== 'delivered' ? v : hand ? `${t(why)} ${t(how)}` : t(why));
    if (c.deliveredBehind && c.delivery !== 'delivered') sub.push(t(T.deliveredBehind));
    return {
      tone,
      text,
      sub
    };
  }
  if (NOT_APPLIED.includes(c.notApplied) && c.status === 'pending') {
    // le verdict livré n'est pas appliqué : UNE règle pour les quatre causes, le bloc est la phrase de la cause, seule, sans titre au-dessus
    return {
      tone: 'warn',
      text: t(T[WHY[c.notApplied]]),
      sub: []
    };
  }
  if (untitled(c)) { // avant la cause « pas lue » : cette page l'a été
    sub.push(t(T.notOverlaid));
    return {
      tone: 'mute',
      text: t(hand ? T.noTitle : T.noTitleBare),
      sub
    };
  }
  if (c.status === 'uncalibrated') {
    // deux états normaux, en gris : « no-auto » (un genre sans calage automatique : ADC, APDC, GMC ; les SID et les STAR en ont un depuis le 16 déc. 2026, leur échec dit sa cause en rouge) et une page sans aucune cause (pas
    // lue sur ce poste) ; une lecture qui a échoué sur une page qui devait se caler (graduations, cadre) reste une erreur, en rouge
    tone = (!c.cause || c.cause === 'no-auto') && !c.readFailed ? 'mute' : 'err';
    // `readFailed` : la relecture de cette page a échoué pendant cette visite (planches_reread.js) : l'état est l'échec, jamais « pas lue »
    const why = c.readFailed ? t(T.readFailedWhy) : t(T.causes[causeOf(c)] || T.causes.unreadable),
      tried = c.cause === 'no-points' || c.cause === 'no-auto' ? null : triedOf(
        c); // `no-points` : la base n'a aucun point du terrain, rien n'a été essayé
    // les points nommés essayés aussi : UNE phrase pour les deux essais (« trop peu » : leur nombre et celui qu'il en faut ; « trop rapprochés »)
    text = tried ? fill(t(tried.close ? T.triedClose : plural(lang, tried.n, T.triedFew)), {
      why,
      n: num(tried.n, lang, 0),
      need: num(tried.need, lang, 0)
    }) : fill(t(T.uncalibrated), {
      why
    });
    sub.push(t(T.notOverlaid));
  } else if (c.status === 'nogrid') text = t(hand && !namedChart(c) ? T.nogrid : T
    .nogridBare); // « si c'est un plan » ne se dit pas d'une page nommée
  else if (c.status === 'not-a-map') text = t(T.notMap);
  else if (c.status === 'refused') {
    tone = 'err';
    text = t(T.refused);
    sub.push(t(T.notOffered));
  } else if (c.status === 'reissued') {
    tone = 'warn';
    text = t(T.reissued);
    sub.push(t(T.reissuedWhy));
  } else if (c.method === 'manual') {
    const d = dayMonth(c.verdictAt);
    text = d ? fill(t(T.manual), {
      d
    }) : t(T.manualNoDate);
  } else if (c.method === 'publisher') {
    // SOG-1039 : le calage de l'éditeur est gardé ; tant que la carte n'est pas jugée, la ligne dit de combien le nôtre s'en écarte (`gapPt`, en points de la page) ou qu'il
    // place la carte ailleurs (`apart`, les cadres ne se recouvrent pas). AeroDB ne sert ni l'un ni l'autre sous son seuil, ni les deux.
    const open = c.status === 'pending';
    text = open && c.apart === true ? t(T.publisherApart) : open && Number.isFinite(c.gapPt) ? fill(t(T.publisherGap), {
      x: num(c.gapPt, lang)
    }) : t(T.publisher);
  } else {
    const points = c.method === 'points',
      runway = c.method === 'runway',
      measured = c.controlled === true && Number.isFinite(c.residualPt),
      [gap, open] = runway ? [T.runwayGap, T.runwayOpen] : points ? [T.pointsGap, T.pointsOpen] : [T.gridGap, T.gridOpen];
    text = fill(t(measured ? gap : open), {
      x: measured ? num(c.residualPt, lang) : '',
      n: c.points ?? 3
    });
    if (!measured) {
      tone = 'warn';
      sub.push(t(points || runway ? T.pointsOpenWhy : T.gridOpenWhy));
    }
  }
  if (dated && (c.status === 'pending' || c.status === 'verified') && tone === 'info' && c.method !== 'manual') sub.push(dated);
  if (c.deliveredBehind) sub.push(t(T.deliveredBehind));
  // un verdict livré non appliqué sur une carte qui a déjà sa ligne de fait (non calée, sans grille...) : la cause s'ajoute
  if (NOT_APPLIED.includes(c.notApplied) && c.status !== 'pending') sub.push(t(T[WHY[c.notApplied]]));
  // calage par points nommés : l'écart restant au sol, le plus grand écart (en points de page) fois les mètres par point ; arrondi à 10 m sous 1 km, à 100 m au-delà
  const gap = c.method === 'points' && Number.isFinite(c.facts?.miss) && Number.isFinite(c.facts?.metres) ? c.facts.miss * c.facts.metres :
    null;
  if (gap !== null) sub.push(fill(t(T.remaining), {
    n: num(gap < 1000 ? Math.round(gap / 10) * 10 : Math.round(gap / 100) * 100, lang, 0)
  }));
  // les symboles que le calage par les points nommés a écartés (AeroDB `card.dropped`, SOG-0963, 1 à 8 noms) et la raison de chacun (`card.droppedWhy`, { nom : raison }), pour
  // TOUT statut : une carte non calée les dit aussi (« trop peu de points restent »), et la carte calée les porte à cet endroit, jamais lus ailleurs (`facts.dropped` en est la copie) ;
  // un nom est lu comme un texte de fichier : seul un code de 2 à 8 lettres ou chiffres est dit (jamais un mot libre), au plus huit
  const dropped = Array.isArray(c.dropped) ? [...new Set(c.dropped.filter(n => typeof n === 'string' && /^[A-Z0-9]{2,8}$/.test(n)))].slice(
    0, 8) : [];
  if (dropped.length) {
    const why = c.droppedWhy && typeof c.droppedWhy === 'object' ? c.droppedWhy : {};
    const reasonOf = n => Object.hasOwn(why, n) ? why[n] : null;
    // les noms groupés par raison, la rupture d'échelle d'abord ; une raison que l'écran ne connaît pas dit les noms sans parenthèse, jamais un code
    const groups = POINT_REASONS.map(([key, word]) => [dropped.filter(n => reasonOf(n) === key), t(T[word])]).filter(([names]) => names
        .length)
      .map(([names, word]) => `${names.join(', ')} (${word})`);
    const bare = dropped.filter(n => !POINT_REASONS.some(([key]) => reasonOf(n) === key));
    if (bare.length) groups.push(bare.join(', '));
    sub.push(fill(t(dropped.length === 1 ? T.pointsLeftOne : T.pointsLeftMany), {
      l: groups.join(t(T.pointsLeftSep))
    }));
  }
  return {
    tone,
    text,
    sub
  };
}

/** La pastille d'état à côté du titre : { kind (le mot), tone: 'warn' | 'ok' | 'err' | 'accent' | 'mute' }. */
export function badgeOf(c, adjusting = false) {
  if (adjusting) return {
    kind: 'adjusting',
    tone: 'accent'
  };
  return {
    kind: c.status,
    tone: c.status === 'pending' ? 'warn' : c.status === 'verified' ? 'ok' : c.status === 'refused' ? 'err' : c.status === 'reissued' ?
      'accent' : 'mute'
  };
}

/** Un verdict du pilote pas encore livré : enregistré dans l'export (`exported`) ou jamais sorti du poste (`todo`, SOG-0938) ; au-dessus d'un verdict livré
 *  (`deliveredBehind`), le lanceur refuse : pas de geste. */
export const unshipped = c => c.source === 'local' && (c.delivery === 'exported' || c.delivery === 'todo') && !c.deliveredBehind;
/** Le verdict de cette carte peut-il être retiré : livré avec la suite, ou pas encore livré ? */
export const withdrawable = c => VERDICTS.includes(c.verdict);
/** Un verdict jamais sorti du poste, sans rien dessous : l'ôter n'écrit rien pour l'export. */
export const neverLeft = c => c.source === 'local' && (c.delivery === 'todo' || c.delivery === 'local-only') && !c.deliveredBehind;

/** Le verdict en vigueur d'une carte, dans le nom de son geste : celui du poste ou celui de la livraison (`verdict` du contrat), ou celui que dit
 *  son état (« faux » = refusée, « pas un plan » = page écartée) ; '' si elle n'en a pas. « Caler à la main » n'en est jamais un : il reste. */
const inForce = c => c.status === 'not-a-map' || c.verdict === 'not-a-map' ? 'notAMap' : c.status === 'refused' || c.verdict === 'bad' ?
  'bad' :
  c.verdict === 'good' ? 'good' : '';

/** Les gestes d'une carte. « Calage bon » et « Calage faux » jugent le calage de la PAGE (éditeur, grille, points nommés), le seul que le lanceur juge : une page sans
 *  calage, sans grille ou écartée ne les propose pas ; une carte calée À LA MAIN non plus (le calage à la main est déjà le verdict du pilote ; « bon » ou « faux »
 *  porteraient sur le calage automatique, que la page n'a peut-être pas : refus « no-calage », ou calage à la main remplacé sans le dire). Le bouton du verdict en
 *  vigueur n'est pas dessiné (qu'il vienne du poste ou de la livraison) ; « Caler à la main » et « Passer » restent toujours. */
export const gesturesOf = c => (c.status === 'uncalibrated' || c.status === 'nogrid' || c.status === 'not-a-map' ? ['byHand', 'notAMap',
  'pass'
] : c.method === 'manual' ? ['byHand', 'pass'] : ['good', 'bad', 'byHand', 'pass']).filter(g => g !== inForce(c));

/** « Caler à la main » est le geste principal quand la carte n'a AUCUN calage et que rien d'automatique n'est à attendre : toute cause, sauf une page « pas lue »
 *  (aucune cause, ou `unread`) dont le geste suivant est la lecture. */
export const byHandFirst = c => c.status === 'nogrid' || c.status === 'uncalibrated' && !!c.cause && c.cause !== 'unread';

/** L'échelle de départ d'un calage à la main quand la page n'imprime pas la sienne (le n de 1:n), par genre de carte. Une VAC montre le circuit d'un terrain (une
 *  dizaine de kilomètres sur la page) : 1/50 000 ; une carte d'hélistation montre ses abords : 1/25 000 ; la page « ATT » (la FATO, les bâtiments, les routes) : 1/7 500 ;
 *  une carte de sol (ADC, GMC) montre la plate-forme : 1/10 000 ; le parking (APDC) : 1/5 000 ; SID, STAR et approches couvrent des dizaines de milles : 1/250 000. */
export const TYPE_SCALE = Object.freeze({
  VAC: 50000,
  VACH: 25000,
  ADC: 10000,
  GMC: 10000,
  APDC: 5000,
  SID: 250000,
  STAR: 250000,
  IAC: 250000
});
/** La page d'atterrissage d'une carte à vue (« ATT 01 ») : bien plus près qu'une approche. */
const ATT_SCALE = 7500;

/** L'échelle de départ d'une carte : celle que la page imprime (`printedScale`, lue par AeroDB quand elle n'en imprime qu'une), sinon celle de son genre. */
export function startScale(c) {
  const p = c.printedScale;
  if (Number.isInteger(p) && p >= 500 && p <= 2000000) return p;
  if ((c.kind === 'VAC' || c.kind === 'VACH') && /\bATT\b/i.test(c.name || '')) return ATT_SCALE;
  return TYPE_SCALE[tableKind(c)] ?? 250000;
}

/** Les quatre coins de départ d'une page sans calage : la planche au centre du terrain, le nord en haut, à l'échelle 1/250 000, dans
 *  l'ordre du cadre (x0, y0), (x1, y0), (x1, y1), (x0, y1). `box` [x0, y0, x1, y1] en points ; `at` { lat, lon } ; `scale` : le n de 1:n (startScale). */
export function startCorners(box, at, scale = 250000) {
  const perPt = scale * .0254 / 72, // mètres au sol pour un point du papier
    w = (box[2] - box[0]) * perPt / 2,
    h = (box[3] - box[1]) * perPt / 2,
    dLat = h / 111320,
    dLon = w / (111320 * Math.cos(at.lat * Math.PI / 180));
  return [
    [at.lon - dLon, at.lat - dLat],
    [at.lon + dLon, at.lat - dLat],
    [at.lon + dLon, at.lat + dLat],
    [at.lon - dLon, at.lat + dLat]
  ];
}

/** Les segments de piste à dessiner à partir des seuils de la base (aerodb.runways : un par sens) : les seuils opposés (09 et 27, 05L
 *  et 23R) sont joints. */
export function runwayLines(list) {
  const out = [],
    done = new Set(),
    by = new Map((list || []).filter(r => Number.isFinite(r?.lat) && Number.isFinite(r?.lon)).map(r => [r.id, r]));
  for (const [id, r] of by) {
    const m = /^(\d{2})([LRC]?)$/.exec(id);
    if (!m || done.has(id)) continue;
    const n = (Number(m[1]) + 17) % 36 + 1,
      back = String(n).padStart(2, '0') + ({
        L: 'R',
        R: 'L',
        C: 'C',
        '': ''
      })[m[2]],
      q = by.get(back);
    if (!q) continue;
    done.add(id).add(back);
    out.push([
      [r.lon, r.lat],
      [q.lon, q.lat]
    ]);
  }
  return out;
}
/** Les seuils des pistes que `runwayLines` dessine (les DEUX seuils de chaque piste, { id, lat, lon }) : ce que l'écran donne au peintre des flèches de main, qui ne
 *  dessine rien à côté d'une piste que l'écran ne dessine pas (l'utilisateur, 14 déc. 2026 : jamais de flèche quand la piste n'est pas dessinée). */
export function drawnThresholds(list) {
  const by = new Map((list || []).filter(r => Number.isFinite(r?.lat) && Number.isFinite(r?.lon) && typeof r?.id === 'string').map(r => [r
      .id, r
    ])),
    out = [];
  for (const [id, r] of by) {
    const m = /^(\d{2})([LRC]?)$/.exec(id);
    if (!m) continue;
    const n = (Number(m[1]) + 17) % 36 + 1,
      back = String(n).padStart(2, '0') + ({
        L: 'R',
        R: 'L',
        C: 'C',
        '': ''
      })[m[2]];
    if (by.has(back)) out.push({
      id,
      lat: r.lat,
      lon: r.lon
    });
  }
  return out;
}

/** Le milieu des pistes que `runwayLines` dessine ({ lat, lon }), ou null : on ne pose rien sur une piste qui ne se verrait pas. */
export function runwayCentre(list) {
  const ends = runwayLines(list).flat();
  return ends.length ? {
    lon: ends.reduce((s, p) => s + p[0], 0) / ends.length,
    lat: ends.reduce((s, p) => s + p[1], 0) / ends.length
  } : null;
}
