"""Pure source-text evidence for VAC/VACH circuits and aircraft activity.
READS: explicit original PDF page texts and interpretation parameters only.
WRITES: none. PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
Quotes and literal mentions only: no permission, default hand or graphic binding.
"""
import bisect,json,re
SCHEMA=1
MAX_PAGES=400
MAX_PAGE_CHARS=200000
MAX_CHARS=2000000
MAX_LINES=12000
MAX_MATCHES=4096
MAX_ROWS=512
MAX_CONTEXT=4096
MAX_WORK=3000000
MAX_OUTPUT=1500000
# Closed source vocabulary, independent of any airport, state, host or file name.
TERMS=re.compile(r'(?P<circuit>\b(?:tours?\s+de\s+piste|TDP|traffic\s+(?:patterns?|circuits?)|circuits?|main\s+(?:gauche|droite))\b)|(?P<glider>\b(?:planeurs?|gliders?|gliding)\b)|(?P<helicopter>\b(?:h[ée]licopt[èe]res?|helicopters?|rotorcraft|voilures?\s+tournantes?)\b)|(?P<towing>\b(?:remorqueurs?|towing)\b)|(?P<powered>\b(?:powered\s+ACFT|avions?|ULM)\b)|(?P<runway>\b(?:piste\s+(?:non\s+)?rev[êe]tue|(?:un)?paved\s+(?:RWY|runway)|preferred\s+QFU|QFU\s+pr[ée]f[ée]rentiel)\b)',re.I)
FAMILIES={'glider':'glider','helicopter':'helicopter','towing':'towing','powered':'powered-aircraft'}

def read(texts,*,sha256,kind):
 if not isinstance(texts,list) or len(texts)>MAX_PAGES or not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or kind not in ('VAC','VACH'):raise ValueError('circuit text inputs')
 out={'schema':SCHEMA,'sha256':sha256,'chartKind':kind,'verdict':'no-source-terms','rows':[],'unreadPages':[],'stats':{'pages':len(texts),'characters':0,'matches':0,'rows':0,'work':0},'requiresReview':True,'unread':['conditions-not-interpreted','full-text-coverage-unqualified']}
 def charge(n=1):
  out['stats']['work']+=n
  if out['stats']['work']>MAX_WORK:raise ValueError('circuit text work bound')
 seen=set()
 for p in texts:
  charge()
  if not isinstance(p,dict) or set(p)!= {'page','text'} or type(p['page'])is not int or not 1<=p['page']<=2000 or p['page'] in seen or not isinstance(p['text'],str) or len(p['text'])>MAX_PAGE_CHARS:raise ValueError('circuit text page')
  seen.add(p['page']);text=p['text'];out['stats']['characters']+=len(text);charge(len(text))
  if out['stats']['characters']>MAX_CHARS:raise ValueError('circuit text source bound')
  if not text.strip():out['unreadPages'].append({'page':p['page'],'reason':'empty-text'})
  starts=[0]
  for match in re.finditer('\n',text):
   charge();starts.append(match.end())
   if len(starts)>MAX_LINES:raise ValueError('circuit text line bound')
  groups={}
  for match in TERMS.finditer(text):
   charge();out['stats']['matches']+=1
   if out['stats']['matches']>MAX_MATCHES:raise ValueError('circuit text match bound')
   line=bisect.bisect_right(starts,match.start())-1;last=bisect.bisect_right(starts,match.end()-1)-1;lo=max(0,line-1);hi=min(len(starts),last+3);a=starts[lo];b=starts[hi] if hi<len(starts) else len(text)
   if b-a>MAX_CONTEXT:raise ValueError('circuit text context bound')
   key=(a,b);groups.setdefault(key,[]).append({'class':match.lastgroup,'text':match.group(),'start':match.start(),'end':match.end(),'line':line+1})
  for (a,b),mentions in sorted(groups.items()):
   charge()
   if len(mentions)>64 or len(out['rows'])>=MAX_ROWS:raise ValueError('circuit text row bound')
   out['rows'].append({'sha256':sha256,'page':p['page'],'start':a,'end':b,'text':text[a:b],'mentions':mentions,'familyMentions':sorted({FAMILIES[m['class']] for m in mentions if m['class'] in FAMILIES}),'binding':'unbound-source-context','interpretation':'unresolved','requiresReview':True})
 out['rows'].sort(key=lambda r:(r['page'],r['start'],r['end']));out['unreadPages'].sort(key=lambda r:r['page']);out['stats']['rows']=len(out['rows'])
 if out['rows']:out['verdict']='source-terms-found'
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('circuit text output bound')
 return out
