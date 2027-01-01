(() => {
  'use strict';
  // Couche de données du cadre V3 (frame/SPEC.md § 2, frame/INTEGRATION.md) : le mode déconnecté au cœur.
  //   · un seul cache local (IndexedDB « sogFrame ») sert toutes les lectures, sans réseau ; une écriture va dans le
  //     cache et dans la file d'attente (pending), jamais sur le réseau ;
  //   · la synchronisation échange par lots, jamais à chaque clic : tirer (chemins changés depuis la dernière synchro,
  //     fusion à trois voies si une écriture locale attend), puis pousser toute la file en UN commit ; au démarrage, au
  //     bouton, et en fond toutes les 10 minutes si l'appareil est en ligne ; un seul onglet synchronise à la fois ;
  //   · transports interchangeables (frame/store/transport_*.js) : local (un seul utilisateur : le cache fait foi),
  //     github (API git data, jeton de l'appareil), plus tard lanceur, web service, site PHP ; un module ne sait jamais
  //     d'où viennent les données ;
  //   · politique d'un préfixe lu : « document » (fiches du pool, tirées d'avance) ou « reference » (lecture seule,
  //     gros fichier, lu à la première demande puis gardé tant que sa révision ne change pas, revalidé à la synchro) ;
  //     politique d'un préfixe écrit : « cache » (document local de l'appareil, jamais synchronisé : dernier OFP,
  //     réglages de l'appareil device/…) ; un préfixe peut être déclaré par plusieurs modules (partagé) ;
  //   · conflit sur une fiche : la plus récente (updated_at) gagne, la perdante est gardée (magasin conflicts) et
  //     signalée, jamais de question bloquante ; règles par préfixe déclarées par le module (record, keyed, journal).
  //   · sources des références : sans échange (transport local), les fichiers « reference » (bases SIA et appareils)
  //     viennent d'une source en lecture seule (configure({ references }) : le lanceur qui sert la page, ou le dépôt
  //     GitHub réglé), lus à la demande et revalidés à la synchronisation ; rien n'y est jamais écrit ;
  // API (window.FrameData) : configure({ transport, references, identity, every }), start(), adapter(déclaration) → data (get,
  //   read, list, heldPaths, holdsAll, heldDocs, cached, evict, abandon, revalidate, put, remove, watch, status, sync, onStatus), sync(), status(), conflicts(),
  //   conflictSeen(id), restore(id), cached(préfixe), evict(chemin), revalidate(chemins), dump() et load(sauvegarde, { mode })
  //   (sauvegarde de l’appareil),
  //   gitSha(texte), merge, transports.local().
  if (window.FrameData) return;
  // SOG-0840 (le pilote : « tous mes settings locaux ont sauté ») : la base de l'appli est « sogFrame » ; une page d'essai travaille sur la sienne,
  // CHOISIE par la page avant ce fichier (window.SOG_FRAME_DB = 'sogFrame-test') : ses lectures, ses écritures, son reset(), ses canaux et son verrou
  // ne touchent jamais ceux de l'appli, même servie sur la même origine (le lanceur du poste). Un nom qui n'est pas « sogFrame-… » est ignoré.
  const DEFAULT_DB = 'sogFrame',
    DB = /^sogFrame-[a-z0-9-]{1,40}$/.test(window.SOG_FRAME_DB) ? window.SOG_FRAME_DB : DEFAULT_DB,
    OWN = DB === DEFAULT_DB ? '' : `:${DB}`,
    DB_VERSION = 2, // 2 (29 Oct 2026) : index « policy » des docs (list sans charger les textes)
    EVERY = 10 * 60e3, // synchronisation de fond (en ligne)
    TRIES = 3; // poussées refusées (le dépôt a bougé entre-temps) : tirer puis repousser, au plus 3 fois
  const channel = 'BroadcastChannel' in window ? new BroadcastChannel(`sog-frame-data${OWN}`) : null;

  // ---------------------------------------------------------------- IndexedDB
  // docs : { path, text, base (texte reçu à la dernière synchro), rev, at, policy } · pending : { path, text (null :
  // suppression), at, author } · meta : { key, … } (remote : tête, arbre ; status) · conflicts : { id, path, kept,
  // lost, side, at }
  // SOG-0839 : la connexion ouverte, oubliée dès que le navigateur la ferme (événement « close » : base effacée par un autre onglet ou par « Vider »,
  // pression de stockage, onglet suspendu) ou qu'une autre page change la version ; sans cela dbP gardait une connexion fermée et CHAQUE transaction
  // levait « The database connection is closing » jusqu'au rechargement de la page.
  let dbP = null,
    dbConn = null;
  const forget = d => {
    if (dbConn === d) {
      dbConn = null;
      dbP = null;
    }
  };
  const open = () => dbP ||= new Promise((res, rej) => {
    const r = indexedDB.open(DB, DB_VERSION);
    r.onupgradeneeded = () => {
      const d = r.result;
      for (const [name, opts] of [
          ['docs', {
            keyPath: 'path'
          }],
          ['pending', {
            keyPath: 'path'
          }],
          ['meta', {
            keyPath: 'key'
          }],
          ['conflicts', {
            keyPath: 'id',
            autoIncrement: true
          }]
        ])
        if (!d.objectStoreNames.contains(name)) d.createObjectStore(name, opts);
      // index des politiques des copies : les chemins d'une politique (cache de l'appareil) lus sans leurs textes
      const docs = r.transaction.objectStore('docs');
      if (!docs.indexNames.contains('policy')) docs.createIndex('policy', 'policy');
    };
    r.onsuccess = () => {
      const d = dbConn = r.result;
      d.onversionchange = () => {
        d.close();
        forget(d);
      };
      d.onclose = () => forget(d);
      res(d);
    };
    r.onerror = () => {
      dbP = null;
      rej(r.error);
    };
  });
  /** Une transaction sur la connexion ouverte (SOG-0839). Fermée par le navigateur (InvalidStateError : « The database connection is closing »), la connexion est
   *  oubliée et rouverte UNE fois ; si elle l'est encore, l'échec porte `store: true` et un texte à nous : le texte du navigateur reste dans `cause` et la
   *  console, jamais cité à l'écran. */
  const begin = async (stores, mode) => {
    for (let again = true;; again = false) {
      const d = await open();
      try {
        return d.transaction(stores, mode);
      } catch (e) {
        if (e?.name !== 'InvalidStateError') throw e;
        forget(d);
        if (!again) {
          console.warn('frame/store: the local store is closed and did not reopen', e);
          throw Object.assign(new Error('local store unavailable'), {
            store: true,
            cause: e
          });
        }
      }
    }
  };
  // SOG-0874 : la copie locale d'un document (écriture en attente, sinon copie du cache) est lue UNE fois pour tous les demandeurs de la vie de la page — une
  // lecture en cours est rendue à qui la redemande, une lecture faite aussi — au lieu d'un docs.get + pending.get par demande (ouverture de Préparer :
  // ledger.json 25 fois, current_flight.json 22 fois). Oubliée à toute écriture de ce chemin par idb() (avant et après), par les autres onglets
  // (BroadcastChannel, comme les gros « meta ») et à la remise à zéro ; bornée en taille (les plus anciennes d'abord). Les demandeurs ne modifient pas l'enveloppe lue.
  const DOC_MEM_MAX = 8e6,
    docMem = new Map(),
    docMemBC = typeof BroadcastChannel === 'function' ? new BroadcastChannel(`sog-frame-docmem${OWN}`) : null;
  let docMemSize = 0;
  // les révisions tenues d'un dossier (holdsAll) : préfixe → Map chemin → révision, lues UNE fois dans le magasin pour la vie de la page et oubliées à toute écriture d'un chemin qu'elles couvrent
  // (le même goulot que la copie gardée : idb(), putFresh, les autres onglets par BroadcastChannel, reset) ; `revGen` compte ces oublis, pour qu'une lecture partie avant une écriture ne range pas son résultat
  const revMem = new Map();
  let revGen = 0;
  /** Oublie la copie gardée d'un chemin (sans chemin : toutes). */
  const docForget = path => {
    revGen++;
    if (path === undefined) {
      docMem.clear();
      docMemSize = 0;
      revMem.clear();
      return;
    }
    for (const p of revMem.keys())
      if (path.startsWith(p)) revMem.delete(p);
    const m = docMem.get(path);
    if (m) {
      docMemSize -= m.size;
      docMem.delete(path);
    }
  };
  // Les chemins qui ONT (ou ont eu, pendant la vie de la page) une écriture en attente : un chemin absent de l'ensemble n'a pas de ligne dans « pending », sa lecture
  // saute le pending.get (la moitié des accès d'une ouverture). Un ensemble en trop ne coûte qu'un accès de plus : seules les écritures y ajoutent (aucun retrait).
  const pendKeys = new Set();
  let pendKeysP = null;
  const pendingKnown = () => pendKeysP ||= idbKeys('pending').then(ks => {
    for (const k of ks) pendKeys.add(k);
    return pendKeys;
  }, () => {
    pendKeysP = null;
    return null;
  });
  if (docMemBC) docMemBC.onmessage = e => {
    const {
      k,
      s
    } = e.data;
    if (s === 'pending' && k !== 0) pendKeys.add(k);
    docForget(k === 0 ? undefined : k);
  };
  /** Requête sur un magasin : op (get, getAll, put, delete, clear) ; promesse de son résultat. Une écriture sur docs ou pending oublie la copie gardée. */
  const idb = async (store, op, arg) => {
    if (store !== 'docs' && store !== 'pending' || /^get/.test(op)) return idbRun(store, op, arg);
    const key = op === 'put' ? arg?.path : op === 'delete' ? arg : undefined;
    if (store === 'pending' && op === 'put' && typeof key === 'string') pendKeys.add(key);
    docForget(key);
    try {
      return await idbRun(store, op, arg);
    } finally {
      docForget(key);
      docMemBC?.postMessage({
        k: key ?? 0,
        s: store
      });
    }
  };
  const idbRun = async (store, op, arg) => {
    const write = !/^get/.test(op),
      tx = await begin(store, write ? 'readwrite' : 'readonly');
    return new Promise((res, rej) => {
      const q = tx.objectStore(store)[op](arg);
      // SOG-0606 : une écriture n'est tenue pour faite qu'à la fin de sa transaction — un disque plein l'abandonne APRÈS le succès de la requête (tx.onabort,
      // QuotaExceededError) : promettre au succès de la requête perdrait l'échec en silence
      if (write) tx.oncomplete = () => res(q.result);
      else q.onsuccess = () => res(q.result);
      q.onerror = () => rej(q.error);
      tx.onabort = () => rej(tx.error || q.error);
    });
  };
  /** Clés seules d'un magasin (ou d'un index : « magasin.index »), dans une borne : jamais les textes. */
  const idbKeys = async (store, query) => {
    const [s, index] = store.split('.'),
      tx = await begin(s, 'readonly');
    return new Promise((res, rej) => {
      const os = tx.objectStore(s),
        q = (index ? os.index(index) : os).getAllKeys(query);
      q.onsuccess = () => res(q.result);
      q.onerror = () => rej(q.error);
    });
  };
  /** Borne des chemins sous un préfixe (tous si vide) ; under() dit la même chose chemin par chemin. */
  const rangeOf = prefix => prefix ? IDBKeyRange.bound(prefix, `${prefix}\uffff`) : undefined;
  // Les deux gros « meta » (la tête et l'arbre de data/ : « remote », « refs ») sont lus plusieurs dizaines de fois par chargement et chaque lecture
  // IndexedDB clone tout l'objet (clonage structuré : 10 339 entrées dans le dépôt de l'utilisateur, 5 à 25 ms chacune ; relevé de BUGS SOG, la Carte
  // seule : 1,3 s dans q.onsuccess, SOG-0169) : gardés en mémoire, écrits à travers setMeta, oubliés quand un autre onglet les écrit (BroadcastChannel)
  // et à reset(). Les appelants ne modifient jamais l'objet lu (ils en font une copie).
  const BIG_META = new Set(['remote', 'refs']),
    metaMem = new Map(),
    metaBC = typeof BroadcastChannel === 'function' ? new BroadcastChannel(`sog-frame-meta${OWN}`) : null;
  if (metaBC) metaBC.onmessage = e => metaMem.delete(e.data);
  const getMeta = async key => {
    if (BIG_META.has(key) && metaMem.has(key)) return metaMem.get(key);
    const v = (await idb('meta', 'get', key)) || null;
    if (BIG_META.has(key)) metaMem.set(key, v);
    return v;
  };
  const setMeta = async (key, v) => {
    const row = {
      ...v,
      key
    };
    await idb('meta', 'put', row);
    if (BIG_META.has(key)) {
      metaMem.set(key, row);
      metaBC?.postMessage(key); // les autres onglets relisent
    }
  };

  // ---------------------------------------------------------------- outils
  /** Empreinte git d'un texte (sha-1 de « blob <octets>\0<contenu> ») : révision exacte d'un fichier du dépôt. */
  async function gitSha(text) {
    const body = new TextEncoder().encode(text),
      head = new TextEncoder().encode(`blob ${body.length}\0`),
      all = new Uint8Array(head.length + body.length);
    all.set(head);
    all.set(body, head.length);
    if (!globalThis.crypto?.subtle) return sha1(all); // page en http hors de ce poste (réseau local) : pas de crypto.subtle
    return [...new Uint8Array(await crypto.subtle.digest('SHA-1', all))].map(b => b.toString(16).padStart(2, '0')).join('');
  }
  /** SHA-1 d'octets, en hexadécimal (FIPS 180-4) : le navigateur n'offre crypto.subtle que dans un contexte sûr (https,
   *  ce poste) ; une page servie par le lanceur d'un autre poste du réseau local, en http, s'en passe. */
  function sha1(bytes) {
    const n = bytes.length,
      words = ((n + 8 >> 6) + 1) * 16,
      w = new Uint32Array(words),
      x = new Uint32Array(80);
    for (let i = 0; i < n; i++) w[i >> 2] |= bytes[i] << (24 - (i & 3) * 8);
    w[n >> 2] |= 0x80 << (24 - (n & 3) * 8);
    w[words - 2] = Math.floor(n / 0x20000000); // longueur en bits, sur 64 bits
    w[words - 1] = n * 8 >>> 0;
    let h = [0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476, 0xc3d2e1f0];
    for (let o = 0; o < words; o += 16) {
      for (let i = 0; i < 16; i++) x[i] = w[o + i];
      for (let i = 16; i < 80; i++) {
        const v = x[i - 3] ^ x[i - 8] ^ x[i - 14] ^ x[i - 16];
        x[i] = v << 1 | v >>> 31;
      }
      let [a, b, c, d, e] = h;
      for (let i = 0; i < 80; i++) {
        const f = i < 20 ? (b & c | ~b & d) + 0x5a827999 : i < 40 ? (b ^ c ^ d) + 0x6ed9eba1 : i < 60 ? (b & c | b & d | c & d) +
          0x8f1bbcdc : (b ^ c ^ d) + 0xca62c1d6,
          t = ((a << 5 | a >>> 27) + f + e + x[i]) >>> 0;
        e = d;
        d = c;
        c = (b << 30 | b >>> 2) >>> 0;
        b = a;
        a = t;
      }
      h = h.map((v, i) => v + [a, b, c, d, e][i] >>> 0);
    }
    return h.map(v => v.toString(16).padStart(8, '0')).join('');
  }
  /** Texte d'une valeur écrite : JSON indenté d'un espace pour un .json (comme les fichiers du pool), sinon texte. */
  const textOf = (path, value) => /\.json$/i.test(path) ? JSON.stringify(value, null, 1) + '\n' : String(value ?? '');
  /** Valeur lue d'un texte : JSON analysé pour un .json (null s'il est illisible), sinon le texte. */
  const valueOf = (path, text) => {
    if (text == null) return null;
    if (!/\.json$/i.test(path)) return text;
    try {
      return JSON.parse(text);
    } catch {
      return null;
    }
  };
  // Un préfixe déclaré peut être un MOTIF (24 déc. 2026, demande de Sécurisation : le moindre privilège, un fichier et non tout un dossier) : l'étoile vaut UN segment de
  // chemin (jamais vide, jamais fait de points seuls (« . », « .. », « ... »), jamais une barre ni une barre inverse) ; un motif qui finit par une barre couvre ce qu'il y a dessous, sinon il désigne un seul chemin entier :
  // « airline/<étoile>/settings.json » est « airline/<code>/settings.json » et rien d'autre. Seule l'étoile est spéciale ; le motif est compilé une fois.
  const globs = new Map();
  const globOf = prefix => {
    let re = globs.get(prefix);
    if (!re) {
      const body = prefix.split('*').map(x => x.replace(/[\\^$.+?()[\]{}|/]/g, '\\$&')).join('(?!\\.+(?:/|$))[^/\\\\]+');
      globs.set(prefix, re = new RegExp(`^${body}${prefix.endsWith('/') ? '' : '$'}`));
    }
    return re;
  };
  const under = (path, prefix) => prefix && prefix.includes('*') ? globOf(prefix).test(path) : !prefix || path === prefix || path
    .startsWith(prefix.endsWith('/') ? prefix : `${prefix}/`) || path
    .startsWith(prefix);

  // ---------------------------------------------------------------- fusion à trois voies
  /** Ce qu'un champ dit comme texte : un texte ou un nombre, sinon '' (un objet comme {"toString": 1}, écrit par n'importe quel pilote, ne se
   *  lit pas : String() lèverait au milieu de la fusion des fichiers de deux appareils). */
  const textOrEmpty = x => typeof x === 'string' || typeof x === 'number' ? String(x) : '';
  /** Date d'une fiche (updated_at, updatedAt) ; '' sans date, ou si le champ ne se lit pas. */
  const stampOf = v => v && typeof v === 'object' ? textOrEmpty([v.updated_at, v.updatedAt].find(x => textOrEmpty(x)) ?? '') : '';
  /** L'instant d'une date ISO en millisecondes ; 0 sans date ou illisible. Les dates se comparent par l'instant, jamais comme
   *  du texte (« …50Z » se range après « …50.400Z », « 09:…+02:00 » après « 07:…Z ») : la seule règle du cadre (SOG-0037, 6 nov. 2026 ;
   *  liveCheck de app.js compare de même). */
  const instantOf = d => Date.parse(d) || 0;
  /** La fiche a est strictement plus récente que b (par l'instant de son updated_at / updatedAt). */
  const isNewer = (a, b) => instantOf(stampOf(a)) > instantOf(stampOf(b));
  /** La fiche a est au moins aussi récente que b : à égalité d'instant, a (la locale) gagne. */
  const notOlder = (a, b) => !isNewer(b, a);
  const LASTING_WAITS = 3; // une limite de requêtes DURE après trois attentes de suite sans lecture réussie entre elles (SOG-0360)
  const STAMPS = ['updated_at', 'updatedAt'];
  const isObj = v => !!v && typeof v === 'object' && !Array.isArray(v);
  /** JSON canonique : clés triées à tous les niveaux, pour comparer deux valeurs sans regarder l'ordre des clés ni la mise en forme. */
  const canon = v => JSON.stringify(v, (k, x) => isObj(x) ? Object.fromEntries(Object.keys(x).sort().map(y => [y, x[y]])) : x);
  /** Deux valeurs analysées disent la même chose : mêmes données hors updated_at / updatedAt de premier niveau. */
  const bareOf = v => {
    if (!isObj(v)) return v;
    const o = {
      ...v
    };
    for (const k of STAMPS) delete o[k];
    return o;
  };
  const sameData = (a, b) => canon(bareOf(a)) === canon(bareOf(b));
  /** Documents gardés entiers (jamais fusionnés par clé) : le vol courant — son plan et ses sections dérivées (profile, quote, ofp,
   *  weather, progress.plannedPos…) dépendent de la route et du niveau ; des clés prises de deux appareils feraient un état
   *  incohérent (décision du 6 nov. 2026, après la raison de Réglages pour data_sync). */
  const WHOLE = /(^|\/)current_flight\.json$/;
  /** Fusion par clé de premier niveau, avec la base : une clé changée d'un seul côté (depuis la base) est prise de ce côté ; changée
   *  des deux côtés en deux valeurs, la version la plus récente (instant) gagne la clé ; la perdante est gardée entière (restore la
   *  reprend comme un fichier), avec la liste des clés en conflit ; l'horodatage est celui de la plus récente. Pas plus profond que le
   *  premier niveau. */
  function fieldwise(base, local, remote) {
    const localWins = notOlder(local, remote),
      win = localWins ? local : remote,
      lose = localWins ? remote : local,
      value = {},
      lost = {};
    for (const k of new Set([...Object.keys(remote), ...Object.keys(local)])) {
      if (STAMPS.includes(k)) {
        if (k in win) value[k] = win[k];
        else if (k in lose) value[k] = lose[k];
        continue;
      }
      const cl = canon(local[k]) !== canon(base[k]),
        cr = canon(remote[k]) !== canon(base[k]),
        from = cl && !cr ? local : cr && !cl ? remote : win; // pas changée ou changée des deux côtés : la plus récente
      if (cl && cr && canon(local[k]) !== canon(remote[k])) lost[k] = k in lose ? lose[k] : null;
      if (k in from) value[k] = from[k];
    }
    return {
      value,
      lost: Object.keys(lost).length ? lose : null,
      keys: Object.keys(lost),
      side: localWins ? 'remote' : 'local'
    };
  }
  /** Règles de fusion (base, local, distant, chemin : valeurs analysées) → { value, lost } ; lost : version perdante gardée. */
  const merge = {
    /** Une fiche par fichier : avec une base, fusion par clé de premier niveau (fieldwise) ; sans base, ou pour un document gardé
     *  entier (WHOLE), la plus récente (instant de updated_at) gagne le fichier, la locale à égalité. */
    record(base, local, remote, path = '') {
      if (isObj(base) && isObj(local) && isObj(remote) && !WHOLE.test(path)) return fieldwise(base, local, remote);
      const localWins = notOlder(local, remote);
      return {
        value: localWins ? local : remote,
        lost: localWins ? remote : local,
        side: localWins ? 'remote' : 'local'
      };
    },
    /** Journal en ajout seul ({ entries: [...] }) : réunion, triée par date (at), jamais de perte. */
    journal(base, local, remote, path) {
      // des entrées qui ne sont pas une liste : le fichier le plus récent gagne, l'autre est gardé (comme une fiche), jamais une levée
      if ([local, remote].some(v => v?.entries && !Array.isArray(v.entries))) return merge.record(base, local, remote, path);
      const seen = new Set(),
        entries = [];
      for (const e of [...(local?.entries || []), ...(remote?.entries || [])]) {
        const k = JSON.stringify(e);
        if (!seen.has(k)) {
          seen.add(k);
          entries.push(e);
        }
      }
      entries.sort((a, b) => textOrEmpty(a?.at).localeCompare(textOrEmpty(b?.at)));
      return {
        value: {
          ...remote,
          ...local,
          entries
        },
        lost: null
      };
    },
    /** Liste de fiches identifiées par une clé (champ field, clé key(fiche)) : fusion fiche par fiche, comme
     *  tools/data_sync.py ; fiche modifiée des deux côtés : la plus récente, la perdante gardée. */
    keyed(field, key) {
      return (base, local, remote, path) => {
        // une liste qui n'en est pas une : le fichier le plus récent gagne, l'autre est gardé (comme une fiche), jamais une levée
        if ([base, local, remote].some(v => v?.[field] && !Array.isArray(v[field]))) return merge.record(base, local, remote, path);
        // une ligne dont la clé ne se lit pas (key() dit null : un objet où un texte était attendu) n'a pas d'identité : elle est à elle
        // seule (son contenu), réunie et supprimée comme les autres, jamais confondue avec une autre ni effacée
        const split = v => {
            const ok = new Map(),
              bad = new Map();
            for (const x of v?.[field] || []) {
              let k = null;
              try {
                k = key(x);
              } catch {
                // illisible : gardée telle quelle
              }
              if (k === null) bad.set(JSON.stringify(x), x);
              else ok.set(k, x);
            }
            return [ok, bad];
          },
          [
            [b, bb],
            [o, ob],
            [t, tb]
          ] = [base, local, remote].map(split),
          out = [],
          lost = [];
        const same = (x, y) => JSON.stringify(x) === JSON.stringify(y);
        const unite = (b, o, t) => {
          for (const k of new Set([...o.keys(), ...t.keys()])) {
            const x = b.get(k),
              y = o.get(k),
              z = t.get(k);
            if (y === undefined || z === undefined) {
              const other = y === undefined ? z : y;
              if (x !== undefined && same(other, x)) continue; // supprimée d'un côté, inchangée de l'autre
              out.push(other);
            } else if (same(y, z) || same(z, x)) out.push(y);
            else if (same(y, x)) out.push(z);
            else {
              const yWins = notOlder(y, z);
              out.push(yWins ? y : z);
              lost.push(yWins ? z : y);
            }
          }
        };
        unite(b, o, t);
        unite(bb, ob, tb);
        return {
          value: {
            ...remote,
            ...local,
            [field]: out
          },
          lost: lost.length ? {
            [field]: lost
          } : null,
          side: 'mixed'
        };
      };
    }
  };
  /** Fusion d'un fichier modifié des deux côtés (textes) : cas triviaux d'abord, puis la règle du préfixe ; texte non
   *  JSON : la version locale gagne, la distante gardée. Retour : { text, conflict: { kept, lost, side } | null }. */
  function mergeText(path, base, local, remote) {
    // les fins de ligne ne font pas une version : un texte revenu avec des CRLF (Windows, git) est le meme texte
    const eol = t => typeof t === 'string' ? t.replace(/\r\n?/g, '\n') : t,
      [B, L, R] = [base, local, remote].map(eol);
    if (L === R || R === B) return {
      text: local,
      conflict: null
    };
    // un texte distant vide (fichier en cours d'ecriture, lecture partielle) n'est pas une version : rien a perdre ni a garder, jamais une entree aux deux blocs vides
    if (typeof remote !== 'string' || !remote.trim()) return {
      text: local,
      conflict: null
    };
    if (L === B) return {
      text: remote,
      conflict: null
    };
    const rule = ruleOf(path),
      [b, l, r] = [base, local, remote].map(t => valueOf(path, t));
    // le vol d'exemple (« Voir la démo ») CÈDE EN ENTIER à ce qui arrive du dépôt : jamais fusionné (un vol hybride abîmerait le vrai), jamais un conflit (rien n'est perdu : le geste le rouvre)
    if (isExample({
        path,
        text: local
      })) return {
      text: remote,
      conflict: null
    };
    // la version distante est la derniere ecriture de cet appareil (la base), mise en forme ou ordre des cles pres, horodatage compris : inchangee, la locale gagne
    if (b !== null && r !== null && canon(b) === canon(r)) return {
      text: local,
      conflict: null
    };
    if (!/\.json$/i.test(path) || l === null || r === null) return {
      text: local,
      conflict: {
        kept: local,
        lost: remote,
        side: 'remote'
      }
    };
    // deux versions qui disent la même chose (hors updated_at / updatedAt, ordre des clés, mise en forme) : ni conflit ni perdante
    // gardée ; le texte de la plus récente (la locale à égalité), comme data_sync (Réglages, e43cdcf7c)
    if (sameData(l, r)) return {
      text: notOlder(l, r) ? local : remote,
      conflict: null
    };
    const m = rule(b, l, r, path),
      text = textOf(path, m.value),
      lostText = m.lost ? textOf(path, m.lost) : '';
    // une entrée de conflit n'existe que si la version perdante dit quelque chose et diffère de la gardée (jamais deux blocs vides ni deux blocs égaux)
    return {
      text,
      conflict: m.lost && lostText.trim() && eol(lostText) !== eol(text) ? {
        kept: text,
        lost: textOf(path, m.lost),
        side: m.side,
        ...(m.keys?.length ? {
          keys: m.keys // clés de premier niveau changées des deux côtés (fusion par clé) ; absent : le fichier entier
        } : {})
      } : null
    };
  }

  // ---------------------------------------------------------------- déclarations des modules
  const reads = []; // { prefix, policy }
  const rules = []; // { prefix, rule }
  const caches = []; // préfixes écrits en politique « cache » (documents locaux, jamais synchronisés)
  const writable =
    new Set(); // TOUS les préfixes d'écriture déclarés (modules, cadre, aerodb) : la liste fermée de ce que CE poste écrit ; load n'en reprend pas d'autre
  /** Politique d'un chemin : 'document' ou 'reference' (préfixe déclaré le plus long), null s'il n'est lu par aucun
   *  module monté (pas tiré). */
  const policyOf = path => reads.filter(r => under(path, r.prefix)).sort((a, b) => b.prefix.length - a.prefix.length)[0]?.policy ||
    null;
  const ruleOf = path => rules.filter(r => under(path, r.prefix)).sort((a, b) => b.prefix.length - a.prefix.length)[0]?.rule || merge
    .record;
  /** Règle de fusion d'une déclaration : 'record' (défaut), 'journal', 'keyed:<champ>:<clé>[+<clé>…]', ou fonction. */
  const ruleFrom = m => typeof m === 'function' ? m : /^keyed:/.test(m || '') ? (() => {
    const [, field, keys] = m.split(':'),
      ks = String(keys || 'id').split('+');
    // un champ de la clé se lit comme texte, nombre ou booléen (rien : vide) ; autre chose (un objet, une liste), ou une ligne qui n'est pas
    // une fiche : pas de clé (null), la ligne reste telle quelle (keyed)
    const part = v => v === undefined || v === null ? '' : ['string', 'number', 'boolean'].includes(typeof v) ? String(v) : null;
    return merge.keyed(field, x => {
      if (!isObj(x)) return null;
      const parts = ks.map(k => part(x[k]));
      return parts.includes(null) ? null : parts.join('|');
    });
  })() : m === 'journal' ? merge.journal : merge.record;
  /** Enregistre ce qu'un module lit et écrit (préfixes, politiques, règles de fusion). */
  function declare(decl = {}) {
    for (const r of [].concat(decl.reads || [])) {
      const prefix = typeof r === 'string' ? r : r.prefix,
        policy = (typeof r === 'object' && r.policy) || 'document';
      if (!reads.some(x => x.prefix === prefix && x.policy === policy)) reads.push({
        prefix,
        policy
      });
    }
    declareRules(decl.writes);
    for (const w of [].concat(decl.writes || []))
      if (typeof w === 'object' && w.policy === 'cache' && !caches.includes(w.prefix)) caches.push(w.prefix);
  }
  /** Enregistre les seules RÈGLES DE FUSION d'une déclaration d'écritures ({ prefix, merge }) — sans rien lire de plus : le cadre l'appelle au démarrage pour TOUS les modules
   *  (leur meta.writes), car une écriture en attente envoyée après un rechargement où le module n'est pas monté serait sinon fusionnée par « record » (le tableau entier, le plus
   *  récent gagne : une ligne disparaît). Un préfixe déjà déclaré garde sa règle (préfixe partagé : celle du premier qui le déclare). */
  function declareRules(writes) {
    for (const w of [].concat(writes || [])) {
      const pre = w?.prefix ?? w;
      if (typeof pre === 'string' && pre !== '' && !pre.startsWith('/') && !pre.includes('..')) writable.add(
        pre); // la liste fermée de load, connue sans monter le module : jamais un préfixe vide, absolu ou remontant
      if (w && typeof w === 'object' && w.merge && typeof w.prefix === 'string' && !rules.some(r => r.prefix === w.prefix)) rules.push({
        prefix: w.prefix,
        rule: ruleFrom(w.merge)
      });
    }
  }
  // SOG-0443 : le premier passage de synchronisation attend que les règles de tous les modules soient là (au plus 5 s : un module qui ne se charge pas ne bloque rien)
  let rulesReady = Promise.resolve();
  const holdRules = p => {
    rulesReady = Promise.race([Promise.resolve(p).catch(() => {}), new Promise(res => setTimeout(res, 5000))]);
  };
  // documents écrits sans trigramme (pilot/ANON/…) : gardés sur l'appareil, jamais envoyés ; le cadre les reprend sous
  // pilot/<TRI>/ dès que le trigramme est posé (frame/SPEC.md § 2). proc/local/ : procédures converties des CIFP de X-Plane,
  // propres au poste, jamais envoyées (licence, frame/aerodb/SPEC.md § 5 quinquies)
  const LOCAL_ONLY = ['pilot/ANON/', 'proc/local/'];
  // SOG-0898 : le repère interne du lanceur (.defa_instance, à la racine de data/ et de ses sous-dossiers) n'est un document de personne : jamais écrit, jamais en file, jamais un conflit du pilote
  const launcherMark = path => /(^|\/)\.defa_instance$/.test(String(path));
  const localOnly = path => LOCAL_ONLY.some(p => under(path, p));
  // device/ est À L'APPAREIL (réglages, clés, identité, usages, niveau : policy cache, jamais envoyé) : un fichier que quelqu'un a commité sous device/ dans le dépôt
  // partagé n'est JAMAIS lu ici (Sécurisation, 31 déc. 2026 : il déciderait pour qui ne l'a pas écrit) ; ni tiré par un passage, ni par une lecture
  const deviceOnly = path => under(path, 'device/');
  /** Vrai si un chemin s'écrit en politique « cache » (préfixe déclaré ainsi, ou documents sans trigramme). */
  const isCache = path => localOnly(path) || caches.some(c => under(path, c));

  // ---------------------------------------------------------------- réglage
  let cfg = {
    transport: null, // transport branché (transports.local(), FrameData.github(…)…)
    references: null, // source en lecture seule des fichiers « reference » quand le transport est local (head, tree, read)
    identity: {
      trigram: ''
    },
    every: EVERY,
    retry: 60e3 // premier nouvel essai après un passage « hors ligne » (doublé ensuite, plafonné à every)
  };
  /** Règle la couche : transport, source des références (transport local), identité ({ trigram }), période de la
   *  synchronisation de fond (ms). */
  function configure(o = {}) {
    cfg = {
      ...cfg,
      ...o,
      identity: {
        ...cfg.identity,
        ...(o.identity || {})
      }
    };
    // SOG-0337 : l'attente d'une limite de requêtes du dépôt change l'état (la phrase « reprise dans n s » suit)
    if (cfg.transport?.limit && !cfg.transport.limit.onLimit) cfg.transport.limit.onLimit = () => emitStatus(false);
    // SOG-0400 : le lanceur met data/ en ordre (arbre pas prêt) : l'avancement change l'état
    if (cfg.transport && 'building' in cfg.transport && !cfg.transport.onBuilding) cfg.transport.onBuilding = () => emitStatus(false);
    return cfg;
  }

  // ---------------------------------------------------------------- observateurs
  const watchers = new Set(); // { prefix, fn }
  /** Prévient les observateurs (et les autres onglets, sauf remote) des chemins changés. */
  function changed(paths, {
    remote = false
  } = {}) {
    if (!paths.length) return;
    for (const p of paths) absent.delete(p); // arrivé ou changé : plus « absent »
    for (const w of watchers) {
      const hit = paths.filter(p => under(p, w.prefix));
      if (hit.length) try {
        w.fn(hit);
      } catch (e) {
        console.error(e);
      }
    }
    if (!remote) channel?.postMessage({
      paths
    });
  }
  channel?.addEventListener('message', e => {
    if (e.data?.paths) changed(e.data.paths, {
      remote: true
    });
    if (e.data?.status) emitStatus(false);
  });
  /** Observe un préfixe : fn(chemins) après une synchro, une écriture ici ou dans un autre onglet. Retour : arrêt. */
  function watch(prefix, fn) {
    const w = {
      prefix: String(prefix || ''),
      fn
    };
    watchers.add(w);
    return () => watchers.delete(w);
  }

  // ---------------------------------------------------------------- état
  let syncing = null,
    lastError = '';
  /** SOG-0347 : ce que le lanceur demande avant d'envoyer (une suppression, plus de vingt fichiers changés à la main), lu chez lui ;
   *  null sans lanceur ou sans demande. */
  async function askState() {
    try {
      const j = await cfg.transport?.askState?.();
      noteSyncStatus(j); // SOG-0911 : la même lecture dit aussi l'envoi et la réception en retard
      return cleanAsk(j?.ask);
    } catch {
      return null;
    }
  }
  /** La réponse de l'utilisateur : 'send' (envoyer) ou 'restore' (remettre comme dans le dépôt), pour la liste dont il a vu
   *  l'empreinte ; rend { ok, message, ask } (ask : la demande qui reste, s'il en reste une). Puis un passage : la copie de l'appareil suit. */
  async function answerAsk(choice, fingerprint) {
    if (!cfg.transport?.answer || (choice !== 'send' && choice !== 'restore') || !/^[0-9a-f]{16}$/.test(fingerprint)) return {
      ok: false,
      message: '',
      ask: null
    };
    let r;
    try {
      r = await cfg.transport.answer({
        choice,
        ask: fingerprint
      });
    } catch (e) {
      return {
        ok: false,
        message: e?.offline ? 'offline' : String(e?.message || e).slice(0, 300),
        ask: null
      };
    }
    sync({
      reason: 'manual'
    }).catch(() => {});
    return {
      ok: r.ok === true,
      message: String(r.message || '').slice(0, 300),
      ask: cleanAsk(r.ask)
    };
  }
  /** « Tout jeter et reprendre le dépôt » : le plan (ce qui serait perdu, ce qui reste), sans rien changer. */
  async function discardPlan() {
    try {
      const p = await cfg.transport?.discardPlan?.();
      if (!p || typeof p !== 'object') return null;
      const num = v => Math.min(1e6, Math.max(0, +v || 0)),
        list = v => (Array.isArray(v) ? v : []).slice(0, 200).map(x => String(x).slice(0, 200));
      return {
        ok: p.ok === true,
        lost: list(p.lost),
        lostTotal: num(p.lostTotal),
        commits: num(p.commits),
        kept: num(p.kept),
        blocked: list(p.blocked),
        fingerprint: /^[0-9a-f]{16}$/.test(p.fingerprint) ? p.fingerprint : '',
        message: String(p.message || '').slice(0, 300)
      };
    } catch {
      return null;
    }
  }
  /** Le geste, pour la liste dont l'utilisateur a vu l'empreinte ; rend { ok, message }. Puis un passage : la copie de l'appareil suit. */
  async function discard(fingerprint) {
    if (!cfg.transport?.discard || !/^[0-9a-f]{16}$/.test(fingerprint)) return {
      ok: false,
      message: ''
    };
    try {
      const r = await cfg.transport.discard(fingerprint);
      sync({
        reason: 'manual'
      }).catch(() => {});
      return {
        ok: r.ok === true,
        message: String(r.message || '').slice(0, 400)
      };
    } catch (e) {
      return {
        ok: false,
        message: e?.offline ? 'offline' : String(e?.message || e).slice(0, 300)
      };
    }
  }
  // SOG-0911 : ce que le lanceur dit de l'envoi et de la réception en retard (frame/lib/sync_late.js), d'après chaque lecture de sync-status ; null tant qu'il n'a rien dit (ou sans lanceur)
  let late = null,
    said = false, // sync-status a dit « aucun dépôt rattaché »
    exchangeError = null,
    guardPass =
    null, // A1d : { code, zones } du dernier passage qui a fait un échange et que la garde a tenu (guard-held, guard-unpushed, shelf-failed), null sinon
    pubGuard = {
      guarded: {},
      guardedHeld: 0
    }; // A1d : ce que la garde de publication tient sur le poste, dit par sync-status AVANT le geste : { zone: [sources] } et le nombre de fichiers gardés (distinct de `held`, les écritures du vol retenues)
  /** La garde de publication d'une lecture de sync-status (A1d), sans texte : { guarded: { code de zone: [identifiants de sources] }, guardedHeld: nombre } ; rien de plus. */
  function cleanGuard(j) {
    const g = {},
      o = j?.guarded && typeof j.guarded === 'object' && !Array.isArray(j.guarded) ? j.guarded : {};
    for (const [z, src] of Object.entries(o).slice(0, 80))
      if (/^[a-z0-9][a-z0-9_-]{1,11}$/.test(z)) g[z] = (Array.isArray(src) ? src : []).filter(s => typeof s === 'string' &&
        /^[a-z0-9_-]{1,24}$/i.test(s)).slice(0, 20);
    return {
      guarded: g,
      guardedHeld: Math.min(1e6, Math.max(0, Math.floor(+j?.guardedHeld) || 0))
    };
  }
  // les codes de la garde de publication (A1d) : ils se disent par leur ligne d'état et leur note (frame/lib/guard_words.js), jamais par la ligne « Dernière erreur » (« cause inconnue » : la cause est connue)
  const GUARD_CODES = ['guard-held', 'guard-unpushed', 'shelf-failed'];
  /** Les zones que la garde de publication nomme dans un compte rendu : des identifiants de zone seulement, douze au plus ; rien d'autre. */
  const guardZones = v => (Array.isArray(v) ? v : []).filter(z => typeof z === 'string' && /^[a-z0-9][a-z0-9_-]{1,11}$/.test(z)).slice(0,
    12);
  /** Une lecture de GET /__setup/sync-status (le transport du lanceur, la carte Synchronisation) : l'état en tire `late` ; l'observateur n'est prévenu que si cela change. */
  // l'heure de la lecture la plus récente prise en compte : une lecture plus ANCIENNE (la synthèse de la carte rejoue la sienne jusqu'à 5 s) ne réécrit jamais l'état d'une plus récente
  let notedAt = 0;

  function noteSyncStatus(j, at) {
    const when = Number.isFinite(+at) && +at > 0 ? +at : Date.now();
    if (when < notedAt) return;
    notedAt = when;
    const next = window.FrameSyncLate?.of(j, Date.now(), {
        exchange: !!cfg.transport?.exchange
      }) || null,
      here = typeof j?.repo === 'boolean' && (j.repo === false || !(j.upstream || j
        .remote)); // le lanceur le DIT : data/ n'est pas un dépôt, ou n'a pas de distant
    const gd = cleanGuard(j);
    if (JSON.stringify(next) === JSON.stringify(late) && here === said && JSON.stringify(gd) === JSON.stringify(pubGuard)) return;
    late = next;
    said = here;
    pubGuard = gd;
    void emitStatus();
  }
  /** A1d : le pilote vient de retirer la base de l'envoi (le geste de frame/settings/sync_unsent.js) : ce que la garde avait dit du DERNIER passage n'est plus vrai, et aucun passage ne le redira avant le suivant ; l'état se relit (askState) sans rien envoyer. */
  function forgetGuardPass() {
    if (!guardPass) return;
    guardPass = null;
    void emitStatus();
  }
  /** Aucun dépôt rattaché : le lanceur l'a dit à la détection (data/ sans git) ou dans sync-status (pas de dépôt, ou sans distant). Une écriture n'est alors jamais « à envoyer » : elle reste sur ce poste. */
  const noRepoNow = () => cfg.transport?.noRepo === true || said;
  /** État : { transport, online, syncing, lastSync, lastError, pending, conflicts, late }. */
  async function status() {
    const s = await getMeta('status').catch(() => null),
      pend = (await idb('pending', 'getAll').catch(() => [])).filter(p => !isExample(
        p)); // le vol d'exemple n'est pas une donnée du pilote : l'écran de synchronisation ne le compte pas
    return {
      transport: cfg.transport?.id || 'none',
      online: navigator.onLine !== false,
      syncing: !!syncing,
      lastSync: s?.lastSync || '',
      lastError: lastError || s?.lastError || '',
      noRepo: noRepoNow(), // aucun dépôt rattaché : l'état se dit « sur cet appareil », rien n'est à envoyer
      // A1d : { code de zone: [sources] } tenues par la garde de publication, dit avant le geste (sans texte), et le nombre de fichiers gardés ; distinct de `held` (les écritures du vol retenues, SOG-0279)
      guarded: pubGuard.guarded,
      guardedHeld: pubGuard.guardedHeld,
      guardPass,
      late, // SOG-0911 : { waiting, behind, sendAt, pass, remote, exchange, off, stale, behindStale } ou null
      exchangeError, // un échange avec le dépôt qui a échoué au dernier passage qui en a fait un : { cause, step } (la carte Synchronisation, « Dernière erreur ») ; null sinon
      // SOG-0337 : le dépôt limite les requêtes et la couche attend : { who, until, secs } (la phrase « reprise dans n s »), null sinon
      rateLimit: (w => w ? {
        who: cfg.transport.id === 'github' ? 'GitHub' : 'GitLab',
        until: w.until,
        secs: Math.max(1, Math.ceil((w.until - Date.now()) / 1000)),
        lasting: w.streak >= LASTING_WAITS // la limite DURE : trois attentes de suite sans lecture réussie entre elles (SOG-0360)
      } : null)(cfg.transport?.limit?.waiting?.()),
      newer: behind.size, // des révisions plus récentes sont attendues : la copie gardée est servie en attendant
      // SOG-0279 : `pending` ne compte que ce qui part avec l'envoi groupé ; `held`, le vol en cours retenu jusqu'à son geste ; `nextSendAt` : l'instant de l'envoi groupé (0 : rien d'armé)
      pending: pend.filter(p => !isHeld(p.path) && p.recalc !== true).length,
      held: pend.filter(p => isHeld(p.path) && p.recalc !== true).length,
      nextSendAt: groupAt,
      // écritures en attente : chemin, module qui l'a faite, date, suppression ou non, retenue ou non (les plus récentes d'abord)
      queue: pend.filter(p => p.recalc !== true).map(p => ({
        path: p.path,
        module: p.module || '',
        at: p.at,
        deletion: p.text === null,
        held: isHeld(p.path)
      })).sort((a, b) => String(b.at).localeCompare(String(a.at))),
      conflicts: (await idb('conflicts', 'getAll').catch(() => [])).filter(c => !c.seen).length,
      // SOG-0400 : le lanceur met data/ en ordre — { done, todo, total } — et cet appareil connaît-il déjà un arbre (sinon rien n'est lisible avant la fin : l'écran d'attente du cadre)
      building: (b => b ? {
        done: b.done,
        todo: b.todo,
        total: b.total
      } : null)(cfg.transport?.building?.()),
      treeKnown: !!(await getMeta('remote').catch(() => null))?.tree
    };
  }
  /** La file d'attente pour la carte Synchronisation (Réglages, 1er nov. 2026) : [{ path, module, at, deletion, error }],
   *  sans le texte, les plus récentes d'abord ; error : l'erreur du dernier passage quand il a échoué (elle retient toute la
   *  file : une écriture refusée pour de bon, elle, va aux conflits), '' sinon. */
  async function pendingList() {
    const s = await status();
    return s.queue.map(q => ({
      ...q,
      error: s.lastError || ''
    }));
  }
  const PUSHED_MAX = 200; // fichiers gardés dans lastPushed (la file d'une longue période hors ligne en compte davantage)
  /** Ce qui est parti à la dernière synchronisation qui a tenté un envoi (1er nov. 2026, SOG-0029 ; Réglages : « parti à
   *  18 h 04 : fiches 2 ») : [{ path, at, result }], result 'ok' ou la raison dite par le transport ; la dernière
   *  synchronisation seulement, pas un journal ; gardé sur l'appareil, jamais vidé par la couche ; [] avant tout envoi.
   *  Lue sans effet (rien n'est écrit, aucun passage lancé), jamais le texte des fichiers. */
  async function lastPushed() {
    const m = await getMeta('lastPushed').catch(() => null);
    return (m?.list || []).map(x => ({
      path: x.path,
      at: m.at,
      result: x.result
    }));
  }
  const statusFns = new Set();
  /** Abonnement à l'état (bouton de synchronisation) : fn(état) à chaque changement. Retour : arrêt. */
  function onStatus(fn) {
    statusFns.add(fn);
    status().then(fn);
    return () => statusFns.delete(fn);
  }
  /** Diffuse l'état (ici, et aux autres onglets si share). */
  let lastEmitted = ''; // la NATURE du dernier état annoncé (SOG-0359)
  async function emitStatus(share = true) {
    const s = await status();
    // l'état n'annonce un changement que de NATURE (en cours, limité, en échec, à jour, la file) : une limite qui dure, avec son compte à rebours, n'est pas un nouvel état — chaque écran qui l'écoute se redessinait
    const nature = JSON.stringify({
      ...s,
      rateLimit: s.rateLimit ? {
        who: s.rateLimit.who,
        lasting: s.rateLimit.lasting
      } : null,
      newer: s.newer > 0, // qu'une révision attende est un état ; leur nombre n'en est pas un (SOG-0349, 0359)
      // l'avancement de la mise en ordre n'est un nouvel état que par vingtièmes (SOG-0359 : pas un événement par fichier)
      building: s.building ? Math.floor(20 * s.building.done / Math.max(1, s.building.todo)) : null
    });
    if (nature === lastEmitted) return;
    lastEmitted = nature;
    for (const fn of statusFns) try {
      fn(s);
    } catch (e) {
      console.error(e);
    }
    window.dispatchEvent(new CustomEvent('frame-data-status', {
      detail: s
    }));
    if (share) channel?.postMessage({
      status: true
    });
  }

  // ---------------------------------------------------------------- lecture et écriture (cache seulement)
  // valeur analysée d'une référence (base aéronautique, procédures, types : jamais écrites par un module), gardée par
  // révision : relire une zone ne relance pas JSON.parse sur ses mégaoctets ; la même valeur est rendue à chaque lecteur,
  // gelée en profondeur à l'analyse (une fois par révision) : un lecteur qui la changerait (sort, champ ajouté) lève une
  // TypeError au lieu de changer la valeur de tous (INTEGRATION § 4). Au plus PARSED_MAX octets de texte gardés, les plus
  // anciennement lus partent.
  const PARSED_MAX = 48e6,
    ABSENT_MS = 30e3;
  const parsed = new Map(); // chemin → { rev, value, size }
  let parsedSize = 0;
  const absent = new Map(); // chemin d'une référence absente du dépôt → heure de la lecture qui l'a dit
  /** Gel profond d'une valeur analysée (objets et tableaux), une fois. */
  const deepFreeze = v => {
    if (v && typeof v === 'object' && !Object.isFrozen(v)) {
      Object.freeze(v);
      for (const k in v) deepFreeze(v[k]);
    }
    return v;
  };

  function valueFor(path, e) {
    if (e.pending || e.policy !== 'reference') return valueOf(path, e.text);
    // référence sans révision (copie semée sans arbre : base des essais, reprise d'une sauvegarde) : gelée elle aussi, sans
    // mémoire — un module qui écrit sur une fiche tombe en noreg, pas chez l'utilisateur (30 oct. 2026, a._mb de la Carte)
    if (!e.rev) return deepFreeze(valueOf(path, e.text));
    const m = parsed.get(path);
    if (m && m.rev === e.rev) {
      parsed.delete(path);
      parsed.set(path, m); // la plus récemment lue passe en dernier
      return m.value;
    }
    const value = deepFreeze(valueOf(path, e.text)),
      size = e.text?.length || 0;
    if (m) parsedSize -= m.size;
    parsed.set(path, {
      rev: e.rev,
      value,
      size
    });
    parsedSize += size;
    for (const [k, v] of parsed) {
      if (parsedSize <= PARSED_MAX || k === path) break;
      parsed.delete(k);
      parsedSize -= v.size;
    }
    return value;
  }
  /** Enveloppe d'un fichier : écriture en attente d'abord, sinon copie du cache ; null s'il n'y a ni l'une ni l'autre. */
  function local(path) {
    const hit = docMem.get(path);
    if (hit) return hit.p;
    const entry = {
      p: null,
      size: 0
    };
    entry.p = localRead(path).then(e => {
      if (docMem.get(path) === entry) {
        entry.size = (e?.text?.length || 0) + 200;
        docMemSize += entry.size;
        for (const [k, v] of docMem) {
          if (docMemSize <= DOC_MEM_MAX || k === path) break;
          docMem.delete(k);
          docMemSize -= v.size;
        }
      }
      return e;
    }, err => {
      if (docMem.get(path) === entry) docMem.delete(path);
      throw err;
    });
    docMem.set(path, entry);
    return entry.p;
  }
  async function localRead(path) {
    const known = await pendingKnown(),
      [p, d] = await Promise.all([known && !known.has(path) ? null : idb('pending', 'get', path), idb('docs', 'get', path)]);
    if (p) return p.text === null ? {
      deleted: true
    } : {
      text: p.text,
      rev: d?.rev || '',
      cached: true,
      pending: true,
      at: p.at
    };
    // une copie de device/ tirée du dépôt par une version d'avant n'est pas celle de l'appareil : un document écrit par l'appareil a toujours une révision vide, quelle que soit
    // la politique de la lecture qui l'a tirée (Sécurisation, 31 déc. 2026)
    return d && !(deviceOnly(path) && d.rev) ? {
      text: d.text,
      rev: d.rev,
      cached: true,
      pending: false,
      at: d.at,
      policy: d.policy
    } : null;
  }
  /** Fichier du dépôt : { value, text, rev, cached, pending, at } ; null s'il est absent. policy 'reference' : lu à la
   *  première demande (wait : attendu, sinon null tout de suite et la valeur arrive par watch). */
  async function read(path, {
    policy = 'document',
    wait = false,
    detail = false,
    kept = false,
    cached = false,
    awaited = false
  } = {}) {
    let e = await local(path);
    if (e?.deleted) return null;
    // `cached` (14 déc. 2026, avec `kept` ; documents compris le 30 déc. 2026, SOG-0992) : ce que l'appareil TIENT (une écriture en attente ou la copie gardée, même plus ancienne que l'arbre), sinon null — jamais un accès au dépôt
    if (cached) {
      if (!e) return null;
      const {
        policy: _p,
        ...env
      } = e;
      return {
        ...env,
        value: valueFor(path, e)
      };
    }
    // plus ancienne que l'arbre du dépôt (SOG-0235) : relue (attendue même sans `wait` : elle ne se sert pas telle quelle) ; sans réponse (hors ligne), la copie gardée vaut mieux que rien
    const old = e && await staleCopy(path, e) ? e : null;
    if (old) e = null;
    if (!e) {
      // référence que le dépôt n'a pas, dite il y a moins de 30 s : pas redemandée (un module qui cherche un terrain sans
      // procédures à chaque dessin ne relance ni l'arbre ni le réseau)
      if (policy === 'reference' && Date.now() - (absent.get(path) || 0) < ABSENT_MS) return null;
      const job = fetchOne(path, policy).then(r => {
        if (!r && policy === 'reference') absent.set(path, Date.now());
        return r;
      });
      const m = readMeta.get(path);
      job.catch(() => {}); // une lecture que personne n'attend (ou abandonnée) qui échoue : rien n'est levé dans le vide
      // `awaited` : l'appelant sert autre chose en attendant CE fichier (aerodb : le cycle précédent) — il compte dans status().newer
      if (awaited && policy === 'reference') readingBehind(path, job);
      // `kept` (14 déc. 2026, demandé par aerodb seul ; références seules) : la copie gardée plus ancienne que l'arbre est SERVIE tout de suite, marquée `stale`, pendant que la neuve se lit
      // derrière (une limite du dépôt ne prive plus l'appareil de ce qu'il tient) ; son arrivée est dite par watch(), comme toute lecture
      if (kept && old && policy === 'reference') {
        readingBehind(path, job);
        const {
          policy: _p,
          ...env
        } = old;
        return {
          ...env,
          value: valueFor(path, old),
          stale: true
        };
      }
      if (!wait && !old) return null;
      if (m) m.waiters++;
      try {
        // `detail` (SOG-0349) : « illisible, reprise dans n s » ≠ « absent » — une lecture retenue plus de DETAIL_MS par la limite du dépôt ou par la file le DIT au lieu de bloquer ; elle continue, le cadre la reprend,
        // la valeur arrive plus tard (watch). Sans `detail` : comme avant, null seulement pour un fichier absent ou une lecture qui a échoué.
        if (detail && !old) {
          const quick = await Promise.race([job.then(r => ({
            r
          }), err => ({
            err
          })), new Promise(res => setTimeout(() => res(null), DETAIL_MS))]);
          if (quick === null) {
            const st = readState(path);
            return {
              unreadable: true,
              why: st?.state === 'limit' ? 'limit' : 'queued',
              ...(st?.retryIn ? {
                retryIn: st.retryIn
              } : {})
            };
          }
          if (quick.err) return quick.err?.offline ? {
            unreadable: true,
            why: 'offline'
          } : quick.err?.tooBig ? {
            unreadable: true,
            why: 'toobig' // trop gros : refusé, jamais « absent » (SOG-0358)
          } : quick.err?.aborted ? null : {
            unreadable: true,
            why: 'error',
            ...(quick.err?.rateLimited ? {
              retryIn: 60
            } : {})
          };
          e = quick.r;
        } else e = await job.catch(() => null);
      } finally {
        if (m) {
          if (m.gone > 0) m.gone--;
          else m.waiters--;
        }
      }
      if (!e && !old) return null;
      e ||= old;
    }
    const {
      policy: _pol,
      ...env
    } = e;
    return {
      ...env,
      value: valueFor(path, e)
    };
  }
  /** SOG-0235 : la copie gardée d'un document est-elle PLUS ANCIENNE que l'arbre du dépôt que cet appareil connaît ? Oui quand rien n'attend d'être envoyé pour ce chemin, que le dépôt
   *  est distant, que la copie vient d'un tirage (une révision, pas le cache de l'appareil) qu'elle a été écrite AVANT la lecture de l'arbre et que sa révision n'est pas celle de l'arbre. Une copie
   *  écrite après (un passage qui est en train de finir, avant d'écrire son arbre) n'est jamais jugée ainsi. Constat de l'utilisateur : airline/index.json servi sans DEFA, alors que l'arbre
   *  de l'appareil la portait (une lecture partie avant un passage et finie après avait récrit la révision d'avant). */
  async function staleCopy(path, e) {
    if (e.pending || !e.rev || e.policy === 'cache' || !cfg.transport || cfg.transport.kind === 'local') return false;
    const remote = await getMeta('remote'),
      rev = remote?.tree?.[path];
    if (!rev || rev === e.rev || !(e.at <= (remote.at || 0))) return false;
    if ((await idb('docs', 'get', path))?.restored)
      return false; // reprise d'une sauvegarde (load, mode « replace ») : l'appareil est ce que la sauvegarde dit, jusqu'au prochain tirage de ce fichier
    heal.add(path);
    return true;
  }
  const heal = new Set(); // les chemins relus parce que leur copie était périmée (diagnostic)
  const behind = new Set(); // références servies dans leur copie gardée pendant que la neuve se lit (status().newer)
  function readingBehind(path, job) {
    if (behind.has(path)) return;
    behind.add(path);
    emitStatus(false);
    job.catch(() => {}).finally(() => {
      behind.delete(path);
      emitStatus(false);
    });
  }
  /** Valeur d'un fichier (JSON analysé ou texte) ; null s'il est absent. */
  const get = async (path, opts) => (await read(path, opts))?.value ?? null;
  /** Chemins sous un préfixe : dernier arbre connu du dépôt, écritures en attente comprises ; null si aucun arbre n'a
   *  jamais été lu (transport local : les fichiers du cache). */
  async function list(prefix = '') {
    const remote = await getMeta('remote'),
      pend = await idb('pending', 'getAll');
    let paths;
    if (remote?.tree && cfg.transport?.kind !== 'local') {
      // l'arbre du dernier passage répond tout de suite (la liste d'un écran se dessine sans attendre le dépôt) ; sa tête est vérifiée en
      // fond, une fois par chargement, et ce qui a changé est signalé par le passage (watch) comme toute référence apparue (SOG-0164)
      if (!treeChecked && !peek) liveTree(cfg.transport, remote).catch(() => {});
      paths = Object.keys(peek?.tree || remote.tree);
    } else if (cfg.transport?.kind === 'local') {
      paths = await idbKeys('docs', rangeOf(prefix)); // les chemins seuls, sous le préfixe (jamais les textes)
      // références de la source en lecture seule (arbre gardé ; lu une fois s'il ne l'a jamais été)
      const R = refSource(),
        tree = R && await refTree(R).catch(() => null);
      if (tree) paths.push(...Object.keys(tree).filter(p => policyOf(p) === 'reference'));
    } else return null;
    const set = new Set(paths);
    for (const p of pend) p.text === null ? set.delete(p.path) : set.add(p.path);
    for (const p of await idbKeys('docs.policy', 'cache')) set.add(p); // documents du cache de l'appareil, par l'index
    return [...set].filter(p => under(p, prefix)).sort();
  }
  /** Les chemins que CET appareil tient sous un préfixe (30 déc. 2026, SOG-0992) : les clés du cache et les écritures en attente (une suppression en attente retire le chemin), sans lire un texte ni
   *  le dépôt. `list` rend l'ARBRE du dépôt (aussi des fichiers que l'appareil ne tient pas) : ceci est le tenu, pour lire par `read(chemin, { cached: true })` ce qui est là sans rien faire descendre. */
  async function heldPaths(prefix = '') {
    const [keys, pend] = await Promise.all([idbKeys('docs', rangeOf(prefix)), idb('pending', 'getAll')]),
      set = new Set(keys);
    for (const p of pend)
      if (under(p.path, prefix)) p.text === null ? set.delete(p.path) : set.add(p.path);
    return [...set].sort();
  }
  /** UNE passe sur un dossier : un curseur borné lit ses enregistrements (le moteur lit les textes) ; les révisions (chemin → révision) sont rangées dans `revMem` pour la vie de la page, et, si `values`,
   *  les enregistrements sont rendus À L'APPELANT SEUL (jamais rangés par le cadre). Sans index : la base garde son schéma, une page plus ancienne l'ouvre encore. */
  async function scanFolder(prefix, values) {
    const gen = revGen,
      tx = await begin('docs', 'readonly'),
      out = await new Promise((res, rej) => {
        const revs = new Map(),
          recs = values ? new Map() : null,
          q = tx.objectStore('docs').openCursor(rangeOf(prefix));
        q.onsuccess = () => {
          const c = q.result;
          if (!c) return res({
            revs,
            recs
          });
          if (under(c.primaryKey, prefix)) {
            revs.set(c.primaryKey, c.value.rev);
            recs?.set(c.primaryKey, c.value);
          }
          c.continue();
        };
        q.onerror = () => rej(q.error);
      });
    if (gen === revGen) revMem.set(prefix, out
      .revs); // une écriture pendant la lecture : le résultat sert cette réponse, pas la suivante
    return out;
  }
  /** Le dossier est-il tenu EN ENTIER ? `revs` : chemin → révision tenue ; `queued` : les chemins de la file. Un fichier de l'arbre du dépôt doit être en file (la version de l'appareil) ou tenu à SA révision. */
  async function completeOf(prefix, revs, queued) {
    if (cfg.transport?.kind === 'local') {
      const paths = await list(prefix),
        have = new Set(await heldPaths(prefix));
      return Array.isArray(paths) && paths.every(p => have.has(p));
    }
    const remote = await getMeta('remote');
    if (!remote?.tree || !cfg.transport) return false;
    if (!treeChecked && !peek) liveTree(cfg.transport, remote).catch(() => {});
    for (const [path, rev] of Object.entries(peek?.tree || remote.tree))
      if (under(path, prefix) && !queued.has(path) && revs.get(path) !== rev) return false;
    return true;
  }
  /** L'appareil tient-il TOUS les documents de ce dossier, à la révision de l'arbre du dépôt ? Oui ou non (30 déc. 2026, ergonome, Carburant : un état ne s'écrit que depuis des copies complètes ET à jour,
   *  jamais « périmé avec l'air du vrai »). Rien descendu, aucun texte analysé : l'arbre gardé (celui de `list`, sa tête vérifiée en fond une fois par chargement), les révisions des copies (une lecture
   *  du dossier par chargement de page, en mémoire ensuite) et la file. Non : aucun arbre jamais lu (hors ligne dès le premier jour), un document de l'arbre que l'appareil n'a pas (une référence non lue, un
   *  fichier trop gros, un préfixe que personne n'a déclaré), ou une copie dont la révision n'est pas celle de l'arbre (plus ancienne). Une écriture en attente compte pour tenue (la version de l'appareil) ;
   *  une suppression en attente n'est plus demandée. Un dossier sans rien dans l'arbre : oui. Transport local (pas d'arbre) : oui quand tout ce que `list` nomme est dans le cache. */
  async function holdsAll(prefix = '') {
    const [revs, pend] = await Promise.all([revMem.get(prefix) || scanFolder(prefix, false).then(s => s.revs), idb('pending',
      'getAll')]);
    return completeOf(prefix, revs, new Set(pend.map(p => p.path)));
  }
  /** Les valeurs du dossier, EN UNE PASSE (30 déc. 2026, ergonome : Carburant, Flotte, Mes vols — le calcul d'un état lit les mêmes comptes rendus) : la Map chemin → valeur analysée de chaque document tenu
   *  sous le préfixe quand `holdsAll` dirait oui, null sinon. Les enregistrements lus par la passe ne servent qu'à cet appel : le cadre ne garde que chemin → révision ; la Map est à l'appelant (rien n'en est
   *  mémorisé, deux appels donnent deux Maps). Une écriture en attente est la version tenue (un fichier neuf compris), une suppression en attente retire le chemin ; même lecture que `read(…, { cached: true })`
   *  pour chacun, sans les n accès. À froid, une seule passe sert la réponse « tenu ? » et les valeurs ; à chaud et incomplet, null sans relire. */
  async function heldDocs(prefix = '') {
    if (revMem.has(prefix) && !(await holdsAll(prefix))) return null;
    const [{
      revs,
      recs
    }, pend] = await Promise.all([scanFolder(prefix, true), idb('pending', 'getAll')]);
    if (!(await completeOf(prefix, revs, new Set(pend.map(p => p.path))))) return null;
    const out = new Map();
    for (const [path, r] of recs) out.set(path, valueFor(path, {
      text: r.text,
      rev: r.rev,
      policy: r.policy,
      pending: false
    }));
    for (const p of pend)
      if (under(p.path, prefix)) {
        if (p.text === null) out.delete(p.path);
        else out.set(p.path, valueFor(p.path, {
          text: p.text,
          pending: true
        }));
      }
    return out;
  }
  /** Écriture CONDITIONNELLE (opts.expect de put) : dans UNE transaction sur la file et le cache, relit la copie gardée (la file d'abord, sinon le cache),
   *  compare son updated_at à `expect` ('' pour un fichier absent) et n'écrit que s'ils sont égaux. Rend { stale } : vrai, rien n'a été écrit. Un autre onglet
   *  écrit par les mêmes transactions : la comparaison vaut aussi contre lui.
   *  `expect` est une chaîne (le updated_at) OU { text } (le texte gardé tel que l'appelant l'a lu, null pour un fichier absent : un document sans date, un
   *  fichier texte). `override` : l'écriture a lieu, que `expect` convienne ou non ; la version remplacée, quand il y en a une et qu'elle diffère du nouveau texte,
   *  est gardée comme version écartée (magasin des conflits, dans la MÊME transaction) et put rend { replaced: true }. Seule une écriture de la file (pas le cache
   *  de l'appareil) la garde.
   *  `same(kept)` : la garde « même contenu que le gardé » de put, faite ICI sur la fiche déjà lue (une lecture de moins) ; vraie : rien n'est écrit, { stale: false, unchanged: true } ;
   *  put la laisse nulle quand `override` : remplacer écrit toujours. */
  async function putFresh(store, rec, expect, override = false, same = null) {
    const path = rec.path,
      tx = await begin(override && store === 'pending' ? ['pending', 'docs', 'conflicts'] : ['pending', 'docs'], 'readwrite');
    if (store === 'pending') pendKeys.add(path);
    docForget(path);
    try {
      return await new Promise((res, rej) => {
        let stale = false,
          unchanged = false,
          replaced = false,
          last =
          null; // la dernière erreur d'une requête : l'abandon de la transaction la garde (comme idbRun : tx.error || q.error)
        // une exception levée tout de suite par une requête (disque plein : put lève QuotaExceededError) sortirait du gestionnaire en erreur de page : elle est prise, la
        // transaction abandonnée, et l'appelant reçoit l'erreur d'origine, dont dépend le texte dit au pilote
        const fail = e => {
            rej(e);
            try {
              tx.abort();
            } catch {}
          },
          P = tx.objectStore('pending'),
          D = tx.objectStore('docs'),
          rp = P.get(path);
        rp.onerror = () => last = rp.error;
        rp.onsuccess = () => {
          try {
            const rd = D.get(path);
            rd.onerror = () => last = rd.error;
            rd.onsuccess = () => {
              try {
                const p = rp.result,
                  kept = p ? p.text === null ? null : p : rd.result;
                // la même chose que ce qui est gardé : rien n'est écrit (la garde de put, faite ICI sur la fiche déjà lue : une lecture de moins par écriture conditionnelle)
                if (same?.(kept)) unchanged = true;
                else stale = typeof expect === 'object' ? (kept?.text ?? null) !== expect.text : stampOf(kept?.text == null ?
                  null : valueOf(path, kept.text)) !== expect;
                if (override && store === 'pending') {
                  // « je remplace » : l'écriture a lieu, refusée ou non ; la version remplacée, quand il y en a une et qu'elle dit autre chose, reste consultable :
                  // « écartée, celle d'un autre appareil » de l'écran des conflits (side 'remote'), reprenable (restore). Un document supprimé ailleurs (rien à garder)
                  // ou le même texte (rien à verser) s'écrivent sans rien verser.
                  if (kept?.text != null && kept.text !== rec.text) {
                    const c = tx.objectStore('conflicts').add({
                      path,
                      kept: rec.text,
                      lost: kept.text,
                      side: 'remote',
                      at: new Date().toISOString()
                    });
                    c.onerror = () => last = c.error;
                    replaced = true;
                  }
                  stale = false;
                }
                if (!unchanged && !stale) {
                  const w = (store === 'pending' ? P : D).put(rec);
                  w.onerror = () => last = w.error;
                }
              } catch (e) {
                fail(e);
              }
            };
          } catch (e) {
            fail(e);
          }
        };
        tx.oncomplete = () => res({
          stale,
          unchanged,
          replaced
        });
        tx.onabort = () => rej(tx.error || last);
      });
    } finally {
      docForget(path);
      docMemBC?.postMessage({
        k: path,
        s: store
      });
    }
  }
  /** Écrit un fichier : cache et file d'attente seulement (envoyé à la prochaine synchronisation) ; politique « cache »
   *  (préfixe déclaré ainsi, ou opts.policy) : document local de l'appareil, jamais en file ni envoyé.
   *  opts.expect (le updated_at de la fiche que l'appelant a lue, '' pour un fichier absent) : l'écriture est CONDITIONNELLE — si la copie gardée a changé
   *  depuis (un autre écrivain a écrit entre le get et le put), rien n'est écrit et put rend { stale: true } (sinon { stale: false }). Sans `expect`,
   *  put ne change pas : la dernière écriture gagne, il ne rend rien. `expect: { text }` : la même chose pour un document sans date (un fichier texte) : le
   *  texte gardé doit être celui que l'appelant a lu (null : le fichier absent). `override: true` (avec expect) : « je remplace » — l'écriture a lieu même si la
   *  copie a changé ; la version remplacée, s'il y en a une qui diffère, est gardée dans les conflits, consultable, et put rend { stale: false, replaced: true }
   *  (frame/lib/held_doc.js : « Enregistrer ma version »). Un document supprimé ailleurs, ou le même texte : écrit, rien de versé. */
  async function put(path, value, opts = {}) {
    if (launcherMark(path)) return;
    // SOG-0282 (voie A) : une écriture de RECALCUL (opts.recalc : profil, vents, route relue à l'ouverture, niveau « Auto ») est écrite et lue comme les autres, mais ne compte ni dans « à envoyer » ni sur la puce,
    // et n'arme aucun envoi ; seuls les gestes du pilote le font. Une écriture SANS recalc déjà en attente sur ce chemin garde la main : elle reste une modification à envoyer.
    const recalc = opts.recalc === true && !(await idb('pending', 'get', path).then(p => p && p.recalc !== true, () => false));
    const text = textOf(path, value),
      expect = opts.expect === undefined ? null : opts.expect && typeof opts.expect === 'object' ? {
        text: opts.expect.text ?? null
      } : String(opts.expect ?? ''),
      done = expect === null ? undefined : {
        stale: false
      };
    // un document dont le contenu est celui déjà gardé n'est pas écrit : ni file, ni événement, ni synchronisation (SOG-0209) ; opts.force l'écrit quand même
    // sans `expect`, la lecture de la fiche gardée se fait ici ; avec `expect`, la transaction conditionnelle la lit déjà (putFresh : même comparaison, une lecture de moins) ;
    // `override` remplace TOUJOURS (même contenu compris : rien à garder alors, mais l'écriture a lieu) : pas de garde dans ce cas
    const same = opts.force || opts.override === true ? null : kept => sameKept(path, kept, text, value);
    if (!opts.force && expect === null && await sameAsKept(path, text, value, opts)) return done;
    if (opts.policy === 'cache' || isCache(path)) {
      const doc = {
        path,
        text,
        base: text,
        rev: '',
        at: Date.now(),
        policy: 'cache'
      };
      if (expect === null) await idb('docs', 'put', doc);
      else {
        const w = await putFresh('docs', doc, expect, false, same);
        if (w.unchanged) return done;
        if (w.stale) return {
          stale: true
        };
      }
      changed([path]);
      return done;
    }
    const entry = {
      path,
      text,
      at: new Date().toISOString(),
      author: cfg.identity.trigram || '',
      module: opts.module || '',
      ...(recalc ? {
        recalc: true
      } : {})
    };
    let replaced = false;
    if (expect === null) await idb('pending', 'put', entry);
    else {
      const r = await putFresh('pending', entry, expect, opts.override === true, same);
      if (r.unchanged) return done;
      if (r.stale) return {
        stale: true
      };
      replaced = r.replaced;
    }
    if (replaced) {
      window.dispatchEvent(new CustomEvent('frame-data-conflict', {
        detail: {
          count: 1
        }
      }));
      emitStatus();
    }
    // écritures en série du même chemin (deux modules qui se répondent) : la dernière est gardée, l'événement et la synchronisation viennent une fois par fenêtre
    const out = replaced ? {
      stale: false,
      replaced: true
    } : done;
    if (!opts.quiet && holdSerial(path, value, opts.module || '')) return out;
    changed([path]);
    emitStatus();
    if (!opts.quiet && !recalc) soon(path);
    return out;
  }
  // ---- garde des écritures (SOG-0209 : pilot/…/current_flight.json réécrit toutes les 4 à 6 s, deux modules qui se répondent, une synchronisation à chaque fois)
  //   1. sameAsKept : un `put` dont le contenu — hors updated_at / updatedAt de premier niveau — est celui qui est gardé ne fait rien ;
  //   2. holdSerial : un chemin que des écritures SANS geste récent (navigator.userActivation) font revenir à un contenu déjà écrit dans la fenêtre
  //      (revisits fois), ou écrit plus de plain fois, est « en série » : la dernière écriture reste en file, mais l'événement et la synchronisation
  //      ne partent qu'une fois par fenêtre, tant que la série dure (une fenêtre sans écriture la termine) ; dit une fois dans le diagnostic.
  //   Ce qui existait déjà : une file par chemin (une écriture en remplace une autre). Au poste avec lanceur, l'envoi est GROUPÉ (SOG-0279) : la minuterie part du PREMIER changement en attente et n'est pas rearmée par
  //   les suivants (group : cinq minutes au plus) ; tout ce qui a changé part alors en UN commit (avant, 2 s après la dernière écriture : un commit par pause de frappe, 335 le 10 novembre 2026).
  const guard = {
    revisits: 2,
    plain: 15,
    window: 30000,
    group: 5 * 60e3,
    here: 2e3 // aucun dépôt rattaché : pas de commit à grouper, l'écriture part au poste 2 s après
  };
  // SOG-0279 : trois classes de document, par chemin. DONNÉES (tout sauf ce qui suit) : écrites tout de suite, envoyées en groupe ; RETENU (le vol en cours) : écrit tout de suite, JAMAIS envoyé par un envoi
  // automatique, seulement par son geste (sendNow) ou « Synchroniser » ; APPAREIL (policy cache, device/) : jamais envoyé. Le choix du vol en cours est de l'utilisateur (Q-0035 : sur un geste, pas à chaque retouche).
  const HELD = /^pilot\/[^/]+\/current_flight\.json$/,
    isHeld = path => HELD.test(String(path || ''));
  // le vol d'exemple (« Voir la démo », frame/lib/demo_flight.js) : un vol en cours marqué `example: true` ne part JAMAIS, ni au geste ni à « Synchroniser » ; dès que le pilote le change, Carburant écrit `example: false` et il suit la règle du vol en cours
  const isExample = p => {
    try {
      return isHeld(p.path) && JSON.parse(p.text)?.example === true;
    } catch {
      return false;
    }
  };
  const serialState = new Map(),
    serialSeen = new Map();
  // un geste récent de l'utilisateur : navigator.userActivation quand le navigateur l'a (Chrome, Firefox 120, Safari 16.4), sinon le dernier appui ou la dernière touche vus ici (5 s) ;
  // sans cela, un navigateur plus ancien prendrait les allers-retours voulus d'un utilisateur (une case cochée, décochée, cochée) pour une série et retiendrait leur annonce
  let lastInput = 0;
  if (typeof addEventListener === 'function')
    for (const ev of ['pointerdown', 'keydown', 'touchstart']) addEventListener(ev, () => lastInput = Date.now(), {
      capture: true,
      passive: true
    });
  const gesture = () => navigator.userActivation ? !!navigator.userActivation.isActive : Date.now() - lastInput < 5000;
  const hashOf = str => {
    let h = 5381;
    for (let i = 0; i < str.length; i++) h = (h * 33 ^ str.charCodeAt(i)) >>> 0;
    return h;
  };
  /** Le texte écrit dit la même chose que ce qui est gardé pour ce chemin (la file d'abord, puis le document) ? */
  async function sameAsKept(path, text, value, opts) {
    const cache = opts.policy === 'cache' || isCache(path);
    return sameKept(path, cache ? await idb('docs', 'get', path) : (await idb('pending', 'get', path)) || await idb('docs', 'get',
      path), text, value);
  }
  /** La fiche gardée `kept` dit la même chose que le texte écrit (la comparaison de sameAsKept, sans lire) ? */
  function sameKept(path, kept, text, value) {
    if (!kept || kept.text == null) return false;
    if (kept.text === text) return true;
    if (!/\.json$/i.test(path)) return false;
    const old = valueOf(path, kept.text);
    return old !== null && sameData(old, value);
  }
  /** Note l'écriture ; vrai si le chemin est en série (l'événement et la synchronisation sont retenus jusqu'à la fin de la fenêtre). */
  function holdSerial(path, value, module) {
    const now = Date.now();
    let g = serialState.get(path);
    if (!g) serialState.set(path, g = {
      w: [],
      held: false,
      dirty: false,
      timer: 0
    });
    g.w = g.w.filter(e => now - e.t < guard.window);
    const h = hashOf(isObj(value) || Array.isArray(value) ? canon(bareOf(value)) : String(value)),
      repeat = g.w.some(e => e.h === h);
    g.w.push({
      t: now,
      h,
      m: module,
      act: gesture(),
      repeat
    });
    const quiet = g.w.filter(e => !e.act);
    if (!g.held && (quiet.filter(e => e.repeat).length >= guard.revisits || quiet.length >= guard.plain)) {
      g.held = true;
      const seen = serialSeen.get(path);
      if (!seen) {
        serialSeen.set(path, {
          path,
          module,
          count: g.w.length,
          at: new Date().toISOString()
        });
        console.warn(`serial writes of ${path} by ${module || '?'}: one event and one synchronisation per ${guard.window / 1000} s`);
      }
    }
    if (g.held) {
      g.dirty = true;
      const seen = serialSeen.get(path);
      if (seen) seen.count++;
      g.timer ||= setTimeout(() => releaseSerial(path), guard.window);
    }
    return g.held;
  }
  /** Fin d'une fenêtre d'un chemin en série : ce qui a été écrit depuis est annoncé une fois et synchronisé ; une fenêtre sans écriture finit la série. */
  function releaseSerial(path) {
    const g = serialState.get(path);
    if (!g) return;
    g.timer = 0;
    if (!g.dirty) {
      g.held = false;
      g.w = [];
      serialState.delete(path);
      return;
    }
    g.dirty = false;
    g.timer = setTimeout(() => releaseSerial(path), guard.window);
    changed([path]);
    emitStatus();
    soon(path);
  }
  // transport local au poste (le lanceur et son data/, T.quick) : une écriture part 2 s après la dernière, sans attendre
  // le passage de fond ; l'échange git (T.exchange) garde son rythme (passage « write » : sans échange) ; une écriture
  // fréquente et sans enjeu (opts.quiet : la position réelle d'un vol, toutes les 10 s) attend le passage de fond
  let groupTimer = 0,
    groupAt = 0;
  /** Arme l'envoi groupé au PREMIER changement en attente (pas de réarmement : cinq minutes au plus après lui) ; un document retenu (le vol en cours) ne l'arme pas. */
  const soon = path => {
    if (!cfg.transport?.quick || (path && isHeld(path)) || groupTimer) return;
    const wait = noRepoNow() ? guard.here : guard.group;
    groupAt = Date.now() + wait;
    groupTimer = setTimeout(() => {
      groupTimer = 0;
      groupAt = 0;
      sync({
        reason: 'write'
      });
    }, wait);
  };
  const disarmGroup = () => {
    clearTimeout(groupTimer);
    groupTimer = 0;
    groupAt = 0;
  };
  /** Supprime un fichier (suppression envoyée à la prochaine synchronisation ; document en cache : effacé ici). */
  async function remove(path, opts = {}) {
    if (launcherMark(path)) return;
    if (isCache(path) || (await idb('docs', 'get', path))?.policy === 'cache') {
      await idb('docs', 'delete', path);
      // un document sans trigramme déjà présent dans le dépôt (data/ d'avant cette règle) : sa suppression part, elle
      if (localOnly(path) && (await getMeta('remote'))?.tree?.[path]) await idb('pending', 'put', {
        path,
        text: null,
        at: new Date().toISOString(),
        author: cfg.identity.trigram || '',
        module: opts.module || ''
      });
      changed([path]);
      emitStatus();
      return;
    }
    await idb('pending', 'put', {
      path,
      text: null,
      at: new Date().toISOString(),
      author: cfg.identity.trigram || '',
      module: opts.module || ''
    });
    changed([path]);
    emitStatus();
    soon(path);
  }

  // ---------------------------------------------------------------- lecture d'un fichier absent du cache
  const fetching = new Map();
  // arbre du dépôt comparé à sa tête dans cette page (un passage a tiré, ou l'arbre vient d'être lu) : avant, l'arbre
  // gardé peut dater d'une session précédente (appli reprise sur le téléphone) et ignorer un fichier poussé depuis.
  // peek : arbre du moment lu pour une lecture ou une liste faites avant le premier passage (en mémoire seulement :
  // l'arbre gardé reste celui du dernier tirage, qui sait ainsi ce qui a changé depuis)
  let treeChecked = false,
    peek = null,
    peekP = null; // lecture de l'arbre du moment en cours : partagée par les lectures lancées en même temps
  /** L'arbre déjà connu, offert au transport pour ne lire que ce qui a changé entre l'ancienne tête et la nouvelle (SOG-0337, T2) ; un transport qui ne sait pas l'ignore. */
  const knownOf = remote => remote?.head && remote?.tree ? {
    head: remote.head,
    tree: remote.tree
  } : undefined;
  /** Arbre à jour pour une lecture : celui du dernier tirage s'il a été comparé à la tête dans cette page, sinon celui
   *  du moment (tête relue, arbre lu si elle a bougé), lu une seule fois pour toutes les lectures qui l'attendent (un
   *  module qui lit ses références au premier passage en lance plusieurs à la fois) ; hors ligne ou en échec : l'arbre
   *  gardé. */
  async function liveTree(T, remote) {
    if (treeChecked || navigator.onLine === false) return remote?.tree || null;
    if (peek) return peek.tree;
    peekP ||= (async () => {
      try {
        const head = await T.head(remote?.head);
        peek = {
          head,
          tree: head === remote?.head && remote?.tree ? remote.tree : await T.tree(head, knownOf(remote))
        };
        return peek.tree;
      } catch {
        return remote?.tree || null;
      }
    })().finally(() => peekP = null);
    return peekP;
  }
  /** Lit un fichier absent du cache par le transport (arbre lu d'abord s'il n'est pas connu) ; enveloppe ou null. */
  let lastReadError = null; // { path, message, at } : dernière lecture d'un fichier en échec (diagnostic)
  // SOG-0400 : les repères de temps du diagnostic — la dernière passe (durée), la lecture la plus longue depuis le chargement, et les dix derniers travaux du lanceur (attente de l'envoi
  // avant leur départ : « parti tout de suite », « attendu n ms », « borne atteinte ») : une prochaine recette dit elle-même où l'attente a eu lieu
  const timing = {
    pass: null,
    read: null,
    jobs: []
  };
  /** Le repère d'un travail du lanceur (client du lanceur, onWait) : { route, set, verb, ms, skipped, late }. */
  function noteJobWait(w) {
    if (!w || typeof w !== 'object') return;
    timing.jobs.unshift({
      at: new Date().toISOString(),
      job: `${String(w.set || '').slice(0, 30)}/${String(w.verb || '').slice(0, 30)}`,
      waitedMs: Math.max(0, Math.round(+w.ms || 0)),
      skipped: !!w.skipped,
      late: !!w.late
    });
    timing.jobs.length = Math.min(timing.jobs.length, 10);
  }
  let treeNowP = null; // { head, tree } du moment en cours de lecture, partagé tant qu'il n'est pas lu
  /** Tête et arbre du dépôt du moment, lus une seule fois pour toutes les demandes faites pendant la lecture : au
   *  premier passage, la reprise des copies locales et les premières lectures d'un module monté aussitôt partagent une
   *  seule chaîne ref → commit → arbre au lieu d'une chacune. Rien n'est gardé après : ni un échec (hors ligne), ni un
   *  arbre qui vieillirait. */
  const treeNow = T => treeNowP ||= (async () => {
    const remote = await getMeta(
        'remote'), // la tête et l'arbre du dernier passage : le lanceur répond « same », l'arbre n'est pas relu
      head = await T.head(remote?.head);
    return {
      head,
      tree: head === remote?.head && remote?.tree ? remote.tree : await T.tree(head, knownOf(remote))
    };
  })().finally(() => treeNowP = null);

  /** Un fichier binaire du dépôt (le logo de la compagnie, 1er nov. 2026) : ArrayBuffer ou null — sa révision dans l'arbre
   *  connu (l'arbre du moment s'il ne le porte pas, comme une lecture), lu par le transport (readBytes), gardé sur l'appareil
   *  par révision (meta « bytes:<chemin> ») ; hors ligne ou en échec, la copie gardée ; plus gros que max : une erreur
   *  err.tooBig, rien de gardé. Le contenu n'est ni décodé ni vérifié ici : l'appelant contrôle le type. */
  async function readBytes(path, {
    max = 512 * 1024
  } = {}) {
    const key = `bytes:${path}`,
      kept = await getMeta(key).catch(() => null),
      T = cfg.transport;
    if (!T?.readBytes || T.kind === 'local') return kept?.buf || null;
    let buf;
    try {
      const remote = await getMeta('remote');
      let tree = remote?.tree || (await treeNow(T)).tree;
      if (!tree[path] && remote) tree = (await liveTree(T, remote)) || tree;
      const rev = tree[path];
      if (!rev) return null;
      if (kept?.rev === rev) return kept.buf;
      buf = await T.readBytes(path, rev, {
        max
      });
      if (!(buf instanceof ArrayBuffer)) return null;
      if (buf.byteLength <= max) await setMeta(key, {
        rev,
        buf
      });
    } catch (e) {
      if (e?.tooBig) throw Object.assign(new Error(`${path}: larger than ${max} bytes`), {
        tooBig: true
      });
      return kept?.buf || null;
    }
    if (buf.byteLength > max) throw Object.assign(new Error(`${path}: larger than ${max} bytes`), {
      tooBig: true
    });
    return buf;
  }

  /** SOG-0349 : l'état de chaque lecture de fichier en cours, PARTAGÉE par chemin (un seul appel réseau par chemin, tous les demandeurs sur la même promesse) : { ctl, waiters (ceux qui l'attendent),
   *  gone (ceux qui ont cessé d'attendre : `abandon`), started (la requête est partie), why }. */
  const readMeta = new Map();
  /** Le plafond d'octets d'un fichier lu du dépôt, par politique (Sécurisation : n'importe quel pilote peut commiter un fichier énorme) : une base compilée (`reference`) plus haut qu'un document ; au-delà la lecture
   *  s'arrête (le transport compte les octets en lisant) et est dite illisible (why 'error'), jamais gardée ; une révision déjà refusée n'est pas relue. */
  const READ_CAP = {
    reference: 32 * 1024 * 1024, // = le plafond du cadre (transport_git.js MAX_READ, SOG-0358) : un module ne peut que l'abaisser
    document: 8 * 1024 * 1024,
    cache: 8 * 1024 * 1024
  };
  const capOf = policy => READ_CAP[policy] || READ_CAP.document;
  const bigRevs = new Map(); // chemin → révision refusée pour sa taille
  /** L'état d'une lecture en cours de ce chemin, ou null (rien en cours) : { state: 'queued' | 'reading' | 'limit', retryIn? } — « illisible, reprise dans n s » : la limite du dépôt la retient, le cadre la reprend seul. */
  function readState(path) {
    const m = readMeta.get(String(path || ''));
    if (!m) return null;
    const w = cfg.transport?.limit?.waiting?.();
    return w ? {
      state: 'limit',
      retryIn: Math.max(1, Math.ceil((w.until - Date.now()) / 1000))
    } : {
      state: m.started ? 'reading' : 'queued'
    };
  }
  const DETAIL_MS = 1500; // une lecture « avec détail » qui attend plus que cela dit pourquoi (limite, file) sans cesser d'être lue
  function fetchOne(path, policy) {
    if (deviceOnly(path)) return Promise.resolve(null);
    if (fetching.has(path)) return fetching.get(path);
    const startedAt = Date.now(),
      ctl = new AbortController(),
      meta = {
        ctl,
        waiters: 0,
        gone: 0,
        started: false
      },
      job = (async () => {
        let T = cfg.transport,
          tree;
        if (!T || T.kind === 'local') {
          // sans échange : une référence vient de la source en lecture seule, s'il y en a une
          if (policy !== 'reference' || !(T = refSource())) return null;
          tree = await refTree(T);
        } else {
          let remote = await getMeta('remote');
          // aucun arbre encore (tout premier passage) : celui du moment, lu une seule fois pour tout ce qui le demande
          if (!remote?.tree) {
            remote = {
              ...(await treeNow(T)),
              at: Date.now()
            };
            await setMeta('remote', remote);
            treeChecked = true;
          }
          tree = remote.tree;
          // fichier absent d'un arbre pas encore revérifié : arbre du moment (tête relue), sans attendre un passage
          if (!tree[path]) tree = (await liveTree(T, remote)) || tree;
        }
        let rev = tree[path];
        if (!rev) return null;
        if (bigRevs.get(path) === rev) throw Object.assign(new Error(`${path}: over the size cap`), {
          tooBig: true
        });
        // une lecture PATIENTE (SOG-0349) : une limite de requêtes de l'hôte la fait attendre (dite par la bande), jamais rendre « absent » ; PRIORITAIRE sur l'arbre de fond (ce qui est demandé en dernier,
        // l'écran en vue, passe d'abord) ; elle ne sort de la file que si plus personne ne l'attend ET qu'elle n'est pas partie
        let text;
        try {
          text = await T.read(path, rev, {
            signal: ctl.signal,
            patient: true,
            priority: 2,
            max: capOf(policy),
            onStart: () => {
              meta.started = true;
            }
          });
        } catch (e) {
          if (e?.tooBig) bigRevs.set(path, rev);
          throw e;
        }
        // lecture abandonnée entre-temps (abandon) : rendue à qui l'attend encore, sans rien écrire ni annoncer — une
        // révision plus ancienne arrivée tard n'écrase jamais celle d'une lecture plus récente (Sécurisation, ligne 129)
        if (fetching.get(path) !== job) return {
          text,
          rev,
          cached: false,
          pending: false,
          at: Date.now()
        };
        // SOG-0235 : la lecture a pris du temps ; pendant ce temps un passage a pu écrire le document (plus récent) et l'arbre pu avancer. Une copie écrite depuis le départ de la lecture, de
        // révision autre, est plus récente que celle-ci : rendue telle quelle, jamais récrite par l'ancienne ; un arbre qui a avancé fait relire la révision d'aujourd'hui (une fois).
        if (T.kind !== 'local') {
          for (let again = 0; again < 2; again++) {
            const [cur, now] = [await idb('docs', 'get', path), await getMeta('remote')],
            moved = now?.tree?.[path];
            if (cur && cur.rev && cur.rev !== rev && cur.at >= startedAt && cur.policy !== 'cache') return {
              text: cur.text,
              rev: cur.rev,
              cached: true,
              pending: false,
              at: cur.at
            };
            if (!moved || moved === rev) break;
            rev = moved;
            text = await T.read(path, rev, {
              signal: ctl.signal,
              patient: true,
              priority: 2,
              max: capOf(policy),
              onStart: () => {
                meta.started = true;
              }
            });
          }
        }
        await idb('docs', 'put', {
          path,
          text,
          base: text,
          rev,
          at: Date.now(),
          policy
        });
        changed([path], {
          remote: false
        });
        return {
          text,
          rev,
          cached: false,
          pending: false,
          at: Date.now()
        };
      })().finally(() => {
        const ms = Date.now() - startedAt;
        if (!timing.read || ms > timing.read.ms) timing.read = {
          path: String(path).slice(0, 200),
          ms,
          at: new Date().toISOString()
        };
      }).catch(e => {
        if (e?.aborted) throw e; // abandonnée par celui qui la demandait : pas une erreur de lecture
        lastReadError = {
          path,
          message: e?.offline ? 'offline' : e?.message || String(e),
          at: new Date().toISOString()
        };
        throw e;
      }).finally(() => fetching.get(path) === job && fetching.delete(path)); // abandonnée entre-temps : la suivante n'est pas touchée
    fetching.set(path, job);
    readMeta.set(path, meta);
    job.catch(() => {}).finally(() => readMeta.get(path) === meta && readMeta.delete(path));
    return job;
  }
  /** Un lecteur cesse d'attendre cette lecture (la borne d'un module, SOG-0349) : elle n'est PAS retirée ni relancée — une seule lecture par chemin, elle arrive plus tard, est gardée, `changed` le dit. Seule une
   *  demande que plus personne n'attend ET qui n'est pas encore partie sort de la file. */
  const abandon = path => {
    path = String(path || '');
    const m = readMeta.get(path);
    if (!m) return;
    // SOG-0349 : un module qui cesse d'attendre NE RETIRE RIEN et NE RELANCE RIEN : la lecture continue (une seule par chemin), arrive plus tard, est gardée, et l'événement `changed` le dit ;
    // seule une demande que plus personne n'attend ET qui n'est pas encore partie sort de la file (elle ne prend ni place ni part de la cadence)
    if (m.waiters > 0) {
      m.waiters--;
      m.gone++;
    }
    if (m.waiters <= 0 && !m.started) {
      fetching.delete(path);
      readMeta.delete(path);
      m.ctl.abort();
    }
  };

  // ---------------------------------------------------------------- source des références (transport local)
  /** Source en lecture seule des fichiers « reference » : seulement sans échange (transport local), si elle est réglée. */
  const refSource = () => (!cfg.transport || cfg.transport.kind === 'local') && cfg.references?.tree ? cfg.references : null;
  /** Arbre de la source des références (gardé dans meta « refs », relu s'il vient d'une autre source). */
  async function refTree(R) {
    const m = await getMeta('refs');
    if (m?.id === R.id && m.tree) return m.tree;
    const head = await R.head(),
      tree = await R.tree(head);
    await setMeta('refs', {
      id: R.id,
      head,
      tree,
      at: Date.now()
    });
    return tree;
  }
  /** Revalide les références du cache contre la source (tête changée : fichiers relus si leur révision change, retirés
   *  s'ils ont disparu) ; un échec (hors ligne) ne fait pas échouer le passage local, il est rapporté (warning). */
  async function pullRefs(result) {
    const R = refSource();
    if (!R) return;
    try {
      const m = await getMeta('refs'),
        head = await R.head();
      if (m?.id === R.id && m.head === head && m.tree) return;
      const tree = await R.tree(head);
      for (const doc of await idb('docs', 'getAll')) {
        if (doc.policy !== 'reference' || policyOf(doc.path) !== 'reference' || tree[doc.path] === doc.rev) continue;
        if (!tree[doc.path]) await idb('docs', 'delete', doc.path);
        else {
          const text = await R.read(doc.path, tree[doc.path]);
          await idb('docs', 'put', {
            ...doc,
            text,
            base: text,
            rev: tree[doc.path],
            at: Date.now()
          });
        }
        result.pulled.push(doc.path);
      }
      await setMeta('refs', {
        id: R.id,
        head,
        tree,
        at: Date.now()
      });
    } catch (e) {
      result.warning = e?.offline ? 'references offline' : e?.message || String(e);
    }
  }

  // ---------------------------------------------------------------- synchronisation
  /** Synchronise (un seul passage à la fois dans tous les onglets : Web Locks) : tirer puis pousser la file en un
   *  commit. Retour : { ok, pulled, pushed, conflicts, error }. */
  function sync({
    reason = 'manual',
    include = null
  } = {}) {
    if (syncing) return syncing;
    const lock = fn => navigator.locks?.request ? navigator.locks.request(`sog-frame-sync${OWN}`, fn) : fn();
    const t0 = Date.now();
    syncing = lock(async () => {
      await rulesReady;
      return run(reason, include);
    }).finally(() => {
      timing.pass = {
        ms: Date.now() - t0,
        reason,
        at: new Date().toISOString()
      };
      syncing = null;
      emitStatus();
    });
    emitStatus(false);
    return syncing;
  }
  /** Le lanceur vient de commiter dans data/ pour un VERBE (company-site : le champ `site`) et rend la nouvelle tête : la couche l'ADOPTE — l'arbre est relu à cette tête, les copies sans écriture en attente la suivent,
   *  une écriture en attente se fusionne comme pour toute écriture venue d'ailleurs — au lieu de la découvrir au prochain envoi (un second « Enregistrer » disait à tort que les réglages avaient changé). Sous le
   *  verrou des passages (jamais en même temps qu'un envoi). Faux, rien changé : sans lanceur, tête illisible (hexadécimale de 7 à 64 signes), ou lanceur qui ne répond pas. */
  function adoptHead(head) {
    const h = /^[0-9a-f]{7,64}$/i.test(String(head || '')) ? String(head).toLowerCase() : '',
      T = cfg.transport;
    if (!h || T?.id !== 'launcher') return Promise.resolve(false);
    const lock = fn => navigator.locks?.request ? navigator.locks.request(`sog-frame-sync${OWN}`, fn) : fn();
    return lock(async () => {
      await rulesReady;
      T.noteHead?.(h);
      const out = await pull(T, h);
      if (out.paths.length) changed([...new Set(out.paths)]);
      if (out.conflicts) window.dispatchEvent(new CustomEvent('frame-data-conflict', {
        detail: {
          count: out.conflicts
        }
      }));
      return true;
    }).catch(() => false);
  }
  // SOG-0235 / SOG-0136 : les conflits VUS depuis plus de 30 jours sont retirés (une fois par chargement, au premier passage) ; un conflit non vu, ou récent, reste, avec sa version perdante.
  const CONFLICT_KEEP_MS = 30 * 864e5;
  let trimmed = false;
  async function trimConflicts() {
    if (trimmed) return;
    trimmed = true;
    try {
      let n = 0;
      for (const c of await idb('conflicts', 'getAll'))
        if (launcherMark(c.path) || c.seen && Date.parse(c.at) < Date.now() -
          CONFLICT_KEEP_MS) { // SOG-0898 : un repère du lanceur gardé en conflit par une version d'avant est retiré, vu ou non
          await idb('conflicts', 'delete', c.id);
          n++;
        }
      for (const p of await idb('pending', 'getAll'))
        if (launcherMark(p.path)) {
          await idb('pending', 'delete', p.path);
          n++;
        }
      if (n) emitStatus();
    } catch {
      trimmed = false; // le magasin n'a pas répondu : au passage suivant
    }
  }
  async function run(reason, include = null) {
    void trimConflicts();
    const T = cfg.transport,
      result = {
        ok: false,
        reason,
        pulled: [],
        pushed: 0,
        conflicts: 0,
        error: ''
      },
      // ce que ce passage a tenté d'envoyer, fichier par fichier : [{ path, result }] (lastPushed) ; result : 'ok', ou la
      // raison dite par le transport (refus, erreur) ; vide quand rien n'a été tenté (hors ligne avant l'envoi, file vide)
      sent = [];
    let tried = null; // la file de la dernière tentative d'envoi qui n'a pas encore d'issue
    try {
      if (!T) throw new Error('no transport');
      await holdLocal();
      // un seul utilisateur, un seul appareil : la file devient le cache, rien n'est envoyé
      if (T.kind === 'local') {
        const pend = await idb('pending', 'getAll');
        await applyPushed(pend, null, null);
        result.pushed = pend.length;
        result.ok = true;
        await pullRefs(result);
        return done(result, sent);
      }
      // sans trigramme, rien ne part : ni lot (ses écritures attendent sur l'appareil), ni échange au nom de personne
      const who = !!cfg.identity.trigram;
      // transport qui échange lui-même avec un dépôt distant (lanceur : passage git du poste) : avant, pour recevoir
      if (reason !== 'write' && who) await exchange(T, result, reason);
      // premier passage avec un dépôt après un usage sans échange : les copies écrites ici sont reprises
      const mode = await getMeta('mode');
      if (mode?.kind === 'local' || (!mode && !(await getMeta('remote')))) await adoptLocal(T, (await treeNow(T)).tree, result);
      for (let i = 0; i < TRIES; i++) {
        const head = await T.head((await getMeta('remote'))?.head);
        const pulled = await pull(T, head);
        result.pulled.push(...pulled.paths);
        result.conflicts += pulled.conflicts;
        // le vol en cours (classe RETENU) ne part que sur « Synchroniser » ou son geste (SOG-0279) ; tout le reste part, en un seul commit
        // un recalcul (SOG-0282) ne part pas seul non plus : avec « Synchroniser » ou le geste du pilote sur ce chemin, ou quand une écriture du pilote l'a remplacé
        const pend = (await idb('pending', 'getAll')).filter(p => !isExample(p) && (!isHeld(p.path) || reason === 'manual' || include
          ?.has(p.path)) && (p
          .recalc !== true || reason === 'manual' || include?.has(p.path)));
        if (!pend.length || !who) {
          result.ok = true;
          result.held = who ? 0 : pend.length;
          return done(result, sent);
        }
        tried = pend;
        try {
          const remote = await getMeta('remote'),
            next = await T.commit(pend.map(p => ({
              path: p.path,
              text: p.text
            })), commitMessage(pend), head, remote);
          await applyPushed(pend, next, remote);
          for (const p of pend)
            if (!sent.some(s => s.path === p.path)) sent.push({
              path: p.path,
              result: 'ok'
            });
          tried = null;
          result.pushed = pend.length;
          result.ok = true;
          // puis après, pour envoyer le lot (ce qu'il a reçu en plus est tiré au passage suivant)
          if (reason !== 'write' && who) await exchange(T, result, reason);
          return done(result, sent);
        } catch (e) {
          // écriture refusée pour de bon (chemin ou type interdit) : sortie de la file vers les conflits, le reste repart
          if (e?.refused && await refuseWrite(e.refused, e.message, T.id)) {
            sent.push({
              path: e.refused,
              result: `refused: ${e.message || ''}`
            });
            i--;
            continue;
          }
          if (!e?.conflict) throw e; // le dépôt a bougé pendant l'envoi : tirer et repousser
        }
      }
      throw new Error('repository kept moving: try again');
    } catch (e) {
      result.error = e?.offline ? 'offline' : e?.message || String(e);
      // l'envoi tenté a échoué (refus du dépôt, erreur) : les fichiers de la file sont nommés avec la raison
      for (const p of tried || [])
        if (!sent.some(s => s.path === p.path)) sent.push({
          path: p.path,
          result: result.error
        });
      return done(result, sent);
    }
  }
  /** Écriture refusée définitivement par le transport (chemin ou type interdit) : retirée de la file, gardée dans les
   *  conflits (side 'refused' : ce qui devait être écrit, la raison, le transport) pour la reprendre ou l'écarter ; vrai
   *  si elle était en file. */
  async function refuseWrite(path, why, by) {
    const p = await idb('pending', 'get', path);
    if (!p) return false;
    await idb('pending', 'delete', path);
    await idb('conflicts', 'add', {
      path,
      kept: null,
      lost: p.text,
      side: 'refused',
      why: String(why || '').slice(0, 300),
      by: by || '',
      at: new Date().toISOString()
    });
    window.dispatchEvent(new CustomEvent('frame-data-conflict', {
      detail: {
        count: 1
      }
    }));
    emitStatus();
    return true;
  }
  /** Écritures en file sous un préfixe gardé sur l'appareil (pilot/ANON/, mises en file avant cette règle) : rangées dans
   *  le cache de l'appareil ; une suppression reste en file (elle retire du dépôt un fichier qui y était déjà). */
  async function holdLocal() {
    const moved = [];
    for (const p of await idb('pending', 'getAll')) {
      if (!localOnly(p.path) || p.text === null) continue;
      await idb('docs', 'put', {
        path: p.path,
        text: p.text,
        base: p.text,
        rev: '',
        at: Date.now(),
        policy: 'cache'
      });
      await idb('pending', 'delete', p.path);
      moved.push(p.path);
    }
    if (moved.length) emitStatus();
  }
  /** Reprise des copies écrites sans échange (transport local) au premier passage avec un dépôt : une copie absente du
   *  dépôt devient une écriture en attente ; présente des deux côtés et différente, fusion habituelle sans base commune
   *  (la plus récente gagne, l'autre est gardée dans les conflits) ; identique, rien. Ni le cache de l'appareil ni les
   *  références. Faite ici plutôt qu'au tirage, qui ne regarde que les préfixes des modules montés. */
  async function adoptLocal(T, tree, result) {
    const same = (path, a, b) => a === b || JSON.stringify(valueOf(path, a)) === JSON.stringify(valueOf(path, b));
    for (const d of await idb('docs', 'getAll')) {
      const pol = d.policy || policyOf(d.path) || 'document';
      if (pol === 'cache' || pol === 'reference' || isCache(d.path) || tree[d.path] === d.rev || await idb('pending', 'get', d.path))
        continue;
      const queue = text => idb('pending', 'put', {
        path: d.path,
        text,
        at: new Date().toISOString(),
        author: cfg.identity.trigram || ''
      });
      if (!tree[d.path]) {
        await queue(d.text);
        continue;
      }
      const remote = await T.read(d.path, tree[d.path]),
        m = same(d.path, d.text, remote) ? {
          text: remote,
          conflict: null
        } : mergeText(d.path, null, d.text, remote);
      await idb('docs', 'put', {
        ...d,
        text: remote,
        base: remote,
        rev: tree[d.path],
        at: Date.now()
      });
      if (!same(d.path, m.text, remote)) await queue(m.text);
      if (m.conflict) {
        result.conflicts++;
        await idb('conflicts', 'add', {
          path: d.path,
          ...m.conflict,
          at: new Date().toISOString()
        });
      }
      result.pulled.push(d.path);
    }
  }
  /** Échange propre au transport (T.exchange) ; un échec ne bloque pas le passage local, il est rapporté (warning). Passage
   *  « manual » (bouton de l'utilisateur) : un geste, le lanceur commite aussi la base aéronautique (sia/base) ; un passage de
   *  fond la laisse sur le poste. */
  // la cause d'un échec de publication et l'étape où il s'est produit (SOG-0155, tools/data_sync.py) : deux listes fermées, jamais un texte du réseau
  const SYNC_CAUSES = ['remote-refused', 'push-rejected', 'lfs-hook', 'auth', 'network', 'conflict', 'busy', 'timeout', 'launcher-error',
      'other'
    ],
    SYNC_STEPS = ['settle', 'commit', 'prepare', 'receive', 'untrack', 'push'];
  /** La demande du lanceur (SOG-0347) lue comme une entrée non sûre : des nombres bornés, des chemins en texte (200 au plus, 200
   *  caractères), l'empreinte en 16 chiffres hexadécimaux ; null sans demande. */
  function cleanAsk(a) {
    if (!a || typeof a !== 'object' || !/^[0-9a-f]{16}$/.test(a.fingerprint)) return null;
    const num = v => Math.min(1e6, Math.max(0, +v || 0)),
      list = v => (Array.isArray(v) ? v : []).slice(0, 200).map(x => String(x).slice(0, 200));
    return {
      why: (Array.isArray(a.why) ? a.why : []).filter(x => x === 'delete' || x === 'many'),
      deletedTotal: num(a.deletedTotal),
      changedTotal: num(a.changedTotal),
      limit: num(a.limit),
      deleted: list(a.deleted),
      changed: list(a.changed),
      stale: a.stale === true,
      fingerprint: a.fingerprint
    };
  }
  async function exchange(T, result, reason) {
    if (!T.exchange) return;
    try {
      const r = await T.exchange({
        gesture: reason === 'manual'
      });
      // compte rendu du lanceur (tools/data_sync.run) : des nombres et son message, ni chemins ni sortie de git
      if (r && typeof r === 'object') result.exchange = {
        ok: r.ok === true,
        committed: +r.committed || 0,
        held: +r.held || 0,
        received: +r.received || 0,
        pushed: r.pushed === true,
        conflicts: Array.isArray(r.conflicts) ? r.conflicts.length : +r.conflicts || 0,
        refused: Array.isArray(r.refused) ? r.refused.length : +r.refused || 0,
        settled: typeof r.settled === 'string' ? r.settled : '',
        // code d'un refus que la page sait dire (rewritten : historique du dépôt réécrit, à reprendre par un geste ; guard-held, guard-unpushed, shelf-failed : la garde de publication, frame/lib/guard_words.js)
        code: typeof r.code === 'string' ? r.code.slice(0, 30) : '',
        zones: guardZones(r.zones), // dit par l'état (guardPass), jamais lu ailleurs
        ask: cleanAsk(r.ask),
        cause: SYNC_CAUSES.includes(r.cause) ? r.cause : '',
        step: SYNC_STEPS.includes(r.step) ? r.step : '',
        message: String(r.message || '').slice(0, 300)
      };
      // la cause et l'étape seules : le message du lanceur (qui peut porter un identifiant ou un chemin du poste) n'est ni gardé ni montré
      result.exchangeError = result.exchange?.ok === false && !result.exchange.ask && !GUARD_CODES.includes(result.exchange.code) ? {
        cause: result.exchange.cause || 'other',
        step: result.exchange.step
      } : null;
    } catch (e) {
      result.warning = e?.offline ? 'exchange offline' : e?.message || String(e);
      result.exchangeError = e?.offline ? null : {
        cause: 'launcher-error'
      };
    }
  }
  /** Fin d'un passage : état gardé (dernière synchro réussie, erreur, ce qui a été envoyé), observateurs prévenus. */
  async function done(r, sent = []) {
    lastError = r.error;
    if (r.exchange) guardPass = GUARD_CODES.includes(r.exchange.code) ? {
      code: r.exchange.code,
      zones: r.exchange.zones
    } : null;
    if ('exchangeError' in r) exchangeError = r.exchangeError; // un passage sans échange (« write ») laisse le dernier compte rendu
    // plus rien d'ordinaire en attente : la minuterie du groupe s'éteint (un passage qui a tout envoyé n'est pas suivi d'un autre)
    if (r.ok && !(await idb('pending', 'getAll')).some(p => !isHeld(p.path) && p.recalc !== true)) disarmGroup();
    // ce qui vient de partir (lastPushed) : la liste du passage qui a tenté un envoi ; un passage qui n'en tente pas la laisse
    if (sent.length) await setMeta('lastPushed', {
      at: new Date().toISOString(),
      list: sent.slice(0, PUSHED_MAX).map(s => ({
        path: s.path,
        result: String(s.result || '').slice(0, 120)
      }))
    });
    backoff(r);
    // genre du dernier passage réussi (local ou dépôt) : un passage avec un dépôt après des passages locaux reprend les
    // copies écrites ici (adoptLocal)
    const kind = cfg.transport?.kind === 'local' ? 'local' : 'remote';
    if (r.ok && (await getMeta('mode'))?.kind !== kind) await setMeta('mode', {
      kind
    });
    const prev = await getMeta('status');
    await setMeta('status', {
      lastSync: r.ok ? new Date().toISOString() : prev?.lastSync || '',
      lastError: r.error
    });
    // les cinq derniers échecs (date, erreur telle que le transport l'a dite), pour le diagnostic copiable
    if (r.error) await noteFailure(r.error);
    if (r.pulled.length) changed([...new Set(r.pulled)]);
    if (r.conflicts) window.dispatchEvent(new CustomEvent('frame-data-conflict', {
      detail: {
        count: r.conflicts
      }
    }));
    return r;
  }
  /** Un échec de plus aux cinq derniers gardés pour le diagnostic copiable (date, texte court) : ceux des passages, et ce que
   *  le cadre y ajoute (une violation de la liste des sites autorisés de la page, 31 oct. 2026). */
  async function noteFailure(error) {
    await setMeta('failures', {
      list: [{
        at: new Date().toISOString(),
        error: String(error).slice(0, 200)
      }, ...((await getMeta('failures'))?.list || [])].slice(0, 5)
    });
  }
  /** Message du commit d'un lot : « RBR : 3 fichier(s) — disponibilites/RBR/2026-W43.json, … ». */
  const commitMessage = pend => `${cfg.identity.trigram || '?'} : ${pend.length} fichier(s) — ${pend.slice(0, 3).map(p => p.path).join(', ')}${pend.length > 3 ? ', …' : ''}`;
  /** Tire les changements du dépôt depuis la dernière tête connue : fichiers suivis remplacés, ou fusionnés avec une
   *  écriture en attente ; références revalidées seulement si elles sont déjà dans le cache. */
  async function pull(T, head) {
    const remote = await getMeta('remote'),
      out = {
        paths: [],
        conflicts: 0
      };
    if (remote?.head === head && remote.tree) {
      treeChecked = true;
      peek = null;
      return out;
    }
    const tree = await T.tree(head, knownOf(remote)),
      // la tête à laquelle CET arbre a été lu : le transport du lanceur lit l'arbre du moment, qui peut être plus récent que la tête demandée (adoptHead, une tête passée par un verbe) ;
      // la tête gardée avec l'arbre est celle de l'arbre, jamais une tête plus ancienne (le passage suivant ne relirait pas à tort, ni ne croirait l'arbre plus ancien qu'il n'est)
      treeAt = (typeof T.treeHead === 'function' && T.treeHead(tree)) || head,
      old = remote?.tree || {};
    for (const [path, rev] of Object.entries(tree)) {
      if (old[path] === rev && remote?.head) continue;
      if (deviceOnly(path)) continue;
      const pol = policyOf(path),
        doc = await idb('docs', 'get', path);
      if (!pol || doc?.rev === rev) continue;
      // référence jamais lue, apparue ou changée dans le dépôt : pas lue maintenant (à la demande), mais signalée, pour
      // qu'un service qui en dresse la liste (aerodb : zones publiées) la relise
      if (pol === 'reference' && !doc) {
        out.paths.push(path);
        continue;
      }
      let text;
      try {
        text = await T.read(path, rev, {
          max: capOf(pol)
        });
      } catch (e) {
        if (e
          ?.tooBig) { // un fichier plus gros que son plafond ne casse pas le passage : il n'est pas lu, la révision est retenue refusée
          bigRevs.set(path, rev);
          continue;
        }
        throw e;
      }
      let pend = await idb('pending', 'get', path);
      // SOG-0282 : un recalcul jamais envoyé cède devant la version d'un autre appareil (il se refait à l'ouverture) : ni fusion, ni conflit
      if (pend?.recalc === true && !((await getMeta('pushed'))?.revs?.[path] || []).includes(rev)) {
        await idb('pending', 'delete', path);
        pend = null;
      }
      // SOG-0136 : une révision que CE navigateur a poussée lui-même (les dix dernières, par chemin) n'est pas un autre appareil : sa propre version précédente qui revient — la locale gagne, sans entrée de conflit
      const own = ((await getMeta('pushed'))?.revs?.[path] || []).includes(rev);
      if (own && pend && pend.text !== null) await noteOwnSeen(path); // dit dans le diagnostic : combien de fois, et la dernière
      if (pend && pend.text !== null && !own) {
        const m = mergeText(path, doc?.base ?? null, pend.text, text);
        await idb('pending', 'put', {
          ...pend,
          text: m.text
        });
        if (m.conflict) {
          out.conflicts++;
          await idb('conflicts', 'add', {
            path,
            ...m.conflict,
            lostRev: rev, // la révision de la version perdante (le diagnostic dit si elle est « étrangère » ou inconnue)
            origin: 'foreign', // inconnue de ce navigateur : un autre appareil, une autre session, le lanceur
            at: new Date().toISOString()
          });
        }
      }
      await idb('docs', 'put', {
        path,
        text,
        base: text,
        rev,
        at: Date.now(),
        policy: pol
      });
      out.paths.push(path);
    }
    for (const path of Object.keys(old))
      if (!(path in tree) && !(await idb('pending', 'get', path)) && await idb('docs', 'get', path)) {
        await idb('docs', 'delete', path);
        out.paths.push(path);
      }
    await setMeta('remote', {
      head: treeAt,
      tree,
      at: Date.now()
    });
    treeChecked = true;
    peek = null;
    return out;
  }
  /** Écritures envoyées : la copie du cache devient la version écrite (révision : empreinte git), la file se vide
   *  (sauf une écriture refaite entre-temps), l'arbre connu suit. next : nouvelle tête (transport distant). */
  /** Les révisions que CE navigateur a poussées (SOG-0136) : { revs: { chemin: [dix dernières] } }, 200 chemins au plus ; un « distant » qui en porte une n'est pas un autre appareil. */
  const PUSHED_REVS = 10,
    PUSHED_PATHS = 200;
  async function notePushedRev(path, rev) {
    try {
      const m = (await getMeta('pushed')) || {},
        revs = {
          ...(m.revs || {})
        },
        list = (revs[path] || []).filter(r => r !== rev);
      list.push(rev);
      revs[path] = list.slice(-PUSHED_REVS);
      const keys = Object.keys(revs);
      for (const k of keys.slice(0, Math.max(0, keys.length - PUSHED_PATHS))) delete revs[k];
      await setMeta('pushed', {
        ...m,
        revs
      });
    } catch {
      /* la mémoire des révisions ne bloque jamais un envoi : au pire un conflit de plus, sans perte */
    }
  }
  /** Une version de ce navigateur revue comme « distante » : comptée, sans conflit (diagnostic : `ownVersions`). */
  async function noteOwnSeen(path) {
    try {
      const m = (await getMeta('pushed')) || {};
      await setMeta('pushed', {
        ...m,
        ownSeen: {
          n: (m.ownSeen?.n || 0) + 1,
          path: String(path).slice(0, 200),
          at: new Date().toISOString()
        }
      });
    } catch {
      /* rien : un compteur de diagnostic */
    }
  }
  async function applyPushed(pend, next, remote) {
    const tree = {
      ...(remote?.tree || {})
    };
    for (const p of pend) {
      if (p.text === null) {
        await idb('docs', 'delete', p.path);
        delete tree[p.path];
      } else {
        const rev = await gitSha(p.text);
        await notePushedRev(p.path, rev);
        await idb('docs', 'put', {
          path: p.path,
          text: p.text,
          base: p.text,
          rev,
          at: Date.now(),
          policy: policyOf(p.path) || 'document'
        });
        tree[p.path] = rev;
      }
      const now = await idb('pending', 'get', p.path);
      if (now && now.at === p.at && now.text === p.text) await idb('pending', 'delete', p.path);
    }
    if (next) await setMeta('remote', {
      head: next,
      tree,
      at: Date.now()
    });
  }

  // ---------------------------------------------------------------- synchronisation de fond
  // sans action de l'utilisateur : au démarrage, toutes les « every » ms en ligne, au retour du réseau, au réveil de la
  // page (téléphone rallumé, onglet revenu au premier plan, page reprise du cache de navigation) si une écriture attend
  // ou si la dernière synchronisation date de plus de « every » ; après un passage « hors ligne », nouvel essai après
  // retry, doublé à chaque échec, plafonné à every ; un seul onglet synchronise à la fois (Web Locks)
  let timer = null,
    retryTimer = null,
    retryDelay = 0;
  const remote = () => cfg.transport && (cfg.transport.kind !== 'local' || !!refSource());
  /** Passage de fond si l'appareil se dit en ligne et que le transport échange. */
  const tick = () => {
    if (navigator.onLine !== false && remote()) sync({
      reason: 'background'
    });
  };
  /** Vrai si un passage est dû : écriture en attente, ou dernière synchronisation plus vieille que every. */
  async function due() {
    const s = await status();
    return s.pending > 0 || !s.lastSync || Date.now() - Date.parse(s.lastSync) > (cfg.every || EVERY);
  }
  /** La page se cache ou se ferme : ce qui attend part tout de suite (un envoi au mieux ; la file est durable, rien n'est perdu s'il ne part pas). */
  async function leaving() {
    if (!remote() || !(await idb('pending', 'getAll').catch(() => [])).some(p => !isHeld(p.path))) return;
    sync({
      reason: 'write'
    }).catch(() => {});
  }
  /** Envoie TOUT ce qui attend avant qu'un travail du lanceur lise data/ (SOG-0279 : le travail ne doit pas lire une copie vieille de cinq minutes) ; rend le passage terminé, jamais d'exception. */
  async function sendPending() {
    try {
      await syncing?.catch(() => {});
      if (!remote() || !(await idb('pending', 'getAll').catch(() => [])).some(p => !isHeld(p.path))) return null;
      return await sync({
        reason: 'write'
      });
    } catch {
      return null;
    }
  }
  /** Envoie ce vol (ou ces chemins retenus) maintenant : son geste (« Envoyer ce vol à mes appareils »). */
  async function sendNow(paths) {
    await syncing?.catch(() => {});
    return sync({
      reason: 'send',
      include: new Set([].concat(paths || []).map(String))
    });
  }
  /** Réveil (page de nouveau visible, reprise du cache de navigation) : état rediffusé, passage s'il est dû. */
  async function wake() {
    emitStatus(false);
    if (remote() && await due()) tick();
  }
  /** Après un passage : « hors ligne » → nouvel essai programmé (délai doublé, plafonné) ; sinon délai remis à zéro. */
  function backoff(r) {
    clearTimeout(retryTimer);
    if (r.error !== 'offline' || !timer) {
      retryDelay = 0;
      return;
    }
    retryDelay = Math.min(cfg.every || EVERY, retryDelay ? retryDelay * 2 : cfg.retry || 60e3);
    retryTimer = setTimeout(tick, retryDelay);
  }
  /** Démarre la couche : synchronisation tout de suite, puis de fond (voir ci-dessus). */
  function start() {
    if (timer) return;
    timer = setInterval(tick, cfg.every || EVERY);
    tick();
    window.addEventListener('online', tick);
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible') wake();
      else void leaving();
    });
    window.addEventListener('pagehide', () => void leaving());
    window.addEventListener('pageshow', e => {
      if (e.persisted) wake();
    });
  }

  /** Les compagnies vues par l'appareil, pour le diagnostic : { index: { inTree, treeRev, docRev, pending, stale, codes }, files: { code: { settings, fleet } } }. */
  async function airlineDiagnostic(remote, tree) {
    const T = tree || {},
      doc = await idb('docs', 'get', 'airline/index.json').catch(() => null),
      pend = await idb('pending', 'get', 'airline/index.json').catch(() => null);
    let codes = [];
    try {
      codes = (JSON.parse(doc?.text || 'null')?.airlines || []).map(a => String(a?.code || '')).filter(c => AIRLINE_CODE.test(c)).slice(
        0, 20);
    } catch {
      codes = [];
    }
    return {
      index: {
        inTree: !!T['airline/index.json'],
        treeRev: String(T['airline/index.json'] || '').slice(0, 12),
        docRev: String(doc?.rev || '').slice(0, 12),
        pending: !!pend,
        stale: !!doc && !!T['airline/index.json'] && doc.rev !== T['airline/index.json'] && !pend,
        codes
      },
      files: Object.fromEntries(codes.map(c => [c, {
        settings: !!T[`airline/${c}/settings.json`],
        fleet: !!T[`airline/${c}/fleet.json`]
      }]))
    };
  }
  // ---------------------------------------------------------------- diagnostic (Réglages › Diagnostic, à copier)
  /** État de la couche pour un rapport : transport, état, arbre du dépôt gardé (tête, date, nombre de fichiers, comparé
   *  ou non à la tête dans cette page), chemins « reference » connus de l'arbre et gardés dans le cache, dernière
   *  lecture en échec. Sans réseau. */
  async function diagnostic() {
    const s = await status(),
      remote = await getMeta('remote'),
      tree = cfg.transport?.kind === 'local' ? (await getMeta('refs'))?.tree : remote?.tree,
      paths = Object.keys(tree || {}),
      refs = paths.filter(p => policyOf(p) === 'reference'),
      docs = await idb('docs', 'getAll');
    return {
      ...s,
      tree: tree ? {
        head: String((cfg.transport?.kind === 'local' ? (await getMeta('refs'))?.head : remote?.head) || '').slice(0, 12),
        at: new Date((cfg.transport?.kind === 'local' ? (await getMeta('refs'))?.at : remote?.at) || 0).toISOString(),
        files: paths.length,
        checked: treeChecked
      } : null,
      references: {
        known: refs.length,
        sia: refs.filter(p => p.startsWith('sia/base/')).length,
        aircraft: refs.filter(p => p.startsWith('AircraftDB/')).length,
        cached: docs.filter(d => d.policy === 'reference').length
      },
      lastReadError,
      timing: {
        pass: timing.pass,
        longestRead: timing.read,
        jobs: timing.jobs
      },
      // ce que la dernière lecture de l'arbre du dépôt a rendu (pages, entrées, fichiers) : un arbre lu en entier ? (SOG-0235, téléphone sans lanceur)
      treeRead: cfg.transport?.lastTree || null,
      // SOG-0337 : les limites de requêtes lues (attentes, secondes, dernière : statut, Retry-After lisible ou non, quota restant), la cadence tenue
      rateLimit: cfg.transport?.limit ? {
        ...cfg.transport.limit.info,
        pacing: {
          perMin: cfg.transport.limit.pacing.perMin,
          gapMs: cfg.transport.limit.pacing.gapMs
        }
      } : null,
      // les compagnies telles que CET appareil les voit (SOG-0235) : l'index dans l'arbre gardé et dans le document gardé (révisions, écriture en attente, copie plus ancienne que l'arbre), les codes qu'il cite, et, pour
      // chacun, ses deux fichiers dans l'arbre ; jamais le contenu
      airlines: await airlineDiagnostic(remote, tree),
      // chemins écrits en série depuis le chargement (SOG-0209) : « écritures en série de <chemin> par <module> », dits une fois
      serialWrites: [...serialSeen.values()],
      // les conflits gardés, sans contenu : quel fichier, quand, de quel côté, vu ou non (dix derniers ; SOG-0136 : « 3 conflits », quels fichiers, à quelle heure)
      conflictList: (await conflicts()).sort((a, b) => String(b.at).localeCompare(String(a.at))).slice(0, 10).map(c => ({
        path: String(c.path || '').slice(0, 200),
        at: c.at,
        side: c.side,
        seen: !!c.seen,
        // SOG-0136 : la version perdante est « étrangère » (révision inconnue de ce navigateur) ; « inconnue » pour une entrée d'avant cette mémoire
        origin: c.origin === 'foreign' ? 'foreign' : 'unknown',
        lostRev: String(c.lostRev || '').slice(0, 12)
      })),
      // les versions que CE navigateur avait poussées et a revues comme « distantes » (écartées sans conflit, SOG-0136) : combien, la dernière
      ownVersions: (await getMeta('pushed').catch(() => null))?.ownSeen || null,
      failures: (await getMeta('failures'))?.list || [] // les cinq derniers échecs de synchronisation, du plus récent
    };
  }

  // ---------------------------------------------------------------- conflits gardés
  /** Versions perdantes gardées (consultables) : [{ id, path, kept, lost, side, at, seen }]. */
  const conflicts = () => idb('conflicts', 'getAll');
  /** Marque un conflit comme vu (il ne compte plus dans l'état). */
  async function conflictSeen(id) {
    const c = await idb('conflicts', 'get', id);
    if (c) await idb('conflicts', 'put', {
      ...c,
      seen: true
    });
    emitStatus();
  }

  /** Conflit trouvé hors d'une synchronisation (fichier d'un poste, ex. fiche .lnmperf d'aerodb) : version perdante
   *  gardée comme un conflit de synchronisation, comptée au bouton du cadre et reprenable (restore). c : { path, kept,
   *  lost (texte), side }. Retour : l'identifiant du conflit. */
  async function noteConflict(c) {
    if (!c?.path || c.lost == null) return null;
    const id = await idb('conflicts', 'add', {
      path: String(c.path),
      kept: c.kept == null || typeof c.kept === 'string' ? c.kept ?? null : JSON.stringify(c.kept, null, 1),
      lost: typeof c.lost === 'string' ? c.lost : JSON.stringify(c.lost, null, 1),
      side: c.side || 'external',
      at: new Date().toISOString()
    });
    emitStatus();
    window.dispatchEvent(new CustomEvent('frame-data-conflict', {
      detail: {
        count: 1
      }
    }));
    return id;
  }

  /** Reprend une version écartée : elle redevient l'écriture en attente de son fichier (envoyée à la prochaine
   *  synchronisation), le conflit est marqué vu. Retour : le chemin, ou '' si le conflit n'existe plus. */
  async function restore(id) {
    const c = await idb('conflicts', 'get', id);
    if (!c?.lost && !(c?.side === 'refused' && c.lost === null)) return ''; // une suppression refusée se reprend aussi
    await idb('pending', 'put', {
      path: c.path,
      text: c.lost,
      at: new Date().toISOString(),
      author: cfg.identity.trigram || ''
    });
    await idb('conflicts', 'put', {
      ...c,
      seen: true,
      restored: new Date().toISOString()
    });
    changed([c.path]);
    emitStatus();
    return c.path;
  }

  // ---------------------------------------------------------------- transport local
  const transports = {
    /** Un seul utilisateur sur cet appareil : pas d'échange, le cache fait foi. */
    local: () => ({
      id: 'local',
      kind: 'local'
    })
  };

  // ---------------------------------------------------------------- état du cache, éviction, sauvegarde de l'appareil
  const bytesOf = text => new Blob([text ?? '']).size;
  /** Copies locales sous un préfixe, sans réseau : [{ path, rev, bytes, at, policy }] (écritures en attente non comprises :
   *  status().pending les compte). */
  async function cached(prefix = '') {
    return (await idb('docs', 'getAll')).filter(d => under(d.path, prefix)).map(d => ({
      path: d.path,
      rev: d.rev || '',
      bytes: bytesOf(d.text),
      at: d.at || 0,
      policy: d.policy || 'document'
    })).sort((a, b) => a.path.localeCompare(b.path));
  }
  /** Retire la copie locale d'un fichier « reference » (ou de tous ceux d'un préfixe finissant par /) : rien en file, rien
   *  envoyé ; relu à la prochaine demande. Les autres copies (documents, cache de l'appareil) ne sont jamais retirées
   *  ainsi. Rend le nombre de copies retirées. */
  async function evict(path) {
    const p = String(path || '');
    if (!p) return 0;
    const all = p.endsWith('/') ? (await idb('docs', 'getAll')).filter(d => under(d.path, p)) : [await idb('docs', 'get', p)].filter(
      Boolean);
    let n = 0;
    for (const d of all) {
      if ((d.policy || policyOf(d.path)) !== 'reference' || await idb('pending', 'get', d.path)) continue;
      await idb('docs', 'delete', d.path);
      n++;
    }
    return n;
  }
  /** Revalide ces chemins seulement, sans attendre un passage (frame/INTEGRATION.md § 4) : tête et arbre du dépôt du moment
   *  (transport local : de la source des références) lus une fois pour tous ; une copie dont la révision a changé est relue
   *  et remplacée, une copie « reference » disparue du dépôt est retirée, puis watch(chemins) ; une écriture en attente
   *  l'emporte (rien n'y est touché), un fichier de politique « cache » n'a pas de dépôt. Ne lève jamais. Rend { changed,
   *  unchanged, offline, errors? } (offline : la lecture s'est arrêtée, ce qui suit n'est pas touché ; errors : [{ path,
   *  message }] des fichiers que le dépôt a refusé de rendre). */
  async function revalidate(paths) {
    const list = [...new Set([].concat(paths || []).map(p => String(p || '')).filter(Boolean))],
      out = {
        changed: [],
        unchanged: [],
        offline: false
      };
    if (!list.length) return out;
    let src = cfg.transport,
      tree;
    try {
      if (!src || src.kind === 'local') {
        src = refSource();
        if (!src) return {
          ...out,
          unchanged: list
        };
        const head = await src.head();
        tree = await src.tree(head);
        await setMeta('refs', {
          id: src.id,
          head,
          tree,
          at: Date.now()
        });
      } else tree = (await treeNow(src)).tree;
    } catch (e) {
      return {
        ...out,
        offline: true,
        ...(e?.offline ? {} : {
          message: e?.message || String(e)
        })
      };
    }
    for (const path of list) {
      try {
        const pol = policyOf(path),
          doc = await idb('docs', 'get', path);
        if (pol === 'cache' || isCache(path) || await idb('pending', 'get', path)) {
          out.unchanged.push(path);
          continue;
        }
        const rev = tree[path];
        if (!rev) {
          if (doc && (doc.policy || pol) === 'reference') {
            await idb('docs', 'delete', path);
            out.changed.push(path);
          } else out.unchanged.push(path);
          continue;
        }
        if (doc?.rev === rev) {
          out.unchanged.push(path);
          continue;
        }
        const text = await src.read(path, rev);
        await idb('docs', 'put', {
          ...(doc || {}),
          path,
          text,
          base: text,
          rev,
          at: Date.now(),
          policy: doc?.policy || pol || 'reference'
        });
        out.changed.push(path);
      } catch (e) {
        if (e?.offline) {
          out.offline = true;
          break;
        }
        // lecture refusée (droits, taille) ou stockage de l'appareil en échec : la copie gardée reste, l'erreur est dite
        out.unchanged.push(path);
        (out.errors ||= []).push({
          path,
          message: e?.message || String(e)
        });
      }
    }
    changed(out.changed);
    return out;
  }
  const EXPORT = 'sog-frame-export/1';
  // clés de l'appareil (jeton GitHub, clé météo) : un document « cache » comme l'identité, mais jamais dans une
  // sauvegarde ni reprise d'une sauvegarde, et gardé par un remplacement
  const KEYS = 'device/keys.json';
  // réserve météo de l'appareil (frame/lib/weather_store.js) : une réserve relisible à sa source, propre à cet appareil
  // (son décompte des appels compris), jamais dans une sauvegarde ni reprise d'une sauvegarde
  const WEATHER = 'cache/weather/';
  // trace volée de l'appareil (device/trail.json, décision du 30 oct. : la trace reste locale) : jamais dans une sauvegarde
  const TRAIL = 'device/trail.json';
  // la table de l'état de CE poste par type de document (cache/data/scope.json, SOG-0754 lot 2 : lue du lanceur, clé builtAt par zone) : relisible, propre à ce poste,
  // jamais dans une sauvegarde ni reprise d'une sauvegarde (un autre poste la relirait de son lanceur)
  const SCOPE = 'cache/data/scope.json';
  // SOG-0875 : l'état de l'appareil gardé AVANT un remplacement (load mode « replace »), un document « cache » par remplacement, les ARCHIVE_KEEP derniers : dans la
  // forme de l'export (champ « export »), donc reprenable tel quel ; jamais dans une sauvegarde ni reprise d'une sauvegarde (un fichier déposé ne peut pas en planter un), gardé
  // par un remplacement
  const ARCHIVE = 'device/archive/',
    ARCHIVE_KEEP = 3;
  // le motif d'une indisponibilité (device/availability/<TRI>/<semaine>.json, module cpco : donnée personnelle, cet appareil seulement) : jamais dans une sauvegarde ni reprise d'une
  // sauvegarde, comme la trace ; un remplacement garde celui de cet appareil (Sécurisation, 29 déc. 2026)
  const AVAILABILITY = 'device/availability/';
  // SOG-0885 : les documents de l'appareil complétés champ par champ par un remplacement (le trigramme, l'accès : usages d'échange)
  const FIELDWISE = ['device/identity.json', 'device/usages.json'];
  // SOG (audit du 23 déc. 2026) : ce qu'une sauvegarde peut reprendre. Un chemin du fichier n'est repris que s'il est de forme fermée (lettres, chiffres, « _ . - / » et espace ; ni « .. »,
  // ni « / » initial, ni segment vide, ni segment « .git* » ; moins de 1024 signes) ET sous un préfixe d'écriture DÉCLARÉ ici (writable) : jamais data_tree.js, references/, AircraftDB/, .github/ (ce que le
  // dépôt partagé sert à la V2). Les plafonds (le fichier, un document, le nombre d'éléments) sont ESTIMÉS, non mesurés, et posés BAS (Sécurisation, 23 déc. 2026 : un JSON de 64 Mo prend plusieurs fois sa taille en mémoire,
  // l'onglet d'un téléphone peut être tué avant que le plafond serve) : à monter quand un export réel s'en approche (counts.bytes du plus gros export réel × 4) ; au-delà, le fichier entier est refusé ou le document écarté, et DIT (r.skipped).
  const IMPORT_MAX = {
    file: 16 * 1048576,
    doc: 4 * 1048576,
    items: 20000
  };
  // un segment fini par « . » ou une espace, ou nommé comme un périphérique de Windows (CON, NUL, AUX, COM1…) : le lanceur le refuse (data_file) ; l'écriture échouerait pour toujours et resterait en attente
  const pathShape = p => p.length > 0 && p.length < 1024 && /^[\p{L}\p{N}_./ -]+$/u.test(p) && !p.startsWith('/') && p.split('/').every(
    s => s !== '' && s !== '.' && s !== '..' && !/^\.git/i.test(s) && !/[. ]$/.test(s) && !
    /^(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?$/i.test(s));
  // un préfixe déclaré est un DOSSIER (fini par « / ») ou un fichier : jamais un dossier sans barre, qui prendrait ses voisins
  const takable = p => pathShape(p) && [...writable].some(w => p === w || w.endsWith('/') && p.startsWith(w));
  const SIDES = ['remote', 'local', 'mixed', 'refused', 'external'],
    ISO = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?Z$/;
  const iso = v => typeof v === 'string' && ISO.test(v) ? v : new Date().toISOString(),
    cut = (v, max) => typeof v === 'string' ? v.slice(0, max) : '',
    flag = v => v === true,
    shaped = (v, re) => typeof v === 'string' && re.test(v) ? v : '';
  /** Les documents de l'appareil dont la forme est FERMÉE (C5) : l'identité et les usages ; un autre ssort tel quel. Rend le texte nettoyé, ou null (illisible : l'élément n'est pas repris). */
  function closedText(path, text) {
    if (path !== 'device/identity.json' && path !== 'device/usages.json') return text;
    let o;
    try {
      o = JSON.parse(text);
    } catch {
      return null;
    }
    if (!o || typeof o !== 'object' || Array.isArray(o)) return null;
    return JSON.stringify(path === 'device/usages.json' ? {
      devices: flag(o.devices),
      users: flag(o.users),
      backend: flag(o.backend),
      single: !(flag(o.devices) || flag(o.users) || flag(o.backend)),
      updated_at: iso(o.updated_at)
    } : {
      trigram: shaped(o.trigram, /^[\w.-]{1,16}$/),
      ivao: shaped(o.ivao, /^\d{1,12}$/),
      vatsim: shaped(o.vatsim, /^\d{1,12}$/),
      simbrief: shaped(o.simbrief, /^[\w.-]{1,40}$/),
      home: shaped(o.home, /^[A-Z0-9]{2,8}$/),
      updated_at: iso(o.updated_at)
    });
  }
  const big = s => typeof s === 'string' && s.length > IMPORT_MAX.doc;
  /** Les éléments d'une sauvegarde, reconstruits avec leurs SEULES clés et des types vérifiés (C1) : rien du fichier n'entre dans la base tel quel. La politique d'un document est celle de CE poste (jamais celle du fichier :
   *  un « cache » forgé sous pilot/ ne serait jamais synchronisé). null : l'élément n'est pas repris. */
  const cleanDoc = d => {
    if (!d || typeof d.path !== 'string' || typeof d.text !== 'string' || !takable(d.path) || big(d.text)) return null;
    const text = closedText(d.path, d.text);
    if (text === null) return null;
    return {
      path: d.path,
      text,
      base: typeof d.base === 'string' && !big(d.base) && text === d.text ? d.base : text,
      rev: shaped(d.rev, /^[0-9a-f]{1,64}$/),
      at: Number.isFinite(d.at) && d.at > 0 ? d.at : Date.now(),
      policy: isCache(d.path) ? 'cache' : d.policy === 'reference' && policyOf(d.path) === 'reference' ? 'reference' : 'document'
    };
  };
  const cleanPending = p => !p || typeof p.path !== 'string' || !takable(p.path) || !(typeof p.text === 'string' || p.text === null) ||
    big(p.text) ? null : {
      path: p.path,
      text: p.text,
      at: iso(p.at),
      author: cut(p.author, 40)
    };
  const cleanConflict = c => {
    if (!c || typeof c.path !== 'string' || !takable(c.path) || ![c.kept, c.lost].every(v => v === null || v === undefined ||
        typeof v === 'string' && !big(v))) return null;
    return {
      path: c.path,
      kept: c.kept ?? null,
      lost: c.lost ?? null,
      side: SIDES.includes(c.side) ? c.side : 'external',
      ...(typeof c.why === 'string' ? {
        why: cut(c.why, 300)
      } : {}),
      ...(typeof c.by === 'string' ? {
        by: cut(c.by, 40)
      } : {}),
      at: iso(c.at)
    };
  };
  const saved = path => path !== KEYS && path !== TRAIL && path !== SCOPE && !path.startsWith(WEATHER) && !path.startsWith(ARCHIVE) && !
    path.startsWith(AVAILABILITY);
  /** Sauvegarde des données de l'appareil en un fichier JSON : { name, text, counts }. Copies (docs), écritures en attente,
   *  conflits ; les bases de référence (relisibles à leur source) seulement avec { references: true } ; ni jeton ni
   *  clé (device/keys.json laissé de côté), ni l'état du transport (meta, propre à l'appareil). */
  async function dump({
    references = false
  } = {}) {
    const docs = (await idb('docs', 'getAll')).filter(d => saved(d.path) && (references || d.policy !== 'reference')),
      pending = await idb('pending', 'getAll'),
      conflicts = await idb('conflicts', 'getAll'),
      at = new Date().toISOString();
    const text = JSON.stringify({
      format: EXPORT,
      at,
      trigram: cfg.identity.trigram || '',
      docs,
      pending,
      conflicts
    });
    return {
      name: `sog-appareil-${(cfg.identity.trigram || 'donnees').toLowerCase()}-${at.slice(0, 10)}.json`,
      text,
      counts: {
        docs: docs.length,
        pending: pending.length,
        conflicts: conflicts.length,
        bytes: bytesOf(text)
      }
    };
  }
  /** SOG-0875 : garde l'état actuel de l'appareil (la forme de l'export) dans device/archive/<date>.json ; rend { path, at } (path '' si l'appareil n'a rien à perdre) ; lève une erreur
   *  marquée { archive: true } si l'archive n'a pas pu être écrite (le remplacement ne part alors pas). Les ARCHIVE_KEEP plus récentes restent. */
  async function archiveDevice() {
    const old = await dump();
    if (!old.counts.docs && !old.counts.pending && !old.counts.conflicts) return {
      path: '',
      at: ''
    };
    const at = new Date().toISOString(),
      path = `${ARCHIVE}${at.replace(/[:.]/g, '-')}.json`;
    try {
      await put(path, {
        schema: 'sog-device-archive/1',
        at,
        reason: 'replace',
        counts: old.counts,
        export: JSON.parse(old.text)
      }, {
        policy: 'cache',
        force: true
      });
      const stale = (await idbKeys('docs', rangeOf(ARCHIVE))).sort().slice(0, -ARCHIVE_KEEP);
      for (const k of stale) await idb('docs', 'delete', k);
    } catch (e) {
      throw Object.assign(new Error('frame/store: the device archive could not be written'), {
        archive: true,
        cause: e
      });
    }
    return {
      path,
      at
    };
  }
  /** SOG-0884 : les archives d'avant un remplacement qui sont gardées (les ARCHIVE_KEEP dernières), la plus récente d'abord : [{ path, at, counts }] ; une archive illisible est laissée de côté. */
  async function archives() {
    const out = [];
    for (const path of (await idbKeys('docs', rangeOf(ARCHIVE))).sort().reverse()) try {
      const a = JSON.parse((await idb('docs', 'get', path))?.text || 'null');
      if (a?.schema === 'sog-device-archive/1' && a.at) out.push({
        path,
        at: String(a.at),
        counts: a.counts || {}
      });
    } catch {
      /* illisible : pas listée */
    }
    return out;
  }
  /** Reprend une sauvegarde (texte, File ou objet de dump). mode 'merge' (défaut) : rien de cet appareil n'est
   *  perdu — un fichier absent ici ou plus récent dans la sauvegarde (updated_at) devient une écriture en attente (copie
   *  de l'appareil, base de référence : copie directe), une écriture en attente d'ici l'emporte toujours ; les réglages
   *  de l'appareil (device/ : usages, identité, niveau) ne sont jamais repris (une sauvegarde restaure des données, pas
   *  le transport ni l'identité de cet appareil) ; mode 'replace' : copies, file et conflits de cet appareil remplacés
   *  par ceux de la sauvegarde, device/ compris (jamais de jeton : il n'est pas dans la sauvegarde). Rend { skipped (éléments du fichier non repris : chemin hors des préfixes déclarés ici ou de forme refusée, document trop gros), added,
   *  updated, kept, pending (à renvoyer au dépôt), conflicts, device (fichiers device/ laissés de côté) }. { dry: true } (mode merge seulement) : l'ESSAI À BLANC — les mêmes décisions, les
   *  mêmes comptes (plus dry: true), rien d'écrit, rien mis en file, personne prévenu ; l'écran de reprise dit ce que la reprise fera sans refaire la comparaison. */
  async function load(input, {
    mode = 'merge',
    dry = false
  } = {}) {
    if (dry && mode === 'replace') throw new Error('frame/store: only the merge mode can be rehearsed (dry)');
    if ((input instanceof Blob ? input.size : typeof input === 'string' ? input.length : 0) > IMPORT_MAX.file) throw new Error(
      'frame/store: the file is over the size ceiling');
    const src = typeof input === 'string' ? JSON.parse(input) : input instanceof Blob ? JSON.parse(await input.text()) : input;
    if (src?.format !== EXPORT || !Array.isArray(src.docs)) throw new Error('frame/store: not a device export (sog-frame-export/1)');
    // tout le fichier est vérifié AVANT la moindre écriture : le nombre d'éléments, puis chacun (forme du chemin, préfixe déclaré, taille) ; ce qui n'est pas repris est compté
    const raw = [src.docs, src.pending || [], src.conflicts || []];
    if (!raw.every(Array.isArray) || raw.reduce((n, l) => n + l.length, 0) > IMPORT_MAX.items) throw new Error(
      'frame/store: the file holds too many items');
    if (!writable.size) throw new Error(
      'frame/store: no write prefix is declared yet'); // le cadre n'a pas fini de démarrer : rien n'est repris
    const r = {
      dry: dry || undefined,
      skipped: 0,
      added: 0,
      updated: 0,
      kept: 0,
      pending: 0,
      conflicts: 0,
      device: 0
    };
    let docs = src.docs.map(cleanDoc).filter(d => d && saved(d.path)),
      pend = raw[1].map(cleanPending).filter(p => p && saved(p.path)),
      confl = raw[2].map(cleanConflict).filter(Boolean);
    const paths = [];
    // ce que le fichier porte et qui n'est pas repris (à part device/ en fusion, mis de côté exprès : r.device) : compté, dit par l'écran
    const total = raw.reduce((n, l) => n + l.length, 0);
    if (mode !== 'replace') {
      // fusion : device/ laissé de côté (les usages d'un autre appareil changeraient le transport de celui-ci)
      const n = docs.length + pend.length;
      docs = docs.filter(d => !under(d.path, 'device/'));
      pend = pend.filter(p => !under(p.path, 'device/'));
      r.device = n - docs.length - pend.length;
    }
    r.skipped = total - docs.length - pend.length - confl.length - r.device;
    if (mode === 'replace') {
      // SOG-0875 : l'état d'ici est gardé AVANT d'être remplacé (la V2 copiait les fichiers remplacés dans _avant_restauration/<date>/) ; sans archive, pas de remplacement
      const kept = await archiveDevice();
      r.archive = kept.path;
      r.archiveAt = kept.at;
      // les clés et la réserve météo de cet appareil ne sont pas dans une sauvegarde : gardées
      const all = await idb('docs', 'getAll'),
        own = all.filter(d => !saved(d.path));
      // SOG-0885 : une valeur ABSENTE de la sauvegarde n'efface pas celle de l'appareil : un document de device/ que la sauvegarde n'a pas reste ; l'identité et les usages
      // (le trigramme, l'accès) sont complétés champ par champ, la sauvegarde l'emportant quand elle donne une valeur
      const mine = all.filter(d => saved(d.path) && under(d.path, 'device/') && !docs.some(b => b.path === d.path)),
        merged = [];
      for (const b of docs.filter(x => FIELDWISE.includes(x.path))) {
        const cur = all.find(d => d.path === b.path);
        try {
          const o = JSON.parse(cur?.text || 'null'),
            n = JSON.parse(b.text);
          if (o && typeof o === 'object' && n && typeof n === 'object') {
            const fill = Object.fromEntries(Object.entries(o).filter(([k]) => n[k] === undefined || n[k] === null || n[k] === ''));
            if (Object.keys(fill).length) merged.push({
              ...b,
              text: JSON.stringify({
                ...n,
                ...fill
              })
            });
          }
        } catch {
          /* illisible : la sauvegarde l'emporte */
        }
      }
      docs = docs.filter(b => !merged.some(m => m.path === b.path)).concat(merged);
      r.device = mine.length + merged.length; // de cet appareil, gardés (en tout ou en partie)
      metaMem.clear();
      for (const s of ['docs', 'pending', 'conflicts']) await idb(s, 'clear');
      for (const d of own.concat(mine)) await idb('docs', 'put', d);
      for (const d of docs) await idb('docs', 'put', {
        ...d,
        restored: true
      });
      for (const p of pend) await idb('pending', 'put', p);
      for (const {
          id,
          ...c
        }
        of confl) await idb('conflicts', 'add', c);
      Object.assign(r, {
        added: docs.length,
        pending: pend.length,
        conflicts: confl.length
      });
      paths.push(...docs.map(d => d.path), ...pend.map(p => p.path));
    } else {
      // l'essai à blanc (dry) : les MÊMES décisions, rien d'écrit — ce que la vraie reprise aurait mis en file ou en copie est tenu à part pour que les décisions suivantes
      // le voient comme elles le verraient (une écriture en attente prise, une copie posée)
      const shadowPend = new Set(),
        shadowDoc = new Map(),
        docOf = async path => shadowDoc.get(path) ?? await idb('docs', 'get', path),
          pendOf = async path => shadowPend.has(path) || await idb('pending', 'get', path);
      const queue = async (path, text) => {
        if (dry) shadowPend.add(path);
        else await idb('pending', 'put', {
          path,
          text,
          at: new Date().toISOString(),
          author: cfg.identity.trigram || ''
        });
        r.pending++;
        paths.push(path);
      };
      // un document que la sauvegarde porte à la fois en copie (v1, la dernière synchronisée) et en écriture en attente (v2, modifiée depuis) : c'est v2 qui est comparée à
      // l'appareil, par la boucle des écritures en attente plus bas ; reprendre v1 d'abord la mettrait en file et v2 passerait pour « déjà en attente ici » (jamais reprise)
      const newer = new Set(pend.filter(p => p.text !== null).map(p => p.path));
      for (const d of docs.filter(x => !newer.has(x.path))) {
        const mine = await docOf(d.path);
        if (await pendOf(d.path) || mine?.text === d.text) {
          r.kept++;
          continue;
        }
        if (mine && !isNewer(valueOf(d.path, d.text), valueOf(d.path, mine.text))) {
          r.kept++;
          continue;
        }
        mine ? r.updated++ : r.added++;
        if (d.policy === 'cache' || d.policy === 'reference') {
          if (dry) shadowDoc.set(d.path, d);
          else await idb('docs', 'put', {
            ...d,
            at: Date.now()
          });
          paths.push(d.path);
        } else await queue(d.path, d.text);
      }
      // écritures en attente de la sauvegarde : reprises si rien n'attend ici pour ce fichier et si la copie d'ici n'est
      // ni la même ni plus récente ; une suppression en attente n'est jamais reprise (rien d'ici n'est perdu)
      for (const p of pend) {
        const mine = await docOf(p.path);
        if (p.text === null || await pendOf(p.path) || (mine && (mine.text === p.text || !isNewer(valueOf(p.path, p
              .text),
            valueOf(p.path, mine.text))))) r.kept++;
        else await queue(p.path, p.text);
      }
      const seen = new Set((await idb('conflicts', 'getAll')).map(c => `${c.path}|${c.at}|${c.lost}`));
      for (const {
          id,
          ...c
        }
        of confl)
        if (!seen.has(`${c.path}|${c.at}|${c.lost}`)) {
          if (!dry) await idb('conflicts', 'add', c);
          r.conflicts++;
        }
    }
    if (dry) return r; // l'essai à blanc : rien n'a changé, personne n'est prévenu
    changed([...new Set(paths)]);
    emitStatus();
    return r;
  }

  // ---------------------------------------------------------------- adaptateur d'un module
  /** Partie « data » de l'adaptateur d'un module : ses préfixes lus et écrits sont enregistrés ; une écriture hors de
   *  ses préfixes déclarés est refusée (un préfixe déclaré par plusieurs modules est partagé : chacun y écrit).
   *  decl : { reads: [préfixe | { prefix, policy }], writes: [préfixe | { prefix, merge | policy: 'cache' }] }. */
  function adapter(decl = {}) {
    declare(decl);
    const writes = [].concat(decl.writes || []).map(w => typeof w === 'string' ? w : w.prefix);
    // le garde est plus étroit que `under` (lecture, règles) : un préfixe qui finit par « / » est un dossier ; un préfixe SANS « / » final n'est que lui-même, au chemin
    // exact (« airline/settings.json » ne laisse pas passer « airline/settings.json.bak ») ; un motif à étoile : `under` (un segment par étoile)
    const allowed = path => writes.some(w => !w || w.includes('*') ? under(path, w) : w.endsWith('/') ? path.startsWith(w) : path === w);
    const guard = path => {
      if (!allowed(path)) throw new Error(`frame/store: ${decl.id || 'module'} may not write ${path} (not in its declared writes)`);
    };
    // SOG-0874 (cause 4, page gardée) : le cadre peut RETENIR les avis de cet adaptateur pendant que la page du module est suspendue (cachée, gardée en mémoire) : un avis de watch /
    // onStatus qui arrive alors n'est pas remis ; les chemins changés sont gardés (fusionnés par abonné) et remis d'un coup à la reprise. Une page suspendue ne fait ainsi AUCUN accès par ce chemin.
    let held = false;
    const pendingPaths = new Map(), // fn → Set de chemins
      pendingStatus = new Map(); // fn → dernier état
    const watchHeld = (prefix, fn) => {
      const off = watch(prefix, paths => {
        if (!held) return fn(paths);
        let s = pendingPaths.get(fn);
        if (!s) pendingPaths.set(fn, s = new Set());
        for (const x of paths) s.add(x);
      });
      return () => {
        off();
        pendingPaths.delete(fn);
      };
    };
    const onStatusHeld = fn => {
      const off = onStatus(s => held ? void pendingStatus.set(fn, s) : fn(s));
      return () => {
        off();
        pendingStatus.delete(fn);
      };
    };
    const api = {
      get,
      read,
      list,
      heldPaths,
      holdsAll,
      heldDocs,
      cached,
      evict,
      abandon,
      readState,
      revalidate,
      put: (path, value, opts) => (guard(path), put(path, value, {
        ...(opts || {}),
        module: decl.id || ''
      })),
      remove: path => (guard(path), remove(path, {
        module: decl.id || ''
      })),
      // SOG-0279 : envoie CES documents maintenant (le geste « Envoyer ce vol à mes appareils » : le vol en cours est retenu, il ne part pas seul) ; BORNÉ aux écritures déclarées du module : un chemin hors d'elles est refusé comme un `put`
      sendNow: paths => {
        const list = [].concat(paths || []).map(String);
        list.forEach(guard);
        return sendNow(list);
      },
      watch: watchHeld,
      adoptHead, // le lanceur a commité (un verbe) et rend la tête : la couche la prend (frame_data.js adoptHead)
      status,
      onStatus: onStatusHeld,
      // { gesture: true } : le geste de l'utilisateur dans le module (« Publier ») — un passage 'manual', comme le bouton de
      // l'en-tête (sia/base part aussi) ; sinon un passage de fond du module. Le compte rendu de l'échange : result.exchange
      sync: Object.assign((o = {}) => sync({
        reason: o?.gesture === true ? 'manual' : 'module'
      }), {
        gesture: true // le module sait que le cadre prend le geste (sinon « Publier » reste gris, jamais de repli sans geste)
      })
    };
    // pas énumérable : le module ne la voit pas parmi ses outils ; le cadre la tient (ctx.data.hold(true) à la suspension, hold(false) à la reprise → les chemins changés entre-temps)
    Object.defineProperty(api, 'hold', {
      value(on) {
        if (on) {
          held = true;
          return [];
        }
        held = false;
        const all = new Set();
        for (const [fn, s] of [...pendingPaths]) {
          pendingPaths.delete(fn);
          const ps = [...s];
          for (const x of ps) all.add(x);
          try {
            fn(ps);
          } catch (e) {
            console.error(e);
          }
        }
        for (const [fn, s] of [...pendingStatus]) {
          pendingStatus.delete(fn);
          try {
            fn(s);
          } catch (e) {
            console.error(e);
          }
        }
        return [...all];
      }
    });
    return api;
  }

  // ---------------------------------------------------------------- la compagnie courante (V3_SPECIFICATION § 10.38, étape 1)
  // Plusieurs compagnies dans un même dépôt : data/airline/index.json = { airlines: [{ code, name }] } (écrit par la migration du
  // lanceur / Réglages), data/airline/<code>/settings.json et fleet.json ; la compagnie « personnel » (code perso) est implicite, sous
  // pilot/<trigramme>/airline/perso/ ; sans index.json (avant la migration), la compagnie d'aujourd'hui (data/airline/settings.json et
  // fleet.json, code default). La compagnie courante est un réglage de l'appareil (meta « airline »), jamais synchronisé.
  // Tout fichier de data/ est une entrée non fiable (§ 10.36) : codes ^[a-z0-9]{2,8}$, noms bornés et sans caractère de commande,
  // vingt compagnies au plus ; les contenus (settings, fleet) sont rendus tels que lus, à échapper par qui les affiche.
  const AIRLINE_CODE = /^[a-z0-9]{2,8}$/,
    AIRLINE_PERSO = 'perso',
    AIRLINE_DEFAULT = 'default',
    AIRLINES_MAX = 20,
    AIRLINE_NAME_MAX = 80;
  const airlineName = v => typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, AIRLINE_NAME_MAX) : '';
  /** Les compagnies de data/airline/index.json : [{ code, name }] bornées et nettoyées ; null sans index (ou sans une seule entrée
   *  valide) : on est avant la migration. perso et default ne s'y déclarent pas (réservés). */
  async function airlineIndex() {
    declare({
      reads: ['airline/']
    }); // tiré même si aucun module ne l'a déclaré
    const v = await get('airline/index.json', {
      wait: true
    }).catch(() => null);
    if (!v || typeof v !== 'object' || !Array.isArray(v.airlines)) return null;
    const seen = new Set(),
      list = [];
    for (const a of v.airlines) {
      const code = typeof a?.code === 'string' ? a.code : '';
      if (!AIRLINE_CODE.test(code) || code === AIRLINE_PERSO || code === AIRLINE_DEFAULT || seen.has(code)) continue;
      seen.add(code);
      list.push({
        code,
        name: airlineName(a.name) || code
      });
      if (list.length >= AIRLINES_MAX) break;
    }
    return list.length ? list : null;
  }
  // le dossier de « Personnel » : le trigramme tel que les écrans de Réglages l'acceptent (2 à 5 majuscules ou chiffres), sinon ANON : un identifiant venu d'un fichier (une sauvegarde, un
  // appareil rangé) ne sert jamais de morceau de chemin tel quel (Sécurisation, 29 déc. 2026)
  const persoRoot = () => `pilot/${/^[A-Z0-9]{2,5}$/.test(cfg.identity?.trigram) ? cfg.identity.trigram : 'ANON'}/airline/perso/`;
  /** Les compagnies connues de l'appareil : [{ code, name }] — celles de l'index (ou « default », la compagnie d'aujourd'hui, sans
   *  index), puis « personnel » toujours en dernier. */
  async function airlines() {
    const idx = await airlineIndex();
    let list = idx;
    if (!list) {
      const st = await get('airline/settings.json', {
        wait: true
      }).catch(() => null);
      list = [{
        code: AIRLINE_DEFAULT,
        name: airlineName(st?.name) || AIRLINE_DEFAULT
      }];
    }
    return [...list, {
      code: AIRLINE_PERSO,
      name: 'Personnel'
    }];
  }
  /** Le code de la compagnie courante : le choix de l'appareil s'il est connu, sinon la première de l'index, sinon default. */
  async function currentCode() {
    const chosen = (await getMeta('airline'))?.code,
      known = (await airlines()).map(a => a.code);
    return known.includes(chosen) ? chosen : known[0];
  }
  /** La compagnie courante : { code, root, name, settings, fleet } — settings et fleet tels que lus (objet / null, non fiables : à
   *  échapper), name nettoyé et borné. « personnel » est créée vide à la première demande (settings.json et fleet.json sous
   *  pilot/<trigramme>/airline/perso/). */
  async function airline() {
    const code = await currentCode(),
      list = await airlines(),
      known = list.find(a => a.code === code) || {
        code,
        name: code
      },
      base = code === AIRLINE_PERSO ? persoRoot() : code === AIRLINE_DEFAULT ? 'airline/' : `airline/${code}/`;
    declare({
      reads: [base]
    });
    let [settings, fleet] = await Promise.all(['settings.json', 'fleet.json'].map(f => get(base + f, {
      wait: true
    }).catch(() => null)));
    if (code === AIRLINE_PERSO && settings === null && fleet === null) {
      const at = new Date().toISOString();
      settings = {
        schema: 1,
        code: AIRLINE_PERSO,
        name: 'Personnel',
        updated_at: at
      };
      fleet = {
        schema: 1,
        aircraft: [],
        updated_at: at
      };
      await put(base + 'settings.json', settings, {
        module: 'frame-data'
      });
      await put(base + 'fleet.json', fleet, {
        module: 'frame-data'
      });
    }
    const plain = v => v && typeof v === 'object' ? v : null;
    return {
      code,
      root: base, // le dossier de la compagnie (« airline/<code>/ ») : un fichier qu'elle nomme (le logo) s'y trouve, nulle part ailleurs
      name: code === AIRLINE_PERSO ? known.name : airlineName(plain(settings)?.name) || known.name,
      settings: plain(settings) && !Array.isArray(settings) ? settings : {},
      fleet: plain(fleet)
    };
  }
  /** Choisit la compagnie courante de l'appareil : un code connu (airlines()) ; faux sans effet si le code est inconnu. Un
   *  changement de compagnie est annoncé (événement « frame-data-airline » sur window, detail { code, name }), pas un choix
   *  répété. */
  async function setAirline(code) {
    const list = await airlines();
    if (typeof code !== 'string' || !list.some(a => a.code === code)) return false;
    const before = await currentCode();
    await setMeta('airline', {
      code
    });
    if (before !== code) window.dispatchEvent(new CustomEvent('frame-data-airline', {
      detail: {
        code,
        name: list.find(a => a.code === code).name
      }
    }));
    return true;
  }

  window.FrameData = {
    configure,
    start,
    adapter,
    declare,
    declareRules, // SOG-0443 : les règles de fusion de meta.writes de tous les modules, au démarrage
    holdRules,
    airline, // la compagnie courante { code, name, settings, fleet } (§ 10.38) ; airlines() : les compagnies connues ; setAirline(code)
    airlines,
    setAirline,
    isNewer, // la fiche a est plus récente que b, par l'instant de updated_at / updatedAt (la seule règle de comparaison des dates)
    sync,
    noteSyncStatus,
    forgetGuardPass,
    askState, // SOG-0347 : ce que le lanceur demande avant d'envoyer ; answerAsk('send' | 'restore', empreinte) ; discardPlan() / discard(empreinte) : « Tout jeter et reprendre le dépôt »
    answerAsk,
    discardPlan,
    discard,
    sendPending,
    noteJobWait,
    sendNow,
    isHeld,
    status,
    onStatus,
    conflicts,
    conflictSeen,
    noteConflict,
    restore,
    diagnostic,
    noteFailure,
    guard,
    pendingList,
    lastPushed,
    readBytes,
    heldPaths,
    holdsAll,
    heldDocs,
    cached,
    evict,
    revalidate,
    dump,
    archives,
    load,
    gitSha,
    merge,
    mergeText,
    transports,
    database: DB, // le nom de la base de cette page (« sogFrame », ou celui qu'une page d'essai a choisi)
    // pour les essais : le cache entier oublié (base fermée et effacée). SOG-0840 : jamais la base de l'appli par mégarde — elle ne s'efface que si
    // l'appelant la NOMME (reset({ erase: 'sogFrame' }), les essais qui jouent l'appli elle-même) ; une page d'essai a sa propre base (window.SOG_FRAME_DB)
    async reset({
      erase
    } = {}) {
      if (DB === DEFAULT_DB && erase !== DEFAULT_DB) throw new Error(`frame/store: reset() refuses to erase the device cache of the application (database « ${DEFAULT_DB} »): a test page names its own with window.SOG_FRAME_DB`);
      const d = await open().catch(() => null);
      d?.close();
      forget(d);
      dbP = null;
      await new Promise(res => {
        const r = indexedDB.deleteDatabase(DB);
        r.onsuccess = r.onerror = r.onblocked = () => res();
      });
      reads.length = rules.length = caches.length = 0;
      metaMem.clear();
      docForget();
      pendKeys.clear();
      pendKeysP = null;
      lastError = '';
      treeNowP = peekP = peek = null;
      treeChecked = false;
      trimmed = false;
      heal.clear();
      for (const g of serialState.values()) clearTimeout(g.timer);
      serialState.clear();
      serialSeen.clear();
    }
  };
})();
