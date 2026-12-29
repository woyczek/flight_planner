// V3 fuel — l'ouverture regroupe ses entrées tardives (SOG-0750, la règle de l'ergonome du 30 nov. 2026). Le premier devis se calcule
// tout de suite avec ce qui est sur l'appareil, mais HORS du premier affichage (la page se dessine d'abord, sa place réservée) ; pendant
// l'ouverture, les rafraîchissements suivants attendent les entrées tardives (le dégagement, la météo des terrains et les vents prévus) :
// UN recalcul et UN redessin quand toutes sont arrivées ou ont échoué (un échec compte comme une arrivée), au plus tard à `wait` ms. Les
// entrées encore attendues à cette échéance (un poste chargé : le dégagement lu à 3,5 s, F369) sont regroupées à leur tour : UN redessin de
// plus quand la dernière arrive, au plus tard `wait` ms après l'échéance — jamais un par entrée (le relais, 29 déc. 2026). Après, une entrée
// qui arrive recalcule comme avant ; un geste du pilote termine l'attente aussitôt (il calcule avec ce qui est là). Aucune mémoire : le
// devis garde la sienne (SOG-0435, quote_calc.js). Ce fichier ne lit que ses arguments ; aucune écriture.
//
// API : createBatch({ wait, expect, run, later }) → { hold(), done(kind), end(), stop(), open } ; widthGate(el)
//   expect() → les entrées tardives attendues pour CE vol ('altn', 'wx', 'route' : la première lecture de la route), lue au premier
//   rafraîchissement (le vol est alors connu) ;
//   run() : le rafraîchissement lui-même (sans attente) ; later(f) : f après le premier affichage (par défaut : l'image suivante, puis une
//   tâche ; au plus tard 100 ms, pour une page cachée qui ne dessine pas).
//   hold() → vrai si ce rafraîchissement attend (le premier, renvoyé après l'affichage ; les suivants, regroupés) ; faux : il a lieu.
//   done(kind) → vrai pendant l'ouverture et pendant le regroupement des retardataires : l'entrée (arrivée ou en échec) est remise au
//   regroupement, qui la dessinera — l'appelant ne rafraîchit pas lui-même (sinon un dessin de plus, F369) ; la dernière déclenche le
//   rafraîchissement regroupé. Faux après. `open` est vrai tant que l'un ou l'autre regroupement court (la page gardée, keep.js).
//   widthGate(el) → f(entrées du ResizeObserver) : vrai seulement quand la LARGEUR du contenu change, la première observation (celle
//   de la largeur déjà dessinée) comprise : elle ne redessine rien.
//   end() : un geste du pilote — l'attente finit, le rafraîchissement attendu a lieu tout de suite. stop() : le démontage, rien de plus.

/** Après le premier affichage : l'image suivante puis une tâche, ou 100 ms au plus (une seule fois). */
function afterPaint(f) {
  let done = false;
  const go = () => done || (done = true, f());
  if (typeof requestAnimationFrame === 'function') requestAnimationFrame(() => setTimeout(go, 0));
  setTimeout(go, 100);
}

/** Le regroupement de l'ouverture (voir l'en-tête). */
export function createBatch({
  wait = 2500,
  expect = () => [],
  run,
  later = afterPaint
}) {
  let open = true,
    first = true,
    wanted = false,
    need = null,
    timer = null,
    late = false; // les retardataires de l'échéance, regroupés à leur tour
  const lateEnd = flush => {
    if (!late) return;
    late = false;
    clearTimeout(timer);
    if (flush && wanted) run();
    wanted = false;
  };
  const close = (flush, due = false) => {
    if (!open) return;
    open = false;
    clearTimeout(timer);
    if (flush && wanted) run();
    wanted = false;
    if (!due || !need?.size) return; // un geste, ou plus rien d'attendu : après, comme avant
    late = true; // l'échéance passée avec des entrées encore en route : elles se dessinent ensemble, une fois
    timer = setTimeout(() => lateEnd(true), wait);
  };
  return {
    get open() {
      return open || late;
    },
    hold() {
      if (!open) return false;
      if (first) {
        first = false;
        need = new Set((expect() || []).filter(Boolean));
        timer = setTimeout(() => close(true, true), wait);
        later(() => open ? (wanted = false, run()) : null);
        wanted = true; // le premier devis attend l'affichage ; un geste avant lui le fait partir aussitôt (end)
        return true;
      }
      if (!need.size) {
        close(false); // plus rien d'attendu : CE rafraîchissement est celui qui regroupe
        return false;
      }
      wanted = true;
      return true;
    },
    done(kind) {
      if (open && need) {
        need.delete(kind);
        wanted = true; // une entrée arrivée veut son recalcul : le regroupement le fait
        if (!need.size) close(true);
        return true;
      }
      if (!late || !need.has(kind)) return false; // après l'échéance, seules les entrées encore attendues sont regroupées
      need.delete(kind);
      wanted = true;
      if (!need.size) lateEnd(true);
      return true;
    },
    end: () => (close(true), lateEnd(true)),
    stop: () => (close(false), lateEnd(false))
  };
}

/** La largeur du contenu de `el`, arrondie (celle que donne contentRect du ResizeObserver). */
function contentWidth(el) {
  const cs = getComputedStyle(el),
    px = k => parseFloat(cs[k]) || 0;
  return Math.round(el.getBoundingClientRect().width - px('paddingLeft') - px('paddingRight') - px('borderLeftWidth') - px(
    'borderRightWidth'));
}

/** Le filtre du ResizeObserver (voir l'en-tête) : part de la largeur au montage. */
export function widthGate(el) {
  let w = contentWidth(el);
  return es => {
    const n = Math.round(es.at(-1)?.contentRect?.width || 0);
    if (n === w) return false;
    w = n;
    return true;
  };
}
