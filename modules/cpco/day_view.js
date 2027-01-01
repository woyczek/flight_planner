// V3 cpco — la journée du Centre à l'écran (SOG-1018 ; maquette validée par l'ergonome le 01/01/2027) : ses morceaux de page, posés par la
// Semaine (week_view.js), qui garde le jour ouvert et reçoit les gestes. En LECTURE : rien ne s'affecte d'ici, chaque ligne mène à une mission ;
// seule l'heure d'un vol se change, à la souris (move_view.js).
//
//   createDayView({ t, dayLong }) → { desk(d, dow, rest, mv), phone(d, open, rest), count(n), z(at, day), order(days), copyHtml(what, where) }
//     desk : le jour à la place du tableau, à partir de 760 px — « À régler », puis la frise de 24 heures et sa légende ; dow : la rangée des sept
//     jours. phone : sous le titre du jour, la ligne « Heure par heure » et, ouverte, les vols par heure. d : un jour de day.js daysOf ; rest : les
//     missions sans pilote ni heure, 0 tant qu'on ne sait pas. count(n) : « 5 à régler », sous l'en-tête d'un jour. mv : le déplacement
//     d'un vol (move_view.js view) ; sans lui, rien ne se tire. z(at, day) : une heure, avec sa date hors du jour.
//     order(days) : l'ordre de vol de ces jours en texte brut (SOG-1035), '' sans mission — un titre par jour, puis une ligne par vol, les lignes de
//     « Heure par heure » (flightsOf, partsOf) ; un jour sans mission n'y est pas, ce qui reste à régler non plus. Les titres viennent d'un fichier
//     que tout pilote écrit : chacun tient sur sa ligne, sans signe qui en change le sens, et n'appelle personne dans Discord (« @ » devient « ＠ »). copyHtml(what, where) : le bouton qui le copie, 'day' ou 'week',
//     suivi du champ qui le montre quand la copie est refusée.
//   Gestes laissés à la vue (data-do) : « week » (revenir au tableau), « hours » (ouvrir ou refermer), « copyday », « copyweek ».
import {
  hoursOf
} from './free.js';
import {
  TX as MINE
} from '../missions/assigned_view.js'; // « convoyage sans convoyeur »
import {
  TX as DRAFT
} from './drafts.js'; // « n'est libre que jusqu'à », « n'a pas déclaré être libre » : les phrases des brouillons
import {
  WORDS
} from '../missions/pilot_state.js'; // une heure d'un autre jour
import {
  fmtZ
} from '../../frame/lib/time.js';
import {
  clean
} from '../../frame/lib/untrusted.js'; // un texte d'un fichier, sans caractères invisibles
import {
  TX as MOVE,
  STYLE as MOVE_STYLE
} from './move_view.js'; // le vol que l'on tire (SOG-1037)
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition

const esc = globalThis.FrameEsc,
  DAY = 864e5,
  SHOWN = 100, // les lignes dessinées d'une liste ; au-delà, leur nombre (jamais une coupe muette)
  pct = x => `${+(x * 100).toFixed(3)}%`;

