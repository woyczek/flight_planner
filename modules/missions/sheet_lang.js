// V3 missions — la fiche dans la langue de l'écran (l'ergonome, 30/12/2026). Une mission s'écrit en français ; son bloc `i18n` (rempli par
// l'assistant, docs/technique/FORMAT_MISSION.md § 5 ter) peut porter les mêmes textes en anglais, allemand ou espagnol.
//
// Une traduction n'est jamais montrée en silence quand elle peut être périmée. À côté d'elle, le fichier garde l'empreinte du texte français
// dont elle vient, et la sienne (`translated_from`, écrites par « Ajouter des missions »). À la lecture, chaque texte est dans l'un de ces états :
//   ''        pas de traduction, ou la même : le français, sans phrase ;
//   'ok'      l'empreinte est celle du français, et l'auteur a dit « Tout est vérifié » : la traduction, le lien seul, sans phrase ;
//   'late'    le français a changé depuis (ou les deux listes n'ont plus le même nombre de lignes) : le français, la phrase, le lien ;
//   'unknown' jamais comparés (aucune empreinte, ou l'auteur n'a pas encore vérifié) : la traduction, la phrase, le lien.
//
// Dès qu'une traduction est montrée à la place du français, le lien « Voir le texte français » est là (l'ergonome, 30/12).
// Le lien vaut pour CETTE ouverture de la fiche : `flip` vit dans s.open, il n'est écrit nulle part.
//
// Restent en français : les tiroirs et les événements (leurs textes ne passent pas ici), la liste et le registre (leurs titres viennent du
// registre), l'atelier (on y écrit l'original) et les exports.
//
// API (calcul pur, sauf les deux qui rendent du HTML) :
//   KEYS : les textes traduits de la fiche ; stamps(doc) → { langue: { texte: empreinte } } ou null, ce que `translated_from` doit porter ;
//   statesOf(doc, lang, waiting) → { texte: état } (waiting : la mission attend son auteur) ;
//   translated(doc, lang, keys) → un NOUVEAU document, ces textes-là dans la langue ;
//   sayOf(o, lang, waiting) → { mission, states, flip } de la fiche ouverte o ({ doc, mission, flip }), gardé dans o.say ;
//   readerOf(s) → { mission, noteOf } pour la liseuse, ou null ;
//   noteHtml(s, say, keys, where) → la phrase et le lien de ces textes ('' s'il n'y a rien à dire) ; STYLE ; toggle(o, état) : le lien.
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition
import * as MS from '../../frame/lib/mission.js';
import {
  clean,
  own,
  plain
} from '../../frame/lib/untrusted.js';

const esc = globalThis.FrameEsc;

export const KEYS = ['title', 'summary', 'detailed_description', 'objectives', 'notes', 'risks', 'maps'];
/** La clé du fichier, au premier niveau. */
export const STAMPS = 'translated_from';
/** Les langues de l'écran autres que le français : une empreinte n'est écrite que pour elles, quoi que le fichier contienne. */
const LANGS = ['en', 'de', 'es'];
const RISK = ['hazard', 'consequence', 'mitigation'];

const TX = {
  late: ['Ce texte est plus récent que sa traduction.', 'This text is newer than its translation.',
    'Dieser Text ist neuer als seine Übersetzung.', 'Este texto es más reciente que su traducción.'
  ],
  lateShown: ['Cette traduction est plus ancienne que le texte français.', 'This translation is older than the French text.',
    'Diese Übersetzung ist älter als der französische Text.', 'Esta traducción es más antigua que el texto francés.'
  ],
  unknown: ['Traduction jamais comparée au texte français.', 'Translation never compared with the French text.',
    'Übersetzung nie mit dem französischen Text verglichen.', 'Traducción nunca comparada con el texto francés.'
  ],
  toLang: ['Voir la traduction', 'See the translation', 'Übersetzung ansehen', 'Ver la traducción'],
  toFrench: ['Voir le texte français', 'See the French text', 'Französischen Text ansehen', 'Ver el texto francés']
};

/** Un texte du fichier (entrée non fiable) ; '' pour toute autre valeur. */
const text = v => typeof v === 'string' || typeof v === 'number' ? String(v) : '';
/** Une liste ; une valeur seule devient une liste d'un élément. */
const list = v => Array.isArray(v) ? v : v === undefined || v === null || v === '' ? [] : [v];
/** Un objectif secondaire, une note : un texte, ou un objet { text | description } (la forme que le lecteur accepte). */
const line = v => text(plain(v) ? v.text ?? v.description : v);
/** Les objectifs sous leur forme { primary, secondary } ; une liste nue est celle des objectifs secondaires. */
const goals = v => Array.isArray(v) ? {
  primary: '',
  secondary: v
} : {
  primary: text(plain(v)?.primary),
  secondary: list(plain(v)?.secondary)
};
/** Un risque sous sa forme { hazard, consequence, mitigation } (un texte seul, ou le danger sous title ou name, comme le lit le lecteur). */
const risk = v => plain(v) ? {
  hazard: text(v.hazard ?? v.title ?? v.name),
  consequence: text(v.consequence),
  mitigation: text(v.mitigation)
} : {
  hazard: text(v),
  consequence: '',
  mitigation: ''
};
/** Les légendes d'une mission par identifiant de carte. */
const captions = maps => new Map(list(maps).filter(m => plain(m) && text(m.id)).map(m => [text(m.id), text(m.description)]));

