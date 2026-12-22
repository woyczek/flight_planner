"""Invented font encodings and positioned labels; no copied chart text."""
import copy,json,pathlib,sys,types,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_font_labels as F

def font(name='ModelFont',difference=None,unicode=False):
 return {'/Font':{'/F1':{'/BaseFont':'/'+name,'/Encoding':{'/Differences':difference or [1,'/MT48','/MT57','/MT48','/MT176']},'/ToUnicode':'explicit' if unicode else None}}}
def char(code,x,*,text=None,font='ModelFont'):
 return {'text':text or '(cid:'+str(code)+')','fontname':font,'x0':x,'x1':x+5,'top':40,'bottom':48,'doctop':40,'size':8,'upright':True}
def read(chars,resources=None):return F.read(types.SimpleNamespace(chars=chars),resources or font(),sha256='a'*64,number=3)

class FontLabels(unittest.TestCase):
 def test_standardencoding_quoteright_uses_explicit_degree_slot_only(self):
  c=char(0,20,text='’');resources=font(difference=[39,'/MT176'])
  decoded,stats=F.decode([c],F.font_maps(resources));self.assertEqual(decoded[0]['text'],'°');self.assertEqual(stats['decoded'],1)
  for r in (font(difference=[39,'/MT39']),font(difference=[39,'/MT176'],unicode=True),{}):
   self.assertEqual(F.decode([c],F.font_maps(r))[0][0]['text'],'’')

 def test_explicit_cid_heading_and_original_source_positions(self):
  chars=[char(i,i*5) for i in range(1,5)];before=copy.deepcopy(chars);r=read(chars);self.assertEqual(chars,before);self.assertEqual(r['labels'][0]['text'],'090°');self.assertEqual(r['labels'][0]['box'],[5,40,25,48]);self.assertEqual(r['labels'][0]['sha256'],'a'*64);self.assertEqual(r['labels'][0]['page'],3);self.assertEqual(r['stats']['decoded'],4)
 def test_legacy_mt_fallback_is_distinct_from_already_decoded_adobe_text(self):
  resources=font(difference=[48,'/MT48','/MT57','/MT48','/MT176']);r=read([char(0,5+i*5,text=chr(48+i)) for i in range(4)],resources);self.assertEqual(r['labels'][0]['text'],'090°')
  resources=font(difference=[1,'/zero',48,'/one',2,'/nine',3,'/zero',4,'/degree']);r=read([char(0,5,text='0'),char(0,10,text='9'),char(0,15,text='0'),char(4,20)],resources);self.assertEqual(r['labels'][0]['text'],'090°')
 def test_tounicode_prevents_legacy_ascii_fallback_remapping(self):
  resources=font(difference=[48,'/MT49','/MT50'],unicode=True);chars=[char(0,5,text='0'),char(0,10,text='1')];decoded,stats=F.decode(chars,F.font_maps(resources));self.assertEqual([x['text'] for x in decoded],['0','1']);self.assertEqual(stats['decoded'],0)
 def test_unknown_glyph_is_not_a_degree_sign_or_a_runway(self):
  for glyph in ['/unknown','/MT999']:
   resources=font(difference=[1,'/MT48','/MT57','/MT48',glyph]);self.assertEqual(read([char(i,i*5) for i in range(1,5)],resources)['labels'],[])
 def test_duplicate_overprint_does_not_duplicate_a_heading(self):
  chars=[char(i,i*5) for i in range(1,5)];r=read(chars+copy.deepcopy(chars));self.assertEqual(len(r['labels']),1);self.assertEqual(r['stats']['duplicates'],4)
 def test_conflicting_same_named_font_poison_is_not_order_dependent(self):
  a=font();b=font(difference=[1,'/MT49']);resources={'/XObject':{'/A':{'/Resources':a},'/B':{'/Resources':b}}};self.assertIsNone(F.font_maps(resources)['ModelFont']);self.assertEqual(read([char(i,i*5) for i in range(1,5)],resources)['labels'],[])
 def test_resource_cycle_is_bounded_and_unknown_font_remains_unread(self):
  r=font();r['/XObject']={'/Self':{'/Resources':r}};self.assertEqual(len(F.font_maps(r)),1);decoded,stats=F.decode([char(1,5,font='Other')],{});self.assertEqual(stats['unread'],1);self.assertEqual(decoded[0]['text'],'(cid:1)')
 def test_boundaries_and_next_value(self):
  chars=[char(1,5) for _ in range(F.MAX_CHARS)];self.assertEqual(F.decode(chars,F.font_maps(font()))[1]['characters'],F.MAX_CHARS)
  with self.assertRaises(ValueError):F.decode(chars+[chars[0]],{})
  a=font(difference=list(range(F.MAX_DIFFERENCES)))
  with self.assertRaises(ValueError):F.font_maps(a)
  for value in (float('nan'),10**400):
   c=char(1,5);c['x0']=value
   with self.assertRaises(ValueError):read([c])
 def test_actual_font_resource_limits_and_one_beyond(self):
  resources={'/Font':{str(i):{'/BaseFont':'/F'+str(i),'/Encoding':{'/Differences':[1,'/degree']}} for i in range(F.MAX_FONTS)}};self.assertEqual(len(F.font_maps(resources)),F.MAX_FONTS);resources['/Font']['extra']={'/BaseFont':'/extra'}
  with self.assertRaises(ValueError):F.font_maps(resources)
 def test_exact_resource_depth_count_and_differences_bounds(self):
  r=font(difference=[v for i in range(256) for v in (i,'/MT48')]);self.assertEqual(len(F.font_maps(r)['ModelFont']['mapping']),256);r['/Font']['/F1']['/Encoding']['/Differences'].append('/degree')
  with self.assertRaises(ValueError):F.font_maps(r)
  r={};node=r
  for _ in range(F.MAX_DEPTH):node['/XObject']={'/Child':{'/Resources':{}}};node=node['/XObject']['/Child']['/Resources']
  self.assertEqual(F.font_maps(r),{});node['/XObject']={'/Extra':{'/Resources':{}}}
  with self.assertRaises(ValueError):F.font_maps(r)
  r={'/XObject':{str(i):{'/Resources':{}} for i in range(F.MAX_RESOURCES-1)}};self.assertEqual(F.font_maps(r),{});r['/XObject']['extra']={'/Resources':{}}
  with self.assertRaises(ValueError):F.font_maps(r)
 def test_exact_label_limit_and_next_value(self):
  chars=[]
  for i in range(F.MAX_LABELS+1):
   for j in range(1,5):
    c=char(j,j*5);c.update(top=40+i*12,bottom=48+i*12,doctop=40+i*12);chars.append(c)
  self.assertEqual(len(read(chars[:-4])['labels']),F.MAX_LABELS)
  with self.assertRaises(ValueError):read(chars)
 def test_nearby_existing_heading_keeps_its_original_position(self):
  chars=[char(i,i*5) for i in range(1,5)];e=read(chars);r={'text':'090°','x':5,'y':47};self.assertEqual(F.merge([r],e),[r]);self.assertEqual(len(F.merge([],e)),1)
 def test_full_automatic_source_reading_retains_recovered_labels_and_both_hands(self):
  import tempfile
  from test_vac_auto_circuits import fixture,invented_pdf
  import vac_auto as A
  v=fixture();v['labels'][0]['text']=r'\001\002';v['labels'][1]['text']=r'\001\002\003\004'
  body=invented_pdf(v)
  # Fabricate a valid source font dictionary and xref; no real source is read.
  import io
  from pypdf import PdfReader,PdfWriter
  reader=PdfReader(io.BytesIO(body));writer=PdfWriter();writer.add_page(reader.pages[0]);from pypdf.generic import DictionaryObject,NameObject,ArrayObject,NumberObject
  writer.pages[0]['/Resources']['/Font']['/F1'].get_object()[NameObject('/Encoding')]=DictionaryObject({NameObject('/Differences'):ArrayObject([NumberObject(1),NameObject('/MT49'),NameObject('/MT51'),NameObject('/MT48'),NameObject('/MT176')])});stream=io.BytesIO();writer.write(stream)
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(stream.getvalue());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};out=A.extract_automatic(entry);labels=out['vac']['fontLabelCandidates']['VAC'][0]
   self.assertTrue(labels['labels']);self.assertEqual({r['text'] for r in labels['labels']},{'13','130°'});self.assertEqual({r['hand'] for r in out['vac']['circuits']},{'MG','MD'});self.assertEqual(labels['sha256'],A.circuit_source_sha(p));self.assertEqual(labels['page'],1)
 def test_rotated_headings_are_grouped_without_changing_source_positions(self):
  import math
  for angle,scale in [(-37,1),(37,1),(90,1),(11,9),(142,8)]:
   a=math.radians(angle);u=(math.cos(a),math.sin(a));chars=[]
   for i in range(4):
    x,y=100+5*i*u[0],120+5*i*u[1];c=char(i+1,x);c.update(top=y-5,bottom=y+3,matrix=(scale*u[0],-scale*u[1],scale*u[1],scale*u[0],x,1000-y),adv=5/scale);chars.append(c)
   saved=copy.deepcopy(chars);r=F.read(types.SimpleNamespace(chars=chars,height=1000),font(),sha256='a'*64,number=2);self.assertEqual(chars,saved);self.assertEqual(r['labels'][0]['text'],'090°');self.assertEqual((r['labels'][0]['x'],r['labels'][0]['y']),(100,120));self.assertEqual(r['stats']['rotated'],4)
 def test_repeat_and_disk_independence(self):
  import builtins
  chars=[char(i,i*5) for i in range(1,5)];first=read(chars)
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected disk access')):self.assertEqual(read(chars),first)

if __name__=='__main__':unittest.main()
