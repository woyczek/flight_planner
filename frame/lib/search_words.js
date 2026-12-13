// V3 frame/lib (propriétaire : le cadre) — les MOTS d'une recherche dans une liste de l'écran (SOG-0410 « Mes signalements », SOG-0829 la page recette) : un seul pli du texte, un seul découpage en mots, une seule règle,
// et UN champ, pour que les trois listes cherchent de la même façon. Pur à l'import : ni page, ni état, ni stockage, ni réseau ; ce module ne garde RIEN (la recherche tapée est celle de l'écran, le temps de l'écran).
//
// La règle (celle du verbe signalement/lister du lanceur) : chaque mot tapé COMMENCE un mot de la ligne ; l'ordre est libre ; sans accents ni majuscules ; huit mots au plus, soixante signes chacun.
//
// API :
//   foldText(s)  → le texte plié : sans accents (NFKD sans les marques combinantes), en minuscules. (Ce n'est pas le pli des balises « details » de frame/lib/fold.js.)
//   wordsOf(q)   → les mots d'une recherche : pliés, coupés sur ce qui n'est ni lettre ni chiffre, sans doublon, 8 au plus, 60 signes chacun.
//   spans(s, words) → { merged, words } : les plages [début, fin[ du texte d'origine où un mot commence un mot du texte (fusionnées, triées) et les mots trouvés ; hits(s, words) → chaque mot commence un mot de s.
//   idsOf(s)     → les numéros entiers écrits dans s (« Q-0304 », « sog 829 » → « Q-0304 », « SOG-0829 ») : une lettre-préfixe Q ou SOG, quatre chiffres au plus, rien de collé autour.
//   findIn(q, visible, hiddenId) → la ligne répond-elle à la recherche q ? `visible` est le texte que la ligne MONTRE (et qu'un geste ne change pas) ; chaque numéro entier tapé doit être écrit dans ce texte,
//     ou être `hiddenId` : le numéro d'une ligne qui ne le montre pas (« Lecteurs à corriger ») la trouve s'il est tapé EN ENTIER, jamais par un morceau ; les autres mots cherchent dans `visible` seul.
//   searchField({ attr, label, value }) → le texte HTML du champ (la classe « f-sg-q » du cadre : pleine largeur, 44 px au doigt) : type search, 200 signes, ni correction ni majuscule automatique ;
//     `attr` est l'attribut data-… qui sert à le retrouver (« data-q » pour « Mes signalements », « data-find » pour la recette où « data-q » nomme déjà les lignes) ; `value` : le texte à y remettre à un redessin.
// Ce que ce fichier ne fait PAS : surligner (c'est marks() de Signaler, qui pose <mark> sur le texte d'origine par indices), trier, filtrer par état, ni écrire où que ce soit.

import './esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition
const WORD = /[\p{L}\p{N}]/u;
const ID = /(?<![\p{L}\p{N}])(q|sog)[\s-]*(\d{1,4})(?![\p{L}\p{N}])/giu;
const esc = globalThis.FrameEsc;

/** Le texte plié pour chercher : sans accents (NFKD sans les marques combinantes), en minuscules. */
export const foldText = s => String(s ?? '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase();

/** Les mots d'une recherche : pliés, coupés sur ce qui n'est ni lettre ni chiffre, 8 au plus, 60 signes chacun (les bornes du verbe signalement/lister). */
export const wordsOf = q => [...new Set(foldText(q).split(/[^\p{L}\p{N}]+/u).filter(Boolean).map(w => w.slice(0, 60)))].slice(0, 8);

/** Le texte plié et, pour chaque signe plié, la plage du signe d'origine : les mots trouvés se marquent sur le texte d'origine, par indices. */
const folded = s => {
  let out = '',
    i = 0;
  const map = [];
  for (const ch of s) {
    const f = foldText(ch);
    for (let k = 0; k < f.length; k++) map.push([i, i + ch.length]);
    out += f;
    i += ch.length;
  }
  return {
    out,
    map
  };
};

/** Les plages [début, fin[ du texte d'origine où un mot commence un mot du texte (fusionnées, triées). */
export const spans = (s, words) => {
  const {
    out,
    map
  } = folded(String(s ?? '')), got = [];
  for (const w of words)
    for (let p = out.indexOf(w); p >= 0; p = out.indexOf(w, p + 1))
      if (p === 0 || !WORD.test(out[p - 1])) got.push([map[p][0], map[p + w.length - 1][1], w]);
  got.sort((a, b) => a[0] - b[0]);
  const merged = [];
  for (const g of got) {
    const last = merged[merged.length - 1];
    if (last && g[0] <= last[1]) last[1] = Math.max(last[1], g[1]);
    else merged.push([g[0], g[1]]);
  }
  return {
    merged,
    words: new Set(got.map(g => g[2]))
  };
};

/** Chaque mot commence un mot du texte (la règle du verbe signalement/lister). */
export const hits = (s, words) => !words.length || spans(s, words).words.size === words.length;

/** Les numéros entiers écrits dans un texte, sous leur forme d'identifiant (« Q-0304 », « SOG-0829 »). */
export const idsOf = s => new Set([...String(s ?? '').matchAll(ID)].map(m => `${m[1].toUpperCase()}-${m[2].padStart(4, '0')}`));

/** La ligne répond-elle à la recherche ? Les numéros entiers tapés d'abord (écrits dans le texte montré, ou le numéro non montré de la ligne), puis les autres mots dans le texte montré. */
export const findIn = (q, visible, hiddenId = '') => {
  const typed = idsOf(q);
  if (typed.size) {
    const own = idsOf(visible);
    if (hiddenId) own.add(hiddenId);
    if ([...typed].some(i => !own.has(i))) return false;
  }
  return hits(String(visible ?? ''), wordsOf(String(q ?? '').replace(ID, ' ')));
};

/** Le champ de recherche (le même pour « Mes signalements » et la page recette). */
export const searchField = ({
  attr = 'data-q',
  label = '',
  value = ''
} = {}) => `<input type="search" class="f-sg-q" ${/^data-[a-z-]{1,20}$/.test(attr) ? attr : 'data-q'} maxlength="200" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" aria-label="${esc(label)}" placeholder="${esc(label)}"${value ? ` value="${esc(value)}"` : ''}>`;
