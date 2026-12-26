/* Couche de superposition d'un module fixe (INTEGRATION § 9.3), sortie de frame/app.js en bloc (commit de déplacement, 26 déc. 2026 : le plafond de taille, I65) : le même code,
 * sans changement de comportement. Script classique : window.FrameOverlay, chargé avant app.js.
 *
 * make(root, withFull, { icon, t, T, overlays, setFull, isFull }) → { api (ctx.overlay), host, paintFull, dispose, root } : ce que le cadre sait lui est passé — `icon(nom)` le symbole du design,
 * `t(ligne)` la traduction, `T` les textes du cadre (T.full.enter / T.full.leave), `overlays` l'ensemble des couches montées (la couche s'y ajoute, s'en retire à dispose()), `setFull(on)` et `isFull()`
 * le plein écran du cadre (le bouton qu'il ajoute à la colonne de droite). */
(() => {
  'use strict';
  /** Couche d'un module fixe : .f-overlay, frère de sa racine dans la vue, posée en pixels sur sa zone de carte (l'enfant de la
   *  racine qui prend la place : flex-grow > 0, sinon le premier visible ; over(el) pour dire laquelle). Deux colonnes, gauche
   *  et droite ; le bouton plein écran est la dernière case de la droite (withFull : pas dans un volet). Les colonnes restent
   *  dans la carte : jamais sur la feuille. Observateurs : taille (la carte change quand la feuille bouge) et enfants de la
   *  racine (la carte est ajoutée après le montage) ; la géométrie n'est écrite que si elle change. Retourne { api (ctx.overlay), host, paintFull, dispose }. */
  function make(root, withFull, {
    icon,
    t,
    T,
    overlays,
    setFull,
    isFull
  }) {
    const host = root.parentElement,
      box = document.createElement('div');
    box.className = 'f-overlay';
    box.hidden = true;
    box.innerHTML = '<div class="f-ov-col f-ov-left"></div><div class="f-ov-col f-ov-right"></div>';
    const [left, right] = box.children;
    let explicit = null,
      watched = null,
      dirty = true, // la zone couverte est à rechercher (enfants de la racine changés, over(), refresh())
      geom = '',
      raf = 0;
    const button = ({
      icon: name,
      label = '',
      onClick,
      pressed,
      side = 'right'
    } = {}) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'f-ov-btn';
      b.innerHTML = icon(name);
      b.title = label;
      b.setAttribute('aria-label', label);
      if (pressed !== undefined) b.setAttribute('aria-pressed', String(!!pressed));
      if (onClick) b.addEventListener('click', onClick);
      // le bouton plein écran reste le dernier de la colonne de droite, dans l'ordre du clavier comme à l'écran
      if (side !== 'left' && fbtn) right.insertBefore(b, fbtn);
      else(side === 'left' ? left : right).append(b);
      return b;
    };
    let fbtn = null;
    let fullShown = null;
    if (withFull) {
      fbtn = button({
        icon: 'maximize',
        label: t(T.full.enter),
        onClick: () => setFull(!isFull()),
        pressed: false
      });
      fbtn.classList.add('f-ov-full');
    }
    /** Zone couverte : celle que dit le module, sinon l'enfant de la racine qui grandit (la carte), sinon le premier visible. */
    const targetOf = () => {
      if (explicit?.isConnected) return explicit;
      const kids = [...root.children].filter(c => c.offsetHeight >= 40 && getComputedStyle(c).position !== 'absolute');
      return kids.find(c => getComputedStyle(c).flexGrow > 0) || kids[0] || null;
    };
    const place = () => {
      raf = 0;
      if (!box.isConnected) return;
      const tg = !dirty && watched?.isConnected && watched.offsetHeight >= 40 ? watched : targetOf();
      dirty = false;
      if (tg !== watched) {
        if (watched) ro.unobserve(watched);
        watched = tg;
        if (tg) ro.observe(tg);
      }
      if (box.hidden !== !tg) box.hidden = !tg;
      if (!tg) return;
      const h = host.getBoundingClientRect(),
        r = tg.getBoundingClientRect(),
        g = [r.top - h.top - host.clientTop, r.left - h.left - host.clientLeft, r.width, r.height].map(v => Math.round(v * 10) / 10)
        .join(' ');
      if (g === geom) return;
      geom = g;
      const [top, lft, w, ht] = g.split(' ');
      box.style.cssText = `top:${top}px;left:${lft}px;width:${w}px;height:${ht}px`;
    };
    const later = () => raf ||= requestAnimationFrame(place);
    const ro = new ResizeObserver(later),
      mo = new MutationObserver(() => {
        dirty = true;
        later();
      });
    ro.observe(root);
    mo.observe(root, {
      childList: true
    });
    host.append(box);
    later();
    const o = {
      host,
      root, // SOG-0874 : la racine du module : la couche d'une page gardée reste avec elle (dropOverlays(host, spare))
      /** Bouton plein écran : icône, nom et état d'après le plein écran en cours (écrit seulement si cela change). */
      paintFull(on) {
        if (!fbtn || fullShown === on) return;
        fullShown = on;
        fbtn.innerHTML = icon(on ? 'minimize' : 'maximize');
        const label = t(on ? T.full.exit : T.full.enter);
        fbtn.title = label;
        fbtn.setAttribute('aria-label', label);
        fbtn.setAttribute('aria-pressed', String(on));
      },
      dispose() {
        ro.disconnect();
        mo.disconnect();
        if (raf) cancelAnimationFrame(raf);
        box.remove();
        overlays.delete(o);
      },
      /** Ce que le module reçoit (ctx.overlay). */
      api: Object.freeze({
        left,
        right,
        button,
        over: el => {
          explicit = el || null;
          dirty = true;
          later();
        },
        refresh: () => {
          dirty = true;
          later();
        },
        get full() {
          return document.documentElement.classList.contains('f-full');
        }
      })
    };
    overlays.add(o);
    o.paintFull(document.documentElement.classList.contains('f-full'));
    return o;
  }

  window.FrameOverlay = Object.freeze({
    make
  });
})();
