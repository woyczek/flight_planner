"""Known failures the suite carries instead of hiding (PLAN.md section J).

A case listed here that fails is reported `FAIL (known: <note>)` and does not change the exit code.  The ergonomics
session removes the line when the cause is fixed; a listed case that passes is reported `PASS (known failure fixed:
remove it from cases/known_failures.py)`.  Any failure that is not in this table is a regression.
"""

KNOWN = {
    'L1412': 'SOG-0903: the real queue of AeroDB serves no `box` for a page without calibration (a SID, a STAR), so « Caler à la main » says « planche illisible »; red until AeroDB serves `box` on those cards (its separate commit), then remove this line',
    'K239': 'SOG-0161: ESSB → LEMO on the real base (when it holds the Spanish variant) is found in 14 s and 65 % controlled, by N872 / UM728 / J18 / G54 …, without the airways of the variant: the intermediate points on the great circle and the speed are to do',
}