/** Les textes, [fr, en, de, es]. */
export const TX = {
  week: ['‹ Semaine', '‹ Week', '‹ Woche', '‹ Semana'],
  hourly: ['Heure par heure', 'Hour by hour', 'Stunde für Stunde', 'Hora por hora'],
  todo: ['À régler ({n})', 'To resolve ({n})', 'Zu klären ({n})', 'Por resolver ({n})'],
  left: ['{n} à régler', '{n} to resolve', '{n} zu klären', '{n} por resolver'],
  clear: ['Rien à régler ce jour.', 'Nothing to resolve on this day.', 'An diesem Tag ist nichts zu klären.',
    'Nada por resolver este día.'
  ],
  noMission: ['aucune mission', 'no mission', 'keine Mission', 'ninguna misión'],
  mission1: ['1 mission', '1 mission', '1 Mission', '1 misión'],
  missions: ['{n} missions', '{n} missions', '{n} Missionen', '{n} misiones'],
  noneDay: ['Aucune mission ce jour.', 'No mission on this day.', 'Keine Mission an diesem Tag.', 'Ninguna misión este día.'],
  more: ['Et {n} autres.', 'And {n} more.', 'Und {n} weitere.', 'Y {n} más.'],
  hours: ['Heures UTC', 'UTC hours', 'UTC-Stunden', 'Horas UTC'],
  twice: ['{p} est pris deux fois : {m} à {t}, {n} à {u}.', '{p} is taken twice: {m} at {t}, {n} at {u}.',
    '{p} ist zweimal eingeteilt: {m} um {t}, {n} um {u}.', '{p} está ocupado dos veces: {m} a las {t}, {n} a las {u}.'
  ],
  same: ['{p} est pris deux fois sur {m} : par {a} et par {b}.', '{p} is taken twice on {m}: by {a} and by {b}.',
    '{p} ist für {m} zweimal eingeteilt: bei {a} und bei {b}.', '{p} está ocupado dos veces en {m}: por {a} y por {b}.'
  ],
  never: ['{p} n’a rien déclaré cette semaine.', '{p} has declared nothing this week.', '{p} hat diese Woche nichts angegeben.',
    '{p} no ha declarado nada esta semana.'
  ],
  noFerry: ['Convoyage de {t} sans convoyeur.', 'Ferry flight at {t} without a ferry pilot.',
    'Überführung um {t} ohne Überführungspilot.',
    'Traslado de las {t} sin piloto de traslado.'
  ],
  apart: ['Le convoyage de {m} n’a pas la même heure chez {p} ({t}) et chez {q} ({u}).',
    'The ferry flight of {m} does not have the same time for {p} ({t}) and for {q} ({u}).',
    'Die Überführung von {m} hat bei {p} ({t}) und bei {q} ({u}) nicht dieselbe Uhrzeit.',
    'El traslado de {m} no tiene la misma hora para {p} ({t}) y para {q} ({u}).'
  ],
  standby: ['astreinte', 'standby', 'Bereitschaft', 'guardia'],
  ferry: ['convoyage', 'ferry', 'Überführung', 'traslado'],
  open: ['à affecter', 'to assign', 'zuzuweisen', 'por asignar'],
  key: ['à régler', 'to resolve', 'zu klären', 'por resolver'],
  length: ['Une mission est comptée deux heures ; sa durée réelle n’est pas connue ici.',
    'A mission counts for two hours; its real length is not known here.',
    'Eine Mission zählt zwei Stunden; ihre wirkliche Dauer ist hier nicht bekannt.',
    'Una misión cuenta dos horas; su duración real no se conoce aquí.'
  ],
  rest1: ['1 mission n’a ni pilote ni heure.', '1 mission has neither a pilot nor a time.', '1 Mission hat weder Pilot noch Uhrzeit.',
    '1 misión no tiene ni piloto ni hora.'
  ],
  rest: ['{n} missions n’ont ni pilote ni heure.', '{n} missions have neither a pilot nor a time.',
    '{n} Missionen haben weder Pilot noch Uhrzeit.', '{n} misiones no tienen ni piloto ni hora.'
  ],
  assign: ['À affecter', 'To assign', 'Zuzuweisen', 'Por asignar'],
  openMission: ['Ouvrir la fiche de la mission {m}', 'Open the sheet of mission {m}', 'Das Blatt der Mission {m} öffnen',
    'Abrir la ficha de la misión {m}'
  ],
  // l'ordre de vol copié (SOG-1035)
  copyday: ['Copier l’ordre du jour', 'Copy the day’s flight orders', 'Flugaufträge des Tages kopieren', 'Copiar las órdenes del día'],
  copyweek: ['Copier l’ordre de la semaine', 'Copy the week’s flight orders', 'Flugaufträge der Woche kopieren',
    'Copiar las órdenes de la semana'
  ],
  copydayDone: ['Ordre du jour copié.', 'Flight orders of the day copied.', 'Flugaufträge des Tages kopiert.',
    'Órdenes del día copiadas.'
  ],
  copyweekDone: ['Ordre de la semaine copié.', 'Flight orders of the week copied.', 'Flugaufträge der Woche kopiert.',
    'Órdenes de la semana copiadas.'
  ],
  copyManual: ['La copie est refusée ici : copiez le texte affiché sous le bouton.',
    'Copying is refused here: copy the text shown under the button.',
    'Das Kopieren wird hier verweigert: Kopieren Sie den Text unter der Schaltfläche.',
    'Aquí se rechaza la copia: copie el texto que aparece bajo el botón.'
  ],
  copyBox: ['L’ordre de vol à copier', 'The flight orders to copy', 'Die zu kopierenden Flugaufträge', 'Las órdenes de vuelo que copiar'],
  orderOf: ['Ordres de vol — {d} (heures UTC)', 'Flight orders — {d} (UTC)', 'Flugaufträge — {d} (UTC)',
    'Órdenes de vuelo — {d} (horas UTC)'
  ],
  flownBy: ['{f} : {p}', '{f}: {p}', '{f}: {p}', '{f}: {p}']
};

