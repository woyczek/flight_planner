"""Pure finite JSON encoding; no JSON decoding or file access."""
import json

def encoded(value):
    try:
        return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise ValueError('invalid fact JSON') from None


def measure(value,limit=16000000):
    """Exact compact JSON length without serializing an amplified container."""
    if type(limit)is not int or not 1<=limit<=16000000:raise ValueError('invalid JSON size limit')
    memo={};active=set();nodes=0
    def size(v,depth):
        nonlocal nodes
        if depth>128:raise ValueError('fact JSON depth bound')
        container=isinstance(v,(dict,list))
        key=id(v)
        if container and key in active:raise ValueError('cyclic fact JSON')
        if container and key in memo:return memo[key]
        nodes+=1
        if nodes>2000000:raise ValueError('fact JSON work bound')
        if isinstance(v,dict):
            if any(not isinstance(k,str) for k in v):raise ValueError('fact JSON key')
            active.add(key);n=2+max(0,len(v)-1)
            for k,child in v.items():
                n+=len(encoded(k))+1+size(child,depth+1)
                if n>limit:raise ValueError('fact JSON size bound')
            active.remove(key)
        elif isinstance(v,list):
            active.add(key);n=2+max(0,len(v)-1)
            for child in v:
                n+=size(child,depth+1)
                if n>limit:raise ValueError('fact JSON size bound')
            active.remove(key)
        elif v is None or type(v)in(bool,int,float,str):n=len(encoded(v))
        else:raise ValueError('invalid fact JSON type')
        if n>limit:raise ValueError('fact JSON size bound')
        if container:memo[key]=n
        return n
    return size(value,0)
