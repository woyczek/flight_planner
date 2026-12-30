// V3 aircraft — the tracks of the fleet on the map of « État des aéronefs » (SOG-0993): those the pilots KEPT with their mission
// reports, for the aircraft of the open company only, in the view of My flights (flightlog/tracks_view.js: the same selector, the
// same altitude colours, plan and tilted view, list and profile). Nothing is read or written here: the reports are those the state of
// the aircraft was computed from (st.reports), their track the one of the closed reader (flightlog/model.js fromReport).
//   fleetKept(flights, { regs, airline, personal, me }) → the entries of stats/tracks.js keptTracks
//   createFleetTracks(ctx, { alive }) → { overlay, attach(root, st), stop() }: overlay to give to the map (fleet_state_view.js),
//     attach(root, st) after each drawing of the screen
import {
  createTracks,
  TRK_STYLE
} from '../flightlog/tracks_view.js';
import {
  flightsByReg
} from './fleet_state.js';
import {
  normReg
} from './registry_read.js';
import {
  TX as COSTS
} from './costs_view.js';

/** The kept tracks the open company may show: the reports on an aircraft of its fleet (regs), counted as its state counts them
 *  (flightsByReg: never another company's; in « Personnel », only mine), and never a personal report in a company. */
export function fleetKept(flights, {
  regs = [],
  airline = '',
  personal = false,
  me = ''
} = {}) {
  const fleet = new Set(regs),
    // only the reports that hold a track, BEFORE one line per flight: of two crew members' reports, the one with the track
    held = (Array.isArray(flights) ? flights : []).filter(f => f?.measured?.track && f.measured.flightId && fleet.has(normReg(f.reg)) && (
      personal || f.airlineKind !== 'perso')),
    out = [];
  for (const list of flightsByReg(held, {
      airline,
      personal,
      me
    }).values())
    for (const f of list) {
      const m = f.measured,
        ms = Date.parse(m.endUtc) - Date.parse(m.startUtc);
      out.push({
        flightId: m.flightId,
        registration: f.reg,
        icao: f.type,
        by: f.by,
        startUtc: m.startUtc || f.date,
        endUtc: m.endUtc,
        minutes: ms > 0 ? ms / 60000 : f.block,
        track: m.track
      });
    }
  return out;
}

export function createFleetTracks(ctx, {
  alive = () => true
} = {}) {
  const view = createTracks(ctx, {
    alive,
    kept: true
  });
  let last = null; // the state loaded: a redraw of the screen (a search being typed) computes nothing again
  return {
    overlay: view.overlay,
    attach(root, st) {
      if (st?.reports && st !== last) {
        last = st;
        const regs = st.rows.map(r => r.key),
          // a report that cannot be read is never silent: of an aircraft of the fleet, or of one that cannot be told
          n = (st.reports.bad || []).filter(r => !r || regs.includes(normReg(r))).length;
        view.load(fleetKept(st.reports.flights, {
          ...st.reports,
          regs
        }), n ? `${n === 1 ? ctx.t(COSTS.unread1) : ctx.t(COSTS.unreadN, { n })}.` : '');
      }
      view.attach(root, st);
    },
    stop: view.stop
  };
}

/** The style of the view, added by the host to its <style>. */
export const FLEET_TRACKS_STYLE = TRK_STYLE;
