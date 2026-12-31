// V3 frame/lib (propriétaire : fuel ; la carte s'en sert) — le texte d'une route, en calcul pur : lecture en jetons (forme
// libre façon item 15 « LFBO N0450F350 DCT TOU UN460 NTS/F280 LFRN » ou liste d'OFP « ID lat lon[/N0450F370] »), texte
// normalisé « DEP PT1 UN460 PT2/F280 … ARR », et texte refait depuis des points modifiés en gardant les voies
// aériennes des tronçons restés intacts. Aucune résolution des noms (la base aéronautique est l'affaire de l'appelant),
// ni page, ni stockage, ni réseau.
//
// API :
//   writtenOf(text) → les groupes vitesse-niveau et les « VFR » / « IFR » écrits, dans l'ordre ; keepsWritten(typed, text) → le texte refait les garde tous.
//   tokenize(text) → [{ kind: 'coord', id, lat, lon, alt_ft } | { kind: 'name', id, alt_ft, airway } |
//     { kind: 'group', alt_ft, speed } | { kind: 'word', id, form? }] — 'name' : identifiant à chercher (airway : sa forme est celle
//     d'une voie ou d'une procédure, à garder tel quel s'il n'est pas un point connu) ; DCT écarté. SOG-0679 : un mot de l'item 15 que la
//     suite sait lire porte sa forme — form 'rule' (« VFR », « IFR » : la règle de vol change), 'cruise' (« C/XPB/N0450F350F390 », la
//     montée en croisière : point, speed, levels), 'brgdist' (« TOU180040 », un point par relèvement et distance : point, brg, nm) ; un
//     mot sans forme n'est pas compris. speed : la vitesse d'un groupe (« N0450 ») ou écrite avec le niveau d'un point
//     (« LUGEN/N0280F150 »), jamais appliquée au devis ; word : le mot d'un groupe. Addendum : form 'remark' (OAT, GAT, « STAY1/0045 »),
//     compris et gardés ; un groupe « K0210VFR » porte vfr ; alt_a : un niveau écrit en altitude (« A045 » = 4 500 ft).
//   textFromTokens(tokens, { dct }) : texte normalisé de jetons { pt: point } | { keep: mot } (une ligne) ; avec dct, en forme OACI :
//     « DCT » entre deux points de route qui se suivent sans voie ni procédure (jamais contre le départ ni l'arrivée) (§ 10.31).
//   withProcedures(text, o), proceduresOfText(text, o) : les noms de SID et de STAR dans le texte, posés depuis le choix et relus
//     (indicatifs OACI sans espace : glueProcWords, compactName ; « AMOLO 7A » s'écrit et se relit « AMOLO7A »)
//     quand le pilote l'édite (§ 10.31 : le texte est une vue du modèle).
//   textFromPoints(points, previousText, previousPoints) : texte refait depuis les points ; entre deux points
//     consécutifs inchangés qui se suivaient déjà dans previousText, les mots qui les séparaient (voie, procédure) sont
//     gardés ; ailleurs, rien (direct). Inchangé : même identifiant, et même position à 0,5 NM près si previousPoints
//     est donné. Niveaux en /Fnnn d'après alt_ft ; coordonnées OACI pour un point sans nom utilisable. Écrit par textFromTokens
//     en forme OACI, avec ses « DCT » (refonte § 10.33 R-F4c : un seul écrivain du texte, la Carte et Carburant). SOG-0661 : avec
//     previousPoints, un nom ou des coordonnées de previousText qui ne sont NI dans points NI dans previousPoints (un nom non situé, un
//     point tapé que la lecture n'a pas encore placé) restent écrits à leur place : seul un point retiré (dans previousPoints, plus dans
//     points) disparaît du texte.
//   icaoCoord(lat, lon) : « 4530N00030E » (degrés et minutes).
//   runwaysOfText(text, { dep, arr }), withRunways(text, { dep, arr, depRwy, arrRwy }) : la piste écrite après le terrain, au format
//     des plans de vol des outils (« LFPO/07 OPAL2E … LFML/31R », SOG-0089) : lue du premier et du dernier mot, écrite depuis le choix.
//   Coordonnées lues par tokenize : « 4530N00030E », « 45N000E », et les formes à cinq signes de l'Atlantique Nord (ARINC 424,
//   SOG-0211) « 5520N » (55°N 020°W) et « 55N20 » (55°N 120°W), la lettre disant le quadrant (N nord-ouest, E nord-est, S sud-est,
//   W sud-ouest).
//   provenance(words, prev) : pour chaque mot du texte, vrai s'il vient du dernier « Auto » (voie ou nœud qu'il a écrit), faux
//     s'il est posé (tapé par le pilote, départ, arrivée) ; prev : [{ w, g }] gardé avec la route (route.auto.seq) (§ 10.31).
//   formatLevel(ft, transitionFt = 5000) : une seule notation des niveaux dans la suite — « FL060 » à partir de
//     l'altitude de transition, « 3 500 ft » en dessous (centaines, espace fine insécable entre les milliers).

