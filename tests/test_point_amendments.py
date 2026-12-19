"""Invented source-word strikes, grid/underline counterexamples and exact budgets."""
import copy,json,sys,unittest,builtins,io,os,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).parent)]
from aip import point_amendments as A,compact_designator_cells as C
from aip.readers import compact_designators as R
from aip.common import Refusal,convert
from aip.sets import Rule
from test_compact_english_reuse import page,profile


def word(text,x0,x1,top=100,bottom=110):return {'text':text,'x0':x0,'x1':x1,'top':top,'bottom':bottom,'font':'InventedFont'}


def source():
 texts=[page()];p=profile();p['layout'].update(amendmentMarks='strike',amendmentReference='GEN 3.1 3 invented source reference');rows=C.read(texts,p)['rows']
 native={'sha256':'a'*64,'complete':True,'pages':[{'page':1,'width':600,'height':800,'words':[word('ZENAA',50,80),word('230000S',95,125),word('0450000W',130,165),word('ZENAB',50,80,120,130),word('230100S',95,125,120,130),word('0450000W',130,165,120,130)],'rules':[]}]}
 return texts,p,rows,native


class PointAmendments(unittest.TestCase):
 def test_no_strike_and_printed_strike_keep_or_delete_their_own_row(self):
  t,p,rows,n=source();r=A.mark(rows,n);self.assertEqual(r['stats'],{'kept':2,'deleted':0,'unread':0})
  n['pages'][0]['rules']=[{'x0':50,'x1':80,'top':105}];r=A.mark(rows,n);self.assertEqual(r['stats'],{'kept':1,'deleted':1,'unread':0});self.assertEqual(r['states'][0]['source']['sha256'],'a'*64);self.assertEqual(r['states'][0]['source']['page'],1)
  v=R.read(t,p,native=n);self.assertEqual([x['id'] for x in v['points']],['ZENAB']);self.assertEqual(v['stats']['deleted_rows'],1);self.assertIn('sha256 '+'a'*64,v['points'][0]['remarks'])
 def test_read_requires_a_complete_bound_capture_when_selected(self):
  t,p,rows,n=source()
  for bad in (None,{},[],{**n,'complete':False},{**n,'sha256':'A'*64},{**n,'sha256':'path-id'},{**n,'extra':True}):
   with self.subTest(bad=type(bad).__name__),self.assertRaises(Refusal):R.read(t,p,native=bad)
 def test_explicit_unmarked_declaration_does_not_read_native(self):
  t,p,rows,n=source();p['layout']['amendmentMarks']='none';expected=R.read(t,p)
  n['pages'][0]['rules']=[{'x0':50,'x1':80,'top':105}];self.assertEqual(R.read(t,p,native=n),expected)
 def test_graphic_meaning_requires_its_published_source_reference(self):
  t,p,rows,n=source();p['layout']['amendmentReference']='A'*120;self.assertEqual(len(R.read(t,p,native=n)['points']),2)
  for ref in (None,'',' ','a'*121,True):
   t,p,rows,n=source();p['layout']['amendmentReference']=ref
   with self.subTest(ref=ref),self.assertRaises(Refusal):R.read(t,p,native=n)
 def test_unknown_amendment_mode_refuses(self):
  t,p,rows,n=source();p['layout']['amendmentMarks']='any-lines'
  with self.assertRaises(Refusal):R.read(t,p,native=n)
 def test_grid_above_below_and_underline_are_not_deletions(self):
  t,p,rows,n=source()
  for line in ({'x0':40,'x1':550,'top':98},{'x0':40,'x1':550,'top':112},{'x0':50,'x1':80,'top':109.5}):
   n['pages'][0]['rules']=[line];self.assertEqual(A.mark(rows,n)['stats'],{'kept':2,'deleted':0,'unread':0})
 def test_rule_crossing_a_whole_table_is_unknown_not_a_word_strike(self):
  t,p,rows,n=source();n['pages'][0]['rules']=[{'x0':40,'x1':550,'top':105}];v=A.mark(rows,n);self.assertEqual(v['states'][0]['state'],'unread');self.assertEqual(v['states'][0]['reason'],'partial-crossing')
 def test_short_partial_strike_is_unknown_and_counted(self):
  t,p,rows,n=source();n['pages'][0]['rules']=[{'x0':60,'x1':70,'top':105}];v=R.read(t,p,native=n);self.assertEqual([x['id'] for x in v['points']],['ZENAB']);self.assertEqual(v['stats']['amendment_unread'],1);self.assertEqual(v['stats']['unread_rows'],1)
 def test_other_point_rule_does_not_delete_this_point(self):
  t,p,rows,n=source();n['pages'][0]['rules']=[{'x0':50,'x1':80,'top':125}];v=A.mark(rows,n);self.assertEqual([r['state'] for r in v['states']],['kept','deleted'])
 def test_same_row_vertical_overlap_is_required_not_exact_font_baseline(self):
  t,p,rows,n=source()
  for w in n['pages'][0]['words'][1:3]:w['top']+=2.6;w['bottom']+=2.6
  self.assertEqual(A.mark(rows,n)['stats']['kept'],2)
  for w in n['pages'][0]['words'][1:3]:w['top']+=10;w['bottom']+=10
  self.assertEqual(A.mark(rows,n)['states'][0]['state'],'unread')
 def test_matching_name_with_wrong_or_missing_position_is_unknown(self):
  for replacement in ('230001S','BAD',''):
   t,p,rows,n=source();n['pages'][0]['words'][1]['text']=replacement
   self.assertEqual(A.mark(rows,n)['states'][0]['state'],'unread')
 def test_zero_area_coordinate_word_cannot_qualify_the_name(self):
  t,p,rows,n=source();n['pages'][0]['words'][1]['bottom']=n['pages'][0]['words'][1]['top'];self.assertEqual(A.mark(rows,n)['states'][0]['state'],'unread')
 def test_ambiguous_named_anchor_is_never_guessed(self):
  t,p,rows,n=source();n['pages'][0]['words'].append(word('ZENAA',50,80,140,150));self.assertEqual(A.mark(rows,n)['states'][0]['state'],'unread')
 def test_missing_page_and_anchor_are_unknown_and_not_active(self):
  t,p,rows,n=source();n['pages'][0]['page']=2;v=R.read(t,p,native=n);self.assertEqual(v['points'],[]);self.assertEqual(v['stats']['amendment_unread'],2)
 def test_malformed_dimensions_numbers_or_duplicate_pages_refuse(self):
  for kind in ('nan','huge','duplicate','word','reverse','rule'):
   t,p,rows,n=source()
   if kind=='nan':n['pages'][0]['width']=float('nan')
   if kind=='huge':n['pages'][0]['width']=10**400
   if kind=='duplicate':n['pages']*=2
   if kind=='word':n['pages'][0]['words'][0]['text']=None
   if kind=='reverse':n['pages'][0]['words'][0]['x1']=1
   if kind=='rule':n['pages'][0]['rules']=[{'x0':80,'x1':50,'top':105}]
   with self.subTest(kind=kind),self.assertRaises(Refusal):A.mark(rows,n)
 def test_exact_row_word_rule_work_and_json_limits(self):
  t,p,rows,n=source();n['pages'][0]['rules']=[{'x0':50,'x1':80,'top':105}];r=A.mark(rows,n)
  for key,bound in (('MAX_ROWS',2),('MAX_WORDS',6),('MAX_RULES',1),('MAX_WORK',16),('MAX_OUTPUT',len(json.dumps(r,ensure_ascii=False,separators=(',',':'))))):
   with self.subTest(key=key):
    with patch.object(A,key,bound):self.assertEqual(A.mark(rows,n),r)
    with patch.object(A,key,bound-1),self.assertRaises(Refusal):A.mark(rows,n)
 def test_many_crossings_remain_unknown(self):
  t,p,rows,n=source();n['pages'][0]['rules']=[{'x0':50,'x1':80,'top':104+i*.01} for i in range(9)];self.assertEqual(A.mark(rows,n)['states'][0]['reason'],'ambiguous-rules')
 def test_exactly_eight_rules_and_the_next_one(self):
  t,p,rows,n=source();n['pages'][0]['rules']=[{'x0':50,'x1':80,'top':104+i*.01} for i in range(8)];self.assertEqual(A.mark(rows,n)['states'][0]['state'],'deleted');n['pages'][0]['rules'].append({'x0':50,'x1':80,'top':105});self.assertEqual(A.mark(rows,n)['states'][0]['state'],'unread')
 def test_duplicate_ids_with_ambiguous_source_rows_remain_unread(self):
  t,p,rows,n=source();t=[page(body=['ZENAA 230000S 0450000W','ZENAA 230100S 0450000W'])];rows=C.read(t,p)['rows']
  # The same page has two indistinguishable source anchors: conservative unknown.
  n['pages'][0]['words'][3]['text']='ZENAA';v=R.read(t,p,native=n);self.assertEqual(v['points'],[]);self.assertEqual(v['stats']['amendment_unread'],2)
 def test_deleted_old_position_does_not_conflict_with_live_new_position(self):
  t,p,rows,n=source();t=[page(body=['ZENAA 230000S 0450000W']),page(2,body=['ZENAA 230100S 0450000W'])]
  n['pages'][0]['words']=n['pages'][0]['words'][:3];n['pages'][0]['rules']=[{'x0':50,'x1':80,'top':105}]
  n['pages'].append({'page':2,'width':600,'height':800,'words':[word('ZENAA',50,80),word('230100S',95,125),word('0450000W',130,165)],'rules':[]})
  v=R.read(t,p,native=n);self.assertEqual([(r['id'],r['lat']) for r in v['points']],[('ZENAA',-23.016667)]);self.assertEqual(v['stats']['conflicting_points'],0);self.assertEqual(v['stats']['deleted_rows'],1)
 def test_exact_nearby_word_window_and_one_more(self):
  t,p,rows,n=source();n['pages'][0]['words'] += [word('x',170,171) for _ in range(78)]
  self.assertEqual(A.mark(rows,n)['states'][0]['state'],'kept');n['pages'][0]['words'].append(word('x',170,171));self.assertEqual(A.mark(rows,n)['states'][0]['state'],'unread')
 def test_common_converter_accepts_source_evidence_without_creating_edges(self):
  t,p,rows,n=source();g,np,ns,info,dates=convert(R,p,Rule(p),t,'2030-06-07',native=n);self.assertEqual((np,ns),(2,0));self.assertTrue(all('a'*64 in f['properties'].get('remarks','') for f in g['features']))
 def test_full_reader_ignores_prior_output_and_base_on_disk(self):
  t,p,rows,n=source();expected=json.dumps(R.read(t,p,native=n),sort_keys=True)
  with tempfile.TemporaryDirectory() as name:
   cwd=Path.cwd()
   try:
    os.chdir(name)
    for present in (False,True):
     if present:
      for relative in ('previous.json','data/proc/index.json','data/sia/base/points.json'):
       path=Path(relative);path.parent.mkdir(parents=True,exist_ok=True);path.write_text('{}')
     with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(R.read(t,p,native=n),sort_keys=True),expected)
   finally:os.chdir(cwd)
 def test_pure_deterministic_and_does_not_mutate_input(self):
  t,p,rows,n=source();before=copy.deepcopy((rows,n));expected=json.dumps(A.mark(rows,n),sort_keys=True)
  with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(A.mark(rows,n),sort_keys=True),expected)
  self.assertEqual((rows,n),before)


if __name__=='__main__':unittest.main()
