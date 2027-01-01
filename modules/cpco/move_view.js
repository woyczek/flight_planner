// V3 cpco — déplacer un vol dans la journée du Centre (SOG-1037 ; maquette validée par l'ergonome le 01/01/2027), à la souris et là où la journée a sa
// frise (760 px et plus). Au téléphone, au doigt et au clavier : on rouvre l'affectation dans sa mission.
//
// Le geste : tirer un vol le long de ses 24 heures ; une étiquette dit l'heure et ce qui resterait à régler, l'ancienne place reste en pointillé. Lâché,
// RIEN n'est écrit : une barre sous la mission dit ce qui change, pour qui, et attend « Enregistrer la modification » ou « Annuler ». Un ordre dérange
// quelqu'un d'autre, et un ordre écrit puis défait lui reste « ordre modifié ». Un seul déplacement attend à la fois ; le même vol se tire de nouveau.
// Quitter le jour l'abandonne, et le dit. L'écriture est celle d'« Affecter » (assign_drafts.js saveMoves) : tout ensemble, ou rien.
//
// createMove(el, host) → { start(), stop(), view(day), clicked(event), leave() }
//   view(day)  : ce que day_view.js dessine pour ce jour (day.js daysOf) : { day, live, bar(id, b), under(id) }.
//     day : le jour tel qu'il est, ou tel qu'il serait ; live : un vol est tiré ; bar(id, b) → { grab, on, from, tag } : il se tire, il bouge, son heure
//     d'avant, l'étiquette ; under(id) : la barre, sous sa mission ;
//   clicked(e) : le clic est-il pour lui (ses boutons, la fin d'un tirer) ? L'écran n'en fait alors rien d'autre ;
//   leave()    : l'écran quitte ce jour ; un déplacement en attente est abandonné, et c'est dit.
//   host : { ctx, t, z(at, day) → une heure, avec sa date hors du jour, shown() → le jour ouvert ou null, index() → les affectations lues,
//            judged(doc) → ce même jour avec cet index, left(n) → « 3 à régler », draw(), reload() }.
import * as M from './move.js';
import {
  saveMoves,
  errorText,
  refusalText
} from '../missions/assign_drafts.js'; // la SEULE écriture d'une affectation
import {
  TX as ORDERS
} from '../missions/assigned_view.js'; // « ordre modifié », tel que le pilote le lit, et ce que dit « Affecter »
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition

const esc = globalThis.FrameEsc,
  DAY = 864e5,
  SLACK = 4; // px : en deçà, un appui reste un clic

