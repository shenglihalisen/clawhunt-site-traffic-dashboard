#!/usr/bin/env python
"""Pack inputs/data/* into solution/data.js (window.TRAFFIC_DATA).

    python tools/build_data_js.py
"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "inputs", "data")
OUT = os.path.join(ROOT, "solution", "data.js")


def read_csv(name, ints):
    with open(os.path.join(DATA, name), encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ints:
            if k in r:
                r[k] = int(r[k])
    return rows


def main():
    payload = {
        "months": ["2025-%02d" % m for m in range(1, 13)],
        "channels": ["自然搜索", "直接访问", "社交", "推荐", "邮件"],
        "devices": ["桌面", "移动", "平板"],
        "daily": read_csv("daily.csv", ["sessions", "pageviews", "bounces", "duration_s"]),
        "funnel": read_csv("funnel.csv", ["users"]),
        "pages": read_csv("pages_monthly.csv", ["views"]),
        "targets": json.load(open(os.path.join(DATA, "targets.json"), encoding="utf-8"))["targets"],
    }
    for r in payload["daily"]:
        r.pop("engaged_sessions", None)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("window.TRAFFIC_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("wrote", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
