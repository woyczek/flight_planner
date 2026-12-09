// aerodb — les corrections manuelles de la base des types d'aéronefs (SOG-0882) : lecture et écriture de references/aircraft_overrides.json du dépôt des données,
// { __aliases: { NOM: CODE }, __records: { CODE: { champs corrigés } }, __by: { 'a:NOM' | 'r:CODE': { by, at } } }. Le fichier est lu par TOUS les pilotes et par le lanceur
// (AircraftDB/update_aircraft_db.py --overrides : __aliases et __records seulement, appliqués par-dessus la base à sa prochaine mise à jour ; __by lui est inconnu et inoffensif) :
// ses valeurs sont donc bornées à la lecture (clean) ET à l'écriture (check). aerodb.js charge ce script à la première demande de overrides(). Aucun texte d'interface, aucun DOM.
(function() {
  'use strict';
  if (window.AeroDBOverrides) return;
  const PATH = 'references/aircraft_overrides.json';
  const LIMITS = Object.freeze({
    ALIASES: 200,
    RECORDS: 200,
    NAME_MIN: 2,
    NAME: 24, // un nom d'usage : lettres et chiffres, comme le normalise update_aircraft_db.py (normalize_key)
    CODE_MIN: 2,
    CODE_MAX: 8,
    MODEL: 80,
    EXTRA_KEYS: 12,
    EXTRA_TEXT: 120,
    BYTES: 262144
  });
  /** Les quatre champs qu'un écran peut corriger, avec leur règle (liste fermée) : `model` (texte), `description` (la classe OACI, 3 signes), `wtc` (turbulence), `wing_position`. */
  const FIELDS = Object.freeze({
    model: 'text',
    description: /^[A-Z0-9]{3}$/,
    wtc: ['L', 'M', 'H', 'J'],
    wing_position: ['low', 'mid', 'high', 'rotor', 'none']
  });
  const ownKey = (o, k) => o !== null && typeof o === 'object' && !Array.isArray(o) && Object.prototype.hasOwnProperty.call(o, k) ? o[k] :
    undefined;
  const isObj = v => v !== null && typeof v === 'object' && !Array.isArray(v);
  /** Le même nettoyage que normalize_key de update_aircraft_db.py : majuscules, lettres et chiffres seulement. */
  const norm = v => String(v ?? '').toUpperCase().replace(/[^A-Z0-9]/g, '');
  const text = (v, n) => typeof v === 'string' ?
    v.replace(/[\u061c\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u206f\ufff9-\ufffb\ufeff]/g, '').replace(
      /[\u0000-\u001f\u007f-\u009f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n) : '';
  const validName = n => n.length >= LIMITS.NAME_MIN && n.length <= LIMITS.NAME;
  const validCode = c => c.length >= LIMITS.CODE_MIN && c.length <= LIMITS.CODE_MAX;
  const day = ms => new Date(ms).toISOString().slice(0, 10);
  const whoOf = v => /^[A-Z0-9]{1,6}$/.test(String(v ?? '').toUpperCase()) ? String(v).toUpperCase() : '';
  /** Une valeur d'un des quatre champs : { ok: true, value } (value '' : champ vide, la valeur de la base) ou { ok: false, reason: 'text' | 'format' | 'choice' }. */
  function fieldValue(field, v) {
    const rule = FIELDS[field];
    if (v === null || v === undefined || v === '') return {
      ok: true,
      value: ''
    };
    if (typeof v !== 'string') return {
      ok: false,
      reason: 'text'
    };
    if (rule === 'text') {
      const t = text(v, LIMITS.MODEL + 1);
      return t.length && t.length <= LIMITS.MODEL && t === v.trim().replace(/\s+/g, ' ') ? {
        ok: true,
        value: t
      } : {
        ok: false,
        reason: 'text'
      };
    }
    if (Array.isArray(rule)) {
      const u = field === 'wtc' ? v.trim().toUpperCase() : v.trim().toLowerCase();
      return rule.includes(u) ? {
        ok: true,
        value: u
      } : {
        ok: false,
        reason: 'choice'
      };
    }
    const u = v.trim().toUpperCase();
    return rule.test(u) ? {
      ok: true,
      value: u
    } : {
      ok: false,
      reason: 'format'
    };
  }
  /** Les autres champs d'un enregistrement (ceux qu'un ancien écran ou la main ont posés) : gardés tels quels à la réécriture, jamais montrés ; bornés (clé connue
   *  en minuscules, 12 au plus, texte 120 signes, nombre fini, booléen, liste de 8 textes au plus) ; ce qui sort des bornes est écarté et compté. */
  function extras(patch) {
    const out = {};
    let rejected = 0;
    for (const k of Object.keys(patch).slice(0, 64)) {
      if (k in FIELDS) continue;
      const v = patch[k];
      const ok = /^[a-z][a-z0-9_]{0,23}$/.test(k) && Object.keys(out).length < LIMITS.EXTRA_KEYS && (typeof v === 'string' ? v === text(v,
          LIMITS.EXTRA_TEXT) :
        typeof v === 'number' ? Number.isFinite(v) : typeof v === 'boolean' || (Array.isArray(v) && v.length <= 8 && v.every(x =>
          typeof x === 'string' && x ===
          text(x, 60))));
      if (ok) out[k] = v;
      else rejected++;
    }
    return {
      out,
      rejected
    };
  }
  /** Le fichier, nettoyé (une entrée non fiable) : { aliases: [{ name, code, by, at }], records: [{ code, fields, extra, by, at }], rejected }. Au plus 200 de chacun, noms et codes
   *  normalisés, champs connus validés (un champ hors règle est écarté, compté), jamais une clé que le fichier ajoute au premier niveau. */
  function clean(doc) {
    const al = ownKey(doc, '__aliases'),
      rc = ownKey(doc, '__records'),
      by = ownKey(doc, '__by');
    const stamp = key => {
      const s = ownKey(by, key);
      const d = ownKey(s, 'at');
      return {
        by: whoOf(ownKey(s, 'by')),
        at: typeof d === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(d) ? d : ''
      };
    };
    const aliases = [],
      records = [];
    let rejected = 0;
    for (const [k, v] of isObj(al) ? Object.entries(al).slice(0, LIMITS.ALIASES + 50) : []) {
      const name = norm(k),
        code = norm(v);
      if (aliases.length < LIMITS.ALIASES && typeof v === 'string' && validName(name) && validCode(code) && name !== code && !aliases
        .some(a => a.name === name)) aliases.push({
        name,
        code,
        ...stamp('a:' + name)
      });
      else rejected++;
    }
    for (const [k, v] of isObj(rc) ? Object.entries(rc).slice(0, LIMITS.RECORDS + 50) : []) {
      const code = norm(k);
      if (!(records.length < LIMITS.RECORDS && validCode(code) && isObj(v) && !records.some(r => r.code === code))) {
        rejected++;
        continue;
      }
      const fields = {};
      for (const f of Object.keys(FIELDS)) {
        const r = fieldValue(f, ownKey(v, f));
        if (r.ok && r.value) fields[f] = r.value;
        else if (!r.ok) rejected++;
      }
      const x = extras(v);
      rejected += x.rejected;
      if (!Object.keys(fields).length && !Object.keys(x.out).length) { // une correction sans aucun champ ne corrige rien
        rejected++;
        continue;
      }
      records.push({
        code,
        fields,
        extra: x.out,
        ...stamp('r:' + code)
      });
    }
    aliases.sort((a, b) => a.name.localeCompare(b.name));
    records.sort((a, b) => a.code.localeCompare(b.code));
    return {
      aliases,
      records,
      rejected
    };
  }
  /** Le fichier à écrire d'après une vue nettoyée : clés triées (des différences stables), jamais plus que les bornes. */
  function build(view) {
    const doc = {
      __aliases: {},
      __records: {},
      __by: {}
    };
    for (const a of view.aliases.slice(0, LIMITS.ALIASES)) {
      doc.__aliases[a.name] = a.code;
      if (a.by || a.at) doc.__by['a:' + a.name] = {
        by: a.by,
        at: a.at
      };
    }
    for (const r of view.records.slice(0, LIMITS.RECORDS)) {
      doc.__records[r.code] = {
        ...r.extra,
        ...r.fields
      };
      if (r.by || r.at) doc.__by['r:' + r.code] = {
        by: r.by,
        at: r.at
      };
    }
    return doc;
  }
  /** Ce que les écrans disent avant d'écrire : `{ alias: { name, code } }` ou `{ record: { code, fields } }` → { ok: true, clean } ou { ok: false, field, reason } ;
   *  raisons : 'name' (moins de 2 ou plus de 24 signes), 'code' (2 à 8 lettres et chiffres), 'same' (le nom est le code), 'text', 'format', 'choice' (voir les champs), 'empty'
   *  (aucun champ rempli : retirer la correction). */
  function check(input) {
    if (isObj(input?.alias)) {
      const name = norm(input.alias.name),
        code = norm(input.alias.code);
      if (!validName(name)) return {
        ok: false,
        field: 'name',
        reason: 'name'
      };
      if (!validCode(code)) return {
        ok: false,
        field: 'code',
        reason: 'code'
      };
      return name === code ? {
        ok: false,
        field: 'code',
        reason: 'same'
      } : {
        ok: true,
        clean: {
          name,
          code
        }
      };
    }
    if (isObj(input?.record)) {
      const code = norm(input.record.code);
      if (!validCode(code)) return {
        ok: false,
        field: 'code',
        reason: 'code'
      };
      const fields = {};
      for (const f of Object.keys(FIELDS)) {
        const r = fieldValue(f, ownKey(input.record.fields, f));
        if (!r.ok) return {
          ok: false,
          field: f,
          reason: r.reason
        };
        if (r.value) fields[f] = r.value;
      }
      return Object.keys(fields).length ? {
        ok: true,
        clean: {
          code,
          fields
        }
      } : {
        ok: false,
        field: null,
        reason: 'empty'
      };
    }
    return {
      ok: false,
      field: null,
      reason: 'empty'
    };
  }
  /** La règle de fusion à trois voies de FrameData (aerodb.declaration) : ENTRÉE par entrée de __aliases, de __records et de __by ; supprimée d'un côté et inchangée de l'autre :
   *  supprimée ; changée des deux côtés : la locale gagne, la distante est gardée dans `lost`. Deux pilotes qui ajoutent chacun un nom gardent donc les deux. */
  function merge(base, local, remote) {
    const out = {},
      lost = {};
    for (const part of ['__aliases', '__records', '__by']) {
      const b = isObj(ownKey(base, part)) ? base[part] : {},
        l = isObj(ownKey(local, part)) ? local[part] : {},
        r = isObj(ownKey(remote, part)) ? remote[part] : {};
      const same = (x, y) => JSON.stringify(x) === JSON.stringify(y);
      const o = {};
      for (const k of [...new Set([...Object.keys(l), ...Object.keys(r)])].sort()) {
        const x = b[k],
          y = l[k],
          z = r[k];
        if (y === undefined || z === undefined) {
          const other = y === undefined ? z : y;
          if (x !== undefined && same(other, x)) continue;
          o[k] = other;
        } else if (same(y, z) || same(z, x)) o[k] = y;
        else if (same(y, x)) o[k] = z;
        else {
          o[k] = y;
          (lost[part] ||= {})[k] = z;
        }
      }
      out[part] = o;
    }
    return {
      value: out,
      lost: Object.keys(lost).length ? lost : null
    };
  }
  /** `ctx` : { read (path, true → { value, text, rev } | null), put (path, valeur), aircraft () → l'API de la base des types ({ canonical, record }) | null, now () }. */
  function create(ctx) {
    const clock = () => (typeof ctx.now === 'function' ? ctx.now() : Date.now());
    async function load() {
      const r = await ctx.read(PATH, true);
      if (!r) return {
        ok: true,
        exists: false,
        rev: '',
        aliases: [],
        records: [],
        rejected: 0
      };
      const raw = r.text ?? (typeof r.value === 'string' ? r.value : null);
      if (raw !== null && raw.length > LIMITS.BYTES) return {
        ok: false,
        reason: 'too-large'
      };
      let doc = r.value;
      if (typeof doc === 'string') {
        try {
          doc = JSON.parse(doc);
        } catch {
          return {
            ok: false,
            reason: 'invalid'
          };
        }
      }
      if (!isObj(doc)) return {
        ok: false,
        reason: 'invalid'
      };
      return {
        ok: true,
        exists: true,
        rev: r.rev || '',
        ...clean(doc)
      };
    }
    /** L'état de chaque entrée au regard de la base : 'applied' (la base la porte) ou 'pending' (en attente de la mise à jour de la base) ; 'pending' sans base lue. */
    async function withStates(view) {
      const a = await Promise.resolve(ctx.aircraft?.()).catch(() => null);
      const base = (code, f) => a?.record?.(code)?.[f];
      return {
        ...view,
        aliases: view.aliases.map(x => ({
          ...x,
          state: a?.canonical?.(x.name) === x.code ? 'applied' : 'pending'
        })),
        records: view.records.map(x => ({
          ...x,
          state: a && Object.entries(x.fields).every(([f, v]) => base(x.code, f) === v) ? 'applied' : 'pending'
        })),
        pending: 0
      };
    }
    async function read(o) {
      const v = await load();
      if (!v.ok) return v;
      const s = await withStates(v);
      s.pending = [...s.aliases, ...s.records].filter(x => x.state === 'pending').length;
      return s;
    }
    /** Écrit après avoir relu : `expect` (la `rev` de la vue que l'écran montre) change : refus 'changed' avec la vue fraîche, rien n'est écrit. */
    async function write(expect, edit) {
      if (typeof ctx.put !== 'function') return {
        ok: false,
        reason: 'read-only'
      };
      const v = await load();
      if (!v.ok) return v;
      if (typeof expect === 'string' && expect !== v.rev) return {
        ok: false,
        reason: 'changed',
        view: await read()
      };
      const res = edit(v);
      if (!res.ok) return res;
      if (v.aliases.length > LIMITS.ALIASES || v.records.length > LIMITS.RECORDS) return {
        ok: false,
        reason: 'too-many'
      };
      await ctx.put(PATH, build(v));
      return {
        ok: true,
        view: await read()
      };
    }
    const stamp = by => ({
      by: whoOf(by),
      at: day(clock())
    });
    return {
      read,
      /** `{ name, code, by?, expect? }` → { ok: true, view } ou { ok: false, reason, field? } (raisons de check, 'too-many', 'changed' (+ view), 'read-only'). */
      setAlias: ({
        name,
        code,
        by,
        expect
      } = {}) => {
        const c = check({
          alias: {
            name,
            code
          }
        });
        return c.ok ? write(expect, v => {
          v.aliases = v.aliases.filter(a => a.name !== c.clean.name);
          if (v.aliases.length >= LIMITS.ALIASES) return {
            ok: false,
            reason: 'too-many'
          };
          v.aliases.push({
            ...c.clean,
            ...stamp(by)
          });
          return {
            ok: true
          };
        }) : c;
      },
      removeAlias: (name, {
        expect
      } = {}) => write(expect, v => {
        v.aliases = v.aliases.filter(a => a.name !== norm(name));
        return {
          ok: true
        };
      }),
      /** `{ code, fields, by?, expect? }` : `fields` ne porte que les champs à corriger ; un champ vide est retiré (la valeur de la base revient) ; aucun champ rempli : 'empty'. */
      setRecord: ({
        code,
        fields,
        by,
        expect
      } = {}) => {
        const c = check({
          record: {
            code,
            fields
          }
        });
        return c.ok ? write(expect, v => {
          const old = v.records.find(r => r.code === c.clean.code);
          v.records = v.records.filter(r => r !== old);
          if (v.records.length >= LIMITS.RECORDS) return {
            ok: false,
            reason: 'too-many'
          };
          v.records.push({
            code: c.clean.code,
            fields: c.clean.fields,
            extra: old?.extra || {},
            ...stamp(by)
          });
          return {
            ok: true
          };
        }) : c;
      },
      removeRecord: (code, {
        expect
      } = {}) => write(expect, v => {
        v.records = v.records.filter(r => r.code !== norm(code));
        return {
          ok: true
        };
      }),
      check,
      /** Le type de la base sous ce code (pour dire « Dans la base : … » pendant la frappe) : { code, model } ou null. */
      async lookup(code) {
        const a = await Promise.resolve(ctx.aircraft?.()).catch(() => null);
        const c = norm(code),
          rec = a?.record?.(a.canonical?.(c) || c);
        return rec ? {
          code: a.canonical?.(c) || c,
          model: text(String(rec.model ?? ''), LIMITS.MODEL)
        } : null;
      }
    };
  }
  window.AeroDBOverrides = {
    create,
    clean,
    build,
    check,
    merge,
    norm,
    PATH,
    LIMITS,
    FIELDS: Object.freeze(Object.keys(FIELDS))
  };
})();