/** Les morceaux d'un texte, dans l'ordre, nettoyés : ce que l'empreinte résume et ce que deux langues comparent. `ids` : pour les
 *  légendes, les cartes à prendre (celles que la traduction nomme). */
function parts(key, v, ids = []) {
  if (key === 'objectives') {
    const g = goals(v);
    return [g.primary, ...g.secondary.map(line)].map(clean);
  }
  if (key === 'notes') return list(v).map(line).map(clean);
  if (key === 'risks') return list(v).map(risk).flatMap(r => RISK.map(f => clean(r[f])));
  if (key === 'maps') return ids.map(id => clean(v.get(id)));
  return [clean(text(v))];
}

/** Le français et la traduction d'un texte : { fr, tr } en morceaux ; null sans l'un ou sans l'autre. */
function pair(doc, lang, key) {
  const t = own(plain(plain(doc)?.i18n)?.[lang], key);
  if (t === undefined || t === null) return null;
  let fr, tr;
  if (key === 'maps') {
    const known = captions(doc.maps),
      ids = Object.keys(plain(t) || {}).filter(id => clean(known.get(id)) && clean(text(t[id])));
    fr = parts(key, known, ids);
    tr = ids.map(id => clean(text(t[id])));
  } else {
    fr = parts(key, doc[key]);
    tr = parts(key, t);
  }
  return fr.some(Boolean) && tr.some(Boolean) ? {
    fr,
    tr
  } : null;
}

/** L'empreinte d'un texte (FNV-1a sur 32 bits) ; le « f » en tête la garde un texte pour tout lecteur YAML (« 12345678 »,
 *  « 1e234567 » se liraient comme des nombres). Elle dit qu'un texte a changé ; ce n'est pas une protection. */
function stamp(bits) {
  const t = JSON.stringify(bits);
  let h = 0x811c9dc5;
  for (let i = 0; i < t.length; i++) h = Math.imul(h ^ t.charCodeAt(i), 16777619) >>> 0;
  return `f${h.toString(16).padStart(8, '0')}`;
}

/** Ce que le fichier garde d'un texte traduit : l'empreinte du français, puis celle de la traduction. */
const mark = p => `${stamp(p.fr)}-${stamp(p.tr)}`;
/** Une marque lue du fichier : [français, traduction] ; deux '' pour toute autre valeur. */
const marks = v => /^(f[0-9a-f]{8})-(f[0-9a-f]{8})$/.exec(text(v))?.slice(1) || ['', ''];

/** Voir l'en-tête : la marque déjà dans le fichier est gardée tant que la traduction est la même (la mission revient d'un export, sa
 *  traduction peut être en retard) ; une traduction refaite en reçoit une neuve. */
export function stamps(doc) {
  const out = {};
  for (const lang of LANGS) {
    const had = plain(own(doc[STAMPS], lang)) || {},
      row = {};
    for (const key of KEYS) {
      const p = pair(doc, lang, key);
      if (p) row[key] = marks(own(had, key))[1] === stamp(p.tr) ? own(had, key) : mark(p);
    }
    if (Object.keys(row).length) out[lang] = row;
  }
  return Object.keys(out).length ? out : null;
}

/** Voir l'en-tête. */
export function statesOf(doc, lang, waiting = false) {
  const from = plain(plain(plain(doc)?.[STAMPS])?.[lang]);
  return Object.fromEntries(KEYS.map(key => {
    const p = pair(doc, lang, key);
    if (!p || JSON.stringify(p.fr) === JSON.stringify(p.tr)) return [key, ''];
    const [fr, tr] = marks(own(from, key)),
      known = tr === stamp(p.tr); // une traduction retouchée depuis n'a plus de marque qui vaille
    if (p.fr.length !== p.tr.length || known && fr !== stamp(p.fr)) return [key, 'late'];
    return [key, known && !waiting ? 'ok' : 'unknown'];
  }));
}

/** Voir l'en-tête. Un morceau que la traduction laisse vide reste en français ; quand les lignes ne se correspondent plus, la traduction
 *  est montrée seule (mêler les deux langues ligne à ligne associerait un danger à la parade d'un autre). */
