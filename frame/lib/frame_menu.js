/* Le menu des verbes, la barre d'onglets du téléphone et les listes qui s'ouvrent sous un bouton (le second toucher d'un onglet, le sélecteur d'application, la liste des compagnies), sortis de
 * frame/app.js (29 déc. 2026, la mise en classes de la navigation : déplacement seul, le même comportement). Script classique : window.FrameMenu, chargé avant app.js.
 *
 * La classe tient ce que le menu a dessiné (`menuKey` : il ne se redessine que si la clé change ; `menuActive`, `menuScreen`, `menuView`), le dernier module vu de chaque onglet (`lastInTab`), la clé
 * de la barre (`tabsKey`) et la liste ouverte (`tabPop`). Elle n'appelle ni la navigation, ni le volet, ni les pages gardées, ni les écrans du cadre : un choix dans une liste passe l'adresse au
 * cadre (`location.hash`), après avoir dit `markViaMenu()` (un choix de module, pas un passage : pas de « ← »). Ce que le cadre lui donne, à la construction :
 *   $, t, T, esc, icon, lang                le DOM du cadre, la traduction, ses textes, l'échappement, l'icône d'un nom, la langue
 *   APP, APPS, LEGACY, FD, moduleLevel      l'application, les applications, les pages V2, la couche de données, le niveau de chaque module (relevé au démarrage)
 *   parseHash, visibleModules, selfNavigate l'adresse lue, les modules du niveau de l'appareil, le changement de page du cadre
 *   airlineChoices, coCode, appIconHtml, appLogoUrl   les compagnies de l'appareil et ce que le sélecteur en dessine
 *   current, launcherHere, level, deviceLevel, airline, Icons, KM   (lus à l'usage : ils changent après le démarrage) le module courant, le lanceur, les deux niveaux, la compagnie, les icônes, les catégories
 *   markViaMenu()                           « la navigation qui suit vient du menu » */
