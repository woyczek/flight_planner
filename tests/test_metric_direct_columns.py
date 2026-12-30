"""Invented metric HTML originals; shared layout, not national source excerpts."""
import builtins,copy,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=['tools','tests']
from test_direct_route_rows import invented,route_table
from test_published_html_columns import row
from test_choice_html_reuse import bound
from aip.readers import annex_package as R
from aip import direct_route_rows as D,presentation_attrs as P
from aip.common import Refusal,convert_package
from aip.sets import Rule

CONV=('Route designator Name of Significant points Coordinates RCP/RSP specification','Track MAG VOR RDL ↓/↑ DIST (COP)','Upper limits Lower limits Minimum altitude Airspace classification','Lateral limits KM','Direction of Cruising Levels','Navigation accuracy requirement',D.LAST)
RNAV=(D.FIRST,'Way-point IDENT of VOR/DME BRG & DIST ELEV DME Antenna','Geodesic DIST KM','Upper limits Lower limits Airspace classification','Direction of Cruising Levels','Navigation accuracy requirement',D.LAST)
def scene(kind='geodesic',reverse=False):
 m,p=invented();p['layout'].update(directVariant='metric-columns',datumCapture='cell-alignment',publishedColumns=[9]);old=route_table();header=row(list(CONV if kind=='combined'else RNAV),spans=[2,1,1,1,2,1,1],downs=[2,2,2,2,1,2,2])+row(['Odd','Even'])+row([str(i)for i in range(1,8)])
 table='<table fmname="ENR.TABLE">'+header+row(['Z901 ( RNP )','Invented availability','Invented restriction'],spans=[2,6,1])
 for i,name in enumerate(('ZAAAB','ZAAAC','ZAAAD')):
  distance='000° T / 180° T 1.85 KM'if kind=='combined'else'1.85';band='FL 460 FL 260 2600 M Class: A';odd='↑'if reverse else'↓';even='↓'if reverse else'↑'
  v=['▲',name+' 450'+str(i)+'00N 1000000E',distance,band,'30',odd,even,'NIL','Invented note']if kind=='combined'else['▲',name+' 450'+str(i)+'00N 1000000E','NIL',distance,band,odd,even,'NIL','Invented note']
  if i==2:v[2 if kind=='combined'else 3]=''
  table+=row(v)
 table+='</table>';table=table.replace('Z901 ( RNP )','Z901 ( RNP )<span class="sdParams" style="display:none">fixture metadata</span>');m['routes'][0]=m['routes'][0].replace(old,table);return m,p

