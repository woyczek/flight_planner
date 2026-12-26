r"""The real trial of the MSFS reading: a script the USER runs himself, never run by us.

    python simulators\msfs\trial_read.py --minutes 15 --out <a folder outside the repository>

It opens the SimConnect pipe (protocol 5, then 4 if 5 is refused), feeds MsfsReader and the recorder once a second, prints a `progress` line every 30 s and ONE `summary`
line at the end, made of key=value tokens that are CLOSED codes and counts only (end on the summary only, connected, protocol, ticks, positions, windows, journal, phases, icao, sim_time and sim_rate
(accepted|refused|unknown), sim_time_span, sim_rate_values, none_fields, status), never a path nor a free text. Read-only towards the simulator: nothing but the setup requests of pipe_transport is ever sent (no SetData, no event). Refuses an
--out inside the repository or inside a folder named `data` (exit 2). The script DOES write the trial journal (the recorder's CSV, `journal=written|none`) into --out and nowhere else. Exit 0 if it connected and read at least one position, else 1. Ctrl+C ends the run cleanly: the recorder is shut down (the open window is written), the transport is closed and the summary is printed with `end=ctrl-c` (`end=time` when the minutes ran out), the exit code being the same rule.

The pipe transport is NOT proven against the real simulator (see the caveats at the head of pipe_transport.py): this run is that proof."""
import argparse
import collections
import csv
import io
import os
import sys
import time

if __package__ in (None, ''):          # run as a script: the repository root on the path so that `simulators.msfs` imports
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from simulators.msfs import fpm_recorder, reader, transport  # noqa: E402
from simulators.msfs.pipe_transport import PipeTransport  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROTOCOLS = (5, 4)


def check_out(out):
    """None if the folder is acceptable, else a closed code: out-in-repository, out-in-data."""
    path = os.path.normcase(os.path.realpath(os.path.abspath(str(out))))
    root = os.path.normcase(os.path.realpath(ROOT))
    if any(part.lower() == 'data' for part in path.replace('\\', '/').split('/')):
        return 'out-in-data'              # first: a data/ folder of the repository is named for what it is
    if path == root or path.startswith(root + os.sep):
        return 'out-in-repository'
    return None


class _Tap(transport.Transport):
    """Wraps a transport and remembers what it gave (the last snapshot, whether SIMULATION TIME was ever read)."""
    name = 'tap'

    def __init__(self, inner, seen=None):
        self.inner, self.last = inner, None
        self.seen = seen if seen is not None else {'times': [], 'rates': set()}      # shared across protocol switches: what was read, kept as numbers

    def snapshot(self):
        snap = self.inner.snapshot()
        self.last = snap
        if snap.get('sim_time') is not None:
            ts = self.seen['times']
            self.seen['times'] = [snap['sim_time']] * 2 if not ts else [ts[0], snap['sim_time']]
        if snap.get('sim_rate') is not None:
            self.seen['rates'].add(round(snap['sim_rate'], 2))
        return snap


def _parser():
    p = argparse.ArgumentParser(prog='trial_read.py', add_help=True)
    p.add_argument('--minutes', type=float, required=True)      # explicit: the pilot says how long the trial lasts
    p.add_argument('--out', required=True)
    return p


def _rows(folder):
    rows = []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return rows
    for name in names:
        if name.startswith(fpm_recorder.DEFAULT_PREFIX) and name.endswith('.csv'):
            try:
                with open(os.path.join(folder, name), encoding='utf-8', newline='') as f:
                    rows += list(csv.DictReader(io.StringIO(f.read())))
            except OSError:
                pass
    return rows


def main(argv=None, make_transport=None, sleep=time.sleep, clock=time.monotonic, wall=time.time, out=print):
    """The whole run; the parameters are the cases' way in (a fake transport, no real wait, a captured output)."""
    try:
        args = _parser().parse_args(argv)
    except SystemExit:
        out('refused: bad-arguments')
        return 2
    if not (0 < args.minutes <= 600):
        out('refused: bad-minutes')
        return 2
    code = check_out(args.out)
    if code:
        out('refused: ' + code)
        return 2
    make_transport = make_transport or (lambda protocol: PipeTransport(protocol=protocol))
    try:
        os.makedirs(args.out, exist_ok=True)
    except OSError:
        out('refused: out-not-writable')
        return 2
    recorder = fpm_recorder.FpmRecorder(args.out, now=wall)
    proto_index = 0
    tap = _Tap(make_transport(PROTOCOLS[0]))
    rd = reader.MsfsReader(tap, recorder, clock=clock, wall=wall)
    ticks, positions, connected = int(args.minutes * 60), 0, False
    status_counts = collections.Counter()
    none_fields = None

    def line(tag):
        rows = _rows(args.out)
        phases = []
        for r in rows:
            if not phases or phases[-1] != r['phase']:
                phases.append(r['phase'])
        icaos = sorted({r['aircraft_icao'] for r in rows}) or ['UNKNOWN']
        alive = getattr(tap.inner, 'optional_alive', lambda key: None)
        times, rates = tap.seen['times'], sorted(tap.seen['rates'])
        time_state = 'accepted' if times else 'refused' if alive('sim_time') is False else 'unknown'
        rate_state = 'accepted' if rates else 'refused' if alive('sim_rate') is False else 'unknown'
        span = f'{times[-1] - times[0]:.1f}' if times else '-'
        values = ','.join(f'{r:.2f}' for r in rates[:5]) or '-'
        statuses = ','.join(f'{k}:{v}' for k, v in sorted(status_counts.items()))
        return (f'{tag} ' + (f'end={end[0]} ' if tag == 'summary' else '') + f'connected={"yes" if connected else "no"} protocol={PROTOCOLS[proto_index]} ticks={done} positions={positions} windows={recorder.disk_rows} '
                f'phases={">".join(phases) or "-"} icao={"+".join(icaos)} sim_time={time_state} sim_rate={rate_state} sim_time_span={span} sim_rate_values={values} journal={"written" if recorder.disk_rows else "none"} none_fields={",".join(sorted(none_fields)) if none_fields else "-"} status={statuses or "-"}')
    done = 0
    end = ['time']
    try:
        for done in range(1, ticks + 1):
            rd.tick()
            st = rd.status()
            status_counts[st['state'] + ('/' + st['cause'] if st['cause'] else '')] += 1
            if st['cause'] == 'transport-refused' and proto_index + 1 < len(PROTOCOLS):
                try:
                    tap.inner.close()
                except (AttributeError, OSError):
                    pass
                proto_index += 1
                tap = _Tap(make_transport(PROTOCOLS[proto_index]), tap.seen)
                rd.transport = tap
            pos = rd.position()
            if pos is not None:
                connected = True
                positions += 1
                missing = {k for k, v in pos.items() if v is None}
                none_fields = missing if none_fields is None else none_fields & missing
            if done % 30 == 0:
                out(line('progress'))
            sleep(1.0)
    except KeyboardInterrupt:
        end[0] = 'ctrl-c'
    recorder.shutdown()
    try:
        tap.inner.close()
    except (AttributeError, OSError):
        pass
    out(line('summary'))
    return 0 if connected and positions > 0 else 1


if __name__ == '__main__':
    sys.exit(main())
