// V3 cpco — la frise de « Mes disponibilités » (SOG-1017, lot P3 ; maquette validée par l'ergonome le 01/01/2027) : à partir de 760 px de large et à la
// souris, la semaine en sept colonnes de 24 heures, une plage à sa place et à sa taille. Au téléphone et au doigt : la liste (dispos_view.js).
//
// Gestes : tirer dans le vide (une plage de la catégorie choisie dans la palette ; en travers, la même sur chaque jour traversé), tirer une plage (elle
// se déplace), tirer son début ou sa fin (elle peut passer minuit). Un clic ouvre la feuille : d'une plage, ou d'une plage neuve à ce jour et cette
// heure. Pendant le geste rien n'est écrit, et la semaine dessinée est celle qu'on obtiendrait en lâchant ; Échap, ou revenir d'où l'on est parti,
// abandonne. Au clavier : chaque plage est un bouton, « Ajouter une plage » reste.
//
// createStrip(el, host) → { wide(), html(model), start(), stop(), clicked(event) }
//   wide()        : la place et la souris sont-elles là ? start(redraw) rappelle redraw quand la réponse change ;
//   clicked(e)    : le clic est-il pour la frise (palette, vide, fin d'un tirer) ? L'écran n'en fait alors rien d'autre ;
//   host : { li(), t(row, v), cats(), week(), preview(ranges, held) → { model, placed }, item(range) → les mots d'une plage { day, hours, cat, short },
//            pen() → la catégorie d'office, place(ranges, held) : le geste lâché, openAt(day, min, cat) : la feuille d'une plage neuve }.
import * as D from './dispos.js';
import * as S from './strip.js';
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition

const esc = globalThis.FrameEsc,
  WIDE = 760, // px : la largeur de l'écran à partir de laquelle la semaine est en colonnes (dispos_view.js, la même)
  HOUR = 20, // px d'une heure : les 24 heures tiennent sous l'en-tête d'une fenêtre de 900
  EDGE = 6, // px : la bande d'un bord qui s'étire
  SLACK = 4; // px : en deçà, un appui reste un clic

export const TX = {
  lead: ['Tirez sur la semaine pour poser une plage :', 'Drag on the week to place a slot:',
    'Auf der Woche ziehen, um ein Zeitfenster zu setzen:', 'Arrastre sobre la semana para poner una franja:'
  ],
  group: ['Groupe', 'Group', 'Gruppe', 'Grupo'],
  category: ['Catégorie', 'Category', 'Kategorie', 'Categoría']
};