export const TX = {
  hint: ['Tirez un vol pour changer son heure.', 'Drag a flight to change its time.', 'Einen Flug ziehen, um seine Zeit zu ändern.',
    'Arrastre un vuelo para cambiar su hora.'
  ],
  settled: ['réglé par ce déplacement', 'resolved by this move', 'durch diese Verschiebung geklärt', 'resuelto con este cambio'],
  also: ['Déplacer aussi :', 'Also move:', 'Auch verschieben:', 'Mover también:'],
  ferry: ['convoyage', 'ferry flight', 'Überführung', 'traslado'],
  ferryOf: ['convoyage de {p}', 'ferry flight of {p}', 'Überführung von {p}', 'traslado de {p}'],
  fromTo: ['{x}, {a} → {b}', '{x}, {a} → {b}', '{x}, {a} → {b}', '{x}, {a} → {b}'],
  common: ['Convoyage commun : il passera à {t} pour {p} aussi ; sa mission reste à {h}.',
    'Shared ferry: it will move to {t} for {p} too; their mission stays at {h}.',
    'Gemeinsame Überführung: Sie wechselt auch für {p} auf {t}; die Mission bleibt um {h}.',
    'Traslado común: pasará a las {t} también para {p}; su misión sigue a las {h}.'
  ],
  lockFerry: ['À cette heure, le convoyage ne partirait plus avant sa mission : sa case ne peut pas changer.',
    'At this time the ferry flight would no longer leave before its mission: its box cannot change.',
    'Zu dieser Zeit würde die Überführung nicht mehr vor ihrer Mission starten: Ihr Kästchen lässt sich nicht ändern.',
    'A esta hora el traslado ya no saldría antes de su misión: su casilla no se puede cambiar.'
  ],
  lockPast: ['À cette heure, un de ces vols serait déjà parti : sa case ne peut pas changer.',
    'At this time one of these flights would already have left: its box cannot change.',
    'Zu dieser Zeit wäre einer dieser Flüge schon gestartet: Sein Kästchen lässt sich nicht ändern.',
    'A esta hora uno de estos vuelos ya habría salido: su casilla no se puede cambiar.'
  ],
  lockDay: ['À cette heure, un de ces vols changerait de jour : sa case ne peut pas changer.',
    'At this time one of these flights would change day: its box cannot change.',
    'Zu dieser Zeit würde einer dieser Flüge den Tag wechseln: Sein Kästchen lässt sich nicht ändern.',
    'A esta hora uno de estos vuelos cambiaría de día: su casilla no se puede cambiar.'
  ],
  save: ['Enregistrer la modification', 'Save the change', 'Änderung speichern', 'Guardar el cambio'],
  cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
  undo: ['Annuler', 'Undo', 'Rückgängig', 'Deshacer'],
  done: ['Vol déplacé : {m}, {a} → {b}, {p}.', 'Flight moved: {m}, {a} → {b}, {p}.', 'Flug verschoben: {m}, {a} → {b}, {p}.',
    'Vuelo cambiado: {m}, {a} → {b}, {p}.'
  ],
  doneAlone: ['Vol déplacé : {m}, {a} → {b}.', 'Flight moved: {m}, {a} → {b}.', 'Flug verschoben: {m}, {a} → {b}.',
    'Vuelo cambiado: {m}, {a} → {b}.'
  ],
  refused: ['{m}, {p}, rien n’a été enregistré : {e}', '{m}, {p}, nothing was saved: {e}', '{m}, {p}, nichts wurde gespeichert: {e}',
    '{m}, {p}, no se ha guardado nada: {e}'
  ],
  late: ['Un de ces vols est parti, ou le serait déjà : rien n’a été enregistré.',
    'One of these flights has left, or would already have: nothing was saved.',
    'Einer dieser Flüge ist gestartet oder wäre es schon: Nichts wurde gespeichert.',
    'Uno de estos vuelos ha salido, o ya habría salido: no se ha guardado nada.'
  ],
  left: ['Déplacement abandonné : rien n’a été enregistré.', 'Move dropped: nothing was saved.',
    'Verschiebung verworfen: Nichts wurde gespeichert.', 'Cambio abandonado: no se ha guardado nada.'
  ]
};

/** Le style du geste, porté par la vue. La main et la phrase d'invite n'existent qu'à la souris. */
export const STYLE = `
.cd-hint{display:none}
@media (pointer:fine) and (hover:hover){.cd-hint{display:inline}.cd-b[data-mv]{cursor:grab}.cd-b[data-mv]:hover{outline:1px solid var(--cd-c)}}
.cd-t{user-select:none}
.cd[data-drag],.cd[data-drag] *{cursor:grabbing}
.cd-from{position:absolute;top:2px;bottom:2px;box-sizing:border-box;border:1px dashed var(--sog-muted);pointer-events:none}
.cd-b.cd-on{z-index:3;outline:2px solid var(--sog-accent);outline-offset:-1px;background:var(--sog-surface)}
.cd-tag{position:absolute;z-index:4;bottom:calc(100% + 2px);padding:3px 8px;background:var(--sog-accent);color:var(--sog-accent-ink);font-size:.85em;font-weight:700;white-space:nowrap;pointer-events:none}
.cd-mv{display:flex;flex-wrap:wrap;align-items:center;gap:4px 16px;padding:10px 12px;border:solid var(--sog-accent);border-width:2px 0;background:color-mix(in srgb,var(--sog-accent) 8%,var(--sog-surface))}
.cd-mv p{margin:0}
.cd-mv label{display:inline-flex;align-items:center;gap:6px;min-height:44px}
.cd-mv .cd-say{flex-basis:100%;color:var(--sog-muted);font-size:.9em}
.cd-mv .cd-acts{display:flex;gap:8px;margin-left:auto}
.cd-mv button{min-height:44px}
.cd-todo li[data-settled] span,.cd-todo li[data-settled] .cd-id{text-decoration:line-through;color:var(--sog-muted)}
.cd-todo li[data-settled] small{align-self:center;color:var(--sog-ok);font-weight:700}
`;

