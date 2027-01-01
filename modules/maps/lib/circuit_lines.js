// V3 maps — les lignes de la fiche pour les tours de piste lus sur la VAC (sorties de circuits.js pour le plafond I65, 31 déc. 2026) : la ligne des mains par piste
// (vacLine, SOG-0855 et le lot Codex des entrées) et le bloc des deux lectures, le tableau des mains et les tracés trouvés (circuitBlock, l'ergonome, 31 déc. 2026, LFRN).
// Pures : ce qu'elles lisent leur est donné (le verdict de circuits.js, ses aides) ; elles rendent du HTML échappé.
import {
  esc,
  tt
} from '../state.js';
import {
  TX
} from '../texts.js';
import {
  plural
} from '../../../frame/lib/plural.js';

/** La cote d'un tracé trouvé sur la carte, en un mot (l'ergonome, 19 déc. 2026) : « 1100 ft (1000) », l'altitude seule « 1100 ft », la hauteur seule « (1000 ft) » ; rien de lu : null. */
export const foundCote = t => t.altitudeFt && t.heightFt ? `${t.altitudeFt} ft (${t.heightFt})` : t.altitudeFt ? `${t.altitudeFt} ft` : t.heightFt ?
  `(${t.heightFt} ft)` : null;
/** La ligne de la VAC lue (SOG-0855) : chaque piste et sa main, « non lu » pour une piste que la lecture n'a pas trouvée ; « lecture en cours, à vérifier sur la VAC » tant que
 *  l'époque du lecteur n'est pas validée (`ok` faux), la ligne sans réserve quand elle l'est ; « Consultez la VAC. » quand une piste n'est pas lue. */
