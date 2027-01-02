"""Invented visible-history/cell fixtures; no original excerpt or host counts."""
import builtins,copy,hashlib,io,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip import history_annex as H,package,common
from aip.readers import detached_package as R
from aip.common import Refusal
from aip.sets import Rule
from test_detached_numbered_reuse import row,invented as old_invented


def seal(m):
 out=package.MemberTexts();out.update(m)
 for k,v in m.items():
  sources=[{'sha256':hashlib.sha256(s.encode()).hexdigest(),'bytes':len(s.encode())}for s in (v if isinstance(v,list)else[v])]
  out.origins[k]=sources if isinstance(v,list)else sources[0]
 return out


def invented(flow='FB',split=False):
 m,p=old_invented(flow);p.update(id='invented_history',zone='zz',file='invented_{amendment}_{deposit}.geojson',contents=['points','airways'],kind='enr',licence='personal')
 p['members']={'cover':'cover.html','gen':'eAIP/gen.html','datum':'eAIP/datum.html','points':'eAIP/points.html','edition':'history.html','menu':'menu.html','routes':['eAIP/routes.html']}
 p['layout'].update(tableStyle='history-numbered',routeLayout='history-numbered',coverStyle='history-table',authorityStatement='Inland AIS publishes Inland.')
 m['cover']='<h2>Inland Inland AIS</h2><p>Publication date: 01-01-2032</p><p>AIP AMDT 01/32: Complete edition</p>'
 header=row(['Publication date','Effective date','Short Description'])
 dates=['01 JAN 2032','22 JAN 2032'];desc='Non-AIRAC AMDT 1-32; 0 invented changes;'
 entry='<tr><td rowspan="2">'+dates[0]+'</td><td rowspan="2">'+dates[1]+'</td></tr>'+row([desc])if split else row(dates+[desc])
 m['edition']='<h2>Inland Inland AIS</h2><table class="Table-all-0-left">'+header+entry+'</table>'
 m['gen']='<h2>GEN 0.1 PREFACE</h2><p>Inland AIS publishes Inland.</p>'
 m['menu']='<div style="display:none">'+''.join('<a href="../edition/'+n+'">Invented link</a>'for role,values in p['members'].items()if role in ('gen','datum','points','routes')for n in (values if isinstance(values,list)else[values]))+'</div>'
 m['points']=m['points'].replace(row(H.N.POINT_HEADER),row(H.POINT_HEADER)).replace(row(['1','2','3','4']),'')
 route=m['routes'][0].replace(row(H.N.ROUTE_HEADER,[2,1,1,1,2,1,1]),row(H.HEADER,[2,1,1,1,2,1,1])).replace('ENR 3.2 ROUTES','ENR-3.2 ROUTES').replace('000° / 180°','0° 1.0 NM').replace('1.0 NM</td><td colspan="1">UNL','</td><td colspan="1">UNL')
 for name,pos in [('ZALPA','200000N'),('ZBRAV','200100N'),('ZCHAR','200200N')]:route=route.replace(name+' '+pos,name+pos)
 m['routes']=[route]
 return seal(m),p


