"""Invented dated-edition Annex pages and physical header-unit proofs."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from html import escape
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools'),str(pathlib.Path(__file__).parent)]
from aip.readers import annex_package as R
from aip.common import Refusal
from test_annex_grouped_reuse import source,row
from unittest.mock import patch
HEADER=['{RNP Type}','Initial Track MAG','Great Circle Dist (NM)','Upper limit Lower limit','FL series','Controlling unit {Airspace class} Remarks']
OLD=row(HEADER,3)
PHYSICAL='<tr class="Table-row-type-3">'+''.join('<td colspan="'+str(c)+'" rowspan="'+str(r)+'">'+escape(v)+'</td>' for v,c,r in zip(HEADER,(2,1,1,1,2,1),(2,1,2,2,1,2)))+'</tr>'
SUB=row(['↓ ↑','↓','↑'],3)

def invented(flow='FB'):
 m,p=source(flow);p['layout'].update(coverStyle='dated-amendment',distanceUnit='rnav-header-nm')
 m['cover']=m['cover'].replace('AIRAC AIP','AIP')
 m['datum']=m['datum'].replace('3.1 All published','2.1.3.1 The published').replace('2032-01-22','2031-12-01')
 m['points']=m['points'].replace('2032-01-22','2031-12-01')
 m['routes']=[s.replace('2032-01-22','2031-12-01') for s in m['routes']]
 m['routes'][1]=m['routes'][1].replace(OLD,PHYSICAL+SUB).replace('1.0 NM','1.0')
 return m,p

class DatedReuse(unittest.TestCase):
 def test_two_layouts_directions_limits_and_unit_positions(self):
  for flow in ('F','B','FB'):
   m,p=invented(flow);a=R.read(m,p);self.assertEqual((len(a['points']),len(a['segments'])),(3,4));self.assertEqual({s['dir'] for s in a['segments']},{flow});self.assertEqual(R.identify(m,p)['latest'],{'date':'2032-01-22','amdt':'01/2032'})
   for s in a['segments']:
    self.assertEqual((s['lower'],s['upper']),(7500,40000));self.assertIn('availability',s['incomplete'])
    if s['route']=='Z901':
     proof=s['groupedSource']['distanceUnit'];self.assertEqual(proof['rawDistance'],'1.0');self.assertEqual(proof['unit'],'NM');self.assertEqual(proof['header'],{'rowIndex':0,'column':2,'text':'Great Circle Dist (NM)'})
    else:self.assertNotIn('distanceUnit',s['groupedSource'])
 def test_missing_late_wrong_or_ambiguous_header_never_supplies_unit(self):
  for transform in (lambda s:s.replace(PHYSICAL+SUB,''),lambda s:s.replace('Great Circle Dist (NM)','Great Circle Dist (KM)'),lambda s:s.replace(PHYSICAL,PHYSICAL+PHYSICAL),lambda s:s.replace(PHYSICAL,PHYSICAL+PHYSICAL.replace('(NM)','(KM)')),lambda s:s.replace(PHYSICAL+SUB,'').replace('</table>',PHYSICAL+SUB+'</table>')):
   m,p=invented();m['routes'][1]=transform(m['routes'][1]);r=R.read(m,p);self.assertEqual(len(r['segments']),2);self.assertGreater(r['stats']['unread'],0)
 def test_later_unit_header_cannot_inherit_the_earlier_nm_proof(self):
  m,p=invented();extra=row(['Z903 (RNAV 5)',''],1)+row(['▲','ZALPA','390000N 0800000E','',''],2)+row(['','000° 180°','1.0','FL400 FL200','Odd(1)','Even(1)',''],3,True)+row(['▲','ZBRAV','390100N 0800000E','',''],2)
  m['routes'][1]=m['routes'][1].replace('</table>',PHYSICAL.replace('(NM)','(KM)')+SUB+extra+'</table>')
  self.assertEqual(len(R.read(m,p)['segments']),4)
 def test_physical_spans_and_arrow_subrow_are_required(self):
  for h in (PHYSICAL.replace('rowspan="2"','rowspan="3"',1)+SUB,PHYSICAL.replace('colspan="2"','colspan="3"',1)+SUB,PHYSICAL,PHYSICAL+SUB.replace('↓ ↑','↑ ↓')):
   m,p=invented();m['routes'][1]=m['routes'][1].replace(PHYSICAL+SUB,h);self.assertEqual(len(R.read(m,p)['segments']),2)
 def test_single_row_physical_header_is_an_explicit_supported_form(self):
  m,p=invented();m['routes'][1]=m['routes'][1].replace(PHYSICAL+SUB,PHYSICAL.replace('rowspan="2"','rowspan="1"'));self.assertEqual(len(R.read(m,p)['segments']),4)
 def test_unknown_unit_mode_refuses_instead_of_being_ignored(self):
  m,p=invented();p['layout']['distanceUnit']='guess'
  with self.assertRaises(Refusal):R.read(m,p)
 def test_legacy_style_does_not_inherit_new_metadata_or_unit_permission(self):
  m,p=source();old=R.read(m,p);self.assertEqual(len(old['segments']),4)
  m['routes'][1]=m['routes'][1].replace('1.0 NM','1.0');self.assertEqual(len(R.read(m,p)['segments']),2)
  m,p=invented();p['layout']['coverStyle']='scoped-short'
  with self.assertRaises(Refusal):R.identify(m,p)
 def test_gen_must_match_issue_older_members_allowed_but_future_or_invalid_refuse(self):
  for role in ('gen','datum','points','routes'):
   for date in ('2032-02-01','2032-13-45'):
    m,p=invented()
    if role=='routes':m[role][0]=m[role][0].replace('2031-12-01',date)
    else:m[role]=m[role].replace('2032-01-22' if role=='gen' else '2031-12-01',date)
    with self.assertRaises(Refusal):R.identify(m,p)
  m,p=invented();m['gen']=m['gen'].replace('2032-01-22','2031-12-01')
  with self.assertRaises(Refusal):R.identify(m,p)
 def test_cover_repeated_same_amendment_bound_and_conflict(self):
  m,p=invented();m['cover']=m['cover'].replace('AIP AMDT 01/32',' '.join(['AIP AMDT 01/32']*8));R.identify(m,p)
  m['cover']+=' AIP AMDT 01/32'
  with self.assertRaises(Refusal):R.identify(m,p)
  m,p=invented();m['cover']+=' AIP AMDT 02/32'
  with self.assertRaises(Refusal):R.identify(m,p)
 def test_complete_identity_tokens_not_a_valid_prefix_are_required(self):
  for old,new in [('01/32','01/32A'),('01/32','01/32_extra'),('01/32','01/32é'),('01/32','01/320'),('01/32','01/32/4'),('22 JAN 2032','22 JAN 2032A'),('22 JAN 2032','22 JAN 2032-next')]:
   m,p=invented();m['cover']=m['cover'].replace(old,new)
   with self.assertRaises(Refusal):R.identify(m,p)
  m,p=invented();m['cover']+=' AIP AMDT unread'
  with self.assertRaises(Refusal):R.identify(m,p)
 def test_source_identity_and_datum_scope_are_never_inferred(self):
  for old,new in [('Inland Office','Other Office'),('World Geodetic System-1984','ED50'),('Example FIR','Other FIR')]:
   m,p=invented();m['datum']=m['datum'].replace(old,new)
   with self.assertRaises(Refusal):R.identify(m,p)
 def test_country_candidate_uses_the_same_implementation_and_is_not_live(self):
  from aip import schema,sources
  root=pathlib.Path(__file__).resolve().parents[1];p=json.loads((root/'docs/technique/EAIP_MALAYSIA_PROFILE_CANDIDATE.json').read_text())
  self.assertEqual(schema.errors(p,json.loads((root/'frame/aerodb/sources/schema.json').read_text())),['$.cases: number of items']);self.assertNotIn(p['id'],sources.load())
  m,_=invented()
  def translate(s):
   for a,b in [('Inland Republic',p['country']),('Inland AIS',p['publisher']),('Example FIR',p['layout']['datumArea']),('390000N 0800000E','090000N 1100000E'),('390100N 0800000E','090100N 1100000E'),('390200N 0800000E','090200N 1100000E')]:s=s.replace(a,b)
   return s
  m={k:[translate(s) for s in v] if isinstance(v,list) else translate(v) for k,v in m.items()};r=R.read(m,p);self.assertEqual(len(r['segments']),4);self.assertEqual({s['dir'] for s in r['segments']},{'FB'});self.assertEqual([(x['lat'],x['lon']) for x in r['points']],[(9.,110.),(9.016667,110.),(9.033333,110.)])
 def test_no_io_old_product_base_or_input_mutation(self):
  m,p=invented();before=copy.deepcopy((m,p));expected=json.dumps(R.read(m,p),sort_keys=True)
  with tempfile.TemporaryDirectory() as name:
   cwd=pathlib.Path.cwd()
   try:
    os.chdir(name)
    for present in (False,True):
     if present:
      q=pathlib.Path('data/sia/my/old.geojson');q.parent.mkdir(parents=True);q.write_text('{broken old product')
     with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(R.read(m,p),sort_keys=True),expected)
   finally:os.chdir(cwd)
  self.assertEqual((m,p),before)

if __name__=='__main__':unittest.main()
