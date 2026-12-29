"""Invented AIRAC/authority seven-column cases and own Moldova declaration."""
import copy,json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
from aip.common import Refusal,convert_package
from aip.sets import Rule
from aip import schema
from aip.readers import annex_package as R
from test_published_html_columns import source,row
from test_choice_html_reuse import bound


def invented(country=False):
 m,p=source('series');p['layout'].update(datumOwner='authority',sourceAuthority='AA',coverStyle='airac-full-year',headerStyle='icao-nm',pointSpans=[1,1,1,4,4]);m['gen']=m['gen'].replace('<p>Fixture AIS</p>','<p>Arcadia Fixture AIS</p>');m['cover']='AIP for Arcadia Effective date: 22 JAN 2032 Publication date: 01 JAN 2032 AIRAC AMDT 009/2032'
 s=m['routes'][0].replace('{RNP}','Navigation accuracy requirement {RNAV/RNP Type}').replace('MAG Track','MAG bearing ↓ / ↑').replace('FL series','Direction of cruising levels').replace('Controlling unit','Remarks Controlling unit, Operating channel, and logon address Navigation specification(s) limitations. {Airspace Classification}')
 for i,name in enumerate(('ZAAAB','ZAAAC','ZAAAD')):
  values=['∆',name,'420'+str(i)+'00N 0030000E','',''];s=s.replace(row(values,2,[1,1,2,3,1]),row(values,2,[1,1,1,4,4]))
 m['routes']=[s]
 for k,v in m.items():m[k]=[s.replace('content="Fixture AIS"','content=""')for s in v]if isinstance(v,list)else v.replace('content="Fixture AIS"','content=""')
 if country:
  p=json.loads((ROOT/'docs/technique/EAIP_MOLDOVA_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'))
  def change(s):return s.replace('Arcadia',p['country']).replace('Fixture AIS',p['publisher']).replace('content="AA"','content="LU"').replace('420000N','460000N').replace('420100N','460100N').replace('420200N','460200N').replace('0030000E','0280000E')
  for k,v in m.items():m[k]=[change(s)for s in v]if isinstance(v,list)else change(v)
 return m,p

class MoldovaReuse(unittest.TestCase):
 def test_generic_exact_envelope_positions_direction_and_boundaries(self):
  m,p=invented();r=R.read(m,p);self.assertEqual(set(r),{'points','segments','extra','stats'});self.assertEqual(len(r['segments']),2);self.assertEqual(r['stats']['unjoined'],0);self.assertEqual(r['points'][1]['lat'],42.016667);self.assertEqual(r['segments'][0]['dir'],'FB');self.assertEqual(r['segments'][0]['lower'],7000);self.assertEqual(r['segments'][0]['navSpec'],'RNAV 5')
 def test_own_country_declaration_and_ordinary_conversion(self):
  m,p=invented(True);self.assertEqual(schema.errors(p,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text())),[]);r=R.read(m,p);self.assertEqual(r['points'][0]['lat'],46.);self.assertEqual(r['points'][0]['lon'],28.);g=convert_package(R,p,Rule(p),bound(m),'2032-01-23')[0];self.assertEqual(g['readerStamp']['cycle'],'2032-01-22');self.assertEqual(g['readerStamp']['name'],'annex_package')
 def test_both_published_orientations(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('>↓<','>X<').replace('>↑<','>↓<').replace('>X<','>↑<');s=R.read(m,p)['segments'][0];self.assertEqual(s['levelDirections'],{'B':['even'],'F':['odd']})
 def test_parenthesized_published_boundary_code_is_unambiguous(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('ZAAAB','FIR BDRY (ZAAAB)');r=R.read(m,p);self.assertEqual(len(r['segments']),2);self.assertEqual(r['segments'][0]['a']['id'],'ZAAAB')
  m['routes'][0]=m['routes'][0].replace('FIR BDRY (ZAAAB)','FIR BDRY (ZAAAB) (ZAAAC)');self.assertLess(len(R.read(m,p)['segments']),2)
 def test_missing_own_nm_wrong_header_and_bad_coordinates_are_not_guessed(self):
  for old,new in [('1.0 NM','1.0'),('420100N','426100N'),('MAG bearing ↓ / ↑','Unknown course'),('colspan="4"','colspan="3"')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(old,new,1);self.assertLess(len(R.read(m,p)['segments']),2)
 def test_unknown_row_is_counted_and_never_bridged(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('Fixture control','Fixture control</td></tr><tr><td>UNKNOWN FACT',1);r=R.read(m,p);self.assertLess(len(r['segments']),2);self.assertGreater(r['stats']['unjoined'],0)
 def test_full_printed_airac_year_edition_country_and_authority_refuse_conflicts(self):
  for role,old,new in [('cover','009/2032','009/2031'),('cover','009/2032','000/2032'),('cover','Arcadia','Otherland'),('cover','22 JAN','99 JAN'),('gen','content="AA"','content="BB"')]:
   m,p=invented();m[role]=m[role].replace(old,new)
   with self.assertRaises(Refusal):R.read(m,p)
  m,p=invented();m['cover']+=' Effective date: 22 JAN 2032'
  with self.assertRaises(Refusal):R.read(m,p)
 def test_new_header_is_opt_in_and_datum_conflict_remains_refused(self):
  m,p=invented();p['layout']['headerStyle']='standard';self.assertEqual(R.read(m,p)['segments'],[])
  m,p=invented();m['datum']=m['datum'].replace('Datum: WGS84','Datum: ED50')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_input_immutable_and_repeat_bytes_identical(self):
  m,p=invented(True);saved=copy.deepcopy(m);a=convert_package(R,p,Rule(p),bound(m),'2032-01-23')[0];b=convert_package(R,p,Rule(p),bound(m),'2032-01-23')[0];self.assertEqual(json.dumps(a,sort_keys=True),json.dumps(b,sort_keys=True));self.assertEqual(m,saved)

if __name__=='__main__':unittest.main()
