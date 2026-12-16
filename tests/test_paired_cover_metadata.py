"""Invented source identity and datum variants; no country-specific parsing."""
import copy,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip import paired_cover as H
from aip.common import Refusal

def inputs():
    p={'country':'Invented Republic','publisher':'Invented Publisher','layout':{'parts':['3.3'],'datum':'WGS84','datumRef':'GEN 2.1'}}
    meta='<meta name="EM.effectiveDateStart" content="2032-01-22"/><meta name="EM.authorityCountry" content="ZZ"/>'
    m={'cover':'<p>Invented Republic Invented Publisher Effective Date: 22 JAN 2032</p>','gen':meta+'<meta name="EM.number" content="09"/><meta name="EM.year" content="32"/>','points':'<h2>ENR 4.4</h2>','routes':['<h2>ENR 3.3</h2>'],'datum':meta+'<h2>GEN 2.1</h2><p>All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System — 1984 (WGS-84) geodetic reference datum.</p>'}
    return m,p

class PairedMetadata(unittest.TestCase):
    def test_explicit_source_amendment_and_full_date(self):
        m,p=inputs();self.assertEqual(H.metadata_edition(m,p)['latest'],{'date':'2032-01-22','amdt':'09/2032'})
    def test_supported_typographic_dash_only(self):
        m,p=inputs()
        for dash in ('—','–','-'):
            q=copy.deepcopy(m);q['datum']=q['datum'].replace('—',dash);H.datum(q,p,'2032-01-22')
        m['datum']=m['datum'].replace('WGS-84','WGS—84')
        with self.assertRaises(Refusal):H.datum(m,p,'2032-01-22')
    def test_foreign_or_missing_datum_is_not_overridden(self):
        m,p=inputs()
        for text in ('Datum: ED50','WGS84','Datum: Unknown'):
            q=copy.deepcopy(m);q['datum']=q['datum'].replace('All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System — 1984 (WGS-84) geodetic reference datum.',text)
            with self.assertRaises(Refusal):H.datum(q,p,'2032-01-22')
    def test_amendment_bounds_and_duplicate_refusal(self):
        for value in ('1','999'):
            m,p=inputs();m['gen']=m['gen'].replace('content="09"','content="'+value+'"');H.metadata_edition(m,p)
        for value in ('0','1000','FOO'):
            m,p=inputs();m['gen']=m['gen'].replace('content="09"','content="'+value+'"')
            with self.assertRaises(Refusal):H.metadata_edition(m,p)
        m,p=inputs();m['gen']+='<meta name="EM.number" content="09"/>'
        with self.assertRaises(Refusal):H.metadata_edition(m,p)
    def test_exact_member_bound_and_one_more(self):
        m,p=inputs();m['gen']+=' '*(2000000-len(m['gen']));H.metadata_edition(m,p);m['gen']+=' '
        with self.assertRaises(Refusal):H.metadata_edition(m,p)

if __name__=='__main__':unittest.main()
