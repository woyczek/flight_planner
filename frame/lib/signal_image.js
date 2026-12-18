// V3 — les photos d'un signalement envoyé depuis un appareil sans lanceur (SOG-0335, étape 2 ; relu par Sécurisation).
// Une photo choisie dans la photothèque est RÉDUITE sur l'appareil (canvas : 1 600 px au plus grand côté, WebP ou JPEG, 400 Ko au plus), donc ré-encodée : l'EXIF
// (la position GPS d'une photo de téléphone) n'est jamais recopié. Elle part en base64 dans UN DOCUMENT JSON à côté du signalement :
//   pilot/<trigramme>/signalements/<id>/<n>.json = { schema: 'sog-signalement-image/1', id, n, b64 }   (n de 1 à 3)
// Rien n'est cru de ce qui est écrit dans le document : le type est reconnu par la SIGNATURE des octets (PNG, JPEG, WebP ; jamais SVG, jamais le champ « type »),
// la longueur et l'alphabet du base64 sont vérifiés AVANT de le décoder, les dimensions lues dans l'en-tête AVANT de créer une image, et une image qui porte encore un
// bloc EXIF est refusée. Les mêmes contrôles servent à l'écriture (l'adaptateur de frame/app.js) et à la lecture (le poste de l'ergonome).
export const LIMITS = {
  bytes: 409600, // 400 Ko après réduction
  b64: 546136, // la longueur du base64 de 409 600 octets (4 × ceil(409 600 / 3))
  side: 1600, // le plus grand côté, en pixels
  max: 3, // images par signalement
  photoSide: 30000, // la borne LARGE d'une photo du pilote, lue sur l'en-tête AVANT tout décodage (une photo de téléphone, même de 200 mégapixels, y tient ; une image forgée qui annonce plus gèle l'onglet)
  photoPixels: 256e6,
  doc: 560000 // taille du texte d'un document-image (le base64 et son enveloppe)
};
export const SCHEMA = 'sog-signalement-image/1';
const B64 = /^[A-Za-z0-9+/]+={0,2}$/,
  ID = /^SIG-[0-9a-f]{10}$/;

const u16be = (b, i) => (b[i] << 8) | b[i + 1],
  u32be = (b, i) => (b[i] * 16777216) + (b[i + 1] << 16) + (b[i + 2] << 8) + b[i + 3],
  u16le = (b, i) => b[i] | (b[i + 1] << 8),
  u24le = (b, i) => b[i] | (b[i + 1] << 8) | (b[i + 2] << 16),
  ascii = (b, i, n) => String.fromCharCode(...b.subarray(i, i + n));

/** Le type par la signature des octets : 'png' | 'jpeg' | 'webp' | null (jamais SVG, GIF, HTML : rien d'autre n'est reconnu). */
export function sniff(b) {
  if (!(b instanceof Uint8Array) || b.length < 24) return null;
  if (b[0] === 0x89 && ascii(b, 1, 3) === 'PNG' && b[4] === 13 && b[5] === 10 && b[6] === 26 && b[7] === 10) return 'png';
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return 'jpeg';
  if (ascii(b, 0, 4) === 'RIFF' && ascii(b, 8, 4) === 'WEBP') return 'webp';
  return null;
}

/** Les dimensions { w, h } lues dans l'en-tête (sans rien décoder), ou null si l'en-tête est faux. */
export function dims(b, type) {
  try {
    if (type === 'png') {
      if (ascii(b, 12, 4) !== 'IHDR') return null;
      return {
        w: u32be(b, 16),
        h: u32be(b, 20)
      };
    }
    if (type === 'jpeg') {
      let i = 2;
      while (i + 9 < b.length) {
        if (b[i] !== 0xff) return null;
        const m = b[i + 1];
        if (m === 0xff) {
          i++;
          continue;
        }
        if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc) return {
          h: u16be(b, i + 5),
          w: u16be(b, i + 7)
        };
        if (m === 0xd8 || (m >= 0xd0 && m <= 0xd7) || m === 0x01) {
          i += 2;
          continue;
        }
        i += 2 + u16be(b, i + 2);
      }
      return null;
    }
    if (type === 'webp') {
      const k = ascii(b, 12, 4);
      if (k === 'VP8 ') return {
        w: u16le(b, 26) & 0x3fff,
        h: u16le(b, 28) & 0x3fff
      };
      if (k === 'VP8L') {
        if (b[20] !== 0x2f) return null;
        return {
          w: 1 + (b[21] | ((b[22] & 0x3f) << 8)),
          h: 1 + ((b[22] >> 6) | (b[23] << 2) | ((b[24] & 0x0f) << 10))
        };
      }
      if (k === 'VP8X') return {
        w: 1 + u24le(b, 24),
        h: 1 + u24le(b, 27)
      };
    }
  } catch {
    /* un en-tête tronqué : pas de dimensions */
  }
  return null;
}

