"""Invented inline reference cells; no original publisher data or counts."""
import builtins,copy,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path[:0]=['tools','tests']
from test_published_html_columns import source,row
from test_choice_html_reuse import bound
from aip import published_columns as P
from aip.readers import annex_package as R
from aip.common import Refusal,convert_package
from aip.sets import Rule

HEADER=['Navigation accuracy requirement {RNAV / RNP Type}','MAG bearing ↓ / ↑','Geodesic distance','Upper limit Lower limit','Direction of cruising levels','Remarks Controlling unit, Operating channel, and logon address {Airspace Classification} Navigation specification(s) limitations']
def scene(reverse=False):
 m,p=source('series');p['layout'].update(headerStyle='icao-nm',pointReference='inline-vor-dme',pointSpans=[1,1,3,2,4]);old=['{RNP}','MAG Track','Geodesic Distance','Upper limit Lower limit','FL series','Controlling unit']
 m['routes'][0]=m['routes'][0].replace(row(old,3,[2,1,1,1,2,1],[2,2,2,2,1,2]),row(HEADER,3,[2,1,1,1,2,1],[2,2,2,2,1,3]))
 for i,name in enumerate(('ZAAAB','ZAAAC','ZAAAD')):
  coord='420'+str(i)+'00N 0030000E';oldpoint=row(['∆',name,coord,'',''],2,[1,1,2,3,1]);newpoint=row(['∆',name,coord+' ZRV 168° 52.2 NM (100 FT)','',''],2,[1,1,3,2,4]);m['routes'][0]=m['routes'][0].replace(oldpoint,newpoint)
 if reverse:m['routes'][0]=m['routes'][0].replace('>↓<','>TMP<').replace('>↑<','>↓<').replace('>TMP<','>↑<')
 return m,p

class InlineReference(unittest.TestCase):
 def test_position_is_own_coordinate_not_the_reference(self):
  m,p=scene();r=R.read(bound(m),p);self.assertEqual(len(r['segments']),2);s=r['segments'][0];self.assertEqual((s['a']['lat'],s['b']['lat'],s['a']['lon']),(42,42.016667,3));self.assertEqual((s['lower'],s['upper']),(7000,38000));self.assertEqual(s['nm'],1);self.assertIn('ZRV 168° 52.2 NM (100 FT)',s['a']['remarks'])
 def test_both_header_orientations_preserve_source_series(self):
  a=R.read(bound(scene()[0]),scene()[1])['segments'][0];m,p=scene(True);b=R.read(bound(m),p)['segments'][0];self.assertEqual(a['a'],b['a']);self.assertEqual(a['levelDirections']['F'],b['levelDirections']['B'])
 def test_opt_in_not_a_global_relaxation(self):
  m,p=scene();q=copy.deepcopy(p);q['layout'].pop('pointReference');self.assertFalse(R.read(bound(m),q)['segments'])
  old,q=source('series');self.assertEqual(len(R.read(old,q)['segments']),2)
 def test_reference_values_never_move_the_point(self):
  m,p=scene();a=R.read(bound(m),p)['segments'][0];m['routes'][0]=m['routes'][0].replace('168° 52.2 NM (100 FT)','359.9° 999.9 NM (999 FT)');b=R.read(bound(m),p)['segments'][0];self.assertEqual((a['a']['lat'],a['a']['lon']),(b['a']['lat'],b['a']['lon']))
 def test_unknown_suffix_unit_or_extra_position_never_bridges(self):
  for a,b in [('52.2 NM','52.2 KM'),('168°','999°'),('52.2 NM','0 NM'),('ZRV 168°','ZRV DCT'),('(100 FT)','(100 M)'),('ZRV 168°','420100N 0040000E ZRV 168°')]:
   m,p=scene();m['routes'][0]=m['routes'][0].replace(a,b);r=R.read(bound(m),p);self.assertFalse(r['segments']);self.assertGreater(r['stats']['unread'],0)
 def test_damaged_position_or_distance_still_refused_as_leg(self):
  for a,b in [('420100N','990100N'),('1.0 NM','90.0 NM')]:
   m,p=scene();m['routes'][0]=m['routes'][0].replace(a,b);self.assertFalse(R.read(bound(m),p)['segments'])
 def test_own_declared_spans_are_required(self):
  m,p=scene();p['layout']['pointSpans']=[1,1,2,3,1];self.assertFalse(R.read(bound(m),p)['segments'])
 def test_other_country_uses_declaration_not_a_copy(self):
  for country in ('Arcadia','Borealia'):
   m,p=scene();p['country']=country
   for role,v in m.items():m[role]=[s.replace('Arcadia',country)for s in v]if isinstance(v,list)else v.replace('Arcadia',country)
   self.assertEqual(len(R.read(bound(m),p)['segments']),2)
 def test_unknown_declaration_option_refuses(self):
  m,p=scene();p['layout']['pointReference']='nearest-beacon'
  with self.assertRaises(Refusal):R.read(bound(m),p)
 def test_exact_cell_bound_and_one_beyond(self):
  self.assertEqual(len(P.cells({'cells':[{'parts':['x'*8192]}]})[0]),8192)
  with self.assertRaises(Refusal):P.cells({'cells':[{'parts':['x'*8193]}]})
 def test_deterministic_without_base_previous_output_or_io(self):
  m,p=scene();b=bound(m);expected=json.dumps(R.read(b,p),sort_keys=True)
  with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(pathlib.Path,'read_bytes',side_effect=AssertionError('base')):self.assertEqual(json.dumps(R.read(b,p),sort_keys=True),expected)
  self.assertEqual(json.dumps(R.read(b,p),sort_keys=True),expected)
 def test_common_conversion_raw_identity_no_fake_pdf_page(self):
  m,p=scene();p.update(id='fixture',zone='zz',file='fixture_{amendment}_{deposit}.geojson',contents=['points','airways'],members={k:k for k in m});b=bound(m);a=convert_package(R,p,Rule(p),b,'2032-01-23');self.assertEqual(a[1:3],(3,2));edges=[f for f in a[0]['features']if f['geometry']['type']=='LineString'];self.assertIn(b.origins['routes'][0]['sha256'],json.dumps(edges));self.assertNotIn('"page": 1',json.dumps(edges))
if __name__=='__main__':unittest.main()
