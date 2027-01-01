// V3 cpco — la vue « À affecter » (#cpco?view=todo ; SOG-0826, E4 des écarts V2 → V3, maquette validée par l'ergonome le 23/12) :
// les missions du registre auxquelles aucun pilote n'est affecté.
//
// L'écran, le même au téléphone et en large (760 px au plus, la liste du Journal) : une ligne qui dit ce qui paraît, puis une ligne par
// mission — sa pastille (celle de la Semaine, qui mène à sa fiche), son titre, son type et sa route au registre, et « Affecter… », qui
// ouvre LE formulaire de Missions sur cette mission, sans pilote (todo.js assignFormHref). Une mission dont on a retiré le pilote vient
// d'abord, avec la phrase du Journal et son décollage d'alors, en encre ordinaire ; s'il est encore à venir, le formulaire le garde. PAGE lignes d'un
// coup, puis « Voir les {n} suivantes ». Rien à affecter, ou pas de registre : une phrase et « Registre des missions ».
//
// Venu d'une plage de « Libres ensemble » (&slot= dans l'adresse, SOG-1015) : en tête, « Pour mer. 23, 18–20Z », les pilotes libres sur
// toute la plage, lus à l'instant, et « ‹ Semaine », qui la rouvre. Il ne filtre rien ; « Affecter… » donne alors l'heure de la plage.
//
// Les affectations préparées sans être enregistrées (SOG-1016) sont en tête, « Brouillons ({n}) », avec leurs états et « Enregistrer ({n}) » :
// la seule liste de l'application (drafts_view.js) ; la ligne d'une mission nomme ses pilotes en brouillon, et reste dans la liste.
//
// Lit : missions/mission_registry.yaml (register.js) et missions/affectations.json (journal.js). Les affectations s'écrivent par Missions
// (assign_drafts.js). Avec une plage, aussi les disponibilités de sa semaine (week_read.js). Un fichier illisible : une notification, une ligne discrète qui reste, et rien n'est listé (on ne sait pas qui est
// affecté). Tout texte passe par esc.
import * as O from './todo.js'; // les missions à affecter et leur ordre
import {
  REGISTRY,
  ASSIGNMENTS,
  loadRegister,
  loadIndex,
  NOTE_BAD,
  TX as RTX
} from './register.js'; // le registre des missions, lu comme Missions le lit, et l'index : lu, absent ou illisible
import {
  PAGE
} from './journal.js'; // les lignes montrées d'un coup
import {
  chipOf,
  occupationsOfWeek
} from './week.js'; // l'adresse de la fiche d'une mission, celle de la Semaine ; ce qui occupe chacun une semaine
import {
  TX as WTX,
  PILL_STYLE
} from './week_view.js'; // la pastille d'une mission, et les mots déjà écrits : décollage, astreinte, le registre
import {
  TX as JTX,
  STYLE as LIST_STYLE,
  dateWords
} from './journal_view.js'; // la liste du Journal, sa phrase « GHI a retiré JKL de X-906A », les mots d'une date
import {
  PREFIX,
  CONFIG,
  loadWeek
} from './week_read.js'; // la semaine de la compagnie, quand on vient d'une plage commune
import * as G from './together.js'; // « Libres ensemble » (SOG-1015) : la plage de l'adresse, qui y est libre
import {
  STYLE as GSTYLE,
  createTogether
} from './together_view.js'; // le bandeau « Pour mer. 23, 18–20Z »
import {
  DRAFTS,
  STYLE as QSTYLE,
  TX as QTX,
  createDrafts
} from './drafts_view.js'; // les affectations en brouillon et « Enregistrer »
import * as D from './dispos.js'; // la semaine d'un jour
import {
  fmtZ
} from '../../frame/lib/time.js'; // les heures de la suite : « 18:30Z »
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne change ni le défilement ni le champ en cours (frame/INTEGRATION.md § 6)
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition

/** Échappe un texte pour du HTML. */
const esc = globalThis.FrameEsc;

/** Les textes de l'écran, [fr, en, de, es]. */
export const TX = {
  tab: ['À affecter', 'To assign', 'Zuzuweisen', 'Por asignar'],
  cut: ['Les missions du registre auxquelles aucun pilote n’est affecté.', 'The missions of the register no pilot is assigned to.',
    'Die Missionen des Registers, denen kein Pilot zugewiesen ist.', 'Las misiones del registro sin ningún piloto asignado.'
  ],
  empty: ['Aucune mission à affecter.', 'No mission to assign.', 'Keine Mission zuzuweisen.', 'Ninguna misión por asignar.'],
  assign: ['Affecter…', 'Assign…', 'Zuweisen…', 'Asignar…'], // le bouton de la fiche (modules/missions/assign_view.js)
  register: ['Registre des missions', 'Mission registry', 'Missionsregister', 'Registro de misiones'] // l'écran de Missions
};

