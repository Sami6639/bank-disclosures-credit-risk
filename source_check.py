"""Optional rescan of files supplied locally. No downloads."""
from pathlib import Path
import re,sys,subprocess,hashlib,tempfile
import pandas as pd
from lxml import html
import scanner_en,scanner_tr
data=Path(__file__).resolve().parent/'data'
def annual_html(blob,split=True):
 a=html.fromstring(blob,parser=html.HTMLParser(encoding='utf-8'))
 for n in a.xpath('//script|//style|//*[local-name()="ix:header"]|//head'):n.drop_tree()
 for x in a.xpath('//div|//p|//tr|//br'):x.tail='\n'+(x.tail or '')
 t='\n'.join(' '.join(y.split()) for y in a.text_content().splitlines() if y.strip())
 if split:
  t=re.sub(r'(?m)^(?:[0-9]+ Truist Financial Corporation|Truist Financial Corporation [0-9]+)$','\f',t)
 return t.encode()
def check(folder):
    total=0
    for prefix in ('tr','international'):
        records=pd.read_csv(data/(prefix+'_register.csv')).set_index('key')
        matches=pd.read_csv(data/(prefix+'_matches.csv')).set_index('key')
        for k,r in records.iterrows():
            f=folder/(k+'.pdf')
            if not f.exists():f=folder/(k+'.html')
            if not f.exists():continue
            expected=r.sha256 if prefix=='tr' else r.file_sha256
            assert hashlib.sha256(f.read_bytes()).hexdigest()==expected,k
            if f.suffix=='.html':raw=annual_html(f.read_bytes())
            elif k=='TBC23A':raw=(folder/'TBC23A.txt').read_bytes()
            else:raw=subprocess.check_output(['pdftotext','-raw','-enc','UTF-8',str(f),'-'],stderr=subprocess.DEVNULL)
            if prefix=='international':
                counts=scanner_en.scan(raw,k)[0]
                fields=['words']+list(scanner_en.lex)
            else:
                with tempfile.TemporaryDirectory() as tmp:
                    td=Path(tmp);(td/'iz').mkdir();(td/(k+'.txt')).write_bytes(raw)
                    row=r.to_dict();row.update(key=k,mask=[])
                    counts,_=scanner_tr.compute((row,td,None,td))
                    fields=scanner_tr.C
            for col in fields:assert counts[col]==matches.at[k,col],(k,col)
            total+=1
            print('Verified',k,flush=True)
    if not total:raise SystemExit('No registered documents in this folder')
    print('Documents checked:',total)
if __name__=='__main__':check(Path(sys.argv[1]))
