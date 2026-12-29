"""Invented split-track Annex tables and declaration; no original source values."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
from aip import published_columns as P,schema
from aip.common import Refusal,convert_package
from aip.sets import Rule
from aip.readers import annex_package as R
from test_published_html_columns import source,row
from test_choice_html_reuse import bound


def invented(mode='rnav',reverse=False):
 m,p=source('series'if mode=='rnav'else'conventional',reverse)
 oldheads=['{RNP}','MAG Track','Geodesic Distance','Upper limit Lower limit','FL series','Controlling unit']if mode=='rnav'else['{RNP}','Track MAG ↓ ↑','Dist','(COP)','Upper limit Lower limit','Minimum flight altitude','Lateral limits','FL series','Controlling unit']
 heads=['{RNP Type}','Initial Track MAG','Great Circle Dist','Upper limits Lower limits','Direction of Cruising Levels','Remarks Controlling unit Frequency {Airspace class}']if mode=='rnav'else['{RNP Type}','Track MAG','Dist','(COP)','Upper limits Lower limits','Minimum Flt Alt','Lateral limits (NM)','Direction of Cruising Levels','Remarks Controlling unit Frequency {Airspace class}']
 hs=[2,1,1,1,2,1]if mode=='rnav'else[2,1,1,1,1,1,1,2,1];ds=[2 if x==1 or i==0 else 1 for i,x in enumerate(hs)];newds=ds.copy();newds[1]=1
 route=m['routes'][0].replace(row(oldheads,3,hs,ds),row(heads,3,hs,newds)).replace('1.0 NM','1.0NM').replace('FL 380 FL 070','FL 380 STD FL 070 STD').replace('RNAV 5</td>','(9)</td>')
 part='3.3'if mode=='rnav'else'3.1';route=route.replace('ENR 3.2','ENR '+part);m['routes']=[route]
 p['layout'].update(parts=[part],datumOwner='publisher',authorityStatement='The AIP Arcadia is published by Fixture AIS, Arcadia.',coverStyle='publication-effective',headerStyle='icao-nm',verticalStyle='fl-std',datumStatement='area-unparenthesized',datumArea='Arcadian FIR')
 m['cover']='AIP for Arcadia Publication date: 01 JAN 2032 Amendment : AIRAC Amendment 09/2032'
 m['gen']=m['gen'].replace('</body>','<p>'+p['layout']['authorityStatement']+'</p></body>')
 m['datum']=m['datum'].replace('Datum: WGS84','All published geographical coordinates in the Arcadian FIR indicating latitude and longitude are expressed in terms of the World Geodetic System – 1984 WGS-84 geodetic reference datum.')
 for role,value in m.items():
  def change(s):return s.replace('content="Arcadia"','content=""').replace('content="32"','content="2032"')
  m[role]=[change(s)for s in value]if isinstance(value,list)else change(value)
 return m,p

class SplitTrackReuse(unittest.TestCase):
 def test_two_layouts_own_nm_positions_limits_numeric_rnp_and_contract(self):
  for mode in ('rnav','conventional'):
   m,p=invented(mode);r=R.read(m,p);self.assertEqual(set(r),{'points','segments','extra','stats'});self.assertEqual(len(r['segments']),2);self.assertEqual(r['stats']['unjoined'],0)
   for s in r['segments']:self.assertEqual((s['lower'],s['upper'],s['dir'],s['navSpec']),(7000,38000,'FB','RNP 9'));self.assertEqual(s['a']['lon'],3);self.assertIsNone(s['page']);self.assertEqual(s['htmlSource']['distanceUnit']['basis'],'own-cell')
 def test_reverse_headers_reverse_published_series(self):
  a,p=invented();b,q=invented(reverse=True);x=R.read(a,p)['segments'][0];y=R.read(b,q)['segments'][0];self.assertEqual(x['levelDirections']['F'],y['levelDirections']['B'])
 def test_own_country_declaration_and_converter_raw_hashes(self):
  m,p=invented();other,_=invented('conventional');m['routes']+=other['routes'];q=json.loads((ROOT/'docs/technique/EAIP_MYANMAR_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'));self.assertEqual(schema.errors(q,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))),[])
  for role,value in m.items():
   def change(s):return s.replace('The AIP Arcadia is published by Fixture AIS, Arcadia.',q['layout']['authorityStatement']).replace('Arcadian FIR','Yangon FIR').replace('Arcadia','Myanmar').replace('Fixture AIS',q['publisher']).replace('420000N','250000N').replace('420100N','250100N').replace('420200N','250200N').replace('0030000E','0970000E')
   m[role]=[change(s)for s in value]if isinstance(value,list)else change(value)
  g=convert_package(R,q,Rule(q),bound(m),'2032-01-23')[0];self.assertEqual(g['readerStamp']['cycle'],'2032-01-22');self.assertEqual(len(g['readerStamp']['sources']),6)
 def test_malformed_header_or_missing_distance_never_bridges(self):
  for old,new in [('Great Circle Dist','Great Circle Time'),('1.0NM','1.0KM'),('420100N','426100N')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(old,new,1);self.assertLess(len(R.read(m,p)['segments']),2)
 def test_unknown_row_is_counted_and_breaks_chain(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('Fixture control','Fixture control</td></tr><tr><td>UNKNOWN FACT',1);r=R.read(m,p);self.assertLess(len(r['segments']),2);self.assertGreater(r['stats']['unjoined'],0)
 def test_std_is_opted_in_and_cannot_relabel_feet_as_flight_level(self):
  m,p=invented();p['layout'].pop('verticalStyle');self.assertTrue(all(s['lower']is None for s in R.read(m,p)['segments']))
  for value in ('FL 380 STD 7000 FT STD','FL 380 AGL FL 070 STD','FL 070 STD FL 380 STD'):
   m,p=invented();m['routes'][0]=m['routes'][0].replace('FL 380 STD FL 070 STD',value);self.assertTrue(all(s['lower']is None for s in R.read(m,p)['segments']))
 def test_datum_area_sentence_requires_exact_opt_in_and_area(self):
  for key,value in [('datumStatement','paragraph'),('datumArea','Other FIR')]:
   m,p=invented();p['layout'][key]=value
   with self.assertRaises(Refusal):R.read(m,p)
  m,p=invented();m['datum']=m['datum'].replace('WGS-84 geodetic','ED50 geodetic')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_damaged_identity_not_repaired_from_url_or_clock(self):
  for role,old,new in [('cover','09/2032','09/2033'),('gen','content="2032"','content="2031"'),('gen','by Fixture AIS','by Other AIS')]:
   m,p=invented();m[role]=m[role].replace(old,new)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_default_does_not_accept_new_physical_heading(self):
  m,p=invented();p['layout'].pop('headerStyle');self.assertEqual(R.read(m,p)['segments'],[])
 def test_exact_cell_bound_and_next_refused(self):
  def rr(n):return {'cells':[{'parts':['x'*n],'attrs':{}}]}
  self.assertEqual(len(P.cells(rr(8192))[0]),8192)
  with self.assertRaises(Refusal):P.cells(rr(8193))
 def test_repeat_without_io_previous_output_or_base(self):
  m,p=invented();saved=copy.deepcopy(m);expected=json.dumps(R.read(m,p),sort_keys=True)
  with tempfile.TemporaryDirectory()as folder:
   previous=os.getcwd()
   try:
    os.chdir(folder);f=pathlib.Path('data/proc/old.json');f.parent.mkdir(parents=True);f.write_text('poison')
    with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(R.read(m,p),sort_keys=True),expected);self.assertEqual(json.dumps(R.read(m,p),sort_keys=True),expected)
   finally:os.chdir(previous)
  self.assertEqual(m,saved)
if __name__=='__main__':unittest.main()
