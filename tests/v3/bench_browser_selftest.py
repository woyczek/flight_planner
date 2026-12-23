"""Stand-ins for the proof of bench_browser (case I121): they start NOTHING.  A file of its own because they name `pw.chromium.launch` (what the scan of the repository looks for everywhere else);
it is exempt by its full path (EXEMPT of bench_browser.py)."""


class Rec:
    """Stand-in for the browser types of Playwright: records the launches, starts nothing."""
    def __init__(self):
        self.calls = []

    def type_(self, label):
        rec = self

        class BT:
            def launch(self, **k):
                rec.calls.append((label + '.launch', (), k))
                return type('B', (), {'new_context': lambda self, **o: o, 'new_page': lambda self, **o: o})()

            def launch_persistent_context(self, d, **k):
                rec.calls.append((label + '.launch_persistent_context', (d,), k))
                return type('C', (), {'route': lambda self, *a: None})()

            def connect_over_cdp(self, u, **k):
                rec.calls.append((label + '.connect_over_cdp', (u,), k))

            def connect(self, u, **k):
                rec.calls.append((label + '.connect', (u,), k))
        return BT()


def refusal(BB):
    """(what each direct launch did, the launches that went through) once BB.refuse_outside has taken the stand-in playwright; then BB.launch and BB.launch_persistent are played."""
    rec = Rec()
    pw = type('PW', (), {'chromium': rec.type_('chromium'), 'firefox': rec.type_('firefox'), 'webkit': rec.type_('webkit')})()
    BB.refuse_outside(pw, processes=False)
    outcome = {}
    for name, fn in (('chromium.launch', lambda: pw.chromium.launch(args=[])), ('persistent', lambda: pw.chromium.launch_persistent_context('h')),
                     ('cdp', lambda: pw.chromium.connect_over_cdp('http://x')), ('firefox', lambda: pw.firefox.launch())):
        try:
            fn()
            outcome[name] = 'launched'
        except RuntimeError:
            outcome[name] = 'refused'
    BB.launch(pw)
    BB.launch_persistent(pw, 'home')
    return outcome, [n for n, a, k in rec.calls]
