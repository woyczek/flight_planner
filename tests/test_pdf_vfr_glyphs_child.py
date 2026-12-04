"""Actual guarded glyph-child replay of an invented PDF and embedded font."""
import json,sys,tempfile,unittest
from importlib.metadata import version,PackageNotFoundError
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import pdf_guard as G
import vfr_glyph_holds as R
FIXTURE=ROOT/'tests/fixtures/vfr_glyph_child/invented-holds.pdf'
class ChildReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for name in ('pypdf','pypdfium2'):
            try:have=version(name)
            except PackageNotFoundError:raise unittest.SkipTest('optional '+name+' not installed')
            if G.BOUNDS_ERROR or G.judge(name,have)!='ok':raise unittest.SkipTest('declared optional '+name+' version required')
    def child(self,body):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'local/upload/invented-holds.pdf';p.parent.mkdir(parents=True);p.write_bytes(body)
            v=G.read_text(d,p,count=1,timeout=30,child=str(ROOT/'tools/pdf_vfr_glyphs_child.py'))
            self.assertEqual(v['pages'],1);self.assertEqual(len(v['texts']),1);return json.loads(v['texts'][0])
    def test_embedded_outlines_and_physical_positions(self):
        n=self.child(FIXTURE.read_bytes());self.assertNotIn('unread',n);self.assertEqual(len(n['glyphs']),6)
        self.assertTrue(all(g['embedded']==1 and g['commands'] for g in n['glyphs']))
        ring=next(g for g in n['glyphs'] if g['bbox']==[300,400,350,425]);self.assertEqual(ring['fontSize'],1)
        v=R.read(n);self.assertEqual(v['warnings'],[]);self.assertEqual(len(v['holds']),1)
        self.assertFalse(v['complete']);self.assertIn('georeferencing',v['unread'])
    def test_missing_legend_does_not_read_arbitrary_font(self):
        raw=FIXTURE.read_bytes();caption=b'VISUAL HOLDING PATTERN';self.assertIn(caption,raw)
        n=self.child(raw.replace(caption,b'OTHER SYMBOL LEGEND'.ljust(len(caption))))
        self.assertEqual(n['glyphs'],[]);self.assertIn('legend',n['unread']);self.assertEqual(R.read(n)['holds'],[])
if __name__=='__main__':unittest.main()
