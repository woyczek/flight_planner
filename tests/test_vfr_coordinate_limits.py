"""Invented OCR candidate counts; no chart or publisher coordinates."""
import sys,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from test_vfr_coordinate_blocks import word,page
import vfr_coordinate_blocks as R

def candidates(n):
    p=page();p['words']=p['words'][:4]+[word('58\u00b001\'02.3"N' if i%2 else '017\u00b003\'04.5"E',80,215+(i%2)*15,80) for i in range(n)];return p
class Limits(unittest.TestCase):
    def test_exact_limit_is_bounded_in_time(self):
        start=time.monotonic();v=R.read(candidates(500));self.assertEqual(v['counts']['coordinateBlocks'],250);self.assertLess(time.monotonic()-start,2)
    def test_one_more_refuses_before_pairing(self):
        with patch.object(R,'_near',side_effect=AssertionError('pairing started')):
            with self.assertRaises(ValueError):R.read(candidates(501))
if __name__=='__main__':unittest.main()
