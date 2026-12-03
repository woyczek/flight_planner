"""Pure bounded physical-grid validator shared by author procedure readers."""
import json,math

def dump(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def finite(v,lo,hi):return type(v) in (int,float) and lo<=v<=hi and math.isfinite(v)

def _box(value,width,height):
    if not isinstance(value,list) or len(value)!=4 or not all(finite(v,0,width if k%2==0 else height) for k,v in enumerate(value)) or value[0]>=value[2] or value[1]>=value[3]:raise ValueError('invalid procedure grid box')
    return value

def validate(native,*,columns,max_chars,max_tables,max_rows,max_cell):
    try:n=len(dump(native))
    except (ValueError,TypeError,RecursionError):raise ValueError('invalid procedure grid JSON') from None
    if n>max_chars or not isinstance(native,dict) or type(native.get('schema')) is not int or native['schema']!=1:raise ValueError('procedure grid input bound or schema')
    width,height=native.get('width'),native.get('height')
    if not finite(width,20,10000) or not finite(height,20,10000) or type(native.get('page')) is not int or not 1<=native['page']<=2000:raise ValueError('procedure grid dimensions or page')
    tables=native.get('tables')
    if not isinstance(tables,list) or len(tables)>max_tables:raise ValueError('procedure grid table bound')
    total=0
    for table in tables:
        if not isinstance(table,dict):raise ValueError('invalid procedure grid table')
        box=_box(table.get('bbox'),width,height);rows=table.get('rows');boxes=table.get('boxes')
        if not isinstance(rows,list) or not isinstance(boxes,list) or len(rows)!=len(boxes):raise ValueError('missing procedure physical cells')
        total+=len(rows)
        if total>max_rows:raise ValueError('procedure physical row bound')
        for row,bs in zip(rows,boxes):
            if not isinstance(row,list) or len(row)!=columns or not isinstance(bs,list) or len(bs)!=columns:raise ValueError('unsupported number of physical columns')
            previous=None
            for value,b in zip(row,bs):
                if value is None:
                    if b is not None:raise ValueError('missing procedure cell with a physical box')
                    continue
                if not isinstance(value,str) or len(value)>max_cell:raise ValueError('procedure cell bound or type')
                cell=_box(b,width,height)
                if not (box[0]<=cell[0]<cell[2]<=box[2] and box[1]<=cell[1]<cell[3]<=box[3]) or previous is not None and cell[0]<previous:raise ValueError('overlapping or misplaced procedure cells')
                previous=cell[2]
    return tables
