// V3 cpco — « Missions possibles sur cette plage » à l'écran (SOG-1025 ; maquette validée par l'ergonome le 02/01/2027) : un repli sous chaque plage
// ouverte de « Libres ensemble », au téléphone et dans le volet. Fermé d'office, son compte visible. Le calcul est dans possible.js, ce qui se lit en plus
// dans possible_read.js ; la Semaine (week_view.js) donne ce qu'elle a déjà lu. Rien n'est écrit : une ligne mène à « Affecter cette mission », la
// mission et l'heure déjà choisies, comme « Affecter… » dans « À affecter ».
//
//   createPossible(el, { ctx, t, lang, week, words, redraw }) → { start(), stop(), opened(), html(slot), act(bouton) }
//     week() → { models, occupied, cats, index, reg } : reg, { state: 'idle' | 'wait' | 'ok' | 'missing', doc, failed } ; redraw() redessine la Semaine ;
//     words : { wait, unread, none }, ses phrases d'un registre qui se lit, qui ne se lit pas, qui est vide.
//     opened() : une plage vient de s'ouvrir ou de changer — la flotte et les comptes rendus tenus se lisent alors, une fois.
//     html(slot) : le repli de cette plage (celle de together.js slotsOfWeek, ses pilotes dedans). act(b) : vrai quand le bouton est à lui.
import * as D from './dispos.js';
import {
  slotAt
} from './together.js';
import {
  possibleOn
} from './possible.js';
import {
  loadFleet,
  loadFlown
} from './possible_read.js';
import {
  assignFormHref
} from './todo.js';
import {
  TX as RTX
} from './register.js'; // « Voir les {n} suivantes » (jamais par une vue : la Semaine importe ce fichier, la boucle casserait son chargement)
import {
  LABELS
} from '../../frame/lib/mission_themes.js'; // les noms des familles, dans les quatre langues
import {
  fold,
  wireFolds
} from '../../frame/lib/fold.js';
import {
  fmtZ
} from '../../frame/lib/time.js';
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition

const esc = globalThis.FrameEsc,
  FIRST = 5, // les missions montrées d'office, et celles nommées pour une raison
  STEP = 20, // les suivantes, à chaque « Voir les {n} suivantes »
  OPEN = 'possible',
  ASIDE = 'possible-no';

