"""Shared XML resource guards using invented snapshots and pure consumers."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import aip_aixm_snapshot as S
from aixm_snapshot_fixtures import document,feature
class SnapshotScan(unittest.TestCase):
    def test_scoped_callback_sees_complete_member_then_source_is_cleared(self):
        facts=[];references=[]
        def consume(ns,e):facts.append((ns,e.tag,len(e)));references.append(e)
        self.assertEqual(S.scan(document(),consume),1);self.assertEqual(facts[0][2],2);self.assertEqual(len(references[0]),0)
    def test_partial_member_observation_is_not_success_after_bad_tail(self):
        seen=[]
        with self.assertRaisesRegex(ValueError,'invalid AIXM XML'):S.scan(document()+'broken',lambda ns,e:seen.append(e.tag))
        self.assertEqual(len(seen),1)
    def test_declarations_refuse_before_callback(self):
        seen=[]
        for declaration in ('<!DOCTYPE root>','<!ENTITY unknown "value">'):
            with self.assertRaises(ValueError):S.scan(declaration+document(),lambda ns,e:seen.append(1))
        self.assertEqual(seen,[])
    def test_unknown_root_child_or_multi_feature_member_refuses(self):
        for text in (document().replace('</m:AIXMBasicMessage>','<a:other/></m:AIXMBasicMessage>'),document().replace('</m:hasMember>','<a:Route/></m:hasMember>')):
            with self.assertRaises(ValueError):S.scan(text,lambda *_:None)
    def test_attribute_count_exact_limit_then_one_more(self):
        for n in (32,33):
            text=document(metadata='<a:messageMetadata '+ ' '.join('a'+str(i)+'="v"' for i in range(n))+'/>' )
            if n==32:self.assertEqual(S.scan(text,lambda *_:None),1)
            else:
                with self.assertRaisesRegex(ValueError,'attribute bound'):S.scan(text,lambda *_:None)
    def test_attribute_value_limit_then_one_more(self):
        for n in (4000,4001):
            text=document(metadata='<a:messageMetadata attr="'+'v'*n+'"/>')
            if n==4000:self.assertEqual(S.scan(text,lambda *_:None),1)
            else:
                with self.assertRaisesRegex(ValueError,'attribute bound'):S.scan(text,lambda *_:None)
    def test_node_text_and_tail_limit(self):
        for location in ('text','tail'):
            for n in (4000,4001):
                metadata='<a:messageMetadata>'+('v'*n if location=='text' else '<a:note/>'+'v'*n)+'</a:messageMetadata>';text=document(metadata=metadata)
                if n==4000:self.assertEqual(S.scan(text,lambda *_:None),1)
                else:
                    with self.assertRaisesRegex(ValueError,'text bound'):S.scan(text,lambda *_:None)
    def test_caller_cannot_relax_page_cumulative_budgets(self):
        for key,value in [('max_chars',32000001),('max_nodes',400001),('max_depth',41),('max_features',20001),('max_nodes',True),('max_depth',0)]:
            with self.assertRaises(ValueError):S.scan(document(),lambda *_:None,**{key:value})
    def test_stricter_caller_budget_is_enforced_cumulatively(self):
        self.assertEqual(S.scan(document(),lambda *_:None,max_features=1),1)
        with self.assertRaisesRegex(ValueError,'feature bound'):S.scan(document(feature()+feature(1)),lambda *_:None,max_features=1)
    def test_scalar_and_optional_nil_semantics(self):
        import xml.etree.ElementTree as E
        e=E.fromstring('<root xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><a xsi:nil="true"/><b>yes</b></root>');self.assertEqual(S.optional(e,'a'),(None,True));self.assertEqual(S.single(e,'b'),'yes')
    def test_snapshot_time_and_no_clock_fallback(self):
        self.assertIsNone(S.instant('2030-02-30T00:00:00Z'));self.assertIsNone(S.instant('today'));self.assertEqual(S.instant('2030-01-03T00:00:00Z'),'2030-01-03T00:00:00Z')
if __name__=='__main__':unittest.main()
