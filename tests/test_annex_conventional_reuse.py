"""Invented mixed physical layouts: conventional cells do not inherit RNAV meaning."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools'),str(pathlib.Path(__file__).parent)]
from aip.readers import annex_package as R
from aip.common import Refusal
from aip import common,sources
from test_kazaeronavigatsia_reuse import source,row

def invented(flow='FB'):
 m,p=source(flow);p['layout']['routeLayout']='mixed-enroute'
 table='<table class="ENR-table">'+row(['Z902',''],1)
 for i,name in enumerate(('ZALFA','ZBRAV','ZCHAR')):
  table+=row(['▲',name,'45'+str(i).zfill(2)+'00N 0650000E','',''],2)
  if i<2:
   v=['','000 180','1.0 NM','12 NM','18000 FT ALT 6000 FT ALT','2000 FT ALT','10 NM','Odd(1)' if 'F' in flow else '', 'Even(1)' if 'B' in flow else '', 'Invented control (1)']
   table+=row(v,3).replace('<td>','<td colspan="2">',1)
 m['routes'][0]+=table+'</table>';return m,p

def conventional(result):return [s for s in result['segments'] if s.get('conventionalSource')]

class ConventionalReuse(unittest.TestCase):
 def test_both_published_layouts_use_their_own_cells_and_direction(self):
  for flow in ('F','B','FB'):
   m,p=invented(flow);r=R.read(m,p);self.assertEqual((len(r['points']),len(r['segments'])),(3,4))
   self.assertEqual([(s['lower'],s['upper'],s['dir']) for s in conventional(r)],[(6000,18000,flow)]*2)
   self.assertEqual([(s['a']['lat'],s['b']['lat']) for s in conventional(r)],[(45.,45.016667),(45.016667,45.033333)])
   self.assertEqual(r['stats']['unread'],0)
 def test_raw_constraints_survive_common_conversion_without_permission(self):
  m,p=invented();r=R.read(m,p);s=conventional(r)[0]
  self.assertEqual(s['conventionalSource'],{'magneticTrack':'000 180','changeoverPoint':'12 NM','verticalBand':'18000 FT ALT 6000 FT ALT','minimumFlightAltitude':'2000 FT ALT','lateralLimits':'10 NM','control':'Invented control (1)'})
  self.assertEqual(s['trueTracks'],[]);self.assertTrue({'track','availability','minimum-flight-altitude','changeover-point','lateral-limits'}<=set(s['incomplete']))
  g,np,ns,info,dates=common.convert_package(R,p,sources.rule_of(p),m,'2032-01-23');self.assertEqual((np,ns),(3,4));self.assertIn('conventionalSource',json.dumps(g));self.assertIn('2000 FT ALT',json.dumps(g))
 def test_bare_rnav_route_requires_its_positive_physical_header(self):
  m,p=invented();header=row(['(RNAV / RNP Type)','Track MAG ↓ ↑','Dist','Upper limitLower limit','FL series','Controlling unit {Airspace class} Remarks'],3)
  m['routes'][0]=m['routes'][0].replace(row(['Z901(RNAV 5)',''],1),header+row(['Z901',''],1));r=R.read(m,p)
  self.assertEqual(len(r['segments']),4);self.assertEqual(len(conventional(r)),2)
  m['routes'][0]=m['routes'][0].replace('Upper limitLower limit','Unknown column');r=R.read(m,p)
  self.assertEqual(len(r['segments']),2);self.assertGreater(r['stats']['unread'],0)
 def test_later_header_cannot_reinterpret_an_earlier_route(self):
  m,p=invented();header=row(['(RNAV / RNP Type)','Track MAG ↓ ↑','Dist','Upper limitLower limit','FL series','Controlling unit {Airspace class} Remarks'],3)
  before,after=m['routes'][0].rsplit('</table>',1);m['routes'][0]=before+header+'</table>'+after;r=R.read(m,p);self.assertEqual(len(conventional(r)),2)
 def test_default_does_not_opt_into_bare_route_headings(self):
  m,p=invented();p['layout'].pop('routeLayout');r=R.read(m,p);self.assertEqual(len(r['segments']),2);self.assertNotIn('conventionalSource',r['extra'])
 def test_layout_choice_is_closed(self):
  for value in ('conventional',True,{},None):
   m,p=invented();p['layout']['routeLayout']=value
   with self.assertRaises(Refusal):R.read(m,p)
 def test_new_layout_requires_original_gen(self):
  m,p=invented();m.pop('datum')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_unknown_heading_stops_route_instead_of_joining_below_it(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace(row(['Z902',''],1),row(['Z902',''],1)+row(['UNKNOWN OTHER ROUTES',''],1));r=R.read(m,p)
  self.assertFalse(conventional(r));self.assertGreater(r['stats']['unread'],0)
 def test_unknown_intervening_row_is_counted_and_breaks_connection(self):
  m,p=invented();needle=row(['▲','ZBRAV','450100N 0650000E','',''],2);m['routes'][0]=m['routes'][0].replace(needle,'<tr><td>Invented unknown route row</td></tr>'+needle);r=R.read(m,p)
  self.assertEqual(len(conventional(r)),1);self.assertGreater(r['stats']['unread'],0)
 def test_consecutive_legs_do_not_bridge(self):
  m,p=invented();needle='<td colspan="2"></td><td>000 180</td><td>1.0 NM</td>';a=m['routes'][0].index(needle);start=m['routes'][0].rindex('<tr',0,a);end=m['routes'][0].index('</tr>',a)+5;v=m['routes'][0][start:end];m['routes'][0]=m['routes'][0][:start]+v+m['routes'][0][start:];r=R.read(m,p)
  self.assertEqual(len(conventional(r)),1);self.assertGreater(r['stats']['unread'],0)
 def test_cell_count_or_span_is_not_repaired(self):
  for old,new in [('<td>12 NM</td>',''),('<td>12 NM</td>','<td>12 NM</td><td>extra</td>'),('colspan="2"','colspan="3"'),('<td>12 NM</td>','<td rowspan="2">12 NM</td>')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(old,new,1);r=R.read(m,p);self.assertEqual(len(conventional(r)),1);self.assertGreater(r['stats']['unread'],0)
 def test_bad_distance_position_stays_a_gap(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('<td>1.0 NM</td><td>12 NM</td>','<td>50.0 NM</td><td>12 NM</td>',1);self.assertEqual(len(conventional(R.read(m,p))),1)
  m,p=invented();m['routes'][0]=m['routes'][0].replace('450100N 0650000E','459900N 0650000E');self.assertFalse(conventional(R.read(m,p)))
 def test_untyped_reversed_or_non_altitude_limits_remain_unknown(self):
  for band in ('18000 6000','18000 FT AGL 6000 FT AGL','6000 FT ALT 18000 FT ALT','UNL 6000 FT ALT','FL9999 FL100'):
   m,p=invented();m['routes'][0]=m['routes'][0].replace('18000 FT ALT 6000 FT ALT',band);s=conventional(R.read(m,p))[0]
   self.assertIsNone(s['lower']);self.assertIsNone(s['upper']);self.assertEqual(s['conventionalSource']['verticalBand'],band);self.assertIn('vertical-limits',s['incomplete'])
 def test_fl_sfc_and_ft_amsl_are_explicit_units(self):
  for band,limits in [('FL200 FL100',(10000,20000)),('9000 FT AMSL SFC',(0,9000))]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace('18000 FT ALT 6000 FT ALT',band);s=conventional(R.read(m,p))[0];self.assertEqual((s['lower'],s['upper']),limits)
 def test_unfinished_leg_is_counted(self):
  m,p=invented();needle=row(['▲','ZCHAR','450200N 0650000E','',''],2);m['routes'][0]=m['routes'][0].replace(needle,'');r=R.read(m,p);self.assertEqual(len(conventional(r)),1);self.assertGreater(r['stats']['unread'],0)
 def test_exact_json_bound_and_one_less(self):
  m,p=invented();r=R.read(m,p);n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(R,'MAX_MIXED_JSON',n):self.assertEqual(R.read(m,p),r)
  with patch.object(R,'MAX_MIXED_JSON',n-1):
   with self.assertRaises(Refusal):R.read(m,p)
 def test_existing_rnav_facts_are_identical(self):
  m,p=source();p['layout'].pop('routeLayout',None);old=R.read(m,p);p['layout']['routeLayout']='mixed-enroute';new=R.read(m,p);self.assertEqual(new['points'],old['points']);self.assertTrue(all(s['conventionalSource'] is None for s in new['segments']));self.assertEqual([{k:v for k,v in s.items() if k!='conventionalSource'} for s in new['segments']],old['segments'])
 def test_no_io_prior_product_or_base_can_change_result(self):
  m,p=invented();before=copy.deepcopy((m,p));expected=json.dumps(R.read(m,p),sort_keys=True)
  with tempfile.TemporaryDirectory() as name:
   previous=os.getcwd()
   try:
    os.chdir(name)
    for with_outputs in (False,True):
     if with_outputs:
      for n in ('previous.geojson','data/proc/index.json','data/sia/base/points.json'):
       target=pathlib.Path(n);target.parent.mkdir(parents=True,exist_ok=True);target.write_text('{}')
     with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(R.read(m,p),sort_keys=True),expected)
   finally:os.chdir(previous)
  self.assertEqual((m,p),before)

if __name__=='__main__':unittest.main()
