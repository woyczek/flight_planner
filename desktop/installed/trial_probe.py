#!/usr/bin/env python3
"""The question the trial of an installed suite asks its launcher, once it is started on a machine of the farm that sees
no network (docs/technique/BUILD_FARM.md, sections 13 and 14). The same question as the trial of the Linux packages
(rpm_trial.sh), in a file of its own for the systems that have no shell to carry it.

    python trial_probe.py <form>       # windows, macos: the word the launcher must say of itself

It asks 127.0.0.1 only: the launcher's own question (config/repository_tree) until it answers, the first two pages,
then what the launcher says of the form it runs in. Ends with 1 when the launcher does not answer in 60 s, or does not
say the expected form. Standard library only.
"""
import json
import sys
import time
import urllib.request

want = sys.argv[1] if len(sys.argv) == 2 and sys.argv[1] in ('windows', 'macos') else sys.exit('usage: trial_probe.py windows|macos')
deadline = time.time() + 60
# no proxy of the machine is read: the question never leaves 127.0.0.1
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def ask(port, path):
    # a question of the launcher's own page: the header that page sends, an answer of bounded size
    request = urllib.request.Request(f'http://127.0.0.1:{port}/{path}', headers={'X-SOG-Setup': '1'})
    with opener.open(request, timeout=5) as r:
        return json.loads(r.read(262144))


def said(value):
    # a value of an answer, quoted and cut: it cannot start a line of the job's log
    return json.dumps(value)[:200]


while time.time() < deadline:
    for port in range(8000, 8020):
        try:
            with opener.open(f'http://127.0.0.1:{port}/config/repository_tree', timeout=1.5) as r:
                if b'REPOSITORY_TREE' not in r.read(4096):
                    continue
        except Exception:
            continue
        print(f'the launcher answers on 127.0.0.1:{port}')
        for path in ('', 'frame/'):
            try:
                with opener.open(f'http://127.0.0.1:{port}/{path}', timeout=5) as r:
                    print(f'  /{path}: {r.status}, {len(r.read())} bytes')
            except Exception as e:
                print(f'  /{path}: {str(e)[:120]}')
        # null is the zip form (the launcher believes it is not installed) and a missing field is a base that cannot say it: both fail
        try:
            status = ask(port, '__setup/status')
            print(f"  /__setup/status: form {said(status.get('form'))}, script {said(status.get('script'))}, version {said(status.get('version'))}")
            if status.get('form') != want:
                print(f'::error::the launcher of the installed suite does not say the form "{want}"')
                sys.exit(1)
        except Exception as e:
            print(f'  /__setup/status: {str(e)[:120]}')
            print('::error::the launcher of the installed suite did not say the form it runs in')
            sys.exit(1)
        sys.exit(0)
    time.sleep(0.5)
print('the launcher did not answer in 60 s')
sys.exit(1)
