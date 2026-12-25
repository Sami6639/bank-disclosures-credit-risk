"""Turkish-language dictionary and passage filters. Input is Poppler -raw UTF-8."""
import sys,re,json,hashlib,statistics,zipfile,subprocess,random,argparse,gzip,unicodedata
from collections import Counter,defaultdict
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
D=Path(__file__).resolve().parent/'data'
def load(name):return json.loads((D/(name+'.json')).read_text(encoding='utf8'))
lex=load('sozluk')
C=[l['code'] for l in lex]
core=[l['code'] for l in lex if l['relation']=='K']
dims={d:[l['code'] for l in lex if l['dim']==d] for d in ['EC','EN','S','YG']}
def dump(path,data):
 path.write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')
def sha(x):return hashlib.sha256(x).hexdigest()
trans=str.maketrans('IİÂâÎîÛû','ıiaaiiuu')
def norm(s):return unicodedata.normalize('NFC',s).translate(trans).lower().replace('i̇','i')
W=re.compile('[a-zçğıöşü]+|[0-9]+')
def tok(s):return W.findall(re.sub(r'\bı (?=rec\b)','i ',re.sub(r'\bı[-‐‑–]rec\b','i rec',re.sub(r'\bıso\b','iso',norm(s)))))
tree={}
def register(pattern,code,tag):
 p=norm(pattern).split()
 assert all(W.fullmatch(w.rstrip('*')) for w in p),p
 node=tree
 for w in p:
  stem=w.rstrip('*')
  node=node.setdefault(stem[0],{}).setdefault((stem,w.endswith('*')),{})
 node.setdefault('/',[]).append((code,tag))
for l in lex:
 for p in l['patterns']:register(p,l['code'],p)
