"""Invented source-only SID/STAR, ownership, geometry, damage and inclusive bounds."""
import copy,hashlib,json,pathlib,re,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_description_html as R,proc_stream_html as C
from proc_reader_contract import dump
FIX=ROOT/'tests/fixtures/procedure_authors/description_html'
def source(kind='SID'):
 body=(FIX/(kind.lower()+'-invented.html')).read_bytes()
 names={'cover':'COVER.html','gen':'eAIP/GEN.html','datum':'eAIP/DATUM.html','points':'eAIP/POINTS.html','menu':'eAIP/MENU.html'}
 ref={k:(FIX/(k+'-invented.html')).read_bytes()for k in names}
 p={'country':'Inventedland','publisher':'Fixture AIS','members':{'body':'eAIP/AD.html',**names}}
 return body,ref,p
def read(kind='SID',body=None):
 b,r,p=source(kind);return R.read(b if body is None else body,kind=kind,reference=r,profile=p)
def large_route(n):
 b,_,_=source();s=b.decode();rows=re.findall(r'<tr>.*?</tr>',s);data=[]
 for i in range(n):data.append(rows[3]if i==0 else rows[4].replace('002',f'{i+1:03d}'))
 return (s.split('<h4>')[0]+'<h4>1.4.4 SIDs RWY 02</h4><table>'+rows[1]+rows[2]+''.join(data)+'</table></body></html>').encode()
