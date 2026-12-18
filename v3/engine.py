import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"v2"))
from scanner import scan
import config

def allowed(q):
    nodes=[q.get("src",""),q.get("dst","")]
    if q.get("channel")=="cash" and any(n.startswith("USDT:") for n in nodes):
        if q.get("provider") not in config.ALLOWED_CASH_CRYPTO: return False
    if q.get("channel")=="bank" or any(":bank:" in n for n in nodes):
        if q.get("bank") not in config.ALLOWED_BANKS: return False
    if config.MODE=="CASH" and any(":bank:" in n for n in nodes): return False
    if q.get("kind")=="p2p":
        if q.get("trades",0)<100 or q.get("completion",0)<=95: return False
    return True

def run(quotes,start,capital):
    normalized=[]
    for q in quotes:
        if allowed(q):
            q=dict(q)
            if q.get("channel")=="bank": q["channel"]="transfer"
            normalized.append(q)
    result=scan(normalized,start,capital,max_age=config.MAX_AGE,max_steps=config.MAX_STEPS,max_minutes=config.MAX_MINUTES)
    result["confirmed"]=[r for r in result["confirmed"] if config.MIN_SPREAD<=r["profit_pct"]<=config.MAX_SPREAD]
    return result
