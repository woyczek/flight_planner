// V3 frame — le lecteur CSV commun (SOG-0521 (2)) : UN seul lecteur de fichiers texte à colonnes pour les modules (journaux Fuel
// Phase Monitor de X-Plane, mesures de carburant, …), en JavaScript pur : ni DOM, ni stockage, ni réseau (sauf `readTextFile`, qui
// lit un `File` du navigateur). Le texte est une entrée NON FIABLE : tout est borné et une erreur nette sort au premier dépassement.
//
// API :
//   parseCsv(text, { maxText, maxRows, maxCols, delimiters }) → { records, delimiter } : les enregistrements du texte, chacun un
//     tableau de cellules (chaînes), les lignes vides écartées ; la première ligne (l'en-tête) est un enregistrement comme un autre.
//     - le séparateur est DÉTECTÉ sur la première ligne parmi `delimiters` (par défaut « , » tabulation « ; »), hors guillemets : le
//       plus fréquent l'emporte, « , » en cas d'égalité ou d'absence ; `delimiter` (option) le force ;
//     - le BOM d'UTF-8 est retiré ; fin de ligne LF, CR LF ou CR seul ; guillemets doublés « "" » dans une cellule entre guillemets ;
//       un saut de ligne entre guillemets reste dans la cellule ;
//     - bornes : `maxText` caractères (64 Mo), `maxRows` enregistrements (500 000), `maxCols` cellules de la première ligne (200) ;
//     - lève une `Error` dont `.code` dit la cause : 'too-large', 'too-long', 'too-many-columns', 'unclosed-quote', 'empty'.
//   readTextFile(file, { max }) → Promise<string> : le texte d'un fichier choisi sur l'appareil ; `.gz` décompressé dans la page
//     (DecompressionStream) ; `max` octets au plus POUR LE FICHIER et pour le texte décompressé, mesuré pendant la lecture (un petit
//     .gz qui gonfle est coupé au plafond, jamais lu en entier) ; lève 'too-large', 'gzip-unsupported' ou 'not-a-file'.
//   LIMITS → { maxText, maxRows, maxCols } : les bornes par défaut.

export const LIMITS = Object.freeze({
  maxText: 64 * 1024 * 1024,
  maxRows: 500000,
  maxCols: 200
});

const fail = (code, message = code) => Object.assign(new Error(message), {
  code
});

/** Le séparateur d'une première ligne : le plus fréquent hors guillemets (« , » par défaut et en cas d'égalité). */
function detect(text, delimiters) {
  const counts = new Map(delimiters.map(d => [d, 0]));
  let quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === '"') quoted = !quoted;
    else if (!quoted && (c === '\n' || c === '\r')) break;
    else if (!quoted && counts.has(c)) counts.set(c, counts.get(c) + 1);
  }
  let best = delimiters[0];
  for (const d of delimiters)
    if (counts.get(d) > counts.get(best)) best = d;
  return best;
}

/** Les enregistrements d'un texte (voir l'en-tête). */
export function parseCsv(text, {
  maxText = LIMITS.maxText,
  maxRows = LIMITS.maxRows,
  maxCols = LIMITS.maxCols,
  delimiters = [',', '\t', ';'],
  delimiter
} = {}) {
  text = String(text ?? '');
  if (text.length > maxText) throw fail('too-large', 'file too large');
  if (text.charCodeAt(0) === 0xFEFF) text = text.slice(1);
  const sep = delimiter || detect(text, delimiters),
    records = [];
  let record = [],
    cell = '',
    quoted = false;
  const endRecord = () => {
    record.push(cell);
    cell = '';
    if (record.some(x => x.trim() !== '')) {
      if (!records.length && record.length > maxCols) throw fail('too-many-columns', 'too many columns');
      records.push(record);
      if (records.length > maxRows) throw fail('too-long', 'too many rows');
    }
    record = [];
  };
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === '"' && quoted && text[i + 1] === '"') {
      cell += '"';
      i++;
    } else if (c === '"') quoted = !quoted;
    else if (c === sep && !quoted) {
      record.push(cell);
      cell = '';
    } else if ((c === '\n' || c === '\r') && !quoted) {
      if (c === '\r' && text[i + 1] === '\n') i++;
      endRecord();
    } else cell += c;
  }
  if (quoted) throw fail('unclosed-quote', 'unclosed quote: the file is incomplete');
  if (cell !== '' || record.length) endRecord();
  if (!records.length) throw fail('empty', 'empty file');
  return {
    records,
    delimiter: sep
  };
}

/** Le texte d'un fichier choisi, .gz décompressé, plafonné pendant la lecture (voir l'en-tête). */
export async function readTextFile(file, {
  max = LIMITS.maxText
} = {}) {
  if (!file || typeof file.size !== 'number') throw fail('not-a-file', 'not a file');
  if (file.size > max) throw fail('too-large', 'file too large');
  if (!/\.gz$/i.test(file.name || '')) return file.text();
  if (typeof DecompressionStream !== 'function') throw fail('gzip-unsupported', 'gzip unsupported');
  let seen = 0,
    swollen = false;
  const cap = new TransformStream({
    transform(chunk, controller) {
      seen += chunk.byteLength;
      if (seen > max) {
        swollen = true;
        controller.error(fail('too-large', 'file too large once decompressed'));
      } else controller.enqueue(chunk);
    }
  });
  try {
    return await new Response(file.stream().pipeThrough(new DecompressionStream('gzip')).pipeThrough(cap)).text();
  } catch (e) {
    // the stream gives back its own error (« Failed to fetch » in Response): the cause is said by the flag
    throw swollen ? fail('too-large', 'file too large once decompressed') : e;
  }
}