extra={
 'GREEN':'yenilenebilir enerji*;güneş enerji*;rüzgar enerji*;hidroelektrik*;jeotermal enerji*;temiz enerji*;enerji verimliliğ*;düşük karbon*;yeşil bina*;biyokütle enerji*;güneş santral*;rüzgar santral*;ges;res;yeşil dönüşüm*;karbonsuzlaşma*;iklim dostu*',
 'LOAN':'kredi*;finansman*;finanse*;fon kullandır*;proje finansman*',
 'IN':'sendikasyon*;tahvil*;eurobond*;sukuk*;ihraç*;ihracından;kira sertifika*;temin etti*;temin edil*;sağladığımız kaynak*;kaynak temin*;kredi aldı*;aldığı kredi*;kredi temin*;finansman temin*;sağladığı kredi ile;sağlanan kredi ile;kredi anlaşması imzala*;imzalanan kredi*;finansman anlaşma*;sağlanan kaynak*;kaynak sağladı*;kullanmak üzere aldığı*',
 'OWN':'elektrik ihtiyac*;elektrik tüketim*;elektriğimiz*;kendi tüketim*;kendi ihtiyac*;şubelerimizin*;hizmet binaları*;i rec*',
 'GEN':'bankalar ve finansal kuruluş*;bankacılık sektörünün;bankaların yeşil*;bankacılık sektöründe;bankalar için*;finans kuruluşlarının;orta vadeli program*;ovp kapsamında*',
 'SIDE':'kredi okuryazarlık*;kredi okuryazarlığ*;kredi kayıt büro*;kredi kart*;kredi derecelendir*;karbon kredi*;kredi risk*;kredi not*;tüketici finansman şirket*',
 'PLAN':'hedefli*;hedefle*;planlı*;planla*;amaçlı*;amaçla*;taahhüt*;öngör*;sağlanacak*;sunulacak*;kullandırılacak*;finanse edilecek*;desteklenecek*',
 'BAL':'yeşil kredi risk bakiye*;yeşil kredi portföy*',
 'NEG':'kullandırılmad*;kullandırılmam*;kullandırılmay*;kullandırılmıyor*;kullandırmad*;sağlanmad*;sağlamad*;finanse edilmed*;finanse edilmem*;finanse edilmey*;bulunmamakta*;yapılmad*;hariç*;dışında*;yasak*;finanse etmedi*;finanse etmeyece*;kapsam dışı*',
 'ACT':'kullandırdı*;kullandırıldı*;kullandırmış*;kullandırılan;kullandırılmaktadır;finanse etti*;finanse edilmiştir;finanse edilen;finansman sağladı*;finansman sağlanmıştır;finansman sağlamıştır;finansman sağlanan;kredi verdi*;kredi sağladı*;kredi tahsis edil*;finansmanı sağlanan',
 'MONEY':'tl;türk lirası*;avro*;euro;dolar*;abd doları*;usd;eur;milyon*;milyar*;mw;mwh;kw;kwh',
 'EM':'finanse edilen emisyon*;finansmanı sağlanan emisyon*;finanse edilmiş emisyon*;portföy emisyon*;finansal emisyon*;pcaf'
}
# Bağlam sözcükleri ayrı tutulur. Bunlar tek başına kategori değildir.
extra['GREEN']+=';enerji verimlilik*;çatı ges;elektrikli araç*;temiz ulaşım*;yeşil konut*;yeşil enerji*;yenilenebilir kaynak*;enerji ve kaynak verimliliğ*;enerji tasarruf*;karbon azaltım*;yeşil yatırım*'
extra['LOAN']='kredi*;finansman*;finanse*;fon kullandır*;proje finansman*'
extra['EM']='finanse edilen emisyon*;finansmanı sağlanan emisyon*;finanse edilmiş emisyon*;portföy emisyon*'
extra['OWN']=extra['OWN'].replace('i rec*','i rec')+';yek g'
extra['CLIENT']='müşterilerimize*;müşterilerinin yatırım*;müşterilerine*;müşterilerimizin proje*;kullandır*;finanse etti*;finanse edil*;finanse ediyor*;finanse ediyo*;finansman sağlı*;finansman sağladı*;finansman desteğ*;finansmanı sağlanan;finansman sağla*;desteklediğimiz proje*;kredi portföy*;proje finansman*;kredilerimiz*;kredimiz*;kredi ürün*;kredi ver*;kredi tahsis*;kredi bakiye*;kredi hacm*;finansman ürün*;kredi sundu*;finansman sundu*;kredi imkân*;fon sağlı*;kredi veril*;kredi verme*;kredi açıl*;finanse edece*;finanse etmed*;finanse etmeyece*;kredi sağla*;yatırımcıya*;projeye*;projelere*;projelerinin finansman*;projeleri finansman*'
extra['IN']+=';temin edilen kredi*;dış kaynaklı kredi*;kaynak temini*;sağladığı kaynak*;bankamızca temin*;bankamıza sağlanan*'
extra['SIDE']+=';kredi kartı*;kredi okuryazar*;kredi belirleme*;kredi skoru*;finansman maliyet*;finansman gider*'
extra['GEN']+=';kapsamında düzenlenen panel*;ödül tören*;panelinde*;ödülünü*'
extra['PLAN']+=';geliştirmeye devam etmek;finanse etmeyi*;kullandırmayı*;sağlamayı*;sunmayı*'
extra['NEG']+=';finansman sağlamayacak*;kredi vermeyecek*;kredi verilmem*;kredi verilmed*;finanse edilmeyecek*;finanse etmemek*'
extra['BRAND']='ekokredi*'
extra['THEME']='yeşil finansman*;yeşil dönüşüm*;yeşil finans*;sürdürülebilirlik bağlantılı kredi*'
extra['SCOPE']='operasyonel emisyon*;doğrudan emisyon*;kapsam 1;kapsam 2'

extra['PRB']='sorumlu bankacılık prensip*;sorumlu bankacılık ilke*'
extra['IN']+=';ifc sağlanan*;ifc den;kurumundan alınan;kurumundan sağlanan;uluslararası finans kurumu ndan;bankasından temin*;bankası ndan sağlanan*;ifc nin;mavi kredi anlaşma*;kaynak anlaşma*'
extra['SIDE']+=';risklerinin kredi portföy*;risklerinin kredi*;finansman ihtiyac*;kredi müşterilerinin*;finansmana erişimde*;finansmana erişiminde*'
extra['THEME']+=';mavi kredi*'

