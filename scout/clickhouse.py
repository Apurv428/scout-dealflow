"""Read-only queries against ClickHouse's public demo server (GitHub events, PyPI downloads)."""
import json
import time
import urllib.error
import urllib.request

URL = "https://sql-clickhouse.clickhouse.com/?user=demo&default_format=JSONCompact"


def query(sql, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, data=sql.encode()), timeout=120) as r:
                return json.load(r)["data"]
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            if k == tries - 1:
                raise RuntimeError(f"ClickHouse query failed: {e}") from e
            time.sleep(3 * (k + 1))
