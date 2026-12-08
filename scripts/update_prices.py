# Скачивает дневные цены закрытия за ~месяц с Yahoo Finance и пишет data.json.
import json, datetime, urllib.request
SYMS = {"SWRD": "SWRD.AS", "SPFT": "SPFT.DE"}
out = {"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "funds": {}}
for t, sym in SYMS.items():
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1mo&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    d = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
    ts, cl = d["timestamp"], d["indicators"]["quote"][0]["close"]
    rows = [[datetime.datetime.utcfromtimestamp(a).strftime("%Y-%m-%d"), round(b, 3)] for a, b in zip(ts, cl) if b is not None]
    if len(rows) < 5:
        raise SystemExit(f"too few rows for {sym}")
    out["funds"][t] = rows
json.dump(out, open("data.json", "w"), ensure_ascii=False)
print(out["updated"], {k: v[-1] for k, v in out["funds"].items()})
