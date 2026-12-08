# Каждый будний день (ETF из etfs.txt и акции из stocks.txt): скачивает дневные цены закрытия за год с Yahoo Finance
# для всех тикеров из etfs.txt, пишет data/<тикер>.json и общий каталог catalog.json.
import json, datetime, os, time, urllib.request

def get(sym):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1y&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    d = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
    m = d["meta"]
    ts, cl = d.get("timestamp") or [], d["indicators"]["quote"][0].get("close") or []
    rows = [[datetime.datetime.fromtimestamp(a, datetime.timezone.utc).strftime("%Y-%m-%d"), round(b, 4)]
            for a, b in zip(ts, cl) if b is not None]
    return {
        "s": sym,
        "t": sym.split(".")[0],
        "n": m.get("longName") or m.get("shortName") or sym,
        "cur": m.get("currency") or "",
        "ex": m.get("fullExchangeName") or m.get("exchangeName") or "",
        "type": "stock" if (m.get("instrumentType") or "").upper() == "EQUITY" else "etf",
        "c": rows,
    }

syms = [l.strip() for l in open("etfs.txt") if l.strip() and not l.startswith("#")]
THEME = {}
for l in open("stocks.txt"):
    if l.strip() and not l.startswith("#"):
        parts = l.split()
        syms.append(parts[0]); THEME[parts[0]] = parts[1] if len(parts) > 1 else "global"
os.makedirs("data", exist_ok=True)
cat, failed = [], []
for s in dict.fromkeys(syms):
    try:
        f = get(s)
        if s in THEME:
            f["type"], f["theme"] = "stock", THEME[s]
        if len(f["c"]) < 20:
            raise ValueError("too few rows")
        json.dump(f, open(f"data/{s}.json", "w"), ensure_ascii=False, separators=(",", ":"))
        c = f["c"]
        cat.append({"s": s, "t": f["t"], "n": f["n"], "cur": f["cur"], "ex": f["ex"],
                    "last": c[-1][1], "d": round(c[-1][1] / c[-2][1] - 1, 5), "k": f["type"]})
    except Exception as e:
        failed.append(f"{s}: {e}")
    time.sleep(0.4)
out = {"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "etfs": cat}
json.dump(out, open("catalog.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(f"ok {len(cat)}, failed {len(failed)}")
for x in failed: print("  ", x)
if len(cat) < 2: raise SystemExit("nothing loaded")