/** Le style de la frise, porté par la vue. La palette et les jours restent sous l'en-tête quand la page défile. */
export const STRIP_STYLE = `
.cs{order:4;flex-basis:100%;min-width:0;user-select:none}
.cs-top{position:sticky;top:var(--f-head-h,57px);z-index:4;background:var(--sog-bg);padding-top:4px}
.cs-pen{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding-bottom:12px}
.cs-pen>span{color:var(--sog-muted)}
.cs-pen .cp-seg{grid-template-columns:repeat(4,auto)}
.cs-pen .cp-seg button{padding:4px 12px}
.cs-cats{display:flex;flex-wrap:wrap;gap:6px}
.cs-cats button{min-height:44px;border-left:4px solid var(--cp-c)}
.cs-cats button[aria-pressed=true]{font-weight:700;outline:2px solid var(--cp-c);outline-offset:-2px}
.cs-days,.cs-body{display:grid;grid-template-columns:34px repeat(7,minmax(0,1fr));background:var(--sog-surface);border:1px solid var(--sog-border)}
.cs-days{border-radius:var(--sog-radius) var(--sog-radius) 0 0}
.cs-body{border-top:0;border-radius:0 0 var(--sog-radius) var(--sog-radius)}
.cs-days>div{padding:6px 8px;font-weight:700;border-left:1px solid var(--sog-border)}
.cs-days small{font-weight:400;color:var(--sog-muted);margin-left:4px}
.cs-days>div:first-child{border-left:0;padding:6px 0;text-align:center;font-weight:400;font-size:.75em;color:var(--sog-muted)}
.cs-gut{position:relative;font-size:.75em;color:var(--sog-muted)}
.cs-gut i{position:absolute;right:5px;font-style:normal;line-height:1;transform:translateY(-50%)}
.cs-col{position:relative;height:${24 * HOUR}px;border-left:1px solid var(--sog-border);cursor:crosshair;background:repeating-linear-gradient(to bottom,transparent 0 ${2 * HOUR - 1}px,var(--sog-border) ${2 * HOUR - 1}px ${2 * HOUR}px)}
.cs-b{position:absolute;left:3px;right:3px;box-sizing:border-box;width:auto;min-height:0;margin:0;padding:1px 4px;overflow:hidden;display:flex;flex-direction:column;align-items:flex-start;justify-content:flex-start;text-align:left;font-size:.78em;font-weight:400;line-height:1.25;border:1px solid var(--cp-c);border-left-width:4px;border-radius:0;color:inherit;background:var(--sog-surface);cursor:grab}
.cs-b::before{content:"";position:absolute;inset:0;background:var(--cp-c);opacity:.16;pointer-events:none}
.cs-b b,.cs-b span{position:relative;max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex:none}
.cs-b[data-one]{flex-direction:row;gap:4px}
.cs-b[data-one] span{flex:0 1 auto;min-width:0}
.cs-b u{position:absolute;left:0;right:0;height:min(${EDGE}px,25%);cursor:ns-resize;z-index:1}
.cs-b u[data-edge=start]{top:0}
.cs-b u[data-edge=end]{bottom:0}
.cs-b[data-live]{z-index:2;box-shadow:var(--sog-shadow);outline:2px solid var(--cp-c)}
.cs-from{position:absolute;left:3px;right:3px;box-sizing:border-box;border:1px dashed var(--sog-muted);pointer-events:none}
.cs-body[data-drag=new] *{cursor:crosshair}
.cs-body[data-drag=move] *{cursor:grabbing}
.cs-body[data-drag=start] *,.cs-body[data-drag=end] *{cursor:ns-resize}
`;

const two = n => String(n).padStart(2, '0');

