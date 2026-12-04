"""Pure exact JSON budget and refused-name bounds for author procedure readers."""
import json

def dump(value):
    try:return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    except (ValueError,TypeError,OverflowError,RecursionError):raise ValueError('procedure result is not bounded finite JSON') from None

class Result:
    def __init__(self,kind,limit):self.value={'kind':kind,'tables':[],'warnings':[]};self.limit=limit;self.used=len(dump(self.value))
    def append(self,key,value):
        if key not in ('tables','warnings','refused'):raise ValueError('unknown procedure result field')
        if key=='refused':
            if not isinstance(value,str) or not 1<=len(value)<=64 or any(ord(c)<32 or ord(c)==127 for c in value) or len(self.value.get(key,[]))>=128:raise ValueError('refused procedure name bound')
        cost=(len(dump(key))+4) if key not in self.value else 0
        values=self.value.get(key,[]);cost+=len(dump(value))+bool(values)
        if self.used+cost>self.limit:raise ValueError('procedure result output bound')
        self.used+=cost
        if key not in self.value:self.value[key]=values
        values.append(value)
    def warn(self,value):self.append('warnings',value)
    def refuse(self,name):
        if name not in self.value.get('refused',[]):self.append('refused',name)
    def sync(self):self.used=len(dump(self.value))
    def finish(self):
        if len(dump(self.value))>self.limit:raise ValueError('procedure result output bound')
        return self.value
