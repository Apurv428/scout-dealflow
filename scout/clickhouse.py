import json,urllib.request
def q(sql,fmt="JSONCompact"):
    r=urllib.request.Request("https://sql-clickhouse.clickhouse.com/?user=demo&default_format="+fmt,data=sql.encode())
    try: d=json.load(urllib.request.urlopen(r,timeout=120))
    except urllib.error.HTTPError as e: raise SystemExit(e.read()[:800])
    return d["data"]
