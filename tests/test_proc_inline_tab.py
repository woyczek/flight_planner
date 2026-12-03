"""Invented serial coding rows on the Croatian STAR table structure.
No source names, source text or source coordinates are fixtures.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import proc_inline_tab as R

HEADER = ['INVENTED STANDARD ARRIVAL RWY 27',
          'Serial number Route Path descriptor Waypoint name Flyover Course Magnetic variation Distance Turn direction Altitude Speed Remarks NAV SPEC']
ROWS = ['010 AXOPA 9Z IF AXOPA -- 6°W - -- - -',
        '020 TF AXOPB - 6°W 8.5 083° - +7000 - -', '(077.0°T)',
        '030 TF AXOPC -6 ° W 1 1 . 2 R 084° -FL140 -210 IAF', '(078.0°T)', 'RNAV 1']


class SerialCoding(unittest.TestCase):
    def parse(self, rows=ROWS, header=HEADER, **kw):
        return R.parse(header + rows, **kw)

    def test_exact_published_cells(self):
        r=self.parse();self.assertEqual(r['warnings'], []);self.assertEqual(len(r['tables']), 1)
        t=r['tables'][0];self.assertEqual((t['name'],t['kind'],t['runways']), ('AXOPA 9Z','STAR',['27']))
        self.assertEqual(t['navigationSpecifications'], ['RNAV 1'])
        a,b,c=t['legs'];self.assertIsNone(a['nm']);self.assertIsNone(a['crs']);self.assertIsNone(a['alt'])
        self.assertEqual((b['nm'],b['crs'],b['true'],b['magneticVariation']), (8.5,83.,77.,-6.))
        self.assertEqual(b['alt'], {'type':'min','ft':7000})
        self.assertEqual((c['nm'],c['turn'],c['kt']), (11.2,'R',210))
        self.assertEqual(c['alt'], {'type':'max','ft':14000});self.assertEqual(c['speed'], {'type':'max','kt':210})
        self.assertIn('IAF', c['remark']);self.assertIsNone(c['lat']);self.assertIsNone(c['lon'])

    def test_empty_cells_moved_by_glyph_order(self):
        rows=ROWS[:1]+['020 TF AXOPB -- - - 083° 6°W 8.5 R','(077.0°T)']
        r=self.parse(rows);self.assertFalse(r['warnings']);leg=r['tables'][0]['legs'][1]
        self.assertEqual((leg['nm'],leg['turn']), (8.5,'R'));self.assertIsNone(leg['alt']);self.assertIsNone(leg['kt'])

    def test_bad_rows_refuse_entire_procedure(self):
        for old,new in [('020','040'),('083°','999°'),('8.5','NaN'),('+7000','strange'),('-210','210'),('030 TF','030 QQ')]:
            with self.subTest(new=new):
                rows=[r.replace(old,new) for r in ROWS];got=self.parse(rows)
                self.assertEqual(got['tables'],[]);self.assertTrue(got['warnings'])

    def test_kind_not_invented(self):
        h=HEADER.copy();h[0]='INVENTED CODING RWY 27'
        self.assertEqual(self.parse(header=h)['tables'], [])
        self.assertEqual(self.parse(header=h,kind_hint='SID')['tables'][0]['kind'], 'SID')
        self.assertEqual(self.parse(kind_hint='SID')['tables'], [])

    def test_second_block_is_independent(self):
        rows=ROWS+['010 AXOPD 8B IF AXOPD -- 6°W - -- - -','020 TF AXOPE - 6°W 2.0 090° - - - -','(084.0°T)']
        got=self.parse(rows);self.assertEqual([len(t['legs']) for t in got['tables']], [3,2])

    def test_orphan_leg_never_becomes_a_remark(self):
        self.assertEqual(self.parse(ROWS+['TF AXOPD 6.0'])['tables'], [])

    def test_bounds_and_malformed_inputs(self):
        for rows in [None,[None],['x']*10001,['x'*1000001]]:
            self.assertFalse(R.detect(rows));self.assertEqual(R.parse(rows)['tables'], [])

    def test_no_course_or_multiple_course_is_not_inferred(self):
        for rows in [[r for r in ROWS if r!='(077.0°T)'], ROWS+['(078.0°T)']]:
            self.assertEqual(self.parse(rows)['tables'], [])


class NativeCells(unittest.TestCase):
    def rows(self):
        return [['010','AXOPA 9Z','IF','AXOPA','-','-','6°W','-','-','-','-','-',''],
                ['020','','TF','AXOPB','-','083° (077.0°T)','6°W','8.5','R','+7000','-210','IAF','RNAV 1']]

    def test_cells_keep_source_and_all_published_fields(self):
        rows=self.rows();r=R.parse_cells(rows,'STAR',['27']);self.assertFalse(r['warnings'])
        t=r['tables'][0];self.assertEqual(t['navigationSpecifications'],['RNAV1'])
        b=t['legs'][1];self.assertEqual((b['nm'],b['turn'],b['alt'],b['speed']), (8.5,'R',{'type':'min','ft':7000},{'type':'max','kt':210}))
        self.assertEqual(b['sourceCells'],rows[1]);self.assertIsNone(b['lat'])

    def test_glyph_or_missing_cell_rejects_whole_block(self):
        for col,value in [(9,'\ufffe'),(10,'210'),(2,'TTF'),(3,''),(5,'083°')]:
            rows=self.rows();rows[1][col]=value
            self.assertEqual(R.parse_cells(rows,'STAR')['tables'],[])
        self.assertEqual(R.parse_cells([self.rows()[0],self.rows()[1][:-1]],'STAR')['tables'],[])

    def test_only_typed_cells_compact_spaces(self):
        rows=self.rows();rows[0][0]='0 1 0';rows[0][1]='A X O P A 9 Z';rows[1][2]='T F';rows[1][7]='8 . 5'
        self.assertEqual(R.parse_cells(rows,'STAR')['tables'][0]['legs'][1]['nm'],8.5)

    def test_bound_and_orphan(self):
        self.assertTrue(R.parse_cells(self.rows()[1:],'STAR')['warnings'])
        for rows,kind,rwy in [(None,'STAR',[]),([], 'APP',[]),([], 'SID',['bad']),([['x']*13]*10001,'STAR',[])]:
            self.assertEqual(R.parse_cells(rows,kind,rwy)['tables'],[])


class NativePositions(unittest.TestCase):
    def payload(self):
        import proc_serial_positions as P
        chars=[]
        def line(value,x,y):
            start=x-2*len(value)
            for i,c in enumerate(value):chars.append({'text':c,'bbox':[start+4*i,y-3,start+4*i+3,y+3]})
        for j,label in enumerate(P.LABELS):line(label,50+45*j,500)
        for i,row in enumerate(NativeCells().rows()):
            for j,text in enumerate(row):
                if j==5 and ' ' in text:
                    a,b=text.split(' ',1);line(a,50+45*j,450-30*i);line(b,50+45*j,439-30*i)
                else:line(text,50+45*j,450-30*i)
        return {'schema':1,'chars':chars}

    def test_header_measures_columns_without_page_constants(self):
        import proc_serial_positions as P
        payload=self.payload();rows=P.cells(payload)
        self.assertEqual(rows,NativeCells().rows())
        for c in payload['chars']:
            c['bbox']=[c['bbox'][0]+100,c['bbox'][1]+80,c['bbox'][2]+100,c['bbox'][3]+80]
        self.assertEqual(P.cells(payload),rows)
        self.assertEqual(len(R.parse_cells(rows,'STAR',['27'])['tables']),1)

    def test_only_a_proven_native_hyphen_is_decoded(self):
        import proc_serial_positions as P
        self.assertEqual(P.native_character('\ufffe',1,2,0), '-')
        for flags in [(0,2,0),(-1,2,0),(1,0,0),(1,2,1),(True,2,0)]:
            self.assertEqual(P.native_character('\ufffe',*flags),'\ufffe')
        self.assertEqual(P.native_character('?',1,2,0),'?')

    def test_bad_positions_are_refused(self):
        import proc_serial_positions as P
        for payload in [{'schema':1,'chars':[]},{'schema':1,'chars':[{'text':'x','bbox':[0,0,float('nan'),1]}]}, {'schema':1,'chars':[{'text':'x','bbox':[2,0,1,1]}]}, {'schema':1,'chars':[{}]*50001}]:
            with self.assertRaises((ValueError, StopIteration)):P.cells(payload)


if __name__ == '__main__':
    unittest.main()
