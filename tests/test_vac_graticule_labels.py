"""Invented positioned graticule captions and finite source bounds."""
import copy,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_graticule_labels as G
SHA='e'*64

def word(t,x,y=100):return {'text':t,'box':[x,y,x+12,y+7]}
def read(words,**kw):return G.read({'sha256':SHA,'page':3,'words':words,'uprightOnly':True},sha256=SHA,page=3,**kw)
class GraticuleLabels(unittest.TestCase):
 def test_native_split_cartouche_keeps_exact_source_position(self):
  words=[word('012°',20),word("24'",35)];saved=copy.deepcopy(words);r=read(words);self.assertEqual(words,saved);self.assertEqual(r['records'][0],{'text':"012° 24'",'x':20,'y':107,'upright':True,'size':7});self.assertEqual(r['evidence'][0]['wordIds'],[0,1]);self.assertEqual(r['evidence'][0]['words'],words);self.assertEqual(r['evidence'][0]['box'],[20,100,47,107]);self.assertEqual(r['evidence'][0]['sha256'],SHA)
 def test_full_label_and_decimal_minutes(self):
  for s in ["012°24'",'52° 12,5′']:
   self.assertEqual(read([word(s,20)])['records'][0]['text'],s)
 def test_unsupported_zero_like_glyph_is_not_repaired(self):
  for s in ['’2’','0O’','I2’']:
   self.assertEqual(read([word('012°',20),word(s,35)])['records'],[])
 def test_competing_minutes_stay_explicitly_unread(self):
  r=read([word('012°',20),word("24'",35),word("25'",36)]);self.assertEqual(r['records'],[]);self.assertEqual(r['unread'][0]['reason'],'minute-association-ambiguous')
 def test_repeated_same_word_does_not_duplicate_a_control(self):
  a=word('012°',20);b=word("24'",35);r=read([a,b,copy.deepcopy(a),copy.deepcopy(b)]);self.assertEqual(len(r['records']),1)
 def test_far_or_wrong_line_minute_does_not_supply_a_control(self):
  for x,y in [(42.001,100),(35,101.501),(1,100)]:self.assertEqual(read([word('012°',20),word("24'",x,y)])['records'],[])
 def test_exact_gap_and_baseline_bounds(self):
  self.assertEqual(len(read([word('012°',20),word("24'",42,101.5)])['records']),1)
 def test_wrong_document_or_page_refuses(self):
  for field,value in [('sha256','f'*64),('page',4)]:
   report={'sha256':SHA,'page':3,'words':[],'uprightOnly':True};report[field]=value
   with self.assertRaises(ValueError):G.read(report,sha256=SHA,page=3)
 def test_invalid_position_refuses(self):
  for v in (float('nan'),10**400):
   a=word('012°',20);a['box'][0]=v
   with self.assertRaises(ValueError):read([a])
 def test_geographic_and_minute_limits_not_heading_values(self):
  for s in ["181°00'","91°00'","012°60'","180°01'","90°01'"]:self.assertEqual(read([word(s,20)])['records'],[])
  self.assertEqual(len(read([word("180°00'",20)])['records']),1)
 def test_512_controls_exact_and_one_more(self):
  words=[word("012°24'",20,i*10) for i in range(512)];self.assertEqual(len(read(words)['records']),512)
  with self.assertRaises(ValueError):read(words+[word("012°24'",20,5120)])
 def test_4096_input_words_exact_and_one_more(self):
  words=[word('invented',20)]*4096;self.assertEqual(read(words)['stats']['words'],4096)
  with self.assertRaises(ValueError):read(words+[words[0]])
 def test_work_and_output_exact_then_over(self):
  words=[word('012°',20),word("24'",35)];r=read(words);size=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  for field,value in [('MAX_CHECKS',r['stats']['checks']),('MAX_OUTPUT',size)]:
   with patch.object(G,field,value):self.assertEqual(read(words),r)
   with patch.object(G,field,value-1),self.assertRaises(ValueError):read(words)
 def test_repeat_no_io_and_input_immutability(self):
  w=[word('012°',20),word("24'",35)];saved=copy.deepcopy(w);a=read(w)
  with patch('builtins.open',side_effect=AssertionError('IO')):self.assertEqual(read(w),a)
  self.assertEqual(w,saved)
 def test_calibration_from_source_captions_and_ticks_without_base_positions(self):
  import types,vac_auto as A
  def tick(a,b):return {'stroke':True,'fill':False,'stroking_color':[0,.5,.9],'linewidth':.5,'x0':min(a[0],b[0]),'x1':max(a[0],b[0]),'top':min(a[1],b[1]),'bottom':max(a[1],b[1]),'width':abs(a[0]-b[0]),'height':abs(a[1]-b[1])}
  lines=[]
  for n in (100,300):
   for a,b in [([n,50],[n,60]),([n,340],[n,350]),([50,n],[60,n]),([340,n],[350,n])]:lines.append(tick(a,b))
  page=types.SimpleNamespace(lines=lines,curves=[],rects=[],height=450,width=400,chars=[])
  records=[{'text':"52° 10'",'x':55,'y':100,'upright':True,'size':7},{'text':"52° 00'",'x':55,'y':300,'upright':True,'size':7}]
  self.assertIsNone(A.automatic_calibration(page,records,[12.1,52.1],[]))
  labels=read([word('012°',87,48),word("00'",103,48),word('012°',287,48),word("10'",303,48)])
  cal=A.automatic_calibration(page,records+labels['records'],[12.1,52.1],[]);self.assertIsNotNone(cal);self.assertAlmostEqual(cal['longitude'][1],12);self.assertAlmostEqual(cal['longitude'][3],12+10/60);self.assertTrue(cal['reviewRequired']);self.assertIsNone(cal['accuracyM'])
 def test_graticule_records_do_not_supply_a_missing_hemisphere_reference(self):
  import types,vac_auto as A
  self.assertIsNone(A.automatic_calibration(types.SimpleNamespace(),[],None,[]))

 def test_native_upright_proof_excludes_rotated_or_reflected_glyphs(self):
  import types
  from test_vac_font_labels import char
  chars=[]
  for i,t in enumerate('012°'):
   c=char(0,20+i*5,text=t);c.update(matrix=(1,0,0,1,20+i*5,460));chars.append(c)
  for matrix in [(0,1,-1,0,100,460),(-1,0,0,-1,100,460)]:
   c=char(0,100,text='99°');c.update(matrix=matrix);chars.append(c)
  source=types.SimpleNamespace(chars=chars,height=500);saved=copy.deepcopy(chars);r=G.native_words(source,{},sha256=SHA,page=3)
  self.assertTrue(r['uprightOnly']);self.assertEqual(chars,saved);self.assertEqual(r['stats']['notUpright'],2);self.assertEqual([w['text'] for w in r['words']],['012°'])
 def test_report_without_upright_source_proof_refuses(self):
  with self.assertRaises(ValueError):G.read({'sha256':SHA,'page':3,'words':[]},sha256=SHA,page=3)

 def test_512_ambiguous_labels_exact_then_next_refuses(self):
  words=[]
  for i in range(512):words.extend([word('012°',20,i*15),word("24'",35,i*15),word("25'",36,i*15)])
  self.assertEqual(len(read(words)['unread']),512)
  with self.assertRaises(ValueError):read(words+[word('012°',20,7680),word("24'",35,7680),word("25'",36,7680)])
 def test_original_character_bound_applies_even_to_non_upright_glyphs(self):
  import types
  from vac_font_labels import MAX_CHARS
  c={'upright':False};source=types.SimpleNamespace(chars=[c]*MAX_CHARS,height=500);r=G.native_words(source,{},sha256=SHA,page=3);self.assertEqual(r['stats']['sourceCharacters'],MAX_CHARS);self.assertEqual(r['words'],[])
  source.chars.append(c)
  with self.assertRaises(ValueError):G.native_words(source,{},sha256=SHA,page=3)

if __name__=='__main__':unittest.main()
