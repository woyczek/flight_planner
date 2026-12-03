"""Invented navaid-reference gaps, malformed point barriers and bounded source join."""
from pathlib import Path
import re,sys,time,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import airnav_eaip as A
import aip_html_navaid_join as H
import proc_geometry as G
FIX=ROOT/'tests/fixtures/enr_navaid_join'
def placed():return (FIX/'routes.html').read_text(encoding='utf-8')
def reference():return (FIX/'navaids.html').read_text(encoding='utf-8')
def blank():return re.sub(r'515700[.]0N\s*0070000[.]0W','\N{NO-BREAK SPACE}',placed())
def joined(page=None,ref=None,**kw):return A.parse_enr33(blank() if page is None else page,navaid_page=reference() if ref is None else ref,datum=kw.get('datum','WGS84'),datum_reference=kw.get('datum_reference','GEN 2.1.3, invented edition 2030-01-01'))

class NavaidJoin(unittest.TestCase):
    def test_raw_navaid_contract_and_no_coordinate_datum_inference(self):
        value=H.read(reference());self.assertEqual(set(value),{'navaids','unread'});self.assertEqual(value['unread'],[]);self.assertEqual(value['navaids']['TSD'],{'id':'TSD','kind':'DVORDME','latDms':'515700.0N','lonDms':'0070000.0W'})
    def test_empty_reference_is_joined_by_identifier_and_kind(self):
        self.assertEqual(A.parse_enr33(blank()),[]);edges=joined();self.assertEqual(len(edges),1);self.assertEqual((edges[0]['a']['id'],edges[0]['b']['id']),('TSD','TSTAC'));self.assertAlmostEqual(edges[0]['a']['lat'],51.95);self.assertAlmostEqual(edges[0]['a']['lon'],-7)
    def test_joined_distance_agrees_with_published_leg(self):
        e=joined()[0];_,distance=G.bearing_nm((e['a']['lat'],e['a']['lon']),(e['b']['lat'],e['b']['lon']));self.assertLessEqual(abs(distance-e['nm']),max(.25,.02*e['nm']))
    def test_printed_direction_and_levels_are_unchanged(self):
        a=A.parse_enr33(placed())[0];b=joined()[0];self.assertEqual(a,b);self.assertEqual(b['dir'],'F');self.assertEqual(b['levelDirections'],{'F':['odd']})
    def test_datum_is_required_with_a_reference(self):
        for args in ({'datum':None},{'datum':'ED50'},{'datum_reference':''},{'datum_reference':'x'*201}):
            with self.assertRaises(ValueError):joined(**args)
    def test_kind_identifier_or_position_conflict_cannot_resolve_reference(self):
        for ref in (reference().replace('DVORDME','NDB'),reference().replace('>TSD<','>ABC<'),reference().replace('515700.0N','516700.0N')):
            with self.assertRaises(ValueError):joined(ref=ref)
    def test_conflicting_occurrences_are_all_unread(self):
        other=reference().replace('515700.0N','525700.0N');v=H.read(reference()+other);self.assertEqual(v['navaids'],{});self.assertEqual(v['unread'],['TSD'])
        with self.assertRaises(ValueError):joined(ref=reference()+other)
    def test_duplicate_identical_reference_is_not_a_conflict(self):self.assertEqual(len(joined(ref=reference()+reference())),1)
    def test_hidden_reference_is_not_a_position(self):
        ref=reference().replace('Table-row-type-3','Table-row-type-3 deleted')
        with self.assertRaises(ValueError):joined(ref=ref)
    def test_invalid_pole_or_longitude_never_resolves(self):
        for old,new in [('515700.0N','900001.0N'),('0070000.0W','1800001.0W'),('515700.0N','515760.0N')]:
            with self.assertRaises(ValueError):joined(ref=reference().replace(old,new))
    def test_nonblank_position_is_never_replaced(self):
        self.assertEqual(joined(page=placed(),ref=reference().replace('515700.0N','525700.0N')),A.parse_enr33(placed()))
    def test_unresolved_blank_fix_is_not_relabelled_as_navaid(self):
        with self.assertRaises(ValueError):joined(page=blank().replace('TEST DVOR/DME (TSD)','INVENTED FIX'))
    def test_conversion_refuses_silently_incomplete_source(self):
        p44=(ROOT/'frame/aerodb/test/fixtures/airnav/EI-ENR-4.4-extract.html').read_text(encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'ENR 4.1'):A.convert(p44,blank(),'2030-01-01')
        geo,_,count=A.convert(p44,blank(),'2030-01-01',navaid_page=reference(),datum='WGS84',datum_reference='GEN 2.1.3, invented edition');self.assertEqual(count,1);self.assertTrue(any(f['properties'].get('sog')=='airway' for f in geo['features']))
    def test_unread_middle_point_is_a_barrier(self):
        original=placed();point=next(m for m in A._TOK.finditer(original) if m['name']=='TSTAC');start=original.rfind('<tr',0,point.start());end=original.index('</tr>',point.end())+5;middle=original[start:end].replace('523000N','invalid');last=original[start:end].replace('TSTAC','FINAL').replace('523000N','530000N');v=A.parse_enr33(original[:start]+middle+last+original[end:]);self.assertEqual(v,[])
    def test_script_markup_is_not_joined(self):
        s='<script>'+blank()+'</script>'+placed();prepared=H.fill(s,reference(),datum='WGS84',datum_reference='GEN 2.1.3, invented edition');self.assertEqual(prepared,s)
    def test_exact_input_bound_and_one_over(self):
        page=blank();page+=' '*(H.MAX_CHARS-len(page));started=time.monotonic();self.assertTrue(H.fill(page,reference(),datum='WGS84',datum_reference='GEN 2.1.3, invented edition'));self.assertLess(time.monotonic()-started,5)
        with self.assertRaises(ValueError):H.fill(page+'x',reference(),datum='WGS84',datum_reference='GEN 2.1.3, invented edition')
    def test_exact_output_bound_and_one_less(self):
        v=H.fill(blank(),reference(),datum='WGS84',datum_reference='GEN 2.1.3, invented edition');limit=len(v)
        with patch.object(H,'MAX_OUTPUT_CHARS',limit):self.assertEqual(H.fill(blank(),reference(),datum='WGS84',datum_reference='GEN 2.1.3, invented edition'),v)
        with patch.object(H,'MAX_OUTPUT_CHARS',limit-1):
            with self.assertRaises(ValueError):joined()
    def test_object_and_join_bounds(self):
        with patch.object(H,'MAX_NAVAIDS',1):self.assertEqual(len(joined()),1)
        with patch.object(H,'MAX_NAVAIDS',1):
            with self.assertRaises(ValueError):joined(ref=reference()+reference())
        with patch.object(H,'MAX_JOINS',0):
            with self.assertRaises(ValueError):joined()
    def test_actual_navaid_count_limit_and_one_over(self):
        page=reference();start=page.index('<tr ');end=page.index('</tr>',start)+5;row=page[start:end];many='<table>'+row*H.MAX_NAVAIDS+'</table>';self.assertLessEqual(len(many),H.MAX_CHARS);self.assertEqual(len(H.read(many)['navaids']),1)
        with self.assertRaises(ValueError):H.read('<table>'+row*(H.MAX_NAVAIDS+1)+'</table>')
    def test_actual_join_count_limit_and_one_over(self):
        row='<tr class="Table-row-type-2"><td>x</td><td><span class="Significant-point-description">TEST DVOR/DME (TSD)</span></td><td colspan="3">&nbsp;</td></tr>'
        def page(n):return '<table id="Z999" class="ENR-table">'+row*n+'</table>'
        many=page(H.MAX_JOINS);self.assertLessEqual(len(many),H.MAX_CHARS);self.assertEqual(H.fill(many,reference(),datum='WGS84',datum_reference='GEN 2.1.3, invented edition').count('515700.0N'),H.MAX_JOINS)
        with self.assertRaises(ValueError):H.fill(page(H.MAX_JOINS+1),reference(),datum='WGS84',datum_reference='GEN 2.1.3, invented edition')
    def test_invalid_nonblank_point_prevents_partial_conversion(self):
        page=placed().replace('515700.0N','invalid')
        with self.assertRaises(ValueError):H.has_blank(page)
    def test_input_types(self):
        for value in (None,[],42):
            with self.assertRaises(ValueError):H.read(value)

if __name__=='__main__':unittest.main()