/** Vrai si l'image porte un bloc de métadonnées EXIF (JPEG : segment APP1 « Exif », WebP : bloc EXIF, PNG : bloc eXIf) : une image réduite par canvas n'en a jamais. */
export function hasExif(b, type) {
  try {
    if (type === 'jpeg') {
      let i = 2;
      while (i + 4 < b.length && b[i] === 0xff) {
        const m = b[i + 1];
        if (m === 0xda || m === 0xd9) break; // le début des données de l'image
        if (m === 0xff) {
          i++;
          continue;
        }
        if (m === 0xe1 && ascii(b, i + 4, 4) === 'Exif') return true;
        i += 2 + u16be(b, i + 2);
      }
      return false;
    }
    if (type === 'webp') {
      let i = 12;
      while (i + 8 <= b.length) {
        if (ascii(b, i, 4) === 'EXIF') return true;
        i += 8 + u32le(b, i + 4) + (u32le(b, i + 4) & 1);
      }
      return false;
    }
    if (type === 'png') {
      let i = 8;
      while (i + 8 <= b.length) {
        const n = u32be(b, i);
        if (ascii(b, i + 4, 4) === 'eXIf') return true;
        i += 12 + n;
      }
      return false;
    }
  } catch {
    return true; // un fichier qu'on ne sait pas parcourir n'est pas cru
  }
  return false;
}
const u32le = (b, i) => (b[i] | (b[i + 1] << 8) | (b[i + 2] << 16)) + b[i + 3] * 16777216;

export const toB64 = bytes => {
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
};

/** Contrôle d'un document-image (à l'écriture ET à la lecture) : { ok: true, bytes, type, w, h } ou { ok: false, why }. `want` : { id, n } attendus (le chemin du document). */
export function checkDoc(doc, want = {}) {
  const bad = why => ({
    ok: false,
    why
  });
  if (!doc || typeof doc !== 'object' || Array.isArray(doc)) return bad('shape');
  const keys = Object.keys(doc);
  if (keys.length !== 4 || !['schema', 'id', 'n', 'b64'].every(k => keys.includes(k))) return bad('shape');
  if (doc.schema !== SCHEMA || typeof doc.id !== 'string' || !ID.test(doc.id) || !Number.isInteger(doc.n) || doc.n < 1 || doc.n > LIMITS
    .max) return bad('shape');
  if (want.id && doc.id !== want.id) return bad('id');
  if (want.n && doc.n !== want.n) return bad('id');
  const s = doc.b64;
  // la longueur et l'alphabet AVANT de décoder
  if (typeof s !== 'string' || s.length < 32 || s.length > LIMITS.b64 || s.length % 4 !== 0 || !B64.test(s)) return bad('b64');
  let bytes;
  try {
    const bin = atob(s);
    bytes = Uint8Array.from(bin, ch => ch.charCodeAt(0));
  } catch {
    return bad('b64');
  }
  if (bytes.length > LIMITS.bytes) return bad('size');
  const type = sniff(bytes);
  if (!type) return bad('type');
  const d = dims(bytes, type);
  if (!d || d.w < 1 || d.h < 1 || d.w > LIMITS.side || d.h > LIMITS.side) return bad('dims');
  if (hasExif(bytes, type)) return bad('exif');
  return {
    ok: true,
    bytes,
    type,
    w: d.w,
    h: d.h
  };
}

