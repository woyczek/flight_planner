"""AirNav Ireland, development capture of the eAIP pages (the NETWORK side of tools/airnav_eaip.py, split from it on 23 Dec 2026).

tools/airnav_eaip.py is a reader of the closed table (`aip.reader_table`): it only analyses pages it is GIVEN and holds no network, as every reader of the table. The development capture
that asks the publisher for the three pages, keeps the originals under data/local/airnav-eaip and replays the conversion lives here, outside the table: no identifier of a profile can load
it. It reaches out through the single door of the launcher (`outbound.opener`: the guard of the exit, the exact host, https, the same-host redirections only) and takes its addresses, its
bounds and its analysis from `airnav_eaip` at the moment it runs. The taking of the launcher (`aero_fetch.airnav`) does not go through here. Standard library only.
Run: `python tools/airnav_eaip.py [output folder] [--refresh] [--datum WGS84 --datum-reference TEXT]` (the reader hands over to this module).
"""
import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import airnav_eaip as A  # noqa: E402  (the reader: HOST, PAGES, DEV_CACHE, current_issue, page_url, convert, out_name: read as attributes at the moment of the call)


def main(argv=None):
    """Development replay/capture; originals stay local, refresh is explicit."""
    import argparse
    import hashlib
    import urllib.request
    import outbound
    network=outbound.opener(what='AirNav development capture')
    parser=argparse.ArgumentParser(description=A.__doc__)
    parser.add_argument('folder',nargs='?',default=os.path.join(A.DEV_CACHE,'replay'))
    parser.add_argument('--refresh',action='store_true')
    parser.add_argument('--datum',choices=('WGS84',))
    parser.add_argument('--datum-reference')
    args=parser.parse_args(sys.argv[1:] if argv is None else argv)
    os.makedirs(A.DEV_CACHE,exist_ok=True)
    def get(url):
        parsed=urllib.parse.urlsplit(url)
        if parsed.scheme!='https' or parsed.netloc!=urllib.parse.urlsplit(A.HOST).netloc:
            raise ValueError('unsupported development source host')
        key=hashlib.sha256(url.encode()).hexdigest();path=os.path.join(A.DEV_CACHE,key+'.html')
        if os.path.isfile(path) and not args.refresh:
            with open(path,'rb') as f:raw=f.read(A.MAX_ENR44_CHARS+1)
        else:
            with network.open(urllib.request.Request(url),timeout=60) as response:
                actual_url=response.geturl()
                raw=response.read(A.MAX_ENR44_CHARS+1)
            if len(raw)>A.MAX_ENR44_CHARS:raise ValueError('development source byte bound')
            digest=hashlib.sha256(raw).hexdigest();originals=os.path.join(A.DEV_CACHE,'originals');os.makedirs(originals,exist_ok=True)
            original=os.path.join(originals,digest+'.html')
            if not os.path.exists(original):
                with open(original,'wb') as f:f.write(raw)
            with open(path,'wb') as f:f.write(raw)
            with open(os.path.join(A.DEV_CACHE,key+'-'+digest+'.manifest.json'),'w',encoding='utf-8') as f:
                json.dump({'files':[{'url':actual_url,'requestedUrl':url,'name':os.path.basename(parsed.path),'sha256':digest,'bytes':len(raw),'file':os.path.relpath(original,A.DEV_CACHE)}]},f)
        if len(raw)>A.MAX_ENR44_CHARS:raise ValueError('development source byte bound')
        return raw.decode('utf-8','replace')
    cur=A.current_issue(get(A.AIM))
    if not cur:raise ValueError('publisher edition absent from retained AIM page')
    url,issue=cur
    pages=[get(A.page_url(url,name)) for name in A.PAGES]
    g,n,m=A.convert(pages[0],pages[1],issue,navaid_page=pages[2],datum=args.datum,datum_reference=args.datum_reference)
    os.makedirs(args.folder,exist_ok=True);path=os.path.join(args.folder,A.out_name(issue))
    with open(path,'w',encoding='utf-8') as f:json.dump(g,f,ensure_ascii=False)
    print(f'{path} : {n} points, {m} segments (publisher edition {issue})')



if __name__ == '__main__':
    main()
