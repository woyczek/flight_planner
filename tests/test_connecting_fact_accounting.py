"""Invented malformed plan facts remain accounted, not generic prose."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).parent)]
import aip_connecting_plans as P,aip_connecting_columns as C
from aip.common import Refusal
from connecting_plans_fixtures import page,DEPARTURE,PROFILE
from connecting_columns_fixtures import fixture,word,texts

class FactAccounting(unittest.TestCase):
 def test_point_led_malformed_plans_with_prose_tails_are_counted(self):
  for line in ['ZAABX SID Final Waypoint','FRA(D) ZAAB Connecting Point','ZENAA ZENAB ZENAA Z801 ZENAB as used','ZENAC DCT as required']:
   with self.subTest(line=line):
    v=P.read([page(body=DEPARTURE+[line])],PROFILE);self.assertEqual(v['stats']['unread_rows'],1);self.assertEqual(v['unread'][0]['source'],line);self.assertFalse(v['plans'])
 def test_unclosed_point_led_condition_is_refused_not_context(self):
  with self.assertRaises(Refusal):P.read([page(body=DEPARTURE+['ZENAA ZENAB (only','an invented condition closes here)'])],PROFILE)
 def test_native_orphan_with_prose_tail_refuses_after_table_closure(self):
  for line in ['ZENAC DCT as required','ZENAA ZENAB ZENAA Z801 ZENAB as used']:
   _,d=fixture(merge=None);x=450
   for token in line.split():
    w=word(token,x,162);d['words'].append(w);x=w['x1']+2
   with self.subTest(line=line),self.assertRaises(Refusal):C.read([texts(d)],PROFILE,native=[d])
 def test_ascii_control_fast_path_matches_unicode_rule(self):
  import unicodedata
  for n in range(256):
   text='invented'+chr(n)
   for line in (False,True):
    expected=any((ord(c)<32 and c!='\t' or ord(c)==127 or unicodedata.category(c) in ('Cf','Cs')) if line else (unicodedata.category(c) in ('Cc','Cf','Cs','Zl','Zp') and c not in '\n\r\t') for c in text)
    self.assertEqual(P._controls(text,line),expected,(n,line))
 def test_prose_stays_context_instead_of_becoming_a_plan(self):
  for line in ['DCT as used in an invented note','Arrival times are approximate','NOTE each Connecting Point of the Flight Plan is invented','Refer to AD 2 chart']:
   v=P.read([page(body=DEPARTURE+[line])],PROFILE);self.assertEqual(v['stats']['unread_rows'],0);self.assertTrue(any(x['source']==line for x in v['context']))

if __name__=='__main__':unittest.main()
