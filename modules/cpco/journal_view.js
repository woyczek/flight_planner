// V3 cpco — la vue « Journal » des affectations (#cpco?view=journal ; SOG-0826, lot L5), en LECTURE SEULE : qui a affecté ou retiré
// quel pilote, sur quelle mission, quand, et par quel poste, la plus récente d'abord.
//
// L'écran, le même au téléphone et en large : sous le titre de chaque jour (« Mercredi 23 déc. », les mots de la Semaine), une ligne
// par affectation — son heure en UTC (« 15:42Z »), la phrase (« GHI a affecté STU à X-905A », « GHI a retiré JKL de X-905A (affecté par
// ABC) », « ABC a confié le convoyage de X-901A à DEF »), puis le détail (objet, indicatif, « pour GHI » et la route d'un convoyage,
// décollage avec son jour ou l'heure où l'astreinte est prête, aéronef). La phrase est un texte continu, la mission en gras comme les
// trigrammes ; la pastille de la Semaine, le lien vers sa fiche (#missions?open=<id>), est HORS de la phrase : à droite de la ligne, ou
// sous le détail quand la place manque (moins de 520 px de large, requête de conteneur ; retouche de l'ergonome, 24/12). Une date illisible : en dernier, sous « Sans date ». PAGE lignes d'un coup, puis « Voir les {n}
// suivants ». Une ligne d'état neutre dit la coupe : le fichier ne garde que l'état courant de chaque ligne, le journal en dit la
// dernière action.
//
// Lit : missions/affectations.json (l'index de Missions, relu ligne à ligne par journal.js, lui-même par lineOf de Missions). N'écrit
// rien. Tout texte du fichier passe par esc.
import * as J from './journal.js'; // le calcul du journal
import {
  chipOf
} from './week.js'; // la pastille d'une mission : l'adresse de sa fiche, celle de la Semaine
import {
  TX as DTX
} from './dispos_view.js'; // les mots déjà écrits pour « Mes disponibilités » : les jours, les mois
import {
  TX as WTX
} from './week_view.js'; // les mots déjà écrits pour la « Semaine » : le jour en toutes lettres, décollage, astreinte, la fiche
import {
  fmtZ
} from '../../frame/lib/time.js'; // les heures de la suite : « 18:30Z »
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne change ni le défilement ni le champ en cours (frame/INTEGRATION.md § 6)
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition

/** Échappe un texte pour du HTML. */
const esc = globalThis.FrameEsc;

const ASSIGNMENTS = 'missions/affectations.json';

/** Les textes de l'écran, [fr, en, de, es] (le « : » français prend son espace fine par ctx.t). {b} : le poste qui a fait l'action ; {p} :
 *  le pilote ; {m} : la mission (sa pastille). */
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
  assignedBy: ['(affecté par {a})', '(assigned by {a})', '(zugewiesen von {a})', '(asignado por {a})'],
  forPilot: ['pour {p}', 'for {p}', 'für {p}', 'para {p}'], // le mot de la V2 (logText, « pour {x} »)
  noDate: ['Sans date', 'No date', 'Ohne Datum', 'Sin fecha'],
  empty: ['Aucune affectation enregistrée.', 'No assignment recorded.', 'Keine Zuweisung erfasst.', 'Ninguna asignación registrada.'],
  // la coupe, dite en une ligne d'état : missions/affectations.json garde l'état courant de chaque ligne, pas son historique
  cut: ['Seule la dernière action de chaque affectation paraît : le fichier des affectations ne garde pas les précédentes.',
    'Only the latest action of each assignment is shown: the assignments file does not keep the earlier ones.',
    'Nur die letzte Aktion jeder Zuweisung erscheint: Die Datei der Zuweisungen behält die früheren nicht.',
    'Solo aparece la última acción de cada asignación: el archivo de asignaciones no guarda las anteriores.'
  ],
  more: ['Voir les {n} suivants', 'Show the next {n}', 'Die nächsten {n} zeigen',
    'Ver los {n} siguientes'
  ] // le mot de Signaler (frame/help/signaler.js)
};

/** Le style de l'écran, porté par le module : les jetons du design, des cibles de 44 px. La liste d'un jour et sa légende sont celles de
 *  la Semaine (cw-list, cw-h3 : mêmes règles) ; la pastille de la mission aussi (a.cw-m). L'action se lit dans la phrase ; le filet de
 *  gauche la redit (une couleur jamais seule). */
