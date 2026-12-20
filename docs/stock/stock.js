/* Stock quote pages (finviz.com quote layout, dark).
   Live values come from a small per-industry quote file (/stock/q/<industry>.json) refreshed hourly in trading hours,
   so the 2,500 static pages never need rewriting when prices move. Charts come through the site's Cloudflare relay. */
(function(){
  var B = document.body.dataset, T = B.t, MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  var CHART_API = "https://dart-pdf.harold08.workers.dev/chart";
  var bust = "?ts=" + Math.floor(Date.now() / 300000);
  var F = window.FV;
  function $(id){ return document.getElementById(id); }
  function num(x, d){ return x == null || isNaN(x) ? "-" : Number(x).toLocaleString("en-US", {minimumFractionDigits: d || 0, maximumFractionDigits: d || 0}); }
  function cls(x){ return x > 0 ? "up" : x < 0 ? "dn" : ""; }
  function pc(x, color){ return x == null || isNaN(x) ? "-" : (color === false ? "" : '<span class="' + cls(x) + '">') + num(x, 2) + "%" + (color === false ? "" : "</span>"); }
  function big(v, cur){ if (v == null || isNaN(v)) return "-"; var a = Math.abs(v); return cur + (a >= 1e12 ? num(v / 1e12, 2) + "T" : a >= 1e9 ? num(v / 1e9, 2) + "B" : num(v / 1e6, 2) + "M"); }
  function nice(span, maxTicks){ var b = Math.pow(10, Math.floor(Math.log10(span / maxTicks))); return [1, 2, 2.5, 5, 10].map(function(f){ return f * b; }).filter(function(v){ return span / v <= maxTicks; })[0] || b * 10; }
  function dayEn(d){ d = String(d || ""); return d.length >= 10 ? MON[+d.slice(5, 7) - 1] + " " + (+d.slice(8, 10)) : ""; }

  /* Quote, snapshot table and peers */
  fetch("stock/q/" + B.q + ".json" + bust).then(function(r){ if (!r.ok) throw r.status; return r.json(); }).then(function(j){
    var FL = j.meta.fields, rows = j.rows.map(function(a){ var o = {}; FL.forEach(function(k, i){ o[k] = a[i]; }); return o; }), m = j.meta;
    var me = rows.filter(function(r){ return r.t === T; })[0];
    peers(rows);
    if (!me){ $("chg").textContent = "No recent price"; return; }
    var diff = me.prev != null ? me.price - me.prev : null;
    $("price").textContent = num(me.price);
    $("chg").innerHTML = '<span class="' + cls(me.chg) + '">' + (diff != null ? (diff > 0 ? "+" : "") + num(diff) + " (" + num(me.chg, 2) + "%)" : num(me.chg, 2) + "%") + "</span>";
    $("asof").textContent = dayEn(m.asof) + (m.intraday ? " " + String(m.updated || "").slice(11, 16) + " KST, delayed" : ", close");
    var V = {
      mcap: big(me.mcap, "\u20a9"), mcap_usd: big(me.mcap_usd, "$"), rank: me.rank ? "#" + me.rank + " of " + num((m.counts || {})[me.x]) : "-",
      sales: big(me.sales, "\u20a9"), op: big(me.op, "\u20a9"), ni: big(me.ni, "\u20a9"), eq: big(me.eq, "\u20a9"),
      shs: me.shs ? F.vol(me.shs) : "-", tsy: me.tsy != null ? num(me.tsy, 2) + "%" : "-", hold: me.hold != null ? num(me.hold, 2) + "%" : "-",
      pe: me.pe ? num(me.pe, 2) : "-", medpe: m.medpe ? num(m.medpe, 2) : "-", ps: me.ps ? num(me.ps, 2) : "-", pb: me.pb ? num(me.pb, 2) : "-",
      dy: me.dy ? num(me.dy, 2) + "%" : "-", fs: me.fs === "CFS" ? "Consolidated" : me.fs === "OFS" ? "Separate" : "-",
      sg: pc(me.sg), nig: pc(me.nig), sg3: pc(me.sg3), sg_ytd: pc(me.sg_ytd), opg_ytd: pc(me.opg_ytd),
      roe: pc(me.roe), roa: pc(me.roa), om: pc(me.om), nm: pc(me.nm), cur: me.cur != null ? num(me.cur, 2) : "-", le: me.le != null ? num(me.le, 2) : "-",
      i30: me.i30 != null ? num(me.i30) : "-", i90: me.i90 != null ? num(me.i90) : "-", ish90: me.ish90 ? F.vol(me.ish90) : "-",
      beta: me.beta != null ? num(me.beta, 2) : "-", atr: me.atr != null ? num(me.atr, 2) : "-",
      volw: me.volw != null ? num(me.volw, 2) + "% " + (me.volm != null ? num(me.volm, 2) + "%" : "") : "-",
      rsi: me.rsi != null ? num(me.rsi, 2) : "-", relvol: me.relvol != null ? num(me.relvol, 2) : "-", avgvol: F.vol(me.avgvol), vol: me.vol != null ? num(me.vol) : "-", gap: pc(me.gap),
      h52: me.h52 ? num(me.h52) + " " + pc(me.hi52 != null ? me.hi52 : (me.price / me.h52 - 1) * 100) : "-",
      l52: me.l52 ? num(me.l52) + " " + pc(me.lo52 != null ? me.lo52 : (me.price / me.l52 - 1) * 100) : "-",
      prev: num(me.prev), open: num(me.open), range: me.low != null && me.high != null ? num(me.low) + " - " + num(me.high) : "-", open_chg: pc(me.open_chg),
      sma20: pc(me.sma20), sma50: pc(me.sma50), sma200: pc(me.sma200), price: num(me.price), chg: pc(me.chg),
      pw: pc(me.pw), pm: pc(me.pm), pq: pc(me.pq), ph: pc(me.ph), py: pc(me.py), pytd: pc(me.pytd)
    };
    [].forEach.call(document.querySelectorAll(".snap td[data-k]"), function(td){ var k = td.getAttribute("data-k"); if (V[k] != null) td.innerHTML = V[k]; });
  }).catch(function(){});

  /* Analyst ratings (Yahoo Finance) and news headlines (Google News), both through the site's Cloudflare relay */
  var RELAY = "https://dart-pdf.harold08.workers.dev";
  var NOW_PRICE = null;
  fetch(RELAY + "/analyst?s=" + encodeURIComponent(B.sym)).then(function(r){ if (!r.ok) throw 0; return r.json(); }).then(function(a){
    if (!a || !a.n) return;
    var el = $("analyst"), up = a.tmean && a.price ? (a.tmean / a.price - 1) * 100 : null, t0 = (a.trend || [])[0] || {};
    var buy = (t0.sb || 0) + (t0.b || 0), hold = t0.h || 0, sell = (t0.s || 0) + (t0.ss || 0), tot = buy + hold + sell || 1;
    var KEY = {strong_buy: "Strong Buy", buy: "Buy", hold: "Hold", underperform: "Underperform", sell: "Sell"};
    var h = '<div class="sum"><div>Consensus<b class="' + (/buy/.test(a.key) ? "up" : /sell|under/.test(a.key) ? "dn" : "") + '">' + (KEY[a.key] || "-") + '</b></div>' +
      '<div>Avg. Price Target<b>' + (a.tmean ? "\u20a9" + num(a.tmean) : "-") + '</b></div>' +
      '<div>Implied Upside<b class="' + cls(up) + '">' + (up != null ? (up > 0 ? "+" : "") + num(up, 1) + "%" : "-") + '</b></div>' +
      '<div>Target Range<b>' + (a.tlow && a.thigh ? num(a.tlow) + " - " + num(a.thigh) : "-") + '</b></div>' +
      '<div>Analysts<b>' + a.n + '</b></div>' +
      (t0.p ? '<div>Rating Distribution<span class="dist"><i style="width:' + buy / tot * 100 + '%;background:#34c062"></i><i style="width:' + hold / tot * 100 + '%;background:#a3a8b9"></i><i style="width:' + sell / tot * 100 + '%;background:#fb5057"></i></span><small>' + buy + ' Buy, ' + hold + ' Hold, ' + sell + ' Sell</small></div>' : '') + '</div>';
    if (a.hist && a.hist.length){
      h += '<table class="st bd"><thead><tr><th>Date</th><th>Action</th><th>Analyst</th><th>Rating Change</th></tr></thead><tbody>' + a.hist.slice(0, 10).map(function(x){
        var d = new Date(x.d * 1000), act = x.a === "up" ? '<span class="act up">Upgrade</span>' : x.a === "down" ? '<span class="act dn">Downgrade</span>' : '<span class="act nt">' + (x.a === "init" ? "Initiated" : "Reiterated") + '</span>';
        return '<tr><td>' + MON[d.getUTCMonth()] + " " + ("0" + d.getUTCDate()).slice(-2) + ", " + d.getUTCFullYear() + '</td><td>' + act + '</td><td>' + F.esc(x.f) + '</td><td>' + (x.fr ? F.esc(x.fr) + " &rarr; " : "") + F.esc(x.to) + '</td></tr>';
      }).join("") + '</tbody></table>';
    }
    el.innerHTML = '<table class="st bd"><thead><tr><th>Analyst Ratings (Yahoo Finance)</th></tr></thead></table>' + h;
    el.hidden = false;
  }).catch(function(){});
  if (B.en) fetch(RELAY + "/news?q=" + encodeURIComponent(FVshort(B.en))).then(function(r){ if (!r.ok) throw 0; return r.json(); }).then(function(j){
    var it = (j && j.items) || []; if (!it.length) return;
    var last = "", h = it.slice(0, 20).map(function(x){
      var d = x.d ? new Date((x.d + 9 * 3600) * 1000) : null, day = d ? MON[d.getUTCMonth()] + "-" + ("0" + d.getUTCDate()).slice(-2) + "-" + String(d.getUTCFullYear()).slice(2) : "";
      var hm = d ? ("0" + (d.getUTCHours() % 12 || 12)).slice(-2) + ":" + ("0" + d.getUTCMinutes()).slice(-2) + (d.getUTCHours() < 12 ? "AM" : "PM") : "";
      var tm = day !== last ? day + " " + hm : hm; last = day;
      return '<tr><td class="tm">' + tm + '</td><td><a href="' + F.esc(x.u) + '" target="_blank" rel="noopener nofollow">' + F.esc(x.t) + '</a><span class="src">(' + F.esc(x.s) + ')</span></td></tr>';
    }).join("");
    $("nws").innerHTML = h; $("news").hidden = false;
  }).catch(function(){});

  function peers(rows){
    var list = rows.filter(function(r){ return r.t !== T; }).slice(0, 10), el = $("peers");
    if (!el || !list.length){ if (el) el.hidden = true; return; }
    el.innerHTML = "<b>Peers</b>" + list.map(function(r){ return '<a href="stock/' + r.t + '/" title="' + F.esc(r.name) + '">' + F.esc(FVshort(r.name)) + "</a>"; }).join("");
  }
  function FVshort(n){ return String(n || "").replace(/\s+(Co\.?,?\s*Ltd\.?|Co\.?|Corp\.?|Corporation|Inc\.?|Ltd\.?)$/i, ""); }

  /* Section tabs follow the scroll position */
  var tabs = [].slice.call(document.querySelectorAll(".qtab"));
  function mark(){
    var y = window.scrollY + 140, cur = tabs[0];
    tabs.forEach(function(a){ var id = a.getAttribute("href").split("#")[1], el = document.getElementById(id); if (el && el.getBoundingClientRect().top + window.scrollY <= y) cur = a; });
    tabs.forEach(function(a){ a.classList.toggle("on", a === cur); });
  }
  window.addEventListener("scroll", mark, {passive: true});

  /* Financial bar charts: sales, operating income, net income from DART filings */
  (function(){
    var el = $("fin-data"), box = $("fcharts");
    if (!el || !box) return;
    var D = JSON.parse(el.textContent), kind = "y";
    var COL = {s: "#8f6ef0", o: "#2f91ef", n: "#22b3c2"};
    var btns = box.querySelectorAll(".fbar button");
    if (!(D.q && D.q.length)) btns[1].hidden = true;
    function draw(){
      btns.forEach(function(b){ b.classList.toggle("on", b.getAttribute("data-k") === kind); });
      var P = D[kind] || [];
      box.querySelectorAll("canvas").forEach(function(cv){
        var f = cv.getAttribute("data-f"), dpr = window.devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight;
        cv.width = W * dpr; cv.height = H * dpr;
        var g = cv.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
        var vals = P.map(function(p){ return p[f] == null ? null : p[f] / 1e9; }), have = vals.filter(function(v){ return v != null; });
        if (!have.length) return;
        var hi = Math.max.apply(null, have.concat([0])), lo = Math.min.apply(null, have.concat([0])), span = (hi - lo) || 1;
        var step = nice(span, 5);
        hi = Math.ceil(hi / step) * step; lo = Math.floor(lo / step) * step;
        var L = 24, R = W - 44, Tp = 6, Bt = H - 18, Y = function(v){ return Tp + (hi - v) / ((hi - lo) || 1) * (Bt - Tp); };
        g.font = "400 10px 'IBM Plex Sans', sans-serif"; g.fillStyle = "#a3a8b9"; g.strokeStyle = "rgba(124,130,152,.18)"; g.textAlign = "left";
        for (var v = lo; v <= hi + step / 2; v += step){ var yy = Math.round(Y(v)) + .5; g.beginPath(); g.moveTo(L, yy); g.lineTo(R, yy); g.stroke(); g.fillText(num(v, step < 1 ? 1 : 0), R + 6, yy + 3); }
        var n = P.length, gw = (R - L) / n, bw = Math.min(40, gw * .8);
        P.forEach(function(p, i){
          var v = vals[i], cx = L + gw * (i + .5);
          g.fillStyle = "#a3a8b9"; g.textAlign = "center"; g.fillText(p.l.replace(/^FY/, ""), cx, H - 4);
          if (v == null) return;
          var y0 = Y(Math.max(v, 0)), h = Math.max(1, Math.abs(Y(v) - Y(0)));
          g.fillStyle = COL[f]; g.fillRect(cx - bw / 2, y0, bw, h);
          g.fillStyle = "#fff"; g.font = "600 10px 'IBM Plex Sans', sans-serif";
          var lab = num(v, Math.abs(v) < 100 ? 1 : 0);
          if (h > 14 && g.measureText(lab).width < bw + 6) g.fillText(lab, cx, v >= 0 ? y0 + 11 : y0 + h - 4);
          g.font = "400 10px 'IBM Plex Sans', sans-serif";
        });
      });
    }
    btns.forEach(function(b){ b.addEventListener("click", function(){ kind = b.getAttribute("data-k"); draw(); }); });
    draw();
    var t2; window.addEventListener("resize", function(){ clearTimeout(t2); t2 = setTimeout(draw, 150); });
  })();

  /* Price chart: candles with SMA 20, 50 and 200 and volume, as on Finviz.
     Intraday uses 5 minute bars, Daily the last 200 sessions, Weekly 200 weeks, Monthly 10 years. */
  var box = $("chart"), plot = $("plot"), leg = $("cleg"), cache = {}, view = null, timer = null;
  var VIEWS = { i: {src: "1d"}, d: {src: "2y", n: 200}, w: {src: "10y", n: 200}, m: {src: "10y", monthly: true} };
  var SMA = [[20, "#b65fa3"], [50, "#e8892c"], [200, "#a8915e"]];
  function kst(ts){ return new Date((ts + 9 * 3600) * 1000); }
  function marketOpen(){ var d = kst(Date.now() / 1000), mi = d.getUTCHours() * 60 + d.getUTCMinutes(), w = d.getUTCDay(); return w >= 1 && w <= 5 && mi >= 540 && mi <= 935; }
  function get(src){
    var fresh = cache[src] && (Date.now() - cache[src].at < (src === "1d" ? 55e3 : 600e3));
    if (fresh) return Promise.resolve(cache[src].d);
    return fetch(CHART_API + "?s=" + encodeURIComponent(B.sym) + "&r=" + src).then(function(r){ if (!r.ok) throw r.status; return r.json(); }).then(function(d){
      if (!d || !d.t || d.t.length < 2) throw 0; cache[src] = {d: d, at: Date.now()}; return d;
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
      var s = V.monthly ? monthly(d) : d, from = V.n ? Math.max(0, s.t.length - V.n) : 0, ma = {};
      if (name !== "i") SMA.forEach(function(m){
        var p = m[0], out = [], sum = 0;
        for (var i = 0; i < s.c.length; i++){ sum += s.c[i]; if (i >= p) sum -= s.c[i - p]; out.push(i >= p - 1 ? sum / p : null); }
        ma[p] = out.slice(from);
      });
      draw({t: s.t.slice(from), o: s.o.slice(from), h: s.h.slice(from), l: s.l.slice(from), c: s.c.slice(from), v: s.v.slice(from), prev: d.prev, i: d.i}, name, ma);
      if (name === "i" && marketOpen()) timer = setTimeout(function(){ show("i"); }, 60e3);
    }).catch(function(){ if (!Object.keys(cache).length){ plot.innerHTML = '<p style="color:#a3a8b9;font-size:12px;padding:20px">Chart unavailable</p>'; } });
  }
  function draw(d, name, ma){
    var cv = plot.querySelector("canvas");
    if (!cv){ plot.innerHTML = '<canvas></canvas><div class="ctip"></div>'; cv = plot.querySelector("canvas"); }
    var tip = plot.querySelector(".ctip"), dpr = window.devicePixelRatio || 1, W = plot.clientWidth, H = plot.clientHeight;
    cv.width = W * dpr; cv.height = H * dpr;
    var n = d.c.length, L = 6, R = W - 62, Tp = 6, vh = 64, Bt = H - 22, PB = Bt - vh - 4;
    var lo = Math.min.apply(null, d.l), hi = Math.max.apply(null, d.h);
    Object.keys(ma).forEach(function(k){ ma[k].forEach(function(x){ if (x != null){ lo = Math.min(lo, x); hi = Math.max(hi, x); } }); });
    if (name === "i" && d.prev){ lo = Math.min(lo, d.prev); hi = Math.max(hi, d.prev); }
    var span = (hi - lo) || hi * .01 || 1; lo -= span * .04; hi += span * .04;
    var cw = (R - L) / n, X = function(i){ return L + cw * (i + .5); }, Y = function(p){ return Tp + (hi - p) / (hi - lo) * (PB - Tp); };
    var vmax = Math.max.apply(null, d.v.concat([1]));
    function paint(hov){
      var g = cv.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
      g.font = "400 11px 'IBM Plex Sans', sans-serif"; g.textBaseline = "middle";
      var step = nice(span, 7);
      for (var k = Math.ceil(lo / step) * step; k <= hi; k += step){
        var yy = Math.round(Y(k)) + .5; g.strokeStyle = "rgba(124,130,152,.13)"; g.beginPath(); g.moveTo(L, yy); g.lineTo(R, yy); g.stroke();
        g.fillStyle = "#a3a8b9"; g.textAlign = "left"; g.fillText(num(k, step < 1 ? 2 : 0), R + 6, yy);
      }
      if (name === "i" && d.prev){ g.strokeStyle = "rgba(251,80,87,.7)"; g.setLineDash([2, 2]); g.beginPath(); g.moveTo(L, Y(d.prev)); g.lineTo(R, Y(d.prev)); g.stroke(); g.setLineDash([]); }
      var bw = Math.max(1, cw * .62);
      for (var i = 0; i < n; i++){
        var up = d.c[i] >= d.o[i], col = up ? "#34c062" : "#fb5057", vb = d.v[i] / vmax * vh;
        g.fillStyle = up ? "rgba(52,192,98,.35)" : "rgba(251,80,87,.35)"; g.fillRect(X(i) - bw / 2, Bt - vb, bw, vb);
        g.strokeStyle = col; g.beginPath(); g.moveTo(Math.round(X(i)) + .5, Y(d.h[i])); g.lineTo(Math.round(X(i)) + .5, Y(d.l[i])); g.stroke();
        var y1 = Y(Math.max(d.o[i], d.c[i])), y2 = Y(Math.min(d.o[i], d.c[i]));
        g.fillStyle = col; g.fillRect(X(i) - bw / 2, y1, bw, Math.max(1, y2 - y1));
      }
      SMA.forEach(function(m){
        var a = ma[m[0]]; if (!a) return; g.strokeStyle = m[1]; g.lineWidth = 1.2; g.beginPath(); var pen = false;
        a.forEach(function(v, i){ if (v == null){ pen = false; return; } if (pen) g.lineTo(X(i), Y(v)); else { g.moveTo(X(i), Y(v)); pen = true; } });
        g.stroke(); g.lineWidth = 1;
      });
      // time axis
      g.fillStyle = "#a3a8b9"; g.textAlign = "center"; var last = "";
      for (var k2 = 0; k2 < n; k2++){
        var dt = kst(d.t[k2]), lab;
        if (name === "i") lab = dt.getUTCMinutes() === 0 ? (dt.getUTCHours() % 12 || 12) + (dt.getUTCHours() < 12 ? "AM" : "PM") : "";
        else if (name === "d") lab = MON[dt.getUTCMonth()];
        else lab = String(dt.getUTCFullYear());
        if (lab && lab !== last){ if (last !== "" || name === "i") g.fillText(lab, X(k2), H - 8); last = lab; }
      }
      // last price tag
      var lp = d.c[n - 1], ly = Y(lp);
      g.fillStyle = "#ffd500"; g.fillRect(R + 2, ly - 8, W - R - 3, 16); g.fillStyle = "#000"; g.textAlign = "left"; g.font = "500 11px 'IBM Plex Sans', sans-serif"; g.fillText(num(lp, lp < 1000 ? 2 : 0), R + 5, ly);
      if (hov != null){ g.strokeStyle = "rgba(243,243,245,.35)"; g.setLineDash([3, 3]); g.beginPath(); g.moveTo(Math.round(X(hov)) + .5, Tp); g.lineTo(Math.round(X(hov)) + .5, Bt); g.stroke(); g.setLineDash([]); }
      legend(hov == null ? n - 1 : hov);
    }
    function legend(i){
      var dt = kst(d.t[i]), when = MON[dt.getUTCMonth()] + " " + dt.getUTCDate() + (name === "i" ? " " + ("0" + dt.getUTCHours()).slice(-2) + ":" + ("0" + dt.getUTCMinutes()).slice(-2) : name === "d" ? "" : " " + dt.getUTCFullYear());
      var h = '<div><span><b>' + when + '</b></span><span>O<b>' + num(d.o[i]) + '</b></span><span>H<b>' + num(d.h[i]) + '</b></span><span>L<b>' + num(d.l[i]) + '</b></span><span>C<b class="' + cls(d.c[i] - d.o[i]) + '">' + num(d.c[i]) + '</b></span><span>Vol<b>' + F.vol(d.v[i]) + '</b></span></div>';
      SMA.forEach(function(m){ var a = ma[m[0]]; if (a && a[i] != null) h += '<div style="color:' + m[1] + '">SMA ' + m[0] + ' <span>' + num(a[i], a[i] < 1000 ? 2 : 0) + '</span></div>'; });
      leg.innerHTML = h;
    }
    cv.onmousemove = function(e){ var r = cv.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.floor((e.clientX - r.left - L) / cw))); paint(i); };
    cv.onmouseleave = function(){ paint(null); };
    paint(null);
  }
  if (box){
    var cb = box.querySelectorAll(".cseg button");
    function pick(name){ cb.forEach(function(o){ o.setAttribute("aria-selected", o.getAttribute("data-v") === name); }); show(name); }
    cb.forEach(function(b){ b.addEventListener("click", function(){ pick(b.getAttribute("data-v")); }); });
    pick("d");
    var rt; window.addEventListener("resize", function(){ clearTimeout(rt); rt = setTimeout(function(){ if (view) show(view); }, 150); });
  }
})();
