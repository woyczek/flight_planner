// V3 fuel — SOG-0402 : le message de plan de vol OACI (Doc 4444, appendice 2) prêt à coller dans la validation d'Eurocontrol, en
// calcul pur (ni page, ni stockage, ni réseau : le pilote colle lui-même). Le texte sert à contrôler la ROUTE : identifiant neutre
// par défaut, équipement supposé (le jeu le plus court qui passe : standard, DME, GNSS, PBN, RVSM, 8,33 ; transpondeur mode S ;
// PBN/ en case 18), sans liaison de données ni adresse inventée ; jamais de SID ni de STAR inventée.
//
// API :
//   NEUTRAL_ID, EQUIPMENT, PBN : les valeurs supposées (constantes nommées).
//   coordWord(lat, lon) : « 54N050W » en degrés entiers, sinon « 5430N05000W ».
//   speedLevel(kt, ft) : « N0450F350 ».
//   item15(text, { dep, arr, speedKt, levelFt, engine }) → { route, oceanic, sid, star, bad, joined } : la case 15 depuis le texte de la
//     route du vol (départ et arrivée retirés, « DCT » entre deux points hors voie, coordonnées OACI, groupe vitesse-niveau en tête et
//     à chaque changement de niveau — jamais deux fois le même —, jamais de tiret : SOG-0422) ; oceanic : la route passe par une route
//     NAT, une voie nord-américaine ou des coordonnées de l'Atlantique Nord (non contrôlées par Eurocontrol) ; sid / star : un nom de
//     procédure écrit contre le départ / l'arrivée ; bad : les éléments écrits hors de la forme OACI (le message les refuse) ;
//     joined : les noms de voies jointes dont le premier indicatif est écrit (dit au pilote) ; rounded : [[écrit, arrondi]] les niveaux
//     ramenés à la dizaine inférieure (SOG-0431 : « F205 » refusé, SYN101 ; dit au pilote, la copie n'est pas bloquée).
//   eobtOf(plannedAt, now) → { at: Date, now: bool } : l'heure du vol, sinon l'heure présente arrondie aux cinq minutes suivantes.
//   message(o) → { text, errors: [codes], notes: { oceanic, sid, star, now, wake, bad, joined, hf, regNeutral, rounded } } : le message
//     « (FPL-…) », une case par ligne ; l'immatriculation en case 18 (REG/, exigée par Eurocontrol), neutre (NEUTRAL_ID) quand la fiche
//     n'en donne pas (regNeutral) ; hf : route océanique sans HF dans l'équipement. SOG-0483 : o.places { dep, arr, altn } = { name,
//     lat, lon } — un départ, une arrivée ou un dégagement sans indicateur OACI de quatre lettres (le code de liste d'une hélistation
//     « LF418 », un code à chiffre « EG74 ») s'écrit ZZZZ en case 13 / 16 et DEP/, DEST/, ALTN/ en case 18 (placeWord), une seule règle
//     pour les trois ; sans position ni nom, le code est refusé (dep, arr, altn).
//   SOG-0733 : o.typeOfficial === false (l'appelant : le type n'est pas un désignateur de la liste OACI, Doc 8643) — le type s'écrit
//     ZZZZ en case 9 et TYP/<type> en case 18 (après REG/, avant ALTN/) ; notes.typ : ce type ; sans la valeur, le type tel quel.
//   typeFor(code, cat) → { type, official } : le type de la case 9 d'après le catalogue des types d'aerodb (SOG-0733, voir la fonction).
//   TX.typ : la note de la copie pour un type écrit en TYP/ (français seul, dette SOG-0680) ; TX.err : les règles de forme qui échouent,
//     par code (sorties de module.js, plafond I65).
//   SOG-0752 : message(o).fields — les cases dont le texte est fait (une seule fabrique : le texte copié et le lien de dépôt sur IVAO,
//     fpl_ivao.js) : { id, neutralId, rules, kind, type, wake, equipment, transponder, dep, at, route, arr, eetMin, altn, speedKt, levelFl,
//     item18: [« PBN/… », « REG/… »…], regNeutral }.
//   planTasKt(C) → kt : la vitesse vraie du plan de vol (celle de la case 15 : la croisière du devis, sinon de la fiche), entière ; SOG-0928 : le
//     plan de navigation de la Carte (nav_plan.js) la lit ici, il n'y a pas de seconde lecture de la case 15.
//   STS/ (fpl_sts.js) : o.sts, un code de la liste fermée du Doc 4444 (HOSP, SAR, MEDEVAC…), s'écrit STS/ EN TÊTE de la case 18, avant
//     PBN/ ; un code hors liste n'est pas écrit ; ofFlight le lit dans flight.fpl.sts (stsOf).
//   placeWord({ name, lat, lon }) : « 4542N00448E HELISTATION TEST » — la position en degrés et minutes, puis le nom réduit à l'alphabet
//     du message (quarante signes) ; '' sans rien.