const STYLE = `
.cj{display:flex;flex-direction:column;gap:var(--sog-gap,12px);max-width:760px}
.cj-day{display:flex;flex-direction:column;gap:6px}
.cw-h3{margin:0;font-size:1em}
.cw-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;background:var(--sog-surface);border:1px solid var(--sog-border);border-radius:var(--sog-radius)}
.cj-row+.cj-row{border-top:1px solid var(--sog-border)}
.cj{container-type:inline-size}
.cj-row{display:grid;grid-template-columns:3.6em minmax(0,1fr) auto;column-gap:10px;row-gap:6px;align-items:start;padding:8px 12px;min-height:44px;box-sizing:border-box;border-left:4px solid var(--sog-ok)}
.cj-row[data-act=withdrawn]{border-left-color:var(--sog-muted)}
.cj-t{font-variant-numeric:tabular-nums;font-weight:700}
.cj-b{min-width:0;display:flex;flex-direction:column;gap:2px}
.cj-row>a.cw-m{justify-self:end}
@container (max-width:519px){.cj-row>a.cw-m{grid-column:2;grid-row:2;justify-self:start}}
.cj-s{margin:0;line-height:1.5;overflow-wrap:anywhere}
.cj-s .cj-by{color:var(--sog-muted)}
.cj-ab{white-space:nowrap}
.cj-d{margin:0;font-size:.85em;color:var(--sog-muted);overflow-wrap:anywhere}
a.cw-m{white-space:nowrap;font-size:.85em;font-weight:700;padding:0 8px;border:1px solid var(--sog-border);border-left:4px solid var(--sog-fg);background:var(--sog-surface-2);color:inherit;text-decoration:none;display:inline-flex;align-items:center;min-height:32px;box-sizing:border-box;vertical-align:middle}
.cj-msg{margin:0;color:var(--sog-muted)}
.cj-cut{font-size:.85em}
.cj-more{align-self:flex-start;min-height:44px}
`;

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
    seq: 0, // la lecture en cours : une lecture plus ancienne qui finit après ne dessine rien
    stops: []
  };
  const t = (row, v) => ctx.t(row, v),
    lang = () => t(['fr', 'en', 'de', 'es']), // la langue de l'écran
    li = () => Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang()));

  // ---------------------------------------------------------------- la lecture

  /** Lit l'index des affectations ; une lecture qui échoue donne un journal vide, jamais une exception. */
  async function load() {
    const seq = ++s.seq,
      doc = await Promise.resolve().then(() => ctx.data.get(ASSIGNMENTS)).catch(() => null);
    if (!s.alive || seq !== s.seq) return false;
    s.list = J.journalOf(doc);
    s.loaded = true;
    return true;
  }

  /** Relit puis redessine. */
  async function reload() {
    if (await load()) draw();
  }

  // ---------------------------------------------------------------- les mots

  /** Le jour de la semaine (0 lundi … 6 dimanche) d'un instant UTC. */
  const dow = ms => (new Date(ms).getUTCDay() + 6) % 7;
  /** « jeu. 24 déc. », les mots de « Mes disponibilités ». */
  const dayText = ms => t(DTX.dayDateMonth, {
    w: DTX.dayInline[dow(ms)][li()],
    d: new Date(ms).getUTCDate(),
    m: DTX.months[new Date(ms).getUTCMonth()][li()]
  });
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

  /** La pastille de la mission, un lien vers sa fiche (celle de la Semaine). */
  function missionLink(e) {
    const c = chipOf({
      mission: e.mission,
      at: null
    });
    return `<a class="cw-m" href="${esc(c.href)}" title="${esc(t(WTX.openMission, { m: c.id }))}">${esc(c.id)}</a>`;
  }

  /** La phrase d'une ligne : le modèle de la langue, chaque {x} remplacé par son morceau DÉJÀ échappé (le poste, le pilote, la
   *  mission en gras — jamais sa pastille), le reste du modèle échappé ; « (affecté par ABC) » après une ligne retirée qui le dit. Un poste illisible :
   *  « ? », comme la V2. */
  function sentence(e) {
    const ferry = e.role === 'convoyage',
      row = e.action === 'withdrawn' ? ferry ? TX.ferryWithdrawn : TX.withdrawn : ferry ? TX.ferryAssigned : TX.assigned,
      parts = {
        b: `<span class="cj-by">${esc(e.by || '?')}</span>`,
        p: `<b>${esc(e.pilot)}</b>`,
        m: `<b>${esc(e.mission)}</b>`
      },
      html = t(row).split(/(\{[bpm]\})/).map(x => /^\{[bpm]\}$/.test(x) ? parts[x[1]] : esc(x)).join('');
    return e.assignedBy ? `${html} <span class="cj-ab">${esc(t(TX.assignedBy, { a: e.assignedBy }))}</span>` : html; // « (affecté par ABC) » d'un tenant
  }

  /** Le détail d'une ligne : objet, indicatif, « pour GHI » et la route d'un convoyage, décollage (avec son jour) ou l'astreinte prête,
   *  aéronef ; ce qui n'est pas lu n'est pas dit. */
  function detail(e) {
    const when = ms => `${dayText(ms)} ${fmtZ(ms)}`.replace(/ /g, '\u00a0'), // « jeu. 24 déc. 19:00Z » ne se coupe jamais
      bits = [e.title, e.callsign];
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

  /** Une ligne du journal : l'heure, la phrase et le détail, la pastille de la mission (à droite, ou sous le détail). */
  function rowHtml(e) {
    const d = detail(e);
    return `<li class="cj-row" data-key="${esc(e.key)}" data-act="${e.action}"><span class="cj-t">${e.at === null ? '' : esc(fmtZ(e.at))}</span><div class="cj-b"><p class="cj-s">${sentence(e)}</p>${d ? `<p class="cj-d">${esc(d)}</p>` : ''}</div>${missionLink(e)}</li>`;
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
    const body = !s.loaded ? '' : s.list.length ? listHtml() : `<p class="cj-msg" data-empty-msg>${esc(t(TX.empty))}</p>`;
    return `<style>${STYLE}</style><h1${ctx.titled ? ' class="f-sr"' : ''}>${esc(t(title))}</h1>
      <section class="cj" data-view="journal"${s.loaded ? ' data-loaded' : ''}><h2 class="f-sr">${esc(t(TX.tab))}</h2>
      ${s.loaded ? `<p class="cj-msg cj-cut" data-cut>${esc(t(TX.cut))}</p>` : ''}${body}</section>`; // rien avant la première lecture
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