class HistoryReuse(unittest.TestCase):
 def test_both_flow_senses_source_positions_and_exact_contract(self):
  for flow in ('F','B','FB'):
   m,p=invented(flow);f=R.read(m,p);self.assertEqual(set(f),{'points','segments','extra','stats'});self.assertEqual(len(f['segments']),2);self.assertEqual({s['dir']for s in f['segments']},{flow});self.assertTrue(all(type(v)is int for v in f['stats'].values()));self.assertTrue(all(set(v)=={'id','lat','lon','remarks','htmlSource'} for v in f['points']))
   self.assertEqual([(v['lat'],v['lon'])for v in f['points']],[(20.,55.),(20.016667,55.),(20.033333,55.)])
   for s,indices in zip(f['segments'],[(3,4,5),(5,6,7)]):
    n=s['htmlSource'];self.assertEqual((n['fromRowIndex'],n['legRowIndex'],n['toRowIndex']),indices);self.assertEqual(n['sha256'],m.origins['routes'][0]['sha256']);self.assertNotIn('page',n);self.assertEqual(n['rawCells'][1],'0° 1.0 NM');self.assertEqual(n['rawCells'][2],'');self.assertIn('availability',s['incomplete'])
 def test_source_history_split_and_unsplit_dates(self):
  for split in (False,True):
   m,p=invented(split=split);self.assertEqual(R.identify(m,p)['latest'],{'date':'2032-01-22','amdt':'01/2032'});self.assertEqual(len(R.read(m,p)['segments']),2)
 def test_common_conversion_carries_raw_byte_identity_and_single_owner(self):
  m,p=invented();a=common.convert_package(R,p,Rule(p),m,'2032-01-22')[0];b=common.convert_package(R,p,Rule(p),m,'2032-01-22')[0];self.assertEqual(a,b);self.assertEqual(a['readerStamp']['version'],R.READING);self.assertEqual(a['readerStamp']['cycle'],'2032-01-22');self.assertEqual(len(a['readerStamp']['sources']),7)
  for v in a['features']:
   prop=v['properties']
   if prop.get('sog')in ('point','airway'):self.assertRegex(prop['htmlSource']['sha256'],r'^[0-9a-f]{64}$')
 def test_publication_is_not_substituted_for_effective_date(self):
  m,p=invented();self.assertEqual(R.identify(m,p)['latest']['date'],'2032-01-22')
  for role,a,b in [('cover','01-01-2032','23-01-2032'),('edition','22 JAN 2032','31 FEB 2032'),('edition','1-32','2-32'),('edition','Inland AIS','Foreign AIS'),('gen','publishes Inland.','publishes Abroad.'),('datum','geodetic reference datum.','geodetic reference datum except where indicated.')]:
   mm=copy.deepcopy(m);mm[role]=mm[role].replace(a,b)
   with self.assertRaises(Refusal,msg=(role,a,b)):R.read(mm,p)
 def test_duplicate_or_damaged_edition_and_spans_refuse(self):
  for split in (False,True):
   for old,new in [('01/32','01/33'),('Publication date:','Publication date: invalid Publication date:'),('rowspan="2"','rowspan="3"'),('Non-AIRAC AMDT','AIRAC AMDT')]:
    if 'rowspan'in old and not split:continue
    m,p=invented(split=split);role='cover'if old in ('01/32','Publication date:')else'edition';m[role]=m[role].replace(old,new)
    with self.assertRaises(Refusal,msg=(split,old)):R.read(m,p)
  m,p=invented();m['edition']=m['edition'].replace('</table>',row(['01 JAN 2032','22 JAN 2032','Non-AIRAC AMDT 1-32; duplicate;'])+'</table>')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_only_the_own_length_and_valid_two_positions_join(self):
  for old,new in [('0° 1.0 NM','0° 99.0 NM'),('0° 1.0 NM','0° 1.0 KM'),('0° 1.0 NM','0° 1.0'),('0° 1.0 NM','361° 1.0 NM'),('ZBRAV200100N','ZBRAV209900N'),('ZBRAV200100N','ZBRAV 200100N damaged')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(old,new);f=R.read(m,p);self.assertFalse(f['segments']);self.assertGreater(f['stats']['unread'],0)
  m,p=invented();m['routes'][0]=m['routes'][0].replace('<td colspan="1"></td><td colspan="1">UNL','<td colspan="1">1.0 NM</td><td colspan="1">UNL');self.assertFalse(R.read(m,p)['segments'])
 def test_qualified_title_variants_preserve_their_full_raw_scope(self):
  for title in ['Z901 (RNP4)','Z901 (RNP)','Z901 (RNAV 5 from ZALPA to ZCHAR)']:
   m,p=invented();m['routes'][0]=m['routes'][0].replace('Z901 (RNAV 5)',title);f=R.read(m,p);self.assertEqual(len(f['segments']),2);self.assertEqual({s['htmlSource']['routeTitle']for s in f['segments']},{title})
  for title in ['Z902 Other routes','Z902 (RNP 0)','Z902 (RNP 4 except ZALPA)','Z902 (RNAV 999)']:
   m,p=invented();needle=row(['Z901 (RNAV 5)'],[9]);m['routes'][0]=m['routes'][0].replace(needle,needle+row([title],[9]));f=R.read(m,p);self.assertFalse(f['segments']);self.assertGreater(f['stats']['unread'],0)
 def test_explicit_compact_units_read_bare_and_reversed_levels_do_not(self):
  for raw,want in [('FL390 4500FT Class C',(4500,39000)),('FL390 4500ft Class C',(4500,39000)),('FL390 4500 Class C',(None,None)),('FL100 FL200 Class A',(None,None)),('UNL FL150 CLASS A',(15000,None))]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace('UNL FL150 CLASS A',raw);self.assertEqual({(s['lower'],s['upper'])for s in R.read(m,p)['segments']},{want})
 def test_deleted_or_hidden_identity_does_not_qualify(self):
  for role,text in [('cover','AIP AMDT 01/32: Complete edition'),('gen','Inland AIS publishes Inland.'),('datum','All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System - 1984 (WGS-84) geodetic reference datum.')]:
   for attr in ['hidden','style="display:none"','class="AmdtDeletedAIRAC"']:
    m,p=invented();m[role]=m[role].replace(text,'<span '+attr+'>'+text+'</span>')
    with self.assertRaises(Refusal):R.read(m,p)
 def test_cell_contamination_does_not_bridge(self):
  for attr in ['hidden','style="visibility:hidden"','class="AmdtDeletedAIRAC"']:
   m,p=invented();m['routes'][0]=m['routes'][0].replace('ZBRAV200100N','<span '+attr+'>ZBRAV</span>200100N');self.assertFalse(R.read(m,p)['segments'])
 def test_datum_conflicts_named_unknown_and_missing_refuse(self):
  for text in ['Datum: ED50','Datum=unknown','Datum: see GEN 2.1','Datum:','Datum, Pulkovo 1942']:
   m,p=invented();m['routes'][0]='<p>'+text+'</p>'+m['routes'][0]
   with self.assertRaises(Refusal):R.read(m,p)
 def test_menu_membership_and_deleted_links(self):
  for old,new in [('routes.html','missing.html'),('<a href','<a hidden href')]:
   m,p=invented();m['menu']=m['menu'].replace(old,new)
   with self.assertRaises(Refusal):R.read(m,p)
  m,p=invented();self.assertEqual(len(R.read(m,p)['segments']),2)
 def test_provenance_missing_malformed_or_wrong_count_refuses(self):
  m,p=invented()
  for bad in [None,{},dict(m.origins,routes=[]),dict(m.origins,routes=[{'sha256':'bad','bytes':10}]),dict(m.origins,routes=[{'sha256':'a'*64,'bytes':True}])]:
   mm=copy.deepcopy(m);mm.origins=bad
   with self.assertRaises(Refusal):R.read(mm,p)
 def test_whole_source_member_exact_byte_bound_then_one_more(self):
  m,p=invented();m['routes'][0]+=' '*(H.N.MAX_MEMBER-len(m['routes'][0].encode()));m=seal(m);self.assertEqual(len(R.read(m,p)['segments']),2);m['routes'][0]+=' '
  with self.assertRaises(Refusal):R.read(m,p)
 def test_edition_count_exact_limit_then_one_more(self):
  for count in (H.MAX_EDITIONS,H.MAX_EDITIONS+1):
   m,p=invented();tail=''.join(row(['01 JAN 2031','22 JAN 2031','Non-AIRAC AMDT '+str(i)+'-31; fabricated;'])for i in range(1,count));m['edition']=m['edition'].replace('</table>',tail+'</table>')
   if count==H.MAX_EDITIONS:self.assertEqual(len(R.read(m,p)['segments']),2)
   else:
    with self.assertRaises(Refusal):R.read(m,p)
 def test_cell_and_json_budget_exact_then_one_more(self):
  for count in (H.MAX_CELL,H.MAX_CELL+1):
   m,p=invented();m['points']=m['points'].replace('Invented point note','x'*count)
   if count==H.MAX_CELL:self.assertEqual(len(R.read(m,p)['segments']),2)
   else:
    with self.assertRaises(Refusal):R.read(m,p)
  m,p=invented();f=R.read(m,p);size=len(json.dumps(f,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  for limit in (size,size-1):
   with patch.object(H,'MAX_JSON',limit):
    if limit==size:self.assertEqual(R.read(m,p),f)
    else:
     with self.assertRaises(Refusal):R.read(m,p)
 def test_no_io_base_or_prior_result_and_repeat_bytes(self):
  m,p=invented();dump=lambda v:json.dumps(v,ensure_ascii=False,sort_keys=True,allow_nan=False).encode();expected=dump(R.read(m,p))
  with tempfile.TemporaryDirectory()as d:
   root=pathlib.Path(d)
   for name in ['previous.json','aerodromes.json','proc/2032-01-22/ZZZZ.json']:
    path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('{"invented":true}')
   with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):
    self.assertEqual(dump(R.read(m,p)),expected);self.assertEqual(dump(R.read(m,p)),expected)
 def test_hidden_section_or_header_and_empty_class_are_closed_refusals(self):
  for old,new in [('<h2>ENR-3.2 ROUTES</h2>','<h2 hidden>ENR-3.2 ROUTES</h2>'),('Geodesic DIST NM','<span hidden>Geodesic DIST NM</span>'),('<td colspan="2">','<td class colspan="2">')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(old,new,1)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_no_unknown_structural_setting_or_ambiguous_menu_prefix(self):
  for field,value in [('coverStyle','guessed'),('tableStyle','guessed'),('routeLayout','guessed'),('directionColumns',[5,4])]:
   m,p=invented();p['layout'][field]=value
   with self.assertRaises(Refusal):R.read(m,p)
  m,p=invented();m['menu']+=m['menu'].replace('../edition/','../other/')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_contaminated_point_cannot_be_skipped_to_join_a_later_point(self):
  m,p=invented();leg=row(['','0° 1.0 NM','','UNL FL150 CLASS A','ODD ↓','EVEN ↑','RNP 5','Invented control condition'],[2]+[1]*7)
  text=m['routes'][0];where=text.rfind(leg);self.assertGreater(where,0);text=text[:where]+text[where+len(leg):];text=text.replace('ZBRAV200100N','<span hidden>ZBRAV</span>200100N').replace('ZCHAR200200N','ZCHAR200100.01N');m['routes']=[text];f=R.read(m,p);self.assertFalse(f['segments']);self.assertGreater(f['stats']['unread'],0)
 def test_candidate_country_has_its_own_invented_southern_fixture(self):
  root=pathlib.Path(__file__).resolve().parents[1];p=json.loads((root/'docs/technique/EAIP_MAURITIUS_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'));m,old=invented()
  m['cover']=m['cover'].replace('Inland Inland AIS',p['country']+' '+p['publisher']);m['edition']=m['edition'].replace('Inland Inland AIS',p['country']+' '+p['publisher']);m['gen']='<h2>GEN 0.1 PREFACE</h2><p>'+' '.join(p['layout']['authorityStatement'])+'</p>';m['menu']='<div>'+''.join('<a href="../edition/'+n+'">Invented link</a>'for role,values in p['members'].items()if role in ('gen','datum','points','routes')for n in (values if isinstance(values,list)else[values]))+'</div>'
  for role in ('points','routes'):
   m[role]=[s.replace('200000N','200000S').replace('200100N','200100S').replace('200200N','200200S')for s in m[role]]if isinstance(m[role],list)else m[role].replace('200000N','200000S').replace('200100N','200100S').replace('200200N','200200S')
  f=R.read(seal(m),p);self.assertEqual(len(f['segments']),2);self.assertEqual({s['dir']for s in f['segments']},{'FB'});self.assertTrue(all(v['lat']<0 for v in f['points']))
 def test_candidate_remains_unregistered_and_schema_gate_is_only_case_allocation(self):
  from aip import schema,sources
  root=pathlib.Path(__file__).resolve().parents[1];p=json.loads((root/'docs/technique/EAIP_MAURITIUS_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'));self.assertNotIn(p['id'],sources.load());self.assertEqual(schema.errors(p,json.loads((root/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))),['$.cases: number of items'])

if __name__=='__main__':unittest.main()