export function vacLine(rows, ok, kit = false) {
  // une piste dont une main au moins est lue sur une ligne d'hélicoptères (w.rotary) : chaque main dite seule, la famille sur la sienne — « 03 main gauche · main droite
  // (voilure tournante) » (l'ergonome, 19 déc. 2026 : les mots de la fiche suivent les deux flèches, la noire pour l'avion, la verte pour l'hélicoptère) ; la main préférée d'abord
  const hand = (w, h, i) => `${tt(h === 'MG' ? TX.circuitRwMg : TX.circuitRwMd, {
      r: i ? '' : w.runway
    }).trim()}${w.rotary.includes(h) ? ` (${tt(TX.circuitRotary)})` : ''}`,
    // les mains de la piste, de son verdict (vacCircuitsSanitize ne garde pas `hands` : le verdict les tient)
    hands = w => ({
      mg: ['MG'],
      md: ['MD'],
      'two-hands': ['MG', 'MD']
    } [w.verdict] || []),
    fam = w => (w.preferred ? [w.preferred, ...hands(w).filter(h => h !== w.preferred)] : hands(w)).map((h, i) => hand(w, h, i)).join(
      ' · ');
  // the entries read on the VAC (Codex lot, entryDetails): the types, then the cote, entries apart by « · » (« avion à moteur 1100 ft (1000) · ULM 800 ft (700) »)
  const entriesOf = ds => ds.map(d => [d.aircraftBasis === 'none' ? tt(TX.entryAircraftUnread) : d.aircraftTypes.map(t => tt(({
      glider: TX.traceGlider,
      helicopter: TX.circuitRotary,
      'powered-aircraft': TX.entryPowered,
      ultralight: TX.entryUltralight,
      towing: TX.entryTowing,
      jet: TX.entryJet,
      turboprop: TX.entryTurboprop,
      all: TX.entryAll
    })[t])).join(', '), foundCote(d)].filter(Boolean).join(' ')).filter((v, i, a) => a.indexOf(v) === i).join(' \u00b7 '),
    order = w => w.preferred ? [w.preferred, ...hands(w).filter(h => h !== w.preferred)] : hands(w);
  const baseLine = w => Array.isArray(w.rotary) && w.rotary.length && hands(w).length ? fam(w) : tt(w.verdict === 'mg' ? TX.circuitRwMg : w
    .verdict === 'md' ? TX.circuitRwMd : w.verdict === 'unread' ? TX
    .circuitRwUnread : w.preferred === 'MG' ?
    TX.circuitRwPrefMg : w.preferred === 'MD' ? TX.circuitRwPrefMd : TX.circuitRwBoth, {
      r: w.runway
    });
  // the form follows the content (the ergonomist, 29 Dec 2026): no entry read on any runway, the single line of SOG-0855, unchanged to the sign; as soon as ONE runway carries
  // entries, the head « Tour de piste (lecture en cours, à vérifier sur la VAC) » then ONE line per runway, ALL of them, a runway without entries saying only its hand
  // (« 14 non lu ») — never both forms on one card; « Consultez la VAC. » once, at the end, when a runway is not read
  // the lines of a runway (the ergonomist, 29 Dec 2026): the hand said ONCE — one hand, « 23 main droite : avion à moteur 1100 ft (1000) · ULM 800 ft (700) »; two hands,
  // ONE line per hand, the same grammar (« 23 main gauche : planeur 1500 ft (1400) », then « 23 main droite : avion à moteur 1100 ft (1000) », the preferred hand first
  // and the preference said on each line when it is read; a hand without entries says its hand only, « 05 main droite, possible »); an entry whose hand is not one of the runway's on « 23 : … » (vacCircuitsSanitize keeps none today: the guard of the form)
  const entryLine = (r, ds) => tt(TX.circuitRwEntries, {
      r,
      e: entriesOf(ds)
    }),
    rwLines = w => {
      const ds = w.entryDetails || [],
        hs = order(w),
        stray = ds.filter(d => !hs.includes(d.hand));
      if (!ds.length) return [baseLine(w)];
      // the preference read stays on the line of each hand (« 23 main gauche, de préférence », « 23 main droite, possible »): an order alone is not read
      const head = h => w.preferred ? tt(h === w.preferred ? TX.circuitHandPref : TX.circuitHandPoss, {
          h: hand(w, h, 0)
        }) : hand(w, h, 0),
        own = hs.length === 1 ? [ds.some(d => d.hand === hs[0]) ? entryLine(baseLine(w), ds.filter(d => d.hand === hs[0])) : baseLine(w)] :
        hs
        .map(h => ds.some(d => d.hand === h) ? entryLine(head(h), ds.filter(d => d.hand === h)) : head(h));
      return stray.length ? [...own, entryLine(w.runway, stray)] : own;
    },
    lines = rows.flatMap(rwLines);
  // the words of a runway, for the block of the aerodrome sheet (circuitBlock): the same grammar, never a second one
  if (kit) return {
    order,
    rwLines,
    baseLine,
    entryLine,
    entriesOf
  };
  const check = rows.some(w => w.verdict === 'unread') ? ` ${tt(TX.circuitVacCheck)}` : '';
  if (!rows.some(w => (w.entryDetails || []).length)) {
    const line = tt(ok ? TX.circuitVacLineOk : TX.circuitVacLine, {
      l: rows.map(baseLine).join(' \u00b7 ')
    });
    return `<p class="mp-vfr-circ" data-circuit="vac">${esc(check ? `${line}.${check}` : line)}</p>`;
  }
  if (check) lines.push(`${lines.pop()}.${check}`);
  return `<p class="mp-vfr-circ" data-circuit="vac"><span class="mp-vfr-cl">${esc(tt(ok ? TX.circuitVacHeadOk : TX.circuitVacHead))}</span>\n${lines.map(l =>
    `<span class="mp-vfr-cl">${esc(l)}</span>`).join('\n')}</p>`;
}

/** Le bloc des tours de piste de la fiche (l'utilisateur, 31 déc. 2026, LFRN : « illisible » ; l'ergonome, le même jour) : les DEUX lectures de la VAC, le tableau des mains
 *  (vacCircuits, V.allVac) et les tracés trouvés (vacFound, V.found), dites ensemble. Le titre (le plus faible état : un tracé trouvé est toujours à vérifier) ; une ligne par
 *  piste LUE, dans l'ordre des numéros, avec les mots de vacLine (kit) ; une piste est lue quand l'un des deux lecteurs la lit : la main du tableau, sinon la main ou la cote
 *  d'un tracé à UNE piste (un tracé à plusieurs pistes ne dit pas à laquelle va sa main : sa propre ligne, après) ; deux mains contraires, « {r} main : deux lectures
 *  différentes », jamais un choix. La cote d'un tracé, sans catégorie, s'ajoute à la ligne de sa main, une fois (pas si le tableau a déjà la même) ; deux cotes ne se jugent
 *  pas. Puis « Sans piste lue : {cotes} », « Non lu : {pistes}. », les comptes (itinéraires, départs, arrivées). « Consultez la VAC. » UNE fois, au bout de la dernière
 *  ligne qui en a besoin (« Non lu », sinon des mains contraires, sinon une cote impossible). Des cotes par type (coteMulti) : aucun nombre, la ligne d'altitude le dit.
 *  V : circuitVerdict ; lang ; url() : l'adresse de la VAC (le lien de « Consultez la VAC ») ; icao ; signHtml de circuits.js (jamais importé d'ici : pas de boucle). */
