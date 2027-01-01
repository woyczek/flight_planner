// V3 cpco — « Libres ensemble » à l'écran (SOG-1015, lot P1 ; maquette validée par l'ergonome le 01/01/2027, modules/cpco/maquette/) : les morceaux
// de page que la « Semaine » (week_view.js) et « À affecter » (todo_view.js) posent chez elles. Le calcul est dans together.js ; rien n'est lu ni
// écrit ici, les gestes (data-do) sont à l'écouteur de la vue.
//
// Au téléphone, une liste sous le titre du jour : « 18–20Z · 3 pilotes + 1 contrôleur », les trigrammes, ce que tous ouvrent ; une plage touchée
// s'ouvre en place. Sur le tableau, deux lignes en tête : le titre et le seuil, puis une case par jour ; la plage touchée s'ouvre dans le volet.
// Ouverte : chaque pilote avec SES heures, les contrôleurs ensuite, « Affecter sur cette plage… » vers « À affecter », la plage dans l'adresse.
import * as D from './dispos.js'; // les catégories, leurs mots courts, la couleur de leur groupe
import * as T from './together.js';
import {
  hoursOf
} from './free.js'; // « 18–22Z »
import {
  unreadText
} from './register.js'; // les disponibilités qui n'ont pas pu être lues
import {
  TX as DTX
} from './dispos_view.js'; // « journée »
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition

const esc = globalThis.FrameEsc,
  DAY = 864e5;

/** Les textes, [fr, en, de, es]. */
export const TX = {
  title: ['Libres ensemble', 'Free together', 'Gemeinsam frei', 'Libres a la vez'],
  atLeast: ['Au moins {n} pilotes', 'At least {n} pilots', 'Mindestens {n} Piloten', 'Al menos {n} pilotos'],
  none: ['Aucune plage où {n} pilotes sont libres ensemble.', 'No slot where {n} pilots are free together.',
    'Kein Zeitfenster, in dem {n} Piloten gemeinsam frei sind.', 'Ninguna franja con {n} pilotos libres a la vez.'
  ],
  pilots: ['{n} pilotes', '{n} pilots', '{n} Piloten', '{n} pilotos'], // deux au moins : jamais au singulier
  controller: ['1 contrôleur', '1 controller', '1 Lotse', '1 controlador'],
  controllers: ['{n} contrôleurs', '{n} controllers', '{n} Lotsen', '{n} controladores'],
  assign: ['Affecter sur cette plage…', 'Assign on this slot…', 'In diesem Zeitfenster zuweisen…', 'Asignar en esta franja…'],
  forSlot: ['Pour {d}, {h}', 'For {d}, {h}', 'Für {d}, {h}', 'Para {d}, {h}']
};

/** Le style, porté par la vue qui pose ces morceaux ; les classes cw-* sont celles de la Semaine. */
export const STYLE = `
.ce{order:3;display:flex;flex-direction:column;gap:6px}
.ce-h{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
.ce-h h4{margin:0;font-size:1em}
.ce-h select{min-height:44px;max-width:100%}
.ce-l{list-style:none;margin:0;padding:0;background:var(--sog-surface);border:1px solid var(--sog-border);border-radius:var(--sog-radius)}
.ce-l>li+li{border-top:1px solid var(--sog-border)}
.ce-b{display:flex;flex-direction:column;align-items:flex-start;gap:2px;width:100%;min-height:56px;padding:8px 12px;border:0;border-radius:0;background:none;color:inherit;font:inherit;text-align:left}
.ce-s{font-size:.85em}
.ce-b .ce-th{color:var(--sog-muted)}
.ce-d{display:flex;flex-direction:column;gap:6px;padding:0 12px 12px}
.cw-side .ce-d{padding-top:12px}
.ce-p{display:grid;grid-template-columns:3.2em minmax(0,1fr);align-items:center;gap:6px;margin:0}
.ce-go{align-self:flex-start;min-height:44px;margin-top:4px}
.cw-sh .ce-sub{display:block;font-weight:400;font-size:.85em;color:var(--sog-muted)}
.cw-grid tr.ce-t td{border-left:0;padding:4px 8px}
.cw-grid tr.ce-r td{border-bottom:2px solid var(--sog-border)}
.cw-grid tr.ce-r td:first-child{border-left:0}
.ce-c{display:flex;flex-direction:column;gap:3px;font-size:.75em;min-height:44px}
.ce-c button{display:block;width:100%;min-height:44px;padding:2px 2px 2px 5px;border:1px solid transparent;border-left:3px solid var(--sog-ok);border-radius:0;background:none;color:inherit;font:inherit;text-align:left}
.ce-c button[aria-pressed=true]{border:2px solid var(--sog-accent);padding:1px 1px 1px 6px}
.ce-c button>span:not(.f-sr){display:block}
.ce-n{display:inline-block}
.ce-for{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:8px 12px;background:var(--sog-surface);border:1px solid var(--sog-border);border-left:4px solid var(--sog-accent)}
.ce-for p{margin:0;flex:1;min-width:0}
.ce-for small{display:block}
.ce-for .ce-un{border-left:3px solid var(--sog-warn);padding-left:7px;margin-top:4px}
.ce-for a{min-height:44px;box-sizing:border-box}
`;

/** L'adresse d'une vue de Coordination, la plage dedans. */
export const slotHref = (view, s) => `#cpco?view=${view}&slot=${encodeURIComponent(T.slotText(s))}`;

