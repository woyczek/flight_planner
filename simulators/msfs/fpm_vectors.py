"""Plays a vector file (vectors/phases_basic.json: RAW samples in the script's units, with hand-derived expected rows) through fpm_recorder, for the cases and the
probes. The same file is meant for vectors/run_fpm.lua, which plays it through the REAL script. Standard library only."""
import copy
import csv as stdcsv
import io
import json
import os

from .fpm_recorder import DEFAULT_PREFIX, FpmRecorder
from .simvars import to_raw

DEFAULT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vectors', 'phases_basic.json')


SNAPSHOT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vectors', 'msfs_snapshots.json')


def load(path=None):
    """The vector document (a dict)."""
    with open(path or DEFAULT_PATH, encoding='utf-8') as f:
        return json.load(f)


def samples(doc, vector):
    """The frames of a vector: a list of ('sample', raw, wall) and ('command', name, wall). Sample k has the clock clock_start + k + (clock jumps so far) and the wall
    wall_start + k; a command takes the wall of the last sample."""
    out, idx, jump = [], 0, 0.0
    for step in vector['steps']:
        if 'command' in step:
            out.append(('command', step['command'], doc['wall_start'] + max(idx - 1, 0)))
            continue
        jump += step.get('clock_jump', 0)
        for _ in range(step['n']):
            raw = copy.deepcopy(doc['base'])
            raw.update(copy.deepcopy(vector.get('base', {})))
            raw.update(copy.deepcopy(step.get('raw', {})))
            raw['clock'] = doc['clock_start'] + idx + jump
            out.append(('sample', raw, doc['wall_start'] + idx))
            idx += 1
    return out


def play(doc, vector, folder, prefix=None):
    """Runs the vector into `folder` (it must exist) and returns { 'rows': [dict per CSV row], 'text': the file, 'recorder': the FpmRecorder }."""
    wall = {'now': doc['wall_start']}
    rec = FpmRecorder(folder, now=lambda: wall['now'], prefix=prefix or DEFAULT_PREFIX)
    for kind, what, w in samples(doc, vector):
        wall['now'] = w
        if kind == 'sample':
            rec.feed(what)
        elif what == 'flush':
            rec.flush()
        elif what == 'auto_phase':
            rec.auto_phase()
        elif what == 'new_flight':
            rec.new_flight()
        elif what.startswith('set_phase:'):
            rec.set_phase(what.split(':', 1)[1])
        else:
            raise ValueError('unknown command: ' + what)
    text = ''
    for name in sorted(os.listdir(str(folder))):
        if name.startswith(prefix or DEFAULT_PREFIX) and name.endswith('.csv'):
            with open(os.path.join(str(folder), name), encoding='utf-8', newline='') as f:
                text += f.read()
    rows = list(stdcsv.DictReader(io.StringIO(text))) if text else []
    return {'rows': rows, 'text': text, 'recorder': rec}


def play_snapshots(doc, vector, folder, prefix=None):
    """Plays a vector of MSFS readings (vectors/msfs_snapshots.json: SimVar units) through simvars.to_raw and the recorder, as play() does for raw samples.
    Sample k has sim_time = sim_time_start + k and wall = wall_start + k."""
    wall = {'now': doc['wall_start']}
    rec = FpmRecorder(folder, now=lambda: wall['now'], prefix=prefix or DEFAULT_PREFIX)
    idx = 0
    for step in vector['steps']:
        if 'command' in step:
            wall['now'] = doc['wall_start'] + max(idx - 1, 0)
            getattr(rec, step['command'])()
            continue
        for _ in range(step['n']):
            snap = copy.deepcopy(doc['base'])
            snap.update(copy.deepcopy(vector.get('base', {})))
            snap.update(copy.deepcopy(step.get('snap', {})))
            snap['sim_time'] = doc['sim_time_start'] + idx
            wall['now'] = doc['wall_start'] + idx
            rec.feed(to_raw(snap, wall['now']))
            idx += 1
    text = ''
    for name in sorted(os.listdir(str(folder))):
        if name.startswith(prefix or DEFAULT_PREFIX) and name.endswith('.csv'):
            with open(os.path.join(str(folder), name), encoding='utf-8', newline='') as f:
                text += f.read()
    rows = list(stdcsv.DictReader(io.StringIO(text))) if text else []
    return {'rows': rows, 'text': text, 'recorder': rec}
