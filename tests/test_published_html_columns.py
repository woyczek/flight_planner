"""Fabricated Annex HTML documents: no country document or workstation counts."""
import builtins,copy,hashlib,io,json,zipfile,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip.readers import annex_package as R
from aip import published_columns as P
from aip.common import Refusal

def row(values,kind=None,spans=None,downs=None,deleted=False):
 attrs=(' class="'+('deleted ' if deleted else '')+'Table-row-type-'+str(kind)+'"') if kind else ''
 result='<tr'+attrs+'>'
 for i,v in enumerate(values):
  span=' colspan="'+str(spans[i])+'"' if spans else ''
  down=' rowspan="'+str(downs[i])+'"' if downs else ''
  result+='<td'+span+down+'>'+v+'</td>'
 return result+'</tr>'

def source(mode='bands',reverse=False):
 count=10 if mode in ('conventional','bilingual') else 7
 spans=[1,1,3,5,1] if count==10 else [1,1,2,3,1]
 p={'country':'Arcadia','publisher':'Fixture AIS','layout':{'parts':['3.2'],'bounds':[41,44,2,4],'headingRow':1,'routeLayout':'published-columns','datumOwner':'dc-coverage','publishedColumns':[count],'pointSpans':spans,'datum':'WGS84','datumRef':'GEN 2.1'}}
 meta='<meta name="DC.coverage" content="Arcadia"><meta name="DC.publisher" content="Fixture AIS"><meta name="EM.authorityCountry" content="AA"><meta name="EM.effectiveDateStart" content="2032-01-22"><meta name="EM.number" content="09"><meta name="EM.year" content="32">'
 def document(section,body):return '<html><head>'+meta+'</head><body><h2>'+section+'</h2>'+body+'</body></html>'
 datum='<p>Datum: WGS84</p>'
 if mode=='bilingual':
  p['layout'].update(coordinateFormat='symbol-dms',coverStyle='section-amendment',datumStatement='horizontal-table',datumOwner='authority',sourceAuthority='AA')
  datum='<table>'+row(['2.1.3','SYSTEME DE REFERENCE HORIZONTAL','','2.1.3','HORIZONTAL REFERENCE SYSTEM'])+row(['','WGS-84 sauf mention contraire.','','','WGS-84 unless otherwise stated.'])+'</table>'
 heads=['{RNP}','MAG Track','Geodesic Distance','Upper limit Lower limit','IFR cruising levels max min' if mode=='bands' else 'FL series','Controlling unit']
 if mode=='conventional':heads=['{RNP}','Track MAG ↓ ↑','Dist','(COP)','Upper limit Lower limit','Minimum flight altitude','Lateral limits','FL series','Controlling unit']
 if mode=='bilingual':heads=['{RNP}','Route MAG ⇓ ⇑','Dist (NM)','(COP)','supérieure inférieure','MOCA','Limites laterales (KM)','Série FL',"Organisme de contrôle {Classe d'espace aérien} Remarques"]
 hs=[2,1,1,1,2,1] if count==7 else [2,1,1,1,1,1,1,2,1]
 ds=[2 if i==0 or n==1 else 1 for i,n in enumerate(hs)]
 if mode=='bands':ds[1]=1
 arrows=['⇓','⇑'] if mode=='bilingual' else ['↓','↑']
 if reverse:arrows.reverse()
 if mode=='bands':arrows.insert(0,'↓ ↑')
 rows=row(heads,3,hs,ds)+row(arrows,3)+row(['Route Remarks: (1) Fixture eligibility restriction.'])+row(['Z901 (RNAV 5)',''],1,[2,6])
 for i,ident in enumerate(('ZAAAB','ZAAAC','ZAAAD')):
  coord='420'+str(i)+'00N 0030000E'
  if mode=='bilingual':coord='42°0'+str(i)+"'00\"N 003°00'00\"E"
  rows+=row(['∆',ident,coord,'',''],2,spans)
  if i<2:
   flow=['even FL320 FL080','odd FL370 FL90'] if mode=='bands' else ['Even(1)','Odd(1)']
   leg=['RNAV 5','123° 303°','1.0 NM','FL 380 FL 070',*flow,'Fixture control']
   if count==10:leg=['RNAV 5','123° 303°','1.0' if mode=='bilingual' else '1.0 NM','','FL 380 FL 070','6000 FT','','Even(1)','Odd(1)','Fixture control']
   rows+=row(leg,3,[2]+[1]*(count-1))
 m={'cover':'<html><body>Arcadia Fixture AIS Effective date: 22 JAN 2032 AIP AMDT 09/2032</body></html>','gen':document('GEN 0.1','<p>Fixture AIS</p>'),'datum':document('GEN 2.1',datum),'points':document('ENR 4.4','<table class="ENR-table"></table>'),'routes':[document('ENR 3.2','<table class="ENR-table">'+rows+'</table>')]}
 return m,p

