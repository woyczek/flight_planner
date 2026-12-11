"""The launcher's verb of the VATSIM zone files (SOG-0914) — loaded by regen_jobs.load_verbs().

`base/vatspy` {} (nothing else: 400): ONE pinned read of the VATSpy Data Project (tools/vatspy.py: the closed table of two addresses, the bounds, the SHA read first then both files at that
SHA), the raw files kept under data/local/vatsim/ (they stay on the workstation), then the derivative published in data/sia/base/vatsim/ (airspaces.json, NOTICE.json, NOTICE.txt; CC BY-SA 4.0)
and committed in ONE commit. At most one read per hour; a refusal, a rate limit (403 / 429) or a failure keeps the previous copy. Never in the background: a gesture of the build.
Result { ok, reason, sha?, kept?, readAt?, features?, written, records?, commit? }; reason: 'read', 'unchanged', 'recent', or the refusal ('rate', 'sha', 'url', 'shape', 'too-large', 'http-<code>', 'network',
'timeout', 'encoding', 'write'). Standard library only."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import regen_jobs  # noqa: E402  (the base: commit_outputs, merge_pending)
import vatspy as V  # noqa: E402

MIN_GAP = {('base', 'vatspy'): 30}


def check(a):
    """Argument check (→ 400 if None): no argument at all."""
    return {} if a == {} or a is None else None


def run(job, args, ctx):
    data = ctx['data']
    if regen_jobs.merge_pending(ctx):
        return {'ok': False, 'reason': 'failed', 'written': False, 'message': 'a merge is pending in data/ (interrupted synchronisation): nothing written; "Synchronise" settles it'}
    fresh = {}
    res = V.read(data, fresh=fresh)
    # only what was read THIS turn is published (the raw copies of data/local are hostile files: never a source); a refusal, « recent » or « unchanged » publishes nothing
    pub = V.publish(data, fresh) if res.get('reason') == 'read' else {'written': False, 'paths': []}
    out = {**res, 'written': bool(pub.get('written'))}
    if pub.get('written'):
        out['records'] = pub['records']
        done = regen_jobs.commit_outputs(ctx, getattr(job, 'author', ''), pub['paths'], f':globe_with_meridians: Limites FIR/UIR de VATSIM (VATSpy Data Project {pub["sha"][:10]}, CC BY-SA 4.0)')
        out['commit'] = done.get('commit')
        if done.get('warning'):
            job.log('git: ' + done['warning'])
    elif pub.get('reason') not in (None, 'unchanged', 'not-read'):
        out['publishReason'] = pub['reason']
    return out


VERBS = {('base', 'vatspy'): (run, check)}
