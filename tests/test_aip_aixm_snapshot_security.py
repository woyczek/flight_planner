"""Invented XML close/drain, namespace expansion and cross-feed text guards."""
import sys,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_aixm_snapshot as S
import aip_aixm_points as P
from aixm_snapshot_fixtures import document,feature
COMMENT='<!--'+'x'*200000+'-->'

def tail_at_boundary(n,split=''):
    text=document(metadata='<a:messageMetadata><a:note/>'+'x'*n+split+'</a:messageMetadata>')
    marker='<a:note/>';offset=text.index(marker)+len(marker);padding=65530-offset-7
    return text.replace(marker,'<!--'+'p'*padding+'-->'+marker,1)

class SnapshotSecurity(unittest.TestCase):
    def test_long_comment_cannot_hide_final_three_members(self):
        seen=[];text=document(feature()+COMMENT+feature(1)+feature(2)+feature(3));self.assertEqual(S.scan(text,lambda ns,e:seen.append(S.single(e,S.GML+'identifier'))),4);self.assertEqual(len(seen),4)
    def test_point_duplicate_behind_comment_invalidates_both_occurrences(self):
        out=P.read(document(feature()+COMMENT+feature()));self.assertFalse(out['points']);self.assertEqual(len(out['rejected']),2);self.assertTrue(all('duplicate' in p['reason'] for p in out['rejected']))
    def test_late_member_still_pays_feature_bound(self):
        with self.assertRaisesRegex(ValueError,'feature bound'):S.scan(document(feature()+COMMENT+feature(1)),lambda *_:None,max_features=1)
    def test_late_xml_identity_and_unknown_child_are_not_skipped(self):
        first=feature().replace('<a:DesignatedPoint>','<a:DesignatedPoint g:id="duplicate">');last=feature(1).replace('<a:DesignatedPoint>','<a:DesignatedPoint g:id="duplicate">')
        with self.assertRaisesRegex(ValueError,'duplicate'):S.scan(document(first+COMMENT+last),lambda *_:None)
        with self.assertRaisesRegex(ValueError,'root child'):S.scan(document(feature()+COMMENT+'<a:unexpected/>'),lambda *_:None)
    def test_root_must_close_after_deferred_comment(self):
        with self.assertRaisesRegex(ValueError,'invalid AIXM XML'):S.scan(document(feature()+COMMENT)[:-len('</m:AIXMBasicMessage>')],lambda *_:None)
    def test_raw_attribute_limit_64_then_65_before_expansion(self):
        bindings=' '.join('xmlns:q'+str(i)+'="urn:q'+str(i)+'"' for i in range(32));attrs=' '.join('a'+str(i)+'="x"' for i in range(32));text=document(metadata='<a:messageMetadata '+bindings+' '+attrs+'/>');self.assertEqual(S.scan(text,lambda *_:None),1)
        text=text.replace('a31="x"','a31="x" extra="x"')
        with patch.object(S.ET,'XMLPullParser',side_effect=AssertionError('expanded parser must not start')):
            with self.assertRaisesRegex(ValueError,'raw attribute bound'):S.scan(text,lambda *_:None)
    def test_many_prefixed_attributes_refuse_before_expanded_parser(self):
        text=document(metadata='<a:messageMetadata xmlns:q="urn:q" '+ ' '.join('q:a'+str(i)+'="x"' for i in range(5000))+'/>' );start=time.monotonic()
        with patch.object(S.ET,'XMLPullParser',side_effect=AssertionError('expanded parser must not start')):
            with self.assertRaisesRegex(ValueError,'raw attribute bound'):S.scan(text,lambda *_:None)
        self.assertLess(time.monotonic()-start,1)
    def test_namespace_256_then_257_before_expanded_parser(self):
        for n in (256,257):
            text=document(metadata='<a:messageMetadata xmlns:q="urn:'+'x'*(n-4)+'"/>')
            if n==256:self.assertEqual(S.scan(text,lambda *_:None),1)
            else:
                with patch.object(S.ET,'XMLPullParser',side_effect=AssertionError('expanded parser must not start')):
                    with self.assertRaisesRegex(ValueError,'namespace bound'):S.scan(text,lambda *_:None)
    def test_large_namespace_many_names_refuses_without_name_expansion(self):
        text=document(metadata='<a:messageMetadata xmlns:q="urn:'+'x'*100000+'">'+''.join('<q:n'+str(i)+'/>' for i in range(4000))+'</a:messageMetadata>');start=time.monotonic()
        with patch.object(S.ET,'XMLPullParser',side_effect=AssertionError('expanded parser must not start')):
            with self.assertRaisesRegex(ValueError,'namespace bound'):S.scan(text,lambda *_:None)
        self.assertLess(time.monotonic()-start,2)
    def test_namespace_bound_uses_decoded_value_and_both_quote_styles(self):
        for quote in ('"',"'"):
            text=document(metadata='<a:messageMetadata xmlns:q='+quote+'urn:'+'&#120;'*253+quote+'/>')
            with self.assertRaisesRegex(ValueError,'namespace bound'):S.scan(text,lambda *_:None)
    def test_namespace_default_rebinding_is_also_bounded(self):
        text=document(metadata='<a:messageMetadata xmlns="urn:'+'x'*253+'"/>')
        with self.assertRaisesRegex(ValueError,'namespace bound'):S.scan(text,lambda *_:None)
    def test_32_namespace_declarations_then_33(self):
        for n in (32,33):
            text=document(metadata='<a:messageMetadata '+ ' '.join('xmlns:q'+str(i)+'="urn:q'+str(i)+'"' for i in range(n))+'/>' )
            if n==32:self.assertEqual(S.scan(text,lambda *_:None),1)
            else:
                with self.assertRaisesRegex(ValueError,'namespace bound'):S.scan(text,lambda *_:None)
    def test_comment_text_is_not_mistaken_for_namespace_declaration(self):
        text=document(feature()+'<!-- xmlns:q="'+'x'*10000+'" -->'+feature(1));self.assertEqual(S.scan(text,lambda *_:None),2)
    def test_cross_feed_tail_exact_4000_then_4001_and_200000(self):
        for n in (4000,4001,5000,200000):
            text=tail_at_boundary(n)
            if n==4000:self.assertEqual(S.scan(text,lambda *_:None),1)
            else:
                with self.assertRaisesRegex(ValueError,'text bound'):S.scan(text,lambda *_:None)
    def test_comments_and_cdata_cannot_reset_one_tail_slot(self):
        for split in ('<!-- ignored -->'+'x'*2001,'<![CDATA['+'x'*2001+']]>'):
            with self.assertRaisesRegex(ValueError,'text bound'):S.scan(tail_at_boundary(2000,split),lambda *_:None)
    def test_cross_feed_text_exact_4000_then_one_over(self):
        for n in (4000,4001):
            text=tail_at_boundary(n).replace('<a:note/>','<a:note>').replace('</a:messageMetadata>','</a:note></a:messageMetadata>')
            if n==4000:self.assertEqual(S.scan(text,lambda *_:None),1)
            else:
                with self.assertRaisesRegex(ValueError,'text bound'):S.scan(text,lambda *_:None)

if __name__=='__main__':unittest.main()