class DescriptionHTML(unittest.TestCase):
 def test_sid_shape_positions_true_geometry_and_original_hashes(self):
  b,r,p=source();v=R.read(b,kind='SID',reference=r,profile=p);t=v['tables'][0]
  self.assertEqual(set(v),{'kind','tables','warnings','source'});self.assertEqual(t['name'],'ZANA1A');self.assertEqual(t['runways'],['02']);self.assertEqual(t['legs'][0]['alt'],{'type':'min','ft':6400});self.assertEqual(t['legs'][2]['lat'],25+1/60);self.assertTrue(t['chart_data']['geometry']['checks'][0]['pass']);self.assertEqual(t['status'],'doubt')
  self.assertEqual(v['source']['sha256'],hashlib.sha256(b).hexdigest());self.assertEqual(v['source']['cycle'],'2032-01-22');self.assertFalse(v['source']['memberEditionVerified']);self.assertNotIn('page',v['source']);self.assertTrue(all('page'not in c for l in t['legs']for c in l['sourceCells']))
 def test_both_geographical_directions_have_independent_geometry_proof(self):
  b,r,p=source();r['points']=r['points'].replace(b'250000N',b'TEMP').replace(b'250100N',b'250000N').replace(b'TEMP',b'250100N');b=b.replace(b'000 / (000.0)',b'180 / (180.0)');v=R.read(b,kind='SID',reference=r,profile=p);self.assertTrue(v['tables'][0]['chart_data']['geometry']['checks'][0]['pass'])
 def test_star_owns_spanned_arinc_cell_and_no_runway_is_guessed(self):
  v=read('STAR');t=v['tables'][0];self.assertEqual(len(t['legs']),2);self.assertEqual(t['runways'],[]);self.assertEqual(t['legs'][0]['alt'],{'type':'at','ft':7000});self.assertIsNone(t['legs'][1]['true']);self.assertEqual(t['legs'][1]['sourceCells'][0]['row'],3)
 def test_unsigned_altitude_and_speed_remain_unknown_and_warn(self):
  b,_,_=source();b=b.replace(b'+ 6400',b'5000');v=read(body=b);self.assertIsNone(v['tables'][0]['legs'][0]['alt']);self.assertTrue(any('unread-altitude'in w for w in v['warnings']))
  for speed,value in [('- 220',220),('+ 220',None),('220',None)]:
   b,_,_=source();b=b.replace(b'<td>+ 6400</td><td>-</td>',('<td>+ 6400</td><td>'+speed+'</td>').encode());self.assertEqual(read(body=b)['tables'][0]['legs'][0]['kt'],value)
 def test_damaged_row_refuses_its_route_without_a_successful_prefix(self):
  b,_,_=source();v=read(body=b.replace(b'<td>003</td>',b'<td>004</td>'));self.assertEqual(v['tables'],[]);self.assertIn('ZANA1A',v['refused'])
  v=read(body=b.replace(b'<td>TF</td>',b'<td>RF</td>',1));self.assertEqual(v['tables'],[])
 def test_missing_position_is_not_filled_and_conflicts_are_retained(self):
  b,r,p=source();r['points']=r['points'].replace(b'250100N',b'999999N');v=R.read(b,kind='SID',reference=r,profile=p);self.assertIsNone(v['tables'][0]['legs'][2]['lat']);self.assertIn('ZANAB',v['source']['coordinateConflicts'])
 def test_printed_rounding_reuses_registry_and_keeps_real_conflicts_unknown(self):
  b,r,p=source();extra=b'<tr><td>ZANAA</td><td>250000.0N 0400000.4E</td></tr>';r['points']=r['points'].replace(b'</table>',extra+b'</table>');v=R.read(b,kind='SID',reference=r,profile=p);self.assertIn('ZANAA',v['source']['coordinateReconciled']);self.assertAlmostEqual(v['tables'][0]['legs'][1]['lon'],40+.4/3600)
  b,r,p=source();extra=b'<tr><td>ZANAA</td><td>250001N 0400000E</td></tr>';r['points']=r['points'].replace(b'</table>',extra+b'</table>');v=R.read(b,kind='SID',reference=r,profile=p);self.assertIn('ZANAA',v['source']['coordinateConflicts']);self.assertIsNone(v['tables'][0]['legs'][1]['lat'])
 def test_star_owner_changes_or_overruns_refuse(self):
  b,r,p=source('STAR');b=b.replace(b'rowspan="2"',b'rowspan="8"');self.assertEqual(R.read(b,kind='STAR',reference=r,profile=p)['tables'],[])
  b,r,p=source('STAR');b=b.replace(b'rowspan="2"',b'rowspan="1"').replace(b'<tr><td>To ZANAB',b'<tr><td>[OTHER1R]</td><td>To ZANAB');self.assertEqual(R.read(b,kind='STAR',reference=r,profile=p)['tables'],[])
 def test_explicit_own_route_navigation_and_conflict(self):
  b,r,p=source('STAR');b=b.replace(b'Invented applicability note',b'RNAV 1 required.');v=R.read(b,kind='STAR',reference=r,profile=p);self.assertEqual({l['navigationSpecification']for l in v['tables'][0]['legs']},{'RNAV 1'})
  b,r,p=source();b=b.replace(b'Invented applicability note',b'RNP 1 required.');v=R.read(b,kind='SID',reference=r,profile=p);self.assertTrue(all(l['navigationSpecification']is None for l in v['tables'][0]['legs']))
 def test_formal_altitude_prose_must_agree(self):
  b,r,p=source('STAR');b=b.replace(b'at FL 070',b'at FL 080');v=R.read(b,kind='STAR',reference=r,profile=p);self.assertIsNone(v['tables'][0]['legs'][0]['alt']);self.assertIn('formal-constraint',v['tables'][0]['partial']['unread'])
 def test_hidden_heading_or_changed_coding_never_grants_a_route(self):
  b,_,_=source()
  for a,z in [(b'<h4>',b'<h4 hidden>'),(b'<table><tr><td colspan="2">ZANAA',b'<table hidden><tr><td colspan="2">ZANAA')]:self.assertEqual(read(body=b.replace(a,z))['tables'],[])
 def test_reference_menu_ownership_cycle_and_datum_refusals(self):
  for field,a,z in [('menu',b'AD.html',b'OTHER.html'),('cover',b'22 JAN 2032',b'45 JAN 2032'),('cover',b'01 JAN 2032',b'01 FEB 2032'),('datum',b'WGS84',b'ED50'),('gen',b'Fixture AIS',b'Other AIS')]:
   b,r,p=source();r[field]=r[field].replace(a,z)
   with self.assertRaises(ValueError):R.read(b,kind='SID',reference=r,profile=p)
 def test_explicit_member_date_cannot_be_ignored(self):
  for metadata in ('<meta name="EM.effectiveDateStart" content="2032-02-19">','<meta name="EM.effectiveDateStart" content="2032-01-22">'*2,'<meta name="EM.effectiveDateStart" content="2032-13-45">'):
   b,r,p=source();b=b.replace(b'<html>',('<html><head>'+metadata+'</head>').encode())
   with self.assertRaises(ValueError):R.read(b,kind='SID',reference=r,profile=p)
 def test_two_declarations_share_code_and_a_bad_route_is_isolated(self):
  b,r,p=source();s=b.decode();table=s[s.rfind('<table>'):s.rfind('</table>')+8];second=table.replace('ZANAA 1A [ZANA1A]','ZANAC 1B [ZANA1B]').replace('<td>TF</td>','<td>RF</td>',1);v=read(body=s.replace('</body>',second+'</body>').encode());self.assertEqual(len(v['tables']),1);self.assertEqual(v['refused'],['ZANA1B'])
  for country in ('Inventedland','Fiction Republic'):
   b,r,p=source();r['cover']=r['cover'].replace(b'Inventedland',country.encode());p['country']=country;self.assertTrue(R.read(b,kind='SID',reference=r,profile=p)['tables'])
 def test_body_datum_override_cannot_be_replaced_by_global_gen(self):
  b,r,p=source();b=b.replace(b'</body>',b'<p>Datum:</p><p>ED50</p></body>')
  with self.assertRaises(ValueError):R.read(b,kind='SID',reference=r,profile=p)
 def test_coding_resumes_after_explicit_appendix_refuses(self):
  b,_,_=source();tail=b'<tr><td colspan="2">Conventional description</td><td colspan="10">Lateral: invented description.</td></tr>'
  b=b.replace(b'</table></body>',tail+b'</table></body>');v=read(body=b);self.assertEqual(len(v['tables']),1);self.assertTrue(v['tables'][0]['chart_data']['appendix'])
  b=b.replace(b'</table></body>',b'<tr>'+b'<td>004</td>'+b'<td>-</td>'*11+b'</tr></table></body>');self.assertEqual(read(body=b)['tables'],[])
 def test_exact_256_legs_then_one_more_refuses(self):
  self.assertEqual(len(read(body=large_route(256))['tables'][0]['legs']),256)
  with self.assertRaises(ValueError):read(body=large_route(257))
 def test_exact_128_routes_then_one_more_refuses(self):
  b,_,_=source();s=b.decode();table=s[s.rfind('<table>'):s.rfind('</table>')+8]
  def many(n):return (s.split('<h4>')[0]+'<h4>1.4.4 SIDs RWY 02</h4>'+''.join(table.replace('ZANAA 1A [ZANA1A]',f'Z{i:04d} 1A [Q{i:04d}]')for i in range(n))+'</body></html>').encode()
  self.assertEqual(len(read(body=many(128))['tables']),128)
  with self.assertRaises(ValueError):read(body=many(129))
 def test_exact_output_and_total_input_bounds_then_one_beyond(self):
  b,r,p=source();v=R.read(b,kind='SID',reference=r,profile=p);size=len(dump(v))
  with patch.object(R,'MAX_OUTPUT',size):self.assertEqual(R.read(b,kind='SID',reference=r,profile=p),v)
  with patch.object(R,'MAX_OUTPUT',size-1),self.assertRaises(ValueError):R.read(b,kind='SID',reference=r,profile=p)
  total=len(b)+sum(map(len,r.values()))
  with patch.object(R,'MAX_TOTAL',total):self.assertTrue(R.read(b,kind='SID',reference=r,profile=p)['tables'])
  with patch.object(R,'MAX_TOTAL',total-1),self.assertRaises(ValueError):R.read(b,kind='SID',reference=r,profile=p)
 def test_pure_replay_with_and_without_products_and_base(self):
  b,r,p=source();saved=copy.deepcopy((b,r,p));before=dump(R.read(b,kind='SID',reference=r,profile=p))
  with tempfile.TemporaryDirectory()as name:
   for s in ('proc/old.json','sia/base/points.json','sia/vfr/output.json'):
    f=pathlib.Path(name)/s;f.parent.mkdir(parents=True,exist_ok=True);f.write_text('{broken previous product')
   with patch('builtins.open',side_effect=AssertionError('IO')),patch('socket.socket',side_effect=AssertionError('network')):after=dump(R.read(b,kind='SID',reference=r,profile=p))
  self.assertEqual(before,after);self.assertEqual((b,r,p),saved)
 def test_new_original_bytes_get_new_identity(self):
  b,r,p=source();v=R.read(b+b' ',kind='SID',reference=r,profile=p);self.assertNotEqual(v['source']['sha256'],read()['source']['sha256'])
 def test_fixture_manifest_covers_only_invented_documents(self):
  m=json.loads((FIX/'sources.json').read_text(encoding='utf-8'));self.assertEqual({x['fixture']for x in m},{x.name for x in FIX.glob('*.html')});self.assertTrue(all(x['reference'].startswith('Page inventée,')for x in m))
