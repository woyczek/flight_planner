"""The channel of the ATOMIC GESTURES of the launcher (16 Dec 2026, the rule of the user: « un geste du pilote sur UN objet n'est JAMAIS refusé parce qu'un travail de fond tourne »).

A gesture of the pilot on ONE object (a verdict on one chart, a calage laid by hand, an undo) writes one small local file, atomically, and answers at once. It does not queue behind the jobs of the
launcher, never takes their place and is never refused for it: a background reading goes on, neither cancelled, nor delayed, nor changed. The page asks `POST /__setup/charts-verdict`.
The export of the gestures (« Enregistrer l'export », `deliver`) goes the same way.

What this channel does NOT do, ever: run git, start a process, reach the network, read a PDF, start a job. It writes only in the folder of the charts of the workstation: `verdicts.json` (and, for a « good » or « bad », the calage judged in `verdict_calages.json`, written just before it)
through the one writer of tools/charts_verdict.py (the same lock, the same atomic write), or the export (tools/charts_delivery.py `deliver`, atomic, its own lock: the writer of the verdicts is held only while
they are read); never the suite (frame/), the chart file or the file of local sources. Nothing erases in bulk. Its verbs are a CLOSED list of this file, the actions
of `base/charts-verdict` (ACTIONS); each is checked, as it is, by `charts_verdict.check`: an unknown action, a key more or less, a body that is not strict JSON or is over MAX_BODY bytes is refused
(400, 413) before anything is read. The guards are those of the page of THIS workstation (`chart_cache.workstation(post=True)`: loopback, neither the
local network nor the relay, local host, same origin, the header of the setup pages). The writer waits at most WAIT_S for the lock of the one writer (a few milliseconds of another gesture), then says
`busy`: that is a defect to report, not a state of the screen. Standard library only."""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import chart_cache
import charts_verdict as CV
import safe_json

ROUTE = '/__setup/charts-verdict'
MAX_BODY = 64 * 1024      # a verdict, a manual calage (four corners) or an undo: a few hundred bytes
ACTIONS = frozenset(('set', 'undo', 'withdraw', 'withdraw-undo', 'deliver', 'tracks-set', 'tracks-withdraw'))      # the CLOSED list of this channel: the actions of base/charts-verdict, each writing one file of the charts folder


class _Gesture:
    """What `charts_verdict.run` asks of the job it is given: whether it is cancelled. A gesture is never cancelled and holds no place."""
    @staticmethod
    def cancelled():
        return False


def post(h, body, data):
    """POST /__setup/charts-verdict { action, … }: { ok: True, card, token? } | { ok: False, reason } (200: the reasons of `charts_verdict.run`, in the body, as the job answered them); 403 for the guards, 413 over
    MAX_BODY, 400 for a body or an action outside the closed form. Never an exception, never a path."""
    if not chart_cache.workstation(h, post=True):
        return h._json({'error': 'refusé'}, 403)
    if body is None or len(body) > MAX_BODY:
        return h._json({'ok': False, 'reason': 'too-large'}, 413)
    a, why = safe_json.loads_strict(body, MAX_BODY)
    args = CV.check(a) if not why and isinstance(a, dict) and a.get('action') in ACTIONS else None
    if args is None:
        return h._json({'ok': False, 'reason': 'invalid'}, 400)
    try:
        r = CV.run(_Gesture, args, {'data': data})
    except Exception:  # noqa: BLE001  (a gesture never raises to the page)
        r = {'ok': False, 'reason': 'unwritable'}
    return h._json(r, 200)