const COORD = /^([A-Z0-9]{2,7})\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)(?:\/(?:[NKM]\d{3,4})?F(\d{3}))?/i,
  ICAO_LL = /^(\d{2})(\d{2})?([NS])(\d{3})(\d{2})?([EW])$/,
  // SOG-0211 : les points de l'Atlantique Nord à cinq signes (ARINC 424) — « 5520N » = 55°N 020°W, « 55N20 » = 55°N 120°W ; la lettre
  // dit le quadrant : N = nord / ouest, E = nord / est, S = sud / est, W = sud / ouest
  NAT_LL = /^(\d{2})(\d{2})([NESW])$|^(\d{2})([NESW])(\d{2})$/,
  // SOG-0332 : un point NAT écrit comme dans le message NMS (FAA) : « 51/20 » (51° N 020° W), « 5030/30 » (50° 30' N 030° W) — nord et ouest,
  // bornés à l'Atlantique nord (latitude 20 à 75, longitude 5 à 80, décision de l'ergonome) ; hors bornes, la barre garde son sens
  // de toujours (un point et son niveau ou sa piste)
  NAT_SLASH = /^(\d{2})(\d{2})?\/(\d{2,3})$/,
  NAT_Q = {
    N: [1, -1],
    E: [1, 1],
    S: [-1, 1],
    W: [-1, -1]
  },
  NUM = /^-?\d+(?:\.\d+)?$/,
  // SOG-0513 : un groupe vitesse-niveau de l'item 15 porte son niveau (« N0236F270 », « M082F350 », « K0800A045 »), ou c'est une
  // vitesse seule à quatre chiffres (« N0450 ») ; jamais un mot nu « M189 », « N866 » : ce sont des VOIES (le niveau facultatif les
  // retirait, et deux points voisins recevaient « DCT » — l'IFPS de l'utilisateur, ROUTE165 « DCT HAWKE..NEVIL »)
  // SOG-0679 (addendum de l'utilisateur) : le niveau peut être « VFR » (« K0210VFR » : vitesse, vol à vue)
  GROUP = /^(?:(?:[NK]\d{4}|M\d{3})(?:[FA]\d{3}|[SM]\d{4}|VFR)|[NK]\d{4})$/,
  AIRWAY = /^[A-Z]{1,2}\d{1,4}[A-Z]?$/,
  PROC = /\d[A-Z]$/,
  NAME = /^[A-Z0-9]{2,7}$/,
  // SOG-0679 : les éléments de l'item 15 que la suite lit sans les appliquer — la règle de vol, la montée en croisière (son point,
  // coordonnées comprises, sa vitesse et ses deux niveaux ou « PLUS »), le point par relèvement (000 à 360) et distance (NM)
  RULE = /^(?:VFR|IFR)$/,
  // SOG-0679 (addendum) : les autres mots de l'item 15 qui ne sont pas des points — la classe de circulation (OAT, GAT) et l'attente sur
  // place « STAY1/0045 » (numéro, durée hhmm) : gardés dans le texte, compris, jamais cherchés
  REMARK = /^(?:OAT|GAT|STAY\d(?:\/\d{4})?)$/,
  CRUISE = /^C\/([A-Z0-9]{2,11})\/([NK]\d{4}|M\d{3})([FA]\d{3}|[SM]\d{4})([FA]\d{3}|[SM]\d{4}|PLUS)$/,
  BRGDIST = /^([A-Z]{2,5})(\d{3})(\d{3})$/,
  // SOG-1004 (AIP France ENR 1.10, lu par l'ergonome le 31/12) : le groupe écrit après « / » d'un point — vitesse facultative, puis un niveau :
  // F (niveau de vol), A (altitude, centaines de pieds), S (niveau métrique, dizaines de mètres), M (altitude métrique, dizaines de mètres),
  // ou « VFR » après une vitesse (« LUGEN/N0120VFR » : le vol passe à vue à ce point)
  PGROUP = /^([NK]\d{4}|M\d{3})?(?:F(\d{3})|A(\d{3})|S(\d{4})|M(\d{4}))$|^([NK]\d{4}|M\d{3})VFR$/,
  // SOG-1004 : un point à vue à trait d'union (« E-NE ») ; deux désignateurs de voie joints (« G54-R66 ») restent une voie composée
  DASHNAME = /^[A-Z0-9]{1,5}-[A-Z0-9]{1,5}$/,
  SPEED = /^([NK]\d{4}|M\d{3})/;

