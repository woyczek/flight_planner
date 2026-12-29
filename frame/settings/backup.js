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

  /** Les bases (name → { store → [lignes] }) : seules celles que le registre classe `work` ou `preference` sont reprises, avec un schéma fermé (objets simples, bornes par magasin et par ligne). */
  function collectDatabases(reg, databases) {
    const out = {},
      dropped = {
        class: 0,
        bound: 0,
        secret: 0
      };

    for (const [name, stores] of Object.entries(isObj(databases) ? databases : {})) {
      if (!reg.DATABASES || !Object.hasOwn(reg.DATABASES, name) || !['work', 'preference'].includes(reg.DATABASES[name]) || !isObj(
          stores)) {
        dropped.class++;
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
      dropped: {
        ...dropped,
        databases: d.dropped
      }
    };
  }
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
    reg = window.SogBackupRegistry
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
      counts: workCounts(r.local)
    };
  }

  /** La reprise : le cadre d'abord (`load(frame, { mode: 'merge' })`, FrameData.load : s'il refuse, rien n'est écrit ici), puis les clés du navigateur QUI MANQUENT (`plan` est refait à cet instant : le
   *  stockage a pu changer depuis la question). Rien d'ici n'est écrasé. Rend { frame, keys: { added, kept, failed } } ; `failed` : une clé que le stockage a refusée (place), comptée, jamais passée sous silence. */
  async function take(r, {
    storage,
    load
  } = {}) {
    const out = {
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
    return out;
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
  async function missionsOut(local, storage, probe = indexedMissions) {
    if (Object.hasOwn(local || {}, 'missionRegistry:v1')) return false;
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
    parse,
    plan,
    workCounts,
    kindOf,
    read,
    take,
    indexedMissions,
    missionsOut
  });
})();
