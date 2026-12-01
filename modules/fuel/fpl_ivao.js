// V3 fuel — SOG-0752 lot 1 (la demande de l'utilisateur : « envoyer le FPL sur IVAO … en un clic, préenregistré » ; décision de
// l'ergonome du 30/11) : « Déposer sur IVAO ↗ », un LIEN vers la page officielle de dépôt d'IVAO, ouvert par le geste du pilote dans
// un nouvel onglet ; le pilote s'y connecte et valide lui-même. Aucune requête de la suite vers cet hôte, aucun jeton, aucun secret :
// ce fichier ne fait que composer une adresse. Le plan sort de la MÊME fabrique que le texte copié pour Eurocontrol (fpl.js message,
// `fields`) : les mêmes cases, ZZZZ et TYP/ compris.
//
// Le lien (documentation officielle d'IVAO, lue par Sécurisation le 30/11) : https://fpl.ivao.aero/flight-plans/create?flightPlan=<JSON
// en base64>, le JSON aux champs de l'API de plan de vol d'IVAO (CreateFlightPlanDto, api.ivao.aero/docs/fpl-json), tous facultatifs :
// seuls les champs du plan sont écrits. Le JSON est encodé en UTF-8 puis en base64, puis échappé pour l'adresse. Une adresse plus
// longue que MAX_URL n'est pas faite (jamais une route tronquée) : le bouton est alors grisé.
//
// API :
//   HOST, MAX_URL ; TX : les mots (français seul, dette SOG-0680).
//   planOf(fields) → l'objet du plan (CreateFlightPlanDto) : callsign (absent quand l'identifiant est le neutre de la copie),
//     flightRules, flightType, aircraftId, aircraftWakeTurbulence, aircraftEquipments, aircraftTransponderTypes, departureId,
//     departureTime (secondes depuis 0 h UTC), cruisingSpeedType « N », cruisingSpeed (kt), altitudeType « F », altitude (en centaines de
//     pieds, le niveau de la case 15), route (la case 15 sans son groupe vitesse-niveau de tête), arrivalId, eet (s), alternativeId,
//     remarks (la case 18 ; REG/ retiré quand l'immatriculation est la neutre de la copie).
//   b64(text) → le base64 de son UTF-8.
//   urlOf(fields) → l'adresse, ou '' (pas de plan, ou adresse trop longue).
//   rowParts({ show, online, url }, h) → { btn, line } : le bouton (à côté de la copie) et sa ligne dessous ; h = { tt, esc }.
//   open(url) → ouvre l'onglet (noopener, noreferrer : la page d'IVAO ne voit pas la suite) ; à appeler DANS le geste.
//   watchNet(redraw) → redessine quand la connexion change ; rend la fonction qui arrête.

export const HOST = 'https://fpl.ivao.aero/flight-plans/create';
/** La longueur au plus de l'adresse (les navigateurs et les serveurs en acceptent bien plus ; un plan réel en fait moins de 1 500). */
export const MAX_URL = 8000;

export const TX = {
  button: ['Déposer sur IVAO ↗'],
  line: ['Nouvel onglet : connexion IVAO requise, plan de vol prérempli. Rien n’est déposé sans votre validation sur la page d’IVAO.'],
  offline: ['Hors connexion : la page d’IVAO ne peut pas s’ouvrir.'],
  // les quatre phrases de la copie (copy_said.js), « Plan de vol ouvert sur IVAO » à la place de « Route copiée »
  said: {
    copied: ['Plan de vol ouvert sur IVAO.'], // SOG-0771 : la tête d'un verdict gardé redit daté (copy_said.js)
    copyChecked: ['Plan de vol ouvert sur IVAO. Le contrôle y trouve {n} écart(s) : voir sous la route.'],
    copyCheckOk: ['Plan de vol ouvert sur IVAO. Contrôle : aucun écart détecté.'],
    copyIncomplete: ['Plan de vol ouvert sur IVAO. Contrôle incomplet faute de données : à vérifier sous la route.'],
    copyNoCheck: ['Plan de vol ouvert sur IVAO sans contrôle : {cause}.']
  }
};