// SOG-0871 : le fichier d'événements d'un signalement (annuler, rétablir, commenter), à côté du signalement :
//   pilot/<trigramme>/signalements/<id>.evt.json = { schema: 'sog-signalement-evt/1', id, events: [{ k, at, cid?, text? }] }
// Les MÊMES bornes que la lecture de l'écran (frame/help/signaler.js, `evtParse`) et de la collecte (Sécurisation, 9 déc. 2026) : clés exactes, jamais plus de 64 événements, 256 Kio,
// `k` d'une liste fermée, `at` une date ISO UTC RÉELLE, `cid` unique, `text` seulement sur un commentaire, 5 000 points de code au plus, sans caractère de commande.
export const EVT_SCHEMA = 'sog-signalement-evt/1';
export const EVT_LIMITS = {
  events: 64,
  bytes: 256 *
    1024, // en OCTETS, ceux du fichier tel que la couche de données l'écrit (JSON à un blanc d'indentation + un retour à la ligne)
  text: 5000
};
export const EVT_TRI = 'RBR'; // le seul dossier que la collecte lit (Sécurisation, 9 déc. 2026) : un autre trigramme n'écrit pas ce fichier
const utf8 = s => new TextEncoder().encode(s).length;
const EVT_AT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/,
  EVT_CID = /^[A-Za-z0-9_-]{1,24}$/,
  EVT_CTRL = /[\u0000-\u0008\u000b-\u001f\u007f]/,
  exact = (o, keys) => !!o && typeof o === 'object' && !Array.isArray(o) && Object.keys(o).length === keys.length && keys.every(k => Object
    .prototype.hasOwnProperty.call(o, k));

/** Le document d'événements d'un signalement est-il aux règles ? { ok: true } ou { ok: false, why }. À l'écriture, un `cid` en double est refusé (à la lecture, le premier gagne). */
export function checkEvents(doc, id) {
  const bad = why => ({
    ok: false,
    why
  });
  let size = 0;
  try {
    size = utf8(`${JSON.stringify(doc, null, 1)}\n`);
  } catch {
    return bad('json');
  }
  if (size > EVT_LIMITS.bytes) return bad('size');
  if (!exact(doc, ['schema', 'id', 'events']) || doc.schema !== EVT_SCHEMA || doc.id !== id || !ID.test(id)) return bad('shape');
  if (!Array.isArray(doc.events) || doc.events.length > EVT_LIMITS.events) return bad('events');
  const seen = new Set();
  for (const e of doc.events) {
    if (!e || typeof e !== 'object' || Array.isArray(e) || !['cancel', 'restore', 'comment'].includes(e.k)) return bad('kind');
    if (typeof e.at !== 'string' || !EVT_AT.test(e.at) || Number.isNaN(Date.parse(e.at)) || new Date(e.at).toISOString().slice(0, 19) +
      'Z' !== e.at) return bad('at');
    if (e.k !== 'comment') {
      if (!exact(e, ['k', 'at'])) return bad('keys');
      continue;
    }
    if (!exact(e, ['k', 'at', 'cid', 'text'])) return bad('keys');
    if (typeof e.cid !== 'string' || !EVT_CID.test(e.cid) || seen.has(e.cid)) return bad('cid');
    seen.add(e.cid);
    if (typeof e.text !== 'string' || !e.text.trim() || [...e.text].length > EVT_LIMITS.text || EVT_CTRL.test(e.text)) return bad('text');
  }
  return {
    ok: true
  };
}

/** Les bornes d'une ÉCRITURE de l'adaptateur : le chemin dit ce que le document doit être (un signalement, ses événements ou une image de ce signalement), le contenu est contrôlé. */
export function checkWrite(path, value, tri) {
  const base = `pilot/${tri}/signalements/`;
  if (!/^[A-Za-z0-9]{2,8}$/.test(tri || '') || typeof path !== 'string' || !path.startsWith(base)) return {
    ok: false,
    why: 'path'
  };
  const rest = path.slice(base.length);
  let m = /^(SIG-[0-9a-f]{10})\.evt\.json$/.exec(rest);
  if (m) {
    if (tri !== EVT_TRI) return {
      ok: false,
      why: 'tri'
    };
    let doc = value;
    if (typeof value === 'string') {
      if (utf8(value) > EVT_LIMITS.bytes) return {
        ok: false,
        why: 'size'
      };
      try {
        doc = JSON.parse(value);
      } catch {
        return {
          ok: false,
          why: 'json'
        };
      }
    }
    return checkEvents(doc, m[1]);
  }
  m = /^(SIG-[0-9a-f]{10})\.json$/.exec(rest);
  if (m) {
    const text = typeof value === 'string' ? value : JSON.stringify(value);
    return text && text.length <= 8192 ? {
      ok: true
    } : {
      ok: false,
      why: 'size'
    };
  }
  m = /^(SIG-[0-9a-f]{10})\/([1-3])\.json$/.exec(rest);
  if (!m) return {
    ok: false,
    why: 'path'
  };
  const doc = typeof value === 'string' ? (() => {
    try {
      return JSON.parse(value);
    } catch {
      return null;
    }
  })() : value;
  return checkDoc(doc, {
    id: m[1],
    n: Number(m[2])
  });
}