(() => {
  'use strict';
  class FrameMenu {
    constructor(env) {
      this.env = env;
      this.menuKey = '';
      this.menuActive = '';
      this.menuScreen = '';
      this.menuView = ''; // la vue demandée par l'adresse (?view=…) : sépare deux entrées d'un même module (Missions, Registre)
      this.lastInTab = {}; // onglet → dernier module du groupe affiché
      this.tabsKey = '';
      this.tabPop = null; // { el, tab, off }
    }
    /** Menu des verbes du niveau de l'appareil (redessiné seulement quand la liste change), entrée courante marquée ; la
     *  barre d'onglets suit (screen : l'écran du cadre affiché, ou rien). */
    renderMenu(active = this.menuActive, screen = this.menuScreen) {
      const {
        $,
        APP,
        LEGACY,
        esc,
        icon,
        lang,
        t,
        visibleModules,
        launcherHere,
        level
      } = this.env;
      this.menuActive = active;
      this.menuScreen = screen;
      this.renderTabs(this.tabFor(active, screen));
      const ul = $('fMenu'),
        list = visibleModules(),
        links = (APP.links || []).filter(l => (l.level ?? 1) <= level && (!l.launcher || (launcherHere && !launcherHere.lan))),
        key = lang() + list.map(m => m.id).join(',') + '|' + links.map(l => l.id).join(',') + (level >= LEGACY.level ? '|legacy' : '');
      if (key !== this.menuKey || !ul.children.length) {
        this.menuKey = key;
        // liens de l'application (écran du cadre « #… » ou page de la suite, dans le même onglet) après ses modules
        ul.innerHTML = list.map(m => `<li><a href="#${esc(m.id)}${m.query ? `?${esc(m.query)}` : ''}" data-id="${esc(m.id)}" data-menu-view="${esc(new URLSearchParams(m.query || '').get('view') || '')}" data-landmark="${esc(m.id)}" title="${esc(t(m.label))}">${icon(m.icon)}<span class="f-nav-lab">${esc(t(m.label))}</span></a></li>`).join('') +
          links.map(l => `<li><a href="${esc(l.href.startsWith('#') ? l.href : new URL(l.href, location.href).href)}" data-link="${esc(l.id)}"${l.module ? ` data-id="${esc(l.module)}" data-menu-view="${esc(l.view)}"` : ''} data-landmark="settings" title="${esc(t(l.label))}">${icon(l.icon)}<span class="f-nav-lab">${esc(t(l.label))}</span></a></li>`).join('') +
          // les pages de la V2 : au niveau Complet, la dernière entrée, séparée par un filet, teinte atténuée (frame.css .f-legacy)
          (level < LEGACY.level ? '' : `<li class="f-legacy"><a href="#legacy" data-link="legacy" data-landmark="settings" title="${esc(t(LEGACY.label))}">${icon('file')}<span class="f-nav-lab">${esc(t(LEGACY.label))}</span></a></li>`);
      }
      // une seule entrée marquée, comme dans la barre : le lien de l'écran du cadre ouvert (Administration, Aide), ou le module
      const scr = this.shownScreen(active, screen) ? this.screenBase(screen) : '',
        // un lien qui nomme une carte (« #settings?card=admin ») n'est marqué que sur cette carte : l'écran des Réglages ouvert par l'engrenage n'est pas « Administration » (SOG-0320)
        curCard = new URLSearchParams(location.hash.split('?')[1] || '').get('card') || '',
        cardOk = a => {
          const want = new URLSearchParams((a.getAttribute('href') || '').split('?')[1] || '').get('card');
          return !want || want === curCard;
        };
      for (const a of ul.querySelectorAll('a')) {
        // deux entrées d'un même module (une vue de lui : Missions et Registre) : la vue de l'adresse départage ; un module à une seule entrée n'a pas besoin de vue
        const twins = !scr && a.dataset.id && ul.querySelectorAll(`a[data-id="${CSS.escape(a.dataset.id)}"]`).length > 1,
          on = scr ? !!a.dataset.link && (a.getAttribute('href') || '').replace(/^#/, '').split('?')[0] === scr && cardOk(a) : a.dataset
          .id === active &&
          (!twins || (a.dataset.menuView || '') === this.menuView);
        if ((a.getAttribute('aria-current') === 'page') !== on) on ? a.setAttribute('aria-current', 'page') : a.removeAttribute(
          'aria-current');
      }
    }
    // ---------------------------------------------------------------- barre d'onglets du téléphone (APP.tabs)
    // un onglet = un groupe de modules ou un écran du cadre ; choisi tant qu'un module de son groupe est affiché ; le toucher ouvre le dernier module du groupe montré dans
    // cette session, sinon le premier. Dessinée toujours, masquée par la feuille de style au-dessus de 760 px (la colonne des verbes la remplace sur un écran).
    /** Onglet qui groupe le module id (même non inscrit : atmosphere avant son module), sinon null. */
    tabOf(id) {
      const {
        APP
      } = this.env;
      return APP.tabs.find(tb => tb.modules?.includes(id)) || null;
    }
    /** Modules inscrits d'un onglet (un id inconnu est ignoré sans bruit) et, parmi eux, ceux du niveau de l'appareil. */
    tabModules(tb) {
      const {
        APP
      } = this.env;
      return (tb.modules || []).filter(id => APP.modules.some(m => m.id === id));
    }
    tabVisible(tb) {
      const {
        APP,
        moduleLevel,
        level
      } = this.env;
      return this.tabModules(tb).filter(id => FrameEntryLevel.first(id, APP.modules, moduleLevel, level));
    }
    /** Écran du cadre tel que la barre le nomme : l'appareil est l'écran des Réglages, la feuille de route s'ouvre de l'aide. */
    screenBase(id) {
      return id === 'device' ? 'settings' : id === 'roadmap' || id === 'recette' || id === 'signaler' ? 'help' : id;
    }
    /** Écran du cadre affiché ('' : un module) : celui qui couvre le module, ou celui routé seul (aide ouverte par son adresse,
     *  avant tout module : this.renderMenu('help', 'help')). */
    shownScreen(moduleId, screenId) {
      const {
        APP
      } = this.env;
      return screenId && (screenId !== moduleId || !APP.modules.some(m => m.id === moduleId)) ?
        screenId : '';
    }
    /** Onglet de la barre qui mène à cet écran du cadre (screen: 'settings?card=admin' → settings), sinon null. */
    tabOfScreen(id) {
      const {
        APP
      } = this.env;
      return APP.tabs.find(tb => tb.screen && tb.screen.split('?')[0] === this.screenBase(id)) || null;
    }
    /** Onglet marqué : un seul, celui de ce qui est affiché (Simplification, 31 oct. 2026) — sur un écran du cadre (aide,
     *  réglages), l'onglet qui y mène si une barre en a un, sinon aucun (son bouton est le « ? » ou le ⚙ de l'en-tête),
     *  jamais celui du dernier module visité ; sinon celui du module affiché ('' si aucun). */
    tabFor(moduleId, screenId) {
      const s = this.shownScreen(moduleId, screenId);
      return s ? this.tabOfScreen(s)?.id || '' : this.tabOf(moduleId)?.id || '';
    }
    /** Rangées du popover d'un onglet : ses modules visibles à ce niveau, chacun suivi de ses vues (tb.views), dans l'ordre :
     *  { module, view (id de la vue, absent pour le module), hash, label, icon }. */
    tabRows(tb) {
      const {
        APP,
        moduleLevel,
        level
      } = this.env;
      return this.tabVisible(tb).flatMap(id => {
        const m = FrameEntryLevel.first(id, APP.modules, moduleLevel, level);
        return [{
          module: id,
          hash: `#${id}${m.query ? `?${m.query}` : ''}`,
          label: m.label,
          icon: m.icon
        }, ...(tb.views || []).filter(v => v.module === id).map(v => ({
          module: id,
          view: v.id,
          hash: `#${id}?${v.query}`,
          label: v.label,
          icon: v.icon
        }))];
      });
    }
    /** Rangée affichée en ce moment : la vue dont la requête est celle de l'adresse, sinon le module (mesuré sur l'adresse :
     *  le module qui change de vue par un bouton à lui, sans l'inscrire dans l'adresse, n'est pas suivi). */
    currentRow(tb, rows) {
      const {
        parseHash,
        current
      } = this.env;
      const q = parseHash().query,
        mine = rows.filter(r => r.module === current?.id),
        view = mine.find(r => r.view && [...new URLSearchParams(r.hash.split('?')[1])].every(([k, v]) => q[k] === v));
      return view || mine.find(r => !r.view) || null;
    }
    /** Adresse d'un onglet : son écran, ou le dernier module du groupe montré, sinon le premier à ce niveau. */
    tabTarget(tb) {
      const {
        APP,
        moduleLevel,
        level
      } = this.env;
      if (tb.screen) return `#${tb.screen}`;
      const vis = this.tabVisible(tb);
      const id = vis.includes(this.lastInTab[tb.id]) ? this.lastInTab[tb.id] : vis[0] || '',
        // une entrée qui ouvre son module à une vue (SOG-0231), la première permise à ce niveau
        q = FrameEntryLevel.first(id, APP.modules, moduleLevel, level)?.query;
      return `#${id}${q ? `?${q}` : ''}`;
    }
    /** Barre des onglets du niveau de l'appareil (redessinée seulement quand la liste ou la langue change), adresses et onglet
     *  choisi mis à jour seulement s'ils changent. */
    renderTabs(active) {
      const {
        $,
        APP,
        T,
        esc,
        icon,
        lang,
        moduleLevel,
        t,
        level,
        Icons
      } = this.env;
      const nav = $('fTabs'),
        list = APP.tabs.filter(tb => tb.screen || this.tabVisible(tb).length),
        key = lang() + list.map(tb => tb.id + FrameEntryLevel.name(tb, t, APP.modules, moduleLevel, level)).join(',');
      if (key !== this.tabsKey || !nav.children.length) {
        this.tabsKey = key;
        this.closeTabPop();
        // data-landmark : la couleur repère du premier module du groupe (design metro) ; l'icône pleine remplace le trait
        // sur l'onglet choisi (la feuille de style montre l'une ou l'autre : la forme change, pas seulement la couleur)
        nav.setAttribute('aria-label', t(T.tabsNav));
        // aria-label et title : le nom de la case quand le libellé est caché (le rail du paysage n'a que des icônes)
        nav.innerHTML = `<ul>${list.map(tb => `<li><a data-tab="${esc(tb.id)}" aria-label="${esc(FrameEntryLevel.name(tb, t, APP.modules, moduleLevel, level))}" title="${esc(FrameEntryLevel.name(tb, t, APP.modules, moduleLevel, level))}" data-landmark="${esc(tb.screen ? 'settings' : this.tabModules(tb)[0] || tb.modules[0])}"><span class="f-tab-ico">${icon(tb.icon)}${Icons?.svg(tb.icon, { filled: true }) || ''}</span><span class="f-tab-lbl">${esc(FrameEntryLevel.name(tb, t, APP.modules, moduleLevel, level))}</span></a></li>`).join('')}</ul>`;
      }
      for (const a of nav.querySelectorAll('a')) {
        const tb = APP.tabs.find(x => x.id === a.dataset.tab),
          href = this.tabTarget(tb),
          on = a.dataset.tab === active;
        if (a.getAttribute('href') !== href) a.setAttribute('href', href);
        if ((a.getAttribute('aria-current') === 'page') !== on) on ? a.setAttribute('aria-current', 'page') : a.removeAttribute(
          'aria-current');
        // un groupe de deux rangées ou plus (modules, vues) : son onglet choisi, touché de nouveau, ouvre la liste (popover)
        const group = !!tb.modules && this.tabRows(tb).length > 1;
        if (a.hasAttribute('aria-haspopup') !== group) group ? a.setAttribute('aria-haspopup', 'true') : a.removeAttribute(
          'aria-haspopup');
      }
    }
    // ---------------------------------------------------------------- second toucher sur l'onglet choisi : les modules du groupe
    // pas de rangée de sous-onglets : un deuxième toucher sur l'onglet déjà choisi ouvre, au-dessus de lui, un popover qui liste les modules du groupe et leurs vues (verbe
    // et icône, le courant marqué : « Carburant · Fiches ») ; un toucher en choisit un, un toucher à côté, Échap, un défilement ou un changement d'adresse le ferment.
    // Seulement pour un groupe de deux rangées ou plus au niveau de l'appareil ; sur un onglet qui n'en a qu'une, le deuxième toucher ne fait rien.
    /** Ferme le popover du groupe (focus rendu à l'onglet si focusBack). */
    closeTabPop(focusBack = false) {
      if (!this.tabPop) return;
      const {
        el,
        tab,
        off
      } = this.tabPop;
      this.tabPop = null;
      off.abort();
      el.remove();
      tab.removeAttribute('aria-expanded');
      if (focusBack) tab.focus({
        preventScroll: true
      });
    }
    /** Ouvre (ou ferme, s'il l'est) le popover du groupe tb au-dessus de son onglet a. */
    toggleTabPop(a, tb) {
      const {
        $,
        esc,
        icon,
        t
      } = this.env;
      if (this.tabPop) return this.closeTabPop();
      const rows = this.tabRows(tb),
        now = this.currentRow(tb, rows);
      if (rows.length < 2) return;
      const el = document.createElement('div');
      el.className = 'f-tabpop';
      el.setAttribute('role', 'group');
      el.setAttribute('aria-label', t(tb.label));
      // data-id : le module ; data-view : la vue (absent pour le module lui-même)
      el.innerHTML = rows.map(r => `<button type="button" class="f-tabpop-row" data-id="${esc(r.module)}"${r.view ? ` data-view="${esc(r.view)}"` : ''}${r === now ? ' aria-current="page"' : ''}>${icon(r.icon)}<span>${esc(t(r.label))}</span></button>`).join('');
      el.style.visibility = 'hidden';
      document.body.append(el);
      // au-dessus de l'onglet, centré sur son icône, sans sortir de la fenêtre ; la pointe garde l'aplomb de l'onglet
      const r = (a.querySelector('.f-tab-ico') || a).getBoundingClientRect(),
        bar = $('fTabs').getBoundingClientRect(),
        w = el.offsetWidth,
        h = el.offsetHeight,
        cx = r.left + r.width / 2;
      if (document.documentElement.classList.contains('f-land')) {
        // paysage : la barre est un rail à gauche ; le popover s'ouvre à sa droite, sa première ligne face à l'icône (sans sortir de
        // la fenêtre), la pointe (--f-pop-caret : sa position verticale dans le popover) à gauche, face à l'icône
        const cy = r.top + r.height / 2,
          y = Math.min(Math.max(cy - 26, 8), document.documentElement.clientHeight - h - 8);
        el.style.left = `${Math.round(bar.right + 10)}px`;
        el.style.top = `${Math.round(y)}px`;
        el.style.setProperty('--f-pop-caret', `${Math.round(cy - y)}px`);
      } else {
        const x = Math.min(Math.max(cx - w / 2, 8), document.documentElement.clientWidth - w - 8);
        el.style.left = `${Math.round(x)}px`;
        el.style.top = `${Math.round(bar.top - h - 10)}px`;
        el.style.setProperty('--f-pop-caret', `${Math.round(cx - x)}px`);
      }
      el.style.visibility = '';
      const off = new AbortController(),
        opt = {
          signal: off.signal
        };
      this.tabPop = {
        el,
        tab: a,
        off
      };
      a.setAttribute('aria-expanded', 'true');
      // un toucher ailleurs (l'onglet lui-même bascule par son propre clic), un défilement, un changement d'adresse ou de taille
      document.addEventListener('pointerdown', e => {
        if (!el.contains(e.target) && !a.contains(e.target)) this.closeTabPop();
      }, {
        ...opt,
        capture: true
      });
      window.addEventListener('scroll', e => {
        if (!(e.target instanceof Node && el.contains(e.target))) this.closeTabPop();
      }, {
        ...opt,
        capture: true,
        passive: true
      });
      window.addEventListener('hashchange', () => this.closeTabPop(), opt);
      window.addEventListener('resize', () => this.closeTabPop(), opt);
      el.addEventListener('click', e => {
        const btn = e.target.closest('[data-id]'),
          row = btn && rows.find(r => r.module === btn.dataset.id && (r.view || '') === (btn.dataset.view || ''));
        if (!row) return;
        this.closeTabPop();
        if (row !== now) {
          this.env.markViaMenu(); // un choix de module ou de vue, pas un passage : pas de « ← »
          location.hash = row.hash;
        }
      }, opt);
      el.querySelector('[aria-current]')?.focus({
        preventScroll: true
      });
    }
    // sélecteur d'application (frame/SPEC.md § 3.1) : le nom de l'en-tête ouvre, sous lui, la liste des applications du cadre ;
    // le même popover que celui des onglets (tabPop : un toucher à côté, Échap, un défilement, une adresse ou une taille le ferment)
    /** Adresse d'une application : ?app=<id> (aucun pour Pilote, les autres clés gardées) et l'ancre de son premier module. */
    appHref(app) {
      const q = new URLSearchParams(location.search);
      if (app.id === 'pilot') q.delete('app');
      else q.set('app', app.id);
      const s = q.toString();
      return `${location.pathname}${s ? `?${s}` : ''}#${app.modules[0]?.id || ''}`;
    }
    /** Ouvre (ou ferme, s'il l'est) la liste des applications sous le bouton du nom. */
    toggleAppPop() {
      const {
        $,
        airline,
        APP,
        APPS,
        LEGACY,
        T,
        appIconHtml,
        appLogoUrl,
        esc,
        icon,
        selfNavigate,
        t,
        level,
        deviceLevel
      } = this.env;
      if (this.tabPop) return this.closeTabPop();
      const a = $('fApp'),
        apps = Object.values(APPS);
      const el = document.createElement('div');
      el.className = 'f-tabpop f-down';
      el.setAttribute('role', 'group');
      el.setAttribute('aria-label', t(T.appSwitch));
      el.innerHTML = apps.map(p => {
          const cur = p === APP,
            off = !cur && (p.level || 1) > deviceLevel,
            need = off ? `<small>${esc(t(T.appNeeds, { l: t(T.levelNames[(p.level || 1) - 1]) }))}</small>` : '';
          return `<button type="button" class="f-tabpop-row" data-app="${esc(p.id)}"${cur ? ' aria-current="page"' : ''}${off ? ' disabled' : ''}><span class="f-app-ico${p.id === 'company' && appLogoUrl() ? ' f-has-logo' : ''}" style="color:${esc(p.tint || 'currentColor')}">${appIconHtml(p)}</span><span>${esc(t(p.name))}${p.id === 'company' && airline.name ? `<small>${esc(airline.name)}</small>` : ''}${need}</span></button>`;
        }).join('') +
        // au téléphone, où la colonne n'est pas affichée, les pages de la V2 sont la dernière ligne de ce menu (SOG-0166)
        (level < LEGACY.level ? '' : `<button type="button" class="f-tabpop-row f-legacy" data-legacy>${icon('file')}<span>${esc(t(LEGACY.label))}</span></button>`);
      this.openPop(a, $('fAppIco') || a, el, e => {
        if (e.target.closest('[data-legacy]')) {
          this.closeTabPop();
          return void(location.hash = '#legacy');
        }
        const p = APPS[e.target.closest('[data-app]:not([disabled])')?.dataset.app];
        if (!p) return;
        this.closeTabPop();
        if (p !== APP) selfNavigate(`app: ${p.id}`, () => location.replace(this.appHref(p)));
      });
    }
    /** La liste des compagnies, ouverte par la puce de l'en-tête (SOG-0213) : des boutons radio (sept au plus, « Personnel » en dernier), le nom et le genre ; un appui change la compagnie de
     *  l'appareil, ferme la liste et laisse l'écran où il est (l'événement frame-data-airline remet la compagnie, la puce et les écrans à jour) ; rien n'est ajouté au sélecteur d'application. */
    async toggleCoPop() {
      const {
        $,
        FD,
        T,
        airlineChoices,
        coCode,
        esc,
        lang,
        t,
        KM
      } = this.env;
      if (this.tabPop) return this.closeTabPop();
      const a = $('fCo'),
        cos = await airlineChoices(); // lues avant de dessiner : la liste ne bouge pas ensuite
      if (this.tabPop || !cos.length) return; // un second appui pendant la lecture
      const el = document.createElement('div');
      el.className = 'f-tabpop f-down';
      el.setAttribute('role', 'radiogroup');
      el.setAttribute('aria-label', t(T.co.title));
      el.innerHTML = `<p class="f-hco-title">${esc(t(T.co.title))}</p>` + cos.map(c => `<button type="button" role="radio" aria-checked="${c.current}" class="f-tabpop-row f-hco-row" data-co="${esc(c.code)}"><span class="f-hco-dot" aria-hidden="true"></span><span>${esc(KM ? KM.airlineText(c, lang()) : c.name)}<small>${esc(coCode(c.code))}</small></span></button>`).join('');
      this.openPop(a, a, el, e => {
        const co = e.target.closest('[data-co]');
        if (!co) return;
        this.closeTabPop(true);
        if (co.getAttribute('aria-checked') !== 'true') void FD.setAirline(co.dataset.co);
      });
    }
    /** Pose une liste sous son bouton `a` (la pointe face à `caretEl`) et la rend vivante : fermée par un appui ailleurs, un défilement, un changement d'adresse ou de taille ; onClick : ses lignes. */
    openPop(a, caretEl, el, onClick) {
      el.style.visibility = 'hidden';
      document.body.append(el);
      // sous le bouton, à gauche de la fenêtre au plus près, la pointe (--f-pop-caret) face à l'icône
      const r = caretEl.getBoundingClientRect(),
        w = el.offsetWidth,
        cx = r.left + r.width / 2,
        x = Math.min(Math.max(cx - 24, 8), document.documentElement.clientWidth - w - 8);
      el.style.left = `${Math.round(x)}px`;
      el.style.top = `${Math.round(a.getBoundingClientRect().bottom + 10)}px`;
      el.style.setProperty('--f-pop-caret', `${Math.round(cx - x)}px`);
      el.style.visibility = '';
      const off = new AbortController(),
        opt = {
          signal: off.signal
        };
      this.tabPop = {
        el,
        tab: a,
        off
      };
      a.setAttribute('aria-expanded', 'true');
      document.addEventListener('pointerdown', e => {
        if (!el.contains(e.target) && !a.contains(e.target)) this.closeTabPop();
      }, {
        ...opt,
        capture: true
      });
      window.addEventListener('scroll', e => {
        if (!(e.target instanceof Node && el.contains(e.target))) this.closeTabPop();
      }, {
        ...opt,
        capture: true,
        passive: true
      });
      window.addEventListener('hashchange', () => this.closeTabPop(), opt);
      window.addEventListener('resize', () => this.closeTabPop(), opt);
      el.addEventListener('click', onClick, opt);
      el.querySelector('[aria-current],[aria-checked="true"]')?.focus({
        preventScroll: true
      });
    }
  }
  window.FrameMenu = FrameMenu;
})();
