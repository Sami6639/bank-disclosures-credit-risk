"""English pilot. Derive counts from original PDFs. No raw text in output."""
from pathlib import Path
from collections import Counter
import hashlib,csv,re,subprocess,unicodedata,argparse,math,json
root=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def s(x):return re.sub(r'[^a-z0-9]+',' ',unicodedata.normalize('NFKC',x).lower()).strip()
lex={}
for a in (root/'data/terms_en.tsv').read_text().splitlines():
 c,keys=a.split('\t')
 def expr(k):return re.escape(k.rstrip('*'))+('[a-z]*' if k.endswith('*') else '(?:s|es)?')
 lex[c]=re.compile(r'\b(?:'+'|'.join(map(expr,keys.split('|')))+r')\b')
assert len(lex)==24
def scan(raw,key):
 if key in ('ADIB23A','ADIB_0160'):
  raw=raw.decode().translate({i:i-0xf000 for i in range(0xf020,0xf07f)}).encode()
 pages=raw.decode().removesuffix(chr(12)).split('\f');n=len(pages)
 pp=[[l.strip() for l in p.replace('\xad','').splitlines() if l.strip()] for p in pages]
 head=lambda x:re.sub(r'\d+','',s(x))
 reps=Counter(x for ls in pp for x in set(head(l) for l in ls[:14]+ls[-7:] if len(l)<=105))
 seen=set();h=[]
 for i,ls in enumerate(pp,1):
  lines=[]
  for j,x in enumerate(ls):
   if ((j<14 or j>=len(ls)-7) and len(x)<=105 and reps[head(x)]>=max(4,n*.04)) or (len(re.findall(r'\d+',x))>=5 and len(re.findall('[a-zA-Z]+',x))<7):
    lines.append('')
   else:lines.append(x)
  body=re.sub(r'(?<=[a-z])-\n(?=[a-z])','','\n'.join(lines))
  for t in re.split(r'(?<=[.!?])\s+|[•●▪◆►◼|]|\n\n+',body):
   a=s(t);w=re.findall('[a-z]+',a)
   if not 6<=len(w)<=85 or len(re.findall(r'\d+',a))>.6*len(w):continue
   sig=' '.join(w)
   if sig in seen:continue
   seen.add(sig);h.append((i,len(w),[c for c,r in lex.items() if r.search(a)]))
 assert len(h)>100,key
 g=[]
 for label,rate,l in [('base',1,6),('long',1,15),('trim',.8,6)]:
  hh=[x for x in h if x[0]<=rate*n and x[1]>=l];counts=Counter(c for _,_,cs in hh for c in cs)
  g.append(dict(key=key,test=label,pages=n,sent=len(hh),words=sum(e[1] for e in hh),**{c:counts[c] for c in lex}))
 return g
