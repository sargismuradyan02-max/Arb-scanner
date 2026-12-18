"""Public indicative cash rates + private confirmed quotes. No trading."""
import json, os, re
from datetime import datetime, timezone, timedelta
from decimal import Decimal as D
from html.parser import HTMLParser
from urllib.request import Request,urlopen
from scanner import scan
from sources import wedo_quotes

URL='https://poxarjeq.am/poxanakman-keter'
class Tables(HTMLParser):
    def __init__(self):
        super().__init__(); self.rows=[]; self.row=None; self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=='tr': self.row=[]
        elif tag in ('td','th') and self.row is not None: self.cell=[]
    def handle_data(self,data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ('td','th') and self.cell is not None:
            self.row.append(' '.join(' '.join(self.cell).split())); self.cell=None
        elif tag=='tr' and self.row is not None:
            self.rows.append(self.row); self.row=None

def parse_cash(html):
    p=Tables(); p.feed(html)
    plain=re.sub(r'<[^>]+>',' ',html)
    m=re.search(r'(\d{2}\.\d{2}\.\d{4})\s+(\d{2}:\d{2})',plain)
    if not m: raise ValueError('source timestamp missing')
    ts=datetime.strptime(' '.join(m.groups()),'%d.%m.%Y %H:%M').replace(tzinfo=timezone(timedelta(hours=4)))
    # Require the known currency column order and explicit bid/ask headers.
    header=False; sides=False; quotes=[]
    for row in p.rows:
        h=' '.join(row)
        if re.search(r'USD.*EUR.*(?:RUR|RUB).*GEL',h):
            header=True; sides=False; continue
        if header and h.count('Առք')>=4 and h.count('Վաճառք')>=4:
            sides=True; continue
        if not (header and sides and len(row)==9): continue
        name=row[0]
        if not name: continue
        for i,cur in enumerate(('USD','EUR','RUB','GEL')):
            try:
                bid,ask=[D(x.replace(',','.')) for x in row[1+i*2:3+i*2]]
                if not (bid.is_finite() and ask.is_finite() and 0<bid<=ask): continue
            except ArithmeticError: continue
            for src,dst,rate in ((cur,'AMD',bid),('AMD',cur,1/ask)):
                # Public listings lack verified cash limits, fees, travel times and branch city.
                # A separate indicative namespace prevents accidental mixing with confirmed legs.
                quotes.append(dict(id=f'{name}:{src}:{dst}',provider=name,source=URL,src=src+':indicative:AM',dst=dst+':indicative:AM',rate=str(rate),fee_pct=0,fee_fixed=0,min_in=0,max_in='1e12',minutes=0,timestamp=ts.isoformat(),expires_at=(ts+timedelta(minutes=15)).isoformat(),confirmed=False,available=False,trusted=False,legal=False,channel='cash'))
    if not quotes: raise ValueError('no recognized cash quote rows')
    return quotes

def main():
    errors=[]; public=[]
    try:
        with urlopen(Request(URL,headers={'User-Agent':'ArbScanner/2.0'}),timeout=25) as f:
            raw=f.read(4000001)
            if len(raw)>4000000: raise ValueError('response too large')
            public=parse_cash(raw.decode(f.headers.get_content_charset() or 'utf-8'))
    except Exception as e: errors.append(str(e))
    # Keep top two indicative quotes per direction to avoid combinatorial duplicates.
    best={}
    for q in public: best.setdefault((q['src'],q['dst']),[]).append(q)
    shortlist=[q for group in best.values() for q in sorted(group,key=lambda q:D(q['rate']),reverse=True)[:2]]
    confirmed=json.loads(os.getenv('CONFIRMED_QUOTES_JSON') or '[]')
    wedo=json.loads(os.getenv('WEDO_QUOTES_JSON') or '[]')
    confirmed+=wedo_quotes(wedo)
    # Only WeDo as cash crypto counterparty; other cash crypto providers excluded.
    confirmed=[q for q in confirmed if not (q.get('channel')=='cash' and any('USDT' in q.get(k,'').split(':') for k in ('src','dst')) and q.get('provider')!='WeDo Armenia')]
    report={'source_errors':errors,'public_quote_count':len(public),'confirmed_input_count':len(confirmed),'public_indicative':{},'confirmed_scan':{}}
    for currency,capital in [('AMD',200000),('AMD',400000),('USD',1000),('RUB',50000),('EUR',1000),('USDT',1000)]:
        key=f'{currency}:{capital}'
        if currency!='USDT':
            result=scan(shortlist,currency+':indicative:AM',capital)
            report['public_indicative'][key]=result['alternatives'][:5]
        start=currency+(':wallet:Trust' if currency=='USDT' else ':cash:Yerevan')
        result=scan(confirmed,start,capital)
        # Do not publish private quote evidence or provider details to public logs.
        report['confirmed_scan'][key]={'count':len(result['confirmed']),'rejected_count':len(result['rejected'])}
    with open('report.json','w',encoding='utf-8') as f: json.dump(report,f,default=str,ensure_ascii=False,indent=2)
    print(json.dumps({'source_errors':errors,'public_quote_count':len(public),'confirmed_scan':report['confirmed_scan']},ensure_ascii=False))
    if errors: raise SystemExit(2)
if __name__=='__main__': main()
