"""Invented holding symbols; no publisher font or chart is included."""
import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import vfr_glyph_holds as R

# Two invented octagons form a ring, with a different winding for the hole.
def polygon(points):return [['m',points[0]]]+[['l',p] for p in points[1:]]+[['h']]
OUTER=[[0,.1],[.1,0],[.9,0],[1,.1],[1,.4],[.9,.5],[.1,.5],[0,.4]]
INNER=[[.02,.105],[.02,.395],[.105,.48],[.895,.48],[.98,.395],[.98,.105],[.895,.02],[.105,.02]]
RING=polygon(OUTER)+polygon(INNER)
TRI=polygon([[0,0],[.6,0],[.3,.55]])

def glyph(index,commands,matrix,origin,token):
    points=[p for c in commands for p in c[1:]]
    xs=[p[0] for p in points];ys=[p[1] for p in points]
    placed=[[origin[0]+matrix[0]*x+matrix[2]*y,origin[1]+matrix[1]*x+matrix[3]*y]
            for x in (min(xs),max(xs)) for y in (min(ys),max(ys))]
    bbox=[min(p[0] for p in placed),min(p[1] for p in placed),max(p[0] for p in placed),max(p[1] for p in placed)]
    return dict(index=index,commands=copy.deepcopy(commands),fontToken=token,fillRgba=[20,20,20,255],embedded=1,
                unicodeError=0,generated=0,renderMode=0,fontSize=1,matrix=[*matrix,*origin],origin=origin,bbox=bbox)

def native():
    gs=[glyph(1,RING,[100,0,0,100],[50,50],'a'),
        glyph(2,TRI,[0,20,-20,0],[100,44],'b'),glyph(3,TRI,[0,-20,20,0],[100,106],'b'),
        glyph(4,RING,[50,0,0,50],[300,400],'a'),
        glyph(5,TRI,[0,10,-10,0],[325,397],'b'),glyph(6,TRI,[0,-10,10,0],[325,428],'b')]
    return dict(schema=1,sizePt=[600,800],glyphs=gs,labels=[dict(text='Visual Holding Pattern',bbox=[40,30,160,40])],
                viewports=[{'/BBox':[0,800,600,200],'/Measure':{'/Subtype':'/GEO'}}])

class HoldingGlyphs(unittest.TestCase):
    def test_ring_arrows_and_explicit_limits(self):
        n=native();before=copy.deepcopy(n);r=R.read(n)
        self.assertEqual(r['warnings'],[]);self.assertEqual(len(r['holds']),1)
        h=r['holds'][0];self.assertEqual(h['diagramDirection'],'clockwise');self.assertEqual(len(h['arrows']),2)
        self.assertEqual(len(h['contoursPdf']),2);self.assertIsNone(h['geographicGeometry'])
        self.assertIsNone(h['flightCenterline']);self.assertFalse(r['complete']);self.assertFalse(r['georeferencingApplied'])
        self.assertEqual(n,before)
    def test_template_uses_no_font_name_or_character(self):
        n=native()
        for g in n['glyphs']:g['fontToken']='opaque-'+g['fontToken'];g['text']='arbitrary';g['unicode']=999
        self.assertEqual(len(R.read(n)['holds']),1)
    def test_independent_native_box_must_agree(self):
        n=native();n['glyphs'][3]['bbox'][0]+=.3
        self.assertEqual(R.read(n)['holds'],[])
    def test_missing_arrows_does_not_invent_direction(self):
        n=native();n['glyphs']=n['glyphs'][:4];r=R.read(n)
        self.assertEqual(len(r['holds']),1);self.assertEqual(r['holds'][0]['diagramDirection'],'unknown')
    def test_wrong_ring_shape_is_not_matched(self):
        n=native();n['glyphs'][3]['commands'][1][1][0]+=.01
        self.assertEqual(R.read(n)['holds'],[])
        n=native()
        # Equal winding would paint a disk, rather than a ring with a hole.
        for j in (0,3):n['glyphs'][j]['commands']=polygon(OUTER)+polygon(INNER[::-1])
        self.assertEqual(R.read(n)['holds'],[])
    def test_no_georeference_or_legend_guess(self):
        for key in ('labels','viewports'):
            n=native();n[key]=[];self.assertEqual(R.read(n)['holds'],[])
    def test_unqualified_embedding_and_flags(self):
        for key,value in [('embedded',0),('generated',True),('renderMode',1),('unicodeError',1)]:
            n=native();n['glyphs'][0][key]=value;self.assertEqual(R.read(n)['holds'],[])
    def test_invalid_input_is_bounded_and_refused(self):
        for n in (None,{},dict(schema=True),dict(schema=1,glyphs=[{}]*501,sizePt=[600,800])):
            self.assertEqual(R.read(n)['holds'],[])
        n=native();n['viewports']=[{'/Measure':[]}];self.assertEqual(R.read(n)['holds'],[])
        n=native();n['glyphs'][0]['commands'][0][1][0]=float('nan');self.assertEqual(R.read(n)['holds'],[])
    def test_reflection_changes_sense_without_joining_or_refitting(self):
        n=native()
        for j in (3,4,5):
            g=n['glyphs'][j];m=g['matrix'];origin=[600-g['origin'][0],g['origin'][1]]
            n['glyphs'][j]=glyph(g['index'],g['commands'],[-m[0],m[1],-m[2],m[3]],origin,g['fontToken'])
        r=R.read(n);self.assertEqual(r['warnings'],[])
        self.assertEqual(r['holds'][0]['diagramDirection'],'counterclockwise')
    def test_font_units_and_singular_matrix_are_not_guessed(self):
        for key,value in [('fontSize',2),('matrix',[0,0,0,0,0,0])]:
            n=native();n['glyphs'][3][key]=value;self.assertEqual(R.read(n)['holds'],[])

    def test_duplicate_identity_is_refused(self):
        n=native();n['glyphs'][-1]['index']=1;self.assertEqual(R.read(n)['holds'],[])

if __name__=='__main__':unittest.main()