for k,terms in extra.items():
 for p in terms.split(';'):register(p,k,p)
def find(ws):
 matches=defaultdict(list)
 for i,w in enumerate(ws):
  if w[0] not in tree:continue
  nodes=[tree]
  for j in range(i,min(i+8,len(ws))):
   x=ws[j];nxt=[]
   for n in nodes:
    for (stem,star),child in n.get(x[0],{}).items():
     if x==stem or (star and len(x)<=len(stem)+12 and x.startswith(stem)):
      nxt.append(child)
      for code,term in child.get('/',[]):matches[code].append((i,j,term))
   if not nxt:break
   nodes=nxt
 return matches
def classify(s,ws):
 m=find(ws)
 hit={k:sorted({v[2] for v in a}) for k,a in m.items() if k not in extra}
 f=[k for k in extra if k in m]
 if re.search(r'\d',s) and ('MONEY' in m or '%' in s or '₺' in s):f.append('NUM')
 text=' '.join(ws)
 def has(p):return bool(re.search(r'(?:^| )(?:'+p+')',text))
 def cut(c,cond,patterns=None):
  if c in hit and not cond:
   hit[c]=[t for t in hit[c] if patterns and t not in patterns]
   if not hit[c]:del hit[c]
   f.append('FILTER_'+c)
 def gap(a,b):
  return min((max(i-d,c-j,0) for i,j,_ in m.get(a,[]) for c,d,_ in m.get(b,[])),default=999)
 # Aynı pasajda çevre, kredi ve yön göstergesi.
 dist=gap('GREEN','LOAN');direct='EN17' in hit
 if direct:f.append('DIRECT')
 if dist<=12:f.append('NEAR')
 pair=any(max(i-d,c-j,0)<=12 and max(a-d,c-b,0)<=12 for i,j,_ in m.get('GREEN',[]) for c,d,_ in m.get('LOAN',[]) for a,b,_ in m.get('CLIENT',[]))
 if pair:f.append('CHAIN')
 for w in [6,20]:
  if any(max(i-d,c-j,0)<=w and max(a-d,c-b,0)<=12 for i,j,_ in m.get('GREEN',[]) for c,d,_ in m.get('LOAN',[]) for a,b,_ in m.get('CLIENT',[])):f.append('CHAIN'+str(w))
 explicit=has(r'kullandırdı|kullandırıl|kullandırma|kullandırıyor|kullandırmış|kullandırım|müşterilerimize|müşterilerine|müşterilerimizin|kredi verdi|kredilerimiz|kredimiz|kredi portföyümüz|kredi bakiyemiz|finanse ettiğimiz|finanse ediyoruz|finansman sağladığımız')
 general=any(t in m for t in ['IN','OWN','GEN'])
 side='SIDE' in m and 'BAL' not in m
 if general and explicit:f.append('MIXED')
 block=(general and 'MIXED' not in f) or side
 if 'IN' in m and has('ifc|uluslararası finans kurumu|kaynak anlaşma|bankası ndan|bankasından') and not has('kullandır|müşterilerimize|kredi verdi|finanse ediyoruz'):block=True
 if direct and all(t=='green loan*' for t in hit['EN17']) and (has('principles|prensip|ilke') or 'CLIENT' not in m):block=True
 if direct and has(r'yeşil kredi ilkeler|yeşil kredi prensip|yeşil kredi rehber|yeşil kredi standart|yeşil kredi çerçeve') and not explicit:block=True
 if block:f.append('BLOCK')
 if direct and block:del hit['EN17']
 if not direct and pair and not block:hit['EN17']=['@GREEN_LOAN']
 if ('LOAN' in m or direct) and 'OWN' not in m:
  for k in ['EN3','EN4','EN5']:cut(k,False)
 if 'EC11' in hit:
  if has('tahvil|sendikasyon|kira sertifika|sukuk'):f.append('FUNDING')
  if has('çevresel ve sosyal risk|çevresel ve sosyal etki'):f.append('SCREENING')
  if has('sürdürülebilirlik bağlantılı'):f.append('LINKED')
 if hit:
  staff=has('çalışan|istihdam|personel|işe |iş yer|işyer|iş gücü|işgücü|insan kaynak|yönetici|ücret|terfi|iş hayat|iş yaşam|işveren|kadın yönet|kurum içi')
  outreach=has('destek|yardım|katkı|bağış|eğitim|hibe|iş birliğ|sosyal proje|ulaştır|ihtiyaç|dayanışma|gönüllü|program|finansman|kredi|yatırım|burs|proje|yapım|kurdu|yaptır|inşa')
  manage=has('sorumlu|raporla|politika|görev ve|değerlendir|faaliyet|yapısı|başkanlığında|kurulmuş|oluş|uygul|topla|gözetim|bağımsızlık|süreç|üyelerinin|ilke|onay|görüşül|bilgilendir|atan|kurulun|incele|karar|esas|yürüt|işleyiş|üye sayısı|kontrol sistem')
  cut('EC3',has('bankamız|bankanın|banka olarak|projeler|etki analiz|yarattı|yatırım|finansman|ekonomik etkilerimiz|krediler|destek|katkı sağlıyoruz|sağladığımız'))
  cut('EC4',has('bankamız|bankanın|yararlan|almamış|almadı|yardım al|destek al|bulunma|tutarı|sağlanmış|kullanmış') and not has('belirtilmelidir|gri 201 4|müşteriler|aracılık'))
  cut('EC8',outreach,{'köy okul*'})
  cut('EC9',has('kob[iı]|engelli|kadın|girişim|erişimlerini|kapsayıc|dezavantaj|çiftçi|dar gelir|mikro|küçük işletme|kırsal'),{'finansmana erişim*'})
  cut('EN7',not has('eşdeğer|hanenin|konutun') or has('tüketimimiz|bankamızın|binalarımız'),{'su tüketim*'})
  cut('EN15',has('emisyon|sera gazı|karbon|salım'),{'kapsam 1 ve kapsam 2'})
  cut('EN9',not has('kredi risk') or has('kuraklık|su stresi|iklim|havza'),{'su risk*'})
  cut('EN13',has('habitat|biyoçeşitlilik|ekolojik|doğal alan|doğa|ormancılık'),{'ekosistem hizmetleri*'})
  cut('EN16',has('kaynak|atık|malzeme|kağıt|plastik|geri dönüş|ambalaj|döngüsel|suyun|su |ekipman|elektronik|pil |tekstil|dönüştür'),{'yeniden kullanım*'})
  cut('SO1',outreach and not has('sosyal yardım plan|çalışanların sosyal yardım|personel sosyal yardım|çalışanlara sağlanan|çalışanlarına yapılan|kıdem tazminat|sosyal yardım sandığ'))
  cut('SO1',has('bağış|muhtaç|aile|öğrenci|deprem|afet|ihtiyaç sahip|yerel topluluk|vakıf|yoksul|kızılay|derneğ'),{'sosyal yardım*'})
  cut('SO3',not has('kişisel veri|siyasi|etnik|din |cinsel|sağlık durumu|hassas veri'),{'sendika üye*'})
  cut('SO4',not has('müşterilere yönelik|müşterilerine yönelik|öğrencilere|çocuklara') or staff)
  cut('SO7',not has('kariyer|terfi|işe alım|çalışanlar arasında'),{'adil rekabet*'})
  cut('SO12',has('çevresel|sosyal|etik|sürdürülebilir|insan hak'),{'tedarikçi değerlendirme sistem*','tedarikçi ilkeler*'})
  cut('SO4',staff and not has('girişimcilere|müşterilere|ilkokul|okuryazarlık programı'),{'çalışanların eğitim*'})
  cut('HR1',has('taahhüt|saygı|benimse|politikası|imzacı|destekle|uyum|esas al|bağlı|gözet'),{'insan hakları evrensel*'})
  cut('HR3',has('insan hak|çalışan|personel|paydaş|etik|yolsuz|topluluk|ayrımcılık|taciz|ihbar') and not has('kişisel veri ihlal|veri ihlal bildir'),{'ihlal bildirim*','şikayet mekanizma*'})
  cut('HR4',staff,{'kadın erkek eşitliğ*'})
  cut('HR5',staff or has('emekli sandığ|sendika'),{'sosyal güvence*','emeklilik hakk*'})
  cut('LA1',not has('işten çıkarma yasağ') or staff,{'işten çıkarma*'})
  cut('LA4',has('kaza|meslek hastalı|iş sağlığ|yaralanma|iş güvenliği|iş göremezlik|işgünü kayb'),{'kayıp gün sayısı*'})
  cut('LA5',not has('e posta ile bilgi edinmeleri'),{'özel güvenlik görevli*','güvenlik personel*'})
  cut('LA5',has('insan hak') and has('eğitim|eğitil|farkındalık eğit|eğitimi') and has('güvenlik personel|güvenlik görevli|güvenlik eleman|güvenlik güç'))
  cut('LA6',has('ölç|değerlendir|memnuniyet|anket|başarı|test|geri bildirim|geribildirim|etkililik|kazanım'))
  cut('LA7',staff or has('kariyer|yetenek yönetim|kurum içi'),{'mentorluk program*','mentörlük program*'})
  cut('LA8',staff or has('işte eşit|kadın istihdam|insan kaynağ|iş ortam|yetenek yönetim'))
  cut('LA9',not has('kadının güçlenmesi prensip') or has('girişimci|kooperatif|kredi|finansman|burs'),{'kadının güçlenme*'})
  cut('LA9',outreach or has('ekonomik güçlen|kooperatif|girişimcilik|kalkınma|fon sağla|mentör|mentorluk|yararlan|program|kullandır'))
  cut('YG1',manage,{'bağımsız yönetim kurulu üye*','kurumsal yönetim komite*','yönetim kurulu komite*'})
  cut('YG2',manage,{'risk yönetimi başkanlığ*'})
  cut('YG3',has('sürdürülebilirlik|çevresel|tsrs|emisyon|finansal olmayan|entegre rapor|karbon|sera gazı|sosyal performans|gri |seçilmiş gösterge|performans gösterge|iklim|su tüketim'),{'makul güvence*','bağımsız güvence*','sınırlı güvence*'})
  cut('YG5',staff or has('yönetim kurul|ücretlendirme|üst yönetim|performans|prim|mali haklar'),{'ücret politikası*'})
  cut('YG8',manage,{'teftiş kurul*','denetim komite*','iç kontrol başkanlığ*'})
  cut('YG9',has('mevzuat|yasal|uyum program|düzenleme|suç gelir|bankacılık kanun|masak|yaptırım|yükümlülük'),{'uyum birim*'})
 return hit,f,dist
