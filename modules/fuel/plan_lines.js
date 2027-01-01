// V3 fuel — les LIGNES de l'écran Devis (SOG-0924, temps 1, 12 décembre 2026) : les dix-neuf phrases que les étapes Vol, Route et Météo
// écrivent sous un champ sont des lignes typées (frame/lib/typed_lines.js : bloquant, réserve, fait, contrôle), gardées par clé dans l'état
// de l'écran (S.lines de module.js) et dessinées par UNE fonction par groupe, dans sa boîte [data-lines-box="<groupe>"]. Chaque ligne porte
// sa clé en attribut (data-<clé>) : son auteur et les cas la retrouvent ainsi ; une ligne sans texte n'est pas dessinée (aucun élément).
// Ce fichier ne lit ni n'écrit rien : il dessine dans l'écran qu'on lui donne.
//
// API :
//   GROUPS : { vol, route, meteo, rtime } → les clés de leurs lignes, dans l'ordre où elles s'écrivent (le bloc du cadre les trie par sorte).
//   setLine(lines, body, key, line, t) : écrit la ligne `key` dans `lines` ({ kind, text | html, attrs? } ; null, ou sans texte : absente)
//     et redessine son groupe ; rien n'est réécrit quand le groupe ne change pas (un bouton de la boîte garde le focus).
//   paintAll(lines, body, t) : redessine tous les groupes (le corps de l'écran vient d'être dessiné : leurs boîtes sont vides).
//   said(kind, text, more) / saidHtml(kind, html, more) : la ligne de sorte kind (du texte, ou du HTML déjà sûr) avec `more` (gesture,
//     attrs) ; rien à dire : null (la ligne est absente). gesture(label, act, attrs) : le geste d'une ligne, un bouton qui garde le data-do
//     de l'écran (son écouteur de clics).
import * as TL from '../../frame/lib/typed_lines.js';

export const GROUPS = {
  vol: ['src', 'lvlmix', 'lvlfloor', 'lvlwhy', 'lvlwarn', 'pastdate'],
  route: ['natline', 'rvia', 'rkept', 'rverify', 'rstale', 'rrules', 'rsteps', 'rspeeds', 'rstays', 'rhead', 'rnotund',
    'runplaced', 'unres', 'rwarn', 'natwarn', 'awywarn', 'rhumb', 'rdist'
  ],
  meteo: ['windsrc'],
  // § 3.14 (l'ergonome, 19 déc. 2026) : la ligne de durée du calcul de route, dans la rangée B de la tête du résultat (route_wait.js)
  rtime: ['rtime']
};

/** Une ligne à dire, ou null (voir l'en-tête). */
export const said = (kind, text, more) => text ? {
  kind,
  text,
  ...more
} : null;
export const saidHtml = (kind, html, more) => html ? {
  kind,
  html,
  ...more
} : null;
/** Le geste d'une ligne (voir l'en-tête). */
export const gesture = (label, act, attrs) => ({
  label,
  act,
  attrs: {
    'data-do': act,
    ...attrs
  }
});

// SOG-1034 : le dernier HTML posé dans chaque boîte. Le comparer à box.innerHTML ne marchait jamais (le navigateur relit le HTML à sa façon :
// attributs, entités) : chaque appel réécrivait la boîte à l'identique, 35 fois sur 36 pendant F231, et remplaçait ses boutons sous le doigt
const PAINTED = new WeakMap();

/** Dessine les lignes du groupe g dans sa boîte, par le bloc du cadre ; force : même quand rien ne change. */
function paint(lines, body, g, t, force) {
  const box = body?.querySelector(`[data-lines-box="${g}"]`);
  if (!box) return;
  const html = TL.typedLines(GROUPS[g].map(k => lines[k] && {
    ...lines[k],
    attrs: {
      ...lines[k].attrs,
      [`data-${k}`]: true
    }
  }).filter(Boolean), {
    t
  });
  if (!force && PAINTED.get(box) === html) return;
  box.innerHTML = html;
  PAINTED.set(box, html);
}

/** Écrit une ligne et redessine son groupe (voir l'en-tête). */
export function setLine(lines, body, key, line, t) {
  const g = Object.keys(GROUPS).find(x => GROUPS[x].includes(key));
  if (!lines || !g) return;
  lines[key] = line && (line.html ?? line.text) ? line : null;
  paint(lines, body, g, t, false);
}

/** Redessine tous les groupes (voir l'en-tête). */
export function paintAll(lines, body, t) {
  for (const g of Object.keys(GROUPS)) paint(lines || {}, body, g, t, true);
}
