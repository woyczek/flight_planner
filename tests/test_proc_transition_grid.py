"""Invented transition/holding grids, measured structures with fictional values."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
sys.path.insert(0,str(Path(__file__).resolve().parent))
def word(value,x,y,width):return {'text':value,'box':[x,y,x+width,y+10]}

def ruled(values,spans):
    import copy
    rows=copy.deepcopy(values);n=len(rows[0]);boxes=[[[c*80,50+r*30,(c+1)*80,80+r*30] for c in range(n)] for r in range(len(rows))]
    for r,c,h,w in spans:
        boxes[r][c]=[c*80,50+r*30,(c+w)*80,50+(r+h)*30]
        for i in range(r,r+h):
            for j in range(c,c+w):
                if (i,j)!=(r,c):rows[i][j]=None;boxes[i][j]=None
    return {'bbox':[0,50,n*80,50+len(rows)*30],'rows':rows,'boxes':boxes}
import proc_transition_grid as R


def pages():
    rows=[['Designator','','','Route','','','','','','Remarks','',''],
          ['ZULAA 8 X\nZulaa eight xray transition','','','ZULAA - ZULAB - ZULAC','','','','','','Summary note','',''],
          ['RNAV Transition Coding Table of ZULAA 8 X']+['']*11,
          ['Path Terminator','Waypoint','','','','Course/Track ° MAG (° True)','DIST NM','Turn Direction','Constraints','','Navigation Specification','Remarks'],
          ['','Identifier','Flyover','','Coordinates','','','','Level','Speed','',''],
          ['IF','ZULAA','no','','N530000.00 E0120000.00','','','','A6400+','','RNAV 1',''],
          ['TF','ZULAB','no','','N530100.00 E0120100.00','030° (031.0°)','1.1','','A7400+','K210-','RNAV 1',''],
          ['TF','ZULAC','yes','','N530200.00 E0120200.00','030° (031.0°)','1.2','left','FL110-','K190-','RNAV 1','Source remark']]
    spans=[(0,0,1,3),(0,3,1,6),(0,9,1,3),(1,0,1,3),(1,3,1,6),(1,9,1,3),(2,0,1,12),(3,1,1,4),(3,8,1,2),(4,2,1,2)]+[(3,c,2,1) for c in (0,5,6,7,10,11)]+[(r,2,1,2) for r in range(5,8)]
    p={'schema':1,'page':3,'width':1200,'height':1000,'tables':[ruled(rows,spans)],'context':[word('RNAV ARRIVAL',20,5,100),word('TRANSITION to RWY 07 and RWY 25',420,5,300),word('ZZZX AD 2 MAP 12-4B',20,900,300)]}
    holds=[['RNAV Holding']+['']*8,
           ['Holding Point','Inbound Track ° True','Inbound Track ° MAG','Turn Direction','MAX IAS','Minimum Holding Altitude FT MSL / FL','Time','DIST NM','Remarks'],
           ['ZULAA','125.2°','124°','right','K210-','A6400','1.5 MIN','','Published holding note']]
    table=ruled(holds,[(0,0,1,9)])
    for box in [table['bbox']]+[b for r in table['boxes'] for b in r if b is not None]:box[1]+=400;box[3]+=400
    p['tables'].append(table);return p


class TransitionGrid(unittest.TestCase):
    def test_summary_empty_missing_and_short_cells_are_value_error(self):
        for value in ('',None):
            p=pages();p['tables'][0]['rows'][1][0]=value
            with self.assertRaises(ValueError):R._transition(p['tables'][0],'ZZZX',[])
        for row in (None,[],['ZULAA 8 X']):
            p=pages();p['tables'][0]['rows'][1]=row
            with self.assertRaises(ValueError):R._transition(p['tables'][0],'ZZZX',[])
    def test_summary_and_holding_audit_positive(self):
        p=pages();before=copy.deepcopy(p);v=R.audit(p);self.assertEqual(len(v['procedures']),1);self.assertEqual(len(v['holdings']),1);self.assertEqual(p,before)
    def test_contract_positions_unknown_and_explicit(self):
        for datum,known in (('',False),('Datum WGS84',True)):
            p=pages();v=R.read(['RNAV Transition Coding Table of ZULAA 8 X',datum],native=p)
            self.assertEqual(set(v),{'kind','tables','warnings'});self.assertEqual(len(v['tables']),1);table=v['tables'][0]
            self.assertEqual(set(table),{'title','kind','name','runways','transition','legs','partial','chart_data'})
            for leg in table['legs']:self.assertNotIn('seq',leg);self.assertEqual(leg['lat'] is not None,known)
            if known:self.assertEqual(table['legs'][0]['lat'],53);self.assertAlmostEqual(table['legs'][1]['lon'],12+1/60)
            self.assertEqual(table['legs'][2]['alt'],{'type':'max','ft':11000});self.assertEqual(table['legs'][2]['kt'],190);self.assertEqual(table['chart_data']['geometry']['failed'],0);self.assertEqual(len(table['chart_data']['geometry']['checks']),2)
    def test_bad_summary_refused_name_survives(self):
        p=pages();p['tables'][0]['rows'][1][0]='';v=R.read(['RNAV Transition Coding Table of ZULAA 8 X'],native=p)
        self.assertEqual(v['tables'],[]);self.assertEqual(v['refused'],['ZULAA 8X']);self.assertTrue(v['warnings'])
    def test_native_bound_and_bad_positions(self):
        p=pages();p['tables'][0]['rows'][6][4]='N536000 E0120100';v=R.read(['RNAV Transition Coding Table of ZULAA 8 X'],native=p);self.assertEqual(v['tables'],[])
        for p in (None,{},dict(schema=True)):
            with self.assertRaises(ValueError):R.read([],native=p)

if __name__=='__main__':unittest.main()
