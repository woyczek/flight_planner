"""Invented physical HTML variants, never publisher extracts or workstation counts."""
import copy,datetime,hashlib,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
from aip import publication_identity as E,package,schema
from aip.readers import annex_package as R
from aip.common import Refusal,convert_package
from aip.sets import Rule
from test_published_html_columns import source,row

def invented(choice=True):
 m,p=source('series'if choice else'conventional');p['layout'].update(headerStyle='icao-nm',pointLayout='by-header',tableStyle='choice-rows'if choice else'row-types',coverStyle='amendment-register'if choice else'visible-short-year')
 m['gen']=m['gen'].replace('<p>Fixture AIS</p>','<p>Arcadia Fixture AIS</p>')
 if choice:
  s=m['routes'][0].replace('{RNP}','{RNP Type}').replace('MAG Track','Track MAG ↓↑').replace('Geodesic Distance','Dist NM').replace('FL series','Direction of cruising levels').replace('Controlling unit','Controlling unit Frequency {Airspace class} Remarks').replace('class="ENR-table"','class="ICAOH1C3B1withrows"')
  for n,c in [(1,'ChoiceRouteRow'),(2,'ChoiceSegmentPointRow'),(3,'CellLeftTop')]:s=s.replace('Table-row-type-'+str(n),c)
  m['routes']=[s];m['points']=m['points'].replace('ENR-table','ICAOH1C3B1withrows')
  head=m['gen'].split('</head>')[0]+'</head>'
  m['cover']=head+'<body><h2>GEN 0.2</h2><table>'+row(['NR/Year','Publication Date','Effective date','Inserted by'])+row(['09/2032','01 JAN 2032','22 JAN 2032',''])+'</table></body></html>'
 else:
  m['routes']=[m['routes'][0].replace('{RNP}','{RNP Type}').replace('>Dist<','>Dist (NM)<').replace('Lateral limits','Lateral limits (NM)').replace('Controlling unit','Controlling unit {Airspace class} Remarks').replace('1.0 NM','1.0')]
  m['cover']='Arcadia Fixture AIS Effective date: 22 JAN 2032 Amendment 09/32 (AIRAC)'
 return m,p

def bound(m):
 out=package.MemberTexts();out.update(copy.deepcopy(m))
 for role,value in out.items():
  origins=[{'sha256':hashlib.sha256(s.encode()).hexdigest(),'bytes':len(s.encode())}for s in value]if isinstance(value,list)else{'sha256':hashlib.sha256(value.encode()).hexdigest(),'bytes':len(value.encode())}
  out.origins[role]=origins
 return out

