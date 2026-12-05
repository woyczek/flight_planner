"""Invented independent physical scope barriers and readable-note/orphan pairs."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_connecting_columns as R
from aip.common import Refusal
from connecting_columns_fixtures import fixture,word,texts,PROFILE
from test_connecting_columns_scope import append_table

def run(d):return R.read([texts(d)],PROFILE,native=[d])
def add_line(d,source,x=450,y=185):
    for t in source.split():
        w=word(t,x,y);d['words'].append(w);x=w['x1']+2
class PhysicalBarriers(unittest.TestCase):
    def test_unsupported_titles_refuse_at_any_physical_distance(self):
        variants=['ZAAB SID FINAL WAYPOINT / ZAAB FRA DEPARTURE CONNECTING POINT FPL','zaab sid final waypoint FPL','ZAAB Initial Arrival','ZAAB Abflug Verbindungspunkt Flugplan','Final Waypoint ZAAB FRA Departure Connecting Point','ZAAB/ZAAC SID Final Waypoint','ZAAB Dep. Rt. Final Wpt','ZAAB SID Final Waypoint Fligt Plan']
        for y in [162,240,600]:
            for source in variants:
                _,d=fixture(merge=None);add_line(d,source,x=50,y=y);add_line(d,'ZENAA ZENAB ZENAA-Z801-ZENAB',x=50,y=y+12)
                with self.subTest(y=y,source=source):
                    with self.assertRaises(Refusal):run(d)
    def test_a_separately_wrapped_flight_plan_does_not_hide_scope(self):
        _,d=fixture();add_line(d,'ZAAB Initial Arrival',x=50,y=240);add_line(d,'Flight Plan',x=450,y=270);add_line(d,'ZENAA-Z801-ZENAB',x=450,y=290)
        with self.assertRaises(Refusal):run(d)
    def test_damaged_label_reaching_plan_column_cannot_be_context(self):
        _,d=fixture(merge=None)
        d['words']=[w for w in d['words'] if not(w['top']==146 and w['x0']<450)]
        for x in range(50,450,20):d['words'].append(word('bad',x,146,width=19))
        self.assertEqual(run(d)['stats']['rows'],3);d['rules']=[r for r in d['rules'] if r['top']!=158]
        with self.assertRaises(Refusal):run(d)
    def test_plan_column_notes_and_folios_are_context(self):
        for line in ['Note a model restriction.','123','(1)','(1) A model note.','FRA may refer to a Final Point Flight Plan']:
            _,d=fixture();add_line(d,line);v=run(d);self.assertEqual(v['stats']['rows'],3);self.assertEqual(v['stats']['tables'],1);self.assertTrue(any(w['box'][1]==185 for w in v['context'][0]['words']))
    def test_new_note_does_not_make_an_orphan_path_acceptable(self):
        _,d=fixture(merge=None);d['rules']=[r for r in d['rules'] if r['top']!=158];add_line(d,'Note model context.',y=185)
        with self.assertRaises(Refusal):run(d)
if __name__=='__main__':unittest.main()