/** La provenance des mots d'un texte de route face au dernier texte écrit par « Auto » (V3 § 10.31 : les voies et les nœuds d'un
 *  Auto précédent ne sont jamais des contraintes) : pour chaque mot de words, vrai quand il vient de cet Auto, faux quand il est posé
 *  (tapé par le pilote, ou gardé par l'Auto comme point posé). prev : [{ w, g }] (le mot, généré ou non), gardé avec la route.
 *  L'alignement est la plus longue sous-suite commune : un mot que le pilote ajoute ou retire ne décale rien, un mot nouveau est
 *  posé. Sans prev, rien n'est généré. Majuscules indifférentes. */
export function provenance(words, prev) {
  const a = (words || []).map(w => String(w ?? '').toUpperCase()),
    b = (prev || []).filter(x => x && x.w).map(x => ({
      w: String(x.w).toUpperCase(),
      g: !!x.g
    })),
    n = a.length,
    m = b.length,
    L = Array.from({
      length: n + 1
    }, () => new Int32Array(m + 1));
  for (let i = n - 1; i >= 0; i--)
    for (let j = m - 1; j >= 0; j--) L[i][j] = a[i] === b[j].w ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  const out = a.map(() => false);
  for (let i = 0, j = 0; i < n && j < m;) {
    if (a[i] === b[j].w) {
      out[i] = b[j].g;
      i++;
      j++;
    } else if (L[i + 1][j] >= L[i][j + 1]) i++;
    else j++;
  }
  return out;
}

/** Un nom de procédure publié avec une espace (« AMOLO 7A », « AMB 9E » : l'eAIP l'écrit ainsi) est un seul indicatif OACI : un mot
 *  « chiffre(s) + lettre » qui suit un mot de lettres est recollé à lui (« AMOLO7A »). Jamais un point : « 7A » seul n'en est pas un
 *  (parcours de BUGS SOG du 30 octobre : la SID répétée à chaque retour de la Carte, « pas de voie près de LFBO »). */
export function glueProcWords(words) {
  const out = [];
  for (const w of words || []) {
    const prev = out.at(-1);
    if (prev && /^\d{1,2}[A-Z]$/.test(w) && /^[A-Z]{2,6}$/.test(prev)) out[out.length - 1] = prev + w;
    else out.push(w);
  }
  return out;
}

/** Le nom d'une procédure en indicatif OACI : majuscules, sans espaces (« AMOLO 7A » → « AMOLO7A »). */
export const compactName = name => String(name ?? '').toUpperCase().replace(/\s+/g, '');

