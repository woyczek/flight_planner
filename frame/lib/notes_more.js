// V3 frame/lib (propriétaire : frame) — la pile de notes flottantes ne s'allonge jamais sans fin (SOG-0886, l'ergonome) : un écran montre TROIS notes au plus, les autres attendent leur tour et sont dites
// en une pastille « +n » au bout de la pile ; un téléphone en montre une seule, sans pastille (SOG-0131). Code sans stockage ; script classique (window.FrameNotesMore), chargé avant app.js.
//
// API : cap() → combien de notes sont visibles à la fois (une sur un téléphone, VISIBLE sur un écran) ; paint(box, n, t) → pose, met à jour ou ôte la pastille « +n » dans `box` (la pile #fNotes) : n notes en attente,
//   jamais sur un téléphone ; n'écrit que si le texte change ; tap(n, o, drop) → rend `n` : avec o.tap (SOG-0381, une fonction sans argument) le TEXTE de la note devient un vrai bouton (son nom est le texte, le clavier l'atteint),
//   dont le toucher ferme la note (`drop`) puis appelle o.tap ; sans o.tap, la note reste telle quelle.
// apart(), stacked(box), replaceGesture(box, queue), yields(shown, kind, o) → la place de la note d'un geste (notify, at: 'gesture').
(function() {
  'use strict';
  const VISIBLE = 3,
    T = {
      more: ['{n} autres notifications en attente', '{n} more notifications waiting', '{n} weitere Meldungen warten',
        '{n} notificaciones más en espera'
      ]
    };

  const land = () => document.documentElement.classList.contains('f-land'),
    portrait = () => matchMedia('(max-width: 760px)').matches && !land(), // un téléphone debout : une note, jamais de pastille (SOG-0131)
    cap = () => portrait() || land() ? 1 :
    VISIBLE; // un téléphone en paysage : une note aussi, mais la pastille « +n » reste à côté d'elle

  // SOG-0886 / N206 : la pile des notes (à l'ordinateur : en haut à droite sous l'en-tête) ne couvre jamais un contrôle que le pilote touche. Elle cherche la place libre la plus proche de la sienne
  // PAR LE CALCUL (les boîtes des contrôles compacts de la page, une fois, à chaque changement de la pile ; aucune écriture dans la page) : plus bas, ou plus à gauche, contre le bord d'un contrôle ;
  // sans contrôle sous elle, elle reste où le CSS la met (les variables --f-nt et --f-nr n'existent pas). Un téléphone (la pile en bas, au centre) n'en a pas besoin : ses contrôles sont hors d'elle.
  const DOCK = '(min-width: 761px)',
    CONTROLS = 'button, a[href], input:not([type=hidden]), select, textarea, summary, [role=tab], [role=button]',
    // SOG-0886 (l'ergonome, 13/12) : une tuile de chiffres (.f-tiles > *) se lit comme un contrôle se touche : la pile ne la couvre pas non plus ; elle est large (jusqu'à 360 px) : la mesure « compact » ne
    // la concerne pas, seule la tuile est retenue, jamais la grille entière
    TILES = '.f-tiles > *',
    GAP = 8;
  const compact = r => r.width > 0 && r.height > 0 && r.width <= 240 && r.height <=
    96; // un contrôle, pas une rangée entière qui se touche

  function dodge(box) {
    const set = (k, v) => {
      if (v === '' ? box.style.getPropertyValue(k) !== '' : box.style.getPropertyValue(k) !== v) v === '' ? box.style.removeProperty(
        k) : box.style.setProperty(k, v);
    };
    if (!box.childElementCount || !matchMedia(DOCK).matches || land()) {
      set('--f-nt', '');
      set('--f-nr', '');
      return;
    }
    set('--f-nt', ''); // la place du CSS d'abord : c'est d'elle qu'on part
    set('--f-nr', '');
    const R = box.getBoundingClientRect(),
      vw = innerWidth,
      vh = innerHeight,
      defTop = R.top,
      defRight = vw - R.right,
      ctl = [...document.querySelectorAll(`${CONTROLS}, ${TILES}`)].filter(el => !box.contains(el)).map(el => [el, el.getBoundingClientRect()])
      .filter(([el, r]) => (compact(r) || el.matches(TILES) && r.width > 0 && r.height > 0) && r.bottom > 0 && r.top < vh && r.right >
        0 && r.left < vw && r.bottom > defTop).map(([, r]) => r);
    const hits = (top, right) => ctl.reduce((n, r) => n + (r.left < vw - right && r.right > vw - right - R.width && r.top < top + R
      .height && r.bottom > top ? 1 : 0), 0);
    if (!hits(defTop, defRight)) return;
    const tops = [...new Set([defTop, ...ctl.map(r => Math.ceil(r.bottom + GAP))])].filter(v => v >= defTop && v + R.height <= vh - GAP)
      .sort((a, b) => a -
        b
      ), // SOG-0886 : la place libre se cherche aussi bas qu'il le faut le long du bord droit (la page entière), jamais dans les seize premières seulement
      rights = [...new Set([defRight, ...ctl.map(r => Math.ceil(vw - r.left + GAP))])].filter(v => v >= defRight && vw - v - R.width >=
        GAP).sort((a, b) => a - b).slice(0, 16);
    let best = null;
    for (const tp of tops)
      for (const rt of rights) {
        const n = hits(tp, rt),
          d = tp - defTop + rt - defRight;
        if (!best || n < best.n || n === best.n && d < best.d) best = {
          tp,
          rt,
          n,
          d
        };
      }
    if (best && best.n < hits(defTop, defRight)) {
      set('--f-nt', `${best.tp}px`);
      set('--f-nr', `${best.rt}px`);
    }
  }

  function paint(box, n, t) {
    let chip = box.querySelector('[data-more]');
    if (portrait() || n < 1) {
      chip?.remove();
      return void dodge(box);
    }
    if (!chip) {
      chip = document.createElement('div');
      chip.className = 'f-notes-more';
      chip.dataset.more = '';
      chip.setAttribute('role', 'status');
      box.append(chip);
    }
    const label = t(T.more).replace('{n}', n);
    if (chip.dataset.n !== String(n)) {
      chip.dataset.n = n;
      chip.textContent = `+${n}`;
    }
    if (chip.title !== label) {
      chip.title = label;
      chip.setAttribute('aria-label', label);
    }
    dodge(box);
  }

  function tap(n, o, drop) {
    const s = typeof o?.tap === 'function' && n.querySelector('span');
    if (!s) return n;
    const b = document.createElement('button');
    b.type = 'button';
    b.dataset.tap = '';
    b.textContent = s.textContent;
    b.onclick = () => {
      drop();
      o.tap();
    };
    s.replaceWith(b);
    return n;
  }
  // Une note qui RÉPOND à un geste (notify, at: 'gesture' : « Annuler » d'un verdict). À l'ordinateur elle est en bas (frame.css), à part de la pile du haut : elle n'y prend
  // pas de place. Au téléphone, debout ou couché, tout est en bas : elle prend la place de la note montrée, sauf d'une erreur.
  const apart = () => matchMedia(DOCK).matches && !land();
  /** Les notes de la pile (celles qui comptent pour cap()). */
  const stacked = box => [...box.querySelectorAll('.f-note')].filter(n => !(n.dataset.at && apart()));
  /** Une seule note de geste à la fois : la précédente part, montrée ou en file. */
  function replaceGesture(box, queue) {
    for (const old of box.querySelectorAll('.f-note[data-at="gesture"]')) old.remove();
    for (let i = queue.length - 1; i >= 0; i--)
      if (queue[i].o.at === 'gesture') queue.splice(i, 1);
  }
  /** La note montrée qui cède sa place à la nouvelle (kind, o), ou undefined. */
  const yields = (shown, kind, o) => shown.find(s => {
    if (o.at === 'gesture') return s.dataset.kind !== 'err'; // la réponse à un geste passe devant tout, sauf une erreur
    if (kind === 'err' && s.dataset.kind !== 'err') return true;
    return s._note.o.action && !o.action && !s.dataset.at; // une note à action ne bloque pas ; celle d'un geste reste
  });
  window.FrameNotesMore = Object.freeze({
    paint,
    tap,
    cap,
    apart,
    stacked,
    replaceGesture,
    yields
  });
})();
