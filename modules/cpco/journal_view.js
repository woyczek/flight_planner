// V3 cpco — la vue « Journal » des affectations (#cpco?view=journal ; SOG-0826, lot L5), en LECTURE SEULE : qui a affecté ou retiré
// quel pilote, sur quelle mission, quand, et par quel poste, la plus récente d'abord.
//
// L'écran, le même au téléphone et en large : sous le titre de chaque jour (« Mercredi 23 déc. », les mots de la Semaine), une ligne
// par affectation — son heure en UTC (« 15:42Z »), la phrase (« GHI a affecté STU à X-905A », « GHI a retiré JKL de X-905A (affecté par
// ABC) », « ABC a confié le convoyage de X-901A à DEF »), puis le détail (objet, indicatif, « pour GHI » et la route d'un convoyage,
// décollage avec son jour ou l'heure où l'astreinte est prête, aéronef). La phrase est un texte continu ; le numéro de la mission n'y
// paraît qu'UNE fois et EST le lien vers sa fiche (#missions?open=<id>), dans la forme de lien du cadre (un <a> nu : la couleur
// --sog-link de frame/design/primitives.css), sans pastille (retouches de l'ergonome, 24/12). Une date illisible : en dernier, sous
// « Sans date ». PAGE lignes d'un coup, puis « Voir les {n} suivantes ». Une ligne d'état neutre dit la coupe : le journal dit la
// dernière action.
//
// Lit : missions/affectations.json (l'index de Missions, relu ligne à ligne par journal.js, lui-même par lineOf de Missions). N'écrit
// rien. Tout texte du fichier passe par esc.
import * as J from './journal.js'; // le calcul du journal
import {
  chipOf
} from './week.js'; // l'adresse de la fiche d'une mission, celle de la Semaine
import {
  TX as DTX
} from './dispos_view.js'; // les mots déjà écrits pour « Mes disponibilités » : les jours, les mois
import {
  TX as WTX
} from './week_view.js'; // les mots déjà écrits pour la « Semaine » : le jour en toutes lettres, décollage, astreinte, la fiche
import {
  ASSIGNMENTS,
  loadIndex,
  NOTE_BAD,
  TX as RTX
} from './register.js'; // l'index des affectations : lu, absent ou illisible
import {
  fmtZ
} from '../../frame/lib/time.js'; // les heures de la suite : « 18:30Z »
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne change ni le défilement ni le champ en cours (frame/INTEGRATION.md § 6)
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition

/** Échappe un texte pour du HTML. */
const esc = globalThis.FrameEsc;

/** Les textes de l'écran, [fr, en, de, es] (le « : » français prend son espace fine par ctx.t). {b} : le poste qui a fait l'action ; {p} :
 *  le pilote ; {m} : la mission (le lien vers sa fiche). */
export const TX = {
  tab: ['Journal', 'Journal', 'Protokoll', 'Diario'], // le mot de « Journal » de Données (modules/data/texts.js)
  assigned: ['{b} a affecté {p} à {m}', '{b} assigned {p} to {m}', '{b} hat {p} {m} zugewiesen', '{b} asignó a {p} a {m}'],
  withdrawn: ['{b} a retiré {p} de {m}', '{b} withdrew {p} from {m}', '{b} hat {p} aus {m} entfernt', '{b} retiró a {p} de {m}'],
  // le convoyage : le verbe de la V2 (shared/assignments.js logText, « confie le convoyage de {m} à {p} »), au passé
  ferryAssigned: ['{b} a confié le convoyage de {m} à {p}', '{b} gave the ferry of {m} to {p}',
    '{b} hat die Überführung für {m} an {p} übertragen', '{b} confió el traslado de {m} a {p}'
  ],
  ferryWithdrawn: ['{b} a retiré {p} du convoyage de {m}', '{b} withdrew {p} from the ferry of {m}',
    '{b} hat {p} von der Überführung für {m} entfernt', '{b} retiró a {p} del traslado de {m}'
  ],
  // SOG-1016 : une affectation rouverte et modifiée
  changed: ['{b} a modifié l’affectation de {p} à {m}', '{b} changed the assignment of {p} to {m}',
    '{b} hat die Zuweisung von {p} zu {m} geändert', '{b} modificó la asignación de {p} a {m}'
  ],
  ferryChanged: ['{b} a modifié le convoyage de {m} confié à {p}', '{b} changed the ferry of {m} given to {p}',
    '{b} hat die an {p} übertragene Überführung für {m} geändert', '{b} modificó el traslado de {m} confiado a {p}'
  ],
  assignedBy: ['(affecté par {a})', '(assigned by {a})', '(zugewiesen von {a})', '(asignado por {a})'],
  forPilot: ['pour {p}', 'for {p}', 'für {p}', 'para {p}'], // le mot de la V2 (logText, « pour {x} »)
  noDate: ['Sans date', 'No date', 'Ohne Datum', 'Sin fecha'],
  empty: ['Aucune affectation enregistrée.', 'No assignment recorded.', 'Keine Zuweisung erfasst.', 'Ninguna asignación registrada.'],
  // la coupe, dite en une ligne d'état : missions/affectations.json garde l'état courant de chaque ligne, pas son historique
  cut: ['Seule la dernière action de chaque affectation paraît.', 'Only the latest action of each assignment is shown.',
    'Nur die letzte Aktion jeder Zuweisung erscheint.', 'Solo aparece la última acción de cada asignación.'
  ],
  // des ACTIONS qui suivent : le féminin en français et en espagnol (retouche de l'ergonome, 24/12)
  more: ['Voir les {n} suivantes', 'Show the next {n}', 'Die nächsten {n} zeigen', 'Ver las {n} siguientes']
};

