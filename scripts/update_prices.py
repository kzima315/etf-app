# Every weekday: downloads one year of daily closes and recent news headlines
# from Yahoo Finance for every ticker in etfs.txt.
# Writes data/<ticker>.json (prices), news/<ticker>.json (headlines) and catalog.json.
import json, datetime, os, re, time, urllib.request, urllib.parse

UA = {"User-Agent": "Mozilla/5.0"}
now = datetime.datetime.now(datetime.timezone.utc)

def fetch(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))

def prices(sym):
    d = fetch(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1y&interval=1d")["chart"]["result"][0]
    m = d["meta"]
    ts, cl = d.get("timestamp") or [], d["indicators"]["quote"][0].get("close") or []
    rows = [[datetime.datetime.fromtimestamp(a, datetime.timezone.utc).strftime("%Y-%m-%d"), round(b, 4)]
            for a, b in zip(ts, cl) if b is not None]
    return {"s": sym, "t": sym.split(".")[0], "n": m.get("longName") or m.get("shortName") or sym,
            "cur": m.get("currency") or "", "ex": m.get("fullExchangeName") or m.get("exchangeName") or "", "c": rows}

def search_news(q, n=8):
    url = "https://query2.finance.yahoo.com/v1/finance/search?" + urllib.parse.urlencode(
        {"q": q, "quotesCount": 0, "newsCount": n, "enableFuzzyQuery": "false"})
    out = []
    for it in fetch(url).get("news", []):
        link, title = it.get("link") or "", it.get("title") or ""
        if not title or not link.startswith("http"):
            continue
        out.append({"title": title, "pub": it.get("publisher") or "", "link": link,
                    "time": int(it.get("providerPublishTime") or 0)})
    return out

def topic(name):
    # "iShares Core MSCI World UCITS ETF USD (Acc)" -> "MSCI World"
    n = re.sub(r"\(.*?\)", " ", name)
    n = re.sub(r"\b(iShares|Vanguard|SPDR|Xtrackers|Amundi|Invesco|VanEck|WisdomTree|Core|UCITS|ETF|Fund|Trust|Index|USD|EUR|GBP|Acc|Dist|Accumulating|Distributing|plc|Inc|1C|Select|Sector|Shares)\b", " ", n, flags=re.I)
    n = re.sub(r"[^A-Za-z0-9&+ -]", " ", n)
    return " ".join(n.split()[:4])

def news(f):
    seen, items, scope = set(), [], "fund"
    for q in (f["s"], f["t"], topic(f["n"])):
        if not q or len(items) >= 5:
            continue
        try:
            for it in search_news(q):
                if it["title"] not in seen:
                    seen.add(it["title"]); items.append(it)
        except Exception:
            pass
        time.sleep(0.3)
    if len(items) < 3:
        scope = "market"
        items += [it for it in MARKET if it["title"] not in seen]
    items.sort(key=lambda x: -x["time"])
    return {"scope": scope, "topic": topic(f["n"]), "items": items[:8]}

try:
    MARKET = search_news("stock market", 10)
except Exception:
    MARKET = []

syms = [l.strip() for l in open("etfs.txt") if l.strip() and not l.startswith("#")]
os.makedirs("data", exist_ok=True); os.makedirs("news", exist_ok=True)
cat, failed = [], []
for s in dict.fromkeys(syms):
    try:
        f = prices(s)
        if len(f["c"]) < 20:
            raise ValueError("too few rows")
        json.dump(f, open(f"data/{s}.json", "w"), ensure_ascii=False, separators=(",", ":"))
        c = f["c"]
        cat.append({"s": s, "t": f["t"], "n": f["n"], "cur": f["cur"], "ex": f["ex"],
                    "last": c[-1][1], "d": round(c[-1][1] / c[-2][1] - 1, 5)})
    except Exception as e:
        failed.append(f"{s}: {e}"); continue
    try:
        nw = news(f); nw["updated"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        json.dump(nw, open(f"news/{s}.json", "w"), ensure_ascii=False, separators=(",", ":"))
    except Exception as e:
        failed.append(f"{s} news: {e}")
    time.sleep(0.3)
json.dump({"updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "etfs": cat}, open("catalog.json", "w"),
          ensure_ascii=False, separators=(",", ":"))
print(f"ok {len(cat)}, failed {len(failed)}")
for x in failed: print("  ", x)
if len(cat) < 2: raise SystemExit("nothing loaded")
