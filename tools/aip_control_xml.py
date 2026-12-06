"""Pure bounded AIXM 4.5 top-level scan, with raw namespace preflight."""
import re
import xml.etree.ElementTree as ET
from xml.parsers import expat

MAX_CHARS, MAX_NODES, MAX_DEPTH, MAX_MEMBERS = 64000000, 2000000, 40, 100000
MAX_TEXT = 4000
MAX_MEMBER_NODES = 32768
NAME = re.compile(r'^[A-Za-z_][A-Za-z0-9_.:-]{0,127}$')


def scan(text, consume, *, max_chars=MAX_CHARS, max_nodes=MAX_NODES, max_depth=MAX_DEPTH, max_members=MAX_MEMBERS, max_member_nodes=MAX_MEMBER_NODES):
    if not callable(consume) or any(type(v)is not int or not 1<=v<=ceiling for v,ceiling in ((max_chars,MAX_CHARS),(max_nodes,MAX_NODES),(max_depth,MAX_DEPTH),(max_members,MAX_MEMBERS),(max_member_nodes,MAX_MEMBER_NODES))):
        raise ValueError('invalid control XML limits')
    if not isinstance(text,str) or not text or len(text)>max_chars:
        raise ValueError('control XML input bound')
    depth=nodes=characters=members=member_nodes=0
    parser=expat.ParserCreate()
    def forbidden(*args):raise ValueError('control XML declaration unsupported')
    def start(name,attrs):
        nonlocal depth,nodes,characters,members,member_nodes
        depth+=1;nodes+=1;characters=0
        if depth>max_depth or nodes>max_nodes or not NAME.fullmatch(name) or len(attrs)>32:
            raise ValueError('control XML complexity bound')
        if depth==2:
            member_nodes=0
            members+=1
            if members>max_members:raise ValueError('control XML member bound')
        if depth>=2:
            member_nodes+=1
            if member_nodes>max_member_nodes:raise ValueError("control XML member node bound")
        declarations=0
        for key,value in attrs.items():
            if key=='xmlns' or key.startswith('xmlns:'):
                declarations+=1
                if len(value)>256 or declarations>16:raise ValueError('control XML namespace bound')
            if not NAME.fullmatch(key) or len(value)>4000:raise ValueError('control XML attribute bound')
    def end(name):
        nonlocal depth,characters
        depth-=1;characters=0
    def data(value):
        nonlocal characters
        characters+=len(value)
        if characters>MAX_TEXT:raise ValueError('control XML text bound')
        if depth==1 and value.strip():raise ValueError('control XML root text')
    parser.StartElementHandler=start;parser.EndElementHandler=end;parser.CharacterDataHandler=data
    parser.StartDoctypeDeclHandler=forbidden;parser.EntityDeclHandler=forbidden;parser.ExternalEntityRefHandler=forbidden
    try:
        for offset in range(0,len(text),65536):parser.Parse(text[offset:offset+65536],False)
        parser.Parse('',True)
    except (expat.ExpatError,UnicodeError):raise ValueError('invalid control XML') from None
    reader=ET.XMLPullParser(events=('start','end'));stack=[];root=None;attrs=None;total=0
    def drain():
        nonlocal root,attrs,total
        for event,element in reader.read_events():
            if event=='start':
                stack.append(element.tag)
                if len(stack)==1:
                    if element.tag!='AIXM-Snapshot' or element.get('version')!='4.5':raise ValueError('unsupported control XML root')
                    root=element;attrs=dict(element.attrib)
            else:
                if len(stack)==2:
                    consume(element);total+=1;root.remove(element);element.clear()
                stack.pop()
    try:
        for offset in range(0,len(text),65536):reader.feed(text[offset:offset+65536]);drain()
        reader.close();drain()
    except (ET.ParseError,UnicodeError):raise ValueError('invalid control XML') from None
    if stack or root is None:raise ValueError('unclosed control XML')
    return {'attributes':attrs,'members':total,'nodes':nodes}
