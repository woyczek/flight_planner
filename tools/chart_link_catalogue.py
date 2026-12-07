"""Build a private publisher-chart inventory from a retained national ZIP only."""
import argparse,hashlib,json,pathlib,re,urllib.parse,os,secrets
import datetime
from aip_fact_encoding import encoded
import zip_guard
import aip_chart_index as index

MAX_PACKAGE=1024*1024*1024
MAX_PAGES=2000
MAX_ALL=128*1024*1024

def build(path,base,country,cycle):
 if not isinstance(country,str) or not isinstance(cycle,str) or not index.https(base) or not base.endswith('/') or not re.fullmatch(r'[a-z]{2}',country) or not re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}',cycle):raise ValueError('invalid chart package context')
 datetime.date.fromisoformat(cycle)
 if urllib.parse.urlsplit(base).fragment:raise ValueError('fragment in chart base')
 path=pathlib.Path(path)
 if not 0<path.stat().st_size<=MAX_PACKAGE:raise ValueError('chart package byte bound')
 items=[];rejected=[];pages=0;total=0;seen=set();retained=0
 directory=zip_guard.directory(path)
 if not directory or directory[0]>20000 or directory[1]>8*1024*1024:raise ValueError('chart package directory bound')
 with zip_guard.open_zip(path) as z:
  names=z.namelist()
  roots={n[:n.rfind('html/index')] for n in names if re.search(r'(?:^|/)html/index[^/]*\.html$',n)}
  alternate={n.split('/eAIP/',1)[0]+'/' for n in names if '/eAIP/' in n}
  if any(n.startswith('eAIP/') for n in names):alternate.add('')
  roots.update(n[:-len('index.html')] for n in names if n.endswith('index.html') and n[:-len('index.html')] in alternate and not re.search(r'(?:^|/)html/index[.]html$',n))
  if len(roots)!=1:raise ValueError('ambiguous eAIP root')
  root=next(iter(roots));members={info.filename for info in z.infolist()}
  for info in z.infolist():
   name=info.filename
   if not name.startswith((root+'html/',root+'eAIP/')) or not name.lower().endswith(('.html','.htm')) or not re.search(r'AD[-_ ]?[24][. _-]',name,re.I):continue
   if '-en-GB' not in name and '-en-' not in name:continue
   if len(name)>1000:raise ValueError('chart member name bound')
   if name in seen or '..' in pathlib.PurePosixPath(name).parts or '\\' in name or info.flag_bits&1:raise ValueError('unsafe or duplicate chart index member')
   seen.add(name);pages+=1;total+=info.file_size
   if pages>MAX_PAGES or info.file_size>index.MAX_HTML or total>MAX_ALL:raise ValueError('chart package HTML bound')
   with z.open(info) as stream:body=stream.read(index.MAX_HTML+1)
   if len(body)>index.MAX_HTML:raise ValueError('chart member exceeds bound')
   url=urllib.parse.urljoin(base,urllib.parse.quote(name[len(root):],safe='/'))
   try:
    d=index.read_bytes(body,url)
   except (ValueError,UnicodeError) as e:
    error={'member':name,'reason':str(e)[:160]};retained+=len(encoded(error).encode('utf-8'))+1
    if retained>index.MAX_OUTPUT:raise ValueError('chart package retained output bound')
    rejected.append(error);continue
   for row in d['charts']:
    row['archiveMember']=name
    target=urllib.parse.unquote(urllib.parse.urlsplit(row['url']).path)
    prefix=urllib.parse.urlsplit(base).path
    member=root+target[len(prefix):] if target.startswith(prefix) else None
    row['pdfArchiveMember']=member if member in members else None
    row['storedInArchive']=bool(member in members)
   errors=[{'member':name,**row} for row in d['rejected']]
   retained+=sum(len(encoded(row).encode('utf-8'))+1 for row in d['charts']+errors)
   if retained>index.MAX_OUTPUT:raise ValueError('chart package retained output bound')
   items.extend(d['charts']);rejected.extend(errors)
   if len(items)+len(rejected)>20000:raise ValueError('chart package result count bound')
 if not pages:raise ValueError('no English AD index pages in package')
 digest=hashlib.sha256()
 with path.open('rb') as stream:
  for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
 result={'schema':1,'kind':'publisher-chart-index','country':country,'cycle':cycle,'base':base,'archive':{'sha256':digest.hexdigest()},'pages':pages,'items':items,'rejected':rejected,'editionVerified':False}
 if len(json.dumps(result,ensure_ascii=False,separators=(',',':')).encode('utf-8'))>16*1024*1024:raise ValueError('chart package output bound')
 return result

def main():
 p=argparse.ArgumentParser();p.add_argument('package');p.add_argument('--base',required=True);p.add_argument('--country',required=True);p.add_argument('--cycle',required=True);p.add_argument('--out',required=True);args=p.parse_args();target=pathlib.Path(args.out).absolute();local=pathlib.Path(__file__).resolve().parents[1]/'data/local'
 from aip.site_cache import confined
 if not target.is_relative_to(local):raise ValueError('chart inventory output must be under data/local')
 confined(local.parent,target)
 d=build(args.package,args.base,args.country,args.cycle);target.parent.mkdir(parents=True,exist_ok=True);body=json.dumps(d,ensure_ascii=False,separators=(',',':')).encode('utf-8');temp=target.parent/('.chart-index-'+secrets.token_hex(8)+'.part')
 try:
  with temp.open('xb') as f:f.write(body)
  confined(local.parent,target);os.replace(temp,target)
 finally:temp.unlink(missing_ok=True)
 print(json.dumps({'pages':d['pages'],'charts':len(d['items']),'rejected':len(d['rejected'])}))
if __name__=='__main__':main()