export function translated(doc, lang, keys) {
  const t = plain(plain(doc.i18n)?.[lang]) || {},
    out = {
      ...doc
    };
  for (const key of keys) {
    const p = pair(doc, lang, key);
    if (!p) continue;
    const step = p.fr.length === p.tr.length;
    if (key === 'maps') out.maps = list(doc.maps).map(m => plain(m) && clean(text(own(t.maps, text(m.id)))) && clean(text(m.description)) ?
    {
      ...m,
      description: text(t.maps[m.id])
    } : m);
    else if (key === 'risks') {
      const fr = list(doc.risks).map(risk);
      out.risks = list(t.risks).map(risk).map((r, i) => Object.fromEntries(RISK.map(f => [f, r[f] || (step ? fr[i][f] : '')])));
    } else if (key === 'notes') {
      const fr = list(doc.notes).map(line);
      out.notes = list(t.notes).map((n, i) => line(n) || (step ? fr[i] : ''));
    } else if (key === 'objectives') {
      const fr = goals(doc.objectives),
        g = goals(t.objectives);
      out.objectives = {
        primary: g.primary || fr.primary,
        secondary: g.secondary.map((x, i) => line(x) || (step ? line(fr.secondary[i]) : ''))
      };
    } else out[key] = text(t[key]);
  }
  return out;
}

/** Dans quel texte se lit un état : la traduction ? Le lien (`flip`) renverse ce qui se montre d'abord. */
const inLang = (state, flip) => state === 'late' ? !!flip.late : (state === 'ok' || state === 'unknown') && !flip[state];

/** Voir l'en-tête. La mission rendue est celle du lecteur (mêmes bornes, mêmes nettoyages) sur le document dans la langue ; celle du
 *  fichier quand rien n'est à traduire. Le même objet d'un dessin à l'autre tant que rien ne change. */
export function sayOf(o, lang, waiting) {
  if (!o?.mission || !o.doc || lang === 'fr') return null;
  const flip = o.flip || {},
    sig = [lang, !!waiting, !!flip.ok, !!flip.late, !!flip.unknown].join();
  if (o.say?.sig === sig && o.say.doc === o.doc) return o.say;
  const states = statesOf(o.doc, lang, waiting),
    keys = KEYS.filter(k => inLang(states[k], flip));
  return o.say = {
    sig,
    doc: o.doc,
    states,
    flip,
    mission: keys.length ? MS.readMission(translated(o.doc, lang, keys)) || o.mission : o.mission
  };
}

/** Voir l'en-tête : le lien touché. */
export function toggle(o, state) {
  if (o && (state === 'ok' || state === 'late' || state === 'unknown')) o.flip = {
    ...o.flip,
    [state]: !o.flip?.[state]
  };
}

/** L'état de tous les textes traduits quand c'est le même : UNE phrase, UN lien pour la fiche ; '' sinon. */
const oneState = states => {
  const all = [...new Set(Object.values(states).filter(Boolean))];
  return all.length === 1 ? all[0] : '';
};

/** Voir l'en-tête. `where` : 'sheet', pour toute la fiche (sous son titre) : la phrase commune, ou le lien des textes à jour ; 'text', la
 *  phrase de ces textes, à leur place, tue quand la fiche l'a déjà dite ; 'page', pour ces textes toujours (la liseuse, où la fiche ne se
 *  voit pas). */
export function noteHtml(s, say, keys, where = 'text') {
  if (!say) return '';
  const one = oneState(say.states),
    of = keys.map(k => say.states[k]),
    told = of.filter(k => k !== 'ok'),
    here = where === 'sheet' ? [one || Object.values(say.states).find(k => k === 'ok')] : where === 'page' ? of : one ? [] : told;
  return ['late', 'unknown', 'ok'].filter(k => here.includes(k)).map(k => {
    const on = inLang(k, say.flip),
      words = k === 'late' && on ? TX.lateShown : TX[k];
    return `<p class="ms-lang" data-lang-state="${k}">${words ? `<span class="f-warn">${esc(s.tt(words))}</span> ` : ''}<button type="button" class="f-linkbtn" data-do="mslang" data-state="${k}">${esc(s.tt(on ? TX.toFrench : TX.toLang))}</button></p>`;
  }).join('');
}

/** Ce que la section et la liseuse reçoivent (drawers_view.js `said`) : la mission de la fiche ouverte et la phrase de ses textes ; null en
 *  français. */
export const readerOf = s => s.open?.say ? {
  mission: s.open.say.mission,
  noteOf: keys => noteHtml(s, s.open?.say, keys, 'page')
} : null;

/** La phrase et son lien : l'encre des avertissements du cadre (.f-warn), les deux alignés sur le même bord. */
export const STYLE = `[data-module="missions"] .ms-lang{display:flex;flex-wrap:wrap;align-items:center;column-gap:12px;margin:4px 0 8px}
[data-module="missions"] .ms-lang>.f-linkbtn{padding-inline:0;margin-inline:0}
@container (min-width: 850px){[data-module="missions"] .ms-langtop{display:none}} /* la fiche est à côté : elle le dit déjà */`;
