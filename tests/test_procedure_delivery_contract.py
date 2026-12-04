"""Author-only examples: production detection and country readers stay upstream."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_layouts as L
import proc_records as P
import proc_readers as R
import proc_geometry as G
import proc_inline_tab as I
import proc_significant_star as S
import proc_departure_constraints as D
from proc_it_es import parse_es_prose

AUTHOR_FIXTURES=ROOT/'tests/fixtures/procedure_authors'
AUTHOR_LAYOUTS=('inline-serial','significant-star','named-rnp','ils-rnav-segments','rnp-star-rows')

class DeliveryContract(unittest.TestCase):
    def rows(self,relative):return (AUTHOR_FIXTURES/relative).read_text(encoding='utf-8').splitlines()
    def test_author_results_can_be_reviewed_without_production_registration(self):
        for layout,file,reader in [('inline-serial','inline_serial/star.rows.txt',I.parse),('significant-star','significant_star/star.rows.txt',S.read),('departure-constraints','es/constraints.rows.txt',D.read)]:
            with self.subTest(layout=layout):
                rows=self.rows(file);parsed=reader(rows);self.assertTrue(parsed['tables'])
                if layout=='departure-constraints':
                    self.assertTrue(parsed['warnings']);self.assertTrue(all('unmatched-prose' in t['partial']['unread'] for t in parsed['tables']))
                else:self.assertFalse(parsed['warnings'])
                entry=L.Layout(layout,lambda _:True,reader,positions='required')
                with patch.dict(P.BY_NAME,{layout:entry}):
                    procedures,warnings=P.records_uk_app('ZZZZ',parsed,'invented.pdf','2030-01-01',layout=layout)
                self.assertEqual(len(procedures),len(parsed['tables']))
                for p in procedures:
                    self.assertTrue(all(k in p for k in ('id','icao','kind','name','runways','transition','points','source','status')));self.assertIn(p['status'],('check','doubt'));self.assertTrue(set(G.codes_of(p))<=set(G.DOUBT_CODES))
    def test_registry_is_unchanged_and_author_fixture_references_are_valid(self):
        self.assertEqual(R.register_problems(),[]);self.assertEqual(R.fixture_problems(str(ROOT/'tests/v3/fixtures/procedure_readers')),[])
        folders=tuple(p.name for p in AUTHOR_FIXTURES.iterdir() if p.is_dir())
        self.assertEqual(R.fixture_problems(AUTHOR_FIXTURES,readers=[{'fixtures':folders}]),[])
        self.assertFalse(set(AUTHOR_LAYOUTS)&{e.name for e in L.LAYOUTS})
        self.assertFalse(any(set(AUTHOR_LAYOUTS)&set(e['layouts']) for e in R.READERS))
    def test_uncoded_paths_do_not_trigger_a_private_geometry_policy(self):
        p={'id':'ZZZZ.STAR.TEST.RWALL','name':'TEST','points':[{'id':'ZENAA','leg':None,'lat':None,'lon':None},{'id':'ZENAB','leg':None,'lat':None,'lon':None}],'status':'check'}
        G.review(p,G.REQUIRED);self.assertEqual(p['status'],'check');self.assertEqual(G.check_legs(G.legs_of(p['points']))['compared'],0)
    def test_spanish_production_reader_has_not_been_replaced(self):
        self.assertIs(L.BY_NAME['es-prose'].read,parse_es_prose)
        rows=self.rows('es/constraints.rows.txt');self.assertEqual(L.read_page('es-prose',rows),parse_es_prose(rows));self.assertNotIn('departureConstraints',L.read_page('es-prose',rows)['tables'][0]['chart_data'])
    def test_no_parallel_base_writer_is_delivered(self):
        self.assertFalse((ROOT/'tools/eaip_grid_base.py').exists());self.assertFalse((ROOT/'tools/eaip_grid_replay.py').exists())
    def test_bad_conventional_branch_is_reported_without_guessing_a_path(self):
        rows=self.rows('significant_star/star.rows.txt');rows=[r.replace('090 8.5','999 8.5') for r in rows];r=S.read(rows);self.assertEqual(r['tables'],[]);self.assertTrue(r['warnings'])

if __name__=='__main__':unittest.main()
