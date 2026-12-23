/* aerodb — l'index des noms de terrains de la suggestion (SOG-0158, refonte du 9 déc. 2026 sur la remarque du pilote : « sur téléphone, pas de complétion à
   la saisie d'un terrain, pourtant les données apparaissent après sélection »). aerodb.js le charge à la première question et lui donne ses lectures (`env`).
   Définit window.AeroDBSuggest.

   Une liste PAR ZONE, jamais un index entier gardé cinq minutes : une zone en retard ou en échec n'est pas gardée comme « sans terrains » (le défaut de
   l'index entier : la France manquait cinq minutes après une lecture lente, sans téléphone ni lanceur pour la rattraper) ; elle est redemandée à la
   question suivante, au plus toutes les 30 s, ou dès que la zone arrive (`arrived`, l'évènement `change` d'aerodb). Les zones se lisent par groupes de
   GROUP, celles dont le préfixe ou le nom répond au texte d'abord ; une question attend au plus `wait` ms (la lecture continue) puis répond avec ce qui
   est prêt, et le dit : le tableau rendu porte `state` — 'ready' (toutes les zones lues), 'loading' (des zones se lisent encore : redemander), 'incomplete'
   (une zone n'a pas pu être lue : la liste peut manquer des terrains), 'empty' (aucune zone publiée sur ce poste : la liste est vide faute de base, non faute de réponse) ; une zone en retard, dont la lecture continue, compte pour 'loading'. Rien ici n'écrit ni n'affiche : la ligne qui le dit est celle de l'appelant. */
