// V3 data — Maintenance › Cartes, volet « Planches » : la relecture d'UNE carte dont la page n'a pas été mesurée (la lecture n'a pas gardé sa boîte). Elle est relue quand le pilote
// l'ouvre (AeroDB.chartsRetry({ sha256, signal })), une fois ; la lecture, l'attente d'un lanceur pris et l'échec avec sa cause se disent UNE fois, dans la zone du dessin, là où la
// carte va apparaître (le volet des gestes peut être sous l'écran à 390 px) ; l'échec porte « Réessayer ». Aucun appel ne part d'un minuteur ni d'un chargement : seulement de l'ouverture
// de la carte ou de « Réessayer » ; le signal tombe quand la carte change ou que la page se ferme ; une carte dont la dernière lecture a échoué n'est pas relue seule à la réouverture.
// Sécurisation, 19 déc. 2026 : une carte par geste, une demande en vol, jamais une boucle.
// Le rang (l'utilisateur, 20 déc. 2026 : la réactivité est une affaire de performance) : la relecture née de l'OUVERTURE porte `auto: true` — elle ne peut que baisser le rang de la demande,
// n'attend jamais le lanceur (occupé : `busy` tout de suite, dit sans être mémorisé : la carte est redemandée à sa prochaine ouverture, aucune minuterie) et ne prend aucune place des gestes ;
// « Réessayer » est un geste : il n'envoie jamais la clé, attend son tour et le dit.
//
// API : createReread(me, h) → { text(c), dimmed(c), draw(), read(c, manual), reset(), view(c) } ; `me` : l'état de l'écran monté (key, plate, off, ctx) ;
//   `h` : { current(), card(key), redraw(), reload(), node(), t, TXP, M } — l'écran garde son état, ce module garde celui de la relecture.
import {
  keptState
} from '../../frame/lib/kept_charts.js';
import {
  retryKept
} from './planches_kept.js';

/** Au-delà de ce délai, une relecture qui dure dit que le lanceur finit un autre travail (rien ne le dit avant que la promesse se résolve). */
const WAIT_SAYS_MS = 3000;

