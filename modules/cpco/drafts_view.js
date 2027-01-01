// V3 cpco — « Brouillons » à l'écran (SOG-1016, lot P2 ; maquette validée par l'ergonome le 01/01/2027) : la liste en tête d'« À affecter »
// (todo_view.js), la SEULE de l'application, avec « Enregistrer ({n}) » ; et la ligne « Brouillons ({n}) » qui y mène depuis une plage ouverte de
// la Semaine (week_view.js). Un brouillon se garde, se rouvre et se modifie dans la feuille de Missions ; il s'écrit par Missions
// (modules/missions/assign_drafts.js). Les états : drafts.js.
//
//   createDrafts(ctx, { t, dayText, changed }) → { load(), all(), html(), of(mission), act(button), lineHtml(href) }
//     load() : lit les brouillons et ce que leurs états demandent ; all() : ceux qui sont lus ; html() : la liste, '' sans brouillon ; of(id) :
//     les pilotes en brouillon sur une mission ; act(b) : le geste d'un bouton (data-do « draft-drop », « draft-save »), vrai s'il est à elle ;
//     changed() : la vue relit et redessine. Un fichier de brouillons illisible se dit, et rien n'est affirmé.
import {
  DRAFTS,
  readDrafts,
  dropDraft,
  saveDrafts,
  errorText,
  refusalText
} from '../missions/assign_drafts.js';
import {
  judgeOf,
  unreadOf,
  weeksOf,
  inOrder,
  atOf
} from './drafts.js';
import {
  CONFIG,
  PREFIX
} from './week_read.js';
import {
  loadIndex,
  readSure
} from './register.js'; // un fichier lu, absent ou illisible
import * as D from './dispos.js';
import {
  fmtZ
} from '../../frame/lib/time.js';
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition

export {
  DRAFTS
};

const esc = globalThis.FrameEsc;

/** Les textes, [fr, en, de, es]. */
export const TX = {
  title: ['Brouillons ({n})', 'Drafts ({n})', 'Entwürfe ({n})', 'Borradores ({n})'],
  cut: ['Sur cet appareil seulement, pas encore enregistrées.', 'On this device only, not saved yet.',
    'Nur auf diesem Gerät, noch nicht gespeichert.', 'Solo en este dispositivo, aún sin guardar.'
  ],
  // des disponibilités pas lues : une seule fois sous le titre (les mots de l'ergonome, 01/01/2027), sur le modèle de week_view.js noFree
  unread1: ['Disponibilités illisibles pour {p} : on ne peut pas dire si ce pilote est libre.',
    'Availability unreadable for {p}: we cannot tell whether this pilot is free.',
    'Verfügbarkeit von {p} unlesbar: Es lässt sich nicht sagen, ob dieser Pilot frei ist.',
    'Disponibilidad de {p} ilegible: no se puede decir si este piloto está libre.'
  ],
  unread: ['Disponibilités illisibles pour {p} : on ne peut pas dire si ces pilotes sont libres.',
    'Availability unreadable for {p}: we cannot tell whether these pilots are free.',
    'Verfügbarkeit von {p} unlesbar: Es lässt sich nicht sagen, ob diese Piloten frei sind.',
    'Disponibilidad de {p} ilegible: no se puede decir si estos pilotos están libres.'
  ],
  save: ['Enregistrer ({n})', 'Save ({n})', 'Speichern ({n})', 'Guardar ({n})'],
  remove: ['Retirer', 'Remove', 'Entfernen', 'Retirar'],
  removed: ['Brouillon retiré : {p} sur {m}.', 'Draft removed: {p} on {m}.', 'Entwurf entfernt: {p} für {m}.',
    'Borrador retirado: {p} en {m}.'
  ],
  undo: ['Annuler', 'Undo', 'Rückgängig', 'Deshacer'],
  onRow: ['En brouillon : {p}', 'Draft: {p}', 'Entwurf: {p}', 'Borrador: {p}'],
  // la note d'« Enregistrer », une phrase : « 3 affectations enregistrées », « , 1 pas enregistrée », un point (savedText)
  saved1: ['1 affectation enregistrée', '1 assignment saved', '1 Zuweisung gespeichert', '1 asignación guardada'],
  saved: ['{n} affectations enregistrées', '{n} assignments saved', '{n} Zuweisungen gespeichert', '{n} asignaciones guardadas'],
  but1: [', 1 pas enregistrée', ', 1 not saved', ', 1 nicht gespeichert', ', 1 sin guardar'],
  but: [', {n} pas enregistrées', ', {n} not saved', ', {n} nicht gespeichert', ', {n} sin guardar'],
  savedNone: ['Aucune affectation enregistrée.', 'No assignment saved.', 'Keine Zuweisung gespeichert.', 'Ninguna asignación guardada.'],
  refused: ['Pas enregistrée : {e}', 'Not saved: {e}', 'Nicht gespeichert: {e}', 'Sin guardar: {e}'],
  ferry: ['Convoyage', 'Ferry flight', 'Überführung', 'Traslado']
};

