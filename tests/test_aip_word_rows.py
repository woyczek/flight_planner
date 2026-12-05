"""Invented positioned words: exact contracts and real resource boundaries."""
import copy,json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_word_rows as R
from aip_fact_encoding import encoded
from connecting_columns_fixtures import fixture,word


def page(words=None,rules=None):
    return {'page':1,'width':4000,'height':4000,'words':words or [word('ZENAA',20,20)],'rules':[] if rules is None else rules}


class WordRows(unittest.TestCase):
    def test_exact_shape_positions_and_no_mutation(self):
        _,d=fixture();saved=copy.deepcopy(d);v=R.read(d);self.assertEqual(d,saved);self.assertEqual(set(v),{'page','width','height','rows','rules'});self.assertEqual(set(v['rows'][0]),{'box','words','text','ambiguous'});self.assertEqual(set(v['rows'][0]['words'][0]),{'text','box','font'});self.assertEqual(v['rows'][0]['words'][0]['box'],[40,10,46,14])
    def test_unordered_capture_is_sorted_without_dropping_words(self):
        d=page([word('RIGHT',40,20),word('LEFT',20,20),word('NEXT',20,40)]);self.assertEqual([r['text'] for r in R.read(d)['rows']],['LEFT RIGHT','NEXT'])
    def test_exact_top_tolerance_and_one_beyond_are_distinct_rows(self):
        d=page([word('A',20,20),word('B',40,21)]);self.assertEqual(len(R.read(d)['rows']),1);d['words'][1].update(top=21.01,bottom=25.01);self.assertEqual(len(R.read(d)['rows']),2)
    def test_overlapping_words_stay_but_are_named_ambiguous(self):
        d=page([word('FIRST',20,20),word('SECOND',21,20)]);v=R.read(d);self.assertTrue(v['rows'][0]['ambiguous']);self.assertEqual(len(v['rows'][0]['words']),2)
    def test_vertical_overlap_marks_both_rows(self):
        v=R.read(page([word('FIRST',20,20),word('SECOND',20,22)]));self.assertTrue(all(r['ambiguous'] for r in v['rows']))
    def test_nonfinite_bool_huge_and_outside_boxes_refuse(self):
        for x in [True,float('nan'),float('inf'),10**400,-1,4001]:
            d=page();d['words'][0]['x0']=x
            with self.assertRaises(ValueError):R.read(d)
    def test_zero_or_inverted_boxes_refuse(self):
        for k in ['x1','bottom']:
            d=page();d['words'][0][k]=20
            with self.assertRaises(ValueError):R.read(d)
    def test_raw_shapes_and_nested_unknown_fields_refuse(self):
        for d in [None,[],{'page':1},dict(page(),extra=[]),dict(page(),words=[{}]),dict(page(),rules=[{}])]:
            with self.assertRaises(ValueError):R.read(d)
    def test_text_controls_whitespace_and_font_bound(self):
        for value in ['', 'x y','x\n','x\u200b','x\ud800','x'*401]:
            d=page();d['words'][0]['text']=value
            with self.assertRaises(ValueError):R.read(d)
        d=page();d['words'][0]['text']='x'*400;d['words'][0]['font']='f'*128;self.assertTrue(R.read(d));d['words'][0]['font']+='f'
        with self.assertRaises(ValueError):R.read(d)
    def test_page_and_dimension_boundaries(self):
        d=page();d['page']=2000;self.assertTrue(R.read(d));d['page']+=1
        with self.assertRaises(ValueError):R.read(d)
        d=page([word('A',1,1)]);d.update(width=20,height=20);self.assertTrue(R.read(d));d['height']=19
        with self.assertRaises(ValueError):R.read(d)
    def test_actual_10000_words_and_10001(self):
        d=page([word('A',i*.3,20,width=.1) for i in range(10000)]);self.assertEqual(sum(len(r['words']) for r in R.read(d)['rows']),10000);d['words'].append(word('B',3500,20))
        with self.assertRaises(ValueError):R.read(d)
    def test_actual_10000_rules_and_10001(self):
        d=page(rules=[{'x0':0,'x1':10,'top':1} for _ in range(10000)]);self.assertEqual(len(R.read(d)['rules']),10000);d['rules'].append(d['rules'][0])
        with self.assertRaises(ValueError):R.read(d)
    def test_actual_2000_rows_and_2001(self):
        d=page([word('A',10,i*1.5,width=1) for i in range(2000)]);
        for w in d['words']:w['bottom']=w['top']+.1
        self.assertEqual(len(R.read(d)['rows']),2000);d['words'].append(dict(d['words'][-1],top=3100,bottom=3100.1))
        with self.assertRaises(ValueError):R.read(d)
    def test_actual_four_million_input_and_one_more(self):
        d=page([word('A',round(i*.3,3),20,width=.1) for i in range(10000)])
        for w in d['words']:w['font']='f'*128
        remaining=R.MAX_INPUT_CHARS-len(encoded(d))
        for w in d['words']:
            size=min(399,remaining);w['text']+='x'*size;remaining-=size
        self.assertEqual(remaining,0);self.assertEqual(len(encoded(d)),R.MAX_INPUT_CHARS);self.assertTrue(R.read(d));d['words'][-1]['font']='f'*127+'é';d['words'][-1]['text']+='x'
        with self.assertRaisesRegex(ValueError,'input bound'):R.read(d)
    def test_exact_serialized_input_and_output_caps(self):
        d=page();v=R.read(d)
        for constant,size in [('MAX_INPUT_CHARS',len(encoded(d))),('MAX_OUTPUT_CHARS',len(encoded(v)))]:
            with patch.object(R,constant,size):self.assertEqual(R.read(d),v)
            with patch.object(R,constant,size-1):
                with self.assertRaises(ValueError):R.read(d)
    def test_invalid_rules_refuse_without_clipping(self):
        for r in [{'x0':1,'x1':0,'top':1},{'x0':0,'x1':1,'top':4001},{'x0':False,'x1':1,'top':1}]:
            with self.assertRaises(ValueError):R.read(page(rules=[r]))

if __name__=='__main__':unittest.main()