/** Retire d'un JPEG les segments de métadonnées (APP1 : EXIF et XMP, APP13 : IPTC) et rend les octets ; tout le reste (JFIF, profil de couleur, les données de l'image) est recopié tel quel.
 *  L'encodeur d'un navigateur peut écrire lui-même un bloc EXIF (celui de Safari d'iOS : les dimensions, la couleur) sans rien de la photo d'origine : il est ôté ici, pour que la garde (hasExif)
 *  ne refuse pas ce que le canvas vient d'écrire. Rend null si ce n'est pas un JPEG qu'on sait parcourir. */
export function stripJpegMeta(b) {
  if (!(b instanceof Uint8Array) || b[0] !== 0xff || b[1] !== 0xd8) return null;
  const out = [b.subarray(0, 2)];
  let i = 2;
  while (i + 4 <= b.length) {
    if (b[i] !== 0xff) return null;
    const m = b[i + 1];
    if (m === 0xff) {
      i++;
      continue;
    }
    if (m === 0xda || m === 0xd9) { // le début des données de l'image : le reste est recopié tel quel
      out.push(b.subarray(i));
      i = b.length;
      break;
    }
    const n = u16be(b, i + 2);
    if (n < 2 || i + 2 + n > b.length) return null;
    if (m !== 0xe1 && m !== 0xed) out.push(b.subarray(i, i + 2 + n));
    i += 2 + n;
  }
  const len = out.reduce((a, x) => a + x.length, 0),
    r = new Uint8Array(len);
  let o = 0;
  for (const x of out) {
    r.set(x, o);
    o += x.length;
  }
  return r;
}

/** Le pixmap d'une photo choisie : createImageBitmap (avec l'orientation de la photo, puis sans l'option que de vieux Safari refusent), sinon une image décodée (<img> sur un blob : partout).
 *  Rend { bmp, w, h } ou { why: 'unreadable', detail } (le nom de l'erreur du navigateur, pour dire pourquoi). */
async function decode(file, env) {
  let detail = '';
  for (const opts of [{
      imageOrientation: 'from-image'
    }, undefined]) {
    try {
      const bmp = opts ? await env.createImageBitmap(file, opts) : await env.createImageBitmap(file);
      if (bmp?.width > 0 && bmp?.height > 0) return {
        bmp,
        w: bmp.width,
        h: bmp.height
      };
    } catch (e) {
      detail = String(e?.name || e?.message || 'error').slice(0, 40);
    }
  }
  try { // un navigateur sans createImageBitmap utilisable : l'image est décodée par une balise
    const url = env.URL.createObjectURL(file),
      img = new env.Image();
    try {
      img.src = url;
      await (img.decode ? img.decode() : new Promise((ok, no) => {
        img.onload = ok;
        img.onerror = no;
      }));
    } finally {
      env.URL.revokeObjectURL(url);
    }
    if (img.naturalWidth > 0 && img.naturalHeight > 0) return {
      bmp: img,
      w: img.naturalWidth,
      h: img.naturalHeight
    };
  } catch (e) {
    detail = detail || String(e?.name || 'error').slice(0, 40);
  }
  return {
    why: 'unreadable',
    detail
  };
}

/** Les dimensions ANNONCÉES par l'en-tête d'un fichier (les 512 premiers Ko : sniff, dims), sans rien décoder ; null si l'en-tête n'est pas celui d'un png, d'un jpeg ou d'un webp (un HEIC d'un téléphone, par exemple : le navigateur décide). */
export async function announced(file) {
  try {
    const head = new Uint8Array(await file.slice(0, 524288).arrayBuffer()),
      kind = sniff(head);
    return kind ? dims(head, kind) : null;
  } catch {
    return null;
  }
}

