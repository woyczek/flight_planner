"""Invented wrapped physical titles, lost rules and prose aligned to a column."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_connecting_columns as R
from aip.common import Refusal
from connecting_columns_fixtures import fixture,word,texts,PROFILE

def run(d):return R.read([texts(d)],PROFILE,native=[d])
def append_table(d,offset=220):
    _,other=fixture(merge=None);d['words'] +=[dict(w,top=w['top']+offset,bottom=w['bottom']+offset) for w in other['words'] if w['top']>=95 and w['text']!='Remark'];d['rules'] +=[dict(r,top=r['top']+offset) for r in other['rules']]
def wrapped():
    _,d=fixture(merge=None)
    for w in d['words']:
        if w['top']>100:w.update(top=w['top']+30,bottom=w['bottom']+30)
        elif w['top']==100 and w['text'] not in ('ZAAA','Flight','Plan'):
            y={'SID':110,'FRA':110,'Final':120,'Departure':120,'Waypoint':130,'Connecting':130,'Point':130}[w['text']];x=50 if w['x0']<250 else 250
            if w['text']=='Point':x=280
            w.update(x0=x,x1=x+max(2,len(w['text'])*2),top=y,bottom=y+4)
    for r in d['rules']:
        if r['top']>95:r['top']+=30
    return d
class PhysicalScope(unittest.TestCase):
    def test_airport_only_first_row_supports_four_row_title(self):
        d=wrapped();self.assertEqual((run(d)['stats']['tables'],run(d)['stats']['rows']),(1,3));append_table(d);v=run(d);self.assertEqual((v['stats']['tables'],v['stats']['rows']),(2,6))
    def test_unsupported_second_title_refuses_close_or_far(self):
        for offset in [62,138,220]:
            for no_airport in [False,True]:
                _,d=fixture(merge=None);append_table(d,offset)
                for w in d['words']:
                    if w['top']==100+offset:
                        if w['text']=='ZAAA' and no_airport:w['text']='Other'
                        if w['text']=='SID':w['text']='Connecting'
                        if w['text']=='Final':w['text']='Point'
                with self.subTest(offset=offset,no_airport=no_airport):
                    with self.assertRaises(Refusal):run(d)
    def test_condition_first_or_note_attached_orphan_refuses(self):
        for merged in [None,0,1]:
            for token in ['(condition)','ZENAC(1)']:
                _,d=fixture(merge=merged);last=next(w for w in d['words'] if w['top']==146 and w['x0']==450);last['text']=token
                self.assertEqual(run(d)['stats']['rows'],3);d['rules']=[r for r in d['rules'] if r['top']!=158]
                with self.assertRaises(Refusal):run(d)
    def test_prose_word_aligned_to_column_stays_context(self):
        _,d=fixture();d['words'] +=[word('A',40,200),word('model',430,200,width=16),word('ATC',450,200),word('note.',460,200)]
        # Avoid overlap with the width of ATC while retaining continuous prose.
        d['words'][-1].update(x0=462,x1=474)
        v=run(d);self.assertEqual(v['stats']['rows'],3);self.assertTrue(any(w['text']=='ATC' for w in v['context'][0]['words']))
    def test_airport_role_mentions_are_context_not_titles(self):
        for role in ['Arrival','Departure','SID','STAR','FRA']:
            _,d=fixture();x=40
            for t in ['ZBBB',role,'is','mentioned','in','a','model','note.','Flight','Plan']:
                w=word(t,x,200);d['words'].append(w);x=w['x1']+2
            self.assertEqual(run(d)['stats']['rows'],3)
if __name__=='__main__':unittest.main()