/** Le style de l'écran, porté par le module : les jetons du design, des cibles de 44 px. La liste d'un jour et sa légende sont celles de
 *  la Semaine (cw-list, cw-h3 : mêmes règles) ; le lien de la mission est celui du cadre (ici, il ne se coupe pas au trait d'union). L'action se lit dans la phrase ; le filet de
 *  gauche la redit (une couleur jamais seule). « À affecter » dessine sa liste avec les mêmes règles (todo_view.js). */
export const STYLE = `
.cj{display:flex;flex-direction:column;gap:var(--sog-gap,12px);max-width:760px;margin-bottom:var(--sog-gap,12px)}
.cj-day{display:flex;flex-direction:column;gap:6px}
.cw-h3{margin:0;font-size:1em}
.cw-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;background:var(--sog-surface);border:1px solid var(--sog-border);border-radius:var(--sog-radius)}
.cj-row+.cj-row{border-top:1px solid var(--sog-border)}
.cj-row{display:grid;grid-template-columns:3.6em minmax(0,1fr);column-gap:10px;align-items:start;padding:8px 12px;min-height:44px;box-sizing:border-box;border-left:4px solid var(--sog-ok)}
.cj-row[data-act=withdrawn]{border-left-color:var(--sog-muted)}
.cj-t{font-variant-numeric:tabular-nums;font-weight:700}
.cj-b{min-width:0;display:flex;flex-direction:column;gap:2px}
.cj-s{margin:0;line-height:1.5;overflow-wrap:anywhere}
.cj-s .cj-by{color:var(--sog-muted)}
.cj-ab,.cj-s a{white-space:nowrap}
.cj-d{margin:0;font-size:.85em;color:var(--sog-muted);overflow-wrap:anywhere}
.cj-msg{margin:0;color:var(--sog-muted)}
.cj-cut{font-size:.85em}
.cj-more{align-self:flex-start;min-height:44px}
`;

/** Les mots d'un instant, dans la langue de l'écran (ceux de « Mes disponibilités ») : day(ms) « jeu. 24 déc. », short(ms) « jeu. 24 »,
 *  when(ms) « jeu. 24 déc. 19:00Z », qui ne se coupe jamais ; li() : l'indice de la langue. Pour le Journal et « À affecter » (todo_view.js). */
export function dateWords(ctx) {
  const li = () => Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(ctx.t(['fr', 'en', 'de', 'es']))),
    day = ms => ctx.t(DTX.dayDateMonth, {
      w: DTX.dayInline[dow(ms)][li()],
      d: new Date(ms).getUTCDate(),
      m: DTX.months[new Date(ms).getUTCMonth()][li()]
    });
  return {
    li,
    day,
    short: ms => ctx.t(DTX.dayDate, {
      w: DTX.dayInline[dow(ms)][li()],
      d: new Date(ms).getUTCDate()
    }),
    when: ms => `${day(ms)} ${fmtZ(ms)}`.replace(/ /g, '\u00a0')
  };
}
/** Le jour de la semaine (0 lundi … 6 dimanche) d'un instant UTC. */
const dow = ms => (new Date(ms).getUTCDay() + 6) % 7;