(() => {
  'use strict';
  if (window.AeroDBSuggest) return;
  const GROUP = 5, // lectures de zones en même temps (4 à 6 : le réseau mobile ne s'étrangle pas, la file avance)
    RETRY = 30e3, // une zone qui a échoué n'est redemandée qu'après ce délai (ou à son arrivée)
    TTL = 300e3, // une zone reconstruite change ses terrains : sa liste est refaite après cinq minutes (l'ancienne sert pendant ce temps)
    CODE = /^[A-Z0-9]{3,4}$/,
    HELI = /^[A-Z]{2}\d{3}$/,
    TYPES = /^(AD|AH|HP|MIL)$/,
    sleep = ms => new Promise(res => setTimeout(res, ms));

  /** L'index. `env` = { now(), fold(texte), num(valeur), published() → { id: entrée du manifeste }, zones (AERODB_ZONES), aka (les sigles des pays par zone),
   *  rows(id) → les terrains de la zone, [] si elle n'en a légitimement pas, 'late' si sa lecture est en retard (elle continue), null si elle a échoué ; wait (ms) ;
   *  proposal(terrain, how) → { shown, word } : la règle d'AeroDB.proposal (un terrain fermé n'est proposé que par son code ou son nom entier), la MÊME pour la loupe de la Carte ;
   *  listed() → la liste d'aérodromes livrée lue par airports.js (`parse`), ou null : ses terrains répondent aussi, un code de la base gagne ; chaque proposition dit son `origin` }. */
  function create(env) {
    const {
      now,
      fold,
      num
    } = env,
    entries = new Map(), // id → { rows, at } : la liste de la zone, lue
      held =
      new Map(), // id → { at, late } : la zone n'a pas été lue la dernière fois (late : en retard, sa lecture continue ; sinon en échec)
      busy = new Map(), // id → la promesse de la lecture en cours
      queue = [];
    const SIZE = 'LMSWH'; // la taille d'origine d'un terrain de la liste, du plus grand au plus petit (hydrobase, puis hélistation)
    let workers = 0,
      listP = null; // la liste d'aérodromes livrée, indexée une fois (airports.js) ; null tant qu'elle n'est pas lue

    /** La liste livrée prête à chercher ([] quand elle ne se lit pas ; un échec n'est pas gardé, la question suivante relit). */
    const listRows = () => listP ||= Promise.resolve(env.listed?.()).then(l => {
      if (!l) {
        listP = null;
        return [];
      }
      return l.rows().map(a => ({
        code: a.icao,
        name: a.name,
        fold: fold(a.name),
        cityFold: fold(a.city),
        lat: a.lat,
        lon: a.lon,
        country: a.country,
        type: a.kind,
        sz: SIZE.indexOf(a.size)
      }));
    }, () => {
      listP = null;
      return [];
    });

    /** Les lignes de l'index d'une zone (les terrains à code valide et position connue). */
    const rowsOf = (id, list) => {
      const out = [];
      for (const a of list || []) {
        if (!a?.icao && !a?.id) continue;
        const code = String(a.icao || a.id).toUpperCase();
        if (!CODE.test(code) && !(a.type === 'HP' && HELI.test(code)) || !num(a.lat) || !num(a.lon))
          continue; // SOG-0466 : le code de liste d'une hélistation (« LF418 », 5 signes) est un code
        out.push({
          code,
          name: String(a.name || ''),
          fold: fold(a.name || ''),
          lat: +a.lat,
          lon: +a.lon,
          zone: id,
          hardLen: num(a.hardLen) ? +a.hardLen : 0,
          type: TYPES.test(String(a.type || '').toUpperCase()) ? String(a.type).toUpperCase() : 'AD',
          ...(env.natureOf?.(a) ? {
            nature: env.natureOf(a)
          } : {})
        });
      }
      return out;
    };
    /** Lit une zone et note son résultat ; ne lève jamais. */
    async function run(id) {
      try {
        const list = await env.rows(id);
        if (Array.isArray(list)) {
          entries.set(id, {
            rows: rowsOf(id, list),
            at: now()
          });
          held.delete(id);
        } else held.set(id, {
          at: now(),
          late: list === 'late'
        });
      } catch {
        held.set(id, {
          at: now(),
          late: false
        });
      }
    }

    function pump() {
      while (workers < GROUP && queue.length) {
        const id = queue.shift(),
          done = busy.get(id).release;
        workers++;
        run(id).finally(() => {
          workers--;
          busy.delete(id);
          done();
          pump();
        });
      }
    }
    /** Demande la lecture de ces zones (celles qui n'ont pas de liste fraîche, ni de lecture en cours, ni d'essai manqué de moins de RETRY) ; `first` : devant la file. */
    function want(ids) {
      const t = now(),
        todo = ids.filter(id => !busy.has(id) && (!entries.has(id) || t - entries.get(id).at > TTL) && !(held.has(id) && t - held.get(id)
          .at < RETRY));
      for (const id of todo) {
        let release;
        const p = new Promise(res => release = res);
        busy.set(id, Object.assign(p, {
          release
        }));
      }
      queue.unshift(...todo); // l'ordre donné (les zones qui répondent au texte d'abord) ; ce qui attendait passe derrière
      pump();
    }

    /** Les propositions pour un texte : voir aerodb.js suggest. */
    const suggest = async function(text, {
      n = 7,
      lang = 1
    } = {}) {
      const q = fold(text);
      if (q.length < 2) return [];
      const Q = q.toUpperCase(),
        pub = await env.published(),
        names = id => env.zones[id]?.n || [id, id, id, id],
        countries = Object.keys(env.zones).filter(id => pub[id] && [...names(id), ...(env.aka[id] || [])].some(x => fold(x)
          .startsWith(q))),
        near = id => countries.includes(id) || (pub[id]?.prefixes || []).some(p => Q.startsWith(p) || p.startsWith(Q)),
        ids = Object.keys(pub).sort((a, b) => near(b) - near(
          a)); // les zones qui répondent au texte d'abord, les autres dans l'ordre du manifeste
      want(ids);
      const pending = ids.map(id => busy.get(id)).filter(Boolean);
      if (pending.length) await Promise.race([Promise.all(pending), sleep(Math.min(env.wait, 1500))]);
      const country = id => names(id)[Math.min(3, Math.max(0, lang))] || id,
        out = [];
      const have = new Set(); // les codes de la base : la base gagne par code, la liste livrée ne les ajoute pas
      for (const id of ids)
        for (const a of entries.get(id)?.rows || []) {
          have.add(a.code);
          if (!env.proposal(a, a.code === Q ? 'code' : a.fold === q ? 'exact' : 'name').shown)
            continue; // un terrain fermé n'est pas proposé : seul son code ou son nom entier le trouve (la règle est celle d'AeroDB.proposal, la même pour la loupe de la Carte)
          let rank = -1;
          if (a.code === Q) rank = 0;
          else if (a.code.startsWith(Q)) rank = 1;
          else if (countries.includes(a.zone) && /^[A-Z]{4}$/.test(a.code)) rank = 2;
          else if (a.fold.startsWith(q)) rank = 3;
          else if (a.fold.split(/[^A-Z0-9]+/).some(w => w.startsWith(q))) rank = 4;
          else if (q.length >= 3 && a.fold.includes(q)) rank = 5;
          if (rank >= 0) out.push({
            code: a.code,
            name: a.name,
            lat: a.lat,
            lon: a.lon,
            zone: a.zone,
            country: country(a.zone),
            hardLen: a.hardLen,
            type: a.type,
            ...(a.nature ? {
              nature: a.nature
            } : {}),
            origin: 'base',
            rank
          });
        }
      // la liste livrée (sans base, ou pour les terrains que la base n'a pas) : le code, le nom, un mot du nom ou de la ville ; jamais plus de lecture que `wait`
      const words = (f, s) => f.split(/[^A-Z0-9]+/).some(w => w.startsWith(s));
      for (const a of await Promise.race([listRows(), sleep(Math.min(env.wait, 1500)).then(() => [])])) {
        if (have.has(a.code)) continue;
        let rank = -1;
        if (a.code === Q) rank = 0;
        else if (a.code.startsWith(Q)) rank = 1;
        else if (a.fold.startsWith(q)) rank = 3;
        else if (words(a.fold, q) || words(a.cityFold, q)) rank = 4;
        else if (q.length >= 3 && (a.fold.includes(q) || a.cityFold.includes(q))) rank = 5;
        if (rank < 0) continue;
        const zone = Object.hasOwn(env.zones, a.country.toLowerCase()) ? a.country.toLowerCase() : null;
        out.push({
          code: a.code,
          name: a.name,
          lat: a.lat,
          lon: a.lon,
          zone,
          country: zone ? country(zone) : a.country,
          hardLen: 0,
          type: a.type,
          origin: 'list',
          sz: a.sz,
          rank
        });
      }
      // l'ordre : le code exact, le code qui commence par le texte ; puis, pour les terrains de la liste, la place du texte (nom, mot, contenu) ne compte plus : la taille d'origine (grand, moyen, petit, hydrobase), puis le nom ;
      // un terrain de la base garde son rang et sa piste la plus longue
      const key = a => a.origin === 'list' && a.rank >= 3 ? 3 : a.rank,
        list = out.sort((a, b) => key(a) - key(b) || (a.type === 'AD' ? 0 : 1) - (b.type === 'AD' ? 0 : 1) || (a.origin === 'list' &&
            b.origin === 'list' ? a.sz - b.sz : 0) || b.hardLen - a
          .hardLen || a.name.localeCompare(b.name))
        .slice(0, Math.max(1, Math.min(50, n)));
      for (const x of list) delete x.sz; // la taille ne sert qu'à l'ordre : la proposition garde ses clés
      const t = now(),
        missing = ids.filter(id => !entries.has(id));
      list.state = !ids.length ? 'empty' : ids.some(id => busy.has(id)) || missing.some(id => held.get(id)?.late && t - held.get(id)
          .at < RETRY) ? 'loading' :
        missing.length ? 'incomplete' : 'ready';
      return list;
    };
    /** Une zone est arrivée (sa méta ou sa part, `change` d'aerodb) : son retard ou son échec est oublié, la question suivante la relit sans attendre RETRY. */
    suggest.arrived = id => held.delete(id);
    return suggest;
  }

  window.AeroDBSuggest = {
    create
  };
})();
