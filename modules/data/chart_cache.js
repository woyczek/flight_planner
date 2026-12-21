// V3 data — la ligne « Cartes gardées par le lanceur » du panneau Procédures (SOG-0903, écran A ; les mots de l'ergonome, 10 déc. 2026) : ce que le lanceur garde des cartes que la Carte ouvre
// (le dossier `<suite>/.launcher/chartcache/`, jamais data/), sous la ligne « Cartes du poste » : l'espace pris, le plafond, le nombre de cartes ; le bouton « Vider… » (une question avec le
// compte, puis `base/chartcache { action: 'purge' }`) et, en dépliant la ligne, le plafond (64 à 4 096 Mio, `base/chartcache { action: 'limit' }`). Lue par `base/space` (lecture seule : `charts`),
// une fois par ouverture et après chaque geste. SANS lanceur, ou avec un lanceur qui ne dit pas `base/space` : aucune ligne, aucun message.
//
// API : cacheLineHtml() (la ligne, ou rien), readCache(force), toggleCache(), askClear() (« Vider… »), setCacheLimit(mio).
import * as M from './model.js';
import {
  plural
} from '../../frame/lib/plural.js';
import {
  TX
} from './texts.js';
import {
  busyNow,
  esc,
  frozen,
  lang,
  S,
  tt
} from './state.js';
import {
  chap
} from './chapters.js'; // le niveau de chaque chapitre : meta.js (LEVELS), rien n'est dessiné au-dessus du niveau de la page
import {
  readJob
} from './countries.js';

/** Les bornes du plafond, en Mio : celles du lanceur (tools/chart_cache.py LIMIT_MIN / LIMIT_MAX). */
export const LIMIT = Object.freeze({
  min: 64,
  max: 4096,
  step: 64
});
const MIB = 1048576;
const K = () => S.chartCache ||= {
  space: null,
  asked: false,
  open: false,
  working: false,
  bad: null
};
const knows = v => Array.isArray(S.known) && S.known.includes(v);
const whole = (v, lo, hi) => Number.isSafeInteger(v) && v >= lo && v <= hi;

/** La réponse de `base/space` réduite à ce que la ligne dit : { bytes, count, mio } ; null si elle n'a pas cette forme (la ligne n'est alors pas dessinée, jamais un nombre inventé). */
export function acceptSpace(result) {
  const c = result && typeof result === 'object' ? result.charts : null;
  if (!c || typeof c !== 'object' || !whole(c.bytes, 0, 2 ** 50) || !whole(c.count, 0, 10 ** 7) || !whole(c.mio, LIMIT.min, LIMIT.max))
    return null;
  return {
    bytes: c.bytes,
    count: c.count,
    mio: c.mio
  };
}

/** Lit l'espace des cartes gardées (une fois par ouverture ; `force` : après un geste), puis redessine la ligne. Ne lève jamais ; une opération en cours (409) : relue au prochain dessin. */
export async function readCache(force = false) {
  const me = S,
    k = K();
  if ((k.asked && !force) || !S.ctx?.launcher || !knows('base/space')) return;
  k.asked = true;
  const final = await readJob('space', {});
  if (S !== me) return;
  if (final?.status === 409) k.asked = false;
  else k.space = final?.state === 'done' ? acceptSpace(final.result) : null;
  renderCache();
}

/** Redessine la ligne en place, seulement si son texte change. */
export function renderCache() {
  const el = S.body?.querySelector('[data-cache-line]'),
    t = document.createElement('template');
  t.innerHTML = cacheLineHtml(false);
  const fresh = t.content.firstElementChild;
  if (!el) return;
  if (!fresh) return el.remove();
  if (fresh.outerHTML !== el.outerHTML) el.replaceWith(fresh);
}

/** Une taille : en Mio entiers dès 1 Mio (le plafond se règle en Mio : « 212 sur 500 Mio »), sinon l'écriture ordinaire des tailles du module. */
/** Un nombre entier à la façon de la langue (« 4 096 » : espace fine en français ; « 4,096 » ; « 4.096 »). */
const num = n => n.toLocaleString(lang());
// un nombre ne se sépare jamais de son nom (l'ergonome, 11 déc. 2026) : espace insécable entre le nombre et l'unité
const size = n => n >= MIB ? `${Math.round(n / MIB)} ${tt(TX.chartCache.unit)}` : M.fmtBytes(n, lang());

/** La phrase de la ligne : « Cartes gardées par le lanceur : 212 sur 500 Mio · 340 cartes » (ou « … : aucune. »). */
function lineText(sp) {
  const l = lang();
  return sp.count === 0 ? tt(TX.chartCache.none, {
    m: size(sp.mio * MIB)
  }) : tt(TX.chartCache.line, {
    u: sp.bytes >= MIB ? String(Math.round(sp.bytes / MIB)) : size(sp
      .bytes), // l'unité n'apparaît qu'une fois : « 212 sur 500 Mio » (en Mio de part et d'autre)
    m: size(sp.mio * MIB),
    n: tt(plural(l, sp.count, [TX.chartCache.card1, TX.chartCache.cards]), {
      n: sp.count
    })
  });
}