/** La relecture d'un écran monté. */
export function createReread(me, h) {
  const {
    t,
    TXP,
    M
  } = h;
  let again =
    null, // { key, waiting } pendant la lecture, { key, failed: { state, reason } } après un échec, { key, busy: true } si le lanceur était pris, null sinon
    ctl = null; // le signal de la demande en cours : il tombe quand la carte change ou que la page se ferme
  const done = new Set(), // les cartes relues avec succès pendant cette visite
    failed = new Map(), // les cartes dont la dernière lecture a échoué : jamais relues seules, « Réessayer » les relance
    live = () => h.current() === me;

  /** Le texte de la relecture de la carte `c` : la lecture, l'attente d'un lanceur pris, ou l'échec avec sa cause ; '' quand elle ne concerne pas cette carte. */
  function text(c) {
    if (!again || again.key !== M.keyOf(c)) {
      // une page lue sans cadre (`no-frame`) : sa cause, celle du bloc d'état, dite dans la zone du dessin
      const noFrame = c.cause === 'no-frame' && !Array.isArray(c.box);
      return noFrame ? M.fill(t(TXP.uncalibrated), {
        why: t(TXP.causes['no-frame'])
      }) : '';
    }
    if (again.busy) return t(TXP.kept.busy);
    if (again.failed) {
      const st = keptState({
        why: 'failed',
        icao: c.icao,
        kind: c.kind,
        reason: again.failed.reason
      });
      return st ? t(st.line).replace('{s}', M.titleOf(c, t, TXP, M.severalOf(me.cards, c.sha256))) : t(TXP.unavailable);
    }
    return t(again.waiting ? TXP.kept.waiting : TXP.reading);
  }

  /** La carte `c` se relit-elle en ce moment (le bloc de son ancien état est alors estompé) ? */
  const dimmed = c => !!again && !again.failed && !again.busy && again.key === M.keyOf(c);

  /** Redessine le volet et dit la relecture dans la zone du dessin, avec « Réessayer » après un échec. */
  function draw() {
    h.redraw();
    const c = h.card(me.key),
      msg = h.node();
    if (!msg || !c || !me.plate || me.plate.ok || !me.plate.noBox)
      return; // une autre phrase de la zone (une page illisible) reste celle du dessin
    const words = text(c);
    msg.textContent = words;
    msg.hidden = !words;
    if (words && (again?.failed || again?.busy)) { // la cause et sa sortie ensemble, visibles dans la zone du dessin
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'f-btn';
      b.dataset.againRetry = '';
      b.textContent = t(TXP.retry);
      msg.append(b);
    }
  }

  /** La carte change : l'attente de l'ancienne tombe, sans rien dire. */
  function reset() {
    ctl?.abort();
    again = null;
  }

  /** Relire UNE carte (AeroDB.chartsRetry({ sha256, signal }), avec `auto: true` quand elle vient de l'ouverture) : l'appel vient de l'ouverture de la carte par le pilote ou de son
   *  « Réessayer » (`manual`), jamais d'un minuteur ni d'un chargement. → true quand la carte a sa boîte (la page est redessinée par le rechargement de la file). */
  async function read(c, manual = false) {
    const key = M.keyOf(c),
      auto = !manual; // le geste n'envoie jamais la clé : seule l'ouverture prend le rang bas
    if (manual) failed.delete(key);
    if (done.has(key) && !failed.has(key)) failed.set(key, {
      reason: 'unknown'
    }); // lue de nouveau et toujours sans boîte : dit, jamais relue en boucle
    if (failed.has(key) || !/^[0-9a-f]{64}$/.test(c.sha256)) {
      again = {
        key,
        failed: failed.get(key) || {
          reason: 'unknown'
        }
      };
      draw();
      return false;
    }
    ctl?.abort();
    const mine = new AbortController(),
      timer = auto ? 0 : setTimeout(() => {
        // le geste attend son tour derrière le lanceur ; la lecture de l'ouverture, elle, ne l'attend jamais (une lecture qui dure n'est pas une attente)
        if (live() && !mine.signal.aborted && again?.key === key && !again.failed) {
          again.waiting = true;
          draw();
        }
      }, WAIT_SAYS_MS);
    ctl = mine;
    me.off.signal.addEventListener('abort', () => mine.abort(), {
      once: true
    });
    again = {
      key,
      waiting: false
    };
    draw();
    const r = await retryKept(me.ctx.aerodb, {
      sha256: c.sha256,
      signal: mine.signal,
      ...(auto ? {
        auto: true
      } : {})
    });
    clearTimeout(timer);
    if (!live() || mine.signal.aborted || me.key !== key || r.state === 'aborted') return false;
    if (r.state === 'ok' && !r.failed) {
      done.add(key);
      again = null;
      await h.reload(); // la file relue : la page a sa boîte, et le rechargement la montre
      return true;
    }
    if (auto && r.state === 'busy') { // le lanceur est pris : dit, jamais mémorisé (la carte est redemandée à sa prochaine ouverture)
      again = {
        key,
        busy: true
      };
      draw();
      return false;
    }
    failed.set(key, {
      state: r.state,
      reason: r.reason
    });
    again = {
      key,
      failed: failed.get(key)
    };
    draw();
    return false;
  }
  /** La carte `c` telle que l'écran la dit : une page sans cause dont la relecture a échoué porte `readFailed` (l'état est alors l'échec, partout) ; toute autre carte est rendue
   *  telle quelle. Une copie : la carte de la file n'est jamais changée. */
  const view = c => c.status === 'uncalibrated' && !c.cause && failed.has(M.keyOf(c)) ? {
    ...c,
    readFailed: true
  } : c;
  return {
    text,
    dimmed,
    draw,
    read,
    reset,
    view
  };
}