class ChoiceReuse(unittest.TestCase):
 def test_two_row_families_exact_output_positions_and_senses(self):
  for choice in (False,True):
   m,p=invented(choice);r=R.read(m,p);self.assertEqual(set(r),{'points','segments','extra','stats'});self.assertEqual(len(r['segments']),2)
   self.assertEqual([(v['lat'],v['lon'])for v in r['points']],[(42.,3.),(42.016667,3.),(42.033333,3.)]);self.assertTrue(all(s['dir']=='FB'and s['page']is None for s in r['segments']))
   self.assertTrue(all(type(v)is int for v in r['stats'].values()))
 def test_both_physical_widths_in_each_row_grammar(self):
  for choice in (False,True):
   for width in (7,10):
    m,p=invented(choice);base,_=source('conventional'if width==10 else'series');s=base['routes'][0].replace('{RNP}','{RNP Type}')
    if choice:
     s=s.replace('ENR-table','ICAOH1C3B1withrows').replace('MAG Track','Track MAG ↓↑').replace('Geodesic Distance','Dist NM').replace('>Dist<','>Dist NM<').replace('Minimum flight altitude','MNM FLT ALT').replace('Lateral limits','Lateral limits NM').replace('FL series','Direction of cruising levels').replace('Controlling unit','Controlling unit Frequency {Airspace class} Remarks')
     for n,c in [(1,'ChoiceRouteRow'),(2,'ChoiceSegmentPointRow'),(3,'CellLeftTop')]:s=s.replace('Table-row-type-'+str(n),c)
    else:
     s=s.replace('MAG Track','Initial Track MAG ↓↑').replace('Geodesic Distance','Great Circle Dist (NM)').replace('>Dist<','>Dist (NM)<').replace('Lateral limits','Lateral limits (NM)').replace('Controlling unit','Controlling unit {Airspace class} Remarks').replace('1.0 NM','1.0')
    m['routes']=[s];p['layout']['publishedColumns']=[7,10];r=R.read(m,p);self.assertEqual(len(r['segments']),2,(choice,width));self.assertTrue(all(v['lower']==7000 and v['upper']==38000 and v['dir']=='FB'for v in r['segments']))
 def test_header_unit_owns_bare_distance_only_when_explicit(self):
  for old,new in [('Dist NM','Dist KM'),('Direction of cruising levels','Vertical speed'),('Track MAG ↓↑','Unknown bearing')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(old,new)
   self.assertEqual(R.read(m,p)['segments'],[])
 def test_unknown_row_is_a_barrier_not_an_inferred_shortcut(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('Fixture control','Fixture control</td></tr><tr><td>UNKNOWN FACT',1);r=R.read(m,p);self.assertLess(len(r['segments']),2);self.assertGreater(r['stats']['unjoined'],0)
 def test_untyped_nav_reference_retains_cell_and_unknown_spec(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('>RNAV 5<','>(10)<');r=R.read(m,p);self.assertEqual(len(r['segments']),2);self.assertIsNone(r['segments'][0]['navSpec']);self.assertEqual(r['segments'][0]['htmlSource']['rawCells'][0],'(10)')
 def test_both_header_orientations(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('>↓<','>X<').replace('>↑<','>↓<').replace('>X<','>↑<');s=R.read(m,p)['segments'][0];self.assertEqual(s['levelDirections'],{'B':['even'],'F':['odd']})
 def test_damaged_positions_and_distances_are_counted(self):
  for old,new in [('420100N','426100N'),('1.0 NM','90.0 NM'),('ZAAAC','UNKNOWN NAME')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(old,new,1);r=R.read(m,p);self.assertLess(len(r['segments']),2);self.assertGreater(r['stats']['unjoined'],0)
 def test_foreign_table_class_is_not_read(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('ICAOH1C3B1withrows','OtherGrid');self.assertEqual(R.read(m,p)['segments'],[])
 def test_boundary_qualifier_preserves_designator_and_raw_name(self):
  for choice in (False,True):
   m,p=invented(choice);m['routes'][0]=m['routes'][0].replace('ZAAAC','ZAAAC (West Sector/East Sector FIR BDRY)');r=R.read(m,p);self.assertEqual(len(r['segments']),2);self.assertEqual(r['segments'][0]['b']['id'],'ZAAAC');self.assertIn('West Sector',r['segments'][0]['b']['remarks'])
 def test_wrong_shapes_do_not_shift_cells(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('colspan="2"','colspan="3"');self.assertEqual(R.read(m,p)['segments'],[])
 def test_closed_settings_refuse_unknown_values(self):
  for key in ('headerStyle','pointLayout','tableStyle','coverStyle'):
   m,p=invented();p['layout'][key]='unknown'
   with self.assertRaises(Refusal):R.read(m,p)
 def test_pure_repeat_with_no_io_base_or_previous_result(self):
  m,p=invented();before=copy.deepcopy(m);a=R.read(m,p)
  with patch('builtins.open',side_effect=AssertionError('IO')):self.assertEqual(a,R.read(m,p))
  with tempfile.TemporaryDirectory()as d:
   f=pathlib.Path(d)/'sia/base/previous.json';f.parent.mkdir(parents=True);f.write_text('previous product')
   self.assertEqual(a,R.read(m,p))
  self.assertEqual(m,before)
 def test_converter_requires_and_retains_original_byte_identities(self):
  m,p=invented();p.update(id='fixture',zone='zz',file='fixture_{amendment}_{deposit}.geojson',kind='enr',contents=['points','airways'],intake=['deposit-package']);p['members']={k:['routes.html']if isinstance(v,list)else k+'.html'for k,v in m.items()};b=bound(m)
  g=convert_package(R,p,Rule(p),b,'2032-01-23')[0];self.assertEqual(g,convert_package(R,p,Rule(p),b,'2032-01-23')[0]);self.assertTrue(g['readerStamp']['sources']);self.assertTrue(all(f['properties']['htmlSource']['sha256']==b.origins['routes'][0]['sha256']for f in g['features']if f['properties'].get('sog')=='airway'))
  with self.assertRaises(Refusal):convert_package(R,p,Rule(p),m,'2032-01-23')
 def test_scoped_datum_requires_whole_assertion_and_exact_area(self):
  statement='All published geographical coordinates in the Invented FIR indicating latitude and longitude are expressed in terms of the World Geodetic System - 1984 (WGS-84) geodetic reference datum.'
  m,p=invented();p['layout']['datumArea']='Invented FIR';m['datum']=m['datum'].replace('Datum: WGS84',statement);self.assertEqual(len(R.read(m,p)['segments']),2)
  for old,new in [('Invented FIR','Other FIR'),('All published','Some published'),('geodetic reference datum','ellipsoid')]:
   q=copy.deepcopy(m);q['datum']=q['datum'].replace(old,new)
   with self.assertRaises(Refusal):R.read(q,p)
 def test_actual_member_character_bound_and_one_more(self):
  m,p=invented();m['routes'][0]+=' '*(8000000-len(m['routes'][0].encode('utf-8')));self.assertEqual(len(R.read(m,p)['segments']),2)
  m['routes'][0]+='x'
  with self.assertRaises(Refusal):R.read(m,p)

class Registers(unittest.TestCase):
 def test_visible_full_year_binds_short_amendment_without_clock(self):
  m,p=invented(False);self.assertEqual(E.issue(m,p),{'date':'2032-01-22','amdt':'9/2032'})
  for old,new in [('09/32','09/31'),('22 JAN','99 JAN'),('09/32','0/32')]:
   q=copy.deepcopy(m);q['cover']=q['cover'].replace(old,new)
   with self.assertRaises(Refusal):E.issue(q,p)
 def test_register_does_not_use_publication_date_as_effective(self):
  m,p=invented();self.assertEqual(E.issue(m,p)['date'],'2032-01-22');m['cover']=m['cover'].replace('22 JAN 2032','01 JAN 2032')
  with self.assertRaises(Refusal):E.issue(m,p)
 def test_register_duplicate_year_wrong_owner_or_shape_refuses(self):
  for old,new in [('09/2032','0/2032'),('09/2032','09/2031'),('Arcadia','Otherland'),('NR/Year','Number'),('2032-01-22','2032-02-19')]:
   m,p=invented();m['cover']=m['cover'].replace(old,new)
   with self.assertRaises(Refusal):E.issue(m,p)
 def test_register_cell_bound_and_duplicate_identity(self):
  m,p=invented();m['cover']=m['cover'].replace('<td></td>','<td>'+'x'*512+'</td>');self.assertEqual(E.issue(m,p)['amdt'],'9/2032')
  m['cover']=m['cover'].replace('x'*512,'x'*513)
  with self.assertRaises(Refusal):E.issue(m,p)
  for extra in [row(['09/2032','01 JAN 2032','23 JAN 2032','']),row(['10/2032','01 JAN 2032','22 JAN 2032',''])]:
   m,p=invented();m['cover']=m['cover'].replace('</table>',extra+'</table>')
   with self.assertRaises(Refusal):E.issue(m,p)
 def test_runtime_distribution_contains_publication_helper(self):
  import publish_dist
  self.assertIn('publication_identity.py',publish_dist.TOOLS_IN['aip'].split())
 def test_1024_register_rows_exact_and_next_refuses(self):
  m,p=invented();day=datetime.date(2029,1,1);records=[]
  for i in range(1025):
   d=day+datetime.timedelta(days=i);label=f"{d.day:02} "+('JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split()[d.month-1])+f" {d.year}";records.append(row([str(d.timetuple().tm_yday)+'/'+str(d.year),label,label,'']))
  latest=(day+datetime.timedelta(days=1023)).isoformat();m['gen']=m['gen'].replace('2032-01-22',latest);m['cover']=m['cover'].replace('2032-01-22',latest);start=m['cover'].find('<table>');end=m['cover'].find('</table>');header=row(['NR/Year','Publication Date','Effective date','Inserted by']);m['cover']=m['cover'][:start]+'<table>'+header+''.join(records[:1024])+m['cover'][end:]
  self.assertEqual(E.issue(m,p)['date'],latest);m['cover']=m['cover'].replace('</table>',records[1024]+'</table>')
  with self.assertRaises(Refusal):E.issue(m,p)

if __name__=='__main__':unittest.main()
