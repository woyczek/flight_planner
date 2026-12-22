"""Invented source strips, reciprocal captions and L/R roles; no base input."""
import copy,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_runway_axes as R

def line(ref,y):return {'ref':ref,'stroke':True,'fill':False,'linewidth':3,'stroking_color':[0,0,0],'path':[['m',[100,y]],['l',[160,y]]]}
def labels():return [{'text':text,'x':x,'y':y} for text,x,y in [('091°',90,110),('271°',170,110),('09',95,100),('27',165,100)]]
def read(objects=None,records=None,table=None):return R.read([line('L0',110)] if objects is None else objects,labels() if records is None else records,bounds=[0,0,300,250],sha256='a'*64,page=2,table=table)

class RunwayAxes(unittest.TestCase):
 def test_source_wide_strip_matches_both_printed_designators(self):
  r=read();self.assertEqual([(a['runways'],a['publishedHeading']) for a in r['axes']],[(['09'],91),(['27'],271)]);self.assertEqual(r['axes'][0]['diagramPdfXY'],[[100,110],[160,110]]);self.assertEqual(r['axes'][0]['headingEvidence'][0]['page'],2);self.assertTrue(r['axes'][0]['requiresReview']);self.assertIn('diagram-axis-unqualified',r['axes'][0]['unread'])
 def test_filled_strip_and_reversed_native_paint_have_the_same_axis_roles(self):
  filled={'ref':'C0','fill':True,'stroke':False,'non_stroking_color':[0,0,0],'path':[['m',[100,108.5]],['l',[160,108.5]],['l',[160,111.5]],['l',[100,111.5]],['h']]};r=read([filled]);self.assertEqual({a['runways'][0] for a in r['axes']},{'09','27'});self.assertEqual(r['strips'][0]['method'],'filled-strip');p=filled['path'];filled['path']=[['m',p[3][1]],['l',p[2][1]],['l',p[1][1]],['l',p[0][1]],['h']];self.assertEqual({(tuple(a['runways']),a['publishedHeading']) for a in read([filled])['axes']},{(('09',),91),(('27',),271)})
 def test_parallel_source_table_assigns_left_right_in_both_directions(self):
  table={'sha256':'a'*64,'page':2,'rows':[{'runway':n,'qfuValue':q} for n,q in [('09L',91),('09R',91),('27L',271),('27R',271)]]};r=read([line('L0',105),line('L1',115)],labels()[:2],table);axes={a['runways'][0]:a for a in r['axes']};self.assertEqual(axes['09L']['diagramPdfXY'][0],[100,105]);self.assertEqual(axes['27R']['diagramPdfXY'][0],[160,105]);self.assertEqual(axes['09R']['diagramPdfXY'][0],[100,115]);self.assertEqual(axes['27L']['diagramPdfXY'][0],[160,115])
 def test_partial_parallel_table_does_not_rename_the_main_runway(self):
  table={'sha256':'a'*64,'page':2,'rows':[{'runway':n,'qfuValue':q} for n,q in [('09',91),('09R',91),('27L',271)]]}
  r=read(table=table);self.assertEqual({a['runways'][0]for a in r['axes']},{'09','27'})
  r=read(records=labels()[:2],table=table);self.assertTrue(all(not a['runways'] for a in r['axes']))
 def test_missing_caption_wrong_reciprocal_or_foreign_table_cannot_resolve(self):
  for rows in (labels()[1:], [dict(r,text='272°') if r['text']=='271°' else r for r in labels()]):self.assertEqual(read(records=rows)['axes'],[])
  with self.assertRaises(ValueError):read(table={'sha256':'b'*64,'page':2,'rows':[]})
 def test_ground_diagram_outside_source_map_and_narrow_route_are_not_strips(self):
  self.assertEqual(read([line('L0',300)])['strips'],[]);o=line('L0',110);o['linewidth']=1.4;self.assertEqual(read([o])['strips'],[])
 def test_overprints_keep_source_refs_and_no_extra_runway(self):
  a=line('L0',110);b=line('L1',110.2);r=read([a,b]);self.assertEqual(len(r['strips']),1);self.assertEqual([x['ref'] for x in r['strips'][0]['source']],['L0','L1']);self.assertEqual(len(r['axes']),2)
 def test_unique_arrow_requires_direction_lateral_and_upstream_agreement(self):
  axes=read();arrow={'objectRef':'C2','tipPdfXY':[90,110],'axisPdf':[1,0]};r=R.associate([arrow],axes);self.assertEqual(r[0]['axis']['runways'],['09'])
  for change in ({'axisPdf':[-1,0]},{'tipPdfXY':[90,120]},{'tipPdfXY':[130,110]}):self.assertIsNone(R.associate([dict(arrow,**change)],axes)[0]['axis'])
 def test_counts_work_and_output_have_exact_bound_pairs(self):
  r=read();n=r['stats']['checks'];chars=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(R,'MAX_CHECKS',n),patch.object(R,'MAX_OUTPUT',chars):self.assertEqual(read(),r)
  for name,value in [('MAX_CHECKS',n-1),('MAX_OUTPUT',chars-1)]:
   with patch.object(R,name,value),self.assertRaises(ValueError):read()
 def test_actual_strip_and_candidate_limits_then_one_beyond(self):
  objects=[line('L'+str(i),10+i*4) for i in range(R.MAX_STRIPS)];self.assertEqual(read(objects,[])['stats']['strips'],R.MAX_STRIPS)
  with self.assertRaises(ValueError):read(objects+[line('L99',150)],[])
  objects += [dict(copy.deepcopy(o),ref='C'+str(i)) for i,o in enumerate(objects)];self.assertEqual(read(objects,[])['stats']['candidates'],R.MAX_CANDIDATES)
  with self.assertRaises(ValueError):read(objects+[line('L100',10)],[])
 def test_rotated_parallel_diagram_keeps_left_right_roles(self):
  import math
  objects=[line('L0',105),line('L1',115)];records=labels()[:2];theta=math.radians(37)
  def rotate(p):return [150+(p[0]-130)*math.cos(theta)-(p[1]-110)*math.sin(theta),120+(p[0]-130)*math.sin(theta)+(p[1]-110)*math.cos(theta)]
  for o in objects:
   for command in o['path']:
    for i in range(1,len(command)):command[i]=rotate(command[i])
  for record in records:record['x'],record['y']=rotate([record['x'],record['y']])
  table={'sha256':'a'*64,'page':2,'rows':[{'runway':n,'qfuValue':q} for n,q in [('09L',91),('09R',91),('27L',271),('27R',271)]]};r=read(objects,records,table);self.assertEqual({a['runways'][0] for a in r['axes']},{'09L','09R','27L','27R'})
 def test_source_commands_and_objects_have_exact_bound_pairs(self):
  o=[{'ref':'C'+str(i),'path':[]} for i in range(R.MAX_OBJECTS)];self.assertEqual(read(o)['stats']['objects'],R.MAX_OBJECTS)
  with self.assertRaises(ValueError):read(o+[{'ref':'L0','path':[]}])
  o={'ref':'C0','path':[['h']]*R.MAX_COMMANDS};self.assertEqual(read([o])['stats']['commands'],R.MAX_COMMANDS);o['path'].append(['h'])
  with self.assertRaises(ValueError):read([o])
 def test_extended_axis_caption_corridors_at_boundary_and_beyond(self):
  rows=[{'text':text,'x':x,'y':y} for text,x,y in [('091°',0,110),('271°',260,110),('09',0,110),('27',260,110)]]
  self.assertEqual({a['runways'][0] for a in read(records=rows)['axes']},{'09','27'})
  for changes in ([('091°',-.001,110)],[('271°',260.001,110)],[('091°',0,125.001)],[('271°',260,125.001)]):
   bad=copy.deepcopy(rows)
   for text,x,y in changes:
    next(r for r in bad if r['text']==text).update(x=x,y=y)
   # Out-of-map or outside the finite caption corridor cannot resolve an axis.
   self.assertEqual(read(records=bad)['axes'],[])
 def test_extended_caption_ambiguity_and_reverse_paint_stay_source_bound(self):
  rows=[{'text':text,'x':x,'y':y} for text,x,y in [('091°',20,112),('271°',240,112),('09',20,112),('27',240,112)]]
  a=line('L0',110);a['path'].reverse();a['path'][0][0]='m';a['path'][1][0]='l'
  self.assertEqual({x['runways'][0] for x in read([a],rows)['axes']},{'09','27'})
  self.assertEqual(read(records=rows+[dict(rows[0],x=21)])['axes'],[])
  wrong=copy.deepcopy(rows);wrong[1]['text']='272°';self.assertEqual(read(records=wrong)['axes'],[])
  for r in rows:r['y']=140
  self.assertEqual(read(records=rows)['axes'],[])
 def test_arrow_corridor_extension_requires_the_same_published_caption(self):
  rows=[{'text':text,'x':x,'y':y} for text,x,y in [('091°',20,112),('271°',240,112),('09',20,112),('27',240,112)]];report=read(records=rows)
  for tip,axis,name in [([0,110],[1,0],'09'),([260,110],[-1,0],'27')]:
   arrow={'objectRef':'C2','tipPdfXY':tip,'axisPdf':axis};self.assertEqual(R.associate([arrow],report)[0]['axis']['runways'],[name])
   bad=dict(arrow,tipPdfXY=[tip[0]-.001 if name=='09' else tip[0]+.001,110]);self.assertIsNone(R.associate([bad],report)[0]['axis'])
  for ax in report['axes']:ax['headingEvidence']=[]
  self.assertIsNone(R.associate([{'objectRef':'C2','tipPdfXY':[0,110],'axisPdf':[1,0]}],report)[0]['axis'])
 def test_fill_is_independent_of_inherited_dash_but_strokes_are_not(self):
  filled={'ref':'C0','fill':True,'stroke':False,'non_stroking_color':[0,0,0],'path':[['m',[100,108.5]],['l',[160,108.5]],['l',[160,111.5]],['l',[100,111.5]],['h']]};expected=read([filled]);self.assertEqual(len(expected['axes']),2)
  for dash in ([[],0],[[4,3],0],[[4,3],2]):
   actual=read([dict(filled,dash=dash)]);self.assertEqual(actual,expected)
  for dash in ([[4,3],0],[[4,3],2]):self.assertEqual(read([dict(line('L0',110),dash=dash)])['axes'],[])
  self.assertEqual(len(read([dict(line('L0',110),dash=[[],0])])['axes']),2)
 def test_immediate_caption_family_is_not_erased_by_remote_printed_legends(self):
  rows=labels()+[{'text':'091°','x':20,'y':110}];self.assertEqual({a['runways'][0] for a in read(records=rows)['axes']},{'09','27'})
  # Two separate immediate captions remain ambiguous; this is not nearest-choice.
  self.assertEqual(read(records=rows+[{'text':'091°','x':85,'y':110}])['axes'],[])
 def test_arrow_caption_scan_is_once_per_axis_and_has_a_closed_bound(self):
  report=read();arrow={'objectRef':'C2','tipPdfXY':[90,110],'axisPdf':[1,0]};calls=[];pattern=R._Q
  class Counter:
   def fullmatch(self,text):calls.append(text);return pattern.fullmatch(text)
  with patch.object(R,'_Q',Counter()):self.assertEqual(len(R.associate([arrow]*64,report)),64)
  self.assertEqual(len(calls),4)
  # Two original reciprocal caption records are the entire allowed evidence.
  report['axes'][0]['headingEvidence'].append(copy.deepcopy(report['axes'][0]['headingEvidence'][0]))
  with self.assertRaisesRegex(ValueError,'caption bound'):R.associate([arrow],report)
 def test_unknown_frame_is_an_unread_not_absence_and_no_disk_is_used(self):
  self.assertEqual(R.read([],[],bounds=None,sha256='a'*64,page=1)['unread'],['map-frame-unread']);import builtins
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected disk access')):self.assertEqual(read(),read())

if __name__=='__main__':unittest.main()