/** Réduit UNE photo (un File choisi) : { bytes, type: 'jpeg', w, h } ou { why: 'unreadable', detail } ou { why: 'too-big', bytes: le plus petit poids atteint } ou { why: 'too-large', w, h } (l'en-tête annonce plus que `photoSide` ou `photoPixels` : rien n'est décodé). Ré-encodée par un canvas en JPEG (accepté
 *  partout : Safari d'iOS n'écrit pas le WebP, il rend alors du PNG), donc l'EXIF de la photo n'est pas recopié ; le plus grand côté à 1 600 px au plus, 400 Ko au plus : la qualité baisse par paliers, puis la
 *  taille ; on ne refuse qu'en tout dernier, en disant le poids atteint. Les métadonnées que l'encodeur écrit lui-même sont ôtées (stripJpegMeta). L'orientation de la photo est appliquée.
 *  limits : { bytes, sides, qualities, maxSide, maxPixels } pour un essai ou pour une autre borne (les captures collées du poste, SOG-0693 : jusqu'à 2 560 px, 1,5 Mio). */
export async function reduce(file, env = globalThis, limits = {}) {
  const max = limits.bytes || LIMITS.bytes,
    a = await announced(file);
  if (a && a.w > 0 && a.h > 0 && (a.w > (limits.maxSide || LIMITS.photoSide) || a.h > (limits.maxSide || LIMITS.photoSide) || a.w * a.h >
      (limits.maxPixels || LIMITS.photoPixels))) return {
    why: 'too-large',
    w: a.w,
    h: a.h
  };
  const d = await decode(file, env);
  if (d.why) return d;
  const encode = (canvas, q) => new Promise(res => {
    try {
      canvas.toBlob(res, 'image/jpeg', q);
    } catch {
      res(null);
    }
  });
  let least = Infinity;
  for (const side of limits.sides || [1600, 1280, 1024, 800, 640]) {
    const k = Math.min(1, side / Math.max(d.w, d.h)),
      w = Math.max(1, Math.round(d.w * k)),
      h = Math.max(1, Math.round(d.h * k)),
      canvas = env.document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    const g = canvas.getContext('2d');
    g.fillStyle = '#fff'; // une transparence ne devient pas du noir
    g.fillRect(0, 0, w, h);
    g.drawImage(d.bmp, 0, 0, w, h);
    for (const q of limits.qualities || [0.82, 0.68, 0.52, 0.4, 0.3]) {
      const blob = await encode(canvas, q);
      if (!blob || blob.type !== 'image/jpeg')
        continue; // un navigateur qui ne sait pas écrire le JPEG rendrait du PNG : jamais accepté ici
      const bytes = stripJpegMeta(new Uint8Array(await blob.arrayBuffer()));
      if (!bytes || sniff(bytes) !== 'jpeg' || hasExif(bytes, 'jpeg')) continue;
      least = Math.min(least, bytes.length);
      if (bytes.length <= max) {
        d.bmp.close?.();
        return {
          bytes,
          type: 'jpeg',
          w,
          h
        };
      }
    }
  }
  d.bmp.close?.();
  return Number.isFinite(least) ? {
    why: 'too-big',
    bytes: least
  } : {
    why: 'unreadable',
    detail: 'encode'
  };
}

/** SOG-0968 : le PNG d'une photo DÉJÀ réduite (JPEG de `reduce`) : le presse-papiers n'écrit que du PNG. Rien n'est lu d'un fichier déposé : ce sont nos octets, ré-encodés. Rend un Blob 'image/png', ou null (un navigateur qui ne sait pas l'écrire rendrait autre chose : jamais accepté). */
export async function toPng(bytes, type = 'jpeg', env = globalThis) {
  const d = await decode(new env.Blob([bytes], {
    type: `image/${type}`
  }), env);
  if (d.why) return null;
  try {
    const canvas = env.document.createElement('canvas');
    canvas.width = d.w;
    canvas.height = d.h;
    canvas.getContext('2d').drawImage(d.bmp, 0, 0);
    return await new Promise(res => canvas.toBlob(b => res(b && b.type === 'image/png' ? b : null), 'image/png'));
  } catch {
    return null;
  } finally {
    d.bmp.close?.();
  }
}
