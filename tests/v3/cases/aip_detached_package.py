"""Invented detached-heading HTML tables; no source text or source coordinates."""
import copy
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
from lib import ROOT, case


def setup():
    if str(ROOT / 'tools') not in sys.path:
        sys.path.insert(0, str(ROOT / 'tools'))
    from aip import sources, readers
    p = copy.deepcopy(sources.load()['sloveniacontrol'])
    p.update(country='Invented Republic', publisher='Invented Publisher')
    return readers.load(p['reader']), p


def pages(flow='FB'):
    rows = [('AXOPA', '460000N 0140000E'), ('AXOPB', '460100N 0140000E'), ('AXOPC', '460200N 0140000E')]
    points = '<h2>ENR 4.4</h2><table class="ENR-table">' + ''.join('<tr><td>'+n+'</td><td>'+pos+'</td><td></td><td>FRA (I)</td></tr>' for n,pos in rows) + '</table>'
    route = '<h2>ENR 3.2</h2><table class="ENR-table"><tr class="Table-row-type-1"><td>Z901</td></tr>'
    for i,(name,pos) in enumerate(rows):
        route += '<tr class="Table-row-type-2"><td>▲</td><td>'+name+'</td><td>'+pos+'</td></tr>'
        if i < 2:
            vals = ['(RNAV 5)','1.0','','FL 200 3000 ft AMSL','','Odd' if 'F' in flow else '', 'Even' if 'B' in flow else '', 'H24']
            route += '<tr class="Table-row-type-3"><td colspan="2">'+vals[0]+'</td>' + ''.join('<td>'+x+'</td>' for x in vals[1:]) + '</tr>'
    route += '</table>'
    return dict(cover='<p>Invented Republic Invented Publisher Effective date: 12 NOV 2026 AIP AMDT 01/2026</p>',gen='<p>Invented Publisher</p>',points=points,routes=[route])


@case('K889', 'Detached package: exact geometry, published flows and independent vertical bands', 'K', static=True, tags=('airways-readers',))
def k889(c):
    r,p=setup()
    for flow in ('F','B','FB'):
        got=r.read(pages(flow),p)
        c.eq((len(got['points']),len(got['segments']),got['stats']['direction_unknown']),(3,2,0),what='exact counts')
        c.eq([(s['dir'],s['nm'],s['lower'],s['upper']) for s in got['segments']],[(flow,1.0,3000,20000)]*2,what='source facts')
        c.eq('FRA (I)' in got['points'][0]['remarks'],True,what='FRA point remarks retained without links')
        c.eq(all('track' in s['incomplete'] and 'trk' not in s for s in got['segments']),True,what='no invented track')


@case('K890', 'Detached package: blank or unsupported direction cells never inherit permission', 'K', static=True, tags=('airways-readers',))
def k890(c):
    r,p=setup(); m=pages('')
    got=r.read(m,p);c.eq(got['stats']['direction_unknown'],2,what='blank means unknown')
    m=pages();m['routes'][0]=m['routes'][0].replace('Odd','Unpublished')
    c.eq(r.read(m,p)['stats']['direction_unknown'],2,what='unread vocabulary does not partly open a leg')


@case('K891', 'Detached package: damaged points, gaps and wrong distances never create shortcuts', 'K', static=True, tags=('airways-readers',))
def k891(c):
    r,p=setup()
    for old,new in [('460100N 0140000E','invalid position'),('1.0','99.0'),('>1.0<','><')]:
        m=pages();m['routes'][0]=m['routes'][0].replace(old,new)
        c.eq(len(r.read(m,p)['segments']),0,what='broken chain or distance refused')


@case('K892', 'Detached package: conflicting identities and unsupported merged cells refuse incident legs', 'K', static=True, tags=('airways-readers',))
def k892(c):
    r,p=setup();m=pages();m['points']=m['points'].replace('460100N','461100N')
    c.eq(len(r.read(m,p)['segments']),0,what='conflicting identity has no incident edges')
    m=pages();m['routes'][0]=m['routes'][0].replace('<td colspan="2">','<td colspan="2" rowspan="2">')
    c.eq(len(r.read(m,p)['segments']),0,what='unsupported inheritance refused')


@case('K893', 'Detached package: common identity, dates, finite derivative and profile reuse', 'K', static=True, tags=('airways-readers',))
def k893(c):
    r,p=setup()
    from aip import common,sets
    for country in ('Invented Republic','Another Republic'):
        q=copy.deepcopy(p);q['country']=country;m=pages();m['cover']=m['cover'].replace('Invented Republic',country)
        got=common.convert_package(r,q,sets.Rule(q),m,'2026-12-01')
        c.eq(got[1:3],(3,2),what='same family, different country')
        json.dumps(got[0],allow_nan=False)
    for field in ('country','publisher'):
        q=copy.deepcopy(p);q[field]='Wrong Owner'
        try:r.identify(pages(),q)
        except common.Refusal as e:c.eq(e.reason,'not-enr',what='printed owner')
        else:c.eq('accepted','not-enr',what='printed owner')