/** Jetons d'un texte de route (voir l'en-tête). */
export function tokenize(text) {
  const entries = String(text || '').split(/[,\n]+/).map(x => x.trim()).filter(Boolean);
  if (entries.length && entries.every(e => COORD.test(e)))
    return entries.map(e => {
      const m = COORD.exec(e);
      return {
        kind: 'coord',
        id: m[1].toUpperCase(),
        lat: +m[2],
        lon: +m[3],
        alt_ft: m[4] ? +m[4] * 100 : 0
      };
    });
  const words = glueProcWords(String(text || '').toUpperCase().split(/[\s,]+/).filter(Boolean)),
    out = [];
  for (let i = 0; i < words.length; i++) {
    const word = words[i],
      // SOG-0679 (addendum) : « A045 » est une ALTITUDE en centaines de pieds (4 500 ft) — après une vitesse ou après « / » seulement
      // (« A34 », « A345 » nus sont des voies)
      lv = /(?:^|\/)(?:[NKM]\d{3,4})?F(\d{3})$|(?:^|\/)[NKM]\d{3,4}A(\d{3})$|\/A(\d{3})$/.exec(word),
      alt = lv ? +(lv[1] || lv[2] || lv[3]) * 100 : 0,
      altA = !!lv && !lv[1],
      tok = word.split('/')[0],
      // SOG-0679 : la vitesse écrite avec le niveau d'un point (« LUGEN/N0280F150 »), lue, jamais appliquée au devis
      speed = word.includes('/') ? SPEED.exec(word.slice(word.lastIndexOf('/') + 1))?.[1] || '' : '';
    let m;
    const ns = NAT_SLASH.exec(word),
      nlat = ns ? +ns[1] + (ns[2] ? +ns[2] / 60 : 0) : NaN,
      nlon = ns ? +ns[3] : NaN;
    // SOG-1004 : la suite « /… » d'un point lue en entier ; un niveau métrique en pieds (gardé tel qu'écrit : lvw), « VFR » sur le point,
    // une suite illisible gardée et dite (rest), jamais perdue en silence
    const slash = word.indexOf('/'),
      sfx = slash > 0 && !ns && !/^(?:C|STAY\d)$/.test(tok) ? word.slice(slash + 1) : '',
      pg = sfx ? PGROUP.exec(sfx) : GROUP.test(word) ? PGROUP.exec(word) : null,
      metric = pg && (pg[4] || pg[5]) ? Math.round(+(pg[4] || pg[5]) * 10 * 3.28084) : 0,
      own = sfx ? {
        ...(pg || lv ? {} : {
          rest: sfx
        }),
        ...(pg?.[6] ? {
          vfr: true,
          speed: pg[6]
        } : {}),
        ...(metric ? {
          alt_ft: metric,
          lvw: pg[4] ? `S${pg[4]}` : `M${pg[5]}`,
          ...(pg[1] ? {
            speed: pg[1]
          } : {}),
          ...(pg[5] ? {
            alt_a: true
          } : {})
        } : {})
      } : {};
    const cr = CRUISE.exec(word),
      bd = BRGDIST.exec(sfx ? tok : word);
    if (RULE.test(word)) out.push({ // SOG-0679 : la règle de vol, jamais un point à chercher
      kind: 'word',
      id: word,
      form: 'rule'
    });
    else if (REMARK.test(word)) out.push({ // SOG-0679 (addendum) : OAT, GAT, STAY : compris, gardés
      kind: 'word',
      id: word,
      form: 'remark'
    });
    else if (cr) out.push({ // SOG-0679 : la montée en croisière, son point est un point de la route
      kind: 'word',
      id: word,
      form: 'cruise',
      point: cr[1],
      speed: cr[2],
      levels: [cr[3], cr[4]]
    });
    else if (bd && +bd[2] <= 360) out
      .push({ // SOG-0679 : un point par relèvement et distance ; SOG-1004 : placé par route_model, son groupe lu
        kind: 'word',
        id: sfx ? tok : word,
        form: 'brgdist',
        point: bd[1],
        brg: +bd[2],
        nm: +bd[3],
        alt_ft: alt,
        ...(speed ? {
          speed
        } : {}),
        ...(altA && alt ? {
          alt_a: true
        } : {}),
        ...own
      });
    else if (ns && (!ns[2] || +ns[2] < 60) && nlat >= 20 && nlat <= 75 && nlon >= 5 && nlon <= 80) out.push({
      kind: 'coord',
      id: word,
      lat: nlat,
      lon: -nlon,
      alt_ft: 0
    });
    else if (GROUP.test(tok)) out.push({
      kind: 'group',
      alt_ft: alt || metric, // SOG-1004 : « N0350S1130 », un niveau métrique lu en pieds
      ...(metric ? {
        lvw: pg[4] ? `S${pg[4]}` : `M${pg[5]}`
      } : {}),
      speed: SPEED.exec(tok)?.[1] || '', // SOG-0679 : lue, jamais appliquée au devis
      word: tok, // SOG-0679 : le groupe de tête reste écrit dans le texte
      ...(altA ? {
        alt_a: true
      } : {}),
      ...(/VFR$/.test(tok) ? {
        vfr: true // SOG-0679 (addendum) : « K0210VFR », le vol passe (ou part) à vue
      } : {})
    });
    else if (tok === 'DCT') continue;
    else if ((m = ICAO_LL.exec(tok))) out.push({
      kind: 'coord',
      id: tok,
      lat: (+m[1] + (+m[2] || 0) / 60) * (m[3] === 'S' ? -1 : 1),
      lon: (+m[4] + (+m[5] || 0) / 60) * (m[6] === 'W' ? -1 : 1),
      alt_ft: alt,
      ...(speed ? {
        speed
      } : {}),
      ...(altA && alt ? {
        alt_a: true
      } : {}),
      ...own
    });
    else if ((m = NAT_LL.exec(tok))) {
      const q = NAT_Q[m[3] || m[5]];
      out.push({
        kind: 'coord',
        id: tok,
        lat: +(m[1] || m[4]) * q[0],
        lon: (m[2] ? +m[2] : 100 + +m[6]) * q[1],
        alt_ft: alt
      });
    } else if (NAME.test(tok) && NUM.test(words[i + 1] || '') && NUM.test(words[i + 2] || '')) {
      out.push({
        kind: 'coord',
        id: tok,
        lat: +words[i + 1],
        lon: +words[i + 2],
        alt_ft: 0
      });
      i += 2;
    } else if (NAME.test(tok) || DASHNAME.test(tok) && !tok.split('-').every(x => AIRWAY.test(x))) out.push({
      kind: 'name',
      id: tok,
      alt_ft: alt,
      airway: AIRWAY.test(tok) || PROC.test(tok),
      ...(speed ? {
        speed
      } : {}),
      ...(altA && alt ? {
        alt_a: true
      } : {}),
      ...own
    });
    else out.push({
      kind: 'word',
      id: word
    });
  }
  return out;
}

