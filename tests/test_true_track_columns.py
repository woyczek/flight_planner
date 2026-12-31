"""Invented shared true-track Annex tables and declaration ownership."""
import copy,json,pathlib,sys,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools'),str(pathlib.Path(__file__).parent)]
from aip.readers import annex_package as R
from aip.common import Refusal
from test_published_html_columns import source,row

DATUM='All geographical coordinates indicating latitude and longitude published in AIP and aeronautical charts are expressed in terms of the World Geodetic System-1984 (WGS-84) geodetic reference datum.'
def invented(reverse=False):
 m,p=source('series',reverse)
 p['layout'].update(datumOwner='publisher',sourcePublisher='FixtureFixture',authorityStatement='Arcadia is published by Fixture AIS.',datumStatement='published-aip-wgs84',headerStyle='icao-nm')
 for role,ss in list(m.items()):
  def rename(s):return s.replace('content="Arcadia"','content=""').replace('content="Fixture AIS"','content="FixtureFixture"')
  m[role]=[rename(s)for s in ss]if isinstance(ss,list)else rename(ss)
 m['gen']=m['gen'].replace('<p>Fixture AIS</p>','<p>Arcadia is published by Fixture AIS.</p>')
 m['datum']=m['datum'].replace('<p>Datum: WGS84</p>','<p>'+DATUM+'</p>')
 s=m['routes'][0].replace('{RNP}','{RNAV Type}').replace('<td colspan="1" rowspan="2">MAG Track','<td colspan="1" rowspan="1">TRUE Track').replace('Geodesic Distance','Great Circle (NM)').replace('Controlling unit</td>','Controlling unit {Airspace class} Remarks</td>')
 old=row(['↑','↓']if reverse else['↓','↑'],3)
 s=s.replace(old,row(['↑ ↓','↑','↓']if reverse else['↓ ↑','↓','↑'],3)).replace('1.0 NM','1.0')
 m['routes']=[s];return m,p