/** Le style propre à cette vue ; la liste est celle du Journal, la pastille celle de la Semaine. */
const STYLE = `${LIST_STYLE}${PILL_STYLE}${GSTYLE}${QSTYLE}
.ct-row{display:flex;align-items:center;gap:10px;padding:8px 12px;min-height:44px;box-sizing:border-box;border-left:4px solid var(--sog-border)}
.ct-row+.ct-row{border-top:1px solid var(--sog-border)}
.ct-row[data-act=withdrawn]{border-left-color:var(--sog-muted)}
.ct-row .cj-b{flex:1}
.ct-id{white-space:nowrap}
.ct-row .f-btn{flex:none;min-height:44px}
.ct-exit{align-self:flex-start;min-height:44px}
`;

/** La vue « À affecter » montée dans el : { start(), stop() } ; start lit puis dessine, stop arrête les observateurs et les écouteurs.
 *  title : le titre du module ([fr, en, de, es], celui de meta.js), le h1 de la page. */
export function createTodoView(el, ctx, {
  title
} = {}) {
  const s = {
    alive: true,
    reg: null, // le registre lu (register.js), null tant qu'il ne l'est pas ; gardé tant qu'il n'est pas réécrit
    list: [], // les missions à affecter (todo.js)
    shown: PAGE, // les lignes montrées
    why: null, // pourquoi il n'y a pas de liste (un des deux fichiers ne se lit pas) ; null : la liste, même vide, dit vrai
    slot: G.slotOf(ctx.query?.slot), // la plage commune pour laquelle on affecte (voir l'en-tête), ou null
    crew: [], // ses pilotes
    unread: [], // ceux dont le fichier de cette semaine ne se lit pas
    loaded: false,
    seq: 0, // la lecture en cours : une lecture plus ancienne qui finit après ne dessine rien
    stops: []
  };
  const t = (row, v) => ctx.t(row, v),
    {
      day,
      short,
      li
    } = dateWords(ctx),
    together = createTogether({
      t,
      li,
      dayText: short,
      cats: () => D.DEFAULT_CATEGORIES // le bandeau n'écrit aucune catégorie
    }),
    drafts = createDrafts(ctx, {
      t,
      dayText: short,
      changed: () => void reload()
    }),
    // « lun. 21 déc. 19:00Z » : à 390, seule l'heure peut passer à la ligne
    when = ms => `${day(ms).replace(/ /g, '\u00a0')} ${fmtZ(ms)}`;

  // ---------------------------------------------------------------- la lecture

  /** Lit le registre (une fois ; de nouveau après une écriture) et l'index des affectations ; un fichier illisible se dit. */
  async function load() {
    const seq = ++s.seq,
      bad = (tx, why = tx) => {
        s.why = why;
        s.list = [];
        ctx.notify(t(tx), 'err', NOTE_BAD);
      },
      [reg, index] = await Promise.all([
        s.reg || Promise.resolve().then(() => loadRegister(ctx.data)).catch(() => null),
        loadIndex(ctx.data)
      ]);
    if (!s.alive || seq !== s.seq) return false;
    s.reg = reg;
    s.loaded = true;
    if (!reg) return bad(WTX.regUnreadable), true;
    let list = null;
    try {
      if (index) list = O.unassignedOf(reg.doc, index.doc);
    } catch {
      return bad(WTX.regUnreadable), true; // un registre dont une ligne casse le lecteur
    }
    if (!list) return bad(RTX.badIndex, RTX.noList), true;
    s.list = list;
    s.why = null;
    return true;
  }

  /** Les pilotes libres sur toute la plage, à l'instant ; personne quand on ne sait pas qui est pris (l'index ne se lit pas). */
  async function loadCrew() {
    if (!s.slot) return;
    const week = D.isoWeek(s.slot.a),
      read = await loadWeek(ctx.data, week);
    s.unread = read.unread;
    s.crew = read.index ? G.crewOf({
      models: read.models,
      occupied: occupationsOfWeek(read.index.doc, week),
      cats: read.cats
    }, s.slot.a, s.slot.b) : [];
  }

  /** Relit puis redessine. */
  async function reload() {
    const [ok] = await Promise.all([load(), loadCrew(), drafts.load()]);
    if (ok) draw();
  }

  // ---------------------------------------------------------------- le dessin

  /** « GHI a retiré JKL de X-906A · décollage lun. 21 déc. 19:00Z » : la phrase du Journal, puis l'heure d'alors quand elle est lue. */
  function goneText(e) {
    const at = e.takeoff !== null ? t(WTX.takeoff, {
      h: when(e.takeoff)
    }) : e.readyAt !== null ? t(WTX.standby, {
      h: when(e.readyAt)
    }) : '';
    return [t(JTX.withdrawn, {
      b: e.by || '?',
      p: e.pilot,
      m: e.mission
    }), at].filter(Boolean).join('\u00a0· '); // le point reste avec la phrase, jamais en tête de ligne
  }

  /** Une ligne (l'identifiant, de la forme MISSION_ID, ne se coupe pas à son trait d'union) : la pastille, le titre et le détail du registre, la phrase d'une mission retirée, « Affecter… ». */
  function rowHtml(m) {
    const c = chipOf({
        mission: m.id,
        at: null
      }),
      d = [m.types.join(', '), m.to ? `${m.from}\u00a0→\u00a0${m.to}` : m.from].filter(Boolean).join(' · '),
      go = t(TX.assign),
      held = drafts.of(m.id);
    return `<li class="ct-row" data-mission="${esc(m.id)}" data-act="${m.withdrawn ? 'withdrawn' : 'todo'}"><a class="cw-m" href="${esc(c.href)}" title="${esc(t(WTX.openMission, { m: m.id }))}">${esc(m.id)}</a><div class="cj-b"><p class="cj-s">${esc(m.title)}</p>${d ? `<p class="cj-d">${esc(d)}</p>` : ''}${m.withdrawn ? `<p class="cj-d" data-gone>${esc(goneText(m.withdrawn)).replace(m.id, `<span class="ct-id">${m.id}</span>`)}</p>` : ''}${held.length ? `<p class="cj-d" data-held>${esc(t(QTX.onRow, { p: held.join(', ') }))}</p>` : ''}</div><a class="f-btn" data-assign href="${esc(O.assignFormHref(m, Date.now(), s.slot ? G.slotAt(s.slot) : ''))}" aria-label="${esc(`${go} ${m.id}`)}">${esc(go)}</a></li>`;
  }

  /** Ce que la vue dit sous ses onglets : la liste, ou une phrase et la sortie vers le registre ; rien d'affirmé sans les deux fichiers. */
  function bodyHtml() {
    if (!s.loaded) return `<p class="cj-msg" data-reg-wait>${esc(t(WTX.regWait))}</p>`;
    const rest = s.list.length - s.shown,
      none = s.reg?.state === 'missing' ? WTX.regNone : TX.empty;
    if (s.list.length) return `<p class="cj-msg cj-cut" data-cut>${esc(t(TX.cut))}</p><ul class="cw-list">${s.list.slice(0, s.shown).map(rowHtml).join('')}</ul>${rest > 0 ? `<button type="button" class="cj-more" data-do="more">${esc(t(JTX.more, { n: Math.min(rest, PAGE) }))}</button>` : ''}`;
    return `${s.why ? `<p class="cj-msg cj-cut" data-unread>${esc(t(s.why))}</p>` : `<p class="cj-msg" data-empty-msg>${esc(t(none))}</p>`}<a class="f-btn ct-exit" data-register href="#missions?view=registry">${esc(t(TX.register))}</a>`;
  }

  /** Dessine l'écran (défilement et champ en cours gardés). */
  function draw() {
    if (!s.alive) return;
    keepScroll(el, () => {
      el.innerHTML = `<style>${STYLE}</style><h1${ctx.titled ? ' class="f-sr"' : ''}>${esc(t(title))}</h1>
      <section class="cj" data-view="todo"${s.loaded ? ' data-loaded' : ''}><h2 class="f-sr">${esc(t(TX.tab))}</h2>${s.slot && s.loaded ? together.banner(s.slot, s.crew, t(WTX.tab), s.unread) : ''}${s.loaded ? drafts.html(s.unread) : ''}${bodyHtml()}</section>`;
    });
  }

  // ---------------------------------------------------------------- les gestes

  /** « Voir les {n} suivantes », les gestes des brouillons ; les liens suivent leur adresse. */
  function onClick(e) {
    const b = e.target.closest('[data-do]');
    if (!b || !el.contains(b) || drafts.act(b) || b.dataset.do !== 'more') return;
    s.shown += PAGE;
    draw();
  }

  /** Le titre suit l'en-tête du téléphone (ctx.titled). */
  const onTitled = () => el.querySelector(':scope > h1')?.classList.toggle('f-sr', !!ctx.titled);

  return {
    /** Dit la lecture, lit, dessine, puis suit les écritures : une affectation (de cet appareil ou d'un autre), le registre. */
    async start() {
      el.addEventListener('click', onClick);
      window.addEventListener('frame-titled', onTitled);
      draw();
      await reload();
      if (!s.alive) return;
      for (const [p, f] of [
          [ASSIGNMENTS, () => {}],
          [DRAFTS, () => {}],
          [REGISTRY, () => {
            s.reg = null;
          }],
          ...(s.slot ? [
            [PREFIX, () => {}],
            [CONFIG, () => {}]
          ] : [])
        ]) {
        const stop = ctx.data.watch(p, () => {
          f();
          void reload();
        });
        if (typeof stop === 'function') s.stops.push(stop);
      }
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