/** Les morceaux, dans la langue de l'écran : t(rangée, valeurs), li() l'indice de la langue, dayText(ms) « mer. 23 », cats() les catégories,
 *  below(plage) ce que la vue pose sous « Affecter sur cette plage… ». */
export function createTogether({
  t,
  li,
  dayText,
  cats,
  below = () => ''
}) {
  const hours = x => x.whole ? t(DTX.dayWord) : hoursOf(x),
    tris = s => s.pilots.map(p => p.p).join(', '),
    isOpen = (s, open) => !!open && s.a === open.a && s.b === open.b,
    catWord = id => D.shortLabel(D.catById(cats(), id), li());
  /** « 3 pilotes + 1 contrôleur » : chaque compte d'un tenant. */
  const people = s => {
    const c = s.controllers.length,
      one = x => `<span class="ce-n">${esc(x)}</span>`;
    return one(t(TX.pilots, {
      n: s.pilots.length
    })) + (c ? ` ${one(`+ ${t(c === 1 ? TX.controller : TX.controllers, { n: c })}`)}` : '');
  };
  /** La liste du seuil ; where : 'phone' ou 'desk' (le champ retrouvé après un rendu). */
  const pick = (min, where) => `<select data-do="min" data-k="ce-min" data-i="${where}" aria-label="${esc(t(TX.title))}">${Array.from({
    length: T.MAX_PILOTS - T.MIN_PILOTS + 1
  }, (_, i) => i + T.MIN_PILOTS).map(n => `<option value="${n}"${n === min ? ' selected' : ''}>${esc(t(TX.atLeast, { n }))}</option>`).join('')}</select>`;
  const none = min => `<p class="cw-msg" data-no-slot>${esc(t(TX.none, { n: min }))}</p>`;

  /** Une plage ouverte : chacun avec SES heures, puis le lien vers « À affecter ». */
  function detail(s) {
    const row = (m, kind) => {
      const c = D.catById(cats(), m.cat);
      return `<p class="ce-p" data-${kind}="${esc(m.p)}"><b>${esc(m.p)}</b><span class="cw-rg" style="--cp-c:${D.groupById(c?.group)?.color || 'var(--sog-muted)'}" title="${esc(c ? c.label[li()] || c.label[0] : m.cat)}"><span class="cw-w">${esc(catWord(m.cat))}</span> <span class="cw-h">${esc(hours(m))}</span></span></p>`;
    };
    return `<div class="ce-d" data-slot-det>${s.pilots.map(m => row(m, 'crew')).join('')}${s.controllers.map(m => row(m, 'ctl')).join('')}<a class="f-btn ce-go" data-slot-go href="${esc(slotHref('todo', s))}">${esc(t(TX.assign))}</a>${below(s)}</div>`;
  }

  return {
    hours,

    /** Le téléphone : sous le titre du jour. list : les plages du jour, déjà au seuil. */
    phone: (list, min, open) => `<section class="ce" data-together><div class="ce-h"><h4>${esc(t(TX.title))}</h4>${pick(min, 'phone')}</div>${list.length ? `<ul class="ce-l">${list.map(s => {
      const on = isOpen(s, open);
      return `<li><button type="button" class="ce-b" data-do="together" data-slot="${esc(T.slotText(s))}" aria-expanded="${on}"><span><b>${esc(hours(s))}</b> · ${people(s)}</span>${on ? '' : `<span class="ce-s">${esc(tris(s))}</span>`}${s.theme ? `<span class="ce-s ce-th">${esc(catWord(s.theme))}</span>` : ''}</button>${on ? detail(s) : ''}</li>`;
    }).join('')}</ul>` : none(min)}</section>`,

    /** Le tableau : les deux lignes de tête. list : les plages de la semaine, au seuil ; days : les sept jours (ms). */
    head: (list, min, open, days) => `<tr class="ce-t" data-together><td colspan="8"><div class="ce-h"><b>${esc(t(TX.title))}</b>${pick(min, 'desk')}</div>${list.length ? '' : none(min)}</td></tr>${list.length ? `<tr class="ce-r"><td></td>${days.map(d => `<td><div class="ce-c">${list.filter(s => s.day === d).map(s => `<button type="button" data-do="together" data-slot="${esc(T.slotText(s))}" aria-pressed="${isOpen(s, open)}" title="${esc(tris(s))}"><span class="f-sr">${esc(dayText(d))}, </span><b>${esc(hours(s))}</b><span>${people(s)}</span></button>`).join('')}</div></td>`).join('')}</tr>` : ''}`,

    /** Le volet du tableau : son titre, puis la plage ouverte. */
    sideTitle: s => `${esc(dayText(s.day))} · ${esc(hours(s))}<span class="ce-sub">${people(s)}${s.theme ? ` · ${esc(catWord(s.theme))}` : ''}</span>`,
    detail,

    /** En tête de « À affecter » : la plage pour laquelle on affecte, ses pilotes (crew, lus à l'instant), ceux dont les disponibilités n'ont pas pu être
     *  lues (unread) et le retour. Ne filtre rien. */
    banner: (s, crew, back, unread = []) => `<div class="ce-for" data-for-slot><p><b>${esc(t(TX.forSlot, { d: dayText(Math.floor(s.a / DAY) * DAY), h: hours(s) }))}</b>${crew.length ? `<small>${esc(crew.join(', '))}</small>` : ''}${unread.length ? `<small class="ce-un" data-unread-week>${esc(unreadText(t, unread))}</small>` : ''}</p><a class="f-btn" data-back href="${esc(slotHref('week', s))}">‹ ${esc(back)}</a></div>`
  };
}