class StreamBounds(unittest.TestCase):
 def test_exact_eight_mib_input_then_one_more(self):
  b=b'<html><body></body></html>';b+=b' '*(C.MAX_BYTES-len(b));self.assertTrue(C.capture(b))
  with self.assertRaises(ValueError):C.capture(b+b' ')
 def test_exact_fact_and_layout_cells_then_one_more(self):
  for cls,n in [('',16384),(' class="CenteredTable"',4096)]:
   def many(k):return ('<table'+cls+'><tr>'+'<td></td>'*k+'</tr></table>').encode()
   self.assertTrue(C.capture(many(n)))
   with self.assertRaises(ValueError):C.capture(many(n+1))
 def test_exact_text_bound_then_unread_without_prefix(self):
  a=C.capture(('<table><tr><td>'+'x'*4000+'</td></tr></table>').encode());self.assertEqual(a['unreadText'],0)
  a=C.capture(('<table><tr><td>'+'x'*4001+'</td></tr></table>').encode());self.assertTrue(a['tables'][0]['unqualified']);self.assertEqual(a['tables'][0]['rows'][0][0]['text'],'')
 def test_exact_tag_length_then_one_more(self):
  base='<div a="'+'x'*2000+'" b="'+'x'*2000+'" c="';tag=base+'x'*(4096-len(base)-2)+'">'
  self.assertTrue(C.capture((tag+'</div>').encode()))
  with self.assertRaises(ValueError):C.capture((tag[:-2]+'x">'+'</div>').encode())
 def test_comment_and_entity_mark_bounds(self):
  for token in ('<!--x-->','&amp;__'):
   n=160000;b=(token*n).encode();self.assertTrue(C.capture(b))
   with self.assertRaises(ValueError):C.capture(b+token.encode())
 def test_exact_table_count_then_next_refuses(self):
  b=b'<table><tr><td></td></tr></table>'
  self.assertEqual(len(C.capture(b*256)['tables']),256)
  with self.assertRaises(ValueError):C.capture(b*257)
 def test_accumulated_text_bound_counts_each_retained_owner(self):
  b=b'<div><h2><span>Invented bounded heading</span></h2></div>';r=C.capture(b);n=r['textCharacters'];self.assertGreater(n,len('Invented bounded heading'))
  with patch.object(C,'MAX_CAPTURE_TEXT',n):self.assertEqual(C.capture(b),r)
  with patch.object(C,'MAX_CAPTURE_TEXT',n-1),self.assertRaises(ValueError):C.capture(b)
 def test_hostile_unfinished_markup_and_depth_refuse(self):
  for b in (b'<a'*5000,b'<a href="'+b'x'*5000,b'<div>'*65+b'</div>'*65,b'<!ENTITY malicious "anything">',b'<div class="sdParams" hidden hidden>invented</div>'):
   with self.assertRaises(ValueError):C.capture(b)
if __name__=='__main__':unittest.main()
