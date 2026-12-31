"""Candidate declaration replayed on its own invented source pages only."""
import hashlib,json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import proc_rowspan_html as R
class ProcedureDeclaration(unittest.TestCase):
 def test_kinds_own_positions_and_original_reference_proof(self):
  p=json.loads((ROOT/'docs/technique/EAIP_ESTONIA_PROCEDURES_CANDIDATE.json').read_text());ref=(ROOT/p['referenceFixture']).read_bytes()
  for kind in p['kinds']:
   body=(ROOT/p['fixtures'][kind]).read_bytes();r=R.read(body,kind=kind,reference=ref)
   self.assertTrue(r['tables']);self.assertEqual(r['source']['sha256'],hashlib.sha256(body).hexdigest());self.assertEqual(r['source']['references'][0]['sha256'],hashlib.sha256(ref).hexdigest());self.assertEqual(r['tables'][0]['legs'][0]['lat'],25)
   self.assertEqual(r,R.read(body,kind=kind,reference=ref));self.assertNotIn('page',r['source'])
 def test_foreign_datum_does_not_acquire_positions_from_a_declaration(self):
  p=json.loads((ROOT/'docs/technique/EAIP_ESTONIA_PROCEDURES_CANDIDATE.json').read_text());ref=(ROOT/p['referenceFixture']).read_bytes().replace(b'WGS84',b'ED50')
  for kind in p['kinds']:
   with self.assertRaises(ValueError):R.read((ROOT/p['fixtures'][kind]).read_bytes(),kind=kind,reference=ref)
if __name__=='__main__':unittest.main()