export function circuitBlock(V, {
  lang,
  url: vacUrl,
  icao,
  signHtml,
  doubts = () => []
}) {
  const
    rows = V.allVac.length ? V.allVac : V.vac,
    kit = vacLine(rows, V.validated, true),
    HAND = {
      left: 'MG',
      right: 'MD'
    },
    HANDS = {
      mg: ['MG'],
      md: ['MD'],
      'two-hands': ['MG', 'MD']
    },
    byNum = (a, b) => parseInt(a, 10) - parseInt(b, 10) || a.localeCompare(b),
    rwHand = (h, r) => tt(h === 'MG' ? TX.circuitRwMg : TX.circuitRwMd, {
      r
    }),
    withCotes = (head, cs) => cs.length ? tt(TX.circuitRwEntries, {
      r: head,
      e: cs.join(' \u00b7 ')
    }) : head,
    cotesOf = ts => [...new Set(ts.map(foundCote).filter(Boolean))],
    route = t => t.nature === 'report_route' || t.nature === 'helicopter_route',
    // a track with a role read and NO hand is a departure or an arrival (a count: AeroDB serves no nature of its own for them); with a hand, a circuit of its runway
    phased = t => !route(t) && !!t.phase && !t.hand,
    found = V.found.slice(0, 16),
    circ = found.filter(t => !route(t) && !phased(t)),
    one = new Map(),
    lines = [];
  for (const t of circ.filter(t => t.runways.length === 1)) one.set(t.runways[0], [...(one.get(t.runways[0]) || []), t]);
  const push = (text, ts = [], kind = 'rw', need = ts.some(t => t.coteBad)) => lines.push({
      text,
      ts,
      kind,
      need
    }),
    table = new Map(rows.map(w => [w.runway, w])),
    unread = [];
  for (const id of [...new Set([...rows.map(w => w.runway), ...one.keys()])].sort(byNum)) {
    const w = table.get(id),
      ts = one.get(id) || [],
      th = HANDS[w?.verdict] || [],
      fh = [...new Set(ts.map(t => HAND[t.hand]).filter(Boolean))];
    if (!th.length && !fh.length && !cotesOf(ts).length) {
      unread.push(id);
      continue;
    }
    // a helicopter track is compared with the hands the table read for helicopters only; none read: its own line (its sign says the type), never a contradiction
    const rot = ts.filter(t => t.family === 'rotary'),
      rh = Array.isArray(w?.rotary) ? w.rotary : [],
      apart = th.length && !rh.length ? rot.filter(t => HAND[t.hand] && !th.includes(HAND[t.hand])) : [],
      mine0 = ts.filter(t => !apart.includes(t)),
      clash = mine0.some(t => HAND[t.hand] && !(t.family === 'rotary' && rh.length ? rh : th).includes(HAND[t.hand]));
    if (th.length && clash) {
      push(tt(TX.circuitBlockTwo, {
        r: id
      }), ts, 'two', true);
      continue;
    }
    if (th.length) {
      // the table's lines (one per hand), the cote of each track added to the line of ITS hand (a track without hand: the first line), unless the table has it
      const ls = kit.rwLines(w),
        hs = kit.order(w),
        known = (w.entryDetails || []).map(foundCote).filter(Boolean),
        at = t => hs.length > 1 && HAND[t.hand] ? Math.max(0, hs.indexOf(HAND[t.hand])) : 0;
      ls.forEach((l, i) => {
        const mine = mine0.filter(t => at(t) === i && i < hs.length),
          add = cotesOf(mine).filter(c => !known.includes(c)),
          h = hs.length === 1 ? hs[0] : hs[i],
          has = (w.entryDetails || []).some(d => d.hand === h);
        push(!add.length ? l : has ? `${l} \u00b7 ${add.join(' \u00b7 ')}` : withCotes(l, add), mine);
      });
      for (const h of ['MG', 'MD'].filter(h => apart.some(t => HAND[t.hand] === h))) {
        const them = apart.filter(t => HAND[t.hand] === h);
        push(withCotes(rwHand(h, id), cotesOf(them)), them);
      }
      continue;
    }
    // read by the tracks alone: one line per hand read (the grammar of the table), the tracks without hand on « {r} : cote »
    for (const h of ['MG', 'MD'].filter(h => fh.includes(h))) {
      const mine = ts.filter(t => HAND[t.hand] === h);
      push(withCotes(rwHand(h, id), cotesOf(mine)), mine);
    }
    const bare = ts.filter(t => !HAND[t.hand]);
    if (cotesOf(bare).length || !fh.length) push(withCotes(id, cotesOf(bare)), bare);
  }
  // the tracks of SEVERAL runways: their own line each, after the runways, « 10, 28 main droite : 1100 ft (1000) » (the same line said once); nothing read but their
  // runways: drawn on the Map, nothing written
  const many = new Map();
  for (const t of circ.filter(t => t.runways.length > 1)) {
    const r = t.runways.join(', '),
      h = HAND[t.hand];
    if (!h && !foundCote(t) && !t.coteBad) continue;
    const text = withCotes(h ? rwHand(h, r) : r, cotesOf([t]));
    many.set(text, [...(many.get(text) || []), t]);
  }
  for (const [text, ts] of many) push(text, ts, 'many');
  const none = circ.filter(t => !t.runways.length),
    nc = cotesOf(none);
  if (nc.length) push(tt(TX.circuitBlockNoRwy, {
    c: nc.join(' \u00b7 ')
  }), none, 'norwy'); // the signs of their types, all of them (a track that reads only its type says it here, never on a line of its own)
  if (unread.length) push(tt(TX.circuitBlockUnread, {
    r: unread.join(', ')
  }), [], 'unread', true);
  // the counts, joined by « · », singular and plural written whole (frame/lib/plural.js)
  const count = (n, key) => n ? tt(plural(lang, n, key), {
      n
    }) : '',
    counts = [count(found.filter(t => t.nature === 'report_route').length, TX.circuitBlockRoutes), count(found.filter(t => t.nature ===
      'helicopter_route').length, TX.circuitBlockHelis), count(found.filter(t => phased(t) && t.phase ===
      'departure').length, TX.circuitBlockDeps), count(found.filter(t => phased(t) && t.phase === 'arrival').length, TX.circuitBlockArrs)]
    .filter(Boolean).join(' \u00b7 ');
  if (counts) push(counts, [], 'counts', false);
  // « Consultez la VAC. » once: the last line that needs it; an impossible cote said on no line (a track of no runway, no cote): the last line of a runway
  const bad = found.some(t => t.coteBad) && !lines.some(l => l.need);
  let at = lines.map(l => l.need).lastIndexOf(true);
  if (bad) at = lines.map(l => l.kind === 'rw' || l.kind === 'many').lastIndexOf(true);
  const url = at >= 0 ? vacUrl() : null,
    check = tt(TX.circuitVacCheck),
    vac = url ?
    `<a class="mp-fl-open" href="${esc(url)}" data-icao="${esc(icao)}" data-circuit-open target="_blank" rel="noopener noreferrer">${esc(check.replace(/\.$/, ''))}</a>.` :
    esc(check),
    head = tt(found.length || !V.validated ? TX.circuitBlockHead : TX.circuitBlockHeadOk);
  return `<p class="mp-vfr-circ" data-circuit="vac" data-circuit-block><span class="mp-vfr-cl">${esc(head)}</span>${lines.map((l, i) => {
    const sign = [...new Set(l.ts.map(t => t.sign).filter(Boolean))].map(n => signHtml(n)).join(' '); // never map(signHtml): its index would turn the sign
    return `\n<span class="mp-vfr-cl" data-circuit-line="${l.kind}">${esc(l.text)}${i === at ? `${/\.$/.test(l.text) ? '' : '.'} ${vac}` : ''}${sign ? ` ${sign}` : ''}</span>`;
  }).join('')}${doubts().map(d => `\n${d}`).join('')}</p>`;
}
