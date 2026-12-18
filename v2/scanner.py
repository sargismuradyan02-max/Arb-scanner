"""Strict cash/crypto cycle scanner. Python 3.11+, standard library only."""
import argparse, json, math
from datetime import datetime, timezone
from decimal import Decimal as D
from urllib.request import urlopen

def dec(x):
    v=D(str(x))
    if not v.is_finite(): raise ValueError("nonfinite")
    return v

def scan(quotes, start, capital, now=None, max_age=15, max_steps=4, max_minutes=90):
    now=now or datetime.now(timezone.utc)
    capital=dec(capital)
    if capital<=0: raise ValueError("capital must be positive")
    edges=[]; rejected=[]
    for q in quotes:
        try:
            q=dict(q)
            for k in ('rate','fee_pct','fee_fixed','min_in','max_in','minutes'):
                q[k]=dec(q[k])
            if not (q['rate']>0 and 0<=q['fee_pct']<100 and q['fee_fixed']>=0 and 0<=q['min_in']<=q['max_in'] and q['minutes']>=0): raise ValueError('invalid terms')
            if q['src']==q['dst']: raise ValueError('identical nodes')
            if not all(q.get(k) for k in ('provider','source','src','dst','id')): raise ValueError('missing provenance')
            ts=datetime.fromisoformat(q['timestamp'].replace('Z','+00:00'))
            expiry=datetime.fromisoformat(q['expires_at'].replace('Z','+00:00'))
            age=(now-ts).total_seconds()/60
            q['live']=0<=age<=max_age and expiry>now and q.get('confirmed') is True and q.get('available') is True and q.get('trusted') is True and q.get('legal') is True
            if q.get('blocked') or q.get('channel') not in ('cash','crypto','transfer'): raise ValueError('excluded channel/provider')
            edges.append(q)
        except (KeyError,ValueError,TypeError,ArithmeticError) as e:
            rejected.append({'id':q.get('id'),'reason':str(e)})
    results=[]; alternatives=[]
    def walk(node, amount, path, visited, minutes, live, deadline):
        if len(path)>=max_steps: return
        for q in edges:
            if q['src']!=node or not q['min_in']<=amount<=q['max_in']: continue
            if any(p['id']==q['id'] for p in path): continue
            if q.get('single_use') and any(p['provider']==q['provider'] for p in path): continue
            if any(p.get('single_use') and p['provider']==q['provider'] for p in path): continue
            t=minutes+q['minutes']
            if t>max_minutes: continue
            out=amount*q['rate']*(1-q['fee_pct']/100)-q['fee_fixed']
            if out<=0: continue
            expiry=datetime.fromisoformat(q['expires_at'].replace('Z','+00:00'))
            until=min(deadline,expiry)
            ok=live and q['live'] and (until-now).total_seconds()>=float(t)*60
            step={**q,'input':amount,'output':out}
            steps=path+[step]
            if q['dst']==start:
                pct=(out/capital-1)*100
                row={'profit_pct':pct,'profit':out-capital,'final':out,'minutes':t,'steps':steps,'confirmed_terms':ok}
                if len(steps)>=2:
                    if ok and 1<=pct<=3: results.append(row)
                    else:
                        # Required final-leg rate, all other terms unchanged.
                        row['target_last_rates']={str(p):(capital*(1+D(p)/100)+q['fee_fixed'])/(amount*(1-q['fee_pct']/100)) for p in (1,2,3)}
                        alternatives.append(row)
            elif q['dst'] not in visited:
                walk(q['dst'],out,steps,visited|{q['dst']},t,ok,until)
    walk(start,capital,[],{start},D(0),True,datetime.max.replace(tzinfo=timezone.utc))
    return {'confirmed':sorted(results,key=lambda r:r['profit_pct'],reverse=True),'alternatives':sorted(alternatives,key=lambda r:r['profit_pct'],reverse=True),'rejected':rejected}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('quotes',help='JSON file or HTTPS quote feed')
    p.add_argument('--start',default='AMD:cash:Yerevan')
    p.add_argument('--capital',default='200000')
    a=p.parse_args()
    if a.quotes.startswith('https://'):
        with urlopen(a.quotes,timeout=15) as f: quotes=json.load(f)
    else:
        with open(a.quotes,encoding='utf-8') as f: quotes=json.load(f)
    print(json.dumps(scan(quotes,a.start,a.capital),default=str,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