/** La ligne : le chevron et le texte sont le bouton qui déplie le plafond ; « Vider… » à droite (rien à vider : pas de bouton). Pas de barre : un cache qui tourne est plein, une barre pleine se lirait « agissez ». */
export const cacheLineHtml = (ask = true) => chap('charts-cache', cacheLineBlock(ask)); // « Vider… » supprime des fichiers : niveau 3
function cacheLineBlock(ask) {
  if (!S.ctx?.launcher || !knows('base/space')) return '';
  const k = K();
  if (ask && !k.asked) queueMicrotask(() => readCache());
  const sp = k.space;
  if (!sp) return '<div data-cache-line hidden></div>'; // la place de la ligne, remplie quand l'espace est lu
  const T = TX.chartCache,
    off = frozen() || busyNow() || k.working ? ' disabled' : '';
  return `<div class="d-charts d-cache" data-cache-line>
    <div class="d-cache-row">
      <button type="button" class="d-cache-sum" data-cache-fold aria-expanded="${k.open}"><i class="d-chev" aria-hidden="true"></i><span data-cache-text>${esc(lineText(sp))}</span></button>${sp.count === 0 ? '' : `
      <button type="button" data-verb="cache-clear"${off}>${esc(tt(T.clear))}</button>`}
    </div>${k.open ? `
    <div class="d-cache-fold" data-cache-fold-body><label>${esc(tt(T.limit))} <input type="number" data-cache-limit min="${LIMIT.min}" max="${LIMIT.max}" step="${LIMIT.step}" value="${esc(k.bad ?? sp.mio)}"${k.bad == null ? '' : ' aria-invalid="true"'}${off}> ${esc(tt(T.unit))}</label>
      <small class="${k.bad == null ? 'f-muted' : 'd-warn'}" data-cache-hint${k.bad == null ? '' : ' data-bad'}>${esc(tt(T.hint, { a: num(LIMIT.min), b: num(LIMIT.max) }))}</small></div>` : ''}
  </div>`;
}

/** Déplie ou replie la ligne (le plafond). */
export function toggleCache() {
  const k = K();
  k.open = !k.open;
  renderCache();
}

/** « Vider… » : UNE question avec le compte et la taille, puis la purge (le dossier du cache du lanceur seulement) ; la ligne est relue. */
export async function askClear() {
  const me = S,
    k = K(),
    sp = k.space;
  if (!sp || sp.count === 0 || frozen() || busyNow() || k.working) return;
  k.working = true;
  renderCache();
  const yes = await S.ctx.ask(tt(sp.count === 1 ? TX.chartCache.ask1 : TX.chartCache.ask, {
    n: sp.count,
    s: size(sp.bytes)
  }), {
    ok: tt(TX.chartCache.ok)
  });
  if (S !== me) return;
  if (yes) await readJob('chartcache', {
    action: 'purge'
  });
  if (S !== me) return;
  k.working = false;
  await readCache(true);
}

/** Le plafond saisi : un entier de 64 à 4 096, sinon REFUSÉ (la valeur saisie reste, la note passe en teinte d'avertissement ; jamais ramenée à la borne sans le dire). Un plafond sous ce qui est
 *  déjà gardé retire des cartes : UNE question, avec ce qui part (« environ … »), jamais en silence ; non : la valeur lue est remise. Sinon le lanceur fixe le plafond, puis la ligne est relue. */
export async function setCacheLimit(input) {
  const me = S,
    k = K(),
    sp = k.space,
    mio = input.value.trim() === '' ? NaN : Number(input.value);
  if (!sp) return;
  if (!whole(mio, LIMIT.min, LIMIT.max)) {
    k.bad = input.value;
    return renderCache();
  }
  const was = k.bad !== null;
  k.bad = null;
  if (mio === sp.mio) return was ? renderCache() : undefined;
  const gone = sp.bytes - mio * MIB;
  k.working = true;
  renderCache();
  if (gone > 0) {
    const yes = await S.ctx.ask(tt(TX.chartCache.lowerAsk, {
      m: size(mio * MIB),
      r: size(gone)
    }), {
      ok: tt(TX.chartCache.lowerOk)
    });
    if (S !== me) return;
    if (!yes) {
      k.working = false;
      return renderCache();
    }
  }
  await readJob('chartcache', {
    action: 'limit',
    mio
  });
  if (S !== me) return;
  k.working = false;
  await readCache(true);
}
