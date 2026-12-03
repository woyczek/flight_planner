"""Invented positioned OCR pages, without publisher text or coordinates."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_narrative_star as R


def word(text,x,y,width=None):
    return dict(text=text,x0=x,x1=x+(width or len(text)*4),top=y,bottom=y+8,confidence=.95)

def pages():
    def p(n,ws):return dict(schema=1,page=n,sizePt=[600,800],status='ocr-unverified',words=[word(f'AD 2-ZZZZ-STAR-08L26R - {n}',20,20),word('09 JAN 2030',20,35),*ws])
    return [p(1,[word('WGS84 datum',30,600),word('ALTITUDES (ELEVATION AND HEIGHT) ARE IN FEET',30,620)]),
            p(2,[word('STAR NAME',200,100),word('PROCEDURE',350,100),word('AXOP1A',210,140),
                 word('From AXOPA at or above 5000.',330,135),word('To AXOPB at or above 4000,',330,155),word('maximum speed 190 KIAS.',330,175),
                 word('WAYPOINT COORDINATES',300,200),word('WP ID',255,220),word('Latitude',330,220),word('Longitude',425,220),
                 word('AXOPA',250,240),word('N51 00 00.0',320,240),word('E003 00 00.0',420,240),
                 word('AXOPB',250,260),word('N510100.0',320,260),word('E0030000.0',420,260),word('AIRAC AMDT 01/2030',20,750)])]

def find(p,text):return next(w for w in p[1]['words'] if w['text']==text)


class NarrativeStar(unittest.TestCase):
    def test_source_fields_and_unverified_status(self):
        p=pages();before=copy.deepcopy(p);r=R.read(p)
        self.assertEqual(r['warnings'],[]);self.assertEqual((r['icao'],r['runways'],r['printedDate']),('ZZZZ',['08L','26R'],'2030-01-09'))
        self.assertEqual(len(r['points']),2);self.assertEqual(r['points'][0]['precisionSec'],[.1,.1])
        self.assertEqual(r['points'][0]['datum'],'WGS84');self.assertAlmostEqual(r['points'][1]['lat'],51+1/60)
        proc=r['procedures'][0];self.assertEqual((proc['name'],proc['from'],proc['to']),('AXOP1A','AXOPA','AXOPB'))
        self.assertEqual(proc['fromAltitude'],dict(op='>=',value=5000,unit='FT'))
        self.assertEqual(proc['maximumSpeed'],dict(op='<=',value=190,unit='KIAS',at='AXOPB'))
        self.assertIsNone(proc['pathTerminator']);self.assertFalse(r['complete']);self.assertTrue(r['verificationRequired'])
        self.assertEqual(proc['status'],'ocr-unverified');self.assertEqual(p,before)
    def test_independent_reading_is_not_a_character_substitution(self):
        p=pages();w=find(p,'From AXOPA at or above 5000.');w['text']='FromAXOPAatorabove5ooo.'
        w['alternatives']=[dict(text='From AXOPA at or above 5000.',confidence=.91)]
        r=R.read(p);self.assertEqual(r['procedures'][0]['fromAltitude']['value'],5000)
        self.assertIn('5ooo',r['procedures'][0]['sourceWords'][0]['text'])
        w['alternatives']=[];self.assertEqual(R.read(p)['procedures'],[])
    def test_conflicting_numeric_readings_refuse_procedure(self):
        p=pages();w=find(p,'From AXOPA at or above 5000.');w['alternatives']=[dict(text='From AXOPA at or above 6000.',confidence=.99)]
        r=R.read(p);self.assertEqual(r['procedures'],[]);self.assertEqual(len(r['points']),2)
    def test_conflicting_coordinate_readings_refuse_table(self):
        p=pages();find(p,'N510100.0')['alternatives']=[dict(text='N510200.0',confidence=.99)]
        self.assertEqual(R.read(p)['points'],[])
    def test_coordinate_letters_are_never_changed_to_digits(self):
        p=pages();find(p,'N510100.0')['text']='N51O1OO.O';self.assertEqual(R.read(p)['points'],[])
    def test_mixed_identities_or_dates_are_refused(self):
        for a,b in [('ZZZZ','ZZZY'),('09 JAN 2030','10 JAN 2030')]:
            p=pages()
            for w in p[0]['words']:w['text']=w['text'].replace(a,b)
            self.assertEqual(R.read(p)['points'],[])
    def test_no_default_datum_or_altitude_unit(self):
        r=R.read([pages()[1]]);self.assertIsNone(r['points'][0]['datum'])
        self.assertIsNone(r['procedures'][0]['fromAltitude']['unit'])
        self.assertIn('coordinate-datum',r['unread']);self.assertIn('altitude-unit',r['unread'])
    def test_duplicate_headers_or_shifted_coordinate_cell_are_refused(self):
        p=pages();p[1]['words'].append(copy.deepcopy(find(p,'Latitude')));self.assertEqual(R.read(p)['points'],[])
        p=pages();find(p,'N510100.0')['top']+=7;find(p,'N510100.0')['bottom']+=7
        self.assertEqual(R.read(p)['points'],[])
    def test_extra_or_unknown_prose_is_never_discarded(self):
        p=pages();p[1]['words'].append(word('THEN TURN LEFT',330,185));self.assertEqual(R.read(p)['procedures'],[])
        p=pages();find(p,'To AXOPB at or above 4000,')['text']='To AXOPC at or above 4000,';self.assertEqual(R.read(p)['procedures'],[])
    def test_printed_identity_cannot_be_replaced_by_a_filename(self):
        p=pages()
        for q in p:q['words']=q['words'][1:];q['filename']='AD 2-ZZZZ-STAR-08L26R.pdf'
        self.assertEqual(R.read(p)['points'],[])
    def test_invalid_input_and_bounds(self):
        for p in (None,[],pages()*3):self.assertEqual(R.read(p)['points'],[])
        for key,val in [('page',True),('sizePt',[float('nan'),800]),('status','verified')]:
            p=pages();p[0][key]=val;self.assertEqual(R.read(p)['points'],[])
        p=pages();p[1]['words'][0]['text']='A'*401;self.assertEqual(R.read(p)['points'],[])
    def test_translation_and_scale_do_not_change_data(self):
        p=pages()
        for q in p:
            q['sizePt']=[v*1.2+20 for v in q['sizePt']]
            for w in q['words']:
                for key in ('x0','x1','top','bottom'):w[key]=w[key]*1.2+10
        r=R.read(p);self.assertEqual(len(r['procedures']),1);self.assertEqual(r['points'][0]['lat'],51)
    def test_low_confidence_is_unread(self):
        p=pages();find(p,'AXOPA')['confidence']=.1;self.assertEqual(R.read(p)['points'],[])
    def test_duplicate_point_and_invalid_dms_are_refused(self):
        p=pages();find(p,'AXOPB')['text']='AXOPA';self.assertEqual(R.read(p)['points'],[])
        for value in ('N516000.0','N510060.0','N910000.0'):
            p=pages();find(p,'N510100.0')['text']=value;self.assertEqual(R.read(p)['points'],[])
    def test_southern_and_western_hemispheres(self):
        p=pages()
        for w in p[1]['words']:
            if w['text'].startswith('N51'):w['text']='S'+w['text'][1:]
            if w['text'].startswith('E003'):w['text']='W'+w['text'][1:]
        r=R.read(p);self.assertEqual(r['points'][0]['lat'],-51);self.assertEqual(r['points'][0]['lon'],-3)

    def test_explicit_transition_and_pbn_context(self):
        p=pages();p[0]['words'] += [word('TRANSITION ALTITUDE',230,70,80),word('18000',270,85),word('NEARBY INFO',315,78,40),
                                   word('PBN INFO',100,110,40),word('RNAV1 GNSS REQUIRED.',65,125,110)]
        r=R.read(p);self.assertEqual(r['transitionAltitude'],{'value':18000,'unit':'FT'})
        self.assertEqual(r['navigationRequirement'],{'specification':'RNAV 1','sensor':'GNSS','required':True})
        self.assertNotIn('transition-altitude',r['unread']);self.assertNotIn('PBN-requirements',r['unread'])
    def test_conflicting_context_remains_unread(self):
        p=pages();value=word('18000',270,85);value['alternatives']=[{'text':'19000','confidence':.99}]
        p[0]['words'] += [word('TRANSITION ALTITUDE',230,70,80),value]
        r=R.read(p);self.assertNotIn('transitionAltitude',r);self.assertIn('transition-altitude',r['unread'])
        self.assertEqual(len(r['procedures']),1)
    def test_unscoped_or_other_navigation_text_is_not_permission(self):
        p=pages();p[0]['words'] += [word('RNAV1 GNSS REQUIRED.',65,125,110)]
        self.assertNotIn('navigationRequirement',R.read(p))
        p[0]['words'] += [word('PBN INFO',100,110,40)]
        p[0]['words'][-2]['text']='RNP1 GNSS REQUIRED.'
        self.assertNotIn('navigationRequirement',R.read(p))


class OCRChild(unittest.TestCase):
    def call(self,width=600):
        import pdf_guard
        from aip_capture import staged_pdf
        try:pdf_guard.require('ocr')
        except pdf_guard.PdfError as e:self.skipTest(str(e))
        stream=b'BT /F1 24 Tf 50 700 Td (INVENTED OCR TEXT) Tj ET'
        objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
                 f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} 800] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>'.encode(),
                 b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream']
        pdf=b'%PDF-1.4\n';offsets=[]
        for i,obj in enumerate(objects,1):offsets.append(len(pdf));pdf+=str(i).encode()+b' 0 obj\n'+obj+b'\nendobj\n'
        start=len(pdf);pdf+=b'xref\n0 6\n0000000000 65535 f \n'+b''.join(f'{o:010d} 00000 n \n'.encode() for o in offsets)
        pdf+=b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n'+str(start).encode()+b'\n%%EOF'
        with tempfile.TemporaryDirectory() as temp:
            with staged_pdf(pdf,Path(temp)) as (data,path):return pdf_guard.read_text(data,path,count=1,child=ROOT/'tools/pdf_ocr_words_child.py')
    def test_real_child_on_an_invented_pdf(self):
        p=json.loads(self.call()['texts'][0]);self.assertEqual(p['status'],'ocr-unverified')
        self.assertTrue(p['words']);self.assertTrue(all('alternatives' in w for w in p['words']))
    def test_oversized_page_is_refused_before_rendering(self):
        import pdf_guard
        with self.assertRaises(pdf_guard.PdfError):self.call(10000)

if __name__=='__main__':unittest.main()
