"""Validated, quota-bound publisher replay cache; never an aviation database."""
import hashlib,json,os,re,secrets,shutil,time,urllib.parse
from pathlib import Path
import safe_json
MAX_BYTES=576*1024*1024
MAX_FILES=2048
MAX_ENTRIES=8192
MAX_AGE=28*86400
FREE_MARGIN=64*1024*1024
META_BYTES=8192
OWN=re.compile(r'[a-f0-9]{64}(?:-manifest)?[.](?:json|bin)$')
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,118}[.](?:pdf|html?)$',re.A)

def confined(data,path):
 """Check every existing descendant before any directory is created."""
 root=Path(data).absolute();path=Path(path).absolute()
 if root.is_symlink() or getattr(root,'is_junction',lambda:False)():raise ValueError('linked data root')
 if not path.is_relative_to(root):raise ValueError('cache outside data')
 real=root.resolve();node=root
 for part in path.relative_to(root).parts:
  node=node/part
  if node.is_symlink() or getattr(node,'is_junction',lambda:False)():raise ValueError('linked local path')
  if not node.resolve().is_relative_to(real):raise ValueError('cache outside data')
 return path

def logical_name(url,body,digest):
 raw=urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit('/',1)[-1])
 suffix='.pdf' if body.startswith(b'%PDF-') else '.html'
 return raw if NAME.fullmatch(raw) and (raw.endswith('.pdf') if suffix=='.pdf' else raw.endswith(('.html','.htm'))) else digest+suffix

