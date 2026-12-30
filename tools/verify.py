#!/usr/bin/env python
"""Reproducible acceptance harness for site-traffic-dashboard (11052).

Pure Python stdlib loads inputs/data/*.csv + targets.json and independently
recomputes every KPI, trend point, channel/device bar, funnel step and Top-8
page list; Pillow + websocket-client + Chromium (CDP) drive the real page.

    python tools/verify.py
"""
import base64
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOL = os.path.join(ROOT, "solution")
DATA = os.path.join(ROOT, "inputs", "data")
DESIGN = os.path.join(ROOT, "inputs", "design")
EVID = os.path.join(ROOT, "evidence")
PORT = 8174
MONTHS = ["2025-%02d" % m for m in range(1, 13)]
QMONTHS = {"Q1": MONTHS[0:3], "Q2": MONTHS[3:6], "Q3": MONTHS[6:9], "Q4": MONTHS[9:12]}
CHANNELS = ["自然搜索", "直接访问", "社交", "推荐", "邮件"]
DEVICES = ["桌面", "移动", "平板"]
STEPS = ["visit", "read", "signup", "subscribe"]

results = []


def check(name, ok, detail=""):
    results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name + ((" :: " + str(detail)[:200]) if detail and not ok else ""))
    return bool(ok)


def serve(directory, port):
    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=directory, **kw)

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    srv.handle_error = lambda *a: None
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv


