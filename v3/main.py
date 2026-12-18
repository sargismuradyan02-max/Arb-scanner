import asyncio,json,sqlite3
from datetime import datetime,timezone
import aiohttp
import config
from adapters import collect
from engine import run

async def main():
    public,private,status=await collect()
    report={"timestamp":datetime.now(timezone.utc).isoformat(),"sources":status,"public_count":len(public),"confirmed":{},"indicative":{}}
    for node,capital in config.DEPOSITS.items():
        r=run(private,node,capital)
        report["confirmed"][node]=r["confirmed"]
    for cur,capital in [("AMD",400000),("USD",5000),("RUB",500000)]:
        best={}
        for q in public: best.setdefault((q["src"],q["dst"]),[]).append(q)
        from decimal import Decimal
        shortlist=[q for group in best.values() for q in sorted(group,key=lambda x:Decimal(x["rate"]),reverse=True)[:3]]
        report["indicative"][cur]=run(shortlist,cur+":indicative:AM",capital)["alternatives"][:5]
    summary={"timestamp":report["timestamp"],"sources":status,"public_count":len(public),"confirmed_counts":{k:len(v) for k,v in report["confirmed"].items()}}
    print(json.dumps(summary,ensure_ascii=False))
    with sqlite3.connect("history.sqlite") as db:
        db.execute("create table if not exists scans(ts text, summary text)")
        db.execute("insert into scans values (?,?)",(report["timestamp"],json.dumps(summary)))
    if config.TELEGRAM_TOKEN and config.TELEGRAM_CHAT:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as s:
            for node,routes in report["confirmed"].items():
                for r in routes[:3]:
                    lines=[f"{node}: +{r['profit_pct']:.2f}% / +{r['profit']:.2f}",f"Final: {r['final']:.2f}"]
                    for i,q in enumerate(r["steps"],1):
                        lines.append(f"{i}. {q['provider']} {q['input']:.2f} {q['src']} -> {q['output']:.2f} {q['dst']} | rate {q['rate']} | fee {q['fee_pct']}% + {q['fee_fixed']} | {q['source']}")
                    lines.append("Oldest quote: "+min(q["timestamp"] for q in r["steps"]))
                    async with s.post("https://api.telegram.org/bot"+config.TELEGRAM_TOKEN+"/sendMessage",json={"chat_id":config.TELEGRAM_CHAT,"text":"\n".join(lines)[:4000]}) as response:
                        if response.status!=200: print("Telegram delivery failed",response.status)
    with open("v3-summary.json","w") as f: json.dump(summary,f,ensure_ascii=False)
if __name__=="__main__": asyncio.run(main())