def cached_get(data,source,get,refresh_urls=(),clock=time.time,refresh_all=False,discovery_urls=()):
 if not isinstance(source,str) or not re.fullmatch(r'[a-z][a-z0-9_]{1,23}',source):raise ValueError('invalid cache source')
 folder=confined(data,Path(data)/'local/sources'/source/'http')
 folder.mkdir(parents=True,exist_ok=True)
 stats={'reused':0,'downloaded':0,'identical':0,'evicted':0,'ignored':0}
 current=None;pending=None;deferred=None
 # One bounded snapshot belongs to this transport. Writers update it in place.
 entries={};metas={};references={};size=0;count=0
 def inventory():
  nonlocal size,count
  with os.scandir(folder) as rows:
   for i,e in enumerate(rows):
    if i>=MAX_ENTRIES:raise ValueError('cache directory entry bound')
    path=Path(e.path)
    if e.is_symlink() or getattr(path,'is_junction',lambda:False)():raise ValueError('linked cache entry')
    if re.fullmatch(r'[.]cache-[a-f0-9]{16}[.]part',e.name):path.unlink();continue
    if not OWN.fullmatch(e.name):
     stats['ignored']+=1
     if e.is_file(follow_symlinks=False):size+=e.stat(follow_symlinks=False).st_size;count+=1
     continue
    if not e.is_file(follow_symlinks=False):raise ValueError('non-file cache entry')
    entries[path]=e.stat(follow_symlinks=False).st_size
  size+=sum(entries.values());count+=len(entries)
  for path in list(entries):
   if path.suffix=='.json' and not path.name.endswith('-manifest.json'):
    d=metadata(path)
    if d is None:remove(path);remove(folder/(path.stem+'-manifest.json'))
    else:remember(path,d)
  for path in list(entries):
   if path.suffix=='.bin' and path.stem not in references:remove(path)
   if path.name.endswith('-manifest.json') and folder/(path.name[:-14]+'.json') not in metas:remove(path)
 def metadata(path):
  d,why=safe_json.read(str(path),META_BYTES,encoding='utf-8')
  if why or not isinstance(d,dict) or d.get('schema')!=2:return None
  if type(d.get('original'))is not bool or not re.fullmatch(r'[a-f0-9]{64}',str(d.get('sha256',''))) or type(d.get('validatedAt')) not in (int,float):return None
  if not isinstance(d.get('url'),str) or len(d['url'])>2000 or not isinstance(d.get('final'),str) or len(d['final'])>2000 or not NAME.fullmatch(str(d.get('name',''))):return None
  if type(d.get('bytes'))is not int or not 0<d['bytes']<=32*1024*1024:return None
  return d
 def remove(path):
  nonlocal size,count
  if path not in entries:return
  confined(data,path);path.unlink(missing_ok=True)
  size-=entries.pop(path);count-=1;stats['evicted']+=1
 def remember(path,d):
  previous=metas.get(path)
  if previous is not None:
   owners=references[previous['sha256']];owners.discard(path)
   if not owners:del references[previous['sha256']]
  metas[path]=d;references.setdefault(d['sha256'],set()).add(path)
 def forget(path):
  d=metas.pop(path)
  owners=references[d['sha256']];owners.remove(path)
  if not owners:del references[d['sha256']]
  remove(path);remove(folder/(path.stem+'-manifest.json'))
  if d['sha256'] not in references:remove(folder/(d['sha256']+'.bin'))
 def room(extra_bytes,extra_files,exclude):
  def fits():return size+extra_bytes<=MAX_BYTES and count+extra_files<=MAX_FILES
  if not fits():
   victims=sorted(((d['validatedAt'],p.name,p) for p,d in metas.items() if p!=exclude and current is not None and d.get('edition')!=current),key=lambda x:x[:2])
   for _,_,path in victims:
    if fits():break
    forget(path)
  if not fits():raise ValueError('current edition exceeds source cache quota')
  if shutil.disk_usage(folder).free<extra_bytes+FREE_MARGIN:raise ValueError('insufficient source cache disk space')
 def write(path,body):
  nonlocal size,count
  confined(data,path)
  if path.is_symlink():raise ValueError('linked cache file')
  temp=folder/('.cache-'+secrets.token_hex(8)+'.part')
  try:
   with temp.open('xb') as stream:stream.write(body)
   os.replace(temp,path)
   size+=len(body)-entries.get(path,0);count+=int(path not in entries);entries[path]=len(body)
  finally:temp.unlink(missing_ok=True)
 def pin(edition):
  nonlocal current,pending,deferred
  if not isinstance(edition,str) or not re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}',edition):raise ValueError('invalid cache edition')
  current=edition
  if deferred is not None:
   url,body,final,old=deferred;deferred=None;pending=(url,hashlib.sha256(body).hexdigest(),final,old);validated(url,body,final)
 def needs_revalidation(edition):
  records=[]
  for path,d in metas.items():
   if d.get('edition')==edition and d['url'] not in discovery_urls and path.stem==hashlib.sha256(d['url'].encode()).hexdigest():records.append(d)
  if not records:return True
  for d in records:
   age=clock()-d['validatedAt'];blob=folder/(d['sha256']+'.bin')
   if not 0<=age<MAX_AGE or not blob.is_file() or blob.stat().st_size!=d['bytes']:return True
  return False
 def fetch(url,limit):
  nonlocal pending
  if not isinstance(url,str) or len(url)>2000 or type(limit)is not int or not 1<=limit<=32*1024*1024:raise ValueError('invalid cached request')
  key=hashlib.sha256(url.encode()).hexdigest();meta=folder/(key+'.json');d=metas.get(meta);old=None;pending=None
  if d and d.get('url')==url:
   path=folder/(d['sha256']+'.bin');confined(data,path)
   if path.is_file() and 0<path.stat().st_size<=limit:
    with path.open('rb') as stream:body=stream.read(limit+1)
    if len(body)<=limit and hashlib.sha256(body).hexdigest()==d['sha256']:old=(body,d['final'])
  age=clock()-d['validatedAt'] if d else MAX_AGE
  if old and 0<=age<MAX_AGE and url not in refresh_urls and not refresh_all:
   stats['reused']+=1;return old
  body,final=get(url,limit)
  if not isinstance(body,(bytes,bytearray)) or not 0<len(body)<=limit:raise ValueError('source response outside bound')
  if not isinstance(final,str) or len(final)>2000:raise ValueError('invalid final cache URL')
  body=bytes(body);pending=(url,hashlib.sha256(body).hexdigest(),final,old)
  return body,final
 def validated(url,body,final):
  nonlocal pending,deferred
  if pending is None:return
  asked,digest,got,old=pending;pending=None
  if (asked,got,digest)!=(url,final,hashlib.sha256(body).hexdigest()):raise ValueError('unexpected cache validation')
  if current is None and url in discovery_urls:deferred=(url,body,final,old);return
  key=hashlib.sha256(url.encode()).hexdigest();meta=folder/(key+'.json');blob=folder/(digest+'.bin');manifest=folder/(key+'-manifest.json');name=logical_name(final,body,digest)
  d={'schema':2,'url':url,'final':final,'sha256':digest,'bytes':len(body),'validatedAt':clock(),'edition':current,'name':name,'original':body.startswith(b'%PDF-') or body.lstrip().startswith(b'<')}
  def provenance(value):
   row={'file':value['sha256']+'.bin','name':value['name'],'url':value['final'],'requestedUrl':value['url'],'sha256':value['sha256'],'bytes':value['bytes']}
   if value.get('supersededBy'):row['status']='superseded';row['supersededBy']=value['supersededBy']
   return {'schema':1,'source':source,'cycle':value.get('edition'),'files':[row] if value['original'] else []}
  a=json.dumps(d,ensure_ascii=False).encode();b=json.dumps(provenance(d),ensure_ascii=False).encode();history=[]
  previous=metas.get(meta)
  if previous and previous['sha256']!=digest and url not in discovery_urls:
   previous={**previous,'supersededBy':digest};key_old=hashlib.sha256((url+'\0'+previous['sha256']).encode()).hexdigest()
   history=[(folder/(key_old+'.json'),json.dumps(previous,ensure_ascii=False).encode()),(folder/(key_old+'-manifest.json'),json.dumps(provenance(previous),ensure_ascii=False).encode())]
  if max([len(a),len(b)]+[len(v) for _,v in history])>META_BYTES:raise ValueError('source cache metadata bound')
  # Discovery is a replaceable control page; AIP document revisions stay retained.
  if previous and url in discovery_urls:forget(meta)
  extra=len(body)+len(a)+len(b)+sum(len(v) for _,v in history)
  room(extra,3+len(history),meta)
  for target,value in history:write(target,value)
  confined(data,blob)
  if not blob.exists():write(blob,body)
  else:
   with blob.open('rb') as stream:present=stream.read(len(body)+1)
   if hashlib.sha256(present).hexdigest()!=digest:write(blob,body)
  write(meta,a);write(manifest,b)
  if history:remember(history[0][0],previous)
  remember(meta,d)
  if previous and previous['sha256'] not in references:remove(folder/(previous['sha256']+'.bin'))
  stats['downloaded']+=1
  if old and old[0]==body:stats['identical']+=1
 inventory();room(0,0,None)
 fetch.record_validated=validated;fetch.pin_edition=pin;fetch.needs_revalidation=needs_revalidation;fetch.cache_stats=stats
 return fetch
