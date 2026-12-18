/* Stock pages: fills the live parts (quote, key statistics, performance, peers, chart).
   Quotes come from a small per-industry file (/stock/q/<industry>.json) refreshed every hour in trading hours,
   so the 2,500 static pages never need rewriting when prices move. */
(function(){
  var B = document.body.dataset, T = B.t, MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  var CHART_API = "https://dart-pdf.harold08.workers.dev/chart";
  var bust = "?ts=" + Math.floor(Date.now() / 300000);
  function $(id){ return document.getElementById(id); }
  function esc(s){ return String(s == null ? "" : s).replace(/[&<>"']/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]; }); }
  function num(x, d){ return x == null ? "-" : Number(x).toLocaleString("en-US", {minimumFractionDigits: d || 0, maximumFractionDigits: d || 0}); }
  function sgn(x, d){ return x == null ? "-" : (x > 0 ? "+" : "") + num(x, d); }
  function cls(x){ return x > 0 ? "up" : x < 0 ? "dn" : ""; }
  function pc(x){ return x == null ? "-" : '<span class="' + cls(x) + '">' + sgn(x, 2) + "%</span>"; }
  function big(a, cur){
    if (a == null) return "-";
    var v = Math.abs(a), s = v >= 1e12 ? num(a / 1e12, 2) + "tn" : v >= 1e9 ? num(a / 1e9, 1) + "bn" : num(a / 1e6) + "m";
    return cur + " " + s;
  }
  function set(id, h){ var e = $(id); if (e) e.innerHTML = h; }
  function dayEn(d){ d = String(d || ""); return d.length >= 10 ? (+d.slice(8, 10)) + " " + MONTHS[+d.slice(5, 7) - 1] + " " + d.slice(0, 4) : ""; }

  fetch("/stock/q/" + B.q + ".json" + bust).then(function(r){ if (!r.ok) throw r.status; return r.json(); }).then(function(j){
    var F = j.meta.fields, rows = j.rows.map(function(a){ var o = {}; F.forEach(function(k, i){ o[k] = a[i]; }); return o; });
    var me = rows.filter(function(r){ return r.t === T; })[0], m = j.meta;
    if (!me){ set("chg", '<span class="asofn">No recent price. Trading may be halted.</span>'); peers(rows, null, m); return; }
    var diff = me.prev != null ? me.price - me.prev : null;
    set("price", num(me.price));
    set("chg", '<span class="' + cls(me.chg) + '">' + (diff != null ? sgn(diff) + " (" + sgn(me.chg, 2) + "%)" : sgn(me.chg, 2) + "%") + "</span>");
    var t = String(m.updated || "").slice(11, 16);
    set("asof", m.intraday ? "Price at " + t + " Seoul time, " + dayEn(m.asof) + ", delayed" : "Close on " + dayEn(m.asof));
    set("q-prev", num(me.prev)); set("q-open", num(me.open)); set("q-high", num(me.high)); set("q-low", num(me.low));
    set("q-vol", num(me.vol)); set("q-avg", num(me.avgvol));
    set("k-mcap", big(me.mcap, "KRW") + (me.mcap_usd ? "<small>" + big(me.mcap_usd, "USD") + "</small>" : ""));
    set("k-rank", me.rank ? "#" + me.rank + " on " + me.x + "<small>of " + num((m.counts || {})[me.x]) + " stocks</small>" : "-");
    set("k-shs", num(me.shs));
    set("k-h52", me.h52 ? num(me.h52) + "<small>" + sgn((me.price / me.h52 - 1) * 100, 1) + "% from high</small>" : "-");
    set("k-l52", me.l52 ? num(me.l52) + "<small>" + sgn((me.price / me.l52 - 1) * 100, 1) + "% from low</small>" : "-");
    set("k-pe", me.pe ? num(me.pe, 2) + "x" : "-"); set("k-pb", me.pb ? num(me.pb, 2) + "x" : "-"); set("k-ps", me.ps ? num(me.ps, 2) + "x" : "-");
    set("k-ipe", m.medpe ? num(m.medpe, 2) + "x" : "-");
    set("k-dy", me.dy ? num(me.dy, 2) + "%" : "-");
    set("k-roe", me.roe != null ? num(me.roe, 1) + "%" : "-"); set("k-om", me.om != null ? num(me.om, 1) + "%" : "-");
    set("k-beta", me.beta != null ? num(me.beta, 2) : "-");
    var P = [["1 week", me.pw], ["1 month", me.pm], ["3 months", me.pq], ["6 months", me.ph], ["Year to date", me.pytd], ["1 year", me.py]];
    set("perf", P.map(function(p){ return "<div><span>" + p[0] + "</span><b>" + pc(p[1]) + "</b></div>"; }).join(""));
    peers(rows, me, m);
  }).catch(function(){ set("asof", ""); });

  // Financial chart: grouped bars for revenue, operating profit and net income, values from DART filings in KRW
  (function(){
    var el = $("fin-data"), plot = $("fplot");
    if (!el || !plot) return;
    var D = JSON.parse(el.textContent), kind = D.q && D.q.length ? "q" : "y";
    var tabs = document.querySelectorAll(".ftabs2 button");
    if (!(D.q && D.q.length)) tabs.forEach(function(b){ if (b.dataset.k === "q") b.hidden = true; });
    function fmt(v){ if (v == null) return "-"; var a = Math.abs(v); return "KRW " + (a >= 1e12 ? num(v / 1e12, 2) + "tn" : num(v / 1e9, 1) + "bn"); }
    function draw(){
      tabs.forEach(function(b){ b.setAttribute("aria-selected", b.dataset.k === kind); });
      var P = D[kind] || [], n = P.length; if (!n) return;
      var W = plot.clientWidth || 800, H = plot.clientHeight || 230, pad = {l: 4, r: 64, t: 10, b: 24};
      var vals = []; P.forEach(function(p){ [p.s, p.o, p.n].forEach(function(v){ if (v != null) vals.push(v); }); });
      var hi = Math.max.apply(null, vals.concat([0])), lo = Math.min.apply(null, vals.concat([0]));
      var span = (hi - lo) || 1, step = Math.pow(10, Math.floor(Math.log(span / 4) / Math.LN10));
      step = [1, 2, 2.5, 5, 10].map(function(f){ return f * step; }).filter(function(v){ return span / v <= 5; })[0] || step * 10;
      hi = Math.ceil(hi / step) * step; lo = Math.floor(lo / step) * step;
      var ph = H - pad.t - pad.b, y = function(v){ return pad.t + (hi - v) / ((hi - lo) || 1) * ph; };
      var gw = (W - pad.l - pad.r) / n, bw = Math.min(26, gw * 0.22), out = [], k;
      for (k = lo; k <= hi + step / 2; k += step){
        var yy = y(k).toFixed(1), a = Math.abs(k);
        out.push('<line x1="' + pad.l + '" x2="' + (W - pad.r) + '" y1="' + yy + '" y2="' + yy + '" stroke="' + (k === 0 ? "rgba(2,32,71,.25)" : "rgba(2,32,71,.06)") + '"/>' +
          '<text x="' + (W - pad.r + 8) + '" y="' + (+yy + 4) + '" font-size="11" fill="rgba(18,31,51,.6)">' + (a >= 1e12 ? num(k / 1e12, step >= 1e12 ? 0 : 1) + "tn" : num(k / 1e9, step >= 1e9 ? 0 : 1) + "bn") + "</text>");
      }
      var C = [["s", "#b9c5d9"], ["o", "#162b4b"], ["n", "#5f7aa3"]];
      P.forEach(function(p, i){
        var cx = pad.l + gw * (i + 0.5);
        C.forEach(function(c, j){
          var v = p[c[0]]; if (v == null) return;
          var x0 = cx + (j - 1.5) * bw + bw * 0.08, y0 = y(Math.max(v, 0)), h = Math.abs(y(v) - y(0));
          out.push('<rect x="' + x0.toFixed(1) + '" y="' + y0.toFixed(1) + '" width="' + (bw * 0.84).toFixed(1) + '" height="' + Math.max(1, h).toFixed(1) + '" rx="2" fill="' + c[1] + '"/>');
        });
        out.push('<text x="' + cx.toFixed(1) + '" y="' + (H - 6) + '" font-size="11" fill="rgba(18,31,51,.6)" text-anchor="middle">' + esc(p.l) + "</text>");
      });
      plot.innerHTML = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Revenue, operating profit and net income">' + out.join("") + '</svg><div class="tip" hidden></div>';
      var svg = plot.firstChild, tip = plot.lastChild;
      svg.onmousemove = function(e){
        var r = svg.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.floor(((e.clientX - r.left) / r.width * W - pad.l) / gw))), p = P[i];
        var m = p.s ? " (" + num(p.o / p.s * 100, 1) + "%)" : "";
        tip.hidden = false; tip.innerHTML = "<b>" + esc(p.l) + "</b>Revenue " + fmt(p.s) + "<br>Operating profit " + fmt(p.o) + m + "<br>Net income " + fmt(p.n);
        var X = (pad.l + gw * (i + 0.5)) / W * r.width; tip.style.left = Math.min(Math.max(0, X - tip.offsetWidth / 2), r.width - tip.offsetWidth) + "px";
      };
      svg.onmouseleave = function(){ tip.hidden = true; };
    }
    tabs.forEach(function(b){ b.addEventListener("click", function(){ kind = b.dataset.k; draw(); }); });
    draw();
    var t2; window.addEventListener("resize", function(){ clearTimeout(t2); t2 = setTimeout(draw, 150); });
  })();

  // Section menu: mark the section in view
  var links = [].slice.call(document.querySelectorAll(".snav a"));
  if (links.length && "IntersectionObserver" in window){
    var vis = {};
    var io = new IntersectionObserver(function(es){
      es.forEach(function(e){ vis[e.target.id] = e.isIntersecting; });
      var cur = links.filter(function(a){ return vis[a.getAttribute("href").slice(1)]; })[0];
      if (cur) links.forEach(function(a){ a.classList.toggle("on", a === cur); });
    }, {rootMargin: "-10% 0px -60% 0px"});
    links.forEach(function(a){ var t = document.getElementById(a.getAttribute("href").slice(1)); if (t) io.observe(t); });
    links[0].classList.add("on");
  }

  // Long filing lists open in full on request
  document.querySelectorAll(".showall").forEach(function(b){
    b.addEventListener("click", function(){
      var t = b.previousElementSibling.querySelector("table"), open = t.classList.toggle("open");
      b.textContent = open ? "Show fewer" : "Show all " + b.dataset.n + " " + b.dataset.w;
      if (!open) b.closest("section").scrollIntoView();
    });
  });

  // Peer comparison: the five largest companies in the same industry, plus this one
  function peers(rows, me, m){
    var list = rows.filter(function(r){ return r.t !== T; }).slice(0, 5);
    if (me) list.push(me);
    list.sort(function(a, b){ return (b.mcap || 0) - (a.mcap || 0); });
    var tb = document.querySelector("#peer-t tbody");
    if (!tb) return;
    if (list.length < 2){ document.getElementById("peers").hidden = true; return; }
    tb.innerHTML = list.map(function(r){
      return '<tr class="' + (r.t === T ? "me" : "") + '"><td class="l">' + (r.t === T ? esc(r.name) : '<a href="/stock/' + r.t + '/">' + esc(r.name) + "</a>") +
        '</td><td>' + num(r.price) + "</td><td>" + pc(r.chg) + "</td><td>" + (r.mcap ? num(r.mcap / 1e9, 1) : "-") + "</td><td>" + (r.pe ? num(r.pe, 2) : "-") +
        "</td><td>" + (r.pb ? num(r.pb, 2) : "-") + "</td><td>" + (r.roe != null ? num(r.roe, 1) + "%" : "-") + "</td><td>" + (r.om != null ? num(r.om, 1) + "%" : "-") +
        "</td><td>" + (r.dy ? num(r.dy, 2) + "%" : "-") + "</td></tr>";
    }).join("");
  }

  // Price chart, laid out like the Naver Finance stock chart: intraday line for 1D and 1W, daily candles with 5, 20, 60 and 120 period
  // moving averages for 1M to 1Y, weekly candles for 3Y and monthly candles for 10Y, volume underneath.
  // Data comes through the site's Cloudflare relay because Yahoo Finance does not let browsers on other sites read it directly.
  // If the relay is unavailable the chart box stays hidden.
  var box = $("chart"), plot = $("plot"), legend = $("clegend"), cache = {}, view = null, timer = null;
  var VIEWS = {
    "1d": {src: "1d", kind: "line"}, "5d": {src: "5d", kind: "line"},
    "1m": {src: "2y", kind: "candle", n: 22}, "3m": {src: "2y", kind: "candle", n: 64}, "6m": {src: "2y", kind: "candle", n: 126},
    "1y": {src: "2y", kind: "candle", n: 250}, "3y": {src: "10y", kind: "candle", n: 157}, "10y": {src: "10y", kind: "candle", monthly: true}
  };
  var MA = [[5, "#e6a100"], [20, "#d4002a"], [60, "#2a7de1"], [120, "#7a3fc8"]];
  function kst(ts){ return new Date((ts + 9 * 3600) * 1000); }   // Seoul time regardless of the reader's time zone
  function marketOpen(){ var d = kst(Date.now() / 1000), m = d.getUTCHours() * 60 + d.getUTCMinutes(), w = d.getUTCDay(); return w >= 1 && w <= 5 && m >= 540 && m <= 935; }
  function get(src){
    var fresh = cache[src] && (Date.now() - cache[src].at < (src === "1d" ? 55e3 : 600e3));
    if (fresh) return Promise.resolve(cache[src].d);
    return fetch(CHART_API + "?s=" + encodeURIComponent(B.sym) + "&r=" + src).then(function(r){ if (!r.ok) throw r.status; return r.json(); }).then(function(d){
      if (!d || !d.t || d.t.length < 2) throw 0;
      cache[src] = {d: d, at: Date.now()}; return d;
    });
  }
  function monthly(d){
    var o = {t: [], o: [], h: [], l: [], c: [], v: []}, key = null;
    for (var i = 0; i < d.t.length; i++){
      var dt = kst(d.t[i]), k = dt.getUTCFullYear() * 12 + dt.getUTCMonth();
      if (k !== key){ key = k; o.t.push(d.t[i]); o.o.push(d.o[i]); o.h.push(d.h[i]); o.l.push(d.l[i]); o.c.push(d.c[i]); o.v.push(d.v[i]); continue; }
      var n = o.t.length - 1; o.h[n] = Math.max(o.h[n], d.h[i]); o.l[n] = Math.min(o.l[n], d.l[i]); o.c[n] = d.c[i]; o.v[n] += d.v[i];
    }
    return o;
  }
  function show(name){
    view = name; clearTimeout(timer);
    var V = VIEWS[name];
    get(V.src).then(function(d){
      if (view !== name) return;
      box.hidden = false;
      var s = V.monthly ? monthly(d) : d, from = V.n ? Math.max(0, s.t.length - V.n) : 0, ma = {};
      if (V.kind === "candle") MA.forEach(function(m){
        var p = m[0], out = [], sum = 0;
        for (var i = 0; i < s.c.length; i++){ sum += s.c[i]; if (i >= p) sum -= s.c[i - p]; out.push(i >= p - 1 ? sum / p : null); }
        ma[p] = out.slice(from);
      });
      var w = {t: s.t.slice(from), o: s.o.slice(from), h: s.h.slice(from), l: s.l.slice(from), c: s.c.slice(from), v: s.v.slice(from), prev: d.prev, i: d.i};
      draw(w, V, ma);
      if (name === "1d" && marketOpen()) timer = setTimeout(function(){ show("1d"); }, 60e3);   // keep the intraday line moving while the market is open
    }).catch(function(){ if (!Object.keys(cache).length) box.hidden = true; });
  }
  function draw(d, V, ma){
    var W = plot.clientWidth || 800, H = plot.clientHeight || 320, pad = {l: 6, r: 70, t: 12, b: 24}, vh = 60, gap = 10;
    var n = d.c.length, candle = V.kind === "candle";
    var lo = Math.min.apply(null, candle ? d.l : d.c), hi = Math.max.apply(null, candle ? d.h : d.c);
    if (!candle && d.prev){ lo = Math.min(lo, d.prev); hi = Math.max(hi, d.prev); }
    if (candle) MA.forEach(function(m){ ma[m[0]].forEach(function(x){ if (x != null){ lo = Math.min(lo, x); hi = Math.max(hi, x); } }); });
    var span = (hi - lo) || hi * 0.01 || 1; lo -= span * 0.04; hi += span * 0.04;
    var ph = H - pad.t - pad.b - vh - gap, cw = (W - pad.l - pad.r) / n;
    var x = function(i){ return pad.l + cw * (i + 0.5); }, y = function(p){ return pad.t + (hi - p) / (hi - lo) * ph; };
    var vmax = Math.max.apply(null, d.v.concat([1])), vb = H - pad.b;
    var out = [], k, step = Math.pow(10, Math.floor(Math.log(span / 4) / Math.LN10)), nice = [1, 2, 2.5, 5, 10].map(function(f){ return f * step; }).filter(function(v){ return span / v <= 5; })[0] || step * 10;
    for (k = Math.ceil(lo / nice) * nice; k <= hi; k += nice){
      var yy = y(k).toFixed(1);
      out.push('<line x1="' + pad.l + '" x2="' + (W - pad.r) + '" y1="' + yy + '" y2="' + yy + '" stroke="#eef0f3"/><text x="' + (W - pad.r + 8) + '" y="' + (+yy + 4) + '" font-size="11" fill="#4c5263">' + num(k, nice < 1 ? 2 : 0) + "</text>");
    }
    var bw = Math.max(1, cw * (candle ? 0.7 : 0.6));
    for (k = 0; k < n; k++){
      var upc = candle ? d.c[k] >= d.o[k] : (k ? d.c[k] >= d.c[k - 1] : true), col = upc ? "#009900" : "#d4002a", bh = d.v[k] / vmax * vh;
      out.push('<rect x="' + (x(k) - bw / 2).toFixed(1) + '" y="' + (vb - bh).toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + Math.max(0, bh).toFixed(1) + '" fill="' + (candle ? col : "#c9ccd6") + '" opacity="' + (candle ? .45 : 1) + '"/>');
      if (candle){
        var top = y(Math.max(d.o[k], d.c[k])), bot = y(Math.min(d.o[k], d.c[k]));
        out.push('<line x1="' + x(k).toFixed(1) + '" x2="' + x(k).toFixed(1) + '" y1="' + y(d.h[k]).toFixed(1) + '" y2="' + y(d.l[k]).toFixed(1) + '" stroke="' + col + '"/>' +
          '<rect x="' + (x(k) - bw / 2).toFixed(1) + '" y="' + top.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + Math.max(1, bot - top).toFixed(1) + '" fill="' + col + '"/>');
      }
    }
    if (candle) MA.forEach(function(m){
      var path = "", pen = false;
      ma[m[0]].forEach(function(v, i){ if (v == null){ pen = false; return; } path += (pen ? "L" : "M") + x(i).toFixed(1) + " " + y(v).toFixed(1) + " "; pen = true; });
      if (path) out.push('<path d="' + path + '" fill="none" stroke="' + m[1] + '" stroke-width="1.2"/>');
    });
    else {
      var base = d.prev || d.c[0], upLine = d.c[n - 1] >= base, lc = upLine ? "#009900" : "#d4002a";
      var line = d.c.map(function(p, i){ return (i ? "L" : "M") + x(i).toFixed(1) + " " + y(p).toFixed(1); }).join(" ");
      out.push('<line x1="' + pad.l + '" x2="' + (W - pad.r) + '" y1="' + y(base).toFixed(1) + '" y2="' + y(base).toFixed(1) + '" stroke="#4c5263" stroke-dasharray="3 3"/>');
      out.push('<path d="' + line + " L" + x(n - 1).toFixed(1) + " " + (pad.t + ph) + " L" + x(0).toFixed(1) + " " + (pad.t + ph) + ' Z" fill="' + lc + '" opacity=".07"/><path d="' + line + '" fill="none" stroke="' + lc + '" stroke-width="1.6"/>');
    }
    // time axis labels, about six of them
    var lab = Math.max(1, Math.round(n / 6)), last = "";
    for (k = 0; k < n; k += lab){
      var dt = kst(d.t[k]), txt;
      if (d.i === "5m") txt = ("0" + dt.getUTCHours()).slice(-2) + ":" + ("0" + dt.getUTCMinutes()).slice(-2);
      else if (d.i === "15m") txt = dt.getUTCDate() + " " + MONTHS[dt.getUTCMonth()];
      else if (V.monthly || V.src === "10y") txt = String(dt.getUTCFullYear());
      else txt = MONTHS[dt.getUTCMonth()] + " " + dt.getUTCDate();
      if (txt === last) continue; last = txt;
      out.push('<text x="' + (k ? x(k) : pad.l).toFixed(1) + '" y="' + (H - 7) + '" font-size="11" fill="#4c5263" text-anchor="' + (k ? "middle" : "start") + '">' + txt + "</text>");
    }
    out.push('<line id="cx" y1="' + pad.t + '" y2="' + vb + '" stroke="#22262f" stroke-dasharray="2 3" visibility="hidden"/>');
    plot.innerHTML = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Price chart">' + out.join("") + '</svg><div class="tip" id="tip" hidden></div>';
    legend.innerHTML = candle ? MA.map(function(m){ return '<span style="color:' + m[1] + '">' + "MA" + m[0] + "</span>"; }).join("") : (d.prev ? "<span>Dashed line: previous close " + num(d.prev) + "</span>" : "");
    var svg = plot.firstChild, tip = $("tip"), cx = $("cx");
    function hover(e){
      var r = svg.getBoundingClientRect(), px = (e.clientX - r.left) / r.width * W, i = Math.max(0, Math.min(n - 1, Math.floor((px - pad.l) / cw)));
      var dt = kst(d.t[i]), when = dt.getUTCDate() + " " + MONTHS[dt.getUTCMonth()] + " " + dt.getUTCFullYear() + (d.i === "5m" || d.i === "15m" ? " " + ("0" + dt.getUTCHours()).slice(-2) + ":" + ("0" + dt.getUTCMinutes()).slice(-2) : "");
      cx.setAttribute("x1", x(i)); cx.setAttribute("x2", x(i)); cx.setAttribute("visibility", "visible");
      tip.hidden = false;
      tip.innerHTML = "<b>" + when + "</b>" + (candle ? "  Open " + num(d.o[i]) + "  High " + num(d.h[i]) + "  Low " + num(d.l[i]) + "  Close " + num(d.c[i]) : "  " + num(d.c[i])) + "  Volume " + num(d.v[i]);
      var X = x(i) / W * r.width; tip.style.left = Math.min(Math.max(0, X - tip.offsetWidth / 2), r.width - tip.offsetWidth) + "px";
    }
    svg.onmousemove = hover;
    svg.onmouseleave = function(){ tip.hidden = true; cx.setAttribute("visibility", "hidden"); };
  }
  if (box){
    var tabs = box.querySelectorAll(".ctabs button");
    function pick(name){ tabs.forEach(function(o){ o.setAttribute("aria-selected", o.dataset.v === name); }); show(name); }
    tabs.forEach(function(b){ b.addEventListener("click", function(){ pick(b.dataset.v); }); });
    pick(marketOpen() ? "1d" : "3m");
    var rt; window.addEventListener("resize", function(){ clearTimeout(rt); rt = setTimeout(function(){ if (view) show(view); }, 150); });
  }
})();