/** Le style de la liste et de la ligne, porté par la vue qui les pose. */
export const STYLE = `
.cq{display:flex;flex-direction:column;gap:8px;background:var(--sog-surface);border:1px solid var(--sog-border);border-left:4px solid var(--sog-accent);padding:10px 12px}
.cq h3{margin:0;font-size:1em}
.cq-cut{margin:0;font-size:.85em;color:var(--sog-muted)}
.cq-l{list-style:none;margin:0;padding:0;border-top:1px solid var(--sog-border)}
.cq-l>li{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:start;column-gap:8px;padding:6px 0 8px;border-bottom:1px solid var(--sog-border)}
.cq-l a{min-width:0;display:block;min-height:44px;box-sizing:border-box;color:inherit;text-decoration:none}
.cq-l a>span{display:block;overflow-wrap:anywhere}
.cq-w{font-size:.85em}
.cq-s{font-size:.85em;border-left:3px solid var(--sog-warn);padding-left:7px;margin:4px 0 0;grid-column:1/-1}
.cq-s[data-k=refused]{border-left-color:var(--sog-err)}
.cq-s[data-k=change]{border-left-color:var(--sog-muted)}
.cq-u{margin:0}
.cq-l button{min-height:44px}
.cq>button{align-self:flex-start;min-height:44px}
.cq-n{white-space:nowrap}
.cq-go{display:inline-flex;align-items:center;min-height:44px;align-self:flex-start}
`;

/** L'adresse qui rouvre un brouillon dans la feuille de Missions. */
export const draftHref = x => `#missions?open=${encodeURIComponent(x.mission.id)}&assign=&draft=${encodeURIComponent(x.id)}`;

/** La ligne « Brouillons ({n}) » d'une plage ouverte de la Semaine ; '' sans brouillon. */
export const lineHtml = (t, n, href) => n ? `<a class="cq-go" data-drafts-go href="${esc(href)}">${esc(t(TX.title, { n }))}</a>` : '';

/** Ce que dit la note d'« Enregistrer » : n enregistrées, no refusées ; '' quand il n'y a rien des deux. */
export function savedText(t, n, no) {
  if (!n) return no ? t(TX.savedNone) : '';
  const part = (one, many, k) => t(k === 1 ? one : many, {
    n: k
  });
  return `${part(TX.saved1, TX.saved, n)}${no ? part(TX.but1, TX.but, no) : ''}.`;
}

/** La ligne des pilotes dont les disponibilités n'ont pas pu être lues ; '' quand elles l'ont toutes été. */
export const unreadText = (t, tris) => tris.length ? t(tris.length === 1 ? TX.unread1 : TX.unread, {
  p: tris.join(', ')
}) : '';

