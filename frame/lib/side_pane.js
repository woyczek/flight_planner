/* Le volet (vue double, grand écran ≥ 980 px), sorti de frame/app.js (29 déc. 2026, la mise en classes de la navigation : déplacement seul, le même comportement). Script classique :
 * window.FrameSidePane, chargé avant app.js.
 *
 * Le module courant à gauche, un second à droite (volet) ; chacun est un mount() ordinaire avec son propre ctx, les deux ne se parlent qu'à travers les enregistrements partagés
 * (pilot/<tri>/current_flight.json, watch) ; sur téléphone, rien ne change. Volet ouvert par module : device/layout.json ({ panes: { fuel: 'maps' } }), adresse #fuel?with=maps.
 *
 * La classe tient le volet ouvert (`pane` : { id, mod, el, sec, life, ready, keep, meta, ctx }) et la disposition gardée (`layout`). Elle n'appelle ni la navigation, ni les écrans du cadre, ni le
 * menu, et ne remonte jamais vers eux : ce qu'elle lit du cadre (le module courant, l'écran du cadre ouvert) lui est donné en lecture ; ce qu'elle écrit se borne au volet, à device/layout.json
 * et à l'événement « frame-layout ». Un volet suspendu passe par la mémoire des pages gardées (kept_pages.js) qui lui est donnée.
 * Ce que le cadre lui donne à la construction (env) :
 *   $, t, T, esc, icons()           le DOM du cadre, la traduction, ses textes, l'échappement, la bibliothèque d'icônes (lue à l'usage : elle arrive après le démarrage)
 *   notify, APP, isModule           l'avertissement flottant, l'application, « cet id est-il un module »
 *   wide, wideAuto                  les deux largeurs (≥ 980 px : le volet existe ; ≥ 1200 px : un module qui en propose un l'ouvre de lui-même)
 *   current(), over()               le module courant et l'écran du cadre ouvert par-dessus (lecture seule)
 *   ctxFor, importModule, mountSig  le contexte d'un module, son import, la signature de ce qu'il lit à son montage
 *   toggle()                        le geste du bouton et de la croix, tel que le cadre le fait (il réécrit l'adresse retenue après le volet)
 *   kept, forget(key), dropOverlays la mémoire des pages gardées, la déclaration « non enregistré » qui tombe, les couches de superposition
 *   own                             l'adaptateur du cadre (device/layout.json) */
