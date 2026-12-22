"""Invented source observations only; no source excerpt or base account."""
import copy
import builtins
from unittest.mock import patch
import json
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
import vac_vertical_control as V

SHA = 'a' * 64
def obs(**changes):
    r = dict(id='caption-1', cycle='2026-11-26', subject='ZZAA.RWY.12', kind='track',
        aircraftTypes=['helicopter'], altitudeFt=1800, heightFt=1000,
        altitudeReference='AMSL', heightReference='THR', heightOrigin='threshold',
        verticalDatum='EGM96', altitudeUncertaintyFt=50, heightUncertaintyFt=50,
        source=dict(sha256=SHA, page=2, box=[10,20,30,40]))
    r.update(changes)
    return r
def ref(**changes):
    r = dict(id='reference-1', cycle='2026-11-26', subject='ZZAA.RWY.12', kind='threshold',
        elevationFt=800, verticalDatum='EGM96', uncertaintyFt=.5,
        basis='published-elevation', source=dict(sha256='b'*64))
    r.update(changes)
    return r
def run(o=None, r=None):
    return V.check([obs() if o is None else o], [ref() if r is None else r],
        [dict(observation='caption-1', reference='reference-1')])['results'][0]

class VerticalControl(unittest.TestCase):
    def test_exact_threshold_pair_and_conflict(self):
        self.assertEqual(run()['state'], 'consistent')
        self.assertEqual(run(obs(altitudeFt=9000))['state'], 'conflict')
    def test_only_own_caption_is_checked_no_cross_row_pair(self):
        a,b = obs(heightFt=None),obs(id='caption-2',altitudeFt=None)
        r=V.check([a,b],[ref()],[dict(observation=o['id'],reference='reference-1') for o in (a,b)])
        self.assertEqual(r['stats']['unverifiable'],2)
        self.assertEqual([x['observation'] for x in r['results']],[a,b])
    def test_categories_are_never_combined(self):
        a,b=obs(),obs(id='caption-2',aircraftTypes=['ultralight'],altitudeFt=2600)
        r=V.check([a,b],[ref()],[dict(observation=o['id'],reference='reference-1') for o in (a,b)])
        self.assertEqual([x['state'] for x in r['results']],['consistent','conflict'])
        self.assertEqual(r['results'][1]['aircraftTypes'],['ultralight'])
    def test_aal_is_not_a_threshold_and_agl_is_not_ad_elevation(self):
        for hr,origin in [('AAL','aerodrome'),('AGL','terrain'),(None,None)]:
            self.assertIn('height-origin-unqualified',run(obs(heightReference=hr,heightOrigin=origin))['reasons'])
    def test_mountain_obstacle_base_not_summit_or_threshold(self):
        o=obs(kind='obstacle',subject='obstacle-7',altitudeFt=8600,heightFt=600,heightReference='AGL',heightOrigin='terrain')
        r=ref(kind='terrain',subject='obstacle-7',elevationFt=8000,basis='published-obstacle-base')
        self.assertEqual(run(o,r)['state'],'consistent')
        self.assertEqual(run(o,ref(kind='threshold',subject='obstacle-7',elevationFt=800))['state'],'unverifiable')
        with self.assertRaises(ValueError):run(o,ref(kind='obstacle-summit',subject='obstacle-7',elevationFt=8600))
    def test_published_ad_elevation_controls_aal_without_averaging_thresholds(self):
        o=obs(altitudeFt=2400,heightFt=1600,heightReference='AAL',heightOrigin='aerodrome',subject='ZZAA.AD')
        r=ref(kind='aerodrome',subject='ZZAA.AD',elevationFt=800)
        self.assertEqual(run(o,r)['state'],'consistent')
        self.assertEqual(run(o,ref(kind='threshold',subject='ZZAA.AD',elevationFt=805))['state'],'unverifiable')
    def test_single_threshold_altitude_can_be_checked(self):
        self.assertEqual(run(obs(kind='threshold',altitudeFt=800,heightFt=None))['state'],'consistent')
        self.assertEqual(run(obs(kind='track',altitudeFt=800,heightFt=None))['state'],'unverifiable')
    def test_missing_datum_cycle_subject_precision_stays_unknown(self):
        for change,why in [({'verticalDatum':None},'vertical-datum-unqualified'),({'cycle':None},'edition-unqualified'),({'subject':None},'subject-unqualified'),({'heightUncertaintyFt':None},'precision-unqualified'),({'altitudeReference':'STD'},'altitude-reference-unqualified')]:
            self.assertIn(why,run(obs(**change))['reasons'])
    def test_no_reference_or_multiple_references(self):
        self.assertEqual(V.check([obs()],[],[])['results'][0]['reasons'],['reference-missing'])
        r=V.check([obs()],[ref(),ref(id='reference-2')],[dict(observation='caption-1',reference=s)for s in ('reference-1','reference-2')])
        self.assertEqual(r['results'][0]['reasons'],['reference-ambiguous'])
    def test_same_source_legend_cannot_control_itself(self):
        self.assertIn('control-not-independent',run(obs(),ref(source=obs()['source']))['reasons'])
    def test_rounding_interval_boundary_and_beyond(self):
        self.assertEqual(run(obs(altitudeFt=1900.5))['state'],'consistent')
        self.assertEqual(run(obs(altitudeFt=1900.5001))['state'],'conflict')
    def test_exact_budget_and_one_over(self):
        rows=[obs(id='o'+str(i))for i in range(V.MAX_FACTS)]
        self.assertEqual(len(V.check(rows,[],[])['results']),V.MAX_FACTS)
        with self.assertRaises(ValueError):V.check(rows+[obs(id='extra')],[],[])
        refs=[ref(id='r'+str(i))for i in range(V.MAX_FACTS)]
        links=[dict(observation='caption-1',reference=r['id'])for r in refs]
        self.assertEqual(V.check([obs()],refs,links)['results'][0]['state'],'unverifiable')
        with self.assertRaises(ValueError):V.check([obs()],refs,links+[links[0]])
        with self.assertRaises(ValueError):V.check([],refs+[ref(id='extra')],[])
    def test_contract_refuses_invalid_or_duplicate_facts(self):
        for o in [obs(altitudeFt=float('nan')),obs(aircraftTypes=['invented']),obs(cycle='2026-13-40'),obs(source={'sha256':SHA,'page':2001}),obs(extra=True)]:
            with self.assertRaises(ValueError):V.check([o],[],[])
        with self.assertRaises(ValueError):V.check([obs(),obs()],[],[])
    def test_pure_repeatable_without_mutation_or_base_access(self):
        inputs=([obs()],[ref()],[dict(observation='caption-1',reference='reference-1')])
        saved=copy.deepcopy(inputs)
        a=json.dumps(V.check(*inputs),sort_keys=True)
        self.assertEqual(a,json.dumps(V.check(*inputs),sort_keys=True))
        self.assertEqual(inputs,saved)
        with patch.object(builtins, 'open', side_effect=AssertionError('no base or previous output read')):
            self.assertEqual(a,json.dumps(V.check(*inputs),sort_keys=True))
    def test_source_page_boundary_and_malformed_binding_refuse(self):
        self.assertEqual(run(obs(source=dict(sha256=SHA,page=2000)))['state'],'consistent')
        for source in ({'sha256':3},{'sha256':SHA,'page':2001},{'sha256':SHA,'box':[1,2,3,4]}):
            with self.assertRaises(ValueError):V.check([obs(source=source)],[],[])
        with self.assertRaises(ValueError):V.check([obs()],[ref()],[dict(observation=[],reference='reference-1')])

if __name__ == '__main__':unittest.main()
