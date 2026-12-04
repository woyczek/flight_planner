"""Offline native-grid evidence replay; no registration or active installation.

Input and reports stay under data/local. A report can replace only this tool's
report for the same source identity, never an unrelated JSON document.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import safe_json
from proc_native_grid import validate
import proc_star_route_grid
import proc_common_coding_grid
import proc_transition_grid

ROOT=Path(__file__).resolve().parents[1]
TOOL='eaip-grid-replay-v2'
MAX_REPORT_BYTES=16000000
READERS={'star-route-grid':proc_star_route_grid,'common-coding-grid':proc_common_coding_grid,'transition-grid':proc_transition_grid}

def pages_of(value):
    if (not isinstance(value,dict) or set(value)!={'pages','texts','fonts'} or type(value['pages']) is not int or not 1<=value['pages']<=2000
            or type(value['fonts']) is not int or not 0<=value['fonts']<=1000000 or not isinstance(value['texts'],list) or not 1<=len(value['texts'])<=4):
        raise ValueError('invalid native grid acquisition envelope')
    pages=[];seen=set()
    for raw in value['texts']:
        if not isinstance(raw,str) or len(raw)>200000:raise ValueError('native page text bound')
        page,why=safe_json.loads(raw)
        if why:raise ValueError('invalid native page JSON')
        validate(page)
        if page['page']>value['pages'] or page['page'] in seen:raise ValueError('inconsistent native page numbers')
        seen.add(page['page']);pages.append(page)
    if [p['page'] for p in pages]!=list(range(pages[0]['page'],pages[0]['page']+len(pages))):raise ValueError('nonconsecutive native acquisition pages')
    return pages

def replay(value):
    pages=pages_of(value);report={'schema':1,'tool':TOOL,'pages':[],'complete':False,'installed':False}
    for page in pages:
        rows=[w['text'] for w in page['context']]+[cell for table in page['tables'] for row in table['rows'] for cell in row if isinstance(cell,str)]
        results={}
        for name,module in READERS.items():
            if not module.detect(rows):continue
            try:results[name]=module.read(rows,native=page)
            except ValueError:results[name]={'error':'reader-refused','tables':[],'warnings':['native page refused by '+name]}
        report['pages'].append({'page':page['page'],'readers':results})
    report['counts']={'acquiredPages':len(pages),'documentPages':value['pages'],'nativeTables':sum(len(p['tables']) for p in pages),
                      'returnedTables':sum(len(v['tables']) for p in report['pages'] for v in p['readers'].values())}
    report['pageAcquisitionComplete']=len(pages)==value['pages']
    return report

def local_path(root,path):
    root=Path(root).resolve();raw=root/Path(path);value=raw.resolve()
    if value==root or not value.is_relative_to(root) or value.suffix.lower()!='.json':raise ValueError('replay JSON path must remain under data/local')
    if raw.is_symlink() or raw.absolute()!=value or value.exists() and not value.is_file():raise ValueError('replay path is not a regular file')
    return value

def _identity(report):
    if not isinstance(report,dict) or report.get('tool')!=TOOL or type(report.get('schema')) is not int or report['schema']!=1:return None
    source=report.get('sourceSha256');capture=report.get('inputSha256')
    if isinstance(source,str) and re.fullmatch(r'[0-9a-f]{64}',source):return ('source',source)
    if source is None and isinstance(capture,str) and re.fullmatch(r'[0-9a-f]{64}',capture):return ('capture',capture)
    return None

def write_report(root,path,report):
    target=local_path(root,path);identity=_identity(report)
    if identity is None:raise ValueError('report identity required')
    try:body=(json.dumps(report,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode('utf-8')
    except (ValueError,TypeError,OverflowError,RecursionError):raise ValueError('invalid report JSON') from None
    if len(body)>MAX_REPORT_BYTES:raise ValueError('replay output bound')
    target.parent.mkdir(parents=True,exist_ok=True)
    try:stream=target.open('xb')
    except FileExistsError:
        # Open the existing file once. Verification and writing use the same
        # handle: a path replaced concurrently cannot make us truncate its JSON.
        stream=target.open('r+b')
        with stream:
            raw=stream.read(MAX_REPORT_BYTES+1)
            if len(raw)>MAX_REPORT_BYTES:raise ValueError('existing output is not this source report')
            try:value,why=safe_json.loads(raw.decode('utf-8-sig'))
            except UnicodeError:raise ValueError('existing output is not this source report') from None
            if why or _identity(value)!=identity:raise ValueError('existing output is not this source report')
            stream.seek(0);stream.write(body);stream.truncate()
    else:
        with stream:stream.write(body)
    return target

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--pages',required=True);parser.add_argument('--out',required=True);parser.add_argument('--source-sha256')
    args=parser.parse_args(argv);local=ROOT/'data/local'
    try:
        source=local_path(local,args.pages);target=local_path(local,args.out)
        if source==target:raise ValueError('input and report paths must differ')
        if args.source_sha256 and not re.fullmatch(r'[0-9a-f]{64}',args.source_sha256):raise ValueError('source SHA-256 syntax')
        with source.open('rb') as stream:raw=stream.read(4000001)
        if len(raw)>4000000:raise ValueError('native input JSON size')
        value,why=safe_json.loads(raw.decode('utf-8-sig'))
        if why:raise ValueError('invalid native input JSON')
        report=replay(value);report['sourceSha256']=args.source_sha256;report['inputSha256']=hashlib.sha256(raw).hexdigest()
        write_report(local,args.out,report);print(json.dumps(report['counts']))
    except (ValueError,OSError) as e:parser.error(str(e))

if __name__=='__main__':main()