/** Les textes, [fr, en, de, es]. */
export const TX = {
  title: ['Missions possibles sur cette plage', 'Possible missions on this slot', 'Mögliche Missionen in diesem Zeitfenster',
    'Misiones posibles en esta franja'
  ],
  by: ['acceptée par {p}', 'accepted by {p}', 'angenommen von {p}', 'aceptada por {p}'],
  byAll: ['acceptée par tous', 'accepted by all', 'von allen angenommen', 'aceptada por todos'],
  noType: ['Aucun type d’aéronef demandé', 'No aircraft type requested', 'Kein Luftfahrzeugtyp verlangt',
    'Ningún tipo de aeronave solicitado'
  ],
  freeAt: ['{k} libre à {h} : {r}', '{k} free at {h}: {r}', '{k} frei um {h}: {r}', '{k} libre a las {h}: {r}'],
  ofType: ['{k} : {r}', '{k}: {r}', '{k}: {r}', '{k}: {r}'], // une journée entière : aucune heure à juger
  others: ['{r} et {n} autres', '{r} and {n} more', '{r} und {n} weitere', '{r} y {n} más'], // deux au moins
  flown: ['Déjà volée par {p}', 'Already flown by {p}', 'Bereits geflogen von {p}', 'Ya volada por {p}'],
  none: ['Aucune mission à affecter ne convient à cette plage.', 'No mission to assign suits this slot.',
    'Keine zuzuweisende Mission passt in dieses Zeitfenster.', 'Ninguna misión por asignar conviene a esta franja.'
  ],
  training: ['Ces pilotes ont déclaré un vol d’exercice : aucune mission ne leur est proposée.',
    'These pilots declared a training flight: no mission is offered to them.',
    'Diese Piloten haben einen Übungsflug gemeldet: Ihnen wird keine Mission vorgeschlagen.',
    'Estos pilotos han declarado un vuelo de ejercicio: no se les propone ninguna misión.'
  ],
  noFleet: ['La flotte n’est pas encore sur ce poste : l’aéronef n’est pas vérifié.',
    'The fleet is not yet on this workstation: the aircraft is not checked.',
    'Die Flotte ist noch nicht auf diesem Rechner: Das Luftfahrzeug ist nicht geprüft.',
    'La flota aún no está en este equipo: la aeronave no se ha comprobado.'
  ],
  aside1: ['1 mission écartée', '1 mission set aside', '1 Mission ausgeschlossen', '1 misión descartada'],
  aside: ['{n} missions écartées', '{n} missions set aside', '{n} Missionen ausgeschlossen', '{n} misiones descartadas'],
  // chaque raison commence par son compte (mis en gras)
  family: ['{n} d’un genre qu’aucun de ces pilotes n’a déclaré : {m}', '{n} of a kind none of these pilots declared: {m}',
    '{n} einer Art, die keiner dieser Piloten gemeldet hat: {m}', '{n} de un género que ninguno de estos pilotos ha declarado: {m}'
  ],
  onlyAll: ['{n} d’un genre que seule la catégorie « {c} » accepte : {m}', '{n} of a kind only the category “{c}” accepts: {m}',
    '{n} einer Art, die nur die Kategorie „{c}“ annimmt: {m}', '{n} de un género que solo la categoría «{c}» acepta: {m}'
  ],
  type: ['{n} sans aéronef de son type dans la flotte : {m}', '{n} with no aircraft of its type in the fleet: {m}',
    '{n} ohne Luftfahrzeug ihres Typs in der Flotte: {m}', '{n} sin aeronave de su tipo en la flota: {m}'
  ],
  out: ['{n} dont l’aéronef est hors service : {m}', '{n} whose aircraft is out of service: {m}',
    '{n}, deren Luftfahrzeug außer Dienst ist: {m}', '{n} cuya aeronave está fuera de servicio: {m}'
  ],
  taken: ['{n} dont l’aéronef est déjà pris : {m}', '{n} whose aircraft is already taken: {m}',
    '{n}, deren Luftfahrzeug schon vergeben ist: {m}', '{n} cuya aeronave ya está asignada: {m}'
  ],
  takenBy: ['{r} est sur {m} à {h}', '{r} is on {m} at {h}', '{r} ist auf {m} um {h}', '{r} está en {m} a las {h}']
};

/** Le style, porté par la Semaine ; le chevron d'un repli est celui du design. */
export const STYLE = `
.cx{margin-top:4px;border-top:1px solid var(--sog-border)}
.cx>summary,.cx-no>summary{min-height:44px;display:flex;align-items:center;gap:6px;cursor:pointer}
.cx>summary{font-weight:700}
.cx-l{list-style:none;margin:0;padding:0}
.cx-l>li+li,.cx-no{border-top:1px solid var(--sog-border)}
.cx-a{display:block;min-height:44px;box-sizing:border-box;padding:8px 0;color:inherit;text-decoration:none}
.cx-a:hover .cx-t,.cx-a:focus-visible .cx-t{text-decoration:underline}
.cx-f{display:block;font-size:.85em;color:var(--sog-muted);margin-top:2px}
.cx p{margin:0 0 8px;font-size:.9em}
.cx .cx-k{white-space:nowrap}
.cx-more{min-height:44px;margin-bottom:8px}
`;

/** Un identifiant de mission ou une immatriculation ne se coupe pas à son tiret (texte déjà échappé). Le « \b » garde l'expression linéaire : sans lui,
 *  une longue suite de lettres coûtait le carré de sa longueur (Sécurisation, 02/01/2027). */