/** Voir l'en-tête. */
export function createDrafts(ctx, {
  t,
  dayText,
  changed
}) {
  let list = [],
    said = new Map(), // identifiant → ses états
    unread = [], // les pilotes dont les disponibilités n'ont pas pu être lues
    busy = false,
    seq = 0; // la lecture en cours : une plus ancienne qui finit après ne compte pas
  const refused = new Map(), // identifiant → la raison du dernier refus, jusqu'au prochain essai ou à sa modification
    seal = x => `${x.id}|${JSON.stringify(x.form)}`,
    who = x => ({
      p: x.value.pilot,
      m: x.mission.id
    }),
    fail = (error, detail) => ctx.notify(errorText(t, error, detail), 'err', {
      at: 'gesture'
    }),
    undo = run => ({
      at: 'gesture',
      source: 'cpco-drafts',
      action: {
        label: t(TX.undo),
        run: async () => {
          const r = await run();
          if (r.error) fail(r.error, r.detail);
          changed();
        }
      }
    });

  /** Ce que les états demandent : l'index, les catégories, les semaines des pilotes ; un fichier qui ne se lit pas reste inconnu. */
  async function load() {
    const mine = ++seq,
      got = await readDrafts(ctx.data),
      drafts = inOrder(got.drafts);
    if (got.why) ctx.notify(errorText(t, got.why), 'err', {
      key: 'cpco-drafts-file'
    });
    const states = new Map();
    let blind = [];
    if (drafts.length) {
      const asked = weeksOf(drafts),
        // les fichiers qui existent : un pilote sans fichier n'a rien déclaré ; sans cette liste, on ne sait pas
        names = await Promise.resolve().then(() => ctx.data.list(PREFIX)).catch(() => null),
        weekDoc = async ({
            tri,
            week
          }) => {
            const path = D.weekPath(tri, week);
            if (!Array.isArray(names)) return undefined;
            return names.includes(path) ? (await readSure(ctx.data, path))?.doc : null;
          },
          [index, cfg, docs] = await Promise.all([loadIndex(ctx.data), readSure(ctx.data, CONFIG), Promise.all(asked.map(weekDoc))]),
          weeks = new Map(asked.map((a, i) => [`${a.tri}|${a.week}`, docs[i]])),
          hours = {
            drafts,
            weekOf: (tri, week) => weeks.get(`${tri}|${week}`),
            config: cfg?.doc
          },
          judge = judgeOf({
            ...hours,
            index: index?.doc ?? null,
            t,
            lang: ctx.t(['fr', 'en', 'de', 'es'])
          });
      for (const x of drafts) states.set(x.id, judge(x));
      blind = unreadOf(hours);
    }
    if (mine !== seq) return;
    list = drafts;
    said = states;
    unread = blind;
  }

  /** Une ligne : la toucher rouvre le brouillon. */
  function rowHtml(x) {
    const v = x.value,
      f = v.ferry,
      no = refused.get(seal(x)),
      states = [...(no ? [{
        k: 'refused',
        text: t(TX.refused, {
          e: no
        })
      }] : []), ...(said.get(x.id) || [])],
      ac = [esc(v.type), v.registration ? `<span class="cq-n">${esc(v.registration)}</span>` : ''].filter(Boolean).join(' ');
    return `<li data-draft="${esc(x.id)}"><a href="${esc(draftHref(x))}"><span><b class="cq-n">${esc(x.mission.id)}</b> · <b>${esc(v.pilot)}</b> · ${esc(v.callsign)}</span><span class="cq-w">${esc(dayText(atOf(x)))}, <span class="cq-n">${esc(fmtZ(v.takeoff))}</span>${ac ? ` · ${ac}` : ''}</span>${f ? `<span class="cq-w">${esc(t(TX.ferry))} <span class="cq-n">${esc(f.from)} → ${esc(x.mission.departure)}</span>, <span class="cq-n">${esc(fmtZ(f.takeoff))}</span>${f.pilot ? ` · ${esc(f.pilot)}` : ''}</span>` : ''}</a><button type="button" class="f-linkbtn" data-do="draft-drop" data-id="${esc(x.id)}" aria-label="${esc(`${t(TX.remove)} ${x.mission.id} ${v.pilot}`)}">${esc(t(TX.remove))}</button>${states.map(s => `<p class="cq-s" data-k="${s.k}">${esc(s.text)}</p>`).join('')}</li>`;
  }

  async function drop(id) {
    const r = await dropDraft(ctx, id);
    if (r.error) fail(r.error);
    else ctx.notify(t(TX.removed, who(r.draft)), 'ok', undo(r.undo));
  }

  /** « Enregistrer ({n}) » : ce qui est enregistré et ce qui ne l'est pas se disent dans la même note ; la raison reste sur sa ligne. */
  async function save() {
    const asked = list,
      r = await saveDrafts(ctx, asked.map(x => x.id));
    refused.clear();
    for (const x of r.refused) {
      const d = asked.find(y => y.id === x.id);
      if (d) refused.set(seal(d), refusalText(t, x));
    }
    if (r.error) fail(r.error, r.detail);
    const text = savedText(t, r.saved.length, r.refused.length);
    if (text) ctx.notify(text, r.refused.length ? 'warn' : 'ok', r.undo ? undo(r.undo) : {
      at: 'gesture'
    });
  }

  return {
    load,
    all: () => list,
    of: id => list.filter(x => x.mission.id === id).map(x => x.value.pilot),
    html: () => list.length ? `<section class="cq" data-drafts><h3>${esc(t(TX.title, { n: list.length }))}</h3><p class="cq-cut">${esc(t(TX.cut))}</p>${unread.length ? `<p class="cq-s cq-u" data-unread>${esc(unreadText(t, unread))}</p>` : ''}<ul class="cq-l">${list.map(rowHtml).join('')}</ul><button type="button" class="primary" data-do="draft-save">${esc(t(TX.save, { n: list.length }))}</button></section>` : '',
    act(b) {
      const what = b.dataset.do;
      if (what !== 'draft-drop' && what !== 'draft-save') return false;
      if (busy) return true; // un second toucher pendant l'écriture
      busy = true;
      (what === 'draft-drop' ? drop(b.dataset.id) : save()).catch(() => fail('write')).finally(() => {
        busy = false;
        changed();
      });
      return true;
    }
  };
}