/** Coordonnées OACI d'un point : « 4530N00030E ». */
export function icaoCoord(lat, lon) {
  const dm = (v, w) => {
    const a = Math.abs(v),
      d = Math.floor(a),
      m = Math.round((a - d) * 60);
    return m === 60 ? [d + 1, 0] : [d, m];
  };
  const [ld, lm] = dm(lat),
    [od, om] = dm(lon);
  return `${String(ld).padStart(2, '0')}${String(lm).padStart(2, '0')}${lat < 0 ? 'S' : 'N'}${String(od).padStart(3, '0')}${String(om).padStart(2, '0')}${lon < 0 ? 'W' : 'E'}`;
}

/** Écriture d'un point dans le texte : son identifiant (coordonnées OACI s'il n'en a pas d'utilisable), « /Fnnn » s'il
 *  porte un niveau. SOG-0408 : un point NAT écrit comme dans le message (« 51/20 », « 5030/30 », dans les bornes de l'Atlantique nord de
 *  tokenize) garde son écriture une fois la route résolue ; avec un niveau, ses coordonnées OACI (« 51/20/F280 » ne se relirait pas). */
const natSlashKept = (id, p) => {
  const m = NAT_SLASH.exec(id);
  if (!m || p?.alt_ft > 0 || (m[2] && +m[2] >= 60)) return false;
  const lat = +m[1] + (m[2] ? +m[2] / 60 : 0),
    lon = +m[3];
  return lat >= 20 && lat <= 75 && lon >= 5 && lon <= 80;
};
const pointWord = p => {
  const cr = typeof p?.cruise === 'string' ? CRUISE.exec(p.cruise) : null;
  if (cr && cr[1] === String(p?.id || '').toUpperCase()) return p.cruise; // SOG-0679 : « C/XPB/N0450F350F390 » reste écrit ainsi
  const id = String(p?.id || '').toUpperCase(),
    // SOG-1004 : un point par relèvement et distance (« TOU180040 ») et un point à vue à trait d'union (« E-NE ») gardent leur écriture
    name = NAME.test(id) || ICAO_LL.test(id) || natSlashKept(id, p) || BRGDIST.test(id) || DASHNAME.test(id) ? id : Number.isFinite(+p
      ?.lat) && Number.isFinite(+p?.lon) ?
    icaoCoord(+p
      .lat, +p.lon) : id;
  const sp = typeof p?.speed === 'string' && /^(?:[NK]\d{4}|M\d{3})$/.test(p.speed) ? p.speed : ''; // SOG-0679
  // SOG-0679 (addendum) : une altitude écrite « A045 » reste une altitude
  // SOG-1004 : ce que le pilote a écrit reste écrit — un niveau métrique tel quel (lvw), « /N0120VFR », une suite illisible (rest)
  const lvw = typeof p?.lvw === 'string' && /^[SM]\d{4}$/.test(p.lvw) ? p.lvw : '';
  if (p?.alt_ft > 0) return `${name}/${sp}${lvw || `${p.alt_a === true ? 'A' : 'F'}${String(Math.round(p.alt_ft / 100)).padStart(3, '0')}`}`;
  if (sp && p?.vfr === true) return `${name}/${sp}VFR`;
  return typeof p?.rest === 'string' && /^[A-Z0-9/]{1,16}$/.test(p.rest) ? `${name}/${p.rest}` : name;
};

/** SOG-1004 : un point écrit en coordonnées (OACI, NAT) ou par relèvement et distance — entre deux d'entre eux, jamais de « DCT ». */
export const fixWord = p => {
  const id = String(p?.id ?? p ?? '').toUpperCase();
  return ICAO_LL.test(id) || NAT_LL.test(id) || NAT_SLASH.test(id) || BRGDIST.test(id);
};

/** SOG-1006 (l'ergonome, 31 déc. 2026 : « ce que le pilote écrit reste écrit ») : les groupes vitesse-niveau et les mots « VFR » / « IFR » d'un
 *  texte de route, dans leur ordre — un groupe seul (« N0120VFR », « M082F350 ») ou après un « / » (« TOU/N0150F080 », « LMG/F280 ») ;
 *  une montée en croisière (« C/XPB/N0450F350F390 ») n'en est pas un. keepsWritten(typed, text) : le texte refait les garde tous, ni plus ni moins. */
