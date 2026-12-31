// Prototype (route helper): its checks, on the INVENTED base only. A simulated pilot types letters and takes lines of the list,
// then the text obtained is read again by the reader of the suite. Run by aide_route_bench.html (and by Node).
// API: runChecks() -> [{ name, ok, got }]

import {
  routeModel,
  flightRules
} from '../../../frame/lib/route_model.js';
import {
  inventedBase,
  poolAround,
  townsNamed,
  withNamed
} from './aide_route_base.js';
import {
  contextAt,
  envOf,
  rowsFor,
  applyRow,
  halfRead,
  holesOf,
  sayGroup,
  pointNames,
  sayNamed,
  unquote,
  closedNames,
  glueSlash
} from './aide_route_complete.js';

const DEP = 'LFXC',
  ARR = 'LFXD';

/** A field with its cursor, and the list the page would show there. */
function pilot(base) {
  const s = {
    text: '',
    caret: 0,
    end: 0,
    mode: null,
    view: null,
    ctx: null
  };
  const look = async () => {
    s.ctx = contextAt(s.text, s.caret, s.end);
    const dep = s.text.startsWith(DEP) && s.ctx.start > 0 ? DEP : '',
      env = await envOf(s.ctx, base, {
        dep
      }),
      around = await poolAround(base, env.here),
      q = unquote(s.ctx.prefix),
      found = s.ctx.quoted && q.length >= 2 ? await withNamed(base, around, q) : around,
      pool = q.length >= (s.ctx.quoted ? 2 : 3) && !/\d/.test(q) ? {
        ...found,
        towns: await townsNamed(base, q, env.here)
      } : found;
    if (s.mode && s.mode.start !== s.ctx.start) s.mode = null;
    s.view = rowsFor(s.ctx, env, pool, s.mode, 2);
    return s.view;
  };
  const put = out => {
    s.mode = out.mode;
    if (out.caret === null) return;
    Object.assign(s, {
      text: out.text,
      caret: out.caret,
      end: out.end
    });
  };
  return {
    s,
    look,
    async type(letters) {
      for (const c of letters) {
        s.text = s.text.slice(0, s.caret) + c + s.text.slice(s.end);
        s.caret = s.end = s.caret + 1;
      }
      return look();
    },
    /** Takes the line named `main`; without a name, the line Enter would take. */
    async take(main) {
      await look();
      const row = main === undefined ? s.view.rows[s.view.first] : s.view.rows.find(r => r.main === main);
      if (!row) throw new Error(`no line « ${main} » in: ${s.view.rows.map(r => r.main).join(' | ')} (text: ${s.text})`);
      put(applyRow(s.text, s.ctx, row));
      return look();
    },
    set(text, caret = text.length) {
      Object.assign(s, {
        text,
        caret,
        end: caret,
        mode: null
      });
    },
    tpl(text) {
      const h = holesOf(text)[0];
      Object.assign(s, {
        text,
        caret: h.start,
        end: h.end,
        mode: null
      });
    }
  };
}

