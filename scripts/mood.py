# Market mood (fear & greed) 0-100, from five signals. Runs after update_prices.py.
# 1 Momentum: S&P 500 vs its 125-day average      2 Volatility: VIX vs its 50-day average
# 3 Breadth: share of our stocks above their 50-day average
# 4 Safe havens: S&P 500 20-day return vs bonds (TLT) and gold (GLD)
# 5 RSI(14) of the S&P 500
import json, glob, datetime, urllib.request

UA = {"User-Agent": "Mozilla/5.0"}
def chart(sym, rng="2y"):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range={rng}&interval=1d"
    d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30))["chart"]["result"][0]
    out = {}
    for t, c in zip(d["timestamp"], d["indicators"]["quote"][0]["close"]):
        if c is not None:
            out[datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%d")] = c
    return out

clamp = lambda x: max(0.0, min(100.0, x))
spx, vix = chart("^GSPC"), chart("^VIX")
tlt, gld = chart("TLT", "1y"), chart("GLD", "1y")
days = sorted(spx)
stocks = []
for f in glob.glob("data/*.json"):
    d = json.load(open(f))
    if d.get("type") == "stock":
        stocks.append({r[0]: r[1] for r in d["c"]})

def series_upto(s, day, n):
    ks = [k for k in sorted(s) if k <= day]
    return [s[k] for k in ks[-n:]]

def signals(day):
    p = series_upto(spx, day, 126)
    ma125 = sum(p[:-1][-125:]) / 125
    mom = p[-1] / ma125 - 1
    v = series_upto(vix, day, 51)
    vr = v[-1] / (sum(v[:-1]) / 50)
    above, tot = 0, 0
    for s in stocks:
        x = series_upto(s, day, 51)
        if len(x) == 51:
            tot += 1; above += x[-1] > sum(x[:-1]) / 50
    br = above / tot if tot else 0.5
    r = lambda s: (lambda x: x[-1] / x[0] - 1)(series_upto(s, day, 21))
    sh = r(spx) - (r(tlt) + r(gld)) / 2
    q = series_upto(spx, day, 15)
    ch = [b - a for a, b in zip(q, q[1:])]
    up = sum(c for c in ch if c > 0) / 14; dn = -sum(c for c in ch if c < 0) / 14
    rsi = 100 if dn == 0 else 100 - 100 / (1 + up / dn)
    return [
        {"k": "momentum", "name": "Market momentum", "score": clamp(50 + mom / 0.08 * 50), "value": f"{mom*100:+.1f}%",
         "text": "S&P 500 compared with its average of the last 6 months. Well above it means people are buying with confidence."},
        {"k": "volatility", "name": "Volatility (VIX)", "score": clamp(50 - (vr - 1) / 0.3 * 50), "value": f"{v[-1]:.1f}",
         "text": "The market's 'fear gauge'. When it jumps above its usual level, investors are nervous."},
        {"k": "breadth", "name": "Breadth", "score": clamp((br - 0.2) / 0.6 * 100), "value": f"{br*100:.0f}%",
         "text": "Share of popular stocks trading above their 50-day average. Many rising together means broad optimism."},
        {"k": "havens", "name": "Safe havens", "score": clamp(50 + sh / 0.06 * 50), "value": f"{sh*100:+.1f} pts",
         "text": "Stocks vs bonds and gold over the last 20 days. When bonds and gold win, money is hiding from risk."},
        {"k": "rsi", "name": "Overbought / oversold", "score": clamp((rsi - 30) / 40 * 100), "value": f"RSI {rsi:.0f}",
         "text": "How fast the S&P 500 moved in the last 2 weeks. Too fast up looks greedy, too fast down looks fearful."},
    ]

def label(x):
    return ("Extreme fear", "🥶") if x < 25 else ("Fear", "😬") if x < 45 else ("Neutral", "😐") if x <= 55 else ("Greed", "😏") if x <= 75 else ("Extreme greed", "🤑")

def score(day):
    s = signals(day); return round(sum(i["score"] for i in s) / len(s)), s

last = days[-1]
total, sig = score(last)
hist = {}
for key, back in (("prev", 1), ("week", 5), ("month", 21), ("quarter", 63)):
    d = days[-1 - back]
    try:
        hist[key] = {"date": d, "score": score(d)[0]}
    except Exception:
        pass
for i in sig:
    i["score"] = round(i["score"]); i["label"], i["emoji"] = label(i["score"])
lab, emo = label(total)
json.dump({"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "date": last,
           "score": total, "label": lab, "emoji": emo, "hist": hist, "signals": sig},
          open("mood.json", "w"), ensure_ascii=False, indent=1)
print(total, lab, hist)