const WRITTEN = /^(?:[NK]\d{4}|M\d{3})?(?:[FA]\d{3}|[SM]\d{4}|VFR)$/;
export function writtenOf(text) {
  const out = [];
  for (const w of String(text || '').toUpperCase().split(/\s+/).filter(Boolean)) {
    if (w === 'VFR' || w === 'IFR') {
      out.push(w);
      continue;
    }
    const i = w.lastIndexOf('/'),
      g = i >= 0 ? w.slice(i + 1) : w;
    if (WRITTEN.test(g) && (i >= 0 || /^(?:[NK]\d{4}|M\d{3})/.test(g))) out.push(g);
  }
  return out;
}
export const keepsWritten = (typed, text) => writtenOf(typed).join(' ') === writtenOf(text).join(' ');

/** Texte normalisé de jetons { pt } | { keep } : une ligne, en forme OACI (V3 § 10.31) : « DCT » entre deux points qui se suivent
 *  sans rien entre eux (ni voie, ni procédure), sauf contre le premier et le dernier point (le départ et l'arrivée : « LFBO LACOU7B
 *  LACOU DCT LMG UN859 AMB OKRIX5A LFPO ») quand dct est vrai (le champ de route de Carburant) ; sans dct, aucun n'est ajouté (le
 *  texte d'un trajet de routing.js, « PT1 UN460 PT2 »). Un « DCT » déjà dans les jetons n'est pas doublé. */
export function textFromTokens(tokens, {
  dct = false
} = {}) {
  const list = (tokens || []).filter(t => t && (t.pt || t.keep)),
    pts = list.map((t, i) => t.pt ? i : -1).filter(i => i >= 0),
    first = pts[0],
    last = pts.at(-1),
    out = [];
  list.forEach((t, i) => {
    const prev = list[i - 1];
    // SOG-1004 (AIP France ENR 1.10) : pas de « DCT » entre deux points donnés en coordonnées ou par relèvement et distance
    if (dct && t.pt && prev?.pt && i - 1 !== first && i !== last && !(fixWord(prev.pt) && fixWord(t.pt))) out.push('DCT');
    out.push(t.pt ? pointWord(t.pt) : t.keep);
  });
  return out.filter(Boolean).join(' ');
}

/** Les mots d'un texte de route, en majuscules (DCT gardé : le texte est réécrit tel quel, à ses procédures près). */
const wordsOf = text => glueProcWords(String(text || '').toUpperCase().split(/\s+/).filter(Boolean));
/** Le nom d'un point dans un mot (« LMG/F280 » → « LMG »). */
const bareWord = w => w.split('/')[0];

/** Les procédures nommées dans un texte de route (V3 § 10.31, relecture d'un texte édité) : { sid, star }, le nom (en majuscules)
 *  de la première SID du départ et de la dernière STAR de l'arrivée que le texte nomme, null sinon. o : { sidNames, starNames }
 *  (les noms des SID de route.dep et des STAR de route.arr, n'importe quelle casse, avec ou sans espace). */
export function proceduresOfText(text, o = {}) {
  const w = wordsOf(text).map(bareWord),
    sids = new Set([...(o.sidNames || [])].map(compactName)),
    stars = new Set([...(o.starNames || [])].map(compactName));
  return {
    sid: w.find(x => sids.has(x)) || null,
    star: [...w].reverse().find(x => stars.has(x)) || null
  };
}

/** Le texte de route avec les procédures du choix (V3 § 10.31, rendu) : les noms de SID et de STAR des deux terrains retirés, puis
 *  le nom de la SID après le départ suivi de sa sortie, l'entrée de la STAR puis son nom avant l'arrivée. La sortie (l'entrée) n'est
 *  écrite que si aucun point de la procédure n'est déjà dans le texte (la jonction se fait alors au premier point commun). o : { dep,
 *  arr, sid, star (noms ou rien), exit, entry (identifiants), sidPoints, starPoints (identifiants des points de la procédure choisie),
 *  sidNames, starNames }. Rend { text, exitAdded, entryAdded, next } : next, le premier point de route après la sortie ajoutée
 *  (« LACOU7B sort à LACOU : LACOU DCT LMG »). Les DCT sont ceux du texte (la normalisation les repose). */
