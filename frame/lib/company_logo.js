// V3 frame/lib — le logo de la compagnie : sa lecture, sa garde et la conversion d'un svg en png (SOG-0123), sortis de frame/app.js (plafond de lignes, tests/v3/cases/repo.py I65).
// Le cadre le charge au démarrage (import dynamique) ; il garde l'adresse blob: du logo, que lisent l'en-tête et l'onglet de l'application Compagnie et le sélecteur d'applications :
//   logoOf({ FD, notify, t, level, changed }) → { read(path, root), url() } ; `read` relit le logo (le chemin du réglage de la compagnie) et appelle `changed()` quand l'adresse a changé ;
//   `url()` rend l'adresse blob: du logo ou null (l'avion teinté) ; `level()` rend le niveau d'usage (le refus n'est dit qu'au niveau Complet) ; `t(ligne)` choisit la langue.
// Rien d'autre ici que ce que le bloc de app.js faisait, plus le svg : aucune requête réseau, jamais d'eval, le fichier se lit par FrameData.readBytes comme tout fichier du dépôt des données.

export const LOGO_MAX = 512 * 1024;
const LOGO_PX = 256; // le côté long du png tiré d'un svg (affiché à 28 et 48 px)
// Un fichier du dépôt des données nommé une fois dans airline/settings.json (logo : « airline/logo.png »), lu par la couche de données comme tout fichier
// (FrameData.readBytes, gardé par révision, jamais une adresse externe) : png ou webp reconnus à leurs premiers octets, 512 Ko au plus, décodable ; montré par une
// adresse blob: dans l'en-tête et l'onglet du navigateur de l'application Compagnie et dans le sélecteur d'applications. Sans logo, ou illisible : l'avion teinté.
// Un svg (SOG-0123, demande du 2 nov. 2026) est une entrée NON FIABLE : une adresse blob: d'un svg, ouverte comme document, exécuterait ses scripts dans l'origine de la suite
// (Sécurisation, ligne 156). Il n'est donc jamais montré ni gardé : l'appli le RASTÉRISE en png sur un canvas (l'adresse du svg ne vit que le temps du chargement dans un <img>,
// où aucun script ne tourne, puis elle est révoquée) et c'est le png qu'elle montre ; un svg qui porte du contenu actif (script, gestionnaire on…, foreignObject, entité,
// lien javascript:) est refusé AVANT d'être dessiné (le doctype à sous-ensemble est cherché sur 300 signes au plus : un motif sans borne rebalayait tout le fichier depuis chaque « <!DOCTYPE », 22 s pour 512 Ko, Sécurisation 11 déc.). Un svg sous un nom .png n'est pas un png : refusé (le type se lit sur les octets).
export const SVG_ACTIVE = /<script|<foreignObject|<!ENTITY|<!DOCTYPE[^>]{0,300}\[|<iframe|<embed|<object|\son[a-z]+\s*=|javascript:/i;
/** Le chemin du logo, dans le dossier de la compagnie courante seulement (root : « airline/ », « airline/<code>/ » ou celui de « personnel ») :
 *  le nom du réglage, seul (« logo.png ») ou en chemin complet ; '' pour tout autre dossier ou nom. Une entrée non fiable : jamais un
 *  fichier d'une autre compagnie ni d'ailleurs. */
export const logoPathOf = (path, root) => {
  const p = String(path || ''),
    r = root || 'airline/',
    full = p.startsWith(r) ? p : /^[\w.-]+$/.test(p) ? r + p : '';
  return full.length > r.length && /^[\w.-]+\.(png|webp|svg)$/i.test(full.slice(r.length)) ? full : '';
};
// le refus d'un logo, dit une fois à l'administrateur (niveau Complet) ; le pilote a l'avion, sans note
const LOGO_T = {
  refused: ['Logo de la compagnie : png, webp ou svg sans script, 512 Ko au plus (celui du dépôt est refusé, l’avion le remplace).',
    'Airline logo: png, webp or svg without script, 512 KB at most (the repository’s one is refused, the plane replaces it).',
    'Logo der Fluggesellschaft: png, webp oder svg ohne Skript, höchstens 512 KB (das des Repositorys wird abgelehnt, das Flugzeug ersetzt es).',
    'Logotipo de la aerolínea: png, webp o svg sin script, 512 KB como máximo (el del repositorio se rechaza, el avión lo sustituye).'
  ]
};
/** Type d'une image d'après ses premiers octets : png ou webp ; '' sinon (un svg compris, quel que soit son nom). */
export function imageType(buf) {
  const b = new Uint8Array(buf.slice(0, 16)),
    ascii = (i, n) => String.fromCharCode(...b.slice(i, i + n));
  if (b[0] === 0x89 && ascii(1, 3) === 'PNG') return 'image/png';
  if (ascii(0, 4) === 'RIFF' && ascii(8, 4) === 'WEBP') return 'image/webp';
  return '';
}
/** Le texte d'un svg SANS contenu actif, ou '' : le fichier se lit comme un texte, commence par un svg (un prologue xml, des commentaires et un doctype simple permis) et ne porte
 *  ni script, ni gestionnaire on…, ni foreignObject, ni entité, ni lien javascript:. */
export function safeSvgText(buf) {
  let s = '';
  try {
    s = new TextDecoder('utf-8', {
      fatal: true
    }).decode(buf);
  } catch (e) {
    return '';
  }
  if (s.charCodeAt(0) === 0xFEFF) s = s.slice(1); // le BOM d'un fichier texte
  const head = s.replace(/^\s*(?:<\?xml[^>]*\?>\s*|<!--[\s\S]*?-->\s*|<!DOCTYPE[^>[]*>\s*)*/i, '');
  return /^<svg[\s>]/i.test(head) && !SVG_ACTIVE.test(s) ? s : '';
}
/** Le png d'un svg : l'adresse blob: du svg ne sert qu'au chargement dans un <img> (aucun script n'y tourne) et est révoquée aussitôt ; null si le navigateur ne le dessine pas. */
export async function svgToPng(text) {
  const url = URL.createObjectURL(new Blob([text], {
    type: 'image/svg+xml'
  }));
  try {
    const img = await new Promise(res => {
      const i = new Image();
      i.onload = () => res(i);
      i.onerror = () => res(null);
      i.src = url;
    });
    if (!img) return null;
    const w0 = img.naturalWidth || LOGO_PX,
      h0 = img.naturalHeight || LOGO_PX,
      k = LOGO_PX / Math.max(w0, h0),
      cv = document.createElement('canvas');
    cv.width = Math.max(1, Math.round(w0 * k));
    cv.height = Math.max(1, Math.round(h0 * k));
    cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
    return await new Promise(res => cv.toBlob(b => res(b), 'image/png'));
  } catch (e) {
    return null;
  } finally {
    URL.revokeObjectURL(url);
  }
}
export function logoOf({
  FD,
  notify,
  t,
  level,
  changed
}) {
  let appLogo = null, // adresse blob: du logo, ou null
    logoKey = '',
    logoSaid = ''; // le chemin du logo refusé déjà dit
  /** Le refus du logo, dit à l'administrateur (niveau Complet), une fois par chemin ; le pilote a l'avion, sans note. */
  function sayLogoRefused(path) {
    if (level() < 3 || logoSaid === path) return;
    logoSaid = path;
    notify(t(LOGO_T.refused), 'warn', {
      key: 'logo'
    });
  }
  /** Relit le logo (path : celui du réglage de la compagnie) ; repeint seulement s'il a changé. */
  async function read(path, root) {
    const p = logoPathOf(path, root);
    let big = false;
    const buf = p ? await FD.readBytes(p, {
      max: LOGO_MAX
    }).catch(e => (big = !!e?.tooBig, null)) : null;
    const type = buf ? imageType(buf) : '',
      svg = buf && !type && /\.svg$/i.test(p) ? safeSvgText(buf) : '',
      key = type || svg ? `${p}:${buf.byteLength}:${type || 'svg'}` : '';
    // refusé : un autre format que png, webp ou svg, un svg à contenu actif, un contenu qui n'en est pas un, trop gros ; absent ou hors ligne sans copie : rien à dire (l'avion, sans note)
    if (path && (!p || big || buf && !type && !svg)) sayLogoRefused(path);
    if (key === logoKey) return;
    let url = null;
    if (type || svg) {
      const png = svg ? await svgToPng(svg) : new Blob([buf], {
        type
      });
      url = png ? URL.createObjectURL(png) : null;
      if (!url) sayLogoRefused(path); // un svg que le navigateur ne dessine pas : refusé et dit
    }
    if (url) {
      // un fichier que le navigateur ne sait pas dessiner retombe sur l'avion, sans erreur
      const ok = await new Promise(res => {
        const i = new Image();
        i.onload = () => res(i.naturalWidth > 0);
        i.onerror = () => res(false);
        i.src = url;
      });
      if (!ok) {
        URL.revokeObjectURL(url);
        url = null;
        sayLogoRefused(path);
      }
    }
    if (appLogo) URL.revokeObjectURL(appLogo);
    appLogo = url;
    logoKey = url ? key : '';
    changed();
  }
  return {
    read,
    url: () => appLogo
  };
}