index=re.compile(r'^(?:gri (?:içerik|endeks|standartları içerik)|içindekiler$|sürdürülebilirlik ilkeleri uyum (?:çerçeve|rapor)|(?:konsolide (?:olmayan )?)?finansal (?:tablolar[aı]? ilişkin|durum tablosu|tablolara ait)|bağımsız denetçi raporu|bağımsız denetim raporu|(?:konsolide (?:olmayan )?)?bilanço\b|(?:konsolide (?:olmayan )?)?nakit akış tablosu)')
splitter=re.compile(r'(?<!\b[A-ZÇİĞÖŞÜ])(?<!\bNo)(?<!\bDr)(?<=[.!?…])\s+|\s*[•●▪◆►◼]\s*|\s*\|\s*|\n\s*\n+')
def head(s):return re.sub(r'\d+',' ',norm(s)).strip()
def slices(lines):return lines[:18]+lines[-8:]
finance=re.compile(r'finansal tablolara (?:ilişkin|ait) (?:açiklama|dipnot)|(?:tutarlar|tüm tutarlar|tutarlar aksi) (?:aksi )?(?:belirtilmedikçe|ifade edilmedikçe)|(?:aksi belirtilmedikçe|aksi ifade edilmedikçe).{0,38}bin (?:tl|türk lirasi)|(?:konsolide|konsolide olmayan) (?:finansal durum tablosu|nakit akiş|kar veya zarar tablosu|kâr veya zarar tablosu)|konsolide (?:olmayan )?finansal tablolara ilişkin|konsolide (?:olmayan )?finansal rapor.{0,95}aralik')
def drop_page(lines,reps,count):
 joined=norm(' '.join(lines)[:1250]).replace('ı','i')
 if finance.search(joined):return True
 for l in lines[:9]:
  t=head(l)
  if reps[t]>=max(5,count*.30) and ('denet' in t or 'içindekiler' in t):continue
  if index.search(t):return True
 return sum(bool(re.match(r'^GRI \d',l)) for l in lines)>=4