import {
  stripMarks
} from '../../frame/lib/text.js'; // SOG-0468 (2) : sans marques de combinaison, le cadre
import {
  isCode,
  isIcaoAlpha
} from '../../frame/lib/ad_field.js'; // SOG-0468 (2) : les règles nommées du code de terrain
import {
  tokenize
} from '../../frame/lib/route_text.js';
import {
  flightRules
} from '../../frame/lib/route_model.js'; // SOG-1006 : la lettre de la case 8, une seule règle (I, V, Y, Z)
import {
  stsOf
} from './fpl_sts.js'; // le motif de traitement spécial du vol (STS/), un seul lecteur

/** SOG-0733 : la note sous la copie, quand le type est écrit en TYP/ (les mots du relais, en attente de l'ergonome ; français seul). */
export const TX = {
  typ: ['Type {t} absent de la liste OACI : écrit ZZZZ, et TYP/{t} en case 18.'],
  // SOG-0402 / SOG-0422 : les règles de forme qui échouent, par code (« Le message ne peut pas être copié : … »)
  err: {
    id: ['identifiant (une lettre puis 6 lettres ou chiffres au plus)', 'identification (a letter then 6 letters or digits at most)',
      'Kennung (ein Buchstabe, dann höchstens 6 Buchstaben oder Ziffern)',
      'identificación (una letra y luego 6 letras o cifras como máximo)'
    ],
    type: ['type OACI de l’aéronef', 'ICAO aircraft type', 'ICAO-Luftfahrzeugmuster', 'tipo OACI de la aeronave'],
    dep: ['départ (quatre lettres)', 'departure (four letters)', 'Abflug (vier Buchstaben)', 'salida (cuatro letras)'],
    arr: ['arrivée (quatre lettres)', 'arrival (four letters)', 'Ankunft (vier Buchstaben)', 'llegada (cuatro letras)'],
    altn: ['dégagement (quatre lettres)', 'alternate (four letters)', 'Ausweichflugplatz (vier Buchstaben)',
      'alternativo (cuatro letras)'
    ],
    speed: ['vitesse de croisière', 'cruise speed', 'Reisegeschwindigkeit', 'velocidad de crucero'],
    level: ['niveau de croisière (FL010 à FL660)', 'cruise level (FL010 to FL660)', 'Reiseflugfläche (FL010 bis FL660)',
      'nivel de crucero (FL010 a FL660)'
    ],
    route: ['route vide', 'empty route', 'leere Route', 'ruta vacía'],
    reg: ['immatriculation de la fiche hors de la forme OACI (2 à 7 lettres et chiffres)',
      'registration of the sheet not in ICAO form (2 to 7 letters and digits)',
      'Kennzeichen des Blatts nicht in ICAO-Form (2 bis 7 Buchstaben und Ziffern)',
      'matrícula de la ficha fuera de la forma OACI (2 a 7 letras y cifras)'
    ],
    routeword: ['route : élément hors de la forme OACI « {t} »', 'route: element not in ICAO form “{t}”',
      'Route: Element nicht in ICAO-Form „{t}“', 'ruta: elemento fuera de la forma OACI «{t}»'
    ],
    eet: ['durée estimée', 'estimated time', 'geschätzte Dauer', 'duración estimada'],
    // SOG-1006 : un trou du gabarit de l'aide à la saisie (« ‹point› », route_rows.js) resté dans la route
    blank: ['route\u202f: un trou du gabarit reste à remplir', 'route: a blank of the template is still to fill',
      'Route: eine Lücke der Vorlage ist noch zu füllen', 'ruta: queda un hueco de la plantilla por rellenar'
    ],
    alphabet: ['caractère hors de l’alphabet du message', 'character outside the message alphabet',
      'Zeichen außerhalb des Nachrichtenalphabets',
      'carácter fuera del alfabeto del mensaje'
    ]
  }
};

/** SOG-0733 (EFPM228, ARCTYP ; le relais, choix (C), « sources officielles d'abord ») : le type de la case 9 et son appartenance à la liste
 *  OACI (Doc 8643), d'après le catalogue des types cat ({ record, canonical } d'aerodb) → { type, official }. Un désignateur est officiel
 *  s'il APPARTIENT à la liste : la fiche porte doc8643, que le générateur (AircraftDB/update_aircraft_db.py, mark_doc8643) écrit d'après
 *  la liste en cache ; une fiche sans ce drapeau (base pas encore régénérée) est officielle sauf « hors OACI » (icao false, ou sa source
 *  le dit) ; un type absent de la base ne l'est pas. type : le désignateur auquel un alias de la base renvoie pour un type officiel, le
 *  code tel quel sinon (TYP/). Sans catalogue, ou avec une base vide (pas lue, ou aucune sur le poste : elle ne dit rien d'un type) :
 *  official undefined, le type tel quel — comme avant, jamais ZZZZ pour tous les types. */