export function withProcedures(text, o = {}) {
  const up = x => String(x ?? '').toUpperCase(),
    names = new Set([...(o.sidNames || []), ...(o.starNames || []), o.sid, o.star].filter(Boolean).map(compactName)),
    w = wordsOf(text).filter(x => !names.has(bareWord(x))),
    dep = up(o.dep),
    arr = up(o.arr),
    has = (ids, from = 0, to = w.length) => [...(ids || [])].map(up).some(id => w.slice(from, to).some(x => bareWord(x) === id));
  let exitAdded = false,
    entryAdded = false,
    next = null;
  if (o.star) {
    let at = arr && bareWord(w.at(-1) || '') === arr ? w.length - 1 : w.length;
    if (o.entry && !has(o.starPoints?.length ? o.starPoints : [o.entry])) {
      w.splice(at++, 0, up(o.entry));
      entryAdded = true;
    }
    w.splice(at, 0, compactName(o.star));
  }
  if (o.sid) {
    let at = dep && bareWord(w[0] || '') === dep ? 1 : 0;
    w.splice(at++, 0, compactName(o.sid));
    if (o.exit && !has(o.sidPoints?.length ? o.sidPoints : [o.exit], at)) {
      w.splice(at++, 0, up(o.exit));
      exitAdded = true;
      const rest = w.slice(at).filter(x => x !== 'DCT');
      next = rest.length && bareWord(rest[0]) !== arr && !names.has(bareWord(rest[0])) ? bareWord(rest[0]) : null;
    }
  }
  return {
    text: w.join(' '),
    exitAdded,
    entryAdded,
    next
  };
}

/** La piste d'un mot de terrain (SOG-0089) : « LFPO/07 », « LFPO/07L », « LFPO/RW07 », « LFPO/RWY07L » → « 07 », « 07L » ; '' pour le
 *  terrain seul ; null si le mot n'est pas ce terrain, ou que sa suite n'est pas une piste (« LFPO/F280 » : un niveau ; « /37 »). */
export function runwayOfWord(word, icao) {
  const w = String(word || '').toUpperCase(),
    ad = String(icao || '').toUpperCase();
  if (!ad || w.split('/')[0] !== ad) return null;
  if (w === ad) return '';
  const m = /^[A-Z0-9]{2,4}\/(?:RWY?)?(\d{1,2})([LRC]?)$/.exec(w);
  if (!m || +m[1] < 1 || +m[1] > 36) return null;
  return `${m[1].padStart(2, '0')}${m[2]}`;
}
/** Les pistes que le texte écrit après le départ (premier mot) et l'arrivée (dernier mot) : { dep, arr }, chacune « 07 », '' (le terrain
 *  sans piste) ou null (le mot n'est pas le terrain, ou ce qui suit « / » n'est pas une piste). */
export function runwaysOfText(text, o = {}) {
  const w = wordsOf(text).filter(x => x !== 'DCT' && !GROUP.test(
    x)); // un groupe vitesse-niveau en tête (« N0450F350 ») ne cache pas le départ
  return {
    dep: w.length ? runwayOfWord(w[0], o.dep) : null,
    arr: w.length > 1 ? runwayOfWord(w.at(-1), o.arr) : null
  };
}
/** Le texte avec la piste du choix après le départ et l'arrivée (« LFPO/07 ») ; sans piste choisie, le terrain seul. Seuls le premier et
 *  le dernier mot, quand ils sont ces terrains, sont touchés. o : { dep, arr, depRwy, arrRwy } (« 07 », « RW07L », rien). */
export function withRunways(text, o = {}) {
  const w = wordsOf(text),
    rw = v => {
      const k = runwayOfWord(`XX/${String(v || '').replace(/^RWY?/i, '')}`, 'XX');
      return k ? `/${k}` : '';
    },
    first = w.findIndex(x => x !== 'DCT' && !GROUP.test(x)),
    last = w.length - 1 - [...w].reverse().findIndex(x => x !== 'DCT' && !GROUP.test(x));
  if (first >= 0 && runwayOfWord(w[first], o.dep) !== null) w[first] = `${String(o.dep).toUpperCase()}${rw(o.depRwy)}`;
  if (last > first && runwayOfWord(w[last], o.arr) !== null) w[last] = `${String(o.arr).toUpperCase()}${rw(o.arrRwy)}`;
  return w.join(' ');
}

/** Le groupe vitesse-niveau en tête du texte (« N0450F350 LFPO/07 … », l'item 15 d'un plan de vol), '' sans lui. Il n'a pas de point
 *  auquel s'attacher : le lecteur l'ignore ; l'appelant le dit (SOG-0089). */
export function leadingGroup(text) {
  const w = wordsOf(text).filter(x => x !== 'DCT');
  return w.length && GROUP.test(w[0]) ? w[0] : '';
}

