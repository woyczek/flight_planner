"""Invented source typography, competing circuits and complete category transport."""
import copy,json,pathlib,sys,types,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/report-vfr'),str(ROOT/'tests')]
import vac_track_metadata as M
import vac_track_words as W
from vac_track_geometry import Budget
from test_vac_font_labels import char
SHA='a'*64

def word(text,box,angle=0,size=8,local=None):
 return {'text':text,'box':box,'layout':{'angle':angle,'size':size,'box':local or box}}
def captions(words):return M.captions({'sha256':SHA,'page':3,'words':words},SHA,3,Budget())[0]
def pairs(words):return [c['text'] for c in captions(words) if M.PAIR.fullmatch(c['text'])]

class Cotes(unittest.TestCase):
 def test_rotated_pair_rejects_nearby_spot_at_another_angle(self):
  ws=[word('87',[20,20,26,28]),word('1200',[20,24,40,40],27,9,[30,30,48,39]),word('(1100)',[17,35,42,50],27,9,[27,42,51,51])]
  self.assertEqual(pairs(ws),['1200 (1100)'])
 def test_horizontal_and_stacked_pairs_and_size_mismatch(self):
  self.assertEqual(pairs([word('1400',[0,0,20,8]),word('(1300)',[23,0,49,8])]),['1400 (1300)'])
  self.assertEqual(pairs([word('900',[10,10,25,18]),word('(800)',[7,21,28,29])]),['900 (800)'])
  self.assertEqual(pairs([word('900',[10,10,25,18]),word('(800)',[7,21,28,29],size=4)]),[])
 def test_two_possible_partners_never_choose_one(self):
  ws=[word('1400',[0,0,20,8]),word('1500',[0,0,20,8]),word('(1300)',[23,0,49,8])]
  self.assertEqual(pairs(ws),[])
 def test_exact_typographic_gap_and_one_over(self):
  for gap,expected in [(8,['1400 (1300)']),(8.001,[])]:
   self.assertEqual(pairs([word('1400',[0,0,20,8]),word('(1300)',[20+gap,0,46+gap,8])]),expected)
 def test_distinct_nearby_circuits_keep_their_own_cotes(self):
  a=[[0,10],[100,10]];b=[[0,26],[100,26]]
  cs=captions([word('1400 (1300)',[10,7,50,13]),word('900 (800)',[55,23,95,29])])
  x=M.associate(a,cs,[],'black','VAC','ALT / HGT : ft',Budget(),competitors=[a,b])
  y=M.associate(b,cs,[],'black','VAC','ALT / HGT : ft',Budget(),competitors=[a,b])
  self.assertEqual([(o['altitudeFt'],o['heightFt']) for o in x['altitudes']],[(1400,1300)])
  self.assertEqual([(o['altitudeFt'],o['heightFt']) for o in y['altitudes']],[(900,800)])
 def test_equal_ownership_preserves_source_but_no_assigned_cote(self):
  a=[[0,10],[100,10]];b=[[0,20],[100,20]];cs=captions([word('1400 (1300)',[10,12,50,18])])
  for path in (a,b):
   m=M.associate(path,cs,[],'black','VAC','ALT / HGT : ft',Budget(),competitors=[a,b]);self.assertEqual(m['altitudes'][0]['altitudeFt'],None);self.assertIn('altitude-trace-association-unqualified',m['unread']);self.assertEqual(m['altitudes'][0]['source']['page'],3)
 def test_subpixel_duplicate_digits_do_not_multiply_a_cote(self):
  chars=[]
  for i,t in enumerate('900'):
   x=100+5*i;c=char(0,x,text=t);c.update(matrix=(10,0,0,10,x,900),adv=.5,top=90,bottom=100);chars.append(c)
  for c in chars[1:]:
   d=copy.deepcopy(c)
   for k in ('x0','x1'):d[k]+=.021
   d['matrix']=(10,0,0,10,c['matrix'][4]+.021,900);chars.append(d)
   if len(chars)==5:break
  page=types.SimpleNamespace(chars=chars,height=1000);saved=copy.deepcopy(chars)
  result=W.read(page,{},sha256=SHA,number=3)
  self.assertEqual([w['text'] for w in result['words']],['900']);self.assertEqual(chars,saved)
 def test_duplicate_check_budget_exact_and_one_less(self):
  chars=[]
  for x in (100.049,100.051):
   c=char(0,x,text='9');c.update(matrix=(10,0,0,10,x,900),adv=.5,top=90,bottom=100);chars.append(c)
  page=types.SimpleNamespace(chars=chars,height=1000)
  with patch.object(W,'MAX_DUPLICATE_CHECKS',1):
   r=W.read(page,{},sha256=SHA,number=3);self.assertEqual(r['stats']['duplicateComparisons'],1);self.assertEqual(r['words'][0]['text'],'9')
  with patch.object(W,'MAX_DUPLICATE_CHECKS',0):
   with self.assertRaisesRegex(ValueError,'comparison bound'):W.read(page,{},sha256=SHA,number=3)
 def test_no_pair_across_foreign_orientation_or_damaged_layout(self):
  ws=[word('1400',[0,0,20,8]),word('(1300)',[23,0,49,8],angle=10)]
  self.assertEqual(pairs(ws),[])
  for v in (float('nan'),True,'8'):
   bad=word('1400',[0,0,20,8]);bad['layout']['size']=v
   with self.assertRaises(ValueError):captions([bad])
 def test_every_competing_segment_is_charged(self):
  a=[[0,10],[100,10]];b=[[0,20],[100,20]];cs=captions([word('1400 (1300)',[10,12,50,18])]);budget=Budget()
  M.associate(a,cs,[],'black','VAC','ALT / HGT : ft',budget,competitors=[a,b]);cost=budget.work
  M.associate(a,cs,[],'black','VAC','ALT / HGT : ft',Budget(cost),competitors=[a,b])
  with self.assertRaisesRegex(ValueError,'work bound'):M.associate(a,cs,[],'black','VAC','ALT / HGT : ft',Budget(cost-1),competitors=[a,b])
 def test_two_native_tracks_keep_distinct_categories_and_cotes(self):
  from test_vac_drawn_tracks import inputs,line
  import vac_drawn_tracks as D
  words=[{'text':'ULM','box':[35,95,50,103]},{'text':'1400 (1300)','box':[60,95,110,103]}, {'text':'AVIONS','box':[35,125,55,133]},{'text':'1900 (1800)','box':[60,125,110,133]}]
  d=inputs([line('L0',[20,100],[180,100]),line('L1',[20,130],[180,130])],words)
  r=D.read(**d);self.assertEqual(len(r['traces']),2)
  self.assertEqual([(t['metadata']['aircraftTypes'],t['metadata']['altitudes'][0]['altitudeFt']) for t in r['traces']],[(['ultralight'],1400),(['powered-aircraft'],1900)])
 def test_stacked_pair_at_double_em_includes_source_rounding_only(self):
  for gap,expected in [(16.05,['900 (800)']),(16.051,[])]:
   self.assertEqual(pairs([word('900',[10,10,25,18]),word('(800)',[7,10+gap,28,18+gap])]),expected)
 def test_same_input_replays_identically_without_mutation(self):
  ws=[word('1400',[0,0,20,8]),word('(1300)',[23,0,49,8])];saved=copy.deepcopy(ws)
  self.assertEqual(json.dumps(captions(ws)),json.dumps(captions(ws)));self.assertEqual(ws,saved)

if __name__=='__main__':unittest.main()