class Metric(unittest.TestCase):
 def test_two_layouts_both_directions_positions_and_explicit_units(self):
  for kind in ('combined','geodesic'):
   for rev in (False,True):
    m,p=scene(kind,rev);r=R.read(bound(m),p);self.assertEqual(len(r['segments']),2);s=r['segments'][0];self.assertEqual((s['a']['lat'],s['b']['lat']),(45,45.016667));self.assertAlmostEqual(s['nm'],1.85/1.852);self.assertEqual((s['lower'],s['upper']),(26000,46000));self.assertEqual(s['levelDirections'],{'B':['odd'if rev else'even'],'F':['even'if rev else'odd']});self.assertIsNone(s['trk']);self.assertIsNone(s['navSpec']);self.assertIn('Invented availability',s['htmlSource']['routeRemarks']);self.assertEqual(s['magneticTracksByDirection'],{});self.assertEqual(s['trueTracks'],[0,180]if kind=='combined'else[])
 def test_a_second_country_changes_only_declaration_and_original_authority(self):
  for country in ('Arcadia','Borealia'):
   m,p=scene();p['country']=country
   for role,v in m.items():m[role]=[s.replace('Arcadia',country)for s in v]if isinstance(v,list)else v.replace('Arcadia',country)
   self.assertEqual(len(R.read(bound(m),p)['segments']),2)
 def test_no_unit_or_true_reference_is_guessed(self):
  for a,b in [('1.85 KM','1.852'),('° T','° M'),('Geodesic DIST KM','Geodesic DIST NM')]:
   m,p=scene('combined'if a!='Geodesic DIST KM'else'geodesic');m['routes'][0]=m['routes'][0].replace(a,b);self.assertFalse(R.read(bound(m),p)['segments'])
 def test_damaged_position_or_printed_measurement_breaks_chain(self):
  for a,b in [('450100N','990100N'),('1.85','90.0')]:
   m,p=scene();m['routes'][0]=m['routes'][0].replace(a,b);self.assertFalse(R.read(bound(m),p)['segments'])
 def test_unknown_title_or_span_is_not_an_owner(self):
  for a,b in [('Z901 ( RNP )','Other routes'),('colspan="6"','colspan="5"')]:
   m,p=scene();m['routes'][0]=m['routes'][0].replace(a,b);self.assertFalse(R.read(bound(m),p)['segments'])
 def test_damaged_direction_never_guesses_from_track(self):
  for replacement in ('MAYBE','<del>↓</del>','<span class="AmdtDeletedNon-AIRAC">↓</span>'):
   m,p=scene('combined');m['routes'][0]=m['routes'][0].replace('>↓<','>'+replacement+'<');s=R.read(bound(m),p)['segments'][0];self.assertNotIn('dir',s);self.assertIn('direction',s['incomplete'])
 def test_minimum_metres_do_not_replace_fl_limits(self):
  self.assertEqual(D.metric_band('FL 460 FL 260 2600 M Class: A'),(26000,46000));self.assertEqual(D.metric_band('460 260 2600 M Class: A'),(None,None));self.assertEqual(D.metric_band('FL 260 FL 460 Class: A'),(None,None))
 def test_duplicate_presentation_attrs_are_opt_in_and_not_facts(self):
  m,p=scene();m['datum']=m['datum'].replace('</body>','<table><tr><td align="left" align="center" valign="top" valign="bottom">Invented units</td></tr></table></body>');self.assertEqual(len(R.read(bound(m),p)['segments']),2)
  q=copy.deepcopy(p);q['layout'].pop('datumCapture')
  with self.assertRaises(Refusal):R.read(bound(m),q)
 def test_semantic_duplicate_attributes_and_excess_attributes_refuse(self):
  for extra in ('id="a" id="b"','rowspan="1" rowspan="2"','class="x" class="deleted"',' '.join('data-k'+str(i)+'="x"'for i in range(25))):
   m,p=scene();m['routes'][0]=m['routes'][0].replace('<td','<td '+extra,1)
   with self.assertRaises(Refusal):R.read(bound(m),p)
 def test_presentation_capture_never_edits_original_or_hash(self):
  m,p=scene();m['datum']=m['datum'].replace('<p>Datum','<p>Datum');original=m['datum'];P.capture(original);self.assertEqual(m['datum'],original)
 def test_deleted_point_cell_is_not_a_valid_prefix(self):
  m,p=scene();m['routes'][0]=m['routes'][0].replace('ZAAAC 450100N','<span class="AmdtDeletedNon-AIRAC">ZAAAC</span> 450100N');r=R.read(bound(m),p);self.assertFalse(r['segments']);self.assertGreater(r['stats']['unread'],0)
 def test_unknown_deletion_style_is_not_hidden_by_alignment_mode(self):
  m,p=scene();m['routes'][0]=m['routes'][0].replace('ZAAAC','<span class="AmdtDeletedFuture">ZAAAC</span>')
  with self.assertRaises(Refusal):R.read(bound(m),p)
 def test_common_conversion_preserves_raw_hash_and_true_observations(self):
  m,p=scene('combined');p.update(file='fixture_{amendment}_{deposit}.geojson',id='fixture',zone='zz',contents=['points','airways']);p['members']={k:k for k in m};b=bound(m);out=convert_package(R,p,Rule(p),b,'2032-01-23');edges=[f for f in out[0]['features']if f['geometry']['type']=='LineString'];self.assertEqual(len(edges),2);self.assertEqual(edges[0]['properties']['trueTracks'],[0,180]);self.assertIn(b.origins['routes'][0]['sha256'],json.dumps(edges))
 def test_pure_repeat_and_no_base_or_prior_output_reads(self):
  m,p=scene();b=bound(m);expected=json.dumps(R.read(b,p),sort_keys=True)
  with patch.object(builtins,'open',side_effect=AssertionError('IO forbidden')),patch.object(pathlib.Path,'read_bytes',side_effect=AssertionError('product forbidden')):self.assertEqual(json.dumps(R.read(b,p),sort_keys=True),expected)
  self.assertEqual(json.dumps(R.read(b,p),sort_keys=True),expected)
 def test_actual_cell_limit_and_one_more_for_metric_variant(self):
  m,p=scene();base=sum(sum(len(row['cells'])for row in t['rows'])for body in (m['points'],*m['routes'])for t in D.SourceTables(body,True).tables);whole,tail=divmod(100000-base,64);extra='<table>'+row(['x']*64)*whole+(row(['x']*tail)if tail else'')+'</table>';m['points']=m['points'].replace('</body>',extra+'</body>');self.assertEqual(R.read(bound(m),p)['stats']['cells'],100000);m['points']=m['points'].replace('</body>','<table><tr><td>x</td></tr></table></body>')
  with self.assertRaises(Refusal):R.read(bound(m),p)
 def test_deleted_datum_never_qualifies_the_reference(self):
  m,p=scene();m['datum']=m['datum'].replace('Datum: WGS84','<del>Datum: WGS84</del>')
  with self.assertRaises(Refusal):R.read(bound(m),p)
 def test_unrelated_amended_units_do_not_erase_intact_datum(self):
  m,p=scene();m['datum']=m['datum'].replace('</body>','<table><tr><td>Speed</td><td><del>old units</del>knots</td></tr></table></body>');self.assertEqual(len(R.read(bound(m),p)['segments']),2)
 def test_closed_variant_and_datum_options(self):
  for key in ('directVariant','datumCapture'):
   m,p=scene();p['layout'][key]='invented-unknown'
   with self.assertRaises(Refusal):R.read(bound(m),p)
if __name__=='__main__':unittest.main()