class Browser:
    def __init__(self, profile):
        self.edge = os.environ.get("VERIFY_BROWSER") or self._find_browser()
        self.port = 9410 + (os.getpid() % 150)
        self.profile = profile
        self.proc = subprocess.Popen(
            [self.edge, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
             "--remote-allow-origins=*", f"--remote-debugging-port={self.port}",
             f"--user-data-dir={profile}", "--window-size=1440,900", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        info = None
        for _ in range(150):
            try:
                info = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/version", timeout=1).read())
                break
            except Exception:
                time.sleep(0.2)
        if not info:
            raise RuntimeError("headless browser did not start: " + self.edge)
        import websocket
        self.ws = websocket.create_connection(info["webSocketDebuggerUrl"], timeout=60)
        self.n = 0
        t = self._send("Target.createTarget", {"url": "about:blank"})
        self.session = self._send("Target.attachToTarget", {"targetId": t["targetId"], "flatten": True})["sessionId"]
        self._send("Page.enable", session=self.session)
        self._send("Runtime.enable", session=self.session)
        self._send("Page.addScriptToEvaluateOnNewDocument",
                   {"source": "window.__consoleErrors=0;window.addEventListener('error',function(){window.__consoleErrors++;});"},
                   session=self.session)

    @staticmethod
    def _find_browser():
        cands = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                 r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                 r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                 r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]
        for c in cands:
            if os.path.exists(c):
                return c
        for n in ("msedge", "chrome", "chromium", "chromium-browser", "google-chrome"):
            p = shutil.which(n)
            if p:
                return p
        raise RuntimeError("no Chromium-based browser found; set VERIFY_BROWSER")

    def _send(self, method, params=None, session=None):
        self.n += 1
        msg = {"id": self.n, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self.ws.send(json.dumps(msg))
        deadline = time.time() + 60
        while time.time() < deadline:
            resp = json.loads(self.ws.recv())
            if resp.get("id") == self.n:
                if "error" in resp:
                    raise RuntimeError(f"{method}: {resp['error']}")
                return resp.get("result", {})
        raise RuntimeError("CDP timeout: " + method)

    def viewport(self, w, h):
        self._send("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False}, session=self.session)
        time.sleep(0.12)

    def go(self, url, settle=0.35):
        self._send("Page.navigate", {"url": url}, session=self.session)
        time.sleep(settle)
        self.wait_for("document.readyState === 'complete' && !!window.__app", 8.0)

    def wait_for(self, expr, timeout=6.0):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.ev("(function(){try{return !!(" + expr + ");}catch(e){return false;}})()"):
                    return True
            except Exception:
                pass
            time.sleep(0.1)
        raise RuntimeError("wait_for timeout: " + expr)

    def ev(self, expr):
        r = self._send("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True}, session=self.session)
        if "exceptionDetails" in r:
            raise RuntimeError("JS exception: " + json.dumps(r["exceptionDetails"], ensure_ascii=False)[:400])
        return r.get("result", {}).get("value")

    def shot(self, path):
        data = self._send("Page.captureScreenshot", {"format": "png"}, session=self.session)["data"]
        with open(path, "wb") as f:
            f.write(base64.b64decode(data))
        return hashlib.sha256(base64.b64decode(data)).hexdigest()

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass
        try:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass


# ---------- independent recomputation ----------
def load():
    with open(os.path.join(DATA, "daily.csv"), encoding="utf-8", newline="") as f:
        daily = list(csv.DictReader(f))
    for r in daily:
        for k in ("sessions", "pageviews", "bounces", "duration_s"):
            r[k] = int(r[k])
    with open(os.path.join(DATA, "funnel.csv"), encoding="utf-8", newline="") as f:
        funnel = list(csv.DictReader(f))
    for r in funnel:
        r["users"] = int(r["users"])
    with open(os.path.join(DATA, "pages_monthly.csv"), encoding="utf-8", newline="") as f:
        pages = list(csv.DictReader(f))
    for r in pages:
        r["views"] = int(r["views"])
    targets = json.load(open(os.path.join(DATA, "targets.json"), encoding="utf-8"))["targets"]
    return daily, funnel, pages, targets


DAILY, FUNNEL, PAGES, TARGETS = load()


def months_of(st):
    return MONTHS if st["quarter"] == "ALL" else QMONTHS[st["quarter"]]


def metrics(st):
    months = months_of(st)
    ms = set(months)
    sessions = pv = bounces = dur = 0
    for r in DAILY:
        if r["channel"] != "全部" and st["channel"] != "全部" and r["channel"] != st["channel"]:
            continue
        if st["device"] != "全部" and r["device"] != st["device"]:
            continue
        if r["date"][:7] not in ms:
            continue
        sessions += r["sessions"]; pv += r["pageviews"]; bounces += r["bounces"]; dur += r["duration_s"]
    qs = ["Q1", "Q2", "Q3", "Q4"] if st["quarter"] == "ALL" else [st["quarter"]]
    steps = {k: 0 for k in STEPS}
    for f in FUNNEL:
        if f["quarter"] not in qs:
            continue
        if st["channel"] != "全部" and f["channel"] != st["channel"]:
            continue
        steps[f["step"]] += f["users"]
    bounce_rate = bounces / sessions * 100 if sessions > 0 else None
    avg_dur = dur / sessions if sessions > 0 else None
    pps = pv / sessions if sessions > 0 else None
    sub_rate = steps["subscribe"] / steps["visit"] * 100 if steps["visit"] > 0 else None
    target = TARGETS["ALL" if st["quarter"] == "ALL" else st["quarter"]]
    attain = sessions / target * 100 if target > 0 else None
    return {"quarter": st["quarter"], "channel": st["channel"], "device": st["device"], "first": months[0], "last": months[-1],
            "sessions": sessions, "pageviews": pv, "bounces": bounces, "duration_s": dur, "bounceRate": bounce_rate,
            "avgDuration": avg_dur, "pagesPerSession": pps, "subRate": sub_rate, "funnel": steps, "target": target, "attain": attain}


def trend(st):
    out = []
    for m in MONTHS:
        s = 0
        for r in DAILY:
            if r["date"][:7] != m:
                continue
            if st["channel"] != "全部" and r["channel"] != st["channel"]:
                continue
            if st["device"] != "全部" and r["device"] != st["device"]:
                continue
            s += r["sessions"]
        out.append({"month": m, "sessions": s})
    return out


def channel_bars(st):
    ms = set(months_of(st))
    out = []
    for ch in CHANNELS:
        s = 0
        for r in DAILY:
            if r["channel"] != ch or r["date"][:7] not in ms:
                continue
            if st["device"] != "全部" and r["device"] != st["device"]:
                continue
            s += r["sessions"]
        out.append({"channel": ch, "sessions": s})
    return out


def device_bars(st):
    ms = set(months_of(st))
    out = []
    for dv in DEVICES:
        s = 0
        for r in DAILY:
            if r["device"] != dv or r["date"][:7] not in ms:
                continue
            if st["channel"] != "全部" and r["channel"] != st["channel"]:
                continue
            s += r["sessions"]
        out.append({"device": dv, "sessions": s})
    return out


def funnel_steps(st):
    m = metrics(st)
    return [{"step": k, "users": m["funnel"][k]} for k in STEPS]


def top_pages(st):
    ms = set(months_of(st))
    agg = {}
    total = 0
    for p in PAGES:
        if p["month"] not in ms:
            continue
        if st["channel"] != "全部" and p["channel"] != st["channel"]:
            continue
        agg[p["page"]] = agg.get(p["page"], 0) + p["views"]
        total += p["views"]
    rows = [{"page": k, "views": v, "share": (v / total * 100 if total > 0 else 0)} for k, v in agg.items()]
    rows.sort(key=lambda r: (-r["views"], r["page"]))
    return rows[:8]


def money(v):
    return "{:,}".format(int(v))


def similarity(a, b):
    from PIL import Image
    ia = Image.open(a).convert("RGB")
    ib = Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return 0.0, "size %s vs %s" % (ia.size, ib.size)
    pa, pb = ia.load(), ib.load()
    w, h = ia.size
    total = big = n = 0
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            d = max(abs(pa[x, y][i] - pb[x, y][i]) for i in range(3))
            total += d
            if d > 12:
                big += 1
            n += 1
    return 1 - total / (255.0 * n), "px_diff>12=%.3f%%" % (100.0 * big / n)


REQUIRED = [
    "README.md", "LICENSE", "PROVENANCE.md", "rubric.md", "ACCEPTANCE.md",
    "task/brief.md", "inputs/design/spec.md", "inputs/design/reference.png",
    "inputs/data/daily.csv", "inputs/data/funnel.csv", "inputs/data/pages_monthly.csv", "inputs/data/targets.json",
    "inputs/data/data_dictionary.md",
    "solution/README.md", "solution/index.html", "solution/styles.css", "solution/data.js", "solution/app.js",
    "tools/gen_data.py", "tools/build_data_js.py", "tools/capture_reference.py", "tools/verify.py",
]
METRIC_KEYS = ["sessions", "pageviews", "bounces", "duration_s", "target"]
RATIO_KEYS = ["bounceRate", "avgDuration", "pagesPerSession", "subRate", "attain"]


def close_enough(a, b, tol=1e-6):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= tol


def main():
    print("== site-traffic-dashboard acceptance harness ==")
    for rel in REQUIRED:
        check("file exists: " + rel, os.path.isfile(os.path.join(ROOT, rel)))
    ext = []
    for fn in ("index.html", "styles.css", "app.js"):
        txt = open(os.path.join(SOL, fn), encoding="utf-8").read()
        for m in re.finditer(r"https?://[^\s\"'<>)]+", txt):
            ext.append(fn + ": " + m.group(0)[:60])
    check("solution has no http(s) references", not ext, ext[:3])
    check("no package.json / node_modules", not os.path.exists(os.path.join(ROOT, "package.json")) and not os.path.exists(os.path.join(ROOT, "node_modules")))
    rubric = open(os.path.join(ROOT, "rubric.md"), encoding="utf-8").read()
    check("rubric defines V1-V5 / F1-F6 / Q1-Q6 / negative checks", all(t in rubric for t in ["V1", "V5", "F1", "F6", "Q1", "Q6", "反向检查"]))
    brief = open(os.path.join(ROOT, "task/brief.md"), encoding="utf-8").read()
    check("brief covers R1-R10", all(("R%d" % i) in brief for i in range(1, 11)))
    rd = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    check("README is bilingual", "English" in rd)
    check("dataset sanity: 5475 daily rows, 80 funnel rows, 600 page rows", len(DAILY) == 5475 and len(FUNNEL) == 80 and len(PAGES) == 600, (len(DAILY), len(FUNNEL), len(PAGES)))
    tot_d = sum(r["pageviews"] for r in DAILY)
    tot_p = sum(r["views"] for r in PAGES)
    check("pages_monthly views tie to daily pageviews", tot_d == tot_p, (tot_d, tot_p))

    states = [
        {"quarter": "ALL", "channel": "全部", "device": "全部"},
        {"quarter": "Q1", "channel": "全部", "device": "全部"},
        {"quarter": "Q2", "channel": "自然搜索", "device": "全部"},
        {"quarter": "Q3", "channel": "全部", "device": "移动"},
        {"quarter": "Q4", "channel": "社交", "device": "桌面"},
        {"quarter": "ALL", "channel": "邮件", "device": "平板"},
    ]

    os.makedirs(EVID, exist_ok=True)
    srv = serve(ROOT, PORT)
    tmp = tempfile.mkdtemp(prefix="traffic_verify_")
    base = f"http://127.0.0.1:{PORT}/solution/index.html"
    b = Browser(tmp)
    ref_sim = 0.0
    det_sha = ""
    try:
        b.viewport(1440, 900)
        b.go(base)
        check("page loads with zero console errors", b.ev("window.__consoleErrors") == 0, b.ev("window.__consoleErrors"))
        check("title mentions 拾光志", "拾光志" in (b.ev("document.title") or ""))
        check("default state is ALL/全部/全部", b.ev("window.__app.state()") == states[0])

        for st in states:
            jsm = b.ev("window.__app.metrics(%s)" % json.dumps(st, ensure_ascii=False))
            pym = metrics(st)
            ok = all(close_enough(float(jsm.get(k)), float(pym[k])) for k in METRIC_KEYS) and all(close_enough(jsm.get(k), pym[k]) for k in RATIO_KEYS)
            check("metrics parity %s/%s/%s (sessions=%s)" % (st["quarter"], st["channel"], st["device"], pym["sessions"]), ok,
                  {k: (jsm.get(k), pym[k]) for k in METRIC_KEYS + RATIO_KEYS if not close_enough(jsm.get(k), pym[k])})

        for st in states[:2]:
            jst = b.ev("window.__app.trend(%s)" % json.dumps(st, ensure_ascii=False))
            pyt = trend(st)
            check("trend parity %s" % st["quarter"], len(jst) == 12 and all(abs(jst[i]["sessions"] - pyt[i]["sessions"]) < 1e-6 for i in range(12)))
        for st in states[:2]:
            jsr = b.ev("window.__app.channelBars(%s)" % json.dumps(st, ensure_ascii=False))
            pyr = channel_bars(st)
            check("channelBars parity %s" % st["quarter"], all(jsr[i]["channel"] == pyr[i]["channel"] and abs(jsr[i]["sessions"] - pyr[i]["sessions"]) < 1e-6 for i in range(5)))
        for st in states[:2]:
            jsd = b.ev("window.__app.deviceBars(%s)" % json.dumps(st, ensure_ascii=False))
            pyd = device_bars(st)
            check("deviceBars parity %s" % st["quarter"], all(jsd[i]["device"] == pyd[i]["device"] and abs(jsd[i]["sessions"] - pyd[i]["sessions"]) < 1e-6 for i in range(3)))
        for st in (states[0], states[3]):
            jsf = b.ev("window.__app.funnelSteps(%s)" % json.dumps(st, ensure_ascii=False))
            pyf = funnel_steps(st)
            check("funnelSteps parity %s/%s" % (st["quarter"], st["channel"]), all(jsf[i]["step"] == pyf[i]["step"] and jsf[i]["users"] == pyf[i]["users"] for i in range(4)))
        for st in (states[0], states[4]):
            jst = b.ev("window.__app.topPages(%s)" % json.dumps(st, ensure_ascii=False))
            pyt = top_pages(st)
            check("topPages parity %s/%s/%s" % (st["quarter"], st["channel"], st["device"]),
                  [x["page"] for x in jst] == [x["page"] for x in pyt] and all(jst[i]["views"] == pyt[i]["views"] for i in range(len(pyt))))

        # default DOM
        m0 = metrics(states[0])
        check("KPI sessions text = %s" % money(m0["sessions"]), b.ev("document.getElementById('kpi-sessions').textContent") == money(m0["sessions"]), b.ev("document.getElementById('kpi-sessions').textContent"))
        check("KPI pageviews text = %s" % money(m0["pageviews"]), b.ev("document.getElementById('kpi-pv').textContent") == money(m0["pageviews"]))
        check("KPI bounce text = %.1f%%" % m0["bounceRate"], b.ev("document.getElementById('kpi-bounce').textContent") == ("%.1f%%" % m0["bounceRate"]), b.ev("document.getElementById('kpi-bounce').textContent"))
        check("KPI subRate text = %.2f%%" % m0["subRate"], b.ev("document.getElementById('kpi-sub').textContent") == ("%.2f%%" % m0["subRate"]), b.ev("document.getElementById('kpi-sub').textContent"))
        check("KPI attainment text", b.ev("document.getElementById('kpi-attain').textContent") == ("目标完成 %.1f%%" % m0["attain"]), b.ev("document.getElementById('kpi-attain').textContent"))
        check("trend chart has 12 points + polyline", b.ev("document.querySelectorAll('#chart-trend circle.trend-pt').length") == 12 and b.ev("!!document.querySelector('#chart-trend polyline.trend-line')"))
        check("channel chart has 5 bars", b.ev("document.querySelectorAll('#chart-channel rect.ch-bar').length") == 5)
        check("device chart has 3 segments", b.ev("document.querySelectorAll('#chart-device circle.dev-seg').length") == 3)
        check("funnel chart has 4 bars", b.ev("document.querySelectorAll('#chart-funnel rect.fn-bar').length") == 4)
        check("Top 8 table renders 8 rows", b.ev("document.querySelectorAll('#pageRows tr').length") == 8)
        tp0 = top_pages(states[0])
        check("first table row matches #1 page", tp0[0]["page"] in (b.ev("document.getElementById('pageRows').rows[0].textContent") or ""))

        # interactions
        b.ev("document.querySelector('#qBtns button[data-quarter=\"Q2\"]').click()")
        time.sleep(0.1)
        m_q2 = metrics({"quarter": "Q2", "channel": "全部", "device": "全部"})
        check("Q2 button updates state & KPI", b.ev("window.__app.state().quarter") == "Q2" and b.ev("document.getElementById('kpi-sessions').textContent") == money(m_q2["sessions"]))
        b.ev("(function(){var el=document.getElementById('selChannel');el.value='自然搜索';el.dispatchEvent(new Event('change',{bubbles:true}));return 1;})()")
        b.ev("(function(){var el=document.getElementById('selDevice');el.value='移动';el.dispatchEvent(new Event('change',{bubbles:true}));return 1;})()")
        time.sleep(0.1)
        st3 = {"quarter": "Q2", "channel": "自然搜索", "device": "移动"}
        m3 = metrics(st3)
        check("select filters update state & KPI", b.ev("window.__app.state()") == st3 and b.ev("document.getElementById('kpi-sessions').textContent") == money(m3["sessions"]))
        b.ev("document.getElementById('btn-reset').click()")
        time.sleep(0.1)
        check("reset restores default", b.ev("window.__app.state()") == states[0] and b.ev("document.getElementById('kpi-sessions').textContent") == money(m0["sessions"]))
        b.ev("document.getElementById('btn-csv').click()")
        time.sleep(0.15)
        csv_text = b.ev("window.__app.lastCsv") or ""
        nrows = b.ev("window.__app.lastCsvRows")
        check("CSV export has metric block + 8 page rows", "page,views,share_pct" in csv_text and nrows == 8 and csv_text.count("page,views,share_pct") == 1, nrows)
        check("CSV top row = #1 page", (csv_text.split("page,views,share_pct")[-1].strip().splitlines()[0]).startswith(tp0[0]["page"] + ","))
        check("CSV export status message shown", "已导出" in (b.ev("document.getElementById('exportStatus').textContent") or ""))
        check("no console errors after interactions", b.ev("window.__consoleErrors") == 0)

        # URL params / diag
        b.go(base + "?quarter=Q3&channel=社交&device=桌面")
        st_u = {"quarter": "Q3", "channel": "社交", "device": "桌面"}
        check("URL params initialise filters", b.ev("window.__app.state()") == st_u and b.ev("document.getElementById('kpi-sessions').textContent") == money(metrics(st_u)["sessions"]))
        b.go(base + "?quarter=Q2&channel=自然搜索&device=移动&diag=1")
        dg = b.ev("document.getElementById('diagFlag').textContent")
        try:
            dd = json.loads(dg)
            okd = dd["quarter"] == "Q2" and dd["channel"] == "自然搜索" and dd["device"] == "移动" and dd["scrollWidth"] <= dd["innerWidth"]
        except Exception:
            okd = False
        check("?diag=1 emits parseable diagnostics", okd, dg[:120])
        hosts = b.ev("performance.getEntriesByType('resource').map(function(r){return r.name})")
        check("all loaded resources come from 127.0.0.1", all(h.startswith(f"http://127.0.0.1:{PORT}/") for h in hosts), hosts)

        # determinism / reference / viewports
        b.go(base)
        b.viewport(1440, 900)
        time.sleep(0.3)
        det_sha = b.shot(os.path.join(EVID, "shot_1440.png"))
        b.go(base)
        time.sleep(0.3)
        sha2 = b.shot(os.path.join(EVID, "_det2.png"))
        check("deterministic screenshot: two loads share SHA-256", det_sha == sha2, (det_sha[:16], sha2[:16]))
        os.remove(os.path.join(EVID, "_det2.png"))
        ref = os.path.join(DESIGN, "reference.png")
        if os.path.isfile(ref):
            ref_sim, det = similarity(ref, os.path.join(EVID, "shot_1440.png"))
            check("reference.png similarity >= 0.99", ref_sim >= 0.99, "%.4f %s" % (ref_sim, det))
        else:
            check("reference.png exists", False)
        for w, h, name in ((768, 1024, "shot_768.png"), (390, 844, "shot_390.png")):
            b.viewport(w, h)
            b.go(base)
            time.sleep(0.25)
            sw = b.ev("document.documentElement.scrollWidth")
            iw = b.ev("window.innerWidth")
            check("%d px viewport has no horizontal overflow" % w, sw <= iw, (sw, iw))
            b.shot(os.path.join(EVID, name))
        for name in ("shot_390.png", "shot_768.png", "shot_1440.png"):
            check("evidence exists: " + name, os.path.isfile(os.path.join(EVID, name)))

        # ---- a11y / docs / markup / stability ----
        css_txt = open(os.path.join(ROOT, "solution", "styles.css"), encoding="utf-8").read()
        rd_txt = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
        check("a11y: CSS defines :focus-visible styles", ":focus-visible" in css_txt)
        check("a11y: CSS honours prefers-reduced-motion", "prefers-reduced-motion" in css_txt)
        check("a11y: every control stays in the tab order", b.ev("Array.prototype.every.call(document.querySelectorAll('button, a[href], input, select'), function (el) { return el.tabIndex >= 0; })"))
        check("docs: README embeds a screenshot", "![" in rd_txt and "evidence/" in rd_txt)
        check("docs: README has a known-limits section", "已知边界" in rd_txt)
        html_txt = open(os.path.join(ROOT, "solution", "index.html"), encoding="utf-8").read()
        check("markup: <html lang> and viewport meta present", ("lang=\"zh-CN\"" in html_txt) and ("name=\"viewport\"" in html_txt))
        check("markup: no inline onclick handlers", "onclick=" not in html_txt)
        # ---- round-2/3 edge & robustness assertions ----
        b.go(base + "?quarter=BOGUS&channel=火星&device=量子")
        check("edge: invalid URL params fall back to defaults",
              b.ev("window.__app.state().quarter") == "ALL"
              and b.ev("window.__app.state().channel") == "全部"
              and b.ev("window.__app.state().device") == "全部")
        extreme = b.ev("(function(){var out=[];var qs=['Q1','Q2','Q3','Q4','ALL'],cs=['全部','自然搜索','直接访问','社交','推荐','邮件'],ds=['全部','桌面','移动','平板'];for(var a=0;a<qs.length;a++)for(var c=0;c<cs.length;c++)for(var d=0;d<ds.length;d++){var st={quarter:qs[a],channel:cs[c],device:ds[d]};var m=window.__app.metrics(st),t=window.__app.trend(st),ch=window.__app.channelBars(st),dv=window.__app.deviceBars(st),fn=window.__app.funnelSteps(st),tp=window.__app.topPages(st);var txt=JSON.stringify([m,t,ch,dv,fn,tp]);if(/NaN|undefined|null/.test(txt))out.push(qs[a]+'/'+cs[c]+'/'+ds[d]);}return out.length;})()")
        check("edge: no NaN/undefined/null across 120 filter combos", extreme == 0, extreme)
        b.go(base)
        b.ev("document.getElementById('btn-csv').click()")
        csv_ok = b.ev("(function(){var c=window.__app.lastCsv||'';return c.indexOf('metric,value')>=0 && c.indexOf('page,views,share_pct')>=0 && (window.__app.lastCsvRows||0)>=8;})()")
        check("edge: CSV export contains metric header and >= 8 page rows", csv_ok is True)
        b.go(base)
        ok_combos = b.ev("(function(){var qs=['Q1','Q2','Q3','Q4','ALL'],cs=['全部','自然搜索','直接访问','社交','推荐','邮件'],ds=['全部','桌面','移动','平板'];var n=0;for(var a=0;a<qs.length;a++)for(var c=0;c<cs.length;c++)for(var d=0;d<ds.length;d++){var m=window.__app.metrics({quarter:qs[a],channel:cs[c],device:ds[d]});if(!isFinite(m.sessions)||!isFinite(m.bounces))return false;n++;}return n;})()")
        check("stability: all 120 filter combos finite", ok_combos == 120, ok_combos)
    finally:
        b.close()
        srv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(1 for r in results if r["ok"])
    total = len(results)
    out = {"task": "site-traffic-dashboard", "checks_total": total, "passed": passed, "all_passed": passed == total,
           "checks": results, "reference_similarity": round(ref_sim, 4), "determinism_sha256": det_sha,
           "headline": {k: metrics(states[0])[k] for k in ("sessions", "pageviews", "bounceRate", "subRate", "attain")}}
    with open(os.path.join(ROOT, "verification-evidence.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(("ALL CHECKS PASSED (%d/%d)" % (passed, total)) if passed == total else ("CHECKS FAILED (%d/%d)" % (passed, total)))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
