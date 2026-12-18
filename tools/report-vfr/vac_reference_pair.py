"""Pure bounded printed reference coordinate pair, never a base fallback.
READS: text from the explicitly supplied original VAC/VACH PDF.
WRITES: none; source position for data/sia/vac/<ICAO>.json assembly.
"""
import re
MAX_TEXT=200000
SPACE=r'[ \t]{0,3}'
DMS=r'([0-9]{2,3})[ \t]+([0-9]{2})[ \t]+([0-9]{2}(?:[.,][0-9]{1,4})?)[ \t]*([NSEW])'
PAIR=re.compile(r'\bL'+SPACE+'A'+SPACE+'T[ \t]*:?[ \t]*'+DMS+r'[ \t\r\n]{1,16}L'+SPACE+'O'+SPACE+'N'+SPACE+'G[ \t]*:?[ \t]*'+DMS,re.I)

def read(text):
 if not isinstance(text,str) or len(text)>MAX_TEXT:raise ValueError('VAC reference text bound')
 match=PAIR.search(text)
 if not match:return None
 values=[]
 for start,limit,hemis in ((1,90,'NS'),(5,180,'EW')):
  d,m=int(match[start]),int(match[start+1]);sec=float(match[start+2].replace(',','.'));h=match[start+3].upper()
  if h not in hemis or d>limit or m>=60 or sec>=60 or d==limit and (m or sec):return None
  values.append((d+m/60+sec/3600)*(-1 if h in 'SW' else 1))
 return [values[1],values[0]]


def evidence(text,*,sha256,page):
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000:raise ValueError('VAC reference source identity')
 position=read(text)
 if position is None:return None
 match=PAIR.search(text)
 return {'schema':1,'sha256':sha256,'page':page,'position':position,'sourceText':match[0],'textSpan':[match.start(),match.end()],'role':'published-reference-pair','requiresReview':True}