/** Les jetons du design ; l'ambre (--sog-warn) ne veut dire qu'« à régler ». Une fin qu'on ne connaît pas s'efface (.cd-b sans data-end). */
export const STYLE = `
.cd,.cd-in{display:flex;flex-direction:column;gap:12px;min-width:0}
.cd-top{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.cd-top button{min-height:44px}
.cd h3,.cd h4,.cd-in h4{margin:0;font-size:1em}
.cd .cd-top h3{font-size:1.1em}
.cd-top .cw-dow.f-tabs{grid-template-columns:repeat(7,52px);margin-left:auto}
.cd-todo{list-style:none;margin:0;padding:0;background:var(--sog-surface);border:1px solid var(--sog-border);border-left:4px solid var(--sog-warn)}
.cd-todo li+li{border-top:1px solid var(--sog-border)}
.cd-todo li{display:flex;gap:10px;padding:0 12px}
.cd-todo a{color:inherit}
.cd-todo li>a{flex:none;display:flex;min-height:36px;align-items:center;font-weight:700;text-decoration:none}
.cd-todo li>a.cd-all{flex:1;font-weight:400;gap:10px}
.cd-id{min-width:58px;font-weight:700}
.cd-todo li>span{align-self:center;padding:6px 0}
.cd-g{background:var(--sog-surface);border:1px solid var(--sog-border)}
.cd-r{display:grid;grid-template-columns:320px minmax(0,1fr)}
.cd-m{border-top:1px solid var(--sog-border)}
.cd-l{display:flex;align-items:center;gap:8px;padding:0 10px;min-width:0;min-height:28px;font-size:.85em;white-space:nowrap}
.cd-l span{overflow:hidden;text-overflow:ellipsis}
.cd-l time{flex:none;min-width:58px;font-weight:700}
.cd-l a{display:flex;align-items:center;gap:8px;min-width:0;min-height:28px;color:inherit;text-decoration:none}
.cd-l a b{flex:none}
.cd-t{position:relative;border-left:1px solid var(--sog-border);background:repeating-linear-gradient(to right,transparent 0 calc(100%/12 - 1px),var(--sog-border) calc(100%/12 - 1px) calc(100%/12))}
.cd-hd{font-size:.75em;color:var(--sog-muted)}
.cd-hd .cd-l{min-height:26px;font-size:1em}
.cd-hd .cd-t{background:none}
.cd-hd .cd-t span{position:absolute;top:6px;transform:translateX(-50%)}
.cd-b{position:absolute;top:2px;bottom:2px;box-sizing:border-box;min-width:10px;padding-left:9px;display:flex;align-items:center;overflow:hidden;white-space:nowrap;font-size:.78em;font-weight:700;color:inherit;text-decoration:none;--cd-c:var(--sog-accent)}
.cd-b::before,.cd-b::after{content:"";position:absolute;inset:0;box-sizing:border-box;border:1px solid var(--cd-c);border-left-width:4px;border-right:0;-webkit-mask:linear-gradient(to right,#000 55%,transparent);mask:linear-gradient(to right,#000 55%,transparent)}
.cd-b::after{border:0;background:var(--sog-accent);opacity:.16}
.cd-b span{position:relative;z-index:1}
.cd-b[data-end]::before,.cd-b[data-end]::after{border-right:1px solid var(--cd-c);-webkit-mask:none;mask:none}
.cd-b[data-end]::after{border:0}
.cd-b[data-k=standby]::after,.cd-sw[data-k=standby]{background:repeating-linear-gradient(135deg,var(--sog-accent) 0 4px,transparent 4px 10px);opacity:.3}
.cd-b[data-k=ferry],.cd-b[data-k=noferry]{--cd-c:var(--sog-muted)}
.cd-b[data-k=ferry]::after{background:var(--sog-muted)}
.cd-b[data-k=open]::before,.cd-b[data-k=noferry]::before{border-style:dashed;border-left-width:1px}
.cd-b[data-k=open]::after,.cd-b[data-k=noferry]::after{background:none}
.cd-b[data-warn]{--cd-c:var(--sog-warn)}
.cd-key{display:flex;flex-wrap:wrap;align-items:center;gap:4px 16px;margin:0;color:var(--sog-muted);font-size:.85em}
.cd-key>span{display:inline-flex;align-items:center;gap:6px}
.cd-sw{width:22px;height:12px;box-sizing:border-box;border:1px solid var(--sog-accent)}
.cd-sw[data-k=standby]{opacity:1;border-color:var(--sog-accent)}
.cd-sw[data-k=ferry]{border-color:var(--sog-muted);background:color-mix(in srgb,var(--sog-muted) 20%,transparent)}
.cd-sw[data-k=open]{border-style:dashed}
.cd-sw[data-k=warn]{border:0;border-left:4px solid var(--sog-warn);width:4px}
.cd-copy{min-height:44px}
.cd-copybox{width:100%;box-sizing:border-box;font:inherit;font-size:.9em}
.cd-copybox[hidden]{display:none}
.cd-in>.cd-copy{align-self:flex-start;margin:4px 12px 0}
.cd-in>.cd-copybox{width:auto;margin:0 12px}
.cw-top>.cd-copy{align-self:flex-start}
.cd-top>.cd-copybox{order:2}
.cd-s{margin:0;color:var(--sog-muted);font-size:.9em}
.cd-fold{order:3;background:var(--sog-surface);border:1px solid var(--sog-border)}
.cd-fold>button{display:flex;align-items:center;gap:8px;width:100%;min-height:48px;padding:4px 12px;border:0;border-radius:0;background:none;color:inherit;font:inherit;text-align:left}
.cd-fold>button b{flex:1}
.cd-fold>button small{color:var(--sog-muted)}
.cd-in{gap:8px;padding-bottom:12px}
.cd-in h4,.cd-in .cd-s{padding:0 12px}
.cd-in .cd-todo{border-width:1px 0 1px 4px}
.cd-in .cd-todo li>a{min-height:44px;align-items:flex-start;padding:10px 0;box-sizing:border-box}
.cd-in .cd-todo li>span{padding:10px 0}
.cd-ho{list-style:none;margin:0;padding:0;border-top:1px solid var(--sog-border)}
.cd-ho li{border-bottom:1px solid var(--sog-border)}
.cd-ho a{display:grid;grid-template-columns:64px minmax(0,1fr);column-gap:8px;min-height:44px;padding:8px 12px;box-sizing:border-box;color:inherit;text-decoration:none}
.cd-ho time{font-weight:700}
.cd-ho small{display:block;color:var(--sog-muted)}
.cw-grid thead .cw-dh{display:block;width:100%;min-height:44px;padding:2px 8px;text-align:left;font:inherit}
.cw-grid thead:has(.cw-dh) tr:first-child th:not(:first-child){vertical-align:top}
.cw-dh .cd-n{display:block;width:max-content;margin:2px 0 0;padding-left:5px;border-left:3px solid var(--sog-warn);font-weight:400;font-size:.85em}
@media (pointer:coarse){.cd-todo li>a,.cd-l a{min-height:44px}}
@container (min-width:760px){.cw[data-hours] .cw-chk{display:none}.cw-top{flex-wrap:wrap}.cw-top>.cd-copy{align-self:center}.cw-top>.cd-copybox{order:9}}
${MOVE_STYLE}`;