/** Distance approchée (NM) entre deux points. */
const nm = (a, b) => {
  const k = Math.cos((+a.lat + +b.lat) / 2 * Math.PI / 180);
  return Math.hypot((+a.lat - +b.lat) * 60, (+a.lon - +b.lon) * 60 * k);
};

/** Texte refait depuis des points (voir l'en-tête). */
export function textFromPoints(points, previousText = '', previousPoints = null) {
  // les nœuds d'une voie que le texte n'écrit pas (awy, insérés par la lecture d'une voie écrite ou par « Auto ») ne sont pas des points du
  // texte : la voie est écrite devant le point où elle arrive (SOG-0019 : « SITET A34 LGL » devenait « SITET DCT ETRAT DCT DVL … » dès qu'un
  // niveau était posé sur un autre point) ; un nœud qui porte un niveau posé à la main reste écrit
  const pts = (points || []).filter(p => p && !(p.awy && !(p.alt_ft > 0))),
    ids = new Set(pts.map(p => String(p.id || '').toUpperCase())),
    prevPos = previousPoints ? new Map(previousPoints.filter(Boolean).map(p => [String(p.id || '').toUpperCase(), p])) : null,
    toks = tokenize(previousText).filter(t => t.kind !== 'group').map(t => t.form === 'cruise' ?
    { // SOG-0679 : le point de la montée en croisière
      ...t,
      id: t.point
    } : t),
    // dans l'ancien texte : un point est un identifiant ou des coordonnées qui ne sont pas des mots à garder ; SOG-0661 (un départ, un nom,
    // deux points en coordonnées avec DCT, un nom non situé, l'arrivée : le texte rebâti perdait le second point et le nom) : un point du
    // texte que ni les points ni ceux d'avant ne connaissent (non situé, ou tapé et pas encore lu) est un mot gardé, jamais effacé
    isPoint = t => (t.kind === 'coord' || t.form === 'cruise' || (t.kind === 'name' && (!t.airway || ids.has(t.id) || prevPos?.has(t
      .id)))) &&
    (!prevPos || ids.has(t.id) || prevPos.has(t.id)),
    between = new Map();
  let last = null,
    kept = [];
  for (const t of toks) {
    if (isPoint(t)) {
      if (last && kept.length) between.set(`${last}>${t.id}`, kept);
      last = t.id;
      kept = [];
    } else if (t.kind === 'coord' && Number.isFinite(+t.lat) && Number.isFinite(+t.lon)) kept.push({ // SOG-0661 : des coordonnées gardées
      pt: { // se situent d'elles-mêmes : un point écrit, avec ses « DCT » et son niveau
        id: t.id,
        lat: +t.lat,
        lon: +t.lon,
        ...(t.alt_ft > 0 ? {
          alt_ft: t.alt_ft
        } : {})
      }
    });
    else kept.push(t.id);
  }
  const prevIds = new Set(toks.filter(isPoint).map(t => t.id)),
    unchanged = p => {
      const id = String(p.id || '').toUpperCase();
      if (!prevIds.has(id)) return false;
      if (!prevPos) return true;
      const q = prevPos.get(id);
      return !!q && nm(p, q) <= .5;
    };
  // un seul écrivain du texte (refonte § 10.33 R-F4c) : les jetons passent par textFromTokens, en forme OACI avec ses « DCT »
  const out = [];
  pts.forEach((p, i) => {
    if (i) {
      const a = pts[i - 1],
        key = `${String(a.id || '').toUpperCase()}>${String(p.id || '').toUpperCase()}`;
      if (between.has(key) && unchanged(a) && unchanged(p)) out.push(...between.get(key).map(keep => typeof keep === 'string' ? {
        keep
      } : keep));
      else if (p.via && /^[A-Z]{1,2}\d{1,4}[A-Z]?$/.test(String(p.via).toUpperCase())) out.push({
        keep: String(p.via).toUpperCase()
      });
    }
    out.push({
      pt: p
    });
  });
  return textFromTokens(out, {
    dct: true
  });
}

/** Niveau ou altitude d'un vol (voir l'en-tête) ; chaîne vide sans valeur. */
export function formatLevel(ft, transitionFt = 5000) {
  if (!Number.isFinite(+ft) || ft === null || ft === '') return '';
  const v = Math.round(+ft / 100) * 100;
  if (v >= (+transitionFt || 5000)) return `FL${String(v / 100).padStart(3, '0')}`;
  return `${String(v).replace(/\B(?=(\d{3})+(?!\d))/g, '\u202f')} ft`;
}
