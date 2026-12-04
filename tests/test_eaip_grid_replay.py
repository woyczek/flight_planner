"""Invented native grids and private report identities; no source originals."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import eaip_grid_replay as R
from test_proc_transition_grid import pages
class Replay(unittest.TestCase):
    def report(self,source='a'*64):return {'tool':R.TOOL,'schema':1,'sourceSha256':source,'inputSha256':'b'*64,'pages':[]}
    def test_new_and_same_source_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=R.write_report(d,'report.json',self.report());v=self.report();v['pages']=[1];R.write_report(d,'report.json',v);self.assertEqual(json.loads(p.read_text())['pages'],[1])
            before=p.read_bytes()
            with self.assertRaises(ValueError):R.write_report(d,'report.json',self.report('c'*64))
            self.assertEqual(p.read_bytes(),before)
    def test_unrelated_json_is_preserved_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'own.json'
            for raw in (b'{"schema":1,"data":"keep"}',b'not JSON',b'{}',b''):
                p.write_bytes(raw)
                with self.assertRaises(ValueError):R.write_report(d,'own.json',self.report())
                self.assertEqual(p.read_bytes(),raw)
    def test_no_source_hash_requires_exact_capture(self):
        with tempfile.TemporaryDirectory() as d:
            a=self.report(None);R.write_report(d,'r.json',a);R.write_report(d,'r.json',a);a['inputSha256']='d'*64
            with self.assertRaises(ValueError):R.write_report(d,'r.json',a)
    def test_path_escape_and_missing_identity_refuse(self):
        with tempfile.TemporaryDirectory() as d:
            for path in ('../escape.json','report.txt'):
                with self.assertRaises(ValueError):R.write_report(d,path,self.report())
            with self.assertRaises(ValueError):R.write_report(d,'r.json',{})
    def test_replay_is_pure_and_not_installed(self):
        p=pages();v={'pages':3,'texts':[json.dumps(p)],'fonts':0};before=copy.deepcopy(v);r=R.replay(v)
        self.assertEqual(v,before);self.assertFalse(r['installed']);self.assertEqual(r['counts']['returnedTables'],1)
        self.assertFalse(r['pageAcquisitionComplete'])
    def test_report_output_exact_bound_and_one_under(self):
        value=self.report();size=len((json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n').encode('utf-8'))
        with tempfile.TemporaryDirectory() as d:
            with patch.object(R,'MAX_REPORT_BYTES',size):R.write_report(d,'r.json',value)
            before=(Path(d)/'r.json').read_bytes()
            with patch.object(R,'MAX_REPORT_BYTES',size-1):
                with self.assertRaises(ValueError):R.write_report(d,'r.json',value)
            self.assertEqual((Path(d)/'r.json').read_bytes(),before)
    def test_page_boundary_and_duplicate_numbers(self):
        p=pages();v={'pages':3,'texts':[json.dumps(p)]*4,'fonts':0}
        with self.assertRaises(ValueError):R.replay(v)
        v['texts']=['x'*200001]
        with self.assertRaises(ValueError):R.replay(v)
if __name__=='__main__':unittest.main()
