"""Invented ENR remark bounds and adversarial repeated delimiters; no network."""
import sys,time,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import airnav_eaip as A
from test_airnav_source_guards import row

def source(value,attributes=''):return row().replace('</tr>','<span class="Designated-point"'+attributes+'>'+value+'</span></tr>')
class RemarkBounds(unittest.TestCase):
    def test_exact_400_characters_and_one_more(self):
        self.assertEqual(A.parse_enr44(source('x'*400))[0]['remarks'],'x'*400)
        with self.assertRaisesRegex(ValueError,'remark'):A.parse_enr44(source('x'*401))
    def test_exact_256_attribute_characters_and_one_more(self):
        self.assertEqual(A.parse_enr44(source('model',' '*256))[0]['remarks'],'model')
        with self.assertRaisesRegex(ValueError,'remark'):A.parse_enr44(source('model',' '*257))
    def test_entities_whitespace_and_absent_remark(self):
        self.assertEqual(A.parse_enr44(source('model &amp;\n note'))[0]['remarks'],'model & note');self.assertEqual(A.parse_enr44(row())[0]['remarks'],'')
    def test_repeated_markers_without_closing_text_refuse_quickly(self):
        token='class="Designated-point">';body=(token*3000)[:63000];text=(row().replace('</tr>',body+'</tr>'))*63;self.assertLess(len(text),4000000);started=time.monotonic()
        with self.assertRaisesRegex(ValueError,'remark'):A.parse_enr44(text)
        self.assertLess(time.monotonic()-started,1)
    def test_second_oversized_remark_cannot_hide_behind_first(self):
        text=source('good').replace('</tr>','<span class="Designated-point">'+'x'*401+'</span></tr>')
        with self.assertRaisesRegex(ValueError,'remark'):A.parse_enr44(text)
if __name__=='__main__':unittest.main()