/** La vue « Journal » montée dans el : { start(), stop() } ; start lit puis dessine, stop arrête l'observateur et les écouteurs.
 *  title : le titre du module ([fr, en, de, es], celui de meta.js), le h1 de la page. */
export function createJournalView(el, ctx, {
  title
} = {}) {
  const s = {
    alive: true,
    list: [], // le journal (journal.js journalOf)
    shown: J.PAGE, // les lignes montrées
    loaded: false,
    bad: false, // l'index ne se lit pas
    seq: 0, // la lecture en cours : une lecture plus ancienne qui finit après ne dessine rien
    stops: []
  };
  const t = (row, v) => ctx.t(row, v),
    lang = () => t(['fr', 'en', 'de', 'es']), // la langue de l'écran
    li = () => Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang()));

  // ---------------------------------------------------------------- la lecture

  /** Lit l'index des affectations ; un index illisible se dit, jamais « Aucune affectation enregistrée. ». */
  async function load() {
    const seq = ++s.seq,
      index = await loadIndex(ctx.data);
    if (!s.alive || seq !== s.seq) return false;
    s.bad = !index;
    if (s.bad) ctx.notify(t(RTX.badIndex), 'err', NOTE_BAD);
    s.list = J.journalOf(index?.doc);
    s.loaded = true;
    return true;
  }

  /** Relit puis redessine. */
  async function reload() {
    if (await load()) draw();
  }

  // ---------------------------------------------------------------- les mots

  const {
    when
  } = dateWords(ctx);
  /** « Mercredi 23 déc. » (les mots de la Semaine), l'année en plus quand ce n'est pas celle d'aujourd'hui. */
  function dayLong(ms) {
    const d = new Date(ms),
      txt = t(WTX.dayLongDate, {
        w: WTX.dayLong[dow(ms)][li()],
        d: d.getUTCDate(),
        m: DTX.months[d.getUTCMonth()][li()]
      });
    return d.getUTCFullYear() === new Date().getUTCFullYear() ? txt : `${txt} ${d.getUTCFullYear()}`;
  }
  /** Le jour UTC d'un instant, « 2026-12-23 » (la clé d'un groupe) ; '' pour une date illisible. */
  const dayKey = ms => ms === null ? '' : new Date(ms).toISOString().slice(0, 10);

  /** Le numéro de la mission, le lien vers sa fiche, dans la forme de lien du cadre (un <a> nu, sans classe). */
  function missionLink(e) {
    const c = chipOf({
      mission: e.mission,
      at: null
    });
    return `<a href="${esc(c.href)}" title="${esc(t(WTX.openMission, { m: c.id }))}">${esc(c.id)}</a>`;
  }

  /** La phrase d'une ligne : le modèle de la langue, chaque {x} remplacé par son morceau DÉJÀ échappé (le poste, le pilote, la
   *  mission, son lien), le reste du modèle échappé ; « (affecté par ABC) » après une ligne retirée ou modifiée qui le dit. Un poste illisible :
   *  « ? », comme la V2. */
  function sentence(e) {
    const ferry = e.role === 'convoyage',
      row = e.action === 'withdrawn' ? ferry ? TX.ferryWithdrawn : TX.withdrawn : e.changed ? ferry ? TX.ferryChanged : TX.changed : ferry ?
      TX.ferryAssigned : TX.assigned,
      parts = {
        b: `<span class="cj-by">${esc(e.by || '?')}</span>`,
        p: `<b>${esc(e.pilot)}</b>`,
        m: missionLink(e)
      },
      html = t(row).split(/(\{[bpm]\})/).map(x => /^\{[bpm]\}$/.test(x) ? parts[x[1]] : esc(x)).join('');
    return e.assignedBy ? `${html} <span class="cj-ab">${esc(t(TX.assignedBy, { a: e.assignedBy }))}</span>` : html; // « (affecté par ABC) » d'un tenant
  }

  /** Le détail d'une ligne : objet, indicatif, « pour GHI » et la route d'un convoyage, décollage (avec son jour) ou l'astreinte prête,
   *  aéronef ; ce qui n'est pas lu n'est pas dit. */
  function detail(e) {
    const bits = [e.title, e.callsign];
    if (e.role === 'convoyage') {
      if (e.forPilot) bits.push(t(TX.forPilot, {
        p: e.forPilot
      }));
      if (e.departure && e.destination) bits.push(`${e.departure}\u00a0→\u00a0${e.destination}`); // la route ne se coupe jamais
    }
    if (e.takeoff !== null) bits.push(t(WTX.takeoff, {
      h: when(e.takeoff)
    }));
    else if (e.readyAt !== null) bits.push(t(WTX.standby, {
      h: when(e.readyAt)
    }));
    bits.push([e.type, e.registration].filter(Boolean).join(' '));
    return bits.filter(Boolean).join(' · ');
  }

  // ---------------------------------------------------------------- le dessin

  /** Une ligne du journal : l'heure, la phrase, le détail. */
  function rowHtml(e) {
    const d = detail(e);
    return `<li class="cj-row" data-key="${esc(e.key)}" data-act="${e.action}"><span class="cj-t">${e.at === null ? '' : esc(fmtZ(e.at))}</span><div class="cj-b"><p class="cj-s">${sentence(e)}</p>${d ? `<p class="cj-d">${esc(d)}</p>` : ''}</div></li>`;
  }

  /** Les lignes montrées, par jour (la plus récente d'abord), puis « Voir les {n} suivants » s'il en reste. */
  function listHtml() {
    const shown = s.list.slice(0, s.shown),
      groups = [];
    for (const e of shown) {
      const k = dayKey(e.at);
      if (groups.at(-1)?.k !== k) groups.push({
        k,
        at: e.at,
        rows: []
      });
      groups.at(-1).rows.push(e);
    }
    const rest = s.list.length - shown.length;
    return groups.map(g => `<section class="cj-day" data-day="${esc(g.k)}"><h3 class="cw-h3">${esc(g.k ? dayLong(g.at) : t(TX.noDate))}</h3><ul class="cw-list">${g.rows.map(rowHtml).join('')}</ul></section>`).join('') +
      (rest > 0 ? `<button type="button" class="cj-more" data-more data-do="more">${esc(t(TX.more, { n: Math.min(rest, J.PAGE) }))}</button>` : '');
  }

  /** L'écran entier : le titre, la ligne de la coupe, le journal (ou sa phrase vide). */
  function html() {
    const body = !s.loaded ? '' : s.bad ? `<p class="cj-msg cj-cut" data-unread>${esc(t(RTX.noList))}</p>` : s.list.length ? listHtml() : `<p class="cj-msg" data-empty-msg>${esc(t(TX.empty))}</p>`;
    return `<style>${STYLE}</style><h1${ctx.titled ? ' class="f-sr"' : ''}>${esc(t(title))}</h1>
      <section class="cj" data-view="journal"${s.loaded ? ' data-loaded' : ''}><h2 class="f-sr">${esc(t(TX.tab))}</h2>
      ${s.loaded && !s.bad ? `<p class="cj-msg cj-cut" data-cut>${esc(t(TX.cut))}</p>` : ''}${body}</section>`; // rien avant la première lecture
  }

  /** Dessine l'écran (défilement et champ en cours gardés). */
  function draw() {
    if (!s.alive) return;
    keepScroll(el, () => {
      el.innerHTML = html();
    });
  }

  // ---------------------------------------------------------------- les gestes

  /** « Voir les {n} suivants » ; un lien de mission suit son adresse (le cadre ouvre la fiche). */
  function onClick(e) {
    const b = e.target.closest('[data-do=more]');
    if (!b || !el.contains(b)) return;
    s.shown += J.PAGE;
    draw();
  }

  /** Le titre suit l'en-tête du téléphone (ctx.titled). */
  const onTitled = () => el.querySelector(':scope > h1')?.classList.toggle('f-sr', !!ctx.titled);

  return {
    /** Lit, dessine, puis suit les écritures de l'index des affectations. */
    async start() {
      el.addEventListener('click', onClick);
      window.addEventListener('frame-titled', onTitled);
      await load();
      if (!s.alive) return;
      draw();
      const stop = ctx.data.watch(ASSIGNMENTS, () => void reload());
      if (typeof stop === 'function') s.stops.push(stop);
    },
    /** Arrête tout ; une lecture encore en cours ne dessine plus rien. */
    stop() {
      s.alive = false;
      s.stops.forEach(f => f());
      s.stops = [];
      el.removeEventListener('click', onClick);
      window.removeEventListener('frame-titled', onTitled);
    }
  };
}