def compute(arg):
 r,raw,zips,out=arg;k=r['key']
 if raw:
  b=(raw/(k+'.txt')).read_bytes()
 else:
  with zipfile.ZipFile(zips/r['archive']) as z:b=z.read(r['file'])
  assert sha(b)==r['sha256'],k
  b=subprocess.run(['pdftotext','-raw','-enc','UTF-8','-','-'],input=b,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout
 assert sha(b)==r['raw_sha256'],k
 pages=b.decode().split('\f')
 if not pages[-1].strip():pages.pop()
 assert len(pages)==r['pages'],(k,len(pages))
 pages=[[l.strip() for l in p.replace('\xad','').splitlines() if l.strip()] for p in pages]
 reps=Counter(x for p in pages for x in {head(l) for l in slices(p) if len(l)<=100})
 seen=set();codes=Counter();rules=Counter();counts=Counter();skip=Counter();pgs=set();audit=[];mask_signatures=set()
 with gzip.open(out/'iz'/(k+'.jsonl.gz'),'wt',encoding='utf8') as trace, gzip.open(out/'iz'/(k+'.terms.gz'),'wt',encoding='utf8') as details:
  for pg in sorted(range(1,len(pages)+1),key=lambda x:x not in r["mask"]):
   lines=pages[pg-1]
   masked=pg in r['mask']
   if not lines:skip['blank']+=1;continue
   if drop_page(lines,reps,len(pages)):
    skip['head']+=1;audit.append(pg);continue
   clean=[]
   for j,l in enumerate(lines):
    if (j<18 or j>=len(lines)-8) and len(l)<=100 and reps[head(l)]>=max(4,len(pages)*.04):
     clean.append('');continue
    if len(re.findall(r'\d+',l))>=5 and sum(not a.isdigit() for a in tok(l))<7:clean.append('');continue
    clean.append(l)
   body=re.sub(r'(?<=[a-zçğıöşü])-\n(?=[a-zçğıöşü])','','\n'.join(clean))
   for j,s in enumerate(splitter.split(body)):
    s=' '.join(s.split());ws=tok(s);n=sum(not x.isdigit() for x in ws)
    if n<6 or n>85 or len(re.findall(r'\d+',s))>n*.6:skip['len']+=1;continue
    sig=sha(' '.join(x for x in ws if not x.isdigit()).encode())
    if masked:mask_signatures.add(sig)
    else:
     if sig in mask_signatures:skip['leak']+=1;continue
     if sig in seen:skip['rep']+=1;continue
     seen.add(sig)
    h,f,dist=classify(s,ws);topic='EN17' in h
    if masked:
     counts['masked_X']+=int(topic);counts['masked_words']+=n;continue
    pgs.add(pg);counts['words']+=n;counts['sent']+=1
    others={c for c in h if c.startswith('EN') and c!='EN17'}
    counts['en_any_all']+=int(topic or bool(others))
    if not re.search(r'\d',s):
     # G has general loan words but no EN1-17 match.
     if not topic and not others and any(w.startswith(('kredi','finansman','finanse')) for w in ws):
      counts['G0']+=1
     counts['W0']+=n
     counts['S0']+=1
     counts['other_only']+=int(bool(others) and not topic)
     counts['en_any0']+=int(bool(others) or topic)
     counts['other_overlap']+=int(bool(others) and topic)
     counts['other_all']+=int(bool(others))
     counts['other_no15']+=int(bool(others-{'EN15'}) and not topic)
     counts['other_no345']+=int(bool(others-{'EN3','EN4','EN5'}) and not topic)
     counts['other_no2_15']+=int(bool(others-{'EN2','EN15'}) and not topic)
     counts['x6t']+=int(('DIRECT' in f or 'CHAIN6' in f) and 'BLOCK' not in f)
     counts['x20t']+=int(('DIRECT' in f or 'CHAIN20' in f) and 'BLOCK' not in f)
     if topic:
      counts['prod']+=int('DIRECT' in f)
      counts['chain']+=int('DIRECT' not in f)
      counts['x_only']+=int(not others)
     if topic or others:
      trace.write(json.dumps(dict(sig=sig,primary=topic,other=sorted(others)))+'\n')

    if h:counts['any']+=1
    for flag in ('MIXED','EM','BRAND','FUNDING','LINKED','SCREENING'):
     if flag in f:counts['flag_'+flag]+=1
    if 'MIXED' in f and topic:counts['mixed_X']+=1
    if topic and 'MIXED' not in f and not re.search(r'\d',s):counts['strict_text']+=1
    if any(c in core for c in h):counts['core']+=1
    for d,c in dims.items():
     if any(x in h for x in c):counts[d]+=1
    if h:details.write(json.dumps([sig,h,sha(s.encode()),n,pg,bool(re.search(r"\d",s))],ensure_ascii=False)+'\n')
    for code,terms in h.items():
     codes[code]+=1
     for term in terms:rules[(code,term)]+=1
    if topic:
     counts['X']+=1
     if 'NUM' not in f:counts['X_nonum']+=1
     if not re.search(r'\d',s):counts['X_text']+=1
     if 'PLAN' in f or 'NEG' in f:counts['X_uncertain']+=1
     elif 'ACT' in f:counts['X_action']+=1
    for w in (6,20):
     if ('DIRECT' in f or ('CHAIN'+str(w) in f)) and 'BLOCK' not in f:counts['X'+str(w)]+=1
    if ('DIRECT' in f or dist<=12) and not topic:counts['veto']+=1
 dump(out/'iz'/(k+'.sayfa.json'),dict(used=sorted(pgs),head=audit,masked=r['mask'],other=sorted(set(range(1,len(pages)+1))-pgs-set(audit)-set(r['mask']))))
 row={a:r[a] for a in ['key','bank','year','label','set','pages']}
 row.update(text_pages=len(pgs),mask_pages=len(r['mask']),raw_match=sha(b)==r['raw_sha256'],**{'omit_'+x:skip[x] for x in ['blank','head','len','rep','leak']})
 for x in 'words sent any core mixed_X strict_text flag_MIXED flag_EM flag_BRAND flag_FUNDING flag_LINKED flag_SCREENING EC EN S YG X X_text X_nonum X_uncertain X_action X6 X20 veto masked_X masked_words'.split():row[x]=counts[x]
 for d,ls in [*dims.items(),('any',C),('core',core)]:
  row['B_'+d]=100*sum(codes[c]>0 for c in ls)/len(ls)
  row['B2_'+d]=100*sum(codes[c]>=2 for c in ls)/len(ls)
  row['I_'+d]=10000*counts[d]/counts['words'] if counts['words'] else None
  row['H_'+d]=row['B_'+d]*row['I_'+d]/100 if counts['words'] else None
 for x in 'X X_text X_nonum X6 X20 X_action'.split():row['I_'+x]=counts[x]*10000/counts['words'] if counts['words'] else None
 for c in C:row[c]=codes[c]
 for col in 'G0 W0 S0 en_any0 other_only other_all other_overlap x_only x6t x20t prod chain en_any_all other_no15 other_no345 other_no2_15'.split():row[col]=counts[col]
 return row,rules
