"""Invented two-part metric package: no original source value or native base."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(pathlib.Path(__file__).parent)]
from aip.readers import annex_package as R
from aip.common import Refusal
from aip import common,sources,schema
from test_kazaeronavigatsia_reuse import row
from aip.readers.detached_package import BlockTables

def source(flow='FB'):
 p={'id': 'invented_metric', 'zone': 'zz', 'kind': 'enr', 'publisher': 'Invented Authority', 'country': 'Invented Republic', 'contents': ['points', 'airways'], 'rank': 'primary', 'cadence': 'airac', 'licence': 'personal', 'intake': ['deposit-package'], 'file': 'invented_metric_zz_enr_{amendment}_{deposit}.geojson', 'reader': 'annex_package', 'members': {'cover': 'html/ZZ-cover-en-GB.html', 'gen': 'html/eAIP/ZZ-GEN-0.1-en-GB.html', 'points': 'html/eAIP/ZZ-ENR-4.4-en-GB.html', 'routes': ['html/eAIP/ZZ-ENR-3.2-en-GB.html', 'html/eAIP/ZZ-ENR-3.3-en-GB.html'], 'datum': 'html/eAIP/ZZ-GEN-2.1-en-GB.html'}, 'layout': {'parts': ['3.2', '3.3'], 'bounds': [38, 44, 68, 82], 'headingRow': 1, 'inline': False, 'trueTracks': False, 'directionMode': 'series-by-direction', 'directionLabels': ['F', 'B'], 'directionColumns': [6, 7], 'blockSeparators': True, 'datum': 'WGS84', 'datumRef': 'GEN 2.1', 'coverStyle': 'full-year-parts', 'routeLayout': 'metric-nine'}, 'cases': ['K709', 'K710', 'K713']}
 meta='<meta name="EM.effectiveDateStart" content="2032-01-22"/><meta name="EM.authorityCountry" content="ZZ"/>'
 sentence='In the Invented Republic all published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System — 1984 (WGS-84) geodetic reference datum.'
 m={'cover':'<p>Invented Republic Invented Authority Effective date: 22 JAN 2032 AIRAC AMDT 09/2032</p>',
    'gen':meta+'<h2>GEN 0.1</h2><p>Invented Authority</p>',
    'datum':meta+'<h2>GEN 2.1</h2><p>'+sentence+'</p>',
    'points':'<h2>ENR 4.4</h2><table class="ENR-table">','routes':[]}
 for i,name in enumerate(('ZALFA','ZBRAV','ZCHAR')):m['points']+=row([name,f'41{i:02d}00N 0750000E','',''],3)
 m['points']+='</table>'
 for part,title in [('3.2','Z901'),('3.3','Z902(RNAV 5)')]:
  page='<h2>ENR '+part+'</h2><table class="ENR-table">'+row([title,''],1)
  for i,name in enumerate(('ZALFA','ZBRAV','ZCHAR')):
   page+=row(['▲',name,f'41{i:02d}00N 0750000E','',''],2)
   if i<2:page+=row(['','000 180','1.85 KM','','FL400 FL100','3000 FT ALT','Odd(1)' if 'F' in flow else '', 'Even(1)' if 'B' in flow else '', 'Invented control condition'],3).replace('<td>','<td colspan="2">',1)
  m['routes'].append(page+'</table>')
 return m,p

class MetricReuse(unittest.TestCase):
 def test_both_parts_positions_limits_and_flow_senses(self):
  for flow in ('F','B','FB'):
   m,p=source(flow);r=R.read(m,p);self.assertEqual((len(r['points']),len(r['segments'])),(3,4));self.assertEqual({s['dir'] for s in r['segments']},{flow})
   self.assertEqual([(x['lat'],x['lon']) for x in r['points']],[(41.,75.),(41.016667,75.),(41.033333,75.)])
   self.assertTrue(all((s['lower'],s['upper'])==(10000,40000) for s in r['segments']));self.assertAlmostEqual(r['segments'][0]['nm'],1.85/1.852)
   self.assertEqual(R.identify(m,p),{'latest':{'date':'2032-01-22','amdt':'09/2032'},'pages':3})
 def test_exact_contract_and_uniform_common_conversion(self):
  m,p=source();r=R.read(m,p);self.assertEqual(set(r),{'points','segments','extra','stats'});self.assertTrue(all(type(v)is int for v in r['stats'].values()))
  g,np,ns,info,dates=common.convert_package(R,p,sources.rule_of(p),m,'2032-01-23');self.assertEqual((np,ns),(3,4));self.assertIn('metricSource',json.dumps(g));self.assertIn('1.85 KM',json.dumps(g));self.assertTrue(all('track' in s['incomplete'] and 'availability' in s['incomplete'] for s in r['segments']))
 def test_raw_metric_values_not_a_lateral_or_changeover_inference(self):
  m,p=source();s=R.read(m,p)['segments'][0];self.assertEqual(s['metricSource'],{'distance':'1.85 KM','magneticTrack':'000 180','verticalBand':'FL400 FL100','minimumFlightAltitude':'3000 FT ALT','control':'Invented control condition','reserved':''});self.assertNotIn('conventionalSource',s);self.assertIn('minimum-flight-altitude',s['incomplete'])
 def test_reserved_cell_is_kept_unknown(self):
  m,p=source();m['routes'][0]=m['routes'][0].replace('<td>1.85 KM</td><td></td>','<td>1.85 KM</td><td>Invented reserved value</td>',1);s=R.read(m,p)['segments'][0];self.assertEqual(s['metricSource']['reserved'],'Invented reserved value');self.assertIn('reserved-cell',s['incomplete']);self.assertNotIn('changeover-point',s['incomplete'])
 def test_unit_is_printed_not_profile_default(self):
  for unit in ('1.85','1.85 NM','1850 M','1.85 km','0 KM','99999 KM'):
   m,p=source();m['routes'][0]=m['routes'][0].replace('1.85 KM',unit);r=R.read(m,p);self.assertEqual(len(r['segments']),2);self.assertGreater(r['stats']['unread'],0)
 def test_wrong_metric_cell_count_or_span_cannot_shift_fields(self):
  for old,new in [('<td>3000 FT ALT</td>',''),('<td>3000 FT ALT</td>','<td>3000 FT ALT</td><td>extra</td>'),('colspan="2"','colspan="3"')]:
   m,p=source();m['routes'][0]=m['routes'][0].replace(old,new,1);self.assertEqual(len(R.read(m,p)['segments']),3)
 def test_direction_declaration_cannot_relabel_the_metric_columns(self):
  for key,value in [('directionMode','arrows-by-series'),('directionLabels',['odd','even']),('directionColumns',[7,6])]:
   m,p=source();p['layout'][key]=value
   with self.assertRaises(Refusal):R.read(m,p)
 def test_missing_extra_or_ambiguous_part_refuses_identity(self):
  for action in ('missing','unknown','ambiguous'):
   m,p=source()
   if action=='missing':m['routes']=m['routes'][:1]
   elif action=='unknown':m['routes'][1]=m['routes'][1].replace('ENR 3.3','ENR 3.1')
   else:m['routes'][0]='<h2>ENR 3.3</h2>'+m['routes'][0]
   with self.assertRaises(Refusal):R.identify(m,p)
 def test_cover_gen_or_reference_dates_cannot_disagree(self):
  for key in ('gen','datum'):
   m,p=source();m[key]=m[key].replace('2032-01-22','2033-01-22')
   with self.assertRaises(Refusal):R.read(m,p)
 def test_scope_and_foreign_datum_are_not_guessed(self):
  m,p=source();m['datum']=m['datum'].replace('In the Invented Republic','In the Other Republic')
  with self.assertRaises(Refusal):R.read(m,p)
  m,p=source();m['datum']+='<p>Datum: ED50</p>'
  with self.assertRaises(Refusal):R.read(m,p)
 def test_exact_route_member_limit_and_one_over(self):
  m,p=source();m['routes'][0]+=' '*(R.MAX_MEMBER_CHARS-len(m['routes'][0]));self.assertEqual(len(R.read(m,p)['segments']),4)
  m['routes'][0]+=' '
  with self.assertRaises(Refusal):R.read(m,p)
 def test_exact_64_members_and_65_refused(self):
  m,p=source();p['layout']['parts']=['3.2'];m['routes']=[m['routes'][0]]*64;self.assertEqual(len(R.read(m,p)['segments']),128)
  m['routes'].append(m['routes'][0])
  with self.assertRaises(Refusal):R.read(m,p)
 def test_exact_full_result_limit_and_one_less(self):
  m,p=source();r=R.read(m,p);n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(R,'MAX_MIXED_JSON',n):self.assertEqual(R.read(m,p),r)
  with patch.object(R,'MAX_MIXED_JSON',n-1):
   with self.assertRaises(Refusal):R.read(m,p)
 def test_bad_position_or_wrong_distance_never_bridges(self):
  m,p=source();m['routes'][0]=m['routes'][0].replace('410100N','419900N');self.assertEqual(len(R.read(m,p)['segments']),2)
  m,p=source();m['routes'][0]=m['routes'][0].replace('1.85 KM','185 KM');self.assertEqual(len(R.read(m,p)['segments']),2)
 def test_no_io_no_previous_output_no_base_and_repeat(self):
  m,p=source();before=copy.deepcopy((m,p));expected=json.dumps(R.read(m,p),sort_keys=True)
  with tempfile.TemporaryDirectory() as name:
   old=os.getcwd()
   try:
    os.chdir(name)
    for with_output in (False,True):
     if with_output:
      for n in ('previous.geojson','data/proc/index.json','data/sia/base/points.json'):
       target=pathlib.Path(n);target.parent.mkdir(parents=True,exist_ok=True);target.write_text('{}')
     with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(R.read(m,p),sort_keys=True),expected)
   finally:os.chdir(old)
  self.assertEqual((m,p),before)

if __name__=='__main__':unittest.main()
