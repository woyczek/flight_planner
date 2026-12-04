// V3 frame/lib (propriétaire : maps, Features SOG ; relu par V3 Frame) — l'ÉCRIVAIN UNIQUE d'une limite verticale à l'écran
// (SOG-0785, l'ergonome le 03/12/2026). Une limite s'écrit d'une seule façon dans toute la suite : « FL100 », « 2000 ft ASFC »,
// « 2000 ft AMSL » (la référence est toujours écrite), « 600 m AMSL » (l'unité publiée est gardée), « SFC », « UNL », « ? » (un
// plafond non publié) ; aucun séparateur de milliers. Un plancher et son plafond s'écrivent avec une flèche : « SFC → 2000 ft ASFC » (jamais la barre « | »).
// On corrige l'écran, jamais la base : la valeur lue reste celle d'AeroDB (lecture des hauteurs : modules/maps/lib/aero_symbols.js).
// Script classique sans dépendance (la Carte le charge avant ses scripts classiques render*.js, et ses bancs de test par une balise) :
// il pose window.SogVlimit ; un module ES le lit après `import '…/frame/lib/vlimit.js'`. Code pur : ni page, ni stockage.
(() => {
  'use strict';
  if (globalThis.SogVlimit) return;
  /** La référence publiée d'une hauteur, écrite : relative au sol → ASFC (AGL, SFC, GND le disent aussi), au-dessus de l'aérodrome
   *  → AAL, sinon au-dessus de la mer → AMSL (MSL ; un nombre nu du SIA est une altitude). */
  const REF = {
    AMSL: 'AMSL',
    MSL: 'AMSL',
    ASFC: 'ASFC',
    AGL: 'ASFC',
    SFC: 'ASFC',
    GND: 'ASFC',
    AAL: 'AAL'
  };
  /** Un niveau de vol en centaines de pieds, sur trois chiffres (« FL095 »). */
  const flOf = v => `FL${String(Math.round(+v)).padStart(3, '0')}`;

  /** Une limite de la base (une chaîne du SIA : « 1500 ft ASFC », « 800 ASFC », « FL 95 », « 2000 », « 300 M », « SFC », « UNL »…)
   *  écrite à l'écran ; upper : vrai (et lui seul) pour un plafond. SFC ou GND → « SFC » ; vide → « SFC » pour un plancher, « ? » pour un
   *  plafond : non publié, ce n'est pas la surface (SOG-0801, l'ergonome, 04/12 : « D 91 FLAT · SFC → SFC » pour une zone sans limites
   *  publiées) ; UNL ou FL999 → « UNL » ; un texte qu'elle ne sait pas lire est rendu tel quel
   *  (en capitales, espaces réduits, RAW signes au plus), jamais inventé. La lecture va jusqu'à la FIN du texte (V3 Frame, 03/12) :
   *  « 1000 FT ABOVE GND », « 3000 FT STD », « 1 000 FT AMSL » ne sont pas lus en entier, ils sont rendus tels quels — jamais une
   *  référence supposée. */
  const RAW = 40;
  /** SOG-0815 : la marque d'un niveau non lu, écrite ici une seule fois (un plafond vide, un niveau de voie non lu à côté d'un niveau
   *  lu) : jamais « SFC » ni « UNL », qui seraient des niveaux. */
  const UNREAD = '?';

  function limitText(v, upper) {
    const t = String(v ?? '').trim().toUpperCase().replace(/\s+/g, ' ');
    if (!t) return upper === true ? UNREAD : 'SFC';
    if (/^(SFC|GND)$/.test(t)) return 'SFC';
    if (/^(UNL|UNLTD|UNLIMITED)$/.test(t) || /^FL\s*999$/.test(t)) return 'UNL';
    let m = /^FL\s*(\d{1,3})$/.exec(t);
    if (m) return flOf(m[1]);
    // le nombre, son unité (pieds par défaut ; « M » mètres) et sa référence, rien d'autre jusqu'à la fin ; « 1500 MSL » : M n'est
    // pas l'unité (le retour en arrière de l'expression le lit en référence)
    m = /^(\d{1,6})\s*(FT|M)?\s*(AMSL|MSL|ASFC|AGL|AAL|SFC|GND)?$/.exec(t);
    if (m) return `${+m[1]} ${m[2] === 'M' ? 'm' : 'ft'} ${REF[m[3]] || 'AMSL'}`;
    return t.slice(0, RAW);
  }

  /** SOG-0815 : deux limites DÉJÀ écrites, jointes comme l'écrivain joint une paire (« FL065 → ? ») ; le séparateur n'est écrit qu'ici. */
  const joined = (lo, up) => `${lo} → ${up}`;

  /** Un plancher et son plafond : « SFC → 2000 ft ASFC ». */
  const pair = (lo, up) => joined(limitText(lo), limitText(up, true));

  /** Une borne déjà lue par le moteur de route (SOG-0779 : { kind: 'sfc' | 'ft' | 'fl' | 'col', value }) ; upper : vrai pour un
   *  plafond. ft → « 11000 ft », SANS référence : le moteur n'en connaît pas (AeroDB, 03/12 : aucun lecteur ne la garde, et le lecteur
   *  à flèches de l'Italie convertit aussi un « FL nnn » en pieds ; l'ergonome : jamais une référence supposée) ; fl → « FL240 » ;
   *  col (pieds d'une colonne, sans référence publiée) → le FL arrondi vers l'intérieur de la bande (un plafond vers le bas, un plancher vers le haut), 0 → « SFC » ; '' pour une borne absente ou hors des
   *  bornes (une valeur négative, un FL hors de 1 à 999, plus de 99 999 ft). */
  function boundText(b, upper) {
    const k = b && typeof b === 'object' ? b.kind : '',
      x = b && typeof b === 'object' ? b.value : NaN;
    if (k === 'sfc') return 'SFC';
    if (!Number.isFinite(x) || x < 0) return '';
    if (k === 'ft' && x <= 99999) return `${Math.round(x)} ft`;
    if (k === 'fl' && x >= 1 && x <= 999) return flOf(x);
    if (k === 'col' && x <= 99999) return x === 0 ? 'SFC' : flOf(upper ? Math.floor(x / 100) : Math.ceil(x / 100));
    return '';
  }

  globalThis.SogVlimit = Object.freeze({
    UNREAD,
    limitText,
    joined,
    pair,
    boundText
  });
})();
