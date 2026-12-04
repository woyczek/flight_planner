"""Finite tree budgeting, including discarded facts and subtree amplification."""
import sys, pathlib, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip_fact_budget import Budget, encoded

class FactBudgetTests(unittest.TestCase):
    def test_exact_nested_budget_and_one_below(self):
        expected={'facts':[{'a':'é'}],'nil':None}; size=len(encoded(expected))
        for limit in (size,size-1):
            b=Budget(limit)
            if limit==size:
                root=b.object({'facts':b.array([b.object({'a':'é'})]),'nil':None}); self.assertEqual(b.used,size); self.assertEqual(b.finish(root),expected)
            else:
                with self.assertRaisesRegex(ValueError,'bound'):b.object({'facts':b.array([b.object({'a':'é'})]),'nil':None})
    def test_repeated_child_cannot_receive_multiple_credits(self):
        b=Budget(1000);child=b.object({'x':1})
        with self.assertRaisesRegex(ValueError,'reused'):b.array([child,child])
    def test_cross_budget_and_attached_root_refuse(self):
        b=Budget(1000); c=Budget(1000)
        with self.assertRaisesRegex(ValueError,'another budget'):c.array([b.array([])])
        root=b.array([]); b.finish(root)
        with self.assertRaises(ValueError):b.finish(root)
    def test_original_inputs_cannot_mutate_retained_facts(self):
        values={'a':[1]}; b=Budget(1000); child=b.object(values);values['a'].append('X'*5000);self.assertEqual(b.finish(child),{'a':[1]})
    def test_discarded_facts_still_cost_their_full_size(self):
        b=Budget(10); b.object({'x':1})
        with self.assertRaisesRegex(ValueError,'bound'):b.array([1,2])
    def test_nonfinite_circular_and_nested_wrappers_refuse(self):
        for v in (float('nan'),float('inf'),object()):
            with self.assertRaises(ValueError):Budget(100).array([v])
        circular=[]; circular.append(circular)
        with self.assertRaises(ValueError):Budget(100).array(circular)
        b=Budget(100)
        with self.assertRaises(ValueError):b.object({'raw':{'hidden':b.array([])}})
    def test_actual_sixteen_million_budget_and_one_more(self):
        b=Budget(16000000); root=b.array(['X'*15999996]);self.assertEqual(b.used,16000000);self.assertEqual(len(b.finish(root)[0]),15999996)
        with self.assertRaisesRegex(ValueError,'bound'):Budget(16000000).array(['X'*15999997])
    def test_invalid_budget_and_container_types(self):
        for limit in (True,0,16000001,1.2):
            with self.assertRaises(ValueError):Budget(limit)
        for v in ({1:2},[],None):
            with self.assertRaises(ValueError):Budget(100).object(v)
        for v in ({},'abc',iter(())):
            with self.assertRaises(ValueError):Budget(100).array(v)

if __name__=='__main__':unittest.main()