@case('K894', 'Detached package: common writer retains unknown-direction candidate and installs nothing', 'K', static=True, tags=('airways-readers',))
def k894(c):
    r,p=setup()
    from aip import common,sets
    import base_upload
    packet=common.convert_package(r,p,sets.Rule(p),pages(''),'2026-12-01')
    name=sets.Rule(p).file_name(effective=packet[4][0])
    info={'name':name,p['id']:{'geojson':packet[0]}}
    with tempfile.TemporaryDirectory() as folder,patch('aip.sources.load',return_value={p['id']:p}):
        try:base_upload._write_pdf_enr(folder,info,10,'a'*64,p['id'])
        except base_upload.Refused as e:c.eq(e.code,'unread-direction',what='mandatory refusal')
        else:c.eq('installed','unread-direction',what='mandatory refusal')
        c.eq((Path(folder)/'sia').exists(),False,what='no installation')


@case('K895', 'Detached package: bounded layout, missing edition and unknown row barriers', 'K', static=True, tags=('airways-readers',))
def k895(c):
    r,p=setup()
    from aip.common import Refusal
    for value in (True,-1,999,float('nan')):
        q=copy.deepcopy(p);q['layout']['distanceColumn']=value
        try:r.read(pages(),q)
        except Refusal as e:c.eq(e.reason,'bad-values',what='bounded numeric layout')
        else:c.eq('accepted','bad-values',what='bounded numeric layout')
    m=pages();m['cover']='<p>Invented Republic Invented Publisher</p>'
    try:r.identify(m,p)
    except Refusal as e:c.eq(e.reason,'no-amendment',what='missing edition')
    else:c.eq('accepted','no-amendment',what='missing edition')
    m=pages();m['routes'][0]=m['routes'][0].replace('<tr class="Table-row-type-3">','<tr><td>Unread barrier</td></tr><tr class="Table-row-type-3">')
    c.eq(len(r.read(m,p)['segments']),0,what='unknown rows interrupt the chain')

    m=pages(); marker='<tr class="Table-row-type-3">'
    row=m['routes'][0].split(marker)[1].split('</tr>')[0]+'</tr>'
    m['routes'][0]=m['routes'][0].replace(marker,marker+row+marker)
    c.eq(len(r.read(m,p)['segments']),0,what='duplicate leg rows never choose a last value')
    # an untrusted package: the legs are bounded WHILE reading (not after the whole page is held), and equal remarks of a table are ONE string
    import eaip_annexe15 as core

    def chain(n, notes=0):
        pts = [('AXOPA', '460000N 0140000E'), ('AXOPB', '460100N 0140000E')]
        t = '<table class="ENR-table">' + ''.join('<tr><td>' + 'N' * 390 + str(k) + '</td></tr>' for k in range(notes)) + '<tr class="Table-row-type-1"><td>Z901</td></tr>'
        for i in range(n + 1):
            t += '<tr class="Table-row-type-2"><td>x</td><td>' + pts[i % 2][0] + '</td><td>' + pts[i % 2][1] + '</td></tr>'
            if i < n:
                t += '<tr class="Table-row-type-3"><td colspan="2">(RNAV 5)</td><td>1.0</td><td></td><td>FL 200 3000 ft AMSL</td><td></td><td>Odd</td><td>Even</td><td>H24</td></tr>'
        return t + '</table>'
    m = pages(); m['routes'] = [chain(8, notes=10)]
    with patch.object(core, 'MAX_SEGMENTS', 40):      # the parser bounds the rows of ONE table by the same constant: the sum over the tables of a package is the reader's to bound
        ok = r.read(m, p)['segments']
    c.eq((len(ok), len({id(x['remarks']) for x in ok}), len(ok[0]['remarks']) > 3000), (8, 1, True), 'the legs of a table that print the same remarks share ONE string (a distinct text costs the bytes of the input, not 4000 characters a leg)', what='shared remarks')
    m['routes'] = [chain(8, notes=10)] * 5      # 40 legs: at the bound
    with patch.object(core, 'MAX_SEGMENTS', 40):
        at_bound = len(r.read(m, p)['segments'])
    m['routes'] = [chain(8, notes=10)] * 6      # 48 legs over five tables of the bound: refused while reading
    with patch.object(core, 'MAX_SEGMENTS', 40):
        try:
            r.read(m, p)
            got = 'accepted'
        except Refusal as e:
            got = (e.reason, str(e))
    c.eq((at_bound, got), (40, ('bad-values', 'too many legs')), 'the legs of all the tables of a package are bounded: at the bound it reads, one leg over it refuses with the reason of the other bounds', what='too many legs')
