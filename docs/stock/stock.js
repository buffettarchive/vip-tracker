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

  // Price chart through the site's Cloudflare relay (Yahoo Finance does not allow browsers on other sites to read it directly).
  // If the relay has no chart route the chart box simply stays hidden.
  var box = $("chart"), plot = $("plot"), cache = {};
  function load(range){
    if (cache[range]) return draw(cache[range]);
    fetch(CHART_API + "?s=" + encodeURIComponent(B.sym) + "&r=" + range).then(function(r){ if (!r.ok) throw r.status; return r.json(); }).then(function(d){
      if (!d || !d.t || d.t.length < 2) throw 0;
      d.r = range; cache[range] = d; box.hidden = false; draw(d);
    }).catch(function(){ if (!Object.keys(cache).length) box.hidden = true; });
  }
  function draw(d){
    var W = plot.clientWidth || 800, H = plot.clientHeight || 300, pad = {l: 8, r: 64, t: 10, b: 22}, vh = 52;
    var c = d.c, v = d.v || [], n = c.length, lo = Math.min.apply(null, c), hi = Math.max.apply(null, c);
    if (hi === lo){ hi += 1; lo -= 1; }
    var ph = H - pad.t - pad.b - vh - 8, x = function(i){ return pad.l + i * (W - pad.l - pad.r) / (n - 1); };
    var y = function(p){ return pad.t + (hi - p) / (hi - lo) * ph; };
    var vmax = Math.max.apply(null, v.concat([1])), vy0 = H - pad.b;
    var up = c[n - 1] >= c[0], col = up ? "var(--up)" : "var(--down)";
    var line = c.map(function(p, i){ return (i ? "L" : "M") + x(i).toFixed(1) + " " + y(p).toFixed(1); }).join(" ");
    var area = line + " L" + x(n - 1).toFixed(1) + " " + (pad.t + ph) + " L" + x(0).toFixed(1) + " " + (pad.t + ph) + " Z";
    var bw = Math.max(1, (W - pad.l - pad.r) / n * 0.7), bars = "";
    for (var i = 0; i < v.length; i++){ var bh = (v[i] || 0) / vmax * vh; bars += '<rect x="' + (x(i) - bw / 2).toFixed(1) + '" y="' + (vy0 - bh).toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + bh.toFixed(1) + '" fill="#c9ccd6"/>'; }
    var ticks = "", k;
    for (k = 0; k <= 3; k++){ var p = lo + (hi - lo) * k / 3, yy = y(p); ticks += '<line x1="' + pad.l + '" x2="' + (W - pad.r) + '" y1="' + yy.toFixed(1) + '" y2="' + yy.toFixed(1) + '" stroke="#f0f0f3"/><text x="' + (W - pad.r + 6) + '" y="' + (yy + 4).toFixed(1) + '" font-size="11" fill="#4c5263">' + num(p) + "</text>"; }
    var dates = "", step = Math.max(1, Math.floor(n / 5));
    for (k = 0; k < n; k += step){ var dd = new Date(d.t[k] * 1000); dates += '<text x="' + x(k).toFixed(1) + '" y="' + (H - 6) + '" font-size="11" fill="#4c5263" text-anchor="middle">' + MONTHS[dd.getMonth()] + (d.r === "1mo" || d.r === "3mo" ? " " + dd.getDate() : " " + String(dd.getFullYear()).slice(2)) + "</text>"; }
    plot.innerHTML = '<svg viewBox="0 0 ' + W + " " + H + '" preserveAspectRatio="none" role="img" aria-label="Price chart">' + ticks + bars +
      '<path d="' + area + '" fill="' + col + '" opacity=".08"/><path d="' + line + '" fill="none" stroke="' + col + '" stroke-width="1.6"/>' + dates +
      '<line id="cx" y1="' + pad.t + '" y2="' + (H - pad.b) + '" stroke="#22262f" stroke-dasharray="2 3" visibility="hidden"/></svg><div class="tip" id="tip" hidden></div>';
    var svg = plot.firstChild, tip = $("tip"), cx = $("cx");
    svg.onmousemove = function(e){
      var r = svg.getBoundingClientRect(), px = (e.clientX - r.left) / r.width * W;
      var i = Math.max(0, Math.min(n - 1, Math.round((px - pad.l) / ((W - pad.l - pad.r) / (n - 1)))));
      var dd = new Date(d.t[i] * 1000), X = x(i) / W * r.width;
      cx.setAttribute("x1", x(i)); cx.setAttribute("x2", x(i)); cx.setAttribute("visibility", "visible");
      tip.hidden = false; tip.textContent = dd.getDate() + " " + MONTHS[dd.getMonth()] + " " + dd.getFullYear() + "  KRW " + num(c[i]);
      tip.style.left = Math.min(Math.max(0, X - tip.offsetWidth / 2), r.width - tip.offsetWidth) + "px";
    };
    svg.onmouseleave = function(){ tip.hidden = true; cx.setAttribute("visibility", "hidden"); };
  }
  if (box){
    box.querySelectorAll(".ctabs button").forEach(function(b){
      b.addEventListener("click", function(){
        box.querySelectorAll(".ctabs button").forEach(function(o){ o.setAttribute("aria-selected", o === b); });
        load(b.dataset.r);
      });
    });
    load("1y");
    var rt; window.addEventListener("resize", function(){ clearTimeout(rt); rt = setTimeout(function(){ var s = box.querySelector('[aria-selected="true"]'); if (s && cache[s.dataset.r]) draw(cache[s.dataset.r]); }, 150); });
  }
})();
