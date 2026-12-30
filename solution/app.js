(function () {
  "use strict";

  var D = window.TRAFFIC_DATA;
  var MONTHS = D.months, CHANNELS = D.channels, DEVICES = D.devices;
  var DAILY = D.daily, FUNNEL = D.funnel, PAGES = D.pages, TARGETS = D.targets;
  var QMONTHS = { Q1: ["2025-01", "2025-02", "2025-03"], Q2: ["2025-04", "2025-05", "2025-06"],
                  Q3: ["2025-07", "2025-08", "2025-09"], Q4: ["2025-10", "2025-11", "2025-12"] };
  var PERIOD_LABEL = { Q1: "2025 Q1（1–3 月）", Q2: "2025 Q2（4–6 月）", Q3: "2025 Q3（7–9 月）",
                       Q4: "2025 Q4（10–12 月）", ALL: "2025 全年（1–12 月）" };
  var STEP_NAMES = { visit: "访问", read: "阅读 ≥1 篇", signup: "注册", subscribe: "订阅" };
  var STEP_ORDER = ["visit", "read", "signup", "subscribe"];

  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  function money(v) { return Math.round(v).toLocaleString("en-US"); }
  function kfmt(v) { return v >= 1000 ? (v / 1000).toFixed(1) + "k" : String(Math.round(v)); }
  function pct(v, d) { return (v === null || v === undefined || !isFinite(v)) ? "—" : v.toFixed(d === undefined ? 1 : d) + "%"; }
  function monthOf(date) { return date.slice(0, 7); }
  function qOfMonth(m) { var n = parseInt(m.slice(5, 7), 10); return "Q" + Math.floor((n - 1) / 3 + 1); }

  function inScope(row, st, months) {
    if (st.channel !== "全部" && row.channel !== st.channel) return false;
    if (st.device !== "全部" && row.device !== st.device) return false;
    return months.indexOf(monthOf(row.date)) >= 0;
  }
  function monthsOf(st) { return st.quarter === "ALL" ? MONTHS : QMONTHS[st.quarter]; }

  function metrics(st) {
    var months = monthsOf(st);
    var sessions = 0, pv = 0, bounces = 0, dur = 0, i;
    for (i = 0; i < DAILY.length; i++) {
      var r = DAILY[i];
      if (!inScope(r, st, months)) continue;
      sessions += r.sessions; pv += r.pageviews; bounces += r.bounces; dur += r.duration_s;
    }
    // funnel: quarter(s) x channel only (device ignored)
    var qs = st.quarter === "ALL" ? ["Q1", "Q2", "Q3", "Q4"] : [st.quarter];
    var steps = { visit: 0, read: 0, signup: 0, subscribe: 0 };
    for (i = 0; i < FUNNEL.length; i++) {
      var f = FUNNEL[i];
      if (qs.indexOf(f.quarter) < 0) continue;
      if (st.channel !== "全部" && f.channel !== st.channel) continue;
      steps[f.step] += f.users;
    }
    var bounceRate = sessions > 0 ? bounces / sessions * 100 : null;
    var avgDur = sessions > 0 ? dur / sessions : null;
    var pps = sessions > 0 ? pv / sessions : null;
    var subRate = steps.visit > 0 ? steps.subscribe / steps.visit * 100 : null;
    var target = TARGETS[st.quarter === "ALL" ? "ALL" : st.quarter];
    var attain = target > 0 ? sessions / target * 100 : null;
    return { quarter: st.quarter, channel: st.channel, device: st.device, first: months[0], last: months[months.length - 1],
      sessions: sessions, pageviews: pv, bounces: bounces, duration_s: dur, bounceRate: bounceRate, avgDuration: avgDur,
      pagesPerSession: pps, subRate: subRate, funnel: steps, target: target, attain: attain };
  }

  function trend(st) {
    var out = [], m, i;
    for (m = 0; m < 12; m++) {
      var mm = MONTHS[m], s = 0;
      for (i = 0; i < DAILY.length; i++) {
        var r = DAILY[i];
        if (monthOf(r.date) !== mm) continue;
        if (st.channel !== "全部" && r.channel !== st.channel) continue;
        if (st.device !== "全部" && r.device !== st.device) continue;
        s += r.sessions;
      }
      out.push({ month: mm, sessions: s });
    }
    return out;
  }

  function channelBars(st) {
    var months = monthsOf(st), out = [], c, i;
    for (c = 0; c < CHANNELS.length; c++) {
      var ch = CHANNELS[c], s = 0;
      for (i = 0; i < DAILY.length; i++) {
        var r = DAILY[i];
        if (r.channel !== ch) continue;
        if (st.device !== "全部" && r.device !== st.device) continue;
        if (months.indexOf(monthOf(r.date)) < 0) continue;
        s += r.sessions;
      }
      out.push({ channel: ch, sessions: s });
    }
    return out;
  }

  function deviceBars(st) {
    var months = monthsOf(st), out = [], d, i;
    for (d = 0; d < DEVICES.length; d++) {
      var dv = DEVICES[d], s = 0;
      for (i = 0; i < DAILY.length; i++) {
        var r = DAILY[i];
        if (r.device !== dv) continue;
        if (st.channel !== "全部" && r.channel !== st.channel) continue;
        if (months.indexOf(monthOf(r.date)) < 0) continue;
        s += r.sessions;
      }
      out.push({ device: dv, sessions: s });
    }
    return out;
  }

  function funnelSteps(st) {
    var m = metrics(st);
    return STEP_ORDER.map(function (k) { return { step: k, label: STEP_NAMES[k], users: m.funnel[k] }; });
  }

  function topPages(st) {
    var months = monthsOf(st), agg = {}, total = 0, i;
    for (i = 0; i < PAGES.length; i++) {
      var p = PAGES[i];
      if (months.indexOf(p.month) < 0) continue;
      if (st.channel !== "全部" && p.channel !== st.channel) continue;
      agg[p.page] = (agg[p.page] || 0) + p.views;
      total += p.views;
    }
    var rows = Object.keys(agg).map(function (k) { return { page: k, views: agg[k] }; });
    rows.sort(function (a, b) { return b.views - a.views || (a.page < b.page ? -1 : 1); });
    rows.forEach(function (r) { r.share = total > 0 ? r.views / total * 100 : 0; });
    return rows.slice(0, 8);
  }

  // ---------- SVG charts ----------
  function chartTrend(data) {
    var W = 1160, H = 250, l = 62, r = 20, t = 18, b = 32;
    var iw = W - l - r, ih = H - t - b, i, max = 0;
    for (i = 0; i < data.length; i++) max = Math.max(max, data[i].sessions);
    var yMax = Math.ceil(max * 1.12 / 1000) * 1000 || 1000;
    var pts = [];
    for (i = 0; i < data.length; i++) pts.push([l + iw * i / 11, t + ih * (1 - data[i].sessions / yMax)]);
    var line = pts.map(function (p) { return p[0].toFixed(1) + "," + p[1].toFixed(1); }).join(" ");
    var area = "M" + pts[0][0].toFixed(1) + "," + (t + ih) + " " + pts.map(function (p) { return "L" + p[0].toFixed(1) + "," + p[1].toFixed(1); }).join(" ") + " L" + pts[11][0].toFixed(1) + "," + (t + ih) + " Z";
    var s = '<svg viewBox="0 0 1160 250" role="img" aria-label="逐月会话数折线图">';
    for (var g = 0; g <= 4; g++) {
      var gy = t + ih * g / 4, gv = yMax * (1 - g / 4);
      s += '<line x1="' + l + '" y1="' + gy.toFixed(1) + '" x2="' + (W - r) + '" y2="' + gy.toFixed(1) + '" stroke="#1b2a3a" stroke-width="1"/>';
      s += '<text x="' + (l - 8) + '" y="' + (gy + 4).toFixed(1) + '" text-anchor="end" font-size="11" fill="#8aa0b8">' + Math.round(gv / 1000) + 'k</text>';
    }
    s += '<path d="' + area + '" fill="rgba(61,214,198,0.12)" stroke="none"/>';
    s += '<polyline class="trend-line" points="' + line + '" fill="none" stroke="#3dd6c6" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>';
    for (i = 0; i < 12; i++) {
      s += '<circle class="trend-pt" cx="' + pts[i][0].toFixed(1) + '" cy="' + pts[i][1].toFixed(1) + '" r="3" fill="#0a141c" stroke="#3dd6c6" stroke-width="2"><title>' + data[i].month + ' · ' + money(data[i].sessions) + '</title></circle>';
      s += '<text x="' + pts[i][0].toFixed(1) + '" y="' + (H - 10) + '" text-anchor="middle" font-size="10" fill="#8aa0b8">' + (i + 1) + '月</text>';
    }
    return s + "</svg>";
  }

  function chartChannels(data, st) {
    var W = 360, H = 230, l = 64, r = 56, t = 14, iw = W - l - r, max = 1, i;
    for (i = 0; i < data.length; i++) max = Math.max(max, data[i].sessions);
    var s = '<svg viewBox="0 0 360 230" role="img" aria-label="渠道会话数条形图">';
    for (i = 0; i < data.length; i++) {
      var cy = t + 26 + i * 42, w = Math.max(2, iw * data[i].sessions / max), sel = st.channel === data[i].channel;
      s += '<text x="' + (l - 8) + '" y="' + (cy + 4) + '" text-anchor="end" font-size="12" fill="' + (sel ? "#f0b35a" : "#8aa0b8") + '">' + data[i].channel + '</text>';
      s += '<rect x="' + l + '" y="' + (cy - 9) + '" width="' + iw + '" height="18" rx="9" fill="#132230"/>';
      s += '<rect class="ch-bar" data-channel="' + data[i].channel + '" x="' + l + '" y="' + (cy - 9) + '" width="' + w.toFixed(1) + '" height="18" rx="9" fill="' + (sel ? "#f0b35a" : "#3dd6c6") + '"/>';
      s += '<text x="' + (l + iw + 8) + '" y="' + (cy + 4) + '" font-size="11" fill="#e6f1fb">' + kfmt(data[i].sessions) + '</text>';
    }
    return s + "</svg>";
  }

  function chartDevices(data, st) {
    var total = 0, i;
    for (i = 0; i < data.length; i++) total += data[i].sessions;
    var cx = 180, cy = 112, r = 62, C = 2 * Math.PI * r;
    var colors = ["#3dd6c6", "#6ea8ff", "#f0b35a"];
    var s = '<svg viewBox="0 0 360 230" role="img" aria-label="设备分布环形图">';
    var acc = 0;
    for (i = 0; i < data.length; i++) {
      var frac = total > 0 ? data[i].sessions / total : 0;
      var dash = (frac * C).toFixed(2) + " " + C.toFixed(2);
      var off = (-acc * C).toFixed(2);
      s += '<circle class="dev-seg" data-device="' + data[i].device + '" cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="none" stroke="' + colors[i] + '" stroke-width="22" stroke-dasharray="' + dash + '" stroke-dashoffset="' + off + '" transform="rotate(-90 ' + cx + ' ' + cy + ')"/>';
      acc += frac;
    }
    s += '<text x="' + cx + '" y="' + (cy - 2) + '" text-anchor="middle" font-size="12" fill="#8aa0b8">总会话</text>';
    s += '<text x="' + cx + '" y="' + (cy + 18) + '" text-anchor="middle" font-size="20" font-weight="700" fill="#e6f1fb">' + kfmt(total) + '</text>';
    for (i = 0; i < data.length; i++) {
      var yy = 36 + i * 26;
      s += '<rect x="272" y="' + (yy - 9) + '" width="10" height="10" rx="2" fill="' + colors[i] + '"/>';
      s += '<text x="288" y="' + yy + '" font-size="11" fill="#c6d6e8">' + data[i].device + ' ' + pct(total > 0 ? data[i].sessions / total * 100 : 0) + '</text>';
    }
    return s + "</svg>";
  }

  function chartFunnel(steps) {
    var W = 360, H = 230, l = 16, r = 16, t = 14, iw = W - l - r, top = steps[0].users || 1, i;
    var s = '<svg viewBox="0 0 360 230" role="img" aria-label="转化漏斗图">';
    var colors = ["#6ea8ff", "#4cc4d9", "#3dd6c6", "#f0b35a"];
    for (i = 0; i < steps.length; i++) {
      var cy = t + 24 + i * 50, w = Math.max(3, iw * steps[i].users / top);
      s += '<rect x="' + l + '" y="' + (cy - 13) + '" width="' + iw + '" height="26" rx="8" fill="#132230"/>';
      s += '<rect class="fn-bar" data-step="' + steps[i].step + '" x="' + l + '" y="' + (cy - 13) + '" width="' + w.toFixed(1) + '" height="26" rx="8" fill="' + colors[i] + '"/>';
      s += '<text x="' + (l + 10) + '" y="' + (cy + 4) + '" font-size="12" fill="#07131c">' + steps[i].label + '</text>';
      s += '<text x="' + (l + iw) + '" y="' + (cy + 4) + '" text-anchor="end" font-size="11" fill="#e6f1fb">' + kfmt(steps[i].users);
      if (i > 0) s += ' · ' + pct(steps[i - 1].users > 0 ? steps[i].users / steps[i - 1].users * 100 : 0);
      s += '</text>';
    }
    return s + "</svg>";
  }

  // ---------- state / render ----------
  var q = new URLSearchParams(location.search);
  var S = { quarter: "ALL", channel: "全部", device: "全部" };
  if (q.get("quarter") && (q.get("quarter") === "ALL" || QMONTHS[q.get("quarter")])) S.quarter = q.get("quarter");
  if (q.get("channel") && (q.get("channel") === "全部" || CHANNELS.indexOf(q.get("channel")) >= 0)) S.channel = q.get("channel");
  if (q.get("device") && (q.get("device") === "全部" || DEVICES.indexOf(q.get("device")) >= 0)) S.device = q.get("device");
  var LAST = null;

  function syncFilterUI() {
    var btns = document.querySelectorAll("#qBtns button");
    for (var i = 0; i < btns.length; i++) btns[i].classList.toggle("active", btns[i].getAttribute("data-quarter") === S.quarter);
    $("selChannel").value = S.channel;
    $("selDevice").value = S.device;
    $("periodLabel").textContent = PERIOD_LABEL[S.quarter];
  }

  function fmtDur(sec) {
    if (sec === null) return "—";
    var m = Math.floor(sec / 60), s = Math.round(sec % 60);
    return m + " 分 " + (s < 10 ? "0" : "") + s + " 秒";
  }

  function render() {
    var m = metrics(S);
    var tr = trend(S), cb = channelBars(S), db = deviceBars(S), fn = funnelSteps(S), tp = topPages(S);
    LAST = { m: m, trend: tr, channels: cb, devices: db, funnel: fn, pages: tp };

    $("kpi-sessions").textContent = money(m.sessions);
    $("kpi-attain").textContent = "目标完成 " + pct(m.attain, 1);
    $("kpi-pv").textContent = money(m.pageviews);
    $("kpi-pps").textContent = "页 / 会话 " + (m.pagesPerSession === null ? "—" : m.pagesPerSession.toFixed(2));
    $("kpi-bounce").textContent = pct(m.bounceRate, 1);
    $("kpi-dur").textContent = fmtDur(m.avgDuration);
    $("kpi-sub").textContent = pct(m.subRate, 2);
    $("kpi-subnote").textContent = "订阅 / 访问（" + kfmt(m.funnel.subscribe) + " / " + kfmt(m.funnel.visit) + "）";

    $("chart-trend").innerHTML = chartTrend(tr);
    $("chart-channel").innerHTML = chartChannels(cb, S);
    $("chart-device").innerHTML = chartDevices(db, S);
    $("chart-funnel").innerHTML = chartFunnel(fn);

    $("trendHint").textContent = "渠道=" + S.channel + " · 设备=" + S.device + " · 全年 12 个月";
    $("channelHint").textContent = "设备=" + S.device + " · " + m.first + ".." + m.last;
    $("deviceHint").textContent = "渠道=" + S.channel + " · " + m.first + ".." + m.last;
    $("funnelHint").textContent = "季度=" + S.quarter + " · 渠道=" + S.channel + "（不受设备筛选影响）";

    var html = "";
    for (var i = 0; i < tp.length; i++) {
      html += "<tr data-page=\"" + esc(tp[i].page) + "\"><td>" + (i + 1) + "</td><td>" + esc(tp[i].page) + "</td><td class=\"num\">" +
        money(tp[i].views) + "</td><td class=\"num\">" + tp[i].share.toFixed(1) + "%</td></tr>";
    }
    if (!html) html = '<tr><td colspan="4">当前筛选下没有数据</td></tr>';
    $("pageRows").innerHTML = html;
    syncFilterUI();
    syncDiag();
  }

  function setState(patch) {
    if (patch.quarter !== undefined) S.quarter = patch.quarter;
    if (patch.channel !== undefined) S.channel = patch.channel;
    if (patch.device !== undefined) S.device = patch.device;
    render();
  }

  function exportCsv() {
    var m = LAST.m, lines = [];
    lines.push("# 拾光志 2025 网站流量分析 · 导出视图");
    lines.push("# quarter=" + S.quarter + " channel=" + S.channel + " device=" + S.device + " period=" + m.first + ".." + m.last);
    lines.push("metric,value");
    lines.push("sessions," + m.sessions);
    lines.push("pageviews," + m.pageviews);
    lines.push("bounce_rate_pct," + (m.bounceRate === null ? "" : m.bounceRate.toFixed(2)));
    lines.push("avg_duration_s," + (m.avgDuration === null ? "" : m.avgDuration.toFixed(1)));
    lines.push("pages_per_session," + (m.pagesPerSession === null ? "" : m.pagesPerSession.toFixed(2)));
    lines.push("visit_users," + m.funnel.visit);
    lines.push("subscribe_users," + m.funnel.subscribe);
    lines.push("subscribe_rate_pct," + (m.subRate === null ? "" : m.subRate.toFixed(2)));
    lines.push("target_sessions," + m.target);
    lines.push("attainment_pct," + (m.attain === null ? "" : m.attain.toFixed(2)));
    lines.push("");
    lines.push("page,views,share_pct");
    var tp = LAST.pages;
    for (var i = 0; i < tp.length; i++) lines.push([tp[i].page, tp[i].views, tp[i].share.toFixed(2)].join(","));
    var csv = lines.join("\n") + "\n";
    window.__app.lastCsv = csv;
    window.__app.lastCsvRows = tp.length;
    $("exportStatus").textContent = "已导出 Top " + tp.length + " 页面 + 10 项指标（CSV）";
  }

  // wiring
  var qb = document.querySelectorAll("#qBtns button");
  for (var i = 0; i < qb.length; i++) (function (b) { b.addEventListener("click", function () { setState({ quarter: b.getAttribute("data-quarter") }); }); })(qb[i]);
  $("selChannel").addEventListener("change", function () { setState({ channel: $("selChannel").value }); });
  $("selDevice").addEventListener("change", function () { setState({ device: $("selDevice").value }); });
  $("btn-reset").addEventListener("click", function () { setState({ quarter: "ALL", channel: "全部", device: "全部" }); $("exportStatus").textContent = ""; });
  $("btn-csv").addEventListener("click", exportCsv);

  function diag() {
    var m = LAST ? LAST.m : metrics(S);
    return { quarter: S.quarter, channel: S.channel, device: S.device, sessions: m.sessions, bounceRate: m.bounceRate,
      subRate: m.subRate, scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth, errors: window.__consoleErrors || 0 };
  }
  function syncDiag() { if (q.get("diag") === "1" && $("diagFlag")) $("diagFlag").textContent = JSON.stringify(diag()); }

  window.__app = {
    ready: true,
    state: function () { return { quarter: S.quarter, channel: S.channel, device: S.device }; },
    setState: setState,
    metrics: function (st) { return metrics(st || S); },
    trend: function (st) { return trend(st || S); },
    channelBars: function (st) { return channelBars(st || S); },
    deviceBars: function (st) { return deviceBars(st || S); },
    funnelSteps: function (st) { return funnelSteps(st || S); },
    topPages: function (st) { return topPages(st || S); },
    exportCsv: exportCsv,
    diag: diag,
    lastCsv: null, lastCsvRows: 0
  };

  render();
})();