export const whole = html => html.replace(/\b[A-Z0-9]+(?:-[A-Z0-9]+)+/g, '<span class="cx-k">$&</span>');

/** Voir l'en-tête. */
export function createPossible(el, {
  ctx,
  t,
  lang,
  week,
  words,
  redraw
}) {
  const s = {
    alive: true,
    open: {
      [OPEN]: false,
      [ASIDE]: false
    },
    shown: FIRST,
    got: null, // { fleet, flown } : ce que ce poste tient, une fois lu
    wait: false,
    stale: false, // un fichier a changé pendant la lecture
    last: null, // le dernier calcul : { key, r }
    stops: []
  };
  const li = () => Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang())),
    names = l => new Intl.ListFormat(lang() === 'en' ? 'en-GB' : lang(), {
      type: 'conjunction'
    }).format(l),
    genre = f => LABELS[f]?.[li()] || f.slice(0, 40), // un genre inconnu de la suite : tel qu'écrit, borné
    /** Les premiers d'une liste : tous jusqu'à max + 1, sinon max « et {n} autres ». */
    some = (list, max) => list.length <= max + 1 ? list.join(', ') : t(TX.others, {
      r: list.slice(0, max).join(', '),
      n: list.length - max
    });

  /** Ce que ce poste tient de la flotte et des comptes rendus, lu une fois ; relu après un changement. */
  async function read() {
    if (s.got || s.wait) return;
    s.wait = true;
    const [fleet, flown] = await Promise.all([loadFleet(ctx), loadFlown(ctx.data)]);
    s.wait = false;
    if (!s.alive) return;
    if (s.stale) {
      s.stale = false;
      return read();
    }
    s.got = {
      fleet,
      flown
    };
    redraw();
  }

  /** Les missions de cette plage ; refait quand l'une des choses lues change, et après une minute (l'ordre suit l'heure). null : on ne sait pas. */
  function result(slot) {
    const w = week(),
      key = [slot.a, slot.b, w.models, w.index, w.reg.doc, s.got, Math.floor(Date.now() / 6e4)];
    if (s.last?.key.every((x, i) => x === key[i])) return s.last.r;
    let r = null;
    try {
      r = possibleOn({
        slot,
        models: w.models,
        occupied: w.occupied,
        cats: w.cats,
        index: w.index,
        register: w.reg.doc,
        ...s.got
      });
    } catch {
      r = null; // un registre dont une ligne casse le lecteur
    }
    s.last = {
      key,
      r
    };
    return r;
  }

  /** L'aéronef d'une mission, en mots. */
  function aircraftText(x, at) {
    const k = x.m.types.join(', ');
    if (!k) return t(TX.noType);
    if (!x.free) return k;
    return t(at === null ? TX.ofType : TX.freeAt, {
      k,
      h: at === null ? '' : fmtZ(at),
      r: some(x.free, 2)
    });
  }

  function rowHtml(x, slot, at) {
    const line = text => `<span class="cx-f">${whole(esc(text))}</span>`,
      who = x.all ? t(TX.byAll) : t(TX.by, {
        p: names(x.who)
      });
    return `<li><a class="cx-a" data-possible="${esc(x.m.id)}" href="${esc(assignFormHref(x.m, Date.now(), slotAt(slot)))}"><b class="cx-k">${esc(x.m.id)}</b> <span class="cx-t">${esc(x.m.title)}</span>${line([x.family && genre(x.family), who].filter(Boolean).join(' · '))}${line(aircraftText(x, at))}${x.by.length ? line(t(TX.flown, { p: names(x.by) })) : ''}</a></li>`;
  }

  /** Les missions écartées : comptées par raison, les premières nommées. */
  function asideHtml(no, cats) {
    if (!no.length) return '';
    const id = x => x.m.id,
      lines = [
        [TX.family, x => x.why === 'family' && !x.onlyAll, id],
        [TX.onlyAll, x => x.why === 'family' && x.onlyAll, id],
        [TX.type, x => x.why === 'type', x => `${id(x)} (${x.types.join(', ')})`],
        [TX.out, x => x.why === 'out', x => `${id(x)} (${x.reg})`],
        [TX.taken, x => x.why === 'taken', x => `${id(x)} (${t(TX.takenBy, { r: x.reg, m: x.mission, h: fmtZ(x.at) })})`]
      ].map(([row, is, say]) => [row, no.filter(is).map(say)]).filter(([, l]) => l.length);
    return fold({
      cls: 'cx-no',
      key: ASIDE,
      open: s.open[ASIDE],
      title: t(no.length === 1 ? TX.aside1 : TX.aside, {
        n: no.length
      }),
      body: lines.map(([row, l]) => `<p data-why>${whole(esc(t(row, {
        n: l.length,
        m: some(l, FIRST),
        c: D.shortLabel(D.catById(cats, 'tout'), li())
      }))).replace(/^\d+/, '<b>$&</b>')}</p>`).join('')
    });
  }

  /** Le contenu du repli, et son compte ; n null : pas encore, ou on ne sait pas. */
  function inside(slot) {
    const {
      reg,
      cats
    } = week(), say = (row, mark) => `<p data-${mark}>${esc(t(row))}</p>`;
    if (reg.state === 'missing') return {
      n: 0,
      body: say(words.none, 'none')
    };
    if (reg.failed) return {
      n: null,
      body: say(words.unread, 'unread')
    };
    if (reg.state !== 'ok' || !s.got) return {
      n: null,
      body: say(words.wait, 'wait')
    };
    const r = result(slot);
    if (!r) return {
      n: null,
      body: say(words.unread, 'unread')
    };
    const n = r.yes.length,
      shown = n === s.shown + 1 ? n : s.shown, // jamais « Voir les 1 suivantes »
      rest = n - shown;
    if (r.training) return {
      n,
      body: say(TX.training, 'training')
    };
    return {
      n,
      body: `${s.got.fleet ? '' : say(TX.noFleet, 'no-fleet')}${n ? `<ul class="cx-l">${r.yes.slice(0, shown).map(x => rowHtml(x, slot, r.at)).join('')}</ul>${rest > 0 ? `<button type="button" class="cx-more" data-do="possible-more">${esc(t(RTX.more, { n: Math.min(rest, STEP) }))}</button>` : ''}` : say(TX.none, 'none')}${asideHtml(r.no, cats)}`
    };
  }

  return {
    /** Retient les replis ouverts ; suit la flotte et les comptes rendus. */
    start() {
      s.stops.push(wireFolds(el, (k, open) => {
        if (k in s.open) s.open[k] = open;
      }, {
        get: k => s.open[k]
      }));
      for (const p of ['airline/', 'cr/reports/']) {
        const stop = ctx.data.watch(p, () => {
          if (s.wait) s.stale = true;
          else if (s.got) {
            s.got = null;
            if (el.querySelector('[data-fold="possible"]')) void read();
          }
        });
        if (typeof stop === 'function') s.stops.push(stop);
      }
    },
    stop() {
      s.alive = false;
      s.stops.forEach(f => f());
      s.stops = [];
    },
    /** Une autre plage : ses premières missions d'abord. */
    opened() {
      s.shown = FIRST;
      void read();
    },
    html(slot) {
      const {
        n,
        body
      } = inside(slot);
      return fold({
        cls: 'cx',
        key: OPEN,
        open: s.open[OPEN],
        title: `${t(TX.title)}${n === null ? '' : ` · ${n}`}`,
        body
      });
    },
    act(b) {
      if (b.dataset.do !== 'possible-more') return false;
      s.shown += STEP;
      redraw();
      return true;
    }
  };
}
