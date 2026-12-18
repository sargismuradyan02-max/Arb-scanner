"""Collect public source snapshots; never promote indicative prices to executable quotes."""
import json, argparse, re
from urllib.request import Request, urlopen
from datetime import datetime, timezone
from pathlib import Path
from html.parser import HTMLParser

SOURCES={
 'rate_am':'https://www.rate.am/en/armenian-dram-exchange-rates/exchange-points',
 'rate_am_search':'https://www.rate.am/en/search',
 'poxarjeq':'https://poxarjeq.am/',
 'afm':'https://afm.am/en/currency',
 'central_reference':'https://cb.am/latest.json.php',
 'wedo':'https://wedoarmenia.com/'
}
class Visible(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts=[]; self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'): self.skip+=1
    def handle_endtag(self,tag):
        if tag in ('script','style'): self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip and data.strip(): self.parts.append(data.strip())

def collect():
    result={}
    for name,url in SOURCES.items():
        try:
            with urlopen(Request(url,headers={'User-Agent':'ArbScanner/2.0 public rate research'}),timeout=20) as f:
                raw=f.read(4000001)
                if len(raw)>4000000: raise ValueError('response too large')
                body=raw.decode(f.headers.get_content_charset() or 'utf-8',errors='replace')
            if name=='central_reference': data=json.loads(body)
            else:
                parser=Visible(); parser.feed(body); data=parser.parts
            result[name]={'source':url,'fetched_at':datetime.now(timezone.utc).isoformat(),'data':data,'executable':False}
        except Exception as e:
            result[name]={'source':url,'error':str(e),'executable':False}
    return result

def wedo_quotes(records):
    output=[]
    for record in records:
        q=dict(record)
        q.update(provider='WeDo Armenia',single_use=True,channel='cash')
        if not q.get('source'): raise ValueError('WeDo requires actual quote evidence')
        output.append(q)
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',default='public_snapshots.json')
    p.add_argument('--wedo-confirmations',help='JSON array of current operator-confirmed WeDo quotes')
    p.add_argument('--quotes-output',default='wedo_quotes.json')
    a=p.parse_args()
    Path(a.output).write_text(json.dumps(collect(),ensure_ascii=False,indent=2),encoding='utf-8')
    if a.wedo_confirmations:
        records=json.loads(Path(a.wedo_confirmations).read_text(encoding='utf-8'))
        Path(a.quotes_output).write_text(json.dumps(wedo_quotes(records),ensure_ascii=False,indent=2),encoding='utf-8')
