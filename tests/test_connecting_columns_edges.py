"""Invented owner counterexamples: no exception leaks, lost rows or quadratic cells."""
import copy,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import aip_connecting_columns as R
from aip.common import Refusal
from connecting_columns_fixtures import fixture,word,texts,PROFILE


def run(d):return R.read([texts(d)],PROFILE,native=[d])


def add_header(d,top):
    _,other=fixture();d['words'] +=[dict(w,top=top,bottom=top+4) for w in other['words'] if w['top']==100]


class ConnectingEdges(unittest.TestCase):
    def test_too_close_headers_raise_closed_refusal_not_indexerror(self):
        _,d=fixture();add_header(d,106)
        with self.assertRaises(Refusal):run(d)
    def test_a_left_mark_cannot_hide_a_lost_last_row(self):
        _,d=fixture(merge=None);d['words'].append(word('*',5,146,width=2));self.assertEqual(run(d)['stats']['rows'],3);d['rules']=[r for r in d['rules'] if r['top']!=158]
        with self.assertRaises(Refusal):run(d)
    def test_orphan_in_the_twelve_units_before_next_header_refuses(self):
        _,d=fixture(merge=None);d['rules']=[r for r in d['rules'] if r['top']!=158];d['words']=[w for w in d['words'] if w['text']!='Remark'];_,next_table=fixture(merge=None)
        d['words'] +=[dict(w,top=w['top']+58,bottom=w['bottom']+58) for w in next_table['words'] if w['top']>=95 and w['text']!='Remark'];d['rules'] +=[dict(r,top=r['top']+58) for r in next_table['rules']]
        with self.assertRaises(Refusal):run(d)
    def test_prose_ending_flight_plan_is_context(self):
        _,d=fixture();x=40
        for token in ['Use','a','model','Flight','Plan']:
            w=word(token,x,80);d['words'].append(w);x=w['x1']+2
        v=run(d);self.assertEqual(v['stats']['rows'],3);self.assertTrue(any(w['text']=='Use' for w in v['context'][0]['words']))
    def test_airport_prose_without_header_role_is_not_a_table(self):
        _,d=fixture();x=40
        for token in ['ZAAA','uses','a','model','Flight','Plan']:
            w=word(token,x,80);d['words'].append(w);x=w['x1']+2
        self.assertEqual(run(d)['stats']['tables'],1)
    def test_a_marked_structural_header_is_refused_not_hidden_as_prose(self):
        _,d=fixture();d['words'].append(word('*',5,100,width=2))
        with self.assertRaises(Refusal):run(d)
    def test_full_page_is_bounded_and_each_cell_retains_its_words(self):
        _,d=fixture(count=400,merge=None)
        for w in d['words']:
            if w['top']>=110:w.update(top=110+(w['top']-110)/2,bottom=110+(w['bottom']-110)/2)
        for r in d['rules']:
            if r['top']>=110:r['top']=110+(r['top']-110)/2
        for i in range(400):
            for k in range(20):
                w=word('x',70+k*5,112+i*8,width=2);w['bottom']=114+i*8;d['words'].append(w)
        started=time.monotonic();v=run(d);self.assertLess(time.monotonic()-started,2);self.assertEqual(v['stats']['rows'],400);self.assertEqual(len(v['tables'][0]['cells']),1200)
    def test_oversized_cell_refuses_before_label_construction(self):
        _,d=fixture(count=16)
        for i in range(16):d['words'].append(word('x'*300,50,122+i*16,width=120))
        with patch.object(R,'_label',side_effect=AssertionError('no label before cell preflight')):
            with self.assertRaises(Refusal):run(d)

if __name__=='__main__':unittest.main()
