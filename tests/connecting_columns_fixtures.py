"""Independent invented words, rules, cells and source metadata."""
import copy
PROFILE={'country':'MODEL STATE','publisher':'MODEL AIS'}


def word(text,x,y,width=None):
    return {'text':text,'x0':x,'x1':x+(width if width is not None else max(2,len(text)*2)),'top':y,'bottom':y+4,'font':'ModelFont'}


def fixture(shape='departure',merge=0,count=3,page=1):
    anchors=[50,250,450] if shape!='arrival-direct' else [50,450]
    airport='ZAAA'
    labels={'departure':[airport+' SID Final Waypoint',airport+' FRA Departure Connecting Point','Flight Plan'],
            'arrival':[airport+' Arrival Connecting Point',airport+' STAR Initial Waypoint','Flight Plan'],
            'arrival-direct':[airport+' Arrival Connecting Point','Flight Plan']}[shape]
    w=[]
    for i,label in enumerate(labels):
        x=anchors[i]
        for token in label.split():w.append(word(token,x,100));x=w[-1]['x1']+2
    rules=[{'x0':40,'x1':900,'top':95},{'x0':40,'x1':900,'top':110}]
    for j in range(count):
        y=114+j*16
        for i,x in enumerate(anchors[:-1]):
            if i==merge and j>0:continue
            token='ZENAA' if i==0 else 'ZENAB';w.append(word(token,x,y))
        expression='DCT ZENAA' if shape=='arrival-direct' else 'ZENAA-Z801-ZENAB-DCT'
        x=anchors[-1]
        for token in expression.split():w.append(word(token,x,y));x=w[-1]['x1']+2
        level=110+(j+1)*16
        if j==count-1 or merge is None:rules.append({'x0':40,'x1':900,'top':level})
        elif merge==0:rules.append({'x0':240,'x1':900,'top':level})
        elif merge==1:rules.extend([{'x0':40,'x1':240,'top':level},{'x0':440,'x1':900,'top':level}])
    meta=['AIP MODEL STATE','MODEL AIS','ENR 3.3 - '+str(page),'06 JUN 2030','AIRAC AMDT 02/30']
    if page==1:meta+=['ENR 3.3 Other Routes','ENR 3.3.1 FRA Connecting routes']
    for i,line in enumerate(meta):
        x=40
        for token in line.split():w.append(word(token,x,10+i*8));x=w[-1]['x1']+2
    w.append(word('Remark',40,140+count*16))
    d={'page':page,'width':1000,'height':4000,'words':w,'rules':rules}
    return texts(d),d


def texts(native):
    w=sorted(native['words'],key=lambda x:(x['top'],x['x0']));lines=[]
    for a in w:
        if lines and a['top']==lines[-1][0]['top']:lines[-1].append(a)
        else:lines.append([a])
    return '\n'.join(' '.join(a['text'] for a in line) for line in lines)
