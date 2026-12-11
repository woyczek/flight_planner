// V3 frame/lib (propriétaire : frame) — le veilleur des contrôleurs en ligne (SOG-0381, lot 2 ; l'ergonome, 10 déc. 2026). UN lecteur des flux IVAO et VATSIM pour tout le cadre, et celui qui dit au
// pilote, pendant son vol, qu'il entre dans l'espace d'un contrôleur en ligne quand il n'est pas sur la Carte. Script classique (window.FrameAtcWatch), chargé avant app.js ; app.js le démarre (start)
// et le donne à chaque module (ctx.atc).
//
// La règle de l'ergonome : le veilleur ne tourne que pendant un vol démarré ET avec la couche « Contrôleurs en ligne » allumée par le pilote ; couche éteinte, AUCUNE minuterie (ni lecture, ni
// attente) ; il fait des requêtes en fond, Sécurisation le relit. Plus précisément, la lecture des flux (toutes les 90 s) a lieu si ET SEULEMENT SI :
//   · la couche est voulue (ctx.atc.want(true) : l'interrupteur de la case de la Carte, gardé dans device/atc.json, donc su même quand la Carte n'est pas montée et après un rechargement) ;
//   · la page est visible ;
//   · et un vol est démarré (le service de position du cadre est actif) OU la Carte est montée et dessine la couche (elle s'est déclarée : ctx.atc.announcer()).
// Une lecture de plus par réseau n'existe pas : la Carte ne lit plus, elle prend last() et on(). Une seule minuterie (le prochain tour dans 90 s), posée seulement quand une lecture vient d'avoir lieu
// dans les conditions ci-dessus ; tout autre réveil est un événement (la case, la visibilité de la page, un relevé de position, l'arrivée ou le départ de la Carte).
//
// L'avertissement : après une lecture, et sur les relevés de position (au plus un calcul toutes les 8 s), pendant un vol, avec la couche voulue et AUCUN annonceur (la Carte montée, en plein écran
// ou dans le volet, avertit d'elle-même) : `announceOf` du calcul d'entrée (frame/lib/airspace_entry.js, écrit par Features : le SEUL calcul, la géométrie y est) rend les notes à dire ; chacune dont la clé
// n'est pas déjà dite part par notify, avec `tap` (le toucher ouvre #maps?view=ouest,sud,est,nord). La mémoire « déjà dit » est celle du cadre (ctx.atc.told), commune à la Carte et au veilleur ; elle
// se vide quand le vol se termine ou change.
//
// Entrées non fiables : les flux (parsés par atcParse du calcul d'entrée, jamais gardés entiers), le résultat de announceOf (clé, état, texte, emprise : lus bornés, le texte est du texte), le relevé.
//
// API : create(deps) → { start(F), of(life), … } (deps : { entry: () => Promise<module>, own, now, every } pour les essais) ; l'instance du cadre : FrameAtcWatch.start(SogFrame), FrameAtcWatch.of(life).
//   of(life) → { want(on), wanted(), last(), on(cb), announcer(), told: { has, add } } ; `life` (un AbortSignal, la vie du module) lève les abonnements et l'annonceur.
(function() {
  'use strict';
  const HERE = document.currentScript?.src || location.href, // l'adresse de ce script : le calcul d'entrée est son voisin
    EVERY = 90e3,
    GAP = 8e3, // deux calculs d'entrée au moins à 8 s l'un de l'autre
    FLOOR =
    15e3, // deux lectures des flux au moins à 15 s l'une de l'autre, quelle que soit l'origine du réveil (la case, la Carte, la visibilité, un relevé) : les flux ne changent pas plus vite (Sécurisation)
    MAX_TOLD = 500, // la mémoire « déjà dit » : bornée
    DOC = 'device/atc.json',
    IVAO = 'https://api.ivao.aero/v2/tracker/whazzup',
    VATSIM = 'https://data.vatsim.net/v3/vatsim-data.json',
    MAX_NOTES = 4, // des notes d'un calcul : au plus quatre à dire d'un coup
    MIN_CAP = 2 ** 20, // le plafond que le lanceur annonce (X-SOG-Cap) : un entier lu entre 1 et 64 Mio, sinon ignoré
    MAX_CAP = 64 * 2 ** 20,
    NETS = Object.freeze({
      ivao: 'IVAO',
      vatsim: 'VATSIM'
    }), // la liste fermée des réseaux : {r} des notes n'est jamais un texte reçu
    keyOf = c => `atc:${c.net}:${c.callsign}`,
    // les notes d'une liste de contrôleurs trop lourde (l'ergonome, 11 déc. 2026 : « liste des contrôleurs », jamais « flux ») ; {r} : le réseau, {n} : la taille (en Mio)
    T = {
      big: ['{r}\u202f: liste des contrôleurs très grosse ({n}), lue en entier.', '{r}: controller list very large ({n}), read in full.',
        '{r}: Liste der Fluglotsen sehr groß ({n}), vollständig gelesen.',
        '{r}: lista de controladores muy grande ({n}), leída por completo.'
      ],
      tooBig: ['{r}\u202f: contrôleurs ni affichés ni annoncés, leur liste dépasse {n}.',
        '{r}: controllers neither shown nor announced, their list exceeds {n}.',
        '{r}: Fluglotsen weder angezeigt noch angekündigt, ihre Liste überschreitet {n}.',
        '{r}: controladores ni mostrados ni anunciados, su lista supera {n}.'
      ],
      // le lanceur n'a pas donné son plafond (ou une valeur hors de 1 à 64 Mio) : la même note, sans chiffre
      tooBigNoCap: ['{r}\u202f: contrôleurs ni affichés ni annoncés, leur liste est trop grosse.',
        '{r}: controllers neither shown nor announced, their list is too large.',
        '{r}: Fluglotsen weder angezeigt noch angekündigt, ihre Liste ist zu groß.',
        '{r}: controladores ni mostrados ni anunciados, su lista es demasiado grande.'
      ]
    };

  function create(deps = {}) {
    const entryModule = deps.entry || (() => import(new URL('airspace_entry.js', HERE).href)),
      now = deps.now || (() => Date.now()),
      every = deps.every || EVERY,
      floor = deps.floor ?? FLOOR;
    let F = null, // le cadre (SogFrame) : t, notify, net, aerodb, live
      own = null,
      wanted = false,
      last = null,
      timer = 0,
      reading = false,
      readAt = 0, // le début de la dernière lecture ; jamais remis à zéro (couche éteinte comprise)
      calc = false,
      calcAt = 0,
      flight = '', // le départ (started.at) du vol dont les notes sont dites
      fix = null, // le dernier relevé
      seen = {
        ivao: null,
        vatsim: null
      }, // les clés vues à la dernière lecture RÉUSSIE de chaque réseau (null : pas encore lu)
      opened = new Set(), // les clés d'un contrôleur apparu depuis la lecture réussie précédente de son réseau, jusqu'au prochain calcul
      unwatch = null,
      E = null;
    const told = new Set(),
      said =
      new Set(), // les notes d'état dites (état, réseau, vol) : une par vol, ou, hors vol, une par chargement de la page (l'ouverture de la suite)
      announcers = new Set(),
      subs = new Set();

    /** Un vol est démarré : le service de position du cadre est actif (il l'est quand le vol courant est démarré, il y a moins de 24 h). */
    const flying = () => !!F && F.live?.status !== 'off';
    const visible = () => document.visibilityState !== 'hidden';
    /** La lecture a lieu : couche voulue, page visible, et un vol démarré ou la Carte montée. */
    const reads = () => wanted && visible() && (flying() || announcers.size > 0);

    /** La clé est dite : gardée (plafond MAX_TOLD, la plus ancienne part d'abord). */
    function remember(k) {
      told.add(k);
      if (told.size > MAX_TOLD) told.delete(told.values().next().value);
    }
    /** Un flux : { state: 'ok' | 'big' | 'tooBig' | 'broken', json, bytes, cap }. Le lanceur dit « trop gros » par un 413 et `X-SOG-Reason: toobig` (sans corps ; `X-SOG-Cap` : son plafond en octets, un entier
     *  lu entre 1 et 64 Mio, sinon null), « gros » par un 200 au corps entier et `X-SOG-Big: 1` ; ces en-têtes ne valent qu'avec ces valeurs exactes. Hors ligne, relais absent, autre erreur,
     *  corps qui n'est pas du JSON : 'broken' (jamais d'exception, jamais un silence pris pour « aucun contrôleur » : l'état est gardé et dit). */
    async function get(url) {
      try {
        const r = await F.net.fetch(url, {
          headers: {
            accept: 'application/json'
          }
        });
        const h = n => r.headers?.get?.(n) ?? null;
        if (h('x-sog-offline') || h('x-sog-unreachable')) return {
          state: 'broken'
        };
        if (r.status === 413 && h('x-sog-reason') === 'toobig') {
          const c = String(h('x-sog-cap') ?? '');
          return {
            state: 'tooBig',
            cap: /^\d{1,10}$/.test(c) && +c >= MIN_CAP && +c <= MAX_CAP ? +c : null
          };
        }
        if (!r.ok) return {
          state: 'broken'
        };
        const text = await r.text(),
          json = JSON.parse(text);
        if (!json || typeof json !== 'object') return {
          state: 'broken'
        }; // « null », un nombre, un texte : rien n'a été lu
        return {
          state: h('x-sog-big') === '1' ? 'big' : 'ok',
          json,
          bytes: new TextEncoder().encode(text).length
        };
      } catch {
        return {
          state: 'broken'
        };
      }
    }
    /** La note d'un réseau dont la liste est « grosse » (lue en entier) ou « trop grosse » (ni affichée ni annoncée) : une fois par état, par réseau et par vol (hors vol : une fois par ouverture de la suite, c'est-à-dire par chargement de la page : `said` n'est vidé qu'à lui),
     *  jamais à chaque lecture. Le réseau est de la liste fermée NETS, la taille celle du corps reçu (« gros ») ou le plafond du lanceur (« trop gros », une note sans chiffre s'il ne l'a pas donné). */
    function tell(net, r) {
      if (!F?.notify || r.state !== 'big' && r.state !== 'tooBig') return;
      const k = `${r.state}:${net}:${flight}`;
      if (said.has(k)) return;
      said.add(k);
      if (said.size > 40) said.delete(said.values().next().value);
      const n = r.state === 'big' ? r.bytes : r.cap,
        row = r.state === 'big' ? T.big : n === null ? T.tooBigNoCap : T.tooBig;
      F.notify(F.t(row, {
        r: NETS[net],
        n: n === null ? '' : window.FrameSizeText.size(n, F.t)
      }), r.state === 'big' ? 'info' : 'warn', {
        key: `atc-${r.state}:${net}`
      });
    }
    /** Le départ du vol qui se dit : change, ou plus de vol, et la mémoire « déjà dit » est vidée. */
    function sync() {
      const id = flying() ? String(F.live?.trail?.()?.from || '?') : '';
      if (id !== flight) {
        flight = id;
        told.clear();
        opened.clear();
      }
    }
    /** Une lecture des deux flux (en parallèle), gardée ; les abonnés (la Carte) sont prévenus ; puis le calcul d'entrée. */
    async function read() {
      if (reading || !F?.net?.fetch) return;
      reading = true;
      readAt = now();
      sync(); // le vol d'abord : une note d'état et la mémoire « ouvert » sont celles du vol en cours
      try {
        E ||= await entryModule().catch(() => null);
        if (!E?.atcParse) return;
        const [ra, rb] = await Promise.all([get(IVAO), get(VATSIM)]),
          a = ra.json ?? null,
          b = rb.json ?? null;
        if (!wanted) return; // la couche a été éteinte pendant la lecture : rien n'est gardé
        // un parseur qui lève (flux inattendu) : pas de contrôleur, la lecture est tout de même gardée (ok faux) : rien ne se relit en boucle
        let items = [],
          parsed = true;
        try {
          items = E.atcParse(a, b);
          if (!Array.isArray(items)) throw 0;
        } catch {
          items = [];
          parsed = false;
        }
        items = items.map(i => Object.freeze({
          ...i
        }));
        // un contrôleur qui vient d'ouvrir : présent dans cette lecture, absent de la lecture RÉUSSIE précédente du même réseau (la première lecture n'ouvre personne)
        for (const [net, got] of [
            ['ivao', a],
            ['vatsim', b]
          ]) {
          if (!got || !parsed)
            continue; // un flux manquant ou un parseur qui a levé : ni « vu » ni « ouvert » ne bougent (sinon la lecture saine suivante ouvrirait tout le monde)
          const keys = new Set(items.filter(i => i.net === net).map(i => keyOf(i)));
          if (seen[net]) keys.forEach(k => seen[net].has(k) || opened.add(k));
          seen[net] = keys;
        }
        // l'état de chaque réseau (ctx.atc.last().net) : un flux lu que le parseur n'a pas pu lire est 'broken' ; un réseau 'tooBig' n'a aucun contrôleur (ni affiché ni annoncé), l'autre reste lu
        const net = Object.freeze(Object.fromEntries([
          ['ivao', ra],
          ['vatsim', rb]
        ].map(([n, r]) => [n, Object.freeze({
          state: r.json != null && !parsed ? 'broken' : r.state,
          bytes: r.bytes ?? null,
          cap: r.cap ?? null
        })])));
        last = Object.freeze({
          at: now(),
          items: Object.freeze(items),
          ok: Object.freeze({
            ivao: !!a && parsed,
            vatsim: !!b && parsed
          }),
          net
        });
        for (const [n, r] of Object.entries(net)) tell(n, r);
        for (const cb of [...subs]) try {
          cb(last);
        } catch {
          /* l'abonné en échec : les autres sont prévenus */
        }
      } finally {
        reading = false;
      }
      announce(true).catch(() => {});
    }
    /** Arme ou désarme : lit tout de suite si la lecture est due, pose le prochain tour (seule minuterie) quand les conditions tiennent, la retire sinon. */
    function arm() {
      clearTimeout(timer);
      timer = 0;
      sync();
      // le relevé ne parle que pendant un vol, couche voulue : l'abonnement est rendu quand il n'est plus utile
      if (wanted && F && !unwatch) unwatch = F.live?.watch?.(f => {
        fix = f;
        if (!flying() && !announcers.size) return;
        if (!timer && !reading && reads()) arm();
        announce().catch(() => {});
      }) || null;
      if (!wanted && unwatch) {
        unwatch();
        unwatch = null;
      }
      if (!reads()) return;
      // une lecture est due si la dernière date de plus d'un tour ; jamais avant le plancher : le tour attend alors ce qui en reste
      const since = now() - readAt;
      let wait = every;
      if (!last || now() - last.at >= every - 1000) {
        if (since >= floor) read().catch(() => {});
        else wait = floor - since;
      }
      timer = setTimeout(arm, wait);
    }
    /** Les notes à dire : seulement pendant un vol, couche voulue et aucun annonceur. */
    async function announce(afterRead = false) {
      if (calc || !F || !wanted || announcers.size || !flying() || !last?.items?.length || !fix || !afterRead && now() - calcAt < GAP ||
        !visible()) return;
      const P = await F.aerodb?.perimeter?.().catch(() => null);
      if (!P || !E?.announceOf) return;
      calc = true;
      calcAt = now();
      try {
        sync();
        const mine = flight,
          res = await E.announceOf({
            fix,
            items: last.items,
            opened: new Set(opened),
            perimeter: P,
            read: P.limitRead,
            t: F.t
          }).catch(() => null);
        if (mine !== flight || !wanted || announcers.size || !Array.isArray(res)) return;
        opened.clear(); // dit à ce calcul : un contrôleur ouvert n'est annoncé qu'une fois
        for (const r of res.slice(0, MAX_NOTES)) {
          const key = typeof r?.key === 'string' ? r.key.slice(0, 80) : '',
            text = typeof r?.text === 'string' ? r.text.slice(0, 300) : '',
            v = Array.isArray(r?.view) && r.view.length === 4 && r.view.every(Number.isFinite) && Math.abs(r.view[0]) <= 180 && Math
            .abs(r.view[2]) <= 180 &&
            Math.abs(r.view[1]) <= 90 && Math.abs(r.view[3]) <= 90 ? r.view.map(n => Math.round(n * 1e4) /
              1e4) : null;
          if (!key || !text || told.has(key)) continue;
          remember(key);
          F.notify(text, 'info', {
            key,
            ...(v ? {
              tap: () => {
                location.hash = `#maps?view=${v.join(',')}`;
              }
            } : {})
          });
        }
      } finally {
        calc = false;
      }
    }
    /** Démarre (au démarrage du cadre) : relit l'interrupteur de la couche, écoute la visibilité de la page ; sans couche voulue, rien d'autre. */
    async function start(frame) {
      if (F) return;
      F = frame;
      own = deps.own || window.FrameData?.adapter?.({
        id: 'frame-atc',
        reads: [DOC],
        writes: [{
          prefix: DOC,
          policy: 'cache'
        }]
      }) || null;
      wanted = (await own?.get(DOC).catch(() => null))?.on === true;
      document.addEventListener('visibilitychange', () => arm());
      arm();
    }
    /** La couche voulue ou non (la case de la Carte) : gardée sur l'appareil, écrite seulement si la valeur change. */
    function want(on) {
      on = on === true;
      if (on === wanted) return;
      wanted = on;
      if (!on) {
        last = null;
        seen = {
          ivao: null,
          vatsim: null
        };
        opened.clear();
      }
      own?.put(DOC, {
        on,
        updated_at: new Date().toISOString()
      }).catch(() => {});
      arm();
    }
    /** Ce que le cadre donne à un module (ctx.atc) : `life` lève ses abonnements et son annonceur. */
    function of(life = null) {
      const mine = new Set();
      const own1 = off => {
        mine.add(off);
        return () => {
          off();
          mine.delete(off);
        };
      };
      life?.addEventListener?.('abort', () => [...mine].forEach(f => f()), {
        once: true
      });
      return Object.freeze({
        want,
        wanted: () => wanted,
        last: () => last,
        on: cb => own1((subs.add(cb), () => subs.delete(cb))),
        announcer: () => {
          const a = {};
          announcers.add(a);
          arm(); // la Carte montée avec la couche voulue : une lecture tout de suite (si elle est due)
          return own1(() => {
            announcers.delete(a);
            arm();
          });
        },
        told: Object.freeze({
          has: k => told.has(String(k).slice(0, 80)),
          add: k => void remember(String(k).slice(0, 80))
        })
      });
    }
    return {
      start,
      of,
      state: () => ({
        wanted,
        timer: !!timer,
        reading,
        announcers: announcers.size,
        told: [...told]
      })
    };
  }
  const main = create();
  window.FrameAtcWatch = Object.freeze({
    create,
    start: main.start,
    of: main.of,
    state: main.state,
    EVERY
  });
})();