export async function runChecks() {
  const base = inventedBase(),
    rows = [],
    ck = (name, ok, got = '') => rows.push({
      name,
      ok: !!ok,
      got: String(got)
    }),
    read = async text => {
        const m = await routeModel(text, {
          dep: DEP,
          arr: ARR,
          base
        });
        return {
          m,
          letter: flightRules(m.reading.rules, {
            dep: DEP,
            arr: ARR
          })?.letter,
          clean: !m.reading.notUnderstood.length && !m.unresolved.length && !m.badAirways.length && !halfRead(text, {
            dep: DEP,
            arr: ARR
          }).length
        };
      },
      mains = v => v.rows.map(r => r.main);
  const run = async (name, fn) => {
    try {
      await fn();
    } catch (e) {
      ck(name, false, e.message);
    }
  };

  await run('a Z flight written by the list', async () => {
    const p = pilot(base);
    await p.type('LFXC');
    await p.take();
    await p.take('Vitesse et niveau');
    await p.take('N0120');
    await p.take('N0120VFR');
    await p.type('VALP');
    await p.take();
    await p.take('IFR + vitesse et niveau');
    await p.take('N0140');
    await p.take('N0140F080');
    await p.type('X1');
    await p.take('X10');
    const exits = p.s.view;
    ck('after an airway, its exits in the order of the airway', mains(exits).join(' ') === 'ROCHE BELUN CEDRA TILAC', mains(exits));
    await p.take('BELUN');
    await p.take('XTO + radiale et distance');
    await p.take('XTO090');
    await p.type('01');
    await p.take('XTO090015');
    await p.type('CED');
    await p.take();
    await p.take('/ vitesse et niveau');
    await p.take('N0140');
    await p.type('F1');
    await p.take('N0140F100');
    await p.type('LFXD');
    await p.take();
    const text = p.s.text.trim(),
      r = await read(text);
    ck('Z flight: the text written', text ===
      'LFXC N0120VFR VALPE/N0140F080 IFR X10 BELUN XTO090015 CEDRA/N0140F100 LFXD', text);
    ck('Z flight: letter Z, every word understood', r.letter === 'Z' && r.clean, `${r.letter} ${r.m.reading.notUnderstood}`);
    ck('Z flight: the radial point is read, not placed', r.m.reading.unplaced.join() === 'XTO090015', r.m.reading.unplaced);
  });

  await run('a Y flight written from the template', async () => {
    const p = pilot(base);
    p.tpl('‹départ› ‹vitesse› ‹point› ‹point› VFR ‹arrivée›');
    await p.type('');
    await p.take('LFXC');
    ck('template: the speed hole is selected after the departure', p.s.text.slice(p.s.caret, p.s.end) === '‹vitesse›', p.s.text);
    await p.take('N0250');
    await p.take('N0250F090');
    ck('template: then the first point', p.s.text.slice(p.s.caret, p.s.end) === '‹point›', p.s.text);
    await p.type('ROC');
    await p.take();
    await p.type('BEL');
    await p.take('BELUN');
    await p.take('Terrain d’arrivée');
    await p.take('LFXD');
    const text = p.s.text.trim(),
      r = await read(text);
    ck('Y flight: the text written', text === 'LFXC N0250F090 ROCHE BELUN VFR LFXD', text);
    ck('Y flight: letter Y, every word understood', r.letter === 'Y' && r.clean, r.letter);
  });

  await run('the Z template to the end', async () => {
    const p = pilot(base);
    p.tpl('LFXC ‹vitesse-à-vue› ‹point›/‹vitesse› IFR ‹point› LFXD');
    await p.take('N0100VFR');
    await p.type('VAL');
    await p.take('VALON');
    await p.take('N0140');
    await p.take('N0140F070');
    await p.take('X20');
    await p.take('MIRAB');
    const text = p.s.text.trim(),
      r = await read(text);
    ck('Z template: the text written', text === 'LFXC N0100VFR VALON/N0140F070 IFR X20 MIRAB LFXD', p.s.text);
    ck('Z template: letter Z, every word understood', r.letter === 'Z' && r.clean, r.letter);
  });

  await run('a hole removed', async () => {
    const p = pilot(base);
    p.tpl('LFXC ‹point› ‹point› VFR LFXD');
    await p.type('ROC');
    await p.take();
    await p.take('Retirer ce trou');
    ck('the unused hole is removed, the rest untouched', p.s.text === 'LFXC ROCHE VFR LFXD', p.s.text);
  });

  await run('the example of the help', async () => {
    const r = await read('LFXC N0120VFR VALPE/N0140F080 IFR X10 BELUN LFXD');
    ck('the example of the help reads as a Z flight, without a word left', r.letter === 'Z' && r.clean, r.m.reading.notUnderstood);
  });

  await run('a reporting point written as coordinates keeps its name', async () => {
    const names = await pointNames(base, 'LFXC 4443N00126E VFR 4512N00234E LFXD'),
      line = sayNamed('VFR jusqu’à 4443N00126E, puis 4512N00234E', names);
    ck('the name is said after its coordinates, and only there', line === 'VFR jusqu’à 4443N00126E (Lac Bleu), puis 4512N00234E',
      line);
    ck('…also with a group on the point', sayNamed('4443N00126E/N0120F050', names) === '4443N00126E/N0120F050 (Lac Bleu)');
  });

  await run('the list', async () => {
    const p = pilot(base);
    p.set('LFXC ');
    const near = await p.type('VAL');
    ck('letters typed: identifiers first, the nearest first, then names', mains(near).join(' ') === 'VALPE VALON VALUR LFXD', mains(
      near));
    ck('each line says a bearing and a distance', /^\d{3}° · [\d,]+ NM$/.test(near.rows[0].where), near.rows[0].where);
    p.set('LFXC ');
    const vrp = await p.type('lac');
    ck('a reporting point is found by its name and written as coordinates', vrp.rows[0].main === 'XC-E' && /^4443N00126E$/.test(vrp
      .rows[
        0].insert), `${vrp.rows[0].main} ${vrp.rows[0].insert}`);
    await p.take('XC-E');
    const r = await read(`${p.s.text.trim()} LFXD`);
    ck('…and the reader takes it', r.clean && r.m.points.length === 3, r.m.reading.notUnderstood);
    p.set('LFXC ');
    const none = await p.look();
    ck('nothing typed: Enter takes nothing', none.first === -1, none.first);
    for (const [text, why] of [
        ['LFXC N0140', 'a speed written in full'],
        ['LFXC ROCHE/N0140', 'a speed written in full after a point'],
        ['LFXC XBA045', 'a radial without distance']
      ]) {
      p.set(text);
      const v = await p.look();
      ck(`${why}: lines offered, none highlighted`, v.rows.length > 0 && v.first === -1, v.first);
    }
    for (const text of ['LFXC N01', 'LFXC N0140F', 'LFXC XBA04502']) {
      p.set(text);
      const v = await p.look();
      ck(`« ${text} »: a sign of the next part typed, a line is highlighted`, v.first >= 0, v.first);
    }
    p.set('LFXC ROCHE ');
    const after = await p.look();
    ck('after a point: the airway that passes there, both rule changes', ['X10', 'VFR', 'IFR seul'].every(x => mains(after)
        .includes(x)),
      mains(after));
    p.set('LFXC N0120VFR ROCHE ');
    const vfr = await p.look();
    ck('flying at sight: « IFR » offered, not « VFR »', mains(vfr).includes('IFR + vitesse et niveau') && !mains(vfr).includes(
        'VFR'),
      mains(vfr));
    p.set('LFXC XBA045020');
    const rad = await p.look();
    ck('six digits: the radial point, where it falls', rad.rows[0]?.place && Math.abs(rad.rows[0].place.lat - 45.15) < .03, JSON
      .stringify(rad.rows[0]?.place));
    p.set('LFXC ROCHE/N0140VFR');
    const vfrGroup = await p.look();
    ck('no « VFR » level proposed on a point', !mains(vfrGroup).some(x => x.endsWith('VFR')), mains(vfrGroup));
    ck('a « VFR » glued to a point is said', halfRead('LFXC ROCHE/N0140VFR LFXD', {
      dep: DEP,
      arr: ARR
    })[0]?.why === 'vfr');
    ck('a runway after the departure is not flagged', !halfRead('LFXC/07 ROCHE LFXD', {
      dep: DEP,
      arr: ARR
    }).length);
    ck('a group said in words', sayGroup('N0120A045') === '120 kt, altitude 4\u202f500 ft', sayGroup('N0120A045'));
    p.set('LFXC ROCHE/N0140F080 LFXD', 8);
    await p.look();
    await p.take('ROLUX').catch(() => {});
    ck('a point rewritten keeps its group', /^LFXC \S+\/N0140F080 LFXD$/.test(p.s.text), p.s.text);
    p.set("'pont");
    const named = await p.look();
    ck('a quoted name: reporting points and towns of that name', ['Pont-Brume', 'XC-N'].every(x => mains(named).includes(x)), mains(
      named));
    p.set("'xba");
    ck('a quoted code: the beacon first', mains(await p.look())[0] === 'XBA', mains(p.s.view));
    p.set('"Lac des So');
    const spaced = await p.look();
    ck('a quoted name keeps its spaces and finds the hyphens', p.s.ctx.quoted && mains(spaced)[0] === 'Lac-des-Songes', mains(
      spaced));
    await p.take('Lac-des-Songes');
    ck('a town is written as coordinates, in the place of the quoted name', p.s.text.trim() === '4506N00221E', p.s.text);
    ck('after a departure given by coordinates, a speed is offered', mains(await p.look()).includes('Vitesse et niveau'), mains(p.s
      .view));
    ck('an apostrophe inside a single-quoted name does not close it', contextAt("'L'Aig", 6).prefix === "'L'AIG");
    ck('closed quoted names are found, an open one is not', closedNames(`LFXC 'Pont Br' N0120 "Lac" 'Po`).map(n => n.word).join('|') ===
      `'Pont Br'|"Lac"`);
    p.set('LFXC ');
    await p.type('ROCH');
    const out = applyRow(p.s.text, p.s.ctx, p.s.view.rows[p.s.view.first]),
      typed = `${out.text.slice(0, out.caret)}/${out.text.slice(out.end)}`;
    ck('a « / » typed after a line taken stands against the point', glueSlash(out, typed)?.text === 'LFXC ROCHE/', glueSlash(out,
      typed)?.text);
    ck('…so does a whole group put in at once', glueSlash(out, `${out.text.slice(0, out.caret)}/N0140F080${out.text.slice(out.end)}`)
      ?.text === 'LFXC ROCHE/N0140F080');
    ck('another sign typed there is left alone', !glueSlash(out, `${out.text}A`));
    const hole = {
      text: 'LFXC ROCHE ‹point› LFXD',
      caret: 11,
      end: 18,
      after: 10
    };
    ck('…and a hole that followed stays', glueSlash(hole, 'LFXC ROCHE / LFXD')?.text === 'LFXC ROCHE/ ‹point› LFXD', glueSlash(hole,
      'LFXC ROCHE / LFXD')?.text);
    const before = contextAt('LFXC ‹arrivée›', 5);
    ck('the cursor before a hole writes a new word there', !before.hole && !before.word, JSON.stringify(before.hole));
  });
  return rows;
}