export function createMove(el, host) {
  const s = {
    g: null, // le déplacement : tiré, ou posé et en attente (move.js)
    drag: null, // la souris : { x, by, was, list, live } ; was : ce qui attendait avant ce tirer ; list : la journée montrée ; live : plus un clic
    laid: null, // le jour tel qu'il serait : { by, off, of, day }, refait quand le geste ou le jour lu changent
    saving: false,
    press: null, // où la souris s'est appuyée sur un vol, qu'il se tire ou non
    dropped: false // l'appui a bougé : le clic que le navigateur envoie ensuite n'ouvre rien
  };
  const {
    ctx,
    t
  } = host,
  fine = window.matchMedia('(pointer: fine) and (hover: hover)'), // la souris, comme frame/lib/form_factor.js
    z = at => host.z(at, s.g.day),
    /** « ABC et GHI », dans la langue de l'écran. */
    names = l => new Intl.ListFormat(t(['fr', 'en', 'de', 'es']), {
      type: 'conjunction'
    }).format(l),
    flight = x => x.ferry ? x.p ? t(TX.ferryOf, {
      p: x.p
    }) : t(TX.ferry) : x.p;

  /** Le jour tel que le geste le donnerait : jugé par la règle de la journée, à la place des lignes d'aujourd'hui. */
  function would(day) {
    const off = [...s.g.off].join();
    if (s.laid?.of !== day || s.laid.by !== s.g.by || s.laid.off !== off) s.laid = {
      of: day,
      by: s.g.by,
      off,
      day: M.laid(day, host.judged(M.movedDoc(host.index(), s.g)) || day)
    };
    return s.laid.day;
  }

  /** La barre d'un déplacement posé, sous sa mission. */
  function barHtml() {
    const g = s.g,
      ferry = g.main.startsWith('r:'),
      boxes = M.choices(g),
      {
        told,
        shared,
        rdv
      } = M.namesOf(g, host.index()),
      dead = s.saving ? ' disabled' : '',
      say = [t(ORDERS.orderTold, {
        w: t(ORDERS.orderChanged),
        p: names(told)
      }), ...shared.map(r => t(TX.common, {
        t: z(r.at),
        p: r.p,
        h: z(r.stays)
      })), ...rdv.map(r => t(ORDERS.rdvLost, {
        t: z(r.at),
        p: names(r.p)
      })), ...[
        ['ferry', TX.lockFerry],
        ['past', TX.lockPast],
        ['day', TX.lockDay]
      ].filter(([k]) => boxes.some(x => x.lock === k)).map(([, x]) => t(x))];
    return `<div class="cd-mv" data-move><p><b>${esc(g.id)}</b> ${esc(flight({ ferry, p: g.p }))} <b>${esc(z(g.at))} → ${esc(z(g.at + g.by))}</b></p>${boxes.length ? `<span>${esc(t(TX.also))}</span>` : ''}${boxes.map(x =>
      `<label><input type="checkbox" data-do="mvwith" data-key="${esc(x.key)}"${x.on ? ' checked' : ''}${x.lock || s.saving ? ' disabled' : ''}> ${esc(x.ferry || x.from !== g.at ? t(TX.fromTo, { x: flight(x), a: z(x.from), b: z(x.to) }) : flight(x))}</label>`).join('')}
      <span class="cd-acts"><button type="button" data-do="mvcancel"${dead}>${esc(t(TX.cancel))}</button><button type="button" class="primary" data-do="mvsave"${dead}>${esc(t(TX.save))}</button></span>${say.map(x => `<p class="cd-say">${esc(x)}</p>`).join('')}</div>`;
  }

  /** Voir l'en-tête. */
  function view(day) {
    const g = s.g?.day === day.day && s.g.by ? s.g : null,
      live = !!s.drag?.live,
      now = Date.now(),
      on = g && new Map([
        [g.main, g.at], ...M.choices(g).filter(x => x.on).map(x => [x.key, x.from])
      ]),
      keyOf = b => b.kind === 'ferry' || b.kind === 'noferry' ? `r:${b.p || `~${b.served}`}` : `f:${b.p}`,
      shown = g ? would(day) : day;
    // retirée ailleurs pendant que le déplacement attendait : sa barre n'a plus de place
    if (g && !live && !shown.missions.some(m => m.id === g.id)) queueMicrotask(() => leave() && host.draw());
    return {
      day: live ? {
        ...shown,
        todo: s.drag.list.todo, // pendant le geste la liste ne bouge pas : l'étiquette compte ce qui resterait
        left: s.drag.list.left ?? s.drag.list.todo.length
      } : shown,
      live,
      under: id => g && !live && id === g.id ? barHtml() : '',
      bar: (id, b) => {
        const key = keyOf(b),
          moves = !!g && id === g.id && on.has(key);
        return {
          grab: !s.saving && (g ? id === g.id && key === g.main : !!M.grab(host.index(), id, b, day.day, now)),
          on: moves,
          from: moves ? on.get(key) : null,
          tag: live && moves && key === g.main ? `${z(g.at + g.by)} · ${host.left(shown.left)}` : ''
        };
      }
    };
  }

  // ---------------------------------------------------------------- le geste

  function onDown(e) {
    s.dropped = false;
    s.press = e.pointerType !== 'touch' && e.target.closest?.('.cd-b') ? e.clientX : null;
    const b = e.target.closest?.('.cd-b[data-mv]');
    if (!b || e.button || e.pointerType === 'touch' || !fine.matches || s.saving) return;
    const day = s.g ? s.laid.day : host.shown(),
      m = day?.missions.find(x => x.id === b.dataset.m),
      g = s.g ? {
        ...s.g,
        now: Date.now()
      } : M.grab(host.index(), b.dataset.m, m?.bars[+b.dataset.mv], day.day);
    if (!g) return;
    s.drag = {
      g,
      x: e.clientX,
      by: g.by,
      was: s.g,
      list: day,
      live: false
    };
  }

  function onMove(e) {
    if (s.press !== null && Math.abs(e.clientX - s.press) >= SLACK) s.dropped = true; // on a voulu tirer, pas ouvrir
    const d = s.drag,
      lane = d && el.querySelector('.cw-desk .cd-r:not(.cd-hd) .cd-t');
    if (!lane || (!d.live && Math.abs(e.clientX - d.x) < SLACK)) return;
    const next = M.aimed(d.live ? s.g : d.g, d.by + (e.clientX - d.x) / lane.clientWidth * DAY),
      same = d.live && next.by === s.g.by;
    d.live = true;
    s.g = next;
    if (!same) host.draw();
  }

  /** La fin du geste : lâché, il attend l'enregistrement ; abandonné (Échap, la fenêtre quittée), ce qui attendait avant lui revient. */
  function end(keep) {
    const d = s.drag;
    s.drag = null;
    s.press = null;
    if (!d?.live) return;
    if (!keep) s.g = d.was;
    if (!s.g?.by) s.g = null; // revenu d'où il est parti
    host.draw();
  }
  const onUp = () => end(true),
    onCancel = () => end(false),
    onDragStart = e => e.target.closest?.('.cd-b') && e.preventDefault(), // le tirer d'un lien, celui du navigateur
    /** Le lien tiré ne prend pas le focus ; le clic passe quand même. */
    onPress = e => e.target.closest?.('.cd-b[data-mv]') && e.preventDefault();

  function cancel() {
    s.g = null;
    host.draw();
  }

  function onKey(e) {
    if (e.key !== 'Escape' || s.saving || !(s.drag?.live || (s.g && (e.target === document.body || el.contains(e.target))))) return;
    e.preventDefault();
    e.stopPropagation(); // le jour reste ouvert
    if (s.drag) end(false);
    else cancel();
  }

  /** La journée n'a plus sa frise (fenêtre étroite) : ce qui attendait ne se verrait plus. */
  function onResize() {
    if (s.g && !el.querySelector('.cw-desk')?.offsetParent && leave()) host.draw();
  }

  // ---------------------------------------------------------------- l'écriture

  async function save() {
    if (M.late(s.g)) {
      ctx.notify(t(TX.late), 'warn', {
        key: 'cpco-move'
      });
      return;
    }
    const g = s.g,
      {
        moved
      } = M.namesOf(g, host.index()),
      words = {
        m: g.id,
        a: z(g.at),
        b: z(g.at + g.by),
        p: names(moved)
      };
    s.saving = true;
    host.draw();
    const out = await saveMoves(ctx, M.entriesOf(g)).catch(e => ({
      saved: [],
      refused: [],
      error: 'write',
      detail: String(e?.message || e).slice(0, 120)
    }));
    s.saving = false;
    const no = out.refused[0],
      ok = !out.error && !no && out.saved.length > 0;
    // changée ailleurs : ce qui attendait ne vaut plus, la journée est relue ; l'écran a quitté ce jour pendant l'écriture : plus de barre où attendre
    if (ok || out.error === 'changed' || host.shown()?.day !== g.day) s.g = null;
    if (ok) ctx.notify(t(moved.length ? TX.done : TX.doneAlone, words), 'ok', {
      key: 'cpco-move',
      at: 'gesture',
      action: {
        label: t(TX.undo),
        run: () => undo(out.undo)
      }
    });
    else ctx.notify(no ? t(TX.refused, {
      m: g.id,
      p: no.draft.form.pilot,
      e: refusalText(t, no)
    }) : errorText(t, out.error || 'write', out.detail), 'err', {
      key: 'cpco-move'
    });
    await host.reload();
  }

  async function undo(run) {
    const r = await run().catch(e => ({
      error: 'write',
      detail: String(e?.message || e).slice(0, 120)
    }));
    if (r.error) ctx.notify(errorText(t, r.error, r.detail), 'err', {
      key: 'cpco-move'
    });
    await host.reload();
  }

  /** Voir l'en-tête ; vrai quand un déplacement attendait. */
  function leave() {
    s.drag = null;
    if (!s.g || s.saving) return false;
    s.g = null;
    ctx.notify(t(TX.left), 'info', {
      key: 'cpco-move'
    });
    return true;
  }

  /** Voir l'en-tête. */
  function clicked(e) {
    if (s.dropped && e.detail) {
      s.dropped = false;
      e.preventDefault(); // le lien du vol qu'on vient de lâcher
      return true;
    }
    const b = e.target.closest('[data-do^=mv]');
    if (!b) return false;
    if (s.saving || !s.g) return true;
    if (b.dataset.do === 'mvsave') void save();
    else if (b.dataset.do === 'mvcancel') cancel();
    else {
      s.g = M.toggled(s.g, b.dataset.key);
      host.draw();
      el.querySelector(`[data-do=mvwith][data-key="${CSS.escape(b.dataset.key)}"]`)?.focus();
    }
    return true;
  }

  const ON = [
    [el, 'pointerdown', onDown],
    [el, 'mousedown', onPress],
    [el, 'dragstart', onDragStart],
    [window, 'pointermove', onMove],
    [window, 'pointerup', onUp],
    [window, 'pointercancel', onCancel],
    [window, 'blur', onCancel],
    [window, 'keydown', onKey, true],
    [window, 'resize', onResize]
  ];
  return {
    view,
    clicked,
    leave,
    start: () => ON.forEach(([x, ...a]) => x.addEventListener(...a)),
    stop() {
      leave();
      ON.forEach(([x, ...a]) => x.removeEventListener(...a));
    }
  };
}