export function typeFor(code, cat) {
  const raw = String(code ?? '').toUpperCase().trim();
  if (!raw || typeof cat?.record !== 'function' || !(cat.size?.() > 0)) return {
    type: raw,
    official: undefined
  };
  const rec = cat.record(raw),
    official = !rec ? false : typeof rec.doc8643 === 'boolean' ? rec.doc8643 : rec.icao !== false && !/hors OACI/i.test(String(rec
      .source || ''));
  return {
    type: official ? String(cat.canonical?.(raw) || raw).toUpperCase() : raw,
    official
  };
}

/** L'identifiant par défaut : neutre, jamais l'immatriculation (rien de personnel ne part sans le geste du pilote). */
export const NEUTRAL_ID = 'CHECK01';
/** L'équipement supposé (case 10) : S (VHF, VOR, ILS), D (DME), G (GNSS), R (PBN), W (RVSM), Y (8,33 kHz) ; transpondeur mode S. */
export const EQUIPMENT = 'SDGRWY/S';
/** La mention PBN de la case 18 qui accompagne R : RNAV 5 et RNAV 1 par GNSS. */
export const PBN = 'B2D2';

const pad = (n, w) => String(Math.max(0, Math.round(n))).padStart(w, '0');
/** SOG-1006 : les règles de vol de la case 8 (Doc 4444) : I, V, Y (débute en IFR, puis change), Z (débute en VFR, puis change). */
export const RULES = ['I', 'V', 'Y', 'Z'];
/** SOG-1006 : un trou du gabarit de l'aide à la saisie, son « / » d'attache compris (la forme de route_rows.js withoutHoles). */
const BLANK = /‹[^‹›]*›/,
  BLANKS = /\/?‹[^‹›]*›/g;
/** SOG-1006 : la lettre de la case 8 d'une route dont la lecture ne l'a pas écrite (un vol d'avant) : les « VFR » / « IFR » du texte et le
 *  « VFR » d'un groupe, chacun après le point qui le précède, lus par flightRules (la PREMIÈRE règle donne Y ou Z) ; '' sans aucun. */
export function rulesOf(r) {
  const list = [];
  let at = null;
  // SOG-1005: a blank of a skeleton is a point still to name, so that « IFR » after it is a change (Z), not the start (I)
  for (const t of tokenize(String(r?.text || '').replace(new RegExp(BLANK, 'g'), 'BLANK'))) {
    if (t.kind === 'coord' || t.kind === 'name' && !t.airway) at = t.id;
    if (t.form === 'rule') list.push({
      rule: t.id,
      after: at
    });
    else if (t.vfr) list.push({
      rule: 'VFR',
      after: at
    });
  }
  return flightRules(list, {
    dep: r?.dep,
    arr: r?.arr
  })?.letter || '';
}
/** Une voie nord-américaine composée (« N10A-N20B ») ou une route NAT (« NATV ») : hors du contrôle d'Eurocontrol. */
const OCEANIC = /^(?:NAT[A-Z]{1,2}|[A-Z]{1,2}\d{1,4}[A-Z]?(?:-[A-Z]{1,2}\d{1,4}[A-Z]?)+)$/;
/** SOG-0422 : un tronçon que la source nomme de plusieurs voies jointes par un tiret (le fichier AIXM publie un seul nom, « L457-M325 »,
 *  quand deux voies ont exactement les mêmes segments : AeroDB, parseAixm). Le tiret ouvre une nouvelle case du message : jamais écrit ;
 *  chaque indicatif désigne le même tracé, le premier est écrit et le choix dit. */
const JOINED = /^[A-Z]{1,2}\d{1,4}[A-Z]?(?:-[A-Z]{1,2}\d{1,4}[A-Z]?)+$/;
/** Un nom de procédure (SID, STAR) : finit par un chiffre et une lettre (« OPAL2E »). */
const PROC = /\d[A-Z]$/;
/** SOG-0422 : un nom de procédure sans lettre de route (indicateur de base, chiffre de validité : « ROBUC3 », annexe 11, appendice 3),
 *  reconnu seulement contre le départ ou l'arrivée, là où un point de ce nom n'aurait pas de sens. */
const PROC_BARE = /^[A-Z]{3,5}[1-9]$/;
/** SOG-0422 : un élément de la case 15 en forme OACI : « DCT », un point, une voie, une procédure ou des coordonnées (2 à 11 lettres
 *  et chiffres), avec au plus un groupe vitesse-niveau (« /N0450F350 »). */
