import asyncio,json,os,sys
from pathlib import Path
import aiohttp
from bs4 import BeautifulSoup
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"v2"))
from run_live import parse_cash
from sources import wedo_quotes

PUBLIC={"poxarjeq":"https://poxarjeq.am/poxanakman-keter","rate":"https://www.rate.am/en/armenian-dram-exchange-rates/exchange-points","bestchange":"https://www.bestchange.com/","bybit":"https://api.bybit.com/v5/market/tickers?category=spot&symbol=BTCUSDT"}
async def fetch(session,name,url):
    try:
        async with session.get(url) as r:
            r.raise_for_status()
            data=await r.content.read(4000001)
            if len(data)>4000000: raise ValueError("response too large")
            body=data.decode("utf-8",errors="replace")
        if name=="poxarjeq": return name,parse_cash(body),None
        # Other endpoints are discovery only until direction, limits and timestamps are verified.
        return name,[],None
    except Exception as e: return name,[],str(e)

async def collect():
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as s:
        rows=await asyncio.gather(*(fetch(s,k,v) for k,v in PUBLIC.items()))
    public=[q for _,qs,_ in rows for q in qs]
    private=json.loads(os.getenv("CONFIRMED_QUOTES_JSON","[]") or "[]")
    private+=wedo_quotes(json.loads(os.getenv("WEDO_QUOTES_JSON","[]") or "[]"))
    return public,private,{k:err for k,_,err in rows}
