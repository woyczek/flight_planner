"""Invented OCR route-chart labels and notes; all identities/values fictional."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import vfr_coordinate_blocks as R


def word(value,x,y,width=100):return {'text':value,'x0':x,'x1':x+width,'top':y,'bottom':y+10,'confidence':.95,'alternatives':[{'text':value,'confidence':.94}]}


def page():
    return {'schema':1,'page':1,'sizePt':[600,800],'status':'ocr-unverified','words':[
        word('ZZZZ AD 2.24.17 - 1',300,20,180),word('ARRIVAL AND',20,50,80),word('DEPARTURE',20,65,80),word('ROUTE CHART',20,80,80),
        word('ZOQAA',100,200,40),word('58°01\'02.3"N',80,215,80),word('017°03\'04.5"E',80,230,80),
        word('ZOQB',300,400,40),word('58°02\'03"N',280,415,80),word('017°04\'05"E',280,430,80),
        word('NOTES:',320,550,60),word('1. Arriving traffic should use overhead join at 1200 FT MSL',320,570,250),
        word('or higher. Avoid overflying the village Fictional NW of the',320,585,250),word('AD FABLE.',320,600,80),
        word('2. Other published condition.',320,625,200)]}


def find(p,value):return next(w for w in p['words'] if w['text']==value)


class CoordinateBlocks(unittest.TestCase):
    def test_explicit_coordinates_and_full_join_advice(self):
        p=page();before=copy.deepcopy(p);r=R.read(p);self.assertEqual(r['warnings'],[]);self.assertEqual(r['counts'],dict(coordinateBlocks=2,accepted=2,refused=0))
        a,b=r['points'];self.assertEqual(a['id'],'ZOQAA');self.assertEqual(a['precisionSec'],[.1,.1]);self.assertEqual(b['precisionSec'],[1,1]);self.assertIsNone(a['datum'])
        self.assertAlmostEqual(a['lat'],58+1/60+2.3/3600);self.assertEqual(r['joinAdvice']['minimumAltitude'],dict(value=1200,unit='FT',reference='MSL'))
        self.assertEqual(r['joinAdvice']['modality'],'should');self.assertEqual(r['joinAdvice']['avoid']['name'],'Fictional');self.assertEqual(p,before)
        self.assertFalse(r['complete']);self.assertTrue(r['verificationRequired']);self.assertEqual(a['status'],'ocr-unverified')
    def test_numeric_alternatives_must_not_conflict(self):
        p=page();w=find(p,'58°01\'02.3"N');w['alternatives'][0]['text']='58°01\'03.3"N';r=R.read(p);self.assertEqual(len(r['points']),1);self.assertEqual(len(r['unreadCoordinateBlocks']),1)
    def test_invalid_reading_is_retained_and_never_digit_repaired(self):
        p=page();w=find(p,'58°01\'02.3"N');w['text']='58°O1\'O2.3"N';r=R.read(p);self.assertEqual(len(r['points']),2);self.assertIn('O',r['points'][0]['sourceWords']['latitude']['text'])
        w['alternatives']=[];r=R.read(p);self.assertEqual(len(r['points']),1)
    def test_conflicting_names_and_ambiguous_nearby_labels(self):
        p=page();find(p,'ZOQAA')['alternatives'][0]['text']='ZOQAB';self.assertEqual(len(R.read(p)['points']),1)
        p=page();p['words'].append(word('OTHER',100,202,40));self.assertEqual(len(R.read(p)['points']),1)
    def test_no_datum_reporting_obligation_or_route_is_inferred(self):
        r=R.read(page());self.assertIsNone(r['points'][0]['datum']);self.assertEqual(r['points'][0]['role'],'named-chart-point');self.assertIn('route-and-circuit-geometry',r['unread']);self.assertNotIn('routes',r)
    def test_missing_longitude_and_wrong_placement_are_not_joined(self):
        p=page();p['words'].remove(find(p,'017°03\'04.5"E'));self.assertEqual(len(R.read(p)['points']),1)
        p=page();w=find(p,'017°03\'04.5"E');w['x0']+=60;w['x1']+=60;self.assertEqual(len(R.read(p)['points']),1)
    def test_graticule_minutes_are_not_point_coordinates(self):
        p=page();p['words'].extend([word('58°10\'N',200,300,50),word('017°20\'E',200,315,50)]);self.assertEqual(len(R.read(p)['points']),2)
    def test_join_advice_requires_entire_note_and_exact_reference(self):
        for old,new in [('or higher. Avoid','or lower. Avoid'),('1200 FT MSL','1200 FT AGL'),('AD FABLE.','AD FABLE. except when closed')]:
            p=page()
            for w in p['words']:
                w['text']=w['text'].replace(old,new)
                for a in w['alternatives']:a['text']=a['text'].replace(old,new)
            self.assertNotIn('joinAdvice',R.read(p));self.assertEqual(len(R.read(p)['points']),2)
    def test_conflicting_advice_number_stays_unread(self):
        p=page();find(p,'1. Arriving traffic should use overhead join at 1200 FT MSL')['alternatives'][0]['text']='1. Arriving traffic should use overhead join at 1300 FT MSL';self.assertNotIn('joinAdvice',R.read(p))
    def test_identity_title_and_filename(self):
        p=page();p['words']=p['words'][1:];p['filename']='ZZZZ AD 2.24.17.pdf';self.assertEqual(R.read(p)['points'],[])
        p=page();p['words'].append(word('ZZZY AD 2.24.17 - 1',300,35,180));self.assertEqual(R.read(p)['points'],[])
        p=page();find(p,'DEPARTURE')['top']+=50;find(p,'DEPARTURE')['bottom']+=50;self.assertEqual(R.read(p)['points'],[])
    def test_coordinate_ranges_and_explicit_glyphs(self):
        for bad in ['58°61\'02.3"N','58°01\'62.3"N','98°01\'02.3"N','58\'01\'02.3"N']:
            p=page();w=find(p,'58°01\'02.3"N');w['text']=bad;w['alternatives']=[];self.assertEqual(len(R.read(p)['points']),1)
    def test_translation_and_scale_invariance(self):
        p=page();p['sizePt']=[750,1000]
        for w in p['words']:
            for k in ('x0','x1','top','bottom'):w[k]=w[k]*1.2+10
        r=R.read(p);self.assertEqual(len(r['points']),2);self.assertIn('joinAdvice',r)
    def test_malformed_input_and_bounds(self):
        for value in (None,[],{},dict(schema=True)):self.assertEqual(R.read(value)['points'],[])
        p=page();p['words'][0]['confidence']=10**400;self.assertEqual(R.read(p)['points'],[])
        p=page();p['words'][0]['text']='X'*401;self.assertEqual(R.read(p)['points'],[])


if __name__=='__main__':unittest.main()
