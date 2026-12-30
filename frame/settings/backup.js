// Le fichier de sauvegarde complète de l'appareil (Q-0450, frame/settings/SPEC.md § 9) : le CONSTRUIRE et le LIRE, sans écran et sans réseau. Des fonctions pures : le stockage, les bases et le cadre
// leur sont donnés ; rien n'est écrit ici, ni lu ailleurs que dans ce qu'on leur passe. Le registre (backup_registry.js) dit quelles clés sont reprises : le TRAVAIL et les PRÉFÉRENCES seulement.
//
// Règles (Sécurisation, 23 déc. 2026) : le fichier lu est NON FIABLE (type, taille bornée AVANT le texte, schéma fermé, pas d'eval, pas de HTML) ; un hachage SHA-256 DÉTECTE un fichier abîmé, il n'authentifie
// pas ; une clé que ce registre ne nomme pas comme travail ou préférence est écartée et comptée (un fichier ne plante ni jeton, ni clé `sogFrame:`, ni chemin) ; une valeur qui ressemble à un secret ou
// qui nomme un lieu de CET ordinateur est écartée et comptée (le doute est un secret ou un lieu, jamais du travail) ; le trigramme n'est jamais repris d'un fichier ; une reprise AJOUTE ce qui manque ici
// et garde ce que l'appareil a déjà (rien n'est écrasé).
(() => {
  'use strict';

  const SCHEMA = 'sog-device-backup/2',
    LEGACY = 'sog-frame-export/1';
  /** Les bornes d'un fichier lu ou écrit, MESURÉES sur un appareil dense INVENTÉ du banc (jamais celui d'un utilisateur ; l'ergonome, 23 déc.) : 500 missions pèsent 1,6 Mio, 2 000 pèsent 6,4 Mio, et le
   *  stockage d'un navigateur plafonne lui-même à 5–10 Mio de caractères par origine : une valeur jusqu'à 8 Mio, 12 Mio en tout, 32 Mio pour le fichier (le cadre y met ses documents). Un appareil
   *  au-delà d'une borne n'écrit PAS de fichier (il le dit) : le travail n'est jamais perdu en silence. */
  const BOUNDS = Object.freeze({
    file: 32 * 2 ** 20, // octets du fichier (texte)
    keys: 200, // clés de `local` (le registre en reprend 57)
    value: 8 * 2 ** 20, // caractères d'une valeur
    total: 12 * 2 ** 20, // caractères de toutes les valeurs de `local`
    stores: 20, // magasins par base
    rows: 50000, // lignes par magasin
    depth: 12 // profondeur d'une valeur JSON qu'on retire des champs
  });
  const TOP = Object.freeze(['schema', 'createdAt', 'release', 'originClass', 'frame', 'local', 'databases', 'manifest']);

  // ce qui ressemble à un secret : la forme d'un jeton, une clé privée, une adresse avec identifiants, un champ qui s'appelle « jeton » et porte une valeur
  const SECRET = [
    /\bgh[pousr]_[A-Za-z0-9]{20,}/, /\bgithub_pat_[A-Za-z0-9_]{20,}/, /\bglpat-[A-Za-z0-9_-]{10,}/, /\bAKIA[0-9A-Z]{16}\b/,
    /-----BEGIN [A-Z ]*PRIVATE KEY-----/, /\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\./,
    /\bBearer\s+[A-Za-z0-9._~+/-]{16,}/i, /:\/\/[^\s/:@"']+:[^\s/@"']+@/,
    /"(?:access_?token|token|api_?key|secret|password|passwd|authorization|private_?key)"\s*:\s*"[^"]{6,}"/i
  ];
  // ce qui nomme un lieu de ce poste : un chemin d'un disque, un chemin réseau, un dossier d'utilisateur, une adresse de fichier
  const PLACE = [
    /(?<![A-Za-z0-9])[A-Za-z]:[\\/]/, /\\\\[^\s\\/:*?"'<>|]+\\/,
    /(?<![\w.:/-])\/(?:Users|home|root|Volumes|mnt|media|run\/media|private|var\/folders)\//, /file:\/\/\//i
  ];
  const secretLike = v => SECRET.some(re => re.test(v));
  const placeLike = (v, host) => PLACE.some(re => re.test(v)) || !!host && String(v).toLowerCase().includes(String(host).toLowerCase());

  const isObj = v => !!v && typeof v === 'object' && !Array.isArray(v);
  const plain = (v, depth = 0) => {
    if (depth > BOUNDS.depth) return null;
    if (Array.isArray(v)) return v.map(x => plain(x, depth + 1));
    if (!isObj(v)) return v;
    const o = {};

    for (const [k, x] of Object.entries(v)) {
      if (k === '__proto__' || k === 'constructor' || k === 'prototype') continue;
      o[k] = plain(x, depth + 1);
    }
    return o;
  };

  /** La valeur d'une clé sauvegardée, sans les champs que le registre retire (STRIP) : un texte, ou null si la valeur à nettoyer n'est pas un objet JSON lisible (elle n'est alors pas reprise). */
  function stripped(reg, key, value) {
    const fields = reg.STRIP?.[key];

    if (!fields?.length) return value;
    let o;

    try {
      o = JSON.parse(value);
    } catch {
      return null;
    }
    if (!isObj(o)) return null;
    o = plain(o);
    for (const f of fields) delete o[f];
    return JSON.stringify(o);
  }

  /** Ce que le stockage `storage` (localStorage ou sa doublure : length, key(i), getItem) donne au fichier : { local, dropped, counts }. `dropped` compte, par cause, ce qui n'est pas repris. */
  function collect(reg, storage, {
    hostName = ''
  } = {}) {
    const local = {},
      dropped = {
        class: 0,
        secret: 0,
        place: 0,
        bound: 0,
        unreadable: 0
      };
    let total = 0;

    for (let i = 0; i < (storage?.length || 0); i++) {
      const key = storage.key(i);

      if (typeof key !== 'string' || !reg.saved(key)) {
        dropped.class++;
        continue;
      }
      let v = storage.getItem(key);

      if (typeof v !== 'string') {
        dropped.unreadable++;
        continue;
      }
      v = stripped(reg, key, v);
      if (v === null) {
        dropped.unreadable++;
        continue;
      }
      if (secretLike(v)) {
        dropped.secret++;
        continue;
      }
      if (placeLike(v, hostName)) {
        dropped.place++;
        continue;
      }
      if (v.length > BOUNDS.value || Object.keys(local).length >= BOUNDS.keys || total + v.length > BOUNDS.total) {
        dropped.bound++;
        continue;
      }
      local[key] = v;
      total += v.length;
    }
    return {
      local,
      dropped,
      counts: {
        keys: Object.keys(local).length,
        chars: total
      }
    };
  }

  // LOT 2 (Sécurisation, 30 déc. : C1 à C6) : la base des missions des pages V2 (`defaIndex`). Seuls ses magasins `missions` ({ k, m }) et `meta` (la ligne de clé « missions ») entrent dans le fichier, par un schéma fermé ;
  // `availability` (le motif d'une indisponibilité), `reports`, `assignments`, `files`, `readMarks` n'y sont jamais ; une ligne hors schéma est écartée et comptée, jamais corrigée.
  const INDEX = Object.freeze({
    name: 'defaIndex',
    stores: Object.freeze(['missions', 'reports', 'meta']), // ceux que le fichier peut porter
    required: Object.freeze(['missions', 'meta']), // ceux sans lesquels la base n'est pas écrite (`reports` : lu s'il est là)
    key: 512, // `k`, et une clé de `order`
    row: 256 * 1024, // caractères d'une fiche `m` sérialisée
    report: 512 * 1024, // caractères d'un compte rendu `m` sérialisé
    legacy: 64 * 1024, // caractères de `legacyImported`
    folder: 260,
    order: 100000, // clés de `order`
    add: 20000 // lignes ajoutées par une reprise
  });
  const hasControl = s => /[\u0000-\u001f\u007f]/.test(s);
  const FORBIDDEN = new Set(['__proto__', 'constructor', 'prototype']);
  /** Une valeur JSON simple sans clé qui change un prototype (`__proto__`, `constructor`, `prototype`) à aucun niveau, et pas plus profonde que BOUNDS.depth. */
  const cleanTree = (v, depth = 0) => {
    if (depth > BOUNDS.depth) return false;
    if (Array.isArray(v)) return v.every(x => cleanTree(x, depth + 1));
    if (!isObj(v)) return v === null || ['string', 'number', 'boolean'].includes(typeof v);
    return Object.keys(v).every(k => !FORBIDDEN.has(k) && cleanTree(v[k], depth + 1));
  };
  /** Le dossier d'une fiche : un chemin RELATIF (jamais un dossier du poste) : ≤ 260, sans caractère de contrôle, sans segment « .. », ni « / » ou « \ » en tête, ni « X: », ni « // » ni « \\ ». */
  const folderOk = f => typeof f === 'string' && f.length <= INDEX.folder && !hasControl(f) && !f.split(/[\\/]/).includes('..') && !
    /^[\\/]/.test(f) && !/^[A-Za-z]:/.test(f) &&
    !f.includes('//') && !f.includes('\\\\');
  /** Une ligne du magasin `missions` : { k, m } ou null. C2 : `k` est l'identifiant de la fiche (au plus quelques « + », le doublon de `save`), ou « ~… » quand la fiche n'en a pas. */
  function missionRow(row) {
    if (!isObj(row) || Object.keys(row).some(x => x !== 'k' && x !== 'm') || typeof row.k !== 'string' || !row.k || row.k.length > INDEX
      .key || hasControl(row.k)) return null;
    const m = row.m;

    if (!isObj(m) || !cleanTree(m)) return null;
    const id = m.id;

    if (typeof id === 'string' && id !== '') {
      if (!row.k.startsWith(id) || !/^\+{0,8}$/.test(row.k.slice(id.length))) return null;
    } else if (id !== undefined && id !== null && id !== '' || !row.k.startsWith('~')) return null;
    if (Object.hasOwn(m, 'folder') && m.folder !== '' && !folderOk(m.folder)) return null;
    const {
      folder: _f,
      ...rest
    } = m,
    text = JSON.stringify(rest);

    if (JSON.stringify(m).length > INDEX.row || secretLike(text) || placeLike(text)) return null;
    return {
      k: row.k,
      m: plain(m)
    };
  }
  /** Une ligne du magasin `reports` : { key, pos, family, year, missionId, mission, date, m } ou null. Les quatre champs qui se lisent dans le compte rendu `m` (famille, année, numéro, date) doivent LUI correspondre ; `m` : un objet simple
   *  (mêmes règles que la fiche d'une mission), ni secret ni chemin du poste. La position `pos` est celle du fichier, jamais reprise telle quelle par une reprise. */
  function reportRow(row) {
    const keys = ['key', 'pos', 'family', 'year', 'missionId', 'mission', 'date', 'm'];

    if (!isObj(row) || Object.keys(row).some(x => !keys.includes(x)) || typeof row.key !== 'string' || !row.key || row.key.length > INDEX
      .key || hasControl(row.key)) return null;
    if (!Number.isInteger(row.pos) || row.pos < 0 || row.pos > 1e6) return null;
    const m = row.m,
      meta = isObj(m?.metadata) ? m.metadata : {};

    if (!isObj(m) || !cleanTree(m) || JSON.stringify(m).length > INDEX.report) return null;
    const date = typeof meta.date === 'string' ? meta.date : '',
      id = typeof meta.missionId === 'string' ? meta.missionId : '',
      family = typeof m.family === 'string' ? m.family : '';

    if (row.date !== date || row.year !== date.slice(0, 4) || row.missionId !== id || row.family !== family) return null;
    if (typeof row.mission !== 'string' || row.mission.length > INDEX.key || hasControl(row.mission) || date.length > 40 || id.length >
      INDEX.key || family.length > 64) return null;
    const text = JSON.stringify(m);

    if (secretLike(text) || placeLike(text)) return null;
    return {
      key: row.key,
      pos: row.pos,
      family,
      year: row.year,
      missionId: id,
      mission: row.mission,
      date,
      m: plain(m)
    };
  }
  /** La ligne `meta` de clé « missions » ({ key, updatedAt, order }) ou « reports » ({ key, updatedAt, legacyImported } : `sig`, les signatures des sources, est DÉRIVÉ et n'entre pas) ; null si elle sort du schéma. */
  function metaRow(row) {
    if (!isObj(row) || !['missions', 'reports'].includes(row.key)) return null;
    const allowed = row.key === 'missions' ? ['key', 'updatedAt', 'order'] : ['key', 'updatedAt', 'legacyImported', 'sig'];

    if (Object.keys(row).some(x => !allowed.includes(x))) return null;
    if (row.updatedAt !== undefined && (typeof row.updatedAt !== 'string' || row.updatedAt.length > 40)) return null;
    if (row.key === 'reports') {
      if (row.legacyImported !== undefined && (!isObj(row.legacyImported) || !cleanTree(row.legacyImported) || JSON.stringify(row
          .legacyImported).length > INDEX.legacy || secretLike(JSON.stringify(row.legacyImported)) || placeLike(JSON.stringify(row
          .legacyImported)))) return null;
      return {
        key: 'reports',
        updatedAt: row.updatedAt ?? '',
        legacyImported: row.legacyImported ?? {}
      };
    }
    if (row.order !== undefined && (!Array.isArray(row.order) || row.order.length > INDEX.order || row.order.some(x => typeof x !==
        'string' || !x || x.length > INDEX.key || hasControl(x)))) return null;
    return {
      key: 'missions',
      updatedAt: row.updatedAt ?? '',
      order: row.order ?? []
    };
  }
  /** Les magasins de `defaIndex` d'un fichier ou de la base : les deux seuls, leurs lignes nettoyées ; { stores, dropped } (`rows` : les lignes écartées, `class` : les magasins inconnus ou refusés). */
  function cleanIndex(stores) {
    const out = {},
      dropped = {
        rows: 0,
        class: 0,
        bound: 0
      };

    for (const [store, rows] of Object.entries(isObj(stores) ? stores : {})) {
      if (!INDEX.stores.includes(store) || !Array.isArray(rows)) {
        dropped.class++;
        continue;
      }
      if (rows.length > BOUNDS.rows) {
        dropped.bound++;
        continue;
      }
      const clean = [];

      for (const r of rows) {
        const x = store === 'missions' ? missionRow(r) : store === 'reports' ? reportRow(r) : metaRow(r);

        if (x && store === 'meta' && clean.some(y => y.key === x.key)) dropped.rows++; // une seule ligne par clé
        else if (x) clean.push(x);
        else dropped.rows++;
      }
      if (clean.length) out[store] = clean;
    }
    return {
      stores: out,
      dropped
    };
  }

  /** Les bases (name → { store → [lignes] }) : seules celles que le registre classe `work` ou `preference` sont reprises, avec un schéma fermé (objets simples, bornes par magasin et par ligne) ; `defaIndex` par `cleanIndex`. */
  function collectDatabases(reg, databases) {
    const out = {},
      dropped = {
        class: 0,
        bound: 0,
        secret: 0,
        rows: 0
      };

    for (const [name, stores] of Object.entries(isObj(databases) ? databases : {})) {
      if (!reg.DATABASES || !Object.hasOwn(reg.DATABASES, name) || !['work', 'preference'].includes(reg.DATABASES[name]) || !isObj(
          stores)) {
        dropped.class++;
        continue;
      }
      if (name === INDEX.name) {
        const x = cleanIndex(stores);

        dropped.class += x.dropped.class;
        dropped.bound += x.dropped.bound;
        dropped.rows += x.dropped.rows;
        if (Object.keys(x.stores).length) out[name] = x.stores;
        continue;
      }
      const dst = {};

      for (const [store, rows] of Object.entries(stores)) {
        if (!Array.isArray(rows) || Object.keys(dst).length >= BOUNDS.stores || rows.length > BOUNDS.rows) {
          dropped.bound++;
          continue;
        }
        const clean = rows.filter(r => isObj(r)).map(r => plain(r));

        if (clean.some(r => secretLike(JSON.stringify(r)))) {
          dropped.secret++;
          continue;
        }
        dst[store] = clean;
      }
      out[name] = dst;
    }
    return {
      databases: out,
      dropped
    };
  }

  /** Le SHA-256 (hexadécimal) d'un texte. */
  async function sha256(text) {
    const buf = await globalThis.crypto.subtle.digest('SHA-256', new TextEncoder().encode(String(text)));

    return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');
  }
  const sections = async o => ({
    frame: await sha256(JSON.stringify(o.frame ?? null)),
    local: await sha256(JSON.stringify(o.local ?? {})),
    databases: await sha256(JSON.stringify(o.databases ?? {}))
  });

  /** Construit le fichier : { ok, file, text, dropped, counts } ; { ok: false, reason: 'bound', dropped } quand une valeur, le total ou le fichier dépasse sa borne (aucun fichier : le travail n'est pas coupé en silence). `frame` : ce que FrameData.dump() donne (son document, jamais ses clés) ; `databases` : name → { store → [lignes] } (celles du registre seulement). */
  async function build({
    reg = window.SogBackupRegistry,
    storage,
    frame = null,
    databases = {},
    release = '',
    originClass = '',
    hostName = '',
    now = new Date()
  } = {}) {
    const c = collect(reg, storage, {
        hostName
      }),
      d = collectDatabases(reg, databases),
      file = {
        schema: SCHEMA,
        createdAt: now.toISOString(),
        release: String(release).slice(0, 80),
        originClass: originClass === 'shared' ? 'shared' : 'exclusive',
        frame,
        local: c.local,
        databases: d.databases
      };

    if (c.dropped.bound || d.dropped.bound) return {
      ok: false,
      reason: 'bound',
      dropped: {
        ...c.dropped,
        databases: d.dropped
      }
    };
    file.manifest = {
      counts: {
        local: c.counts.keys,
        databases: Object.keys(d.databases).length
      },
      sha256: await sections(file)
    };
    const text = JSON.stringify(file);

    if (text.length > BOUNDS.file) return {
      ok: false,
      reason: 'bound',
      dropped: c.dropped
    };
    return {
      ok: true,
      file,
      text,
      dropped: {
        ...c.dropped,
        databases: d.dropped
      },
      counts: {
        ...c.counts,
        bytes: text.length
      }
    };
  }

  /** La date d'un fichier lue en texte (bornée) : une date ISO ou ''. */
  const isoOf = v => typeof v === 'string' && /^\d{4}-\d\d-\d\dT[\d:.]{8,12}Z?$/.test(v.slice(0, 40)) ? v.slice(0, 40) : '';
  const refuse = reason => ({
    ok: false,
    reason
  });

  /** Lit un fichier ENTIER déjà en texte (`size` : sa taille lue AVANT le texte) : { ok, reason, local, frame, databases, dropped, legacy }. Rien n'est écrit ici ; une cause de refus est un code fermé :
   *  size, json, schema, newer, shape, hash. Les clés que ce registre ne reprend pas sont écartées et comptées. */
  async function parse(text, {
    reg = window.SogBackupRegistry,
    size = null
  } = {}) {
    if (typeof text !== 'string' || (size ?? text.length) > BOUNDS.file || text.length > BOUNDS.file) return refuse('size');
    let o;

    try {
      o = JSON.parse(text);
    } catch {
      return refuse('json');
    }
    if (!isObj(o)) return refuse('shape');
    if (o.format === LEGACY) {
      // l'ancien fichier du cadre (`format`, comme FrameData.dump() l'écrit) : seulement sa section `frame` (le fichier entier en est la forme)
      if (!Array.isArray(o.docs)) return refuse('shape');
      return {
        ok: true,
        legacy: true,
        at: isoOf(o.at),
        local: {},
        databases: {},
        frame: dropTrigram(o),
        origin: originOf(o),
        dropped: {}
      };
    }
    if (typeof o.schema !== 'string' || !o.schema.startsWith('sog-device-backup/')) return refuse('schema');
    if (o.schema !== SCHEMA) return refuse('newer');
    if (Object.keys(o).some(k => !TOP.includes(k)) || !isObj(o.local) || !isObj(o.databases ?? {}) || !isObj(o.manifest?.sha256))
      return refuse('shape');
    if (o.frame !== null && o.frame !== undefined && !(isObj(o.frame) && o.frame.format === LEGACY && Array.isArray(o.frame.docs)))
      return refuse('shape');
    const want = await sections(o),
      have = o.manifest.sha256;

    if (['frame', 'local', 'databases'].some(k => have[k] !== want[k])) return refuse('hash');
    const local = {},
      dropped = {
        class: 0,
        secret: 0,
        place: 0,
        bound: 0,
        unreadable: 0
      };
    let total = 0;

    for (const [key, v] of Object.entries(o.local)) {
      if (Object.hasOwn(Object.prototype, key) || !reg.saved(key)) {
        dropped.class++;
        continue;
      }
      if (typeof v !== 'string') {
        dropped.unreadable++;
        continue;
      }
      // la MÊME règle qu'à la construction (Sécurisation C1, 30 déc.) : les champs que le registre retire (`returnUrl`, `trigram`) sont ôtés d'un fichier à hachage juste aussi ; une valeur à nettoyer qui n'est
      // pas un objet JSON lisible est écartée
      const clean = stripped(reg, key, v);

      if (clean === null) {
        dropped.unreadable++;
        continue;
      }
      if (secretLike(clean)) {
        dropped.secret++;
        continue;
      }
      if (placeLike(clean)) {
        dropped.place++;
        continue;
      }
      if (clean.length > BOUNDS.value || Object.keys(local).length >= BOUNDS.keys || total + clean.length > BOUNDS.total) {
        dropped.bound++;
        continue;
      }
      local[key] = clean;
      total += clean.length;
    }
    const d = collectDatabases(reg, o.databases ?? {});

    return {
      ok: true,
      legacy: false,
      at: isoOf(o.createdAt),
      local,
      databases: d.databases,
      frame: isObj(o.frame) ? dropTrigram(o.frame) : null,
      origin: isObj(o.frame) ? originOf(o.frame) : '',
      dropped: {
        ...dropped,
        databases: d.dropped
      }
    };
  }
  /** Le trigramme de CELUI QUI A FAIT le fichier, pour le DIRE seulement (jamais repris : voir `dropTrigram`) : le texte s'il a la forme d'un trigramme du cadre, sinon vide. */
  const originOf = frame => typeof frame?.trigram === 'string' && /^[\w.-]{1,16}$/.test(frame.trigram) ? frame.trigram : '';
  /** Le trigramme n'est jamais repris d'un fichier (il est celui de CET appareil) : la copie de la section, sans lui. */
  function dropTrigram(frame) {
    const f = plain(frame);

    delete f.trigram;
    return f;
  }

  /** Ce qu'une reprise ferait, sans rien écrire : { add: { clé: valeur }, kept: [clés déjà ici] }. Une reprise AJOUTE ce qui manque et garde ce que l'appareil a déjà. */
  function plan(local, storage) {
    const add = {},
      kept = [];

    for (const [k, v] of Object.entries(local || {})) {
      if (storage?.getItem(k) === null || storage?.getItem(k) === undefined) add[k] = v;
      else kept.push(k);
    }
    return {
      add,
      kept
    };
  }

  /** Construit le fichier en gardant tout le travail : quand la borne du fichier est dépassée À CAUSE de la base des anciennes pages (le fichier tiendrait sans elle), le magasin qui le fait dépasser est laissé de côté SEUL — les comptes rendus d'abord, puis les missions — et dit (`big`) ; jamais le refus de toute la sauvegarde pour lui. Si la cause est ailleurs (une valeur du navigateur trop grosse), rien n'est retiré : { built: { ok: false } }. Rend { built, big, databases }. */
  async function buildFitting(args = {}) {
    const without = (databases, store) => ({
      ...databases,
      [INDEX.name]: {
        ...databases[INDEX.name],
        [store]: [],
        meta: (databases[INDEX.name].meta || []).filter(m => m.key !== store)
      }
    });
    let databases = args.databases ?? {},
      built = await build({
        ...args,
        databases
      });
    const big = {};

    if (built.ok || built.reason !== 'bound' || !databases[INDEX.name]) return {
      built,
      big,
      databases
    };
    // le fichier tiendrait-il sans la base des anciennes pages ? sinon la cause est ailleurs : on ne retire rien pour rien
    const bare = await build({
      ...args,
      databases: {}
    });

    if (!bare.ok) return {
      built,
      big,
      databases
    };
    for (const store of ['reports', 'missions']) {
      if (built.ok || !databases[INDEX.name][store]?.length) continue;
      big[store] = true;
      databases = without(databases, store);
      built = await build({
        ...args,
        databases
      });
    }
    return {
      built,
      big,
      databases
    };
  }

  /** Les chemins de ce que la V3 écrit et que la ligne de la sauvegarde compte : les fichiers de mission `missions/<dossier>/<ID>/mission<ID>.yaml` (ni le registre ni les affectations), les comptes rendus `cr/reports/…`, les brouillons `cache/missions/draft_….json`. */
  const V3_PATHS = Object.freeze({
    missions: /^missions\/[^/]+\/[^/]+\/mission[^/]*\.ya?ml$/,
    reports: /^cr\/reports\/.+\.json$/,
    drafts: /^cache\/missions\/draft_[^/]+\.json$/
  });
  const v3Kind = path => Object.keys(V3_PATHS).find(k => V3_PATHS[k].test(path));
  /** Ce que la V3 a écrit dans le cadre, compté sur les DOCUMENTS (copies et écritures en attente, un chemin une fois) : { missions, reports, drafts }. Des entiers. */
  function frameCounts(frame) {
    const paths = new Set([...(Array.isArray(frame?.docs) ? frame.docs : []), ...(Array.isArray(frame?.pending) ? frame.pending : [])]
        .filter(d => isObj(d) && typeof d.path === 'string' && d.text !== null).map(d => d.path)),
      out = {
        missions: 0,
        reports: 0,
        drafts: 0
      };

    for (const p of paths) {
      const k = v3Kind(p);

      if (k) out[k]++;
    }
    return out;
  }
  const STAMPS_MAX = 5000;
  /** L'empreinte des documents de la V3 d'un fichier : { chemin : « <instant>:<octets> » } (la même que celle des copies du cadre, `FrameData.cached`), pour dire plus tard ce qui a changé depuis ; null au-delà de 5 000 documents (la comparaison se tait, jamais fausse). */
  function docStamps(docs) {
    const out = {},
      enc = new TextEncoder();
    let n = 0;

    for (const d of Array.isArray(docs) ? docs : []) {
      if (!isObj(d) || typeof d.path !== 'string' || typeof d.text !== 'string' || !v3Kind(d.path)) continue;
      if (++n > STAMPS_MAX) return null;
      out[d.path] = `${Number(d.at) || 0}:${enc.encode(d.text).length}`;
    }
    return out;
  }
  /** Ce qui a changé depuis : les documents de la V3 d'aujourd'hui (`rows` : [{ path, bytes, at }], `FrameData.cached`) dont l'empreinte n'est pas celle de la sauvegarde (absents ou changés) : { missions, reports, drafts } ; null quand la sauvegarde n'a pas d'empreinte (la comparaison est alors impossible : la ligne se tait). */
  function sinceCounts(seen, rows) {
    if (!isObj(seen)) return null;
    const out = {
      missions: 0,
      reports: 0,
      drafts: 0
    };

    for (const r of Array.isArray(rows) ? rows : []) {
      const k = isObj(r) && typeof r.path === 'string' ? v3Kind(r.path) : null;

      if (k && seen[r.path] !== `${Number(r.at) || 0}:${Number(r.bytes) || 0}`) out[k]++;
    }
    return out;
  }

  /** Les nombres de travail d'un jeu de clés (le fichier construit ou lu, ou ce navigateur) : { missions, drafts }, des entiers. Des nombres de CE navigateur : ils ne s'écrivent jamais dans un fichier du dépôt. */
  function workCounts(local) {
    const json = k => {
      try {
        return JSON.parse(local?.[k]);
      } catch {
        return null;
      }
    };
    const reg = json('missionRegistry:v1'),
      draft = json('missionEditDraft:v1');

    return {
      missions: Array.isArray(reg?.missions) ? reg.missions.length : 0,
      drafts: isObj(draft) && Object.keys(draft).length ? 1 : 0
    };
  }

  /** La sorte d'un fichier lu (déjà en JSON) : 'device' (cette sauvegarde complète), 'legacy' (l'ancien fichier du cadre seul, `format: sog-frame-export/1`) ou 'other'. Sert aux deux boutons de la carte : chacun
   *  refuse, par une cause fermée, le fichier de l'autre. */
  function kindOf(o) {
    if (!isObj(o)) return 'other';
    if (typeof o.schema === 'string' && o.schema.startsWith('sog-device-backup/')) return 'device';
    return o.format === LEGACY ? 'legacy' : 'other';
  }

  /** Lit un fichier choisi par l'utilisateur : la taille AVANT le texte, puis `parse`, puis ce que la reprise ferait. Rend `parse` (ok, local, databases, frame, dropped, legacy) plus
   *  { plan: { add, kept }, counts: { missions, drafts } } ; un refus est { ok: false, reason } d'une liste fermée (size, json, schema, newer, shape, hash). Rien n'est écrit. */
  async function read(file, storage, {
    reg = window.SogBackupRegistry,
    idb = globalThis.indexedDB
  } = {}) {
    if (!file || typeof file.size !== 'number' || typeof file.text !== 'function') return refuse('shape');
    if (file.size > BOUNDS.file) return refuse('size');
    let text;

    try {
      text = await file.text();
    } catch {
      return refuse('json');
    }
    const r = await parse(text, {
      reg,
      size: file.size
    });

    if (!r.ok) return r;
    return {
      ...r,
      plan: plan(r.local, storage),
      counts: workCounts(r.local),
      reports: r.databases?.[INDEX.name]?.reports?.length ||
        0, // les comptes rendus des anciennes pages (V2) que le fichier tient : portés, jamais repris
      index: await indexPlan(r.databases?.[INDEX.name]?.missions,
        idb) // ce que la reprise ferait des missions de la base : lu seulement
    };
  }

  /** La reprise : le cadre d'abord (`load(frame, { mode: 'merge' })`, FrameData.load : s'il refuse, rien n'est écrit ici), puis les clés du navigateur QUI MANQUENT (`plan` est refait à cet instant : le
   *  stockage a pu changer depuis la question). Rien d'ici n'est écrasé. Rend { frame, keys: { added, kept, failed } } ; `failed` : une clé que le stockage a refusée (place), comptée, jamais passée sous silence. */
  async function take(r, {
    storage,
    load,
    idb = globalThis.indexedDB,
    now = new Date()
  } = {}) {
    const out = {
      index: null,
      frame: null,
      keys: {
        added: 0,
        kept: 0,
        failed: 0
      }
    };

    if (r.frame && typeof load === 'function') out.frame = await load(r.frame, {
      mode: 'merge'
    });
    const p = plan(r.local, storage);

    out.keys.kept = p.kept.length;
    for (const [k, v] of Object.entries(p.add)) {
      try {
        storage.setItem(k, v);
        out.keys.added++;
      } catch {
        out.keys.failed++;
      }
    }
    // les missions de la base : ajout seulement, après les clés (une écriture refusée ne défait rien de ce qui précède)
    if (r.databases?.[INDEX.name]?.missions?.length) out.index = await addMissions(r.databases[INDEX.name].missions, {
      idb,
      now
    });
    return out;
  }

  /** Ouvre la base `defaIndex` EXISTANTE, sans numéro de version : le cadre ne la crée jamais ni ne la monte (Sécurisation C1 du lot 2). { db } ou { state } : 'absent' (pas de base, ou sans ses deux magasins) ou 'unknown'. */
  function openIndex(idb = globalThis.indexedDB) {
    return new Promise(resolve => {
      let done = false;
      const end = v => {
        if (!done) {
          done = true;
          resolve(v);
        }
      };

      if (!idb) return end({
        state: 'absent'
      });
      if (typeof idb.databases !== 'function') return end({
        state: 'unknown'
      });
      idb.databases().then(list => {
        if (!list.some(d => d.name === INDEX.name)) return end({
          state: 'absent'
        });
        const q = idb.open(INDEX.name);

        q.onupgradeneeded = () => {
          try {
            q.transaction.abort(); // la base n'existait pas (ou plus) : rien n'est créé
          } catch {
            /* déjà abandonnée */
          }
          end({
            state: 'absent'
          });
        };
        q.onerror = () => end({
          state: 'unknown'
        });
        q.onsuccess = () => {
          const db = q.result;

          if (INDEX.required.every(s => db.objectStoreNames.contains(s))) return end({
            db
          });
          db.close();
          end({
            state: 'absent'
          });
        };
      }, () => end({
        state: 'unknown'
      }));
    });
  }

  /** Les lignes de `missions` et de `meta` de la base, LUES seulement (jamais d'écriture, jamais de création) : { ok, databases } (le travail à mettre dans le fichier) ou { ok: false, state } ('absent', 'unknown', 'bound' :
   *  plus de lignes que la borne). Le nettoyage est celui de `collectDatabases` (build). */
  async function readIndexed(idb = globalThis.indexedDB) {
    const o = await openIndex(idb);

    if (!o.db) return {
      ok: false,
      state: o.state
    };
    try {
      const withReports = o.db.objectStoreNames.contains('reports'),
        tx = o.db.transaction(withReports ? INDEX.stores : INDEX.required, 'readonly'),
        one = (store, method, ...a) => new Promise((ok, no) => {
          const q = tx.objectStore(store)[method](...a);

          q.onsuccess = () => ok(q.result);
          q.onerror = () => no(q.error);
        }),
        n = await one('missions', 'count'),
        nr = withReports ? await one('reports', 'count') : 0;

      // un magasin trop gros est laissé de côté SEUL (et dit : `big`), avec sa ligne `meta` ; jamais un refus de toute la sauvegarde pour lui
      const big = {
          missions: n > BOUNDS.rows,
          reports: nr > BOUNDS.rows
        },
        missions = big.missions ? [] : await one('missions', 'getAll'),
        reports = withReports && !big.reports ? await one('reports', 'getAll') : [],
        meta = [big.missions ? null : await one('meta', 'get', 'missions'), withReports && !big.reports ? await one('meta', 'get',
          'reports') : null]
        .filter(Boolean);

      return {
        ok: true,
        big,
        databases: {
          [INDEX.name]: {
            missions,
            reports,
            meta
          }
        }
      };
    } catch {
      return {
        ok: false,
        state: 'unknown'
      };
    } finally {
      o.db.close();
    }
  }

  /** Ce que la reprise ferait de ces lignes, LU seulement : { state, add, present } (`state` : 'ok', 'absent', 'unknown'). Les lignes à ajouter sont plafonnées (C6). */
  async function indexPlan(rows, idb = globalThis.indexedDB) {
    const list = Array.isArray(rows) ? rows : [],
      o = await openIndex(idb);

    if (!o.db) return {
      state: o.state,
      add: 0,
      present: 0
    };
    try {
      const keys = await new Promise((ok, no) => {
          const q = o.db.transaction('missions', 'readonly').objectStore('missions').getAllKeys();

          q.onsuccess = () => ok(new Set(q.result));
          q.onerror = () => no(q.error);
        }),
        present = list.filter(r => keys.has(r.k)).length;

      return {
        state: 'ok',
        add: Math.min(list.length - present, INDEX.add),
        present
      };
    } catch {
      return {
        state: 'unknown',
        add: 0,
        present: 0
      };
    } finally {
      o.db.close();
    }
  }

  /** La reprise des missions : AJOUT SEULEMENT dans la base existante (Sécurisation, lot 2, C1 à C6). Une transaction (tout ou rien), `add` jamais `put` : une clé déjà là garde SON contenu (comptée `present`), aucun
   *  `delete`, aucun `clear` ; `meta` : `order` = l'existant puis les clés nouvelles à la fin, `updatedAt` = l'heure de la reprise quand une ligne a été ajoutée (JAMAIS la valeur du fichier). Rend { state, added, present, left } :
   *  `state` 'ok', 'absent' (la base n'existe pas : rien n'est créé), 'unknown' ou 'refused' (quota, base fermée : rien n'est écrit). */
  async function addMissions(rows, {
    idb = globalThis.indexedDB,
    now = new Date()
  } = {}) {
    const list = (Array.isArray(rows) ? rows : []).filter(r => isObj(r) && typeof r.k === 'string'),
      none = state => ({
        state,
        added: 0,
        present: 0,
        left: 0
      });

    if (!list.length) return none('ok');
    const o = await openIndex(idb);

    if (!o.db) return none(o.state);
    return new Promise(resolve => {
      let added = 0,
        present = 0,
        left = 0,
        finished = false;
      const fresh = [],
        end = v => {
          if (!finished) {
            finished = true;
            o.db.close();
            resolve(v);
          }
        };

      try {
        const tx = o.db.transaction(INDEX.required, 'readwrite'),
          missions = tx.objectStore('missions'),
          meta = tx.objectStore('meta');

        tx.oncomplete = () => end({
          state: 'ok',
          added,
          present,
          left
        });
        tx.onabort = tx.onerror = () => end(none('refused'));
        const keysQ = missions.getAllKeys();

        keysQ.onsuccess = () => {
          const have = new Set(keysQ.result),
            todo = list.filter(r => !have.has(r.k)).slice(0, INDEX.add);

          present = list.length - list.filter(r => !have.has(r.k)).length;
          left = list.length - present - todo.length;
          let pending = todo.length;
          const after = () => {
            if (--pending > 0 || !fresh.length) return;
            const g = meta.get('missions');

            g.onsuccess = () => {
              const cur = isObj(g.result) ? g.result : {},
                base = Array.isArray(cur.order) && cur.order.every(x => typeof x === 'string') ? cur.order : [...have],
                order = [...new Set([...base, ...fresh])].slice(0, INDEX.order);

              meta.put({
                ...cur,
                key: 'missions',
                updatedAt: now.toISOString(),
                order
              });
            };
          };

          if (!todo.length) return;
          try {
            for (const r of todo) {
              const q = missions.add(r);

              q.onsuccess = () => {
                added++;
                fresh.push(r.k);
                after();
              };
              q.onerror = e => {
                // une clé déjà là (la reprise a pu changer depuis la question) : ignorée, la ligne d'ici reste ; TOUTE autre erreur laisse la transaction s'abandonner
                if ((e?.target?.error ?? q.error)?.name !== 'ConstraintError') return;
                e.preventDefault?.();
                e.stopPropagation?.();
                present++;
                after();
              };
            }
          } catch {
            // un `add` qui lève (transaction plus active, quota) dans ce rappel : hors du try de dessous ; rien n'est écrit
            try {
              tx.abort();
            } catch {
              /* déjà abandonnée */
            }
            end(none('refused'));
          }
        };
      } catch {
        end(none('refused'));
      }
    });
  }

  /** Ce que la base IndexedDB `defaIndex` (le registre des missions des pages V2) tient, lu SANS rien écrire ni créer : 'none' (pas de base, ou aucune mission), 'some' (au moins une) ou 'unknown'
   *  (illisible : le doute n'est jamais « aucune »). */
  function indexedMissions(idb = globalThis.indexedDB) {
    return new Promise(resolve => {
      let done = false;
      const end = v => {
        if (!done) {
          done = true;
          resolve(v);
        }
      };

      if (!idb) return end('none');
      if (typeof idb.databases !== 'function') return end('unknown'); // sans la liste des bases, ouvrir en créerait une vide
      idb.databases().then(list => {
        if (!list.some(d => d.name === 'defaIndex')) return end('none');
        const q = idb.open('defaIndex');

        q.onerror = () => end('unknown');
        q.onsuccess = () => {
          const db = q.result;

          if (!db.objectStoreNames.contains('missions')) {
            db.close();
            return end('none');
          }
          const n = db.transaction('missions').objectStore('missions').count();

          n.onsuccess = () => {
            db.close();
            end(n.result > 0 ? 'some' : 'none');
          };
          n.onerror = () => {
            db.close();
            end('unknown');
          };
        };
      }, () => end('unknown'));
    });
  }

  /** Les missions de cet appareil sont-elles HORS du fichier construit ? Oui quand la copie `missionRegistry:v1` y manque alors qu'elle est dans le stockage (écartée : secret, lieu, borne), ou quand elle y
   *  manque parce que l'index l'a retirée (plus de 2 Mio) et que la base en tient (`indexedMissions`, `probe` pour les cas). Jamais « aucune mission » dans le doute : 'unknown' compte comme « hors ». */
  async function missionsOut(local, storage, probe = indexedMissions, inFile = 0) {
    if (inFile > 0 || Object.hasOwn(local || {}, 'missionRegistry:v1'))
      return false; // `inFile` : les lignes de la base qui sont dans le fichier (lot 2)
    try {
      if (storage?.getItem('missionRegistry:v1') != null) return true;
    } catch {
      return true;
    }
    return (await probe()) !== 'none';
  }

  window.SogBackup = Object.freeze({
    SCHEMA,
    LEGACY,
    BOUNDS,
    secretLike,
    placeLike,
    collect,
    collectDatabases,
    build,
    buildFitting,
    parse,
    plan,
    workCounts,
    frameCounts,
    docStamps,
    sinceCounts,
    kindOf,
    read,
    take,
    indexedMissions,
    missionsOut,
    readIndexed,
    indexPlan,
    addMissions,
    cleanIndex,
    INDEX
  });
})();