/** Le groupe vitesse-niveau de tête de la case 15 (« N0330F270 », « M078F350 », « K0600S1200 », « N0120VFR »). */
const SPEED_LEVEL = /^[NKM]\d{3,4}(?:[FA]\d{3}|[SM]\d{4}|VFR)\s+/;
/** Un code de la case 10 en codes d'IVAO : « SDGRWY » → S, D, G, R, W, Y (« E2 », « J1 » gardent leur chiffre). */
const codes = v => String(v ?? '').toUpperCase().match(/[A-Z]\d?/g) || [];
/** Un texte du plan : dans l'alphabet du message, borné. */
const word = (v, n) => String(v ?? '').toUpperCase().replace(/[^A-Z0-9/ ]+/g, ' ').replace(/ +/g, ' ').trim().slice(0, n);

/** Le plan d'IVAO d'après les cases du message (voir l'en-tête). */
export function planOf(f) {
  if (!f || typeof f !== 'object') return null;
  const at = f.at instanceof Date && Number.isFinite(f.at.getTime()) ? f.at : null,
    remarks = (Array.isArray(f.item18) ? f.item18 : []).filter(x => !(f.regNeutral && /^REG\//.test(x))).join(' '),
    p = {
      ...(f.neutralId ? {} : {
        callsign: word(f.id, 7)
      }),
      flightRules: f.rules === 'V' ? 'V' : 'I',
      flightType: ['S', 'N', 'G', 'M', 'X'].includes(f.kind) ? f.kind : 'G',
      aircraftId: word(f.type, 4),
      aircraftWakeTurbulence: ['L', 'M', 'H', 'J'].includes(f.wake) ? f.wake : 'M',
      aircraftEquipments: codes(f.equipment),
      aircraftTransponderTypes: codes(f.transponder),
      departureId: word(f.dep, 4),
      ...(at ? {
        departureTime: at.getUTCHours() * 3600 + at.getUTCMinutes() * 60
      } : {}),
      cruisingSpeedType: 'N',
      cruisingSpeed: Math.round(+f.speedKt || 0),
      altitudeType: 'F',
      altitude: Math.round(+f.levelFl || 0),
      route: String(f.route ?? '').replace(SPEED_LEVEL, '').trim(),
      arrivalId: word(f.arr, 4),
      eet: Math.round(+f.eetMin || 0) * 60,
      ...(f.altn ? {
        alternativeId: word(f.altn, 4)
      } : {}),
      ...(remarks ? {
        remarks
      } : {})
    };
  return p;
}

/** Le base64 de l'UTF-8 d'un texte. */
export function b64(text) {
  const bytes = new TextEncoder().encode(String(text ?? ''));
  let bin = '';
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}

/** L'adresse du dépôt prérempli, ou '' (voir l'en-tête). */
export function urlOf(f) {
  const p = planOf(f);
  if (!p) return '';
  const u = `${HOST}?flightPlan=${encodeURIComponent(b64(JSON.stringify(p)))}`;
  return u.length <= MAX_URL ? u : '';
}

/** Le bouton « Déposer sur IVAO ↗ », à poser à côté de « Copier pour Eurocontrol » (btn), et sa ligne dessous (line) ; hors
 *  connexion, grisé avec sa raison à côté ; { btn: '', line: '' } quand show est faux (pas d'identifiant IVAO dans Mon profil). */
export function rowParts({
  show,
  online,
  url
}, h) {
  if (!show) return {
    btn: '',
    line: ''
  };
  const off = !online || !url;
  return {
    btn: `<button type="button" data-do="fplivao"${off ? ' aria-disabled="true"' : ''}>${h.esc(h.tt(TX.button))}</button>${online ? '' : `<span class="f-muted" data-ivaooff>${h.esc(h.tt(TX.offline))}</span>`}`,
    line: `<p class="f-muted" data-ivaoline>${h.esc(h.tt(TX.line))}</p>`
  };
}

/** Ouvre l'onglet d'IVAO (voir l'en-tête). */
export function open(url) {
  if (url) window.open(url, '_blank', 'noopener,noreferrer');
}

/** La connexion qui change redessine le bouton (voir l'en-tête). */
export function watchNet(redraw) {
  addEventListener('online', redraw);
  addEventListener('offline', redraw);
  return () => {
    removeEventListener('online', redraw);
    removeEventListener('offline', redraw);
  };
}