class PublishedColumns(unittest.TestCase):
 def test_all_structures_positions_nm_and_exact_envelope(self):
  for mode in ('bands','series','conventional','bilingual'):
   m,p=source(mode);r=R.read(m,p)
   self.assertEqual(set(r),{'points','segments','extra','stats'});self.assertEqual(len(r['segments']),2)
   self.assertEqual([(p['lat'],p['lon']) for p in r['points']],[(42.0,3.0),(42.016667,3.0),(42.033333,3.0)])
   self.assertTrue(all(type(n)is int for n in r['stats'].values()));self.assertEqual(r['stats']['unjoined'],0)
   self.assertTrue(all(s['page'] is None and s['navSpec']=='RNAV 5' and s['trueTracks']==[] and s['lower']==7000 and s['upper']==38000 and s['dir']=='FB' for s in r['segments']))
 def test_direction_ranges_and_orientation_come_from_header(self):
  for reverse in (False,True):
   m,p=source(reverse=reverse);s=R.read(m,p)['segments'][0];f,b=('B','F') if reverse else ('F','B')
   self.assertEqual(s['directionBands'][f],{'lower':8000,'upper':32000,'lowerExclusive':False,'upperExclusive':False});self.assertEqual(s['directionBands'][b]['lower'],9000)
   self.assertEqual(s['levelDirections'],{f:['even'],b:['odd']})
 def test_unknown_distance_position_and_intervening_row_never_bridge(self):
  for old,new in [('1.0 NM','99.0 NM'),('420100N','426100N'),('ZAAAC','UNREAD NAME'),('Fixture control','Fixture control</td></tr><tr><td>UNKNOWN FACT')]:
   m,p=source();m['routes'][0]=m['routes'][0].replace(old,new,1);r=R.read(m,p)
   self.assertLess(len(r['segments']),2);self.assertGreater(r['stats']['unjoined'],0)
   self.assertFalse(any(s['a']['id']=='ZAAAB' and s['b']['id']=='ZAAAD' for s in r['segments']))
 def test_own_distance_unit_required_unless_header_names_nm(self):
  m,p=source('series');m['routes'][0]=m['routes'][0].replace('1.0 NM','1.0');self.assertEqual(R.read(m,p)['segments'],[])
  m,p=source('bilingual');self.assertEqual(len(R.read(m,p)['segments']),2)
  m['routes'][0]=m['routes'][0].replace('Dist (NM)','Dist');self.assertEqual(R.read(m,p)['segments'],[])
 def test_fractional_own_nm_without_leading_zero_is_not_lost(self):
  m,p=source('series');m['routes'][0]=m['routes'][0].replace('1.0 NM','.6 NM').replace('420100N','420036N').replace('420200N','420112N');r=R.read(m,p)
  self.assertEqual([s['nm'] for s in r['segments']],[.6,.6])

 def test_exact_member_byte_limit_and_one_over(self):
  m,p=source();m['cover']+=' '*(P.MAX_MEMBER-len(m['cover'].encode('utf-8')));R.identify(m,p)
  m['cover']+=' '
  with self.assertRaises(Refusal):R.identify(m,p)

 def test_unknown_series_never_becomes_permission(self):
  for bad in ('odd FL090 FL450','sometimes','even FL320 FL0800'):
   m,p=source();m['routes'][0]=m['routes'][0].replace('even FL320 FL080',bad);r=R.read(m,p)
   self.assertTrue(all(not s.get('dir') and 'direction' in s['incomplete'] for s in r['segments']))
 def test_header_spans_and_missing_arrow_are_not_guessed(self):
  for old,new in [('rowspan="2"','rowspan="7"'),('↓','?'),('MAG Track','Initial bearing'),('IFR cruising levels max min','Cruising levels min max')]:
   m,p=source();m['routes'][0]=m['routes'][0].replace(old,new,1);self.assertEqual(R.read(m,p)['segments'],[])
 def test_malformed_designator_with_position_is_counted(self):
  m,p=source();m['points']=m['points'].replace('<table class="ENR-table"></table>','<table class="ENR-table">'+row(['ZAAAX,','420300N 0030000E'])+'</table>')
  result=R.read(m,p);self.assertEqual(len(result['points']),3);self.assertGreater(result['stats']['unread'],0)

 def test_raw_constraints_and_dom_indices_survive(self):
  m,p=source();s=R.read(m,p)['segments'][0];self.assertEqual(s['htmlSource']['pointRows'],[4,6]);self.assertEqual(s['htmlSource']['rowIndex'],5)
  self.assertIn('eligibility restriction',s['htmlSource']['tableRemarks'][0]);self.assertIn('aircraft-eligibility',s['incomplete'])
 def test_duplicate_cover_date_or_amendment_refuses(self):
  for extra in (' Effective date: 22 JAN 2032',' AIP AMDT 10/2032'):
   m,p=source();m['cover']+=extra
   with self.assertRaises(Refusal):R.identify(m,p)

 def test_repeated_same_amendment_exact_bound_and_one_over(self):
  m,p=source();m['cover']+=' AIP AMDT 09/2032'*7;R.identify(m,p)
  m['cover']+=' AIP AMDT 09/2032'
  with self.assertRaises(Refusal):R.identify(m,p)

 def test_foreign_owner_section_future_date_and_datum_refuse(self):
  for role,old,new in [('gen','Arcadia','Otherland'),('datum','Fixture AIS','Other AIS'),('points','ENR 4.4','ENR 4.1'),('datum','2032-01-22','2032-02-19'),('datum','WGS84','ED50')]:
   m,p=source();m[role]=m[role].replace(old,new)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_member_datum_override_cannot_inherit_gen_wgs84(self):
  for role in ('points','routes'):
   for datum in ('Datum ED50','Datum: unknown','Datum=OSGB36'):
    m,p=source('bilingual')
    if role=='routes':m[role][0]=m[role][0].replace('</body>','<p>'+datum+'</p></body>')
    else:m[role]=m[role].replace('</body>','<p>'+datum+'</p></body>')
    with self.assertRaises(Refusal):R.read(m,p)

 def test_reference_table_must_be_named_and_immediate(self):
  for old,new in [('HORIZONTAL REFERENCE SYSTEM','VERTICAL REFERENCE SYSTEM'),('WGS-84 unless otherwise stated.','ED50'),('2.1.3','9.9.9')]:
   m,p=source('bilingual');m['datum']=m['datum'].replace(old,new)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_horizontal_statement_cannot_be_replaced_by_an_unscoped_paragraph(self):
  m,p=source('bilingual');m['datum']=m['datum'].replace('HORIZONTAL REFERENCE SYSTEM','UNKNOWN REFERENCE').replace('</body>','<p>Datum: WGS84</p></body>')
  with self.assertRaises(Refusal):R.read(m,p)

 def test_cover_date_and_section_amendment_checked_without_clock(self):
  m,p=source('bilingual');self.assertEqual(R.identify(m,p)['latest'],{'date':'2032-01-22','amdt':'09/2032'})
  m['routes'][0]=m['routes'][0].replace('content="32"','content="33"')
  with self.assertRaises(Refusal):R.identify(m,p)
 def test_symbol_seconds_preserve_own_precision_and_qualifier(self):
  self.assertEqual(P.coordinate_cell('42°00\'7.3"N 003°00\'1.1"E','symbol-dms'),'420007.3N 0030001.1E')
  for broken in ('42°00\'60"N 003°00\'00"E','42°00\'00"N 003°00\'00"E extra'):
   m,p=source('bilingual');m['routes'][0]=m['routes'][0].replace('42°01\'00"N 003°00\'00"E',broken);self.assertEqual(R.read(m,p)['segments'],[])
 def test_same_input_replays_without_base_or_previous_output(self):
  m,p=source();encode=lambda r:json.dumps(r,sort_keys=True,allow_nan=False)
  first=encode(R.read(m,p))
  with tempfile.TemporaryDirectory() as d:
   folder=pathlib.Path(d);(folder/'aerodromes.json').write_text('{}');(folder/'previous.json').write_text('invented poison')
   with patch.object(builtins,'open',side_effect=AssertionError('reader IO')):second=encode(R.read(m,p))
  self.assertEqual(first,second);self.assertEqual(first,encode(R.read(m,p)))
 def test_exact_member_count_and_one_over(self):
  m,p=source();m['routes']*=P.MAX_MEMBERS;self.assertEqual(len(R.read(m,p)['segments']),128)
  m['routes'].append(m['routes'][0])
  with self.assertRaises(Refusal):R.read(m,p)
 def test_exact_cell_bound_and_one_over(self):
  parsed={'cells':[{'parts':['x'*8192]}]};self.assertEqual(len(P.cells(parsed)[0]),8192)
  parsed['cells'][0]['parts'][0]+='x'
  with self.assertRaises(Refusal):P.cells(parsed)
 def test_exact_output_budget_and_one_below(self):
  m,p=source();n=len(json.dumps(R.read(m,p),ensure_ascii=False,separators=(',',':')))
  with patch.object(P,'MAX_OUTPUT',n):R.read(m,p)
  with patch.object(P,'MAX_OUTPUT',n-1):
   with self.assertRaises(Refusal):R.read(m,p)
 def test_archive_byte_identity_and_geojson_propagation(self):
  from aip import package,common,sources
  m,p=source('bilingual');p.update(id='fixture_html',zone='zz',file='fixture_{amendment}_{deposit}.geojson',contents=['points','airways'],intake=['deposit-package'],reader='annex_package')
  p['members']={role:role+'.html' for role in m};p['members']['routes']=['routes.html']
  with tempfile.TemporaryDirectory() as d:
   target=pathlib.Path(d)/'source.zip';bodies={}
   with zipfile.ZipFile(target,'w') as archive:
    for role,value in m.items():
     body=('\ufeff'+(value[0] if isinstance(value,list) else value)).encode('utf-8');bodies[role]=body;archive.writestr(role+'.html',body)
   texts=package.read_members(str(target),p)
   self.assertEqual(set(texts),set(m));self.assertEqual(texts.origins['points']['sha256'],hashlib.sha256(bodies['points']).hexdigest())
   # The source BOM belongs to identity, although the visible text is unchanged.
   g,np,ns,_,_=common.convert_package(R,p,sources.rule_of(p),texts,'2032-01-22')
   self.assertEqual((np,ns),(3,2));stamp=g['readerStamp'];self.assertEqual(stamp['cycle'],'2032-01-22');self.assertEqual(stamp['version'],R.READING)
   self.assertEqual({s['sha256'] for s in stamp['sources']},{hashlib.sha256(v).hexdigest() for v in bodies.values()})
   for f in g['features']:
    if f['properties'].get('sog')=='airway':self.assertEqual(f['properties']['htmlSource']['sha256'],hashlib.sha256(bodies['routes']).hexdigest())
   with self.assertRaises(Refusal):common.convert_package(R,p,sources.rule_of(p),dict(texts),'2032-01-22')

 def test_shared_runtime_dependency_is_in_distributed_zip(self):
  import publish_dist
  needed={'tools/aip/published_columns.py','tools/aip/scoped_annex.py','tools/aip/paired_cover.py','tools/aip/package.py','tools/aip/common.py','tools/aip/html_tables.py','tools/aip/readers/annex_package.py'}
  self.assertTrue(needed<=publish_dist.named_tools())

 def test_unknown_declaration_is_not_executable(self):
  for k,v in [('publishedColumns',[8]),('pointSpans',[1]),('coordinateFormat','eval'),('datumOwner','guess'),('coverStyle','guess')]:
   m,p=source();p['layout'][k]=v
   with self.assertRaises(Refusal):R.read(m,p)

if __name__=='__main__':unittest.main()
