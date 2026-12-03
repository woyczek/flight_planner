"""Invented vector diagram family; all names, dimensions and paths fabricated."""
import copy
import math
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import vfr_circuit_vectors as R


def native():
    return {'schema':1,'sizePt':[600,800],
            'labels':[{'text':'VISUAL CIRCUIT RWY 09/27 - RECOMMENDED TURNS TO BASE LEG'}],
            'paths':[{'object':17,'stroke':True,'fillRule':0,'stroke_rgba':[40,45,150,255],
                      'fill_rgba':[0,0,0,255],'widthPt':2.,'dashPt':[],
                      'commands':[['m',[100,100]],['c',[100,500],[500,500],[500,100]]]}]}


class CircuitVectors(unittest.TestCase):
    def test_exact_native_commands_and_unknown_semantics(self):
        n=native();r=R.read(n);self.assertEqual(len(r['traces']),1);self.assertFalse(r['warnings'])
        t=r['traces'][0];self.assertEqual(t['commandsPdf'],n['paths'][0]['commands'])
        self.assertEqual(r['runwaysMentioned'],['09','27']);self.assertIsNone(t['runwayAssignment'])
        self.assertEqual(t['direction'],'unknown');self.assertIsNone(t['geographicGeometry']);self.assertIsNone(t['altitudes'])
        self.assertFalse(r['complete']);self.assertIn('clipping-and-occlusion',r['unread'])
        n['paths'][0]['commands'][0][1][0]=200
        self.assertEqual(t['commandsPdf'][0][1][0],100)

    def test_known_curve_and_explicit_pdf_error_bound(self):
        t=R.read(native())['traces'][0];s=t['segmentsPdf'][0]
        self.assertEqual(s[0],[100,100]);self.assertEqual(s[-1],[500,100]);self.assertNotEqual(s[0],s[-1])
        def distance(p,a,b):
            ux,uy=b[0]-a[0],b[1]-a[1];vx,vy=p[0]-a[0],p[1]-a[1]
            length=math.hypot(ux,uy)
            if length and 0<=ux*vx+uy*vy<=length*length:return abs(ux*vy-uy*vx)/length
            return min(math.dist(p,a),math.dist(p,b))
        errors=[]
        for k in range(1001):
            q=k/1000;p=[100+1200*q*q-800*q*q*q,100+1200*q-1200*q*q]
            errors.append(min(distance(p,a,b) for a,b in zip(s,s[1:])))
        self.assertLessEqual(max(errors),.25);self.assertEqual(t['sampleErrorPt'],.25)

    def test_moves_and_open_ends_never_get_a_bridge(self):
        n=native();n['paths'][0]['commands'] += [['m',[150,250]],['l',[200,300]]]
        segments=R.read(n)['traces'][0]['segmentsPdf'];self.assertEqual(len(segments),2)
        self.assertEqual(segments[1],[[150,250],[200,300]])
        self.assertNotEqual(segments[0][-1],segments[1][0])

    def test_explicit_close_only(self):
        n=native();n['paths'][0]['commands'].append(['h'])
        s=R.read(n)['traces'][0]['segmentsPdf'][0];self.assertEqual(s[0],s[-1])

    def test_roads_frames_and_dashes_are_not_relabelled(self):
        for change in [{'stroke_rgba':[0,175,240,255]},{'widthPt':1.4},{'dashPt':[3.,2.]},{'fillRule':2},
                       {'commands':[['m',[50,50]],['l',[550,50]],['l',[550,750]],['l',[50,750]],['h']]}]:
            n=native();n['paths'][0].update(change);self.assertEqual(R.read(n)['traces'],[])

    def test_wrong_or_ambiguous_template_is_refused(self):
        for labels in [[],[{'text':'VISUAL APPROACH CHART - ICAO'}],native()['labels']*2]:
            n=native();n['labels']=labels;self.assertEqual(R.read(n)['traces'],[])

    def test_invalid_native_geometry_is_not_partially_kept(self):
        for command in [['x'],['c',[0,0],[1,1]],['l',[float('nan'),1]],['m',[True,1]]]:
            n=native();n['paths'][0]['commands'].append(command);self.assertEqual(R.read(n)['traces'],[])
        n=native();n['paths'][0]['commands'][0]=['l',[100,100]]
        self.assertEqual(R.read(n)['traces'],[])

    def test_clipping_is_not_guessed(self):
        n=native();n['paths'][0]['commands'][1][1]=[100,900]
        self.assertEqual(R.read(n)['traces'],[])

    def test_inputs_and_sample_limits(self):
        for n in [None,{}, {'schema':True}, {'schema':1,'sizePt':[float('inf'),800]}]:
            self.assertEqual(R.read(n)['traces'],[])
        n=native();n['paths']*=5001
        self.assertEqual(R.read(n)['traces'],[])

    def test_crossings_and_equal_endpoints_do_not_merge_objects(self):
        n=native();p=copy.deepcopy(n['paths'][0]);p['object']=23;n['paths'].append(p)
        r=R.read(n);self.assertEqual(len(r['traces']),2)
        self.assertEqual([t['sourceObject'] for t in r['traces']],[17,23])


class NativeAcquisition(unittest.TestCase):
    def test_invented_pdf_through_the_real_bounded_child(self):
        import importlib.util
        import json
        import tempfile
        if not importlib.util.find_spec('pypdfium2'):
            self.skipTest('optional native PDFium is absent')
        import pdf_guard
        from aip_capture import staged_pdf
        stream=(b'BT /F1 10 Tf 30 760 Td (VISUAL CIRCUIT RWY 09/27 - RECOMMENDED TURNS TO BASE LEG) Tj ET\n'
                b'0.2 0.2 0.6 RG 2 w 100 100 m 100 500 500 500 500 100 c S\n'
                b'0 0.7 0.95 RG 1.5 w 50 50 m 550 50 l S\n')
        objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
                 b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
                 b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
                 b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'endstream']
        pdf=b'%PDF-1.4\n';offsets=[]
        for number,obj in enumerate(objects,1):
            offsets.append(len(pdf));pdf+=str(number).encode()+b' 0 obj\n'+obj+b'\nendobj\n'
        start=len(pdf);pdf+=b'xref\n0 6\n0000000000 65535 f \n'
        pdf+=b''.join(f'{o:010d} 00000 n \n'.encode() for o in offsets)
        pdf+=b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n'+str(start).encode()+b'\n%%EOF'
        with tempfile.TemporaryDirectory() as folder:
            with staged_pdf(pdf,Path(folder)) as (data,path):
                got=pdf_guard.read_text(data,path,count=1,child=Path(__file__).resolve().parents[1]/'tools'/'pdf_vfr_vectors_child.py')
        parsed=R.read(json.loads(got['texts'][0]))
        self.assertEqual(len(parsed['traces']),1);self.assertEqual(parsed['warnings'],[])
        self.assertEqual(parsed['traces'][0]['commandsPdf'][0],['m',[100.,100.]])
        self.assertEqual(parsed['traces'][0]['commandsPdf'][1],['c',[100.,500.],[500.,500.],[500.,100.]])


if __name__=='__main__':unittest.main()