class TrueTrackColumns(unittest.TestCase):
 def test_true_headings_positions_units_and_both_orientations(self):
  for rev in (False,True):
   m,p=invented(rev);r=R.read(m,p);self.assertEqual(len(r['segments']),2)
   s=r['segments'][0];self.assertEqual(s['trueTracks'],[303,123]if rev else[123,303]);self.assertEqual(s['a']['lat'],42);self.assertEqual(s['b']['lat'],42.016667)
   self.assertEqual(s['lower'],7000);self.assertEqual(s['dir'],'FB');self.assertNotIn('track',s['incomplete']);self.assertEqual(s['htmlSource']['distanceUnit']['basis'],'same-table-header')
 def test_missing_damaged_or_magnetic_track_never_becomes_true(self):
  for a,b in [('123° 303°','123° -'),('123° 303°','999° 303°'),('TRUE Track','MAG Track')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(a,b);r=R.read(m,p)
   self.assertTrue(all(not s['trueTracks']and'track'in s['incomplete']for s in r['segments']))
 def test_route_title_navigation_is_opt_in_and_conflicts_stay_unknown(self):
  m,p=invented();p['layout']['navSpecSource']='route-title';m['routes'][0]=m['routes'][0].replace('RNAV 5</td>','</td>');r=R.read(m,p);self.assertEqual({e['navSpec']for e in r['segments']},{'RNAV 5'})
  m,p=invented();p['layout']['navSpecSource']='route-title';m['routes'][0]=m['routes'][0].replace('RNAV 5</td>','RNP 2</td>');self.assertTrue(all(e['navSpec']is None for e in R.read(m,p)['segments']))
 def test_no_header_track_arrows_keeps_true_heading_unknown(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace(row(['↓ ↑','↓','↑'],3),row(['↓','↑'],3));self.assertTrue(all(not s['trueTracks']for s in R.read(m,p)['segments']))
 def test_publisher_label_is_literal_and_not_permission_to_skip_ownership(self):
  m,p=invented();self.assertEqual(len(R.read(m,p)['segments']),2)
  for role in ('gen','datum','points','routes'):
   a,b=invented()
   if role=='routes':a[role]=[a[role][0].replace('FixtureFixture','Other')]
   else:a[role]=a[role].replace('FixtureFixture','Other')
   with self.assertRaises(Refusal):R.read(a,b)
 def test_exact_publisher_label_length_and_one_more(self):
  m,p=invented();m={k:[x.replace('FixtureFixture','X'*120)for x in v]if isinstance(v,list)else v.replace('FixtureFixture','X'*120)for k,v in m.items()};p['layout']['sourcePublisher']='X'*120;self.assertEqual(len(R.read(m,p)['segments']),2)
  p['layout']['sourcePublisher']+='X'
  with self.assertRaises(Refusal):R.read(m,p)
 def test_visible_datum_only_and_foreign_datum_refuses(self):
  for replacement in ('<p hidden>'+DATUM+'</p>','<p>'+DATUM.replace('WGS-84','ED50')+'</p>'):
   m,p=invented();m['datum']=m['datum'].replace('<p>'+DATUM+'</p>',replacement)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_position_or_distance_damage_never_bridges(self):
  for a,b in [('420100N','996100N'),('1.0','99.0')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(a,b,1);self.assertLess(len(R.read(m,p)['segments']),2)
 def test_purity_and_two_synthetic_country_declarations(self):
  for country in ('Arcadia','Inventedland'):
   m,p=invented();m={k:[s.replace('Arcadia',country)for s in v]if isinstance(v,list)else v.replace('Arcadia',country)for k,v in m.items()};p['country']=country;p['layout']['authorityStatement']=country+' is published by Fixture AIS.'
   before=copy.deepcopy((m,p));a=R.read(m,p);self.assertEqual(a,R.read(m,p));self.assertEqual((m,p),before)
 def test_actual_declaration_schema_and_fabricated_positions(self):
  from aip import schema
  root=pathlib.Path(__file__).resolve().parents[1];p=json.loads((root/'docs/technique/EAIP_ESTONIA_HTML_PROFILE_CANDIDATE.json').read_text());self.assertEqual(schema.errors(p,json.loads((root/'frame/aerodb/sources/schema.json').read_text())),['$.cases: number of items'])
  m,q=invented()
  def local_source(s):return s.replace('ENR 3.2','ENR 3.3').replace('Arcadia','Estonia').replace('Fixture AIS','EANS').replace('FixtureFixture','EANSEANS').replace('420000N','580000N').replace('420100N','580100N').replace('420200N','580200N').replace('0030000E','0240000E').replace('content="32"','content="2032"')
  m={k:[local_source(s)for s in v]if isinstance(v,list)else local_source(v)for k,v in m.items()}
  m['gen']=m['gen'].replace('Estonia is published by EANS.',' '.join(p['layout']['authorityStatement']))
  m['cover']=m['cover'].replace('AIP AMDT 09/2032','Publication date: 22 JAN 2032 Amendment : AIRAC Amendment 09/2032')
  r=R.read(m,p);self.assertEqual(len(r['segments']),2);self.assertEqual(r['points'][1]['lat'],58.016667)
  m['routes'][0]=m['routes'][0].replace('580100N','996100N')
  self.assertEqual(R.read(m,p)['segments'],[])
 def test_no_io_no_base_no_previous_output_and_exact_output_bound(self):
  from unittest.mock import patch
  from aip import published_columns as C
  m,p=invented();before=R.read(m,p)
  with patch('builtins.open',side_effect=AssertionError('IO')),patch('socket.socket',side_effect=AssertionError('network')):self.assertEqual(R.read(m,p),before)
  bound=len(json.dumps(before,ensure_ascii=False,separators=(',',':')))
  with patch.object(C,'MAX_OUTPUT',bound):self.assertEqual(R.read(m,p),before)
  with patch.object(C,'MAX_OUTPUT',bound-1),self.assertRaises(Refusal):R.read(m,p)

if __name__=='__main__':unittest.main()