// SOG-1006 (Sécurisation, 31 déc. 2026) : les formes de l'ENR 1.10 qu'un groupe écrit peut porter — vitesse N/K quatre chiffres ou Mach M trois ;
// niveau F/A trois chiffres, S/M quatre, ou VFR (« M082F350 », « N0110VFR ») : une forme officielle ne bloque jamais la copie
const ITEM15_WORD = /^[A-Z0-9]{2,11}(?:\/(?:[NK]\d{4}|M\d{3})(?:[FA]\d{3}|[SM]\d{4}|VFR))?$/;
/** L'alphabet du message (majuscules, chiffres, espace, « / - ( ) », retour à la ligne). */
export const ALPHABET = /^[A-Z0-9 /()\-\n]*$/; // SOG-0752 : aussi par champ libre (fpl_ivao.js)
/** SOG-0422 : la marque d'immatriculation de la case 18 (REG/) : lettres et chiffres seulement (« F-ABCD » s'écrit « FABCD »). */
export const regWord = v => String(v ?? '').toUpperCase().replace(/[^A-Z0-9]/g, '');

/** « 54N050W » quand les deux sont en degrés entiers, sinon degrés et minutes « 5430N05000W ». */
/** SOG-0483 : un lieu en clair pour DEP/, DEST/, ALTN/ (voir l'en-tête) : la position TOUJOURS en degrés et minutes (onze signes,
 *  la forme de la case 18), le nom de la base sans accents ni signes hors de l'alphabet du message. Entrée non fiable : bornée. */
