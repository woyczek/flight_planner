"""Invented departure prose, route boundaries and conditional constraint cases."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import proc_departure_constraints as R


def fixture():return ['AD 2-ZZZZ SID 1.3','PISTA 09 RUNWAY 09','SALIDA ZENAA DOS BRAVO (ZENAA2B)',
 'Pendiente mínima de ascenso 4.2% hasta 2800 ft.','Pendiente mínima de ascenso 3.8% desde 2800 ft hasta ZENAC.',
 'Autorización inicial ATC a 3800 ft.','Cruzar ZENAC a FL110 o superior. Directo a ZENAD a FL180 o inferior.',
 'SALIDA ZENAB UNO CHARLIE (ZENAB1C)','Pendiente mínima de ascenso 5.2% hasta FL120.',
 'AUTORIZACIÓN INICIAL ATC: Subir a FL090 y esperar posterior autorización.','ZENAB a 4200 ft o superior.']


class DepartureConstraints(unittest.TestCase):
    def test_route_scoped_gradient_and_intermediate_level_facts(self):
        rows=fixture();before=copy.deepcopy(rows);r=R.read(rows);self.assertEqual(rows,before);self.assertEqual(len(r['tables']),2);a,b=[t['chart_data']['departureConstraints'] for t in r['tables']]
        self.assertEqual([x['percent'] for x in a['climbGradients']],[4.2,3.8]);self.assertEqual(a['climbGradients'][1]['toPoint'],'ZENAC');self.assertEqual(b['climbGradients'][0]['toLevel']['value'],12000)
        self.assertEqual(a['initialClearances'][0]['level']['value'],3800);self.assertEqual(b['initialClearances'][0]['level']['value'],9000);self.assertEqual([x['id'] for x in a['pointLevels']],['ZENAC','ZENAD']);self.assertEqual(a['pointLevels'][1]['constraint']['type'],'max');self.assertEqual(b['pointLevels'][0]['id'],'ZENAB')
    def test_no_trajectory_or_clearance_validity_inferred(self):
        t=R.read(fixture())['tables'][0];self.assertFalse({'icao','status','doubt','complete'} & t.keys());self.assertIn('path',t['partial']['unread']);self.assertEqual(len(t['legs']),1);self.assertNotIn('seq',t['legs'][0])
    def test_unmatched_and_conditional_prose_is_retained(self):
        p=fixture();p.insert(4,'Turn as cleared by ATC; unknown geometry.');t=R.read(p)['tables'][0];self.assertIn('unknown geometry',t['chart_data']['bilingual_excerpt']);self.assertIn('unmatched-prose',t['partial']['unread'])
    def test_unknown_gradient_form_does_not_supply_a_number(self):
        for value in ('4.2% or 5.1%','-4.2%','4,2%','4.2 percent'):
            rows=fixture();rows[3]='Pendiente mínima de ascenso '+value+' hasta 2800 ft.';f=R.read(rows)['tables'][0]['chart_data']['departureConstraints'];self.assertEqual(len(f['climbGradients']),1)
    def test_missing_units_are_not_inferred(self):
        rows=fixture();rows[3]='Pendiente mínima de ascenso 4.2% hasta 2800.';rows[5]='Autorización inicial ATC a 3800.';rows[6]='Cruzar ZENAC a 4200 o superior.';f=R.read(rows)['tables'][0]['chart_data']['departureConstraints'];self.assertEqual(len(f['climbGradients']),1);self.assertEqual(f['initialClearances'],[]);self.assertEqual(f['pointLevels'],[])
    def test_empty_oversized_and_unknown_prose_is_not_success(self):
        for value in (None,{},['x'*1000001]):
            with self.assertRaises(ValueError):R.read(value)
        self.assertEqual(R.read(['no observed headings'])['tables'],[])


if __name__=='__main__':unittest.main()
