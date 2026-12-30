#!/usr/bin/env python
"""Deterministic synthetic dataset generator for the site-traffic dashboard (11052).

    python tools/gen_data.py

Writes:
  inputs/data/daily.csv         365 days x 5 channels x 3 devices (5475 rows)
  inputs/data/funnel.csv        4 quarters x 5 channels x 4 steps
  inputs/data/pages_monthly.csv 12 months x 10 pages x 5 channels (views, sums tie to pageviews)
  inputs/data/targets.json      quarterly session targets
"""
import csv
import json
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "inputs", "data")
SEED = 20261230
CHANNELS = ["自然搜索", "直接访问", "社交", "推荐", "邮件"]
DEVICES = ["桌面", "移动", "平板"]
PAGES = ["首页", "新手入门指南", "2025 效率工具清单", "深度长文：城市漫步", "播客合集",
         "年度会员介绍", "关于我们", "搜索页", "标签：阅读方法", "周刊订阅页"]
CH_BASE = {"自然搜索": 4200, "直接访问": 2600, "社交": 1700, "推荐": 1200, "邮件": 620}
DEV_SHARE = {"桌面": 0.46, "移动": 0.46, "平板": 0.08}
# funnel conversion per channel: read / signup / subscribe relative to visit
FUNNEL = {"自然搜索": (0.58, 0.062, 0.026), "直接访问": (0.74, 0.095, 0.052), "社交": (0.44, 0.040, 0.015),
          "推荐": (0.66, 0.072, 0.034), "邮件": (0.81, 0.130, 0.085)}
PAGE_W = [0.20, 0.15, 0.12, 0.10, 0.09, 0.08, 0.06, 0.08, 0.07, 0.05]
QUARTER = {"Q1": (1, 3), "Q2": (4, 6), "Q3": (7, 9), "Q4": (10, 12)}


def main():
    os.makedirs(DATA, exist_ok=True)
    rng = random.Random(SEED)
    # 1) daily rows
    rows = []
    month_pv = {}
    for m in range(1, 13):
        for ch in CHANNELS:
            month_pv[(m, ch)] = 0
    for day in range(365):
        # date 2025-01-01 + day
        import datetime
        d = datetime.date(2025, 1, 1) + datetime.timedelta(days=day)
        m = d.month
        dow = d.weekday()
        wk = 1.0 if dow < 5 else 0.78
        growth = 1.0 + 0.010 * (m - 1)
        for ch in CHANNELS:
            base = CH_BASE[ch] * growth * wk
            for dev in DEVICES:
                s = base * DEV_SHARE[dev] * (0.85 + rng.random() * 0.3)
                sessions = max(1, int(round(s)))
                pv = int(round(sessions * (1.55 + rng.random() * 0.35 + (0.15 if ch == "自然搜索" else 0))))
                bounce_r = {"自然搜索": 0.52, "直接访问": 0.38, "社交": 0.66, "推荐": 0.45, "邮件": 0.32}[ch]
                bounces = int(round(sessions * (bounce_r + (rng.random() - 0.5) * 0.06)))
                bounces = max(0, min(sessions, bounces))
                engaged = sessions - bounces
                dur = int(round(sessions * (26 if ch == "邮件" else 52 if ch == "直接访问" else 38) * (0.8 + rng.random() * 0.4)))
                rows.append({"date": d.isoformat(), "channel": ch, "device": dev, "sessions": sessions,
                             "pageviews": pv, "bounces": bounces, "engaged_sessions": engaged, "duration_s": dur})
                month_pv[(m, ch)] += pv
    with open(os.path.join(DATA, "daily.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date", "channel", "device", "sessions", "pageviews", "bounces", "engaged_sessions", "duration_s"])
        w.writeheader(); w.writerows(rows)

    # 2) funnel per quarter/channel (visit derived from sessions)
    sess = {}
    for r in rows:
        m = int(r["date"][5:7])
        q = "Q%d" % ((m - 1) // 3 + 1)
        sess[(q, r["channel"])] = sess.get((q, r["channel"]), 0) + r["sessions"]
    frows = []
    for q in ("Q1", "Q2", "Q3", "Q4"):
        for ch in CHANNELS:
            visit = sess[(q, ch)]
            rr, rs, rb = FUNNEL[ch]
            read = int(round(visit * rr)); signup = int(round(visit * rs)); sub = int(round(visit * rb))
            for step, val in (("visit", visit), ("read", read), ("signup", signup), ("subscribe", sub)):
                frows.append({"quarter": q, "channel": ch, "step": step, "users": val})
    with open(os.path.join(DATA, "funnel.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["quarter", "channel", "step", "users"]); w.writeheader(); w.writerows(frows)

    # 3) pages_monthly: distribute pageviews of each (month, channel) across pages
    prows = []
    for m in range(1, 13):
        for ch in CHANNELS:
            tot = month_pv[(m, ch)]
            alloc = [int(tot * w) for w in PAGE_W]
            alloc[0] += tot - sum(alloc)
            for i, pg in enumerate(PAGES):
                prows.append({"month": "2025-%02d" % m, "page": pg, "channel": ch, "views": alloc[i]})
    with open(os.path.join(DATA, "pages_monthly.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["month", "page", "channel", "views"]); w.writeheader(); w.writerows(prows)

    # 4) targets: quarterly session targets (rounded to hundreds)
    targets = {}
    for q in ("Q1", "Q2", "Q3", "Q4"):
        tot = sum(v for (qq, c), v in sess.items() if qq == q)
        targets[q] = int(round(tot * 1.05 / 100.0) * 100)
    targets["ALL"] = sum(targets[q] for q in ("Q1", "Q2", "Q3", "Q4"))
    with open(os.path.join(DATA, "targets.json"), "w", encoding="utf-8") as f:
        json.dump({"metric": "sessions", "targets": targets}, f, ensure_ascii=False, indent=1)

    tot_s = sum(r["sessions"] for r in rows)
    print("daily rows", len(rows), "sessions", tot_s, "funnel rows", len(frows), "pages rows", len(prows))
    print("targets", targets)


if __name__ == "__main__":
    main()