export function placeWord(p) {
  const lat = +p?.lat,
    lon = +p?.lon,
    dm = v => {
      const a = Math.abs(v),
        d = Math.floor(a + 1e-9),
        m = Math.round((a - d) * 60);
      return m === 60 ? [d + 1, 0] : [d, m];
    },
    pos = Number.isFinite(lat) && Number.isFinite(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? (([ld, lm], [od, om]) =>
      `${pad(ld, 2)}${pad(lm, 2)}${lat < 0 ? 'S' : 'N'}${pad(od, 3)}${pad(om, 2)}${lon < 0 ? 'W' : 'E'}`)(dm(lat), dm(lon)) : '',
    name = stripMarks(p?.name).toUpperCase().replace(/[^A-Z0-9 ]+/g, ' ').replace( // SOG-0468 (2) : les espaces gardées, sur stripMarks
      /\s+/g, ' ').trim().slice(0, 40).trim();
  return [pos, name].filter(Boolean).join(' ');
}

export function coordWord(lat, lon) {
  const la = Math.abs(lat),
    lo = Math.abs(lon),
    ns = lat < 0 ? 'S' : 'N',
    ew = lon < 0 ? 'W' : 'E',
    dm = v => {
      const d = Math.floor(v + 1e-9),
        m = Math.round((v - d) * 60);
      return m === 60 ? [d + 1, 0] : [d, m];
    },
    [ld, lm] = dm(la),
    [od, om] = dm(lo);
  return lm === 0 && om === 0 ? `${pad(ld, 2)}${ns}${pad(od, 3)}${ew}` : `${pad(ld, 2)}${pad(lm, 2)}${ns}${pad(od, 3)}${pad(om, 2)}${ew}`;
}

/** Le groupe vitesse-niveau : « N » et la vitesse vraie en nœuds sur quatre chiffres, « F » et le niveau en centaines de pieds. */
export const speedLevel = (kt, ft) => `N${pad(kt, 4)}F${pad(ft / 100, 3)}`;
/** La vitesse vraie du plan de vol (voir l'en-tête) : C, le calcul de Carburant ({ q, sheet }). */
export const planTasKt = C => Math.round(+C?.q?.cruise?.tas || +C?.sheet?.cruise?.tasKt || 0);
/** SOG-0431 : un niveau de croisière de la case 15 va de dix en dix (Eurocontrol refuse « F205 », SYN101) : ramené à la dizaine
 *  inférieure (pieds en entrée et en sortie ; le niveau d'abord arrondi à la centaine de pieds, comme le groupe l'écrit). */
export const levelTens = ft => Math.floor(Math.round(+ft / 100) / 10) * 1000;

/** La case 15 depuis le texte de la route du vol (voir l'en-tête). */
export function item15(text, {
  dep = '',
  arr = '',
  speedKt = 0,
  levelFt = 0,
  engine = false // le texte est celui du moteur de route, mot pour mot (route.from 'engine')
} = {}) {
  let oceanic = false;
  const D = String(dep || '').toUpperCase(),
    A = String(arr || '').toUpperCase(),
    joined = [],
    // SOG-0422 : un tronçon nommé de voies jointes : son premier indicatif (le même tracé), le nom entier dit ; il reste une voie
    // nord-américaine, dite non contrôlée
    // SOG-1006 : un groupe vitesse-niveau écrit seul n'est plus jeté — en tête, il devient le groupe de tête ; après un point, il s'y attache (groups)
    raw = tokenize(text),
    groups = new Map(),
    // l'ergonome, 31 déc. 2026 : « VALPE IFR N0140F080 » — le groupe va au POINT qui précède, par-dessus le changement de règle (ENR 1.10 : « VALPE/N0140F080 IFR »)
    ruleWord = x => x.kind === 'word' && x.form === 'rule',
    toks = raw.filter((t, i) => t.kind !== 'group' || (groups.set(t, raw.slice(0, i).filter(x => x.kind !== 'group' && !ruleWord(x)).at(-
        1) || null),
      false)).map(t => {
      if (!JOINED.test(t.id || '')) return t;
      oceanic = true;
      joined.push(t.id);
      return {
        kind: 'name',
        id: t.id.split('-')[0],
        alt_ft: 0,
        airway: true
      };
    });
  if (toks.length && toks[0].kind === 'name' && toks[0].id === D) toks.shift();
  if (toks.length && toks.at(-1).kind === 'name' && toks.at(-1).id === A) toks.pop();
  // SOG-0422 : une SID ou une STAR sans lettre de route (« ROBUC3 »), contre le départ ou l'arrivée : une procédure, pas un point
  // (la STAR suit son point d'entrée sans « DCT » : DCT est un élément de route, que doit suivre un point, jamais une autre route)
  const procAt = t => !!t && t.kind === 'name' && ((t.airway && PROC.test(t.id)) || PROC_BARE.test(t.id)),
    first = toks[0],
    last = toks.at(-1),
    sid = procAt(first),
    star = toks.length > 1 && procAt(last);
  // un mot de route (voie, procédure, route NAT) ou un point
  // SOG-1004 : un point par relèvement et distance (« TOU180040 ») est un point de la route, jamais un mot de route
  const isWay = (t, i) => t.kind === 'word' && t.form !== 'brgdist' || (t.kind === 'name' && (t.airway || OCEANIC.test(t.id))) || (i ===
      0 && sid) ||
    (i === toks.length - 1 && star);
  const fixTok = t => t.kind === 'coord' || t.form === 'brgdist',
    out = [];
  // SOG-0431 : chaque niveau écrit va de dix en dix ; celui qui ne l'est pas est ramené à la dizaine inférieure, et dit
  const rounded = [],
    lvl = ft => {
      const t = levelTens(ft);
      if (Math.round(+ft / 100) * 100 !== t) {
        const pair = [`F${pad(ft / 100, 3)}`, `F${pad(t / 100, 3)}`];
        if (!rounded.some(x => x[0] === pair[0])) rounded.push(pair);
      }
      return t;
    },
    // SOG-1006 (l'utilisateur : « ivao, et vatsim, on n'oublie pas » ; l'ergonome, 31 déc. 2026) : le groupe ÉCRIT par le pilote garde SA vitesse et son niveau
    // (« TOU/N0150F080 », « N0110VFR », une altitude « A045 ») ; sans vitesse écrite, celle du devis
    written = t => {
      const sp = /^(?:[NK]\d{4}|M\d{3})$/.test(t.speed || '') ? t.speed : '';
      if (!sp || !(t.alt_ft > 0 || t.vfr)) return null;
      // SOG-1004 : un niveau métrique (S, M) tel qu'écrit
      return sp + (t.vfr ? 'VFR' : /^[SM]\d{4}$/.test(t.lvw || '') ? t.lvw : t.alt_a ? `A${pad(Math.round(t.alt_ft / 100), 3)}` : `F${pad(lvl(t.alt_ft) / 100, 3)}`);
    };
  const levelOf = w => String(w).replace(/^(?:[NK]\d{4}|M\d{3})/, ''); // le niveau d'un groupe, sans sa vitesse
  let head = speedLevel(speedKt, lvl(levelFt)),
    // SOG-0422 : le groupe vitesse-niveau en vigueur ; un point qui porte le même n'en écrit pas un second
    group = head;
  // les groupes écrits seuls : avant tout point (ou contre le départ), le groupe de tête ; après un point, le sien (une voie ou une procédure n'en porte pas)
  const after = new Map(),
    loose = []; // un groupe seul sans point devant lui (après une voie, une procédure, l'arrivée) : écrit, et refusé (bad) — jamais jeté en silence
  for (const [g, at] of groups) {
    const w = written(g);
    if (!w) continue;
    if (!at || at.kind === 'name' && at.id === D && !toks.includes(at)) head = group = w;
    else if (toks.includes(at) && !isWay(at, toks.indexOf(at))) after.set(at, w);
    else loose.push(w);
  }
  toks.forEach((t, i) => {
    const prev = toks[i - 1];
    // SOG-1004 (AIP France ENR 1.10) : pas de « DCT » entre deux points en coordonnées ou par relèvement et distance
    if (prev && !isWay(prev, i - 1) && !isWay(t, i) && !(fixTok(prev) && fixTok(t))) out.push('DCT');
    // une coordonnée de l'Atlantique Nord (route libre créée, point « 54/50 ») : hors du contrôle d'Eurocontrol, comme une route NAT
    if (t.kind === 'coord' && t.lat >= 40 && t.lat <= 75 && t.lon >= -70 && t.lon <= -10) oceanic = true;
    if (isWay(t, i)) {
      if (OCEANIC.test(t.id)) oceanic = true;
      out.push(t.id);
      return;
    }
    const word = t.kind === 'coord' ? coordWord(t.lat, t.lon) : t.id,
      // un groupe du MOTEUR qui ne change que la vitesse, au niveau en vigueur, n'est pas récrit (F293 : le niveau du moteur jamais écrit deux fois) ;
      // celui du pilote reste écrit (l'ergonome, 31 déc. 2026 : « BELUN N0110VFR », la vitesse change en restant à vue)
      own = [written(t), after.get(t)].find(w => w && (!engine || levelOf(w) !== levelOf(group))),
      g = own || (t.alt_ft > 0 ? speedLevel(speedKt, lvl(t.alt_ft)) : group);
    // le groupe de ce point (écrit sur lui, ou seul juste après lui) ; SOG-1004 : une suite illisible reste écrite, et la forme la refuse (bad)
    out.push(g !== group ? `${word}/${g}` : t.rest ? `${word}/${t.rest}` : word);
    group = g;
  });
  // SOG-0529 (2) (l'IFPS : « EFPM214: MISSING ROUTE DATA ») : une route qui n'est que le départ et l'arrivée est un direct — la case 15
  // n'est JAMAIS vide, elle porte « DCT »
  const direct = !out.length;
  if (direct) out.push('DCT');
  return {
    route: [head, ...out].join(' '),
    direct,
    oceanic,
    sid,
    star,
    // SOG-0422 : la garde générale : un élément hors de la forme OACI (un tiret, une ponctuation, un mot trop long) n'est jamais copié
    bad: [...out.filter(w => !ITEM15_WORD.test(w)), ...loose],
    joined,
    rounded: rounded.slice(0, 6)
  };
}

/** L'heure de départ du message : celle du vol (`plannedAt`, ISO), sinon l'heure présente arrondie aux cinq minutes suivantes. */
export function eobtOf(plannedAt, now = Date.now()) {
  const t = Date.parse(plannedAt || '');
  if (Number.isFinite(t)) return {
    at: new Date(t),
    now: false
  };
  const step = 5 * 60000;
  return {
    at: new Date(Math.ceil(now / step) * step),
    now: true
  };
}

const hhmm = d => `${pad(d.getUTCHours(), 2)}${pad(d.getUTCMinutes(), 2)}`;
const yymmdd = d => `${pad(d.getUTCFullYear() % 100, 2)}${pad(d.getUTCMonth() + 1, 2)}${pad(d.getUTCDate(), 2)}`;

/** Le message de plan de vol (voir l'en-tête) ; les règles de forme vérifiées, dites par leurs codes : id, type, wake, dep, arr, altn,
 *  speed, level, route, routeword, reg, eet, alphabet ; une catégorie de sillage inconnue est supposée « M » et dite (notes.wake).
 *  o : { id, type, typeOfficial, wake, dep, arr, altn, sts, reg, eobt: { at, now }, speedKt, levelFt, routeText, eetMin }. */
export function message(o = {}) {
  const up = v => String(v ?? '').toUpperCase().trim(),
    id = up(o.id) || NEUTRAL_ID,
    type = up(o.type),
    wake = up(o.wake).slice(0, 1),
    dep = up(o.dep),
    arr = up(o.arr),
    altn = up(o.altn),
    sts = stsOf({
      fpl: {
        sts: o.sts
      }
    }), // la liste fermée : un code hors liste n'est pas écrit
    speed = Math.round(+o.speedKt || 0),
    level = Math.round((+o.levelFt || 0) / 100),
    eet = Math.round(+o.eetMin || 0),
    // SOG-0422 (b) : le bouton contrôle la ROUTE, même pour un type sans immatriculation : une immatriculation neutre, dite
    regNeutral = !regWord(o.reg),
    reg = regNeutral ? regWord(NEUTRAL_ID) : regWord(o.reg),
    at = o.eobt?.at instanceof Date ? o.eobt.at : new Date(),
    // SOG-1006 : les trous d'un gabarit (« ‹point› », route_rows.js HOLE) ne sont pas des mots de la route — la case 15 sans eux, et le plan
    // refusé par sa propre règle, « blank », jamais par une forme ou un alphabet
    holes = BLANK.test(String(o.routeText ?? '')),
    r = item15(holes ? String(o.routeText).replace(BLANKS, ' ') : o.routeText, {
      dep,
      arr,
      speedKt: speed,
      levelFt: level * 100,
      engine: o.engine === true
    }),
    errors = holes ? ['blank'] : [];
  if (!/^[A-Z][A-Z0-9]{0,6}$/.test(id)) errors.push('id');
  // SOG-0733 (EFPM228, ARCTYP : un type hors de la liste OACI refusé) : un type que l'appelant dit hors du Doc 8643 s'écrit ZZZZ en case 9
  // et TYP/ en case 18 — texte libre, dans l'alphabet du message ; un désignateur de la liste garde la case 9
  const typ = o.typeOfficial === false && type ? type.replace(/[^A-Z0-9 ]+/g, ' ').replace(/ +/g, ' ').trim().slice(0, 40) : '',
    t9 = typ ? 'ZZZZ' : type;
  if (!typ && !/^[A-Z][A-Z0-9]{1,3}$/.test(type)) errors.push('type');
  // SOG-0483 : un indicateur OACI (quatre lettres) d'abord ; sinon tout code de terrain (hélistation « LF418 », code à chiffre « EG74 »),
  // écrit ZZZZ, son lieu en case 18 — la même règle au départ, à l'arrivée et au dégagement
  const places = o.places && typeof o.places === 'object' ? o.places : {},
    at13 = (k, key) => isIcaoAlpha(k) ? [k, ''] : isCode(k) && placeWord(places[key]) ? ['ZZZZ', placeWord(places[key])] : null,
    d13 = at13(dep, 'dep'),
    a13 = at13(arr, 'arr'),
    l13 = altn ? at13(altn, 'altn') : ['', ''];
  if (!d13) errors.push('dep');
  if (!a13) errors.push('arr');
  if (!l13) errors.push('altn');
  if (!(speed >= 40 && speed <= 9999)) errors.push('speed');
  if (!(level >= 10 && level <= 660)) errors.push('level');
  if (r.route.split(' ').length < 2) errors.push('route');
  if (r.bad.length) errors.push('routeword');
  // SOG-0422 : Eurocontrol exige l'immatriculation (EUIFPS002A) ; seule une immatriculation qui casserait la forme bloque
  if (!/^[A-Z0-9]{2,7}$/.test(reg)) errors.push('reg');
  if (!(eet > 0 && eet < 100 * 60)) errors.push('eet');
  // case 18 dans l'ordre de l'appendice 2 : STS, PBN, DEP, DEST, DOF, REG, TYP, ALTN
  // SOG-0752 : les cases d'abord (fields), le texte ensuite, fait d'elles seules — le lien de dépôt sur IVAO lit les mêmes (fpl_ivao.js)
  const [equipment, transponder] = EQUIPMENT.split('/'),
    fields = {
      id,
      neutralId: id === NEUTRAL_ID,
      // SOG-1006 : la règle de vol de la case 8, la lettre de flightRules (I, V, Y, Z ; route_model.js), celle que la lecture du texte écrit dans le vol ;
      // sans elle, IFR comme avant ; l'ergonome (31 déc. 2026) : tant qu'un trou reste, aucune lettre n'est déduite d'un texte troué — la case 8 se tait
      rules: holes ? '' : RULES.includes(up(o.rules)) ? up(o.rules) : 'I',
      kind: 'G',
      type: t9 || 'ZZZZ',
      wake: wake || 'M',
      equipment,
      transponder,
      dep: d13 ? d13[0] : dep,
      at,
      route: r.route,
      arr: a13 ? a13[0] : arr,
      eetMin: eet,
      altn: altn ? l13 ? l13[0] : altn : '',
      speedKt: speed,
      levelFl: level,
      item18: [sts ? `STS/${sts}` : '', `PBN/${PBN}`, d13?.[1] ? `DEP/${d13[1]}` : '', a13?.[1] ? `DEST/${a13[1]}` : '', `DOF/${yymmdd(at)}`, `REG/${reg}`,
        typ ? `TYP/${typ}` : '', l13?.[1] ? `ALTN/${l13[1]}` : ''
      ].filter(Boolean),
      regNeutral
    },
    f = fields,
    text = [`(FPL-${f.id}-${f.rules}${f.kind}`, `-${f.type}/${f.wake}-${f.equipment}/${f.transponder}`, `-${f.dep}${hhmm(f.at)}`,
      `-${f.route}`, `-${f.arr}${pad(Math.floor(f.eetMin / 60), 2)}${pad(f.eetMin % 60, 2)}${f.altn ? ` ${f.altn}` : ''}`,
      `-${f.item18.join(' ')})`
    ].join('\n');
  if (!ALPHABET.test(text)) errors.push('alphabet');
  return {
    text,
    fields,
    errors,
    notes: {
      oceanic: r.oceanic,
      direct: r.direct, // SOG-0529 (2) : la route n'est qu'un direct (case 15 « DCT »)
      sid: r.sid,
      star: r.star,
      now: !!o.eobt?.now,
      wake: !/^[LMHJ]$/.test(wake),
      bad: r.bad,
      joined: r.joined,
      // SOG-0422 : la HF est exigée en espace océanique (EUROEGGX1A) ; l'équipement supposé ne l'invente pas : dit
      hf: r.oceanic && !EQUIPMENT.split('/')[0].includes('H'),
      regNeutral,
      rounded: r.rounded,
      typ // SOG-0733 : le type écrit en TYP/ (ZZZZ en case 9), '' sinon
    }
  };
}

/** SOG-0483 : les lieux en clair du départ, de l'arrivée et du dégagement pour la case 18 (DEP/, DEST/, ALTN/) : le nom gardé par le
 *  champ de terrain (nameKnown), la position du premier ou du dernier point de la route quand il porte ce code ; à défaut, pour
 *  l'arrivée et le dégagement, celle que Carburant a lue pour chiffrer le dégagement (`geo` : S.altnGeo { key « ARR>ALTN », state,
 *  arr, alt }, gardée seulement pour ce couple). */
function placesOf(r, nameKnown, geo) {
  const pts = Array.isArray(r.points) ? r.points : [],
    up = v => String(v || '').toUpperCase(),
    read = geo?.state === 'ok' && geo.key === `${r.arr || ''}>${r.altn || ''}` ? geo : null,
    at = (code, p, g) => {
      const on = p && up(p.id) === code ? p : g;
      return {
        name: (code && nameKnown?.(code)) || '',
        lat: on ? +on.lat : NaN,
        lon: on ? +on.lon : NaN
      };
    };
  return {
    dep: at(up(r.dep), pts[0], null),
    arr: at(up(r.arr), pts.at(-1), read?.arr),
    altn: at(up(r.altn), null, read?.alt)
  };
}

/** SOG-0402 : le message de plan de vol d'un vol (extrait de module.js, I65) — identifiant de la page (neutre par défaut), type OACI et
 *  sillage (catalogue d'aerodb `A`), départ à l'heure du vol (sinon maintenant, arrondi), vitesse vraie et niveau du devis (`C`), route
 *  du vol, durée estimée (en vol), dégagement ; null sans départ, arrivée ni route, sauf `any` (le plan même incomplet : le lien
 *  d'IVAO, SOG-0752). `nameKnown(code)` : le nom gardé d'un terrain (SOG-0483) ; `geo` : les positions lues de l'arrivée et du dégagement
 *  (S.altnGeo, placesOf). */
export function ofFlight({
  flight: f,
  C,
  id,
  A,
  nameKnown,
  geo
}, any = false) {
  const r = f.route || {},
    q = C?.q;
  if (!any && (!r.dep || !r.arr || !String(r.text || '').trim())) return null;
  const type = String(f.aircraft?.type || C?.sheet?.icao || '').toUpperCase(),
    T = typeFor(type, A), // SOG-0733 : le désignateur de la liste OACI en case 9, sinon ZZZZ et TYP/
    eobt = eobtOf(f.planned_at);
  return {
    eobt,
    m: message({
      id: id || NEUTRAL_ID,
      type: T.type,
      typeOfficial: T.official,
      wake: A?.classify?.(type)?.wtc || '',
      dep: r.dep,
      arr: r.arr,
      altn: r.altn,
      sts: stsOf(f), // le motif de traitement spécial du vol, écrit STS/ en case 18
      // SOG-0483 : le lieu d'une hélistation (pas d'indicateur OACI) — le nom que la base donne, la position du point de la route
      places: placesOf(r, nameKnown, geo),
      reg: f.aircraft?.registration || '',
      eobt,
      speedKt: planTasKt(C),
      levelFt: +C?.levelFt || 0,
      routeText: r.text,
      engine: r.from === 'engine', // SOG-1006 : le texte du moteur, ses groupes à niveau égal non récrits (F293)
      rules: r.rules || rulesOf(r), // SOG-1006 : la lettre écrite par la lecture du texte, sinon déduite du texte
      eetMin: +q?.minutes || 0
    })
  };
}