(() => {
  'use strict';
  class SidePane {
    constructor(env) {
      this.env = env;
      this.pane = null; // { id, mod, el }
      this.layout = {};
    }
    /** Volet voulu pour un module : l'adresse (?with=), sinon le choix gardé (y compris « fermé »), sinon son volet
     *  proposé sur un écran d'au moins 1200 px. */
    wanted(entry, query = {}) {
      const {
        isModule,
        wideAuto
      } = this.env;
      return isModule(query.with) && query.with !== entry.id ? query.with : entry.id in this.layout ? this.layout[entry.id] : entry
        .pane && wideAuto.matches ? entry.pane : '';
    }
    /** Ferme le volet ; son module n'est démonté que s'il est arrivé (une navigation pendant son import le trouve à null :
     *  open voit alors le volet fermé et ne le monte pas). */
    close(keep = false) {
      const {
        $,
        kept,
        forget,
        dropOverlays
      } = this.env;
      if (!this.pane) return;
      // SOG-0874 : un volet dont le module est gardé (meta.keepAlive) est suspendu, pas démonté, quand on le quitte en changeant de page ; fermé au geste (×, bascule) il est démonté pour de bon
      if (keep && this.pane.keep && this.pane.ready && !this.pane.life.signal.aborted) {
        const p = this.pane;
        this.pane = null;
        p.el.remove();
        $('fView').classList.remove('f-split');
        kept.suspend(p, [p.el], `${p.id}#pane`);
        this.changed();
        return;
      }
      forget(`${this.pane.id}#pane`);
      this.pane.life?.abort();
      try {
        this.pane.mod?.unmount?.();
      } catch (e) {
        console.error(e);
      }
      dropOverlays(this.pane.el);
      this.pane.el.remove();
      this.pane = null;
      $('fView').classList.remove('f-split');
      this.changed();
    }
    /** Vue double changée (volet ouvert ou fermé) : événement « frame-layout » { main, pane } (ctx.layout le suit). */
    changed() {
      window.dispatchEvent(new CustomEvent('frame-layout', {
        detail: {
          main: this.env.current()?.id || null,
          pane: this.pane?.id || null
        }
      }));
    }
    /** Module monté à côté de id dans la vue double (le volet pour le module courant, et l'inverse), sinon null. */
    beside(id) {
      const current = this.env.current();
      return !this.pane || !current ? null : id === current.id ? this.pane.id : id === this.pane.id ? current.id : null;
    }
    /** Monte le module paneId à côté du module courant (seulement sur grand écran). */
    async open(entry, paneId) {
      const {
        $,
        t,
        T,
        notify,
        APP,
        wide,
        ctxFor,
        importModule,
        mountSig,
        kept
      } = this.env;
      const p = APP.modules.find(m => m.id === paneId);
      if (!p || !wide.matches || this.pane?.id === paneId) return;
      this.close(true);
      const kk = kept.get(`${paneId}#pane`);
      if (kk) { // le volet de ce module est gardé : il revient sans remontage
        kept.delete(`${paneId}#pane`);
        if (kk.sig === mountSig()) {
          const q = kk.c;
          this.pane = q;
          $('fView').classList.add('f-split');
          $('fView').append(q.el);
          this.changed();
          this.paintButton(entry); // le volet est là : son bouton le dit tout de suite, pas à la fin de la reprise
          const changed = kept.release(q);
          try {
            await q.mod.resume?.(ctxFor(p, q.meta, Object.freeze({
              pane: '1'
            }), q.sec, true, q.life.signal, q.ctx?.overlay), {
              query: Object.freeze({
                pane: '1'
              }),
              changed,
              away: Date.now() - kk.at
            });
            this.paintButton(entry);
            return;
          } catch (e) {
            console.error(e);
            this.close(); // la reprise a échoué : le volet est démonté, le montage ordinaire suit
          }
        } else {
          kept.set(`${paneId}#pane`, kk);
          kept.drop(`${paneId}#pane`);
        }
      }
      const el = document.createElement('aside'),
        sec = document.createElement('section');
      el.className = 'f-pane';
      sec.className = 'f-module';
      sec.dataset.module = p.id;
      sec.dataset.landmark = p.id;
      // « × » : ferme le volet comme la bascule (choix gardé)
      const bar = document.createElement('div'),
        x = document.createElement('button');
      bar.className = 'f-pane-bar';
      x.type = 'button';
      x.className = 'f-pane-close';
      x.innerHTML = this.env.icons()?.svg('x') || '×';
      x.title = t(T.paneClose, {
        m: t(p.label)
      });
      x.setAttribute('aria-label', x.title);
      x.onclick = () => this.env.toggle(); // par le cadre : il garde ensuite l'adresse retenue de la navigation
      bar.append(x);
      el.append(bar, sec);
      this.pane = {
        id: p.id,
        mod: null,
        el,
        sec,
        life: new AbortController(),
        ready: false,
        keep: false
      };
      const mine = this.pane;
      $('fView').classList.add('f-split');
      $('fView').append(el);
      this.changed();
      this.paintButton(
        entry); // le volet est là (son module se monte encore) : le bouton dit « ouvert » dès maintenant, la valeur à la source
      try {
        const mod = await importModule(p.id);
        if (this.pane?.el !== el) return; // fermé entre-temps
        this.pane.mod = mod;
        if (mod.meta?.fixed === true) sec.dataset.fixed =
          ''; // module de vue fixe : le cadre lui donne la hauteur du volet (--f-pane-h)
        mine.meta = mod.meta || {};
        mine.keep = mine.meta.keepAlive === true && typeof mod.suspend === 'function' && typeof mod.resume === 'function';
        mine.ctx = ctxFor(p, mine.meta, Object.freeze({
          pane: '1'
        }), sec, true, mine.life.signal);
        await mod.mount(sec, mine.ctx);
        mine.ready = true;
      } catch (e) {
        notify(t(T.loadErr, {
          m: p.id,
          e: e.message || e
        }), 'err');
        this.close();
      }
      this.paintButton(entry);
    }
    /** Bouton d'en-tête du volet : visible sur grand écran pour un module qui propose un volet (ou en a un d'ouvert). */
    paintButton(entry) {
      const {
        $,
        t,
        T,
        esc,
        APP,
        wide,
        over
      } = this.env;
      const b = $('fPane'),
        id = this.pane?.id || entry?.pane || '',
        p = APP.modules.find(m => m.id === id),
        // seulement pour un module : jamais sur un écran du cadre (réglages, aide, feuille de route, conflits)
        show = !!(entry && p && wide.matches && !over());
      if (b.hidden === show) b.hidden = !show;
      if (!show) return;
      const on = !!this.pane,
        html = `${this.env.icons()?.svg(p.icon) || ''}<span>${esc(t(p.label))}</span>`,
        title = t(on ? T.paneClose : T.paneOpen, {
          m: t(p.label)
        });
      if (b.innerHTML !== html) b.innerHTML = html;
      if (b.title !== title) b.title = title;
      if (b.getAttribute('aria-pressed') !== String(on)) b.setAttribute('aria-pressed', String(on));
    }
    /** Ouvre ou ferme le volet du module courant ; l'état est gardé pour ce module, l'adresse suit (sans remonter). Rend l'id du module dont le volet a changé (l'appelant réécrit alors son adresse
     *  retenue : la navigation n’est pas l’affaire du volet), null quand rien n'a changé. */
    async toggle() {
      const {
        APP,
        own,
        over
      } = this.env;
      const entry = APP.modules.find(m => m.id === this.env.current()?.id);
      if (!entry || over()) return null;
      const id = this.pane ? '' : entry.pane || this.pane?.id || '';
      if (this.pane) this.close();
      else if (id) await this.open(entry, id);
      this.paintButton(entry);
      this.layout = {
        ...this.layout,
        [entry.id]: this.pane?.id || ''
      };
      await own.put('device/layout.json', {
        panes: this.layout,
        updated_at: new Date().toISOString()
      });
      const hash = `#${entry.id}${this.pane ? `?with=${this.pane.id}` : ''}`;
      if (location.hash !== hash) history.replaceState(history.state, '', hash);
      return entry.id;
    }
  }
  window.FrameSidePane = SidePane;
})();
