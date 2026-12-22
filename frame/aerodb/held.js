/* aerodb — ce qui n'a pas pu être lu (14 déc. 2026) : la position en trois états (lookup), le « non vérifié » après un coords() sans
   réponse (notRead), le cycle précédent que l'appareil TIENT servi tant que celui en vigueur est illisible (keptCycle), et l'état de la
   base (baseState). Sorti d'aerodb.js, qui le charge au premier besoin ; Ses arguments sont ce qu'aerodb.js lui prête de ses lectures. Définit
   window.AeroDBHeld. */
(() => {
  'use strict';
  if (window.AeroDBHeld) return;
  const PUB = 'sia/base/',
    PUB_SPLIT = /^sia\/base\/([a-z0-9_-]+)\/(\d{4}-\d{2}-\d{2})\/([a-z_]+)\.json$/;

  /** Ce qu'aerodb.js prête, dans l'ordre de sa liste `lent`. */
  const use = ([published, loaded, reader, emit, valueOf, fold, slow, readWait, api]) => ({
    published,
    loaded,
    reader,
    emit,
    valueOf,
    fold,
    slow,
    readWait,
    api
  });

  /** Après une recherche sans réponse : vrai si quelque chose qui POUVAIT porter l'identifiant n'a pas été lu (pas de liste des zones,
   *  une zone publiée non ouverte, une de ses sortes de points illisible). Les zones retenues : celles que le manifeste annonce pour le
   *  préfixe OACI d'un code à quatre lettres, sinon toutes les publiées. */
  const notRead = async (c, k) => {
    const pub = (await c.published()).zones;
    if (!pub || !Object.keys(pub).length) return true;
    const ids = Object.keys(pub),
      pre = /^[A-Z]{4}$/i.test(k) ? ids.filter(id => pub[id].prefixes.includes(k.slice(0, 2).toUpperCase())) : [];
    return (pre.length ? pre : ids).some(id => {
      const z = c.loaded.get(id);
      if (!z || z.behind) return true; // le précédent cycle ne dit rien de ce que l'en-vigueur porte
      if (!z.split) return false; // format entier : tout est là
      const listed = z.kinds || Object.keys(pub[id].kb?.[z.cycle] || {});
      return ['aerodromes', 'navaids', 'points', 'vrp'].some(kind => (!listed.length || listed.includes(kind)) && !z.parts.has(
        kind) && !(
        kind === 'aerodromes' && z.parts.has('aeroindex:list')));
    });
  };

  /** La position d'un identifiant, ou pourquoi il n'y en a pas, en TROIS états : { state: 'found', place } ; { state: 'absent' } : tout ce
   *  qui pouvait le porter a été lu et ne le porte pas ; { state: 'unavailable', why, retryIn } : la base n'a pas pu être lue (ou pas
   *  encore) — jamais dit « inconnu ». Bornée par readWait : sans aucune copie et sous une limite du dépôt, la liste des zones elle-même
   *  attend — la réponse est alors « indisponible », la lecture continue. */
  const lookup = async (c, ident, opts) => {
    let place = null,
      failed = false,
      timer = 0;
    try {
      place = await Promise.race([c.api.coords(ident, opts), new Promise((_, no) => timer = setTimeout(() => no(new Error('late')), c
        .readWait))]);
    } catch {
      failed = true;
    } finally {
      clearTimeout(timer);
    }
    if (place) return {
      state: 'found',
      place
    };
    if (!failed && !await notRead(c, c.fold(ident)).catch(() => true)) return {
      state: 'absent'
    };
    const held = [...c.slow.values()].find(x => x.late);
    return {
      state: 'unavailable',
      why: held?.state || 'unread',
      retryIn: held ? held.retryIn ?? c.reader.readState?.(held.path)?.retryIn ?? null : null
    };
  };

  /** Le cycle en vigueur d'une zone n'est pas lisible (limite du dépôt, hors ligne) : le cycle précédent que l'APPAREIL tient, s'il en
   *  tient un (« la copie gardée est servie tant que la neuve n'est pas arrivée »). La zone porte `behind`, le cycle attendu : rien n'y
   *  est dit « absent », et l'arrivée du cycle en vigueur la remplace. Null sans copie gardée. */
  const keptCycle = async (c, id, e, wanted) => {
    // les cycles que la liste nomme ET ceux que l'appareil tient (un dépôt qui retire l'ancien cycle en publiant le neuf ne le retire
    // pas de l'appareil avant un passage)
    const held = ((await Promise.resolve().then(() => c.reader.cached?.(`${PUB}${id}/`)).catch(() => null)) || []).map(x => PUB_SPLIT.exec(x
        .path)).filter(Boolean),
      older = [...new Set([...e.split, ...held.filter(m => m[3] === 'meta').map(m => m[2])])].filter(x => x < wanted).sort()
      .reverse();
    for (const cycle of older) {
      const kinds = e.kinds?.[cycle]?.length ? e.kinds[cycle] : held.filter(m => m[2] === cycle).map(m => m[3]),
        base = `${PUB}${id}/${cycle}/`,
        meta = await Promise.resolve().then(() => c.reader.read(`${base}meta.json`, {
          policy: 'reference',
          cached: true
        })).catch(() => null);
      if (!meta) continue;
      const z = {
        id,
        cycle,
        behind: wanted,
        retryAt: Date.now() + 60000,
        split: true,
        base,
        parts: new Map([
          ['meta', Promise.resolve(c.valueOf(meta)?.data || {})]
        ]),
        reads: [],
        idx: {},
        lite: (kinds.includes('aeroindex') || e.kb?.[cycle]?.aeroindex != null),
        kinds: kinds.length ? kinds : null,
        metaAt: c.valueOf(meta)?.updated_at || null
      };
      const same = c.loaded.get(id)?.cycle === cycle;
      c.loaded.set(id, z);
      // le cycle attendu est demandé derrière (partagé avec la lecture en cours) : à son arrivée il remplace celui-ci et les écrans se
      // relisent
      Promise.resolve().then(() => c.reader.read(`${PUB}${id}/${wanted}/meta.json`, {
        policy: 'reference',
        wait: true,
        awaited: true
      })).then(r => {
        if (!r || c.loaded.get(id)?.behind !== wanted) return;
        c.loaded.delete(id);
        c.emit({
          zone: id,
          cycle: wanted
        });
      }, () => {});
      if (!same) c.emit({
        zone: id,
        cycle
      });
      return z;
    }
    return null;
  };

  /** La base est-elle prête, en cours de lecture, sans accès ou non publiée ? 'loading' (liste ou zone en cours de lecture : rien n'est
   *  encore su), 'ready' (des zones publiées, lues ou gardées ici), 'noaccess' (rien pour la lire sur cet appareil : ni lanceur ni dépôt
   *  réglé), 'offline' (rien de publié connu et pas de réseau), 'unpublished' (l'accès marche, rien n'est publié), 'absent' (un lanceur répond sur
   *  ce poste et rien n'est publié : la base est « à construire », le MÊME mot que `baseAbsent`, le bloc qui le dit), 'idle' (jamais demandée).
   *  Un lanceur qui répond ici donne l'accès : `noaccess` ne se dit jamais sur son poste, quel que soit le profil (l'ergonome, 22 déc. 2026).
   *  Ne lit rien ; ses arguments sont l'état qu'aerodb.js tient. */
  const baseState = async (listing, loading, slow, asked, listedP, access0, launcher) => {
    const here = () => !!launcher?.info?.(),
      access = () => here() || access0();
    if (listing || loading.size || [...slow.values()].some(e => e.late)) return {
      state: 'loading',
      asked: asked,
      loading: [...loading.keys()],
      pending: [...slow.values()].filter(e => e.late).length
    };
    if (!asked || !listedP) return {
      state: access() ? 'idle' : 'noaccess',
      asked: asked
    };
    const n = Object.keys((await listedP).zones || {}).length;
    return {
      state: n ? 'ready' : here() ? 'absent' : !access() ? 'noaccess' : navigator.onLine === false ? 'offline' : 'unpublished',
      asked: asked,
      zones: n
    };
  };

  /** L'état de la base (status() d'aerodb.js, sorti ici pour son plafond de taille) : les zones publiées et leur cycle, la source de la liste, les zones ouvertes et leur format, les zones sans fichier, le cycle le plus
   *  récent ouvert. `pickCycle` est le choix du cycle à lire qu'aerodb.js tient, `outdated` la règle du cadre (airac.js) sur une liste de cycles. */
  const status = async (c, missing, pickCycle, outdated) => {
    const {
      published,
      loaded
    } = use(c), pub = await published();
    return {
      published: pub.zones ? Object.fromEntries(Object.entries(pub.zones).map(([k, e]) => [k, pickCycle(e.cycles)])) : null,
      // la publication du cycle en vigueur manque-t-elle (le plus récent des cycles publiés de TOUTES les zones est plus ancien) ; null : inconnu (liste absente ou vide)
      outdated: pub.zones ? outdated(Object.values(pub.zones).flatMap(e => e.cycles)) : null,
      source: pub.source,
      loaded: Object.fromEntries([...loaded.values()].map(z => [z.id, `${z.cycle}${z.split ? '' : ' (whole)'}`])),
      missing: [...missing],
      cycle: [...new Set([...loaded.values()].map(z => z.cycle))].sort().pop() || null
    };
  };

  window.AeroDBHeld = {
    notRead: (c, k) => notRead(use(c), k),
    lookup: (c, ident, opts) => lookup(use(c), ident, opts),
    keptCycle: (c, id, e, wanted) => keptCycle(use(c), id, e, wanted),
    baseState,
    status
  };
})();
