/* Couche de superposition d'un module fixe (INTEGRATION § 9.3), sortie de frame/app.js (26 déc. 2026 : le plafond de taille, I65) puis mise en classe (28 déc. 2026, le tableau D4 du 20/12 :
 * « 14 couches », la classe au second commit) : le même comportement. Script classique : window.FrameOverlay, chargé avant app.js.
 *
 * make(root, withFull, { icon, t, T, overlays, setFull, isFull }) → une couche { api (ctx.overlay), host, paintFull, dispose, root } : ce que le cadre sait lui est passé — `icon(nom)` le symbole du design,
 * `t(ligne)` la traduction, `T` les textes du cadre (T.full.enter / T.full.leave), `overlays` l'ensemble des couches montées (la couche s'y ajoute, s'en retire à dispose()), `setFull(on)` et `isFull()`
 * le plein écran du cadre (le bouton qu'il ajoute à la colonne de droite). */
(() => {
  'use strict';
  /** Couche d'un module fixe : .f-overlay, frère de sa racine dans la vue, posée en pixels sur sa zone de carte (l'enfant de la
   *  racine qui prend la place : flex-grow > 0, sinon le premier visible ; over(el) pour dire laquelle). Deux colonnes, gauche
   *  et droite ; le bouton plein écran est la dernière case de la droite (withFull : pas dans un volet). Les colonnes restent
   *  dans la carte : jamais sur la feuille. Observateurs : taille (la carte change quand la feuille bouge) et enfants de la
   *  racine (la carte est ajoutée après le montage) ; la géométrie n'est écrite que si elle change. Porte { api (ctx.overlay), host, root, paintFull, dispose }. */
  class Overlay {
    constructor(root, withFull, {
      icon,
      t,
      T,
      overlays,
      setFull,
      isFull
    }) {
      this.root = root; // SOG-0874 : la racine du module : la couche d'une page gardée reste avec elle (dropOverlays(host, spare))
      this.host = root.parentElement;
      this.icon = icon;
      this.t = t;
      this.T = T;
      this.overlays = overlays;
      this.box = document.createElement('div');
      this.box.className = 'f-overlay';
      this.box.hidden = true;
      this.box.innerHTML = '<div class="f-ov-col f-ov-left"></div><div class="f-ov-col f-ov-right"></div>';
      [this.left, this.right] = this.box.children;
      this.explicit = null;
      this.watched = null;
      this.dirty = true; // la zone couverte est à rechercher (enfants de la racine changés, over(), refresh())
      this.geom = '';
      this.raf = 0;
      this.fbtn = null;
      this.fullShown = null;
      if (withFull) {
        this.fbtn = this.addButton({
          icon: 'maximize',
          label: t(T.full.enter),
          onClick: () => setFull(!isFull()),
          pressed: false
        });
        this.fbtn.classList.add('f-ov-full');
      }
      this.ro = new ResizeObserver(() => this.later());
      this.mo = new MutationObserver(() => {
        this.dirty = true;
        this.later();
      });
      this.ro.observe(root);
      this.mo.observe(root, {
        childList: true
      });
      this.host.append(this.box);
      this.later();
      /** Ce que le module reçoit (ctx.overlay). */
      this.api = Object.freeze({
        left: this.left,
        right: this.right,
        button: opts => this.addButton(opts),
        over: el => {
          this.explicit = el || null;
          this.dirty = true;
          this.later();
        },
        refresh: () => {
          this.dirty = true;
          this.later();
        },
        get full() {
          return document.documentElement.classList.contains('f-full');
        }
      });
      overlays.add(this);
      this.paintFull(document.documentElement.classList.contains('f-full'));
    }
    addButton({
      icon: name,
      label = '',
      onClick,
      pressed,
      side = 'right'
    } = {}) {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'f-ov-btn';
      b.innerHTML = this.icon(name);
      b.title = label;
      b.setAttribute('aria-label', label);
      if (pressed !== undefined) b.setAttribute('aria-pressed', String(!!pressed));
      if (onClick) b.addEventListener('click', onClick);
      // le bouton plein écran reste le dernier de la colonne de droite, dans l'ordre du clavier comme à l'écran
      if (side !== 'left' && this.fbtn) this.right.insertBefore(b, this.fbtn);
      else(side === 'left' ? this.left : this.right).append(b);
      return b;
    }
    /** Zone couverte : celle que dit le module, sinon l'enfant de la racine qui grandit (la carte), sinon le premier visible. */
    targetOf() {
      if (this.explicit?.isConnected) return this.explicit;
      const kids = [...this.root.children].filter(c => c.offsetHeight >= 40 && getComputedStyle(c).position !== 'absolute');
      return kids.find(c => getComputedStyle(c).flexGrow > 0) || kids[0] || null;
    }
    place() {
      this.raf = 0;
      const box = this.box;
      if (!box.isConnected) return;
      const tg = !this.dirty && this.watched?.isConnected && this.watched.offsetHeight >= 40 ? this.watched : this.targetOf();
      this.dirty = false;
      if (tg !== this.watched) {
        if (this.watched) this.ro.unobserve(this.watched);
        this.watched = tg;
        if (tg) this.ro.observe(tg);
      }
      if (box.hidden !== !tg) box.hidden = !tg;
      if (!tg) return;
      const h = this.host.getBoundingClientRect(),
        r = tg.getBoundingClientRect(),
        g = [r.top - h.top - this.host.clientTop, r.left - h.left - this.host.clientLeft, r.width, r.height].map(v => Math.round(v *
          10) / 10)
        .join(' ');
      if (g === this.geom) return;
      this.geom = g;
      const [top, lft, w, ht] = g.split(' ');
      box.style.cssText = `top:${top}px;left:${lft}px;width:${w}px;height:${ht}px`;
    }
    later() {
      this.raf ||= requestAnimationFrame(() => this.place());
    }
    /** Bouton plein écran : icône, nom et état d'après le plein écran en cours (écrit seulement si cela change). */
    paintFull(on) {
      if (!this.fbtn || this.fullShown === on) return;
      this.fullShown = on;
      this.fbtn.innerHTML = this.icon(on ? 'minimize' : 'maximize');
      const label = this.t(on ? this.T.full.exit : this.T.full.enter);
      this.fbtn.title = label;
      this.fbtn.setAttribute('aria-label', label);
      this.fbtn.setAttribute('aria-pressed', String(on));
    }
    dispose() {
      this.ro.disconnect();
      this.mo.disconnect();
      if (this.raf) cancelAnimationFrame(this.raf);
      this.box.remove();
      this.overlays.delete(this);
    }
  }
  window.FrameOverlay = Object.freeze({
    make: (root, withFull, deps) => new Overlay(root, withFull, deps)
  });
})();