const sheet = id => `#missions?open=${encodeURIComponent(id)}`;

/** Voir l'en-tête. */
export function createDayView({
  t,
  dayLong
}) {
  /** Une heure du jour montré ; d'un autre jour, avec sa date. */
  const z = (at, day) => Math.floor(at / DAY) * DAY === day ? fmtZ(at) : t(WORDS.onDay, {
      t: fmtZ(at),
      dd: new Date(at).toISOString().slice(8, 10),
      mm: new Date(at).toISOString().slice(5, 7)
    }),
    count = n => t(TX.left, {
      n
    }),
    link = id => `<a href="${esc(sheet(id))}" title="${esc(t(TX.openMission, { m: id }))}">${esc(id)}</a>`;

  /** Une chose à régler : la ligne entière mène à sa mission ; prise par deux missions, chacune est un lien dans la phrase. */
  function todoRow(r, day) {
    const kept = r.settled ? ' data-settled' : '', // le déplacement en attente la réglerait
      tail = r.settled ? `<small>${esc(t(MOVE.settled))}</small>` : '';
    if (r.k === 'twice') {
      const text = esc(t(TX.twice, {
        p: r.who,
        m: '\uE000',
        n: '\uE001',
        t: z(r.a.at, day),
        u: z(r.b.at, day)
      })).replace('\uE000', () => link(r.a.m)).replace('\uE001', () => link(r.b.m));
      return `<li data-k="twice"${kept}><a class="cd-id" href="${esc(sheet(r.m))}">${esc(r.m)}</a><span>${text}</span>${tail}</li>`;
    }
    const at = Number.isFinite(r.at) ? z(r.at, day) : '',
      alone = t(MINE.ferryOpen),
      text = r.k === 'same' ? t(TX.same, {
        p: r.who,
        m: r.m,
        a: r.p,
        b: r.q
      }) : r.k === 'apart' ? t(TX.apart, {
        m: r.m,
        p: r.a.p,
        t: z(r.a.at, day),
        q: r.b.p,
        u: z(r.b.at, day)
      }) : r.k === 'ferry' ? at ? t(TX.noFerry, {
        t: at
      }) : `${alone[0].toUpperCase()}${alone.slice(1)}.` : t(r.k === 'never' ? TX.never : DRAFT[r.k], {
        p: r.p,
        t: at
      });
    return `<li data-k="${r.k}"${kept}><a class="cd-all" href="${esc(sheet(r.m))}"><b class="cd-id">${esc(r.m)}</b><span>${esc(text)}</span></a>${tail}</li>`;
  }
  const moreHtml = list => list.length > SHOWN ? `<p class="cd-s" data-more>${esc(t(TX.more, { n: list.length - SHOWN }))}</p>` : '',
    todoHtml = d => d.todo.length ? `<h4>${esc(t(TX.todo, { n: d.left ?? d.todo.length }))}</h4><ul class="cd-todo">${d.todo.slice(0, SHOWN).map(r => todoRow(r, d.day)).join('')}</ul>${moreHtml(d.todo)}` : `<p class="cd-s" data-clear>${esc(t(TX.clear))}</p>`,
    restHtml = n => n ? `<p class="cd-s" data-rest>${esc(n === 1 ? t(TX.rest1) : t(TX.rest, { n }))} <a href="#cpco?view=todo">${esc(t(TX.assign))}</a></p>` : '',
    /** Les vols d'un jour par heure, chacun avec sa mission : la liste du téléphone, et celle de l'ordre copié. */
    flightsOf = d => d.missions.flatMap(m => m.bars.map(b => ({
      m,
      b
    }))).sort((x, y) => x.b.from - y.b.from),
    /** Ce que l'on dit d'un vol : ce que c'est, sa route, son aéronef. */
    partsOf = b => ({
      kind: {
        standby: t(TX.standby),
        ferry: t(TX.ferry),
        noferry: t(TX.ferry)
      } [b.kind] || '',
      open: b.kind === 'noferry' || b.kind === 'open' ? t(TX.open) : '',
      route: b.route,
      craft: [b.type, b.registration].filter(Boolean).join(' ')
    }),
    /** Qui, quoi, avec quoi : « STU · convoyage · LFXD → LFXC ». */
    words = b => {
      const w = partsOf(b);
      return [b.p, [w.kind, w.open].filter(Boolean).join(', '), w.route.replace(/ → /g, '\u00a0→\u00a0'), w.craft].filter(Boolean).join(
        ' · ');
    },
    when = (b, day) => b.known ? hoursOf({
      a: b.from,
      b: b.to
    }, day) : fmtZ(b.from);

  /** Un vol dans l'ordre copié : « 13:00–19:00Z  X-904A Évacuation sanitaire — JKL, astreinte, EC45 F-ZXCD » ; un convoyage dit sa route, puis qui. */
  function orderLine({
    m,
    b
  }, day) {
    const w = partsOf(b),
      a = z(b.from, day),
      e = z(b.to, day),
      time = !b.known ? a : /^\d\d:\d\dZ$/.test(a) && /^\d\d:\d\dZ$/.test(e) ? `${a.slice(0, 5)}–${e}` : `${a} – ${e}`,
      text = b.kind === 'ferry' || b.kind === 'noferry' ? t(TX.flownBy, {
        f: [w.kind, w.route].filter(Boolean).join(' '),
        p: b.p || w.open
      }) : [b.p, w.kind, w.open, w.craft].filter(Boolean).join(', '),
      // « ＠ » : collé dans Discord, un titre écrit par un autre ne prévient ni tout le monde, ni quelqu'un
      name = clean(String(m.title ?? '').replace(/[\u0080-\u009f]/g, ' ')).replace(/@/g, '＠');
    return `${time}  ${[m.id, name].filter(Boolean).join(' ')} — ${text}`;
  }

  /** Voir l'en-tête. */
  function order(days) {
    return days.filter(d => d.missions.length).map(d => {
      const name = dayLong(d.day),
        inline = `${name[0].toLowerCase()}${name.slice(1)}`; // « mercredi » et « miércoles » dans une phrase ; « Wednesday », « Mittwoch »
      return [t(TX.orderOf, {
        d: t([inline, name, name, inline])
      }), ...flightsOf(d).map(x => orderLine(x, d.day))].join('\n');
    }).join('\n\n');
  }

  /** Voir l'en-tête. */
  const copyHtml = (what, where) => `<button type="button" class="cd-copy" data-do="copy${what}" data-k="cd-copy${what}" data-i="${where}">${esc(t(TX[`copy${what}`]))}</button><textarea class="cd-copybox" data-copybox rows="6" readonly hidden aria-label="${esc(t(TX.copyBox))}"></textarea>`;

  /** Une ligne de la frise : ses mots à gauche, son vol à sa place ; ce qui dépasse minuit est coupé au bord du jour. i : son rang, pour le tirer ; x : ce que
   *  le déplacement dit de lui (move_view.js view). */
  function barRow(id, b, day, i, x) {
    const a = Math.max(0, (b.from - day) / DAY),
      z = Math.min(1, (b.to - day) / DAY),
      size = `width:${pct(z - a)}`;
    return `<div class="cd-r" data-kind="${b.kind}"${b.warn ? ' data-warn' : ''}><div class="cd-l"><time>${esc(when(b, day))}</time><span>${esc(words(b))}</span></div><div class="cd-t">${x?.from >= day ? `<i class="cd-from" style="left:${pct((x.from - day) / DAY)};${size}"></i>` : ''}<a class="cd-b${x?.on ? ' cd-on' : ''}" href="${esc(sheet(id))}" tabindex="-1" aria-hidden="true"${x?.grab ? ` data-mv="${i}" data-m="${esc(id)}"` : ''} data-k="${b.kind}"${b.warn ? ' data-warn' : ''}${b.known && b.to <= day + DAY ? ' data-end' : ''} style="left:${pct(a)};${size}"><span>${esc(b.p)}</span></a>${x?.tag ? `<span class="cd-tag" style="${a < .75 ? `left:${pct(a)}` : `right:${pct(1 - z)}`}">${esc(x.tag)}</span>` : ''}</div></div>`;
  }

  return {
    count,
    z,
    order,
    copyHtml,
    desk(d, dow, rest, mv = null) {
      const ticks = Array.from({
          length: 11
        }, (_, i) => `<span style="left:${pct((i + 1) / 12)}">${String(2 * i + 2).padStart(2, '0')}</span>`).join(''),
        sw = (k, row) => `<span><i class="cd-sw" data-k="${k}"></i>${esc(t(row))}</span>`;
      return `<div class="cd" data-hours-of="${d.day}"${mv?.live ? ' data-drag' : ''}><div class="cd-top"><button type="button" data-do="week" data-k="cd-week" data-i="desk">${esc(t(TX.week))}</button><h3>${esc(dayLong(d.day))}</h3>${d.missions.length ? copyHtml('day', 'desk') : ''}${dow}</div>${todoHtml(d)}${d.missions.length ? `<div class="cd-g"><div class="cd-r cd-hd" aria-hidden="true"><div class="cd-l">${esc(t(TX.hours))}</div><div class="cd-t">${ticks}</div></div>${d.missions.slice(0, SHOWN).map(m => `<div class="cd-m" data-m="${esc(m.id)}"><div class="cd-r"><div class="cd-l"><a href="${esc(sheet(m.id))}" title="${esc(t(TX.openMission, { m: m.id }))}"><b>${esc(m.id)}</b><span>${esc(m.title)}</span></a></div><div class="cd-t"></div></div>${m.bars.slice(0, SHOWN).map((b, i) => barRow(m.id, b, d.day, i, mv?.bar(m.id, b))).join('')}${moreHtml(m.bars)}${mv?.under(m.id) || ''}</div>`).join('')}</div>${moreHtml(d.missions)}
        <p class="cd-key">${sw('warn', TX.key)}${sw('standby', TX.standby)}${sw('ferry', TX.ferry)}${sw('open', TX.open)}<span>${esc(t(TX.length))}</span>${mv ? `<span class="cd-hint">${esc(t(MOVE.hint))}</span>` : ''}</p>` : `<p class="cd-s" data-none>${esc(t(TX.noneDay))}</p>`}${restHtml(rest)}</div>`;
    },
    phone(d, open, rest) {
      const n = d.missions.length,
        sums = [!n ? t(TX.noMission) : n === 1 ? t(TX.mission1) : t(TX.missions, {
          n
        }), d.todo.length ? count(d.todo.length) : ''].filter(Boolean).join(', '),
        list = flightsOf(d);
      return `<div class="cd-fold"><button type="button" data-do="hours" data-k="cd-fold" data-i="phone" aria-expanded="${open}"><b>${esc(t(TX.hourly))}</b><small>${esc(sums)}</small><span aria-hidden="true">${open ? '▾' : '▸'}</span></button>${open ? `<div class="cd-in">${todoHtml(d)}${list.length ? `<ul class="cd-ho">${list.slice(0, SHOWN).map(({ m, b }) => `<li data-kind="${b.kind}"><a href="${esc(sheet(m.id))}"><time>${esc(when(b, d.day))}</time><span><b>${esc(m.id)}</b> ${esc(m.title)}<small>${esc(words(b))}</small></span></a></li>`).join('')}</ul>${moreHtml(list)}${copyHtml('day', 'phone')}` : ''}${restHtml(rest)}</div>` : ''}</div>`;
    }
  };
}
