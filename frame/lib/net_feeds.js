// V3 frame/lib (propriétaire : frame) — le lecteur UNIQUE des flux IVAO et VATSIM du cadre (l'ergonome, 23 déc. 2026, d'après la table des preuves de l'Audit ; le mot de l'utilisateur : « Cette donnée est très
// chère. on limite au maximum les impacts sur les serveurs upstream. Bloquant. »). Script classique (window.FrameFeeds), chargé avant atc_watch.js et app.js.
//
// Trois lecteurs tiraient le flux ENTIER chacun de son côté : la position en vol (app.js, toutes les 15 s avec un lanceur, onglet caché compris), la veille des contrôleurs (atc_watch.js) et l'ATIS de Carburant.
// Ils passent TOUS par `read(net)` : UNE lecture réelle par réseau, la copie tenue pour la période de l'éditeur, rendue à qui la demande dans cet intervalle.
//   · la copie : tenue pour la période du flux (IVAO : 15 s ; VATSIM : le `general.reload` que le flux dit lui-même, en minutes, sinon 60 s) ; `o.period` la change (les essais : 0 = aucune copie) ;
//   · onglet caché : ZÉRO demande (la copie d'avant est rendue telle quelle, ou « broken » s'il n'y en a pas) ;
//   · après un échec : l'écart double à chaque échec (2 × la période, 4 ×, … jusqu'à 10 min) ; un succès le remet à la période ; pendant l'écart, aucune demande : le dernier état est rendu ;
//   · deux demandes en même temps (la veille et la position) n'en font qu'une réelle ;
//   · aucune boucle ici : rien ne tourne tant que personne ne lit ; chaque lecteur a sa minuterie et s'arrête à sa façon (la position et la veille ne tournent pas page cachée).
// La période d'IVAO (15 s) est écrite de mémoire (l'éditeur la publie dans sa documentation) : à confirmer par la lecture de cette page, qui n'est faite par aucune session sans le mot de l'utilisateur.
//
// API : of(net) → { read(name, o), last(name), pilotFix(identity) } ; `net` : l'objet du cadre (net.fetch) ; une instance par objet, la même pour tous les lecteurs du cadre (SogFrame.net, ctx.feeds).
//   read(name: 'ivao' | 'vatsim', { period }) → { state: 'ok' | 'big' | 'tooBig' | 'broken', json, bytes, cap, at } : jamais d'exception.
//   rhythm({ visible, map, launcher, started }) → { every, one } : le tour de la position en ligne (voir plus bas).
//   pilotFix(identity, { one }) → ['ivao' | 'vatsim', relevé] | null : la session en ligne du pilote (VID IVAO puis CID VATSIM), lue dans la copie ; trouvé sur un réseau, seul son flux est lu ensuite ; `one` (page cachée) : un seul flux par tour, en alternance, l'écart qui grandit.
(function() {
  'use strict';
  const URLS = Object.freeze({
      ivao: 'https://api.ivao.aero/v2/tracker/whazzup',
      vatsim: 'https://data.vatsim.net/v3/vatsim-data.json'
    }),
    PERIOD = Object.freeze({
      ivao: 15e3,
      vatsim: 60e3
    }), // la période de l'éditeur ; VATSIM la dit dans son flux (general.reload)
    PERIOD_MIN = 15e3,
    HIDDEN = 120e3, // page cachée : le premier écart entre deux recherches (il double jusqu'à GAP_MAX)
    SEARCH = 60e3, // la recherche du pilote dans les DEUX flux, tant qu'il n'est trouvé nulle part : au plus une par minute
    GAP_MAX = 10 * 60e3, // l'écart après un échec ne dépasse jamais dix minutes
    MIN_CAP = 2 ** 20, // le plafond que le lanceur annonce (X-SOG-Cap) : un entier lu entre 1 et 64 Mio, sinon ignoré
    MAX_CAP = 64 * 2 ** 20,
    BROKEN = Object.freeze({
      state: 'broken',
      at: 0
    });

  function create(deps = {}) {
    const fetcher = deps.fetch,
      now = deps.now || (() => Date.now()),
      visible = deps.visible || (() => document.visibilityState !== 'hidden'),
      state = {
        ivao: null,
        vatsim: null
      };

    /** Une lecture réelle : { state, json, bytes, cap }. Le lanceur dit « trop gros » par un 413 et `X-SOG-Reason: toobig` (`X-SOG-Cap` : son plafond en octets, entre 1 et 64 Mio, sinon null), « gros » par un 200 au corps
     *  entier et `X-SOG-Big: 1` ; ces en-têtes ne valent qu'avec ces valeurs exactes. Hors ligne, relais absent, autre erreur, corps qui n'est pas du JSON : 'broken' (jamais d'exception). */
    async function get(url) {
      try {
        const r = await fetcher(url, {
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
    /** La période du flux : celle qu'il dit (VATSIM : general.reload, en minutes, entre 15 s et 10 min), sinon celle de l'éditeur. */
    const periodOf = (name, json) => {
      const m = name === 'vatsim' ? json?.general?.reload : null;
      return typeof m === 'number' && m > 0 ? Math.min(GAP_MAX, Math.max(PERIOD_MIN, m * 60e3)) : PERIOD[name];
    };

    async function read(name, o = {}) {
      const url = URLS[name];
      if (!url || typeof fetcher !== 'function') return BROKEN;
      const s = state[name] ||= {
        copy: null,
        until: 0,
        fails: 0,
        busy: null,
        period: PERIOD[name]
      };
      if (!visible()) return s.copy || BROKEN; // page cachée : aucune demande, jamais
      if (s.busy) return s.busy; // une lecture est déjà partie (la veille et la position) : la même réponse
      if (now() < s.until) return s.copy || BROKEN; // dans la période de l'éditeur, ou dans l'écart d'après un échec : la copie
      s.busy = get(url).then(r => {
        const period = o.period ?? (r.json ? periodOf(name, r.json) : s.period);
        s.period = period;
        s.fails = r.state === 'broken' ? s.fails + 1 : 0;
        s.until = now() + (r.state === 'broken' ? Math.min(GAP_MAX, period * 2 ** s.fails) : period);
        return s.copy = Object.freeze({
          ...r,
          at: now()
        });
      }).finally(() => {
        s.busy = null;
      });
      return s.busy;
    }
    const last = name => state[name]?.copy || null;

    /** Le relevé du pilote dans le flux d'un réseau : ['ivao' | 'vatsim', relevé] ou null. */
    async function look(name, id) {
      const r = await read(name);
      if (name === 'ivao') {
        const k = r.json?.clients?.pilots?.find(x => String(x.userId) === id)?.lastTrack;
        return k && Number.isFinite(k.latitude) ? ['ivao', {
          lat: k.latitude,
          lon: k.longitude,
          altFt: Math.round(k.altitude),
          aglFt: null, // SOG-0447 : le réseau ne donne pas la hauteur sol ni le cap vrai ; « au sol » : seulement ce qu'IVAO écrit
          onGround: typeof k.onGround === 'boolean' ? k.onGround : null,
          headingDeg: null,
          gsKt: Math.round(k.groundSpeed),
          trackDeg: Math.round(k.heading)
        }] : null;
      }
      const p = r.json?.pilots?.find(x => String(x.cid) === id);
      return p ? ['vatsim', {
        lat: p.latitude,
        lon: p.longitude,
        altFt: Math.round(p.altitude),
        aglFt: null, // SOG-0447 : VATSIM ne donne ni la hauteur sol, ni « au sol », ni le cap vrai : inconnus
        onGround: null,
        headingDeg: null,
        gsKt: Math.round(p.groundspeed),
        trackDeg: Math.round(p.heading)
      }] : null;
    }
    /** La session en ligne du pilote (VID IVAO, CID VATSIM), lue dans les copies. UNE fois trouvé sur un réseau, seul CE flux est lu aux tours suivants ; les deux ne sont lus que tant qu'il n'est trouvé nulle part.
     *  PAGE VISIBLE : les deux, au plus une fois par minute (SEARCH). PAGE CACHÉE (`o.one`, l'ergonome, 23 déc. 2026) : UN SEUL flux par tour, jamais les deux ; tant qu'il n'est trouvé nulle part, les flux
     *  s'alternent (IVAO, VATSIM, IVAO…) et l'écart grandit : 120 s, puis le double, 10 min au plus ; perdu sur son réseau, retour à l'alternance et l'écart repart de 120 s ; avec un seul identifiant, ce
     *  flux seul, même écart. Le retour à l'écran relit tout de suite (les deux flux s'il n'est pas trouvé). Un identifiant changé recommence la recherche. */
    let where = null, // le réseau où le pilote a été trouvé
      searchAt = 0, // page visible : l'instant de la prochaine recherche dans les deux flux
      hiddenAt = 0, // page cachée : l'instant de la prochaine recherche (un flux)
      hiddenGap = HIDDEN, // page cachée : l'écart d'après la prochaine recherche manquée
      turn = 0, // page cachée : le flux de l'alternance
      wasHidden = false,
      idsKey = '';
    async function pilotFix(identity = {}, o = {}) {
      const id = {
          ivao: String(identity.ivao || '').trim(),
          vatsim: String(identity.vatsim || '').trim()
        },
        key = `${id.ivao}|${id.vatsim}`;
      if (key !== idsKey) {
        idsKey = key;
        where = null;
        searchAt = hiddenAt = turn = 0;
        hiddenGap = HIDDEN;
      }
      if (wasHidden && !o.one) searchAt = 0; // le retour à l'écran : une lecture tout de suite
      wasHidden = !!o.one;
      if (where) {
        const f = await look(where, id[where]);
        if (f) return f;
        where =
          null; // perdu sur son réseau : la recherche reprend (page visible : les deux, à la minute ; cachée : l'alternance, l'écart repart de 120 s)
        searchAt = now() + SEARCH;
        hiddenAt = now() + HIDDEN;
        hiddenGap = HIDDEN;
        return null;
      }
      const ours = ['ivao', 'vatsim'].filter(n => id[n]);
      if (o.one) {
        if (!ours.length || now() < hiddenAt) return null;
        const n = ours[turn++ % ours.length],
          f = await look(n, id[n]);
        if (f) {
          where = n;
          hiddenGap = HIDDEN;
          return f;
        }
        hiddenAt = now() + hiddenGap;
        hiddenGap = Math.min(GAP_MAX, hiddenGap * 2);
        return null;
      }
      if (now() < searchAt) return null;
      for (const n of ours) {
        const f = await look(n, id[n]);
        if (f) {
          where = n;
          return f;
        }
      }
      searchAt = now() + SEARCH;
      return null;
    }
    return {
      read,
      last,
      pilotFix
    };
  }
  /** Le tour de la position en ligne (l'ergonome, 23 déc. 2026) : { every } en ms, 0 = pas de tour. Page visible : 15 s SEULEMENT si la Carte est à l'écran et qu'un lanceur relaie, sinon 60 s. Page cachée : le cas ordinaire est le pilote
   *  dans son simulateur en plein écran, l'onglet caché tout le vol : vol DÉMARRÉ (`started`, les 24 h étant jugées par l'appelant) → 120 s sur UN seul flux (`one`, pilotFix) ; sinon ZÉRO. */
  const rhythm = ({
    visible,
    map,
    launcher,
    started
  }) => visible ? {
    every: map && launcher ? 15e3 : 60e3,
    one: false
  } : started ? {
    every: 120e3,
    one: true
  } : {
    every: 0,
    one: false
  };
  const known = new WeakMap();
  window.FrameFeeds = Object.freeze({
    create,
    rhythm,
    /** L'instance du cadre : une par objet `net` (la même pour la position, la veille et l'ATIS) ; sans `net.fetch`, une instance qui ne lit rien. */
    of: net => {
      if (!net || typeof net !== 'object') return create();
      if (!known.has(net)) known.set(net, create({
        fetch: (u, o) => net.fetch(u, o)
      }));
      return known.get(net);
    },
    PERIOD
  });
})();