export function createStrip(el, host) {
  const s = {
    pen: '', // la catégorie choisie dans la palette ; '' : celle d'office
    drag: null, // le geste en cours : { kind, from, held, cat, x, y, ranges } ; ranges null tant que c'est encore un clic
    dropped: false, // un tirer vient de finir : le clic que le navigateur envoie ensuite n'ouvre rien
    model: null, // la semaine dessinée, hors geste
    room: null,
    redraw: null,
    was: false
  };
  const t = host.t,
    fine = window.matchMedia('(pointer: fine) and (hover: hover)'), // la souris, comme frame/lib/form_factor.js
    pen = () => D.catById(host.cats(), s.pen) && !D.catById(host.cats(), s.pen).retired ? s.pen : host.pen(),
    colour = id => `--cp-c:${D.groupById(D.catById(host.cats(), id)?.group)?.color || 'var(--sog-muted)'}`,
    /** La boîte qui donne sa largeur à l'écran : el lui-même n'en a pas quand le module le pose en « display: contents ». */
    box = () => {
      let x = el;
      while (x && !x.clientWidth) x = x.parentElement;
      return x;
    },
    wide = () => fine.matches && (box()?.clientWidth ?? 0) >= WIDE;

  /** La palette : la phrase du geste, les quatre groupes, les catégories du groupe choisi. */
  function penHtml() {
    const now = pen(),
      group = D.catById(host.cats(), now)?.group;
    return `<div class="cs-pen" data-pen="${esc(now)}"><span>${esc(t(TX.lead))}</span><div class="cp-seg" role="group" aria-label="${esc(t(TX.group))}">${D.GROUPS.map(g =>
      `<button type="button" data-pen-group="${g.id}" aria-pressed="${g.id === group}">${esc(g.label[host.li()])}</button>`).join('')}</div>
      <div class="cs-cats" role="group" aria-label="${esc(t(TX.category))}">${host.cats().filter(c => c.group === group && !c.retired).map(c =>
      `<button type="button" data-pen-cat="${esc(c.id)}" aria-pressed="${c.id === now}" style="${colour(c.id)}" title="${esc(c.label[host.li()] || c.label[0])}">${esc(D.shortLabel(c, host.li()))}</button>`).join('')}</div></div>`;
  }

  /** Une plage : un bouton dans son premier jour (la feuille, au clavier aussi), la suite d'après minuit en simple dessin. */
  function blockHtml(r, index, live, mon) {
    const w = host.item(r),
      parts = S.partsOf(D.minuteOf(r.start), D.minuteOf(r.end), mon);
    return parts.map((p, k) => {
      const tall = (p.to - p.from) * HOUR,
        tag = k ? 'div' : 'button',
        words = tall < 18 ? '' : `<b>${esc(k ? `→ ${w.until}` : w.hours)}</b><span>${esc(w.short)}</span>`;
      return [p.day, `<${tag}${k ? ' aria-hidden="true"' : ` type="button" aria-label="${esc(`${w.day}, ${w.hours}, ${w.cat}`)}"`} class="${k ? '' : 'cp-rg '}cs-b" data-do="item" data-i="${index}"${live ? ' data-live' : ''}${tall < 36 ? ' data-one' : ''} style="${colour(r.cat)};top:${p.from * HOUR}px;height:${tall}px" title="${esc(`${w.hours}, ${w.cat}`)}">${k ? '' : '<u data-edge="start"></u>'}${words}${k < parts.length - 1 ? '' : '<u data-edge="end"></u>'}</${tag}>`];
    });
  }

  /** Les heures et les sept colonnes : la semaine, ou celle que le geste en cours donnerait, avec un pointillé à la place d'origine. */
  function bodyHtml() {
    const g = s.drag?.ranges ? s.drag : null,
      shown = g?.ranges.length ? host.preview(g.ranges, g.held) : {
        model: s.model,
        placed: []
      },
      mon = D.weekStart(host.week()),
      cols = Array.from({
        length: 7
      }, () => '');
    shown.model.ranges.forEach((r, i) => blockHtml(r, i, shown.placed.some(x => x.start === r.start && x.end === r.end), mon).forEach(([day,
        html
      ]) =>
      cols[day] += html));
    if (g?.held && g.ranges.length)
      for (const p of S.partsOf(D.minuteOf(g.held.start), D.minuteOf(g.held.end), mon)) cols[p.day] +=
        `<div class="cs-from" style="top:${p.from * HOUR}px;height:${(p.to - p.from) * HOUR}px"></div>`;
    return `<div class="cs-body"${g ? ` data-drag="${g.kind}"` : ''}><div class="cs-gut" aria-hidden="true">${Array.from({ length: 11 }, (_, i) =>
      `<i style="top:${2 * (i + 1) * HOUR}px">${two(2 * (i + 1))}</i>`).join('')}</div>${cols.map((h, i) => `<div class="cs-col" data-day="${i}">${h}</div>`).join('')}</div>`;
  }

  /** La frise entière ; days : les sept en-têtes de jour, [{ name, date }]. */
  function html(model, days) {
    s.model = model;
    return `<div class="cs" data-strip><div class="cs-top">${penHtml()}<div class="cs-days"><div>UTC</div>${days.map(d =>
      `<div>${esc(d.name)}<small>${d.date}</small></div>`).join('')}</div></div>${bodyHtml()}</div>`;
  }

  /** Redessine les colonnes seules, pendant un geste. */
  function repaint() {
    const body = el.querySelector('.cs-body');
    if (body) body.outerHTML = bodyHtml();
  }

  /** Le jour et la minute visés par la souris, au pas, dans la semaine. */
  function aimed(e, round = Math.round) {
    const boxes = [...el.querySelectorAll('.cs-col')].map(x => x.getBoundingClientRect()),
      day = Math.max(0, boxes.findLastIndex(b => e.clientX >= b.left));
    return {
      day,
      min: Math.min(1440, Math.max(0, round((e.clientY - boxes[day].top) / HOUR * 60 / S.STEP) * S.STEP))
    };
  }

  function onDown(e) {
    s.dropped = false;
    if (!e.target.closest?.('.cs-col') || e.button || e.pointerType === 'touch') return;
    const b = e.target.closest('.cs-b'),
      box = b?.getBoundingClientRect(),
      band = b ? Math.min(EDGE, box.height / 4) : 0,
      // à la distance, le filet du bloc compris : viser son bord l'étire, jamais ne le déplace
      kind = !b ? 'new' : b.querySelector('[data-edge=end]') && box.bottom - e.clientY <= band ? 'end' : b.querySelector(
        '[data-edge=start]') && e.clientY - box.top <= band ? 'start' : 'move';
    s.drag = {
      kind,
      held: b ? s.model.ranges[+b.dataset.i] : null,
      cat: pen(),
      from: aimed(e, b ? Math.round : m => Math.min(47, Math.floor(m))),
      x: e.clientX,
      y: e.clientY,
      ranges: null
    };
  }

  function onMove(e) {
    const g = s.drag;
    if (!g) return;
    const home = Math.hypot(e.clientX - g.x, e.clientY - g.y) < SLACK;
    if (!g.ranges && home || !el.querySelector('.cs-col')) return;
    const next = home ? [] : S.draggedRanges(g, aimed(e), D.weekStart(host.week()));
    if (JSON.stringify(next) === JSON.stringify(g.ranges)) return;
    g.ranges = next;
    repaint();
  }

  /** La fin du geste : lâché, il est posé ; abandonné (Échap, la fenêtre quittée, revenu d'où il est parti), rien ne change. */
  function end(place) {
    const g = s.drag;
    s.drag = null;
    if (!g?.ranges) return;
    s.dropped = true;
    if (place && g.ranges.length) host.place(g.ranges, g.held);
    else repaint();
  }
  const onUp = () => end(true),
    onCancel = () => end(false);

  function onKey(e) {
    if (e.key !== 'Escape' || !s.drag?.ranges) return;
    e.preventDefault();
    e.stopPropagation();
    end(false);
  }

  function clicked(e) {
    if (s.dropped && e.detail) { // e.detail 0 : « Entrée » sur une plage
      s.dropped = false;
      return true;
    }
    const b = e.target.closest('[data-pen-group],[data-pen-cat]');
    if (b) {
      s.pen = b.dataset.penCat || host.cats().find(c => c.group === b.dataset.penGroup && !c.retired)?.id || pen();
      el.querySelector('.cs-pen').outerHTML = penHtml();
      el.querySelector(b.dataset.penCat ? '.cs-pen [data-pen-cat][aria-pressed=true]' : '.cs-pen [data-pen-group][aria-pressed=true]')
        ?.focus();
      return true;
    }
    if (!e.target.closest('.cs-col') || e.target.closest('.cs-b')) return false;
    const at = aimed(e, m => Math.min(47, Math.floor(m)));
    host.openAt(at.day, at.min, pen());
    return true;
  }

  /** La place ou la souris changent : la liste devient la frise, ou l'inverse. */
  function onRoom() {
    if (wide() === s.was) return;
    s.was = wide();
    s.drag = null;
    s.redraw?.();
  }

  return {
    wide,
    html,
    clicked,
    start(redraw) {
      s.redraw = redraw;
      s.was = wide();
      el.addEventListener('pointerdown', onDown);
      window.addEventListener('pointermove', onMove);
      window.addEventListener('pointerup', onUp);
      window.addEventListener('pointercancel', onCancel);
      window.addEventListener('blur', onCancel);
      window.addEventListener('keydown', onKey, true);
      fine.addEventListener('change', onRoom);
      s.room = new ResizeObserver(onRoom);
      s.room.observe(box() ?? el);
    },
    stop() {
      s.drag = null;
      s.redraw = null;
      el.removeEventListener('pointerdown', onDown);
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onCancel);
      window.removeEventListener('blur', onCancel);
      window.removeEventListener('keydown', onKey, true);
      fine.removeEventListener('change', onRoom);
      s.room?.disconnect();
    }
  };
}
