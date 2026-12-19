"""Invented split-identity four-column point pages; no original is a fixture."""
import builtins,copy,io,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).parent)]
from aip import compact_designator_cells as C
from aip.readers import compact_designators as R
from aip.common import Refusal,convert
from aip.sets import Rule
from designator_fixtures import PROFILE,page as bilingual


def profile():
 p=copy.deepcopy(PROFILE);p['layout'].update(pageStyle='split-four',amendmentMarks='none');return p


def page(number=1,body=None,full=None,reverse=False):
 header=['Name-code','designator Coordinates ATS route or other route Remarks','1 2 3 4']
 if full is None:full=number==1
 body=['ZENAA 230000S 0450000W Z801 FRA (I)','Invented condition retained','ZENAB 230100S 0450000W NIL'] if body is None else body
 imprint='AIRAC AIP AMDT 17/30 MODEL AIS' if reverse else 'MODEL AIS AIRAC AIP AMDT 17/30'
 top=['AIP','MODEL COUNTRY','ENR 4.4-'+str(number),'6 JUN 30',imprint]
 if number==1:top+=['ENR 4.4 NAME-CODE DESIGNATORS FOR SIGNIFICANT POINTS']
 return '\n'.join(top+(header if full else ['1 2 3 4'])+body)


class EnglishReuse(unittest.TestCase):
 def test_positions_and_both_printed_imprint_orders(self):
  for reverse in (False,True):
   v=R.read([page(reverse=reverse)],profile());self.assertEqual([(p['id'],p['lat'],p['lon']) for p in v['points']],[('ZENAA',-23.,-45.),('ZENAB',-23.016667,-45.)]);self.assertEqual(v['stats']['unread_rows'],0)
   self.assertEqual(R.identify([page(reverse=reverse)],profile())['latest'],{'date':'2030-06-06','amdt':'017/2030'})
 def test_continuation_reuses_only_an_established_own_document_header(self):
  v=R.read([page(),page(2,reverse=True)],profile());self.assertEqual(len(v['points']),2);self.assertEqual(v['stats']['duplicates'],2)
  for text in (page(full=False),page(2)):
   with self.assertRaises(Refusal):R.read([text],profile())
 def test_repeated_full_headers_are_also_read(self):
  v=R.read([page(),page(2,full=True)],profile());self.assertEqual(v['stats']['rows'],4)
 def test_latest_date_is_read_on_its_actual_page(self):
  texts=[page(),page(2).replace('6 JUN 30','4 JUL 30').replace('17/30','18/30')];v=R.identify(texts,profile());self.assertEqual(v['latest'],{'date':'2030-07-04','amdt':'018/2030'});self.assertEqual(v['amendments'][0]['date'],'2030-06-06')
 def test_one_date_and_amendment_per_page_remain_required(self):
  for extra in ('\n5 JUN 30','\nAIRAC AMDT 18/30'):
   with self.assertRaises(Refusal):R.identify([page()+extra],profile())
 def test_wrong_owner_substring_only_missing_owner_or_duplicate_refuses(self):
  for old,new in [('MODEL COUNTRY','OTHER COUNTRY'),('MODEL AIS','NOTMODEL AIS'),('MODEL AIS',''),('AIP\nMODEL COUNTRY','AIP\nMODEL COUNTRY\nAIP\nMODEL COUNTRY')]:
   with self.subTest(new=new),self.assertRaises(Refusal):R.read([page().replace(old,new)],profile())
 def test_imprint_can_be_separate_but_must_be_exact(self):
  t=page().replace('MODEL AIS AIRAC AIP AMDT 17/30','MODEL AIS\nAIRAC AIP AMDT 17/30');self.assertEqual(len(R.read([t],profile())['points']),2)
  with self.assertRaises(Refusal):R.read([t.replace('MODEL AIS','NOTMODEL AIS')],profile())
 def test_bad_or_missing_column_and_wrong_order_refuse(self):
  for old,new in [('Coordinates','Unknown'),('Coordinates ATS route','ATS route Coordinates'),('Remarks','Altitude'),('1 2 3 4','1 2 3 4 5')]:
   with self.subTest(new=new),self.assertRaises(Refusal):R.read([page().replace(old,new)],profile())
 def test_unknown_text_before_a_continuation_header_is_not_a_header(self):
  for value in ('Unknown columns','Other routes','Name-code Coordinates Remarks','ZENAC 230000S 0450000W'):
   with self.subTest(value=value),self.assertRaises(Refusal):R.read([page(),page(2).replace('1 2 3 4',value+'\n1 2 3 4')],profile())
 def test_default_does_not_opt_in_to_the_new_grammar(self):
  with self.assertRaises(Refusal):R.read([page()],PROFILE)
  p=profile();p['layout'].pop('pageStyle');self.assertEqual(R.read([bilingual()],p),R.read([bilingual()],PROFILE))
 def test_english_layout_does_not_assume_unmarked_when_unspecified(self):
  p=profile();p['layout'].pop('amendmentMarks')
  with self.assertRaises(Refusal):R.read([page()],p)
 def test_layout_choice_is_closed(self):
  for value in (None,True,{},'english','split-any'):
   p=profile();p['layout']['pageStyle']=value
   with self.subTest(value=value),self.assertRaises(Refusal):R.read([page()],p)
 def test_raw_and_canonical_contracts_remain_exact(self):
  raw=C.read([page()],profile());v=R.read([page()],profile());self.assertEqual(set(raw),{'identification','rows','context','printedDatum','stats'});self.assertEqual(set(v),{'points','segments','extra','stats'});self.assertTrue(all(set(p)=={'id','lat','lon','remarks'} for p in v['points']));self.assertEqual((v['segments'],v['extra']),([],[]));self.assertTrue(all(type(x) is int for x in v['stats'].values()))
 def test_every_nonempty_original_line_is_accounted_once(self):
  texts=[page(),page(2,reverse=True)];r=C.read(texts,profile());seen=[(v['page'],v['line']) for v in r['context']]+[(v['page'],v['line']) for row in r['rows'] for v in row['source']];expected=[(p,i) for p,t in enumerate(texts,1) for i,line in enumerate(t.splitlines(),1) if line.strip()];self.assertEqual(sorted(seen),expected)
 def test_known_global_legend_is_context_not_last_point_constraint(self):
  text=page()+'\n'+C._ENGLISH_LEGEND
  r=C.read([text],profile());self.assertNotIn(C._ENGLISH_LEGEND,r['rows'][-1]['notes']);self.assertIn(C._ENGLISH_LEGEND,[v['text'] for v in r['context']]);self.assertEqual(r['stats']['unread_rows'],0)
 def test_wrapped_known_legend_keeps_both_source_lines(self):
  text=page()+'\n'+C._ENGLISH_LEGEND.replace('(A)=','\n(A)=');r=C.read([text],profile());self.assertEqual(sum('Legend for' in v['text'] or v['text'].startswith('(A)=') for v in r['context']),2)
 def test_missing_datum_does_not_position_points(self):
  p=profile();p['layout'].pop('coordinateDatum');p['layout'].pop('datumReference');r=R.read([page()],p);self.assertEqual(r['points'],[]);self.assertEqual(r['stats']['unpositioned'],2)
 def test_foreign_or_referenced_unknown_datum_cannot_use_profile(self):
  for text in ('Datum ED50','Datum: see GEN 2.1','Datum, Pulkovo 1942','Datum:\nED50'):
   with self.subTest(text=text),self.assertRaises(Refusal):R.read([page()+"\n"+text],profile())
 def test_printed_datum_agrees_or_refuses(self):
  self.assertEqual(len(R.read([page().replace('Coordinates','Coordinates(WGS84)')],profile())['points']),2)
  with self.assertRaises(Refusal):R.read([page().replace('Coordinates','Coordinates(ED50)')],profile())
 def test_damaged_and_symbol_positions_do_not_disappear(self):
  for line in ('ZENA 230000S 0450000W','QAAAB, 23°00\'00"N 030°00\'00"E','QAAAB N23°00\'00" E030°00\'00"'):
   with self.subTest(line=line),self.assertRaises(Refusal):R.read([page(body=[line])],profile())
 def test_untouched_wrapped_conditions_survive(self):
  v=R.read([page(body=['ZENAA 230000S 0450000W','AFTER','sunset','ZENAB 230100S 0450000W'])],profile());self.assertIn('AFTER',v['points'][0]['remarks']);self.assertIn('sunset',v['points'][0]['remarks'])
 def test_conflicts_and_unread_rows_stay_counted(self):
  r=R.read([page(body=['ZENAA 230000S 0450000W','AFTER see below','ZENAA 230100S 0450000W'])],profile());self.assertEqual(r['points'],[]);self.assertEqual(r['stats']['conflicting_points'],1);self.assertEqual(r['stats']['unread_rows'],1)
 def test_common_points_only_converter_has_no_edges(self):
  p=profile();g,np,ns,info,dates=convert(R,p,Rule(p),[page()],'2030-06-07');self.assertEqual((np,ns),(2,0));self.assertTrue(all(f['geometry']['type']=='Point' for f in g['features']))
 def test_exact_input_page_line_row_note_and_output_bounds(self):
  text=page();raw=C.read([text],profile());out=R.read([text],profile())
  values=[(C,'MAX_PAGES',1),(C,'MAX_CHARS',len(text)),(C,'MAX_LINES',len(text.splitlines())),(C,'MAX_ROWS',2),(C,'MAX_NOTE_CHARS',len('Z801 FRA (I)')+1+len('Invented condition retained')),(C,'MAX_OUTPUT_CHARS',len(json.dumps(raw,ensure_ascii=False,separators=(',',':')))),(R,'MAX_OUTPUT_CHARS',len(json.dumps(out,ensure_ascii=False,separators=(',',':'))))]
  for module,key,bound in values:
   with self.subTest(key=key):
    with patch.object(module,key,bound):self.assertEqual(R.read([text],profile()),out)
    with patch.object(module,key,bound-1),self.assertRaises(Refusal):R.read([text],profile())
 def test_actual_200_pages_and_one_more(self):
  texts=[page(i,reverse=bool(i%2)) for i in range(1,201)];r=R.read(texts,profile());self.assertEqual(r['stats']['pages'],200);self.assertEqual(r['stats']['rows'],400)
  with self.assertRaises(Refusal):R.read(texts+[page(201)],profile())
 def test_country_candidate_is_outside_live_sources_and_only_cases_are_pending(self):
  from aip import schema
  root=Path(__file__).resolve().parents[1];p=json.loads((root/'docs/technique/EAIP_ROMANIA_PROFILE_CANDIDATE.json').read_text())
  self.assertEqual(p['reader'],'compact_designators');self.assertEqual(p['contents'],['points']);self.assertEqual(p['layout']['amendmentMarks'],'strike');self.assertFalse((root/'frame/aerodb/sources/romatsa.json').exists())
  self.assertEqual(schema.errors(p,json.loads((root/'frame/aerodb/sources/schema.json').read_text())),['$.cases: number of items'])
 def test_pure_repeated_output_prior_products_and_base_independence(self):
  texts=[page(),page(2)];p=profile();before=copy.deepcopy((texts,p));expected=json.dumps(R.read(texts,p),sort_keys=True)
  with tempfile.TemporaryDirectory() as name:
   prior=Path.cwd()
   try:
    os.chdir(name)
    for present in (False,True):
     if present:
      for n in ('previous.json','data/proc/index.json','data/sia/base/points.json'):
       target=Path(n);target.parent.mkdir(parents=True,exist_ok=True);target.write_text('{}')
     with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(R.read(texts,p),sort_keys=True),expected)
   finally:os.chdir(prior)
  self.assertEqual((texts,p),before)


if __name__=='__main__':unittest.main()
