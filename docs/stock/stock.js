/* Quote page (finviz.com quote layout, dark).
   Live values: per-industry quote file (/stock/q/<industry>.json), refreshed hourly in trading hours.
   Statements, insider buys, filings and broker ratings are built into the page (#qd).
   Price history, news and translations come through the site's Cloudflare relay. */
(function(){
  var B = document.body.dataset, T = B.t, MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  var RELAY = "https://dart-pdf.harold08.workers.dev", CHART_API = RELAY + "/chart";
  var bust = "?ts=" + Math.floor(Date.now() / 300000), F = window.FV, L = F && F.KO ? "ko" : "en";
  var QD = {}; try { QD = JSON.parse(document.getElementById("qd").textContent); } catch(e){}
  var ST = QD.st || null, PX = null, ME = null, DAILY = null;
  function $(id){ return document.getElementById(id); }
  function num(x, d){ return x == null || isNaN(x) ? "-" : Number(x).toLocaleString("en-US", {minimumFractionDigits: d || 0, maximumFractionDigits: d || 0}); }
  function cls(x){ return x > 0 ? "up" : x < 0 ? "dn" : ""; }
  function pc(x){ return x == null || isNaN(x) ? "-" : '<span class="' + cls(x) + '">' + num(x, 2) + "%</span>"; }
  function pn(x){ return x == null || isNaN(x) ? "-" : num(x, 2) + "%"; }
  function big(v, cur){ if (v == null || isNaN(v)) return "-"; var a = Math.abs(v); return (cur || "") + (a >= 1e12 ? num(v / 1e12, 2) + "T" : a >= 1e9 ? num(v / 1e9, 2) + "B" : a >= 1e6 ? num(v / 1e6, 2) + "M" : num(v, 0)); }
  function nice(span, maxTicks){ var b = Math.pow(10, Math.floor(Math.log10(span / maxTicks))); return [1, 2, 2.5, 5, 10].map(function(f){ return f * b; }).filter(function(v){ return span / v <= maxTicks; })[0] || b * 10; }
  function kst(ts){ return new Date((ts + 9 * 3600) * 1000); }
  function ymd(ts){ var d = kst(ts); return d.getUTCFullYear() * 10000 + (d.getUTCMonth() + 1) * 100 + d.getUTCDate(); }
  function esc(s){ return F ? F.esc(s) : String(s); }
  function canvas(cv){ var dpr = window.devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight; cv.width = W * dpr; cv.height = H * dpr; var g = cv.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H); return {g: g, W: W, H: H}; }
  var FONT = function(w, s){ return w + " " + s + "px 'IBM Plex Sans', sans-serif"; };

  /* ── Latest statements (for the snapshot ratios) ── */
  function latest(){
    if (!ST) return {};
    var base = ST.ttm ? ST.ttm.v : (ST.y[0] ? ST.y[0].v : {}), bs = ST.q && ST.q[0] ? ST.q[0].v : (ST.y[0] ? ST.y[0].v : {});
    var sum = function(d, ks){ var any = false, s = 0; ks.forEach(function(k){ if (d[k] != null){ any = true; s += d[k]; } }); return any ? s : null; };
    return {base: base, bs: bs, cash: sum(bs, ["cash", "sti"]), debt: sum(bs, ["std", "cltd", "bonds", "ltd"]), ltd: sum(bs, ["bonds", "ltd"]),
            ebitda: base.op != null && base.dep != null ? base.op + base.dep + (base.amort || 0) : null,
            fcf: base.cfo != null ? base.cfo - Math.abs(base.capex || 0) : null};
  }

  /* ── Quote, snapshot table and peers ── */
  fetch("stock/q/" + B.q + ".json" + bust).then(function(r){ if (!r.ok) throw r.status; return r.json(); }).then(function(j){
    var FL = j.meta.fields, rows = j.rows.map(function(a){ var o = {}; FL.forEach(function(k, i){ o[k] = a[i]; }); return o; }), m = j.meta;
    var me = rows.filter(function(r){ return r.t === T; })[0];
    peers();
    if (!me){ $("chg").textContent = "No recent price"; return; }
    ME = me; PX = me.price; analyst();
    var diff = me.prev != null ? me.price - me.prev : null;
    $("price").textContent = num(me.price);
    $("chg").innerHTML = '<span class="' + cls(me.chg) + '">' + (diff != null ? (diff > 0 ? "+" : "") + num(diff) + " (" + num(me.chg, 2) + "%)" : num(me.chg, 2) + "%") + "</span>";
    $("asof").textContent = (m.asof ? MON[+m.asof.slice(5, 7) - 1] + " " + (+m.asof.slice(8, 10)) : "") + (m.intraday ? " " + String(m.updated || "").slice(11, 16) + " KST" : ", close");
    var S = latest(), mc = me.mcap, shs = me.shs, ev = mc != null && S.debt != null && S.cash != null ? mc + S.debt - S.cash : null, eqv = S.bs ? S.bs.eq : null;
    var ratio = function(a, b){ return a != null && b ? a / b : null; };
    var V = {
      mcap: big(mc, "\u20a9"), mcap_usd: big(me.mcap_usd, "$"), rank: me.rank ? "#" + me.rank + " of " + num((m.counts || {})[me.x]) : "-",
      ev: big(ev, "\u20a9"), sales: big(S.base && S.base.rev != null ? S.base.rev : me.sales, "\u20a9"), ni: big(S.base && S.base.ni != null ? S.base.ni : me.ni, "\u20a9"),
      bvps: shs && eqv != null ? num(eqv / shs) : "-", cps: shs && S.cash != null ? num(S.cash / shs) : "-",
      dy: me.dy ? num(me.dy, 2) + "%" : "-", dg1: pc(me.dg1), pay: pn(me.pay),
      pe: me.pe ? num(me.pe, 2) : "-", medpe: m.medpe ? num(m.medpe, 2) : "-", ps: me.ps ? num(me.ps, 2) : "-", pb: me.pb ? num(me.pb, 2) : "-",
      pc: S.cash > 0 && mc ? num(mc / S.cash, 2) : "-", pfcf: S.fcf > 0 && mc ? num(mc / S.fcf, 2) : "-",
      evebitda: ev != null && S.ebitda ? num(ev / S.ebitda, 2) : "-", evsales: ev != null && S.base && S.base.rev ? num(ev / S.base.rev, 2) : "-",
      qr: me.qr != null ? num(me.qr, 2) : "-", cur: me.cur != null ? num(me.cur, 2) : "-",
      de: S.debt != null && eqv > 0 ? num(S.debt / eqv, 2) : "-", ltde: S.ltd != null && eqv > 0 ? num(S.ltd / eqv, 2) : "-",
      tsy: me.tsy != null ? num(me.tsy, 2) + "%" : "-", flt: me.flt != null ? num(me.flt, 2) + "%" : "-",
      eps: me.eps != null ? num(me.eps) : "-", epsg: pc(me.epsg), nig: pc(me.nig), sg: pc(me.sg), sg3: pc(me.sg3), sq: pc(me.sq), oq: pc(me.oq), nq: pc(me.nq),
      sg_ytd: pc(me.sg_ytd), opg_ytd: pc(me.opg_ytd), ed: me.ed ? ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][+me.ed.slice(5, 7) - 1] + " " + me.ed.slice(8, 10) : "-", fs: me.fs === "CFS" ? "Consolidated" : me.fs === "OFS" ? "Separate" : "-",
      tgt: me.tgt ? num(me.tgt) : "-", nan: me.nan ? String(me.nan) : "-", rec: me.rec != null ? num(me.rec, 2) : "-",
      hold: me.hold != null ? num(me.hold, 2) + "%" : "-", i30: me.i30 != null ? num(me.i30) : "-", i90: me.i90 != null ? num(me.i90) : "-", ish90: me.ish90 ? F.vol(me.ish90) : "-",
      roa: pc(me.roa), roe: pc(me.roe), om: pc(me.om), nm: pc(me.nm),
      gm: S.base && S.base.rev && S.base.gp != null ? pc(S.base.gp / S.base.rev * 100) : "-",
      sma20: pc(me.sma20), sma50: pc(me.sma50), sma200: pc(me.sma200),
      shs: shs ? F.vol(shs) : "-", shsf: shs ? F.vol(shs * (me.flt != null ? me.flt / 100 : 1)) : "-",
      h52: me.h52 ? num(me.h52) + " " + pc(me.hi52 != null ? me.hi52 : (me.price / me.h52 - 1) * 100) : "-",
      l52: me.l52 ? num(me.l52) + " " + pc(me.lo52 != null ? me.lo52 : (me.price / me.l52 - 1) * 100) : "-",
      volw: me.volw != null ? num(me.volw, 2) + "% " + (me.volm != null ? num(me.volm, 2) + "%" : "") : "-", atr: me.atr != null ? num(me.atr, 2) : "-",
      rsi: me.rsi != null ? num(me.rsi, 2) : "-", beta: me.beta != null ? num(me.beta, 2) : "-", gap: pc(me.gap), relvol: me.relvol != null ? num(me.relvol, 2) : "-",
      avgvol: F.vol(me.avgvol), vol: me.vol != null ? num(me.vol) : "-", tval: me.vol != null && me.price ? big(me.vol * me.price, "\u20a9") : "-",
      pw: pc(me.pw), pm: pc(me.pm), pq: pc(me.pq), ph: pc(me.ph), pytd: pc(me.pytd), py: pc(me.py), p3y: pc(me.p3y), p5y: pc(me.p5y),
      prev: num(me.prev), open: num(me.open), range: me.low != null && me.high != null ? num(me.low) + " - " + num(me.high) : "-", open_chg: pc(me.open_chg),
      price: num(me.price), chg: pc(me.chg)
    };
    [].forEach.call(document.querySelectorAll(".snapw td[data-k]"), function(td){ var k = td.getAttribute("data-k"); if (V[k] != null) td.innerHTML = V[k]; });
    finBars(); if (DAILY) chartEvents();
  }).catch(function(){});

  /* Peers chosen at build time (peerlib.py): manual picks first, then similar business descriptions in the same industry */
  function peers(){
    var el = $("peers"); if (!el) return;
    var list = QD.peers || [];
    if (el.querySelector(".tk")) return; /* already in the HTML (build_stocks.py) */
    if (!list.length){ el.hidden = true; return; }
    el.innerHTML += list.map(function(p){
      var a = '<a class="tk" href="stock/' + p[0] + '/"' + (p[2] ? "" : ' title="' + esc(p[1]) + '"') + '><i>' + p[0].charAt(0) + '<img src="https://ssl.pstatic.net/imgstock/fn/real/logo/stock/Stock' + p[0] + '.svg" alt="" loading="lazy" onerror="this.remove()"></i>' + p[0] + '</a>';
      return p[2] ? '<span class="tkh" data-boxover-ticker="' + p[0] + '" data-boxover-company="' + esc(p[2]) + '" data-boxover-industry="' + esc(p[3]) + '" data-boxover-country="South Korea" data-boxover-q="' + esc(p[4]) + '" data-boxover-sym="' + esc(p[5]) + '">' + a + '</span>' : a;
    }).join("");
  }

  /* ── Ticker hover box, as on finviz.com: daily chart of the last months, then company, industry, country and value ── */
  var BOXC = {}, BOXQ = {}, boxEl = null, boxFor = null;
  function boxChart(cv, d, tk){
    var c = canvas(cv), g = c.g, W = c.W, H = c.H, n = Math.min(d.c.length, 100), a = d.c.length - n;
    var R = W - 52, Lx = 46, Tp = 28, Bt = H - 18, VH = Math.round((Bt - Tp) * .18), lo = Infinity, hi = -Infinity, vmax = 1;
    for (var i = a; i < d.c.length; i++){ lo = Math.min(lo, d.l[i]); hi = Math.max(hi, d.h[i]); vmax = Math.max(vmax, d.v[i] || 0); }
    var span = (hi - lo) || hi * .01 || 1; lo -= span * .05; hi += span * .05; span = hi - lo;
    var cw = (R - Lx) / n, X = function(i){ return Lx + (i - a + .5) * cw; }, Y = function(p){ return Tp + (hi - p) / span * (Bt - Tp); }, vy = function(v){ return Bt - v / vmax * VH; };
    g.font = FONT(400, 10); g.textBaseline = "middle";
    var step = nice(span, 6);
    for (var k = Math.ceil(lo / step) * step; k <= hi; k += step){ var yy = Math.round(Y(k)) + .5; g.strokeStyle = "rgba(124,130,152,.12)"; g.beginPath(); g.moveTo(Lx, yy); g.lineTo(R, yy); g.stroke(); g.fillStyle = "#a3a8b9"; g.textAlign = "left"; g.fillText(num(k, step < 1 ? 2 : 0), R + 6, yy); }
    g.textAlign = "right"; g.fillStyle = "#676f85"; [vmax / 2, vmax].forEach(function(v){ g.fillText(F.vol(v), Lx - 4, vy(v)); });
    var bw = Math.max(1, cw * .62), lastM = -1;
    for (var j = a; j < d.c.length; j++){
      var up = d.c[j] >= d.o[j], x = X(j), col = up ? "#34c062" : "#fb5057";
      g.fillStyle = up ? "rgba(52,192,98,.35)" : "rgba(251,80,87,.35)"; g.fillRect(x - bw / 2, vy(d.v[j] || 0), bw, Bt - vy(d.v[j] || 0));
      g.strokeStyle = col; g.beginPath(); g.moveTo(Math.round(x) + .5, Y(d.h[j])); g.lineTo(Math.round(x) + .5, Y(d.l[j])); g.stroke();
      g.fillStyle = col; var y1 = Y(Math.max(d.o[j], d.c[j])), y2 = Y(Math.min(d.o[j], d.c[j])); g.fillRect(x - bw / 2, y1, bw, Math.max(1, y2 - y1));
      var m = kst(d.t[j]).getUTCMonth(); if (m !== lastM){ if (lastM >= 0){ g.fillStyle = "#a3a8b9"; g.textAlign = "center"; g.fillText(MON[m], x, H - 8); } lastM = m; }
    }
    var last = d.c[d.c.length - 1], prev = d.c[d.c.length - 2], ch = last - prev, dl = kst(d.t[d.t.length - 1]);
    g.textAlign = "left"; g.fillStyle = "#f3f3f5"; g.font = FONT(500, 20); g.fillText(tk, 8, 14);
    var tw = g.measureText(tk).width; g.font = FONT(400, 10); g.fillStyle = "#a3a8b9"; g.fillText(MON[dl.getUTCMonth()] + " " + dl.getUTCDate(), 16 + tw, 15);
    g.textAlign = "right"; g.font = FONT(500, 10); g.fillStyle = ch >= 0 ? "#34c062" : "#fb5057"; g.fillText((ch > 0 ? "+" : "") + num(ch) + " (" + (ch > 0 ? "+" : "") + num(ch / prev * 100, 2) + "%)", R, 15);
    g.save(); g.translate(14, (Tp + Bt) / 2); g.rotate(-Math.PI / 2); g.textAlign = "center"; g.font = FONT(600, 10); g.fillStyle = "#676f85"; g.fillText("DAILY", 0, 0); g.restore();
  }
  function boxShow(h){
    var D0 = h.dataset;
    if (!boxEl){ boxEl = document.createElement("div"); boxEl.className = "bo"; document.body.appendChild(boxEl); }
    boxFor = h;
    var info = function(v){ return [D0.boxoverIndustry, D0.boxoverCountry, v].filter(Boolean).map(esc).join('<span class="sep">&bull;</span>'); };
    boxEl.innerHTML = '<canvas width="466" height="219"></canvas><div class="bi"><b>' + esc(D0.boxoverCompany) + '</b><span class="bv">' + info("") + '</span></div>';
    // market cap (AUM for ETFs) from the same hourly quote file the quote pages read
    var qs = D0.boxoverQ;
    if (qs){
      var qp = BOXQ[qs] || (BOXQ[qs] = fetch("stock/q/" + qs + ".json" + bust).then(function(x){ if (!x.ok) throw 0; return x.json(); }));
      qp.then(function(j){
        var i = j.meta.fields.indexOf("mcap"), row = j.rows.filter(function(a){ return a[0] === D0.boxoverTicker; })[0], v = row && i >= 0 ? row[i] : null;
        if (boxFor === h && v) boxEl.querySelector(".bv").innerHTML = info((qs === "etf" ? "AUM: " : "") + big(v, "\u20a9"));
      }).catch(function(){ delete BOXQ[qs]; });
    }
    boxEl.classList.add("on");
    var r = h.getBoundingClientRect(), bh = boxEl.offsetHeight, top = r.top - bh - 8 < 0 ? r.bottom + 8 : r.top - bh - 8;
    boxEl.style.left = Math.max(8, Math.min(r.left, document.documentElement.clientWidth - boxEl.offsetWidth - 8)) + window.scrollX + "px";
    boxEl.style.top = top + window.scrollY + "px";
    var sym = D0.boxoverSym, tk = D0.boxoverTicker, cv = boxEl.querySelector("canvas");
    var p = BOXC[sym] || (BOXC[sym] = fetch(CHART_API + "?s=" + encodeURIComponent(sym) + "&r=2y").then(function(x){ if (!x.ok) throw 0; return x.json(); }).then(function(d){ if (!d || !d.t || d.t.length < 2) throw 0; return d; }));
    p.then(function(d){ if (boxFor === h) boxChart(cv, d, tk); }).catch(function(){ delete BOXC[sym]; if (boxFor === h) cv.remove(); });
  }
  function boxHide(){ boxFor = null; if (boxEl) boxEl.classList.remove("on"); }
  document.addEventListener("mouseover", function(e){
    var h = e.target.closest && e.target.closest("[data-boxover-ticker]");
    if (h && h !== boxFor && matchMedia("(hover: hover)").matches) boxShow(h); else if (!h && boxFor) boxHide();
  });
  window.addEventListener("scroll", boxHide, {passive: true});

  /* ── Analyst implied upside: summary and per report ── */
  function analyst(){
    if (!PX) return;
    var el = $("upside");
    if (el){ var tg = +el.getAttribute("data-tgt"); if (tg){ var up = (tg / PX - 1) * 100; el.className = "v " + cls(up); el.textContent = (up > 0 ? "+" : "") + num(up, 1) + "%"; } }
    [].forEach.call(document.querySelectorAll(".an td[data-tgt]"), function(td){
      var tg = +td.getAttribute("data-tgt"); if (!tg) return; var up = (tg / PX - 1) * 100;
      td.innerHTML = '<span class="ups"><i class="' + (up >= 0 ? "u" : "d") + '">' + (up >= 0 ? "&#8593;" : "&#8595;") + '</i><span class="' + cls(up) + '">' + (up > 0 ? "+" : "") + num(up, 1) + '%</span></span>';
    });
  }
  [].forEach.call(document.querySelectorAll("button[data-more]"), function(b){ b.onclick = function(){ var el = $(b.getAttribute("data-more")); el.classList.remove("cut"); b.remove(); }; });

  /* ── News: Naver Finance headlines through the relay, with the day's price reaction as on Finviz ── */
  function stamp(ep){ var d = kst(ep); return MON[d.getUTCMonth()] + "-" + ("0" + d.getUTCDate()).slice(-2) + "-" + String(d.getUTCFullYear()).slice(2); }
  function clock(ep){ var d = kst(ep); return ("0" + (d.getUTCHours() % 12 || 12)).slice(-2) + ":" + ("0" + d.getUTCMinutes()).slice(-2) + (d.getUTCHours() < 12 ? "AM" : "PM"); }
  var NEWS = null;
  fetch(RELAY + "/news?s=" + T + "&l=" + L).then(function(r){ if (!r.ok) throw 0; return r.json(); }).then(function(j){ NEWS = (j && j.items) || []; drawNews(); }).catch(function(){ drawNews(); });
  function reaction(ep){
    // the session the headline belongs to: same day if before the 15:30 close, else the next session
    if (!DAILY) return null;
    var d = kst(ep), key = ymd(ep), after = d.getUTCHours() * 60 + d.getUTCMinutes() > 930;
    for (var i = 1; i < DAILY.t.length; i++){
      var k = ymd(DAILY.t[i]);
      if (k > key || (k === key && !after)) return (DAILY.c[i] / DAILY.c[i - 1] - 1) * 100;
    }
    return null;
  }
  function drawNews(){
    var fil = QD.fil || [];
    if ($("filr")) $("filr").innerHTML = fil.slice(0, 22).map(function(f){ return '<tr><td class="d">' + MON[+f[0].slice(4, 6) - 1] + " " + (+f[0].slice(6, 8)) + '</td><td class="ell2"><a href="https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' + f[1] + '" target="_blank" rel="noopener" title="' + esc(f[2]) + '">' + esc(f[2]) + '</a></td></tr>'; }).join("") || '<tr><td class="d">-</td><td>No recent filings</td></tr>';
    var it = NEWS || [];
    if (!it.length && !fil.length) return;
    $("news").hidden = false;
    var last = "", seenDay = {};
    if (!it.length && $("nws").children.length) return;     // 뉴스가 없으면 페이지에 들어 있는 DART 공시 목록을 그대로 둠
    $("nws").innerHTML = it.map(function(x){
      var day = x.d ? stamp(x.d) : "", tm = x.d ? (day !== last ? day + " " : "") + clock(x.d) : "", first = !seenDay[day]; last = day; seenDay[day] = 1;
      var rc = first && x.d ? reaction(x.d) : null, badge = rc != null && Math.abs(rc) >= 3 ? '<span class="bg ' + (rc > 0 ? "u" : "d") + '">' + (rc > 0 ? "+" : "") + num(rc, 2) + '%</span>' : "";
      return '<tr><td class="t">' + tm + '</td><td><a href="' + esc(x.u) + '" target="_blank" rel="noopener nofollow" title="' + esc(x.ko || "") + '">' + esc(x.t) + '</a><span class="s">(' + esc(F.org(x.s)) + ')</span>' + badge + '</td></tr>';
    }).join("") || '<tr><td class="t"></td><td>No recent news</td></tr>';
    if (it.length > 44){ $("newsmore").hidden = false; $("newsmore").onclick = function(){ $("news").classList.remove("cut"); this.remove(); }; }
    // latest headline bar
    if (it[0] && it[0].d){
      var d = kst(it[0].d), today = kst(Date.now() / 1000), same = d.toISOString().slice(0, 10) === today.toISOString().slice(0, 10);
      var when = (same ? "Today" : MON[d.getUTCMonth()] + " " + d.getUTCDate()) + ", " + (d.getUTCHours() % 12 || 12) + ":" + ("0" + d.getUTCMinutes()).slice(-2) + " " + (d.getUTCHours() < 12 ? "AM" : "PM");
      $("why").innerHTML = '<div class="w"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M8 1l1.8 4.2L14 6l-3.2 2.8L11.6 13 8 10.8 4.4 13l.8-4.2L2 6l4.2-.8z"/></svg><span class="tm">' + when + '</span><span><a href="' + esc(it[0].u) + '" target="_blank" rel="noopener nofollow">' + esc(it[0].t) + '</a><span class="src">(' + esc(F.org(it[0].s)) + ')</span></span></div>';
      $("why").hidden = false;
    }
  }

  /* ── Interactive price chart: drag to pan, wheel or buttons to zoom, crosshair legend ── */
  var pane = $("pane"), cv = $("cv"), leg = $("cleg"), cache = {}, view = "d", D = null, S0 = 0, N = 0, MA = {}, HOV = null, kind = "c", timer = null;
  var SMA = [[20, "#b65fa3"], [50, "#e8892c"], [200, "#a8915e"]];
  function get(src){
    var fresh = cache[src] && (Date.now() - cache[src].at < (src === "1d" ? 55e3 : 600e3));
    if (fresh) return Promise.resolve(cache[src].d);
    return fetch(CHART_API + "?s=" + encodeURIComponent(B.sym) + "&r=" + src).then(function(r){ if (!r.ok) throw r.status; return r.json(); }).then(function(d){
      if (!d || !d.t || d.t.length < 2) throw 0; cache[src] = {d: d, at: Date.now()}; return d;
    });
  }
  function group(d, keyf){
    var o = {t: [], o: [], h: [], l: [], c: [], v: []}, key = null;
    for (var i = 0; i < d.t.length; i++){
      var k = keyf(kst(d.t[i]));
      if (k !== key){ key = k; o.t.push(d.t[i]); o.o.push(d.o[i]); o.h.push(d.h[i]); o.l.push(d.l[i]); o.c.push(d.c[i]); o.v.push(d.v[i]); continue; }
      var n = o.t.length - 1; o.h[n] = Math.max(o.h[n], d.h[i]); o.l[n] = Math.min(o.l[n], d.l[i]); o.c[n] = d.c[i]; o.v[n] += d.v[i];
    }
    return o;
  }
  // the relay serves 2 years of daily bars and 10 years of weekly bars; monthly bars are built from the weekly ones
  var VIEWS = {i: ["1d", null, 78], d: ["2y", null, 200], w: ["10y", null, 200], m: ["10y", function(d){ return d.getUTCFullYear() * 12 + d.getUTCMonth(); }, 120]};
  function show(v){
    view = v; clearTimeout(timer);
    [].forEach.call(document.querySelectorAll(".ch .tf"), function(b){ b.classList.toggle("on", b.getAttribute("data-v") === v); });
    var spec = VIEWS[v];
    get(spec[0]).then(function(d){
      if (view !== v) return;
      if (spec[0] === "2y") DAILY = d;
      D = spec[1] ? group(d, spec[1]) : d; D.prev = d.prev;
      MA = {};
      if (v !== "i") SMA.forEach(function(m){ var p = m[0], out = [], s = 0; for (var i = 0; i < D.c.length; i++){ s += D.c[i]; if (i >= p) s -= D.c[i - p]; out.push(i >= p - 1 ? s / p : null); } MA[p] = out; });
      N = Math.min(D.c.length, spec[2]); S0 = D.c.length - N; paint();
      if (v === "d"){ chartEvents(); drawNews(); insiderChart(); }
      if (v === "i"){ var k = kst(Date.now() / 1000), mi = k.getUTCHours() * 60 + k.getUTCMinutes(), w = k.getUTCDay(); if (w >= 1 && w <= 5 && mi >= 540 && mi <= 935) timer = setTimeout(function(){ show("i"); }, 60e3); }
    }).catch(function(){ if (!D){ pane.insertAdjacentHTML("beforeend", '<div class="msg">Chart unavailable</div>'); } });
  }
  var EV = [];
  function chartEvents(){
    EV = [];
    (QD.ed || []).forEach(function(d){ EV.push([d, "E", "#e8892c"]); });
    (QD.rt || []).forEach(function(x){ if (x[1] === "up" || x[1] === "down") EV.push([x[0].replace(/-/g, ""), "R", x[1] === "up" ? "#00a449" : "#d62f36"]); });
    if (D) paint();
  }
  function paint(){
    if (!D) return;
    var c = canvas(cv), g = c.g, W = c.W, H = c.H, n = D.c.length;
    S0 = Math.max(0, Math.min(S0, n - 2)); N = Math.max(10, Math.min(N, n - S0 + 0)); if (S0 + N > n) S0 = Math.max(0, n - N);
    var a = Math.floor(S0), b = Math.min(n, Math.ceil(S0 + N));
    var R = W - 52, Lx = 34, Tp = 52, Bt = H - 22, VH = Math.round((Bt - Tp) * .18);
    var lo = Infinity, hi = -Infinity, vmax = 1;
    for (var i = a; i < b; i++){ lo = Math.min(lo, D.l[i]); hi = Math.max(hi, D.h[i]); vmax = Math.max(vmax, D.v[i] || 0); Object.keys(MA).forEach(function(k){ var x = MA[k][i]; if (x != null){ lo = Math.min(lo, x); hi = Math.max(hi, x); } }); }
    if (view === "i" && D.prev){ lo = Math.min(lo, D.prev); hi = Math.max(hi, D.prev); }
    var span = (hi - lo) || hi * .01 || 1; lo -= span * .05; hi += span * .05; span = hi - lo;
    var cw = (R - Lx) / N, X = function(i){ return Lx + (i - S0 + .5) * cw; }, Y = function(p){ return Tp + (hi - p) / (hi - lo) * (Bt - Tp); };
    g.font = FONT(400, 10); g.textBaseline = "middle";
    var step = nice(span, 7);
    for (var k = Math.ceil(lo / step) * step; k <= hi; k += step){ var yy = Math.round(Y(k)) + .5; g.strokeStyle = "rgba(124,130,152,.12)"; g.beginPath(); g.moveTo(Lx, yy); g.lineTo(R, yy); g.stroke(); g.fillStyle = "#a3a8b9"; g.textAlign = "left"; g.fillText(num(k, step < 1 ? 2 : 0), R + 6, yy); }
    // volume overlay with its own left axis
    var vy = function(v){ return Bt - v / vmax * VH; };
    g.textAlign = "right"; g.fillStyle = "#676f85"; [vmax / 2, vmax].forEach(function(v){ g.fillText(F.vol(v), Lx - 4, vy(v)); });
    var bw = Math.max(1, cw * .62);
    for (var i2 = a; i2 < b; i2++){
      var up = D.c[i2] >= D.o[i2], col = up ? "#34c062" : "#fb5057", x = X(i2);
      g.fillStyle = up ? "rgba(52,192,98,.35)" : "rgba(251,80,87,.35)"; g.fillRect(x - bw / 2, vy(D.v[i2] || 0), bw, Bt - vy(D.v[i2] || 0));
      if (kind === "c"){
        g.strokeStyle = col; g.beginPath(); g.moveTo(Math.round(x) + .5, Y(D.h[i2])); g.lineTo(Math.round(x) + .5, Y(D.l[i2])); g.stroke();
        var y1 = Y(Math.max(D.o[i2], D.c[i2])), y2 = Y(Math.min(D.o[i2], D.c[i2])); g.fillStyle = col; g.fillRect(x - bw / 2, y1, bw, Math.max(1, y2 - y1));
      }
    }
    if (kind === "l"){ g.strokeStyle = "#57aefb"; g.lineWidth = 1.5; g.beginPath(); for (var j = a; j < b; j++){ if (j === a) g.moveTo(X(j), Y(D.c[j])); else g.lineTo(X(j), Y(D.c[j])); } g.stroke(); g.lineWidth = 1; }
    if (view === "i" && D.prev){ g.strokeStyle = "rgba(251,80,87,.7)"; g.setLineDash([2, 2]); g.beginPath(); g.moveTo(Lx, Y(D.prev)); g.lineTo(R, Y(D.prev)); g.stroke(); g.setLineDash([]); }
    SMA.forEach(function(m){ var s = MA[m[0]]; if (!s) return; g.strokeStyle = m[1]; g.lineWidth = 1.2; g.beginPath(); var pen = false; for (var i = a; i < b; i++){ var v = s[i]; if (v == null){ pen = false; continue; } if (pen) g.lineTo(X(i), Y(v)); else { g.moveTo(X(i), Y(v)); pen = true; } } g.stroke(); g.lineWidth = 1; });
    // events: earnings (E) and rating changes (R) on the time axis
    if (view === "d" && EV.length){
      var idx = {}; for (var e = a; e < b; e++) idx[ymd(D.t[e])] = e;
      EV.forEach(function(ev){ var key = +ev[0], ii = idx[key]; if (ii == null){ for (var dd = 1; dd < 4 && ii == null; dd++) ii = idx[key + dd]; } if (ii == null) return;
        g.fillStyle = ev[2]; g.beginPath(); g.arc(X(ii), Bt - 8, 6, 0, Math.PI * 2); g.fill(); g.fillStyle = "#fff"; g.font = FONT(700, 8); g.textAlign = "center"; g.fillText(ev[1], X(ii), Bt - 8); g.font = FONT(400, 10); });
    }
    // time axis
    g.fillStyle = "#a3a8b9"; g.textAlign = "center"; var lastLab = "", lastX = -99;
    for (var t = a; t < b; t++){
      var dt = kst(D.t[t]), lab;
      if (view === "i") lab = dt.getUTCMinutes() === 0 ? (dt.getUTCHours() % 12 || 12) + (dt.getUTCHours() < 12 ? "AM" : "PM") : "";
      else if (view === "d") lab = N > 400 ? String(dt.getUTCFullYear()) : MON[dt.getUTCMonth()];
      else lab = String(dt.getUTCFullYear());
      if (lab && lab !== lastLab){ if (lastLab !== "" && X(t) - lastX > 34){ g.fillText(lab, X(t), H - 9); lastX = X(t); } lastLab = lab; }
    }
    // last price tag
    var lp = D.c[n - 1];
    if (n - 1 >= a && n - 1 < b){ var ly = Y(lp); g.fillStyle = "#ffd500"; g.fillRect(R + 2, ly - 7, W - R - 3, 14); g.fillStyle = "#000"; g.textAlign = "left"; g.font = FONT(500, 10); g.fillText(num(lp, lp < 1000 ? 2 : 0), R + 4, ly); }
    if (HOV != null && HOV >= a && HOV < b){ g.strokeStyle = "rgba(243,243,245,.35)"; g.setLineDash([3, 3]); g.beginPath(); g.moveTo(Math.round(X(HOV)) + .5, Tp - 6); g.lineTo(Math.round(X(HOV)) + .5, Bt); g.stroke(); g.setLineDash([]); }
    legend(HOV != null && HOV >= a && HOV < b ? HOV : Math.min(n, b) - 1);
    paint._x = X; paint._cw = cw; paint._L = Lx;
  }
  function legend(i){
    var dt = kst(D.t[i]), when = MON[dt.getUTCMonth()] + " " + dt.getUTCDate() + (view === "i" ? " " + ("0" + dt.getUTCHours()).slice(-2) + ":" + ("0" + dt.getUTCMinutes()).slice(-2) : " " + String(dt.getUTCFullYear()).slice(2));
    var h = '<span>' + when + '</span> O<b>' + num(D.o[i]) + '</b>H<b>' + num(D.h[i]) + '</b>L<b>' + num(D.l[i]) + '</b>C<b class="' + cls(D.c[i] - D.o[i]) + '">' + num(D.c[i]) + '</b>Vol<b>' + F.vol(D.v[i]) + '</b>';
    SMA.forEach(function(m){ var s = MA[m[0]]; if (s && s[i] != null) h += '<span class="s" style="color:' + m[1] + '">SMA ' + m[0] + ' ' + num(s[i], s[i] < 1000 ? 2 : 0) + '</span>'; });
    leg.innerHTML = h;
  }
  if (pane){
    var drag = null;
    pane.addEventListener("mousedown", function(e){ if (e.target.closest(".zm")) return; drag = {x: e.clientX, s: S0}; pane.classList.add("drag"); });
    window.addEventListener("mouseup", function(){ drag = null; pane.classList.remove("drag"); });
    pane.addEventListener("mousemove", function(e){
      if (!D) return; var r = cv.getBoundingClientRect();
      if (drag){ S0 = drag.s - (e.clientX - drag.x) / paint._cw; HOV = null; paint(); return; }
      HOV = Math.floor(S0 + (e.clientX - r.left - paint._L) / paint._cw); paint();
    });
    pane.addEventListener("mouseleave", function(){ HOV = null; paint(); });
    function zoom(f, cx){ if (!D) return; var r = cv.getBoundingClientRect(), at = cx == null ? .5 : (cx - r.left - paint._L) / (r.width - paint._L - 52), pivot = S0 + N * at;
      N = Math.max(15, Math.min(D.c.length, N * f)); S0 = pivot - N * at; paint(); }
    pane.addEventListener("wheel", function(e){ e.preventDefault(); zoom(e.deltaY > 0 ? 1.15 : 1 / 1.15, e.clientX); }, {passive: false});
    [].forEach.call(pane.querySelectorAll(".zm button"), function(b){ b.onclick = function(){ zoom(b.getAttribute("data-z") === "1" ? 1 / 1.4 : 1.4); }; });
    // touch: one finger pans
    var tch = null;
    pane.addEventListener("touchstart", function(e){ if (e.touches.length === 1) tch = {x: e.touches[0].clientX, s: S0}; }, {passive: true});
    pane.addEventListener("touchmove", function(e){ if (tch && e.touches.length === 1){ S0 = tch.s - (e.touches[0].clientX - tch.x) / paint._cw; paint(); } }, {passive: true});
    pane.addEventListener("touchend", function(){ tch = null; });
    [].forEach.call(document.querySelectorAll(".ch .tf"), function(b){ b.onclick = function(){ show(b.getAttribute("data-v")); }; });
    $("ctype").onclick = function(){ kind = kind === "c" ? "l" : "c"; this.textContent = kind === "c" ? "Candle" : "Line"; paint(); };
    $("creset").onclick = function(){ show(view); };
    show("d");
    var rt; window.addEventListener("resize", function(){ clearTimeout(rt); rt = setTimeout(function(){ paint(); finBars(); sankey(); insiderChart(); }, 150); });
  }

  /* ── Fundamental bar charts: EPS, sales, shares outstanding (DART) ── */
  var FA = "y";
  function finBars(){
    var box = $("fa"); if (!box || !ST) { if (box) box.hidden = true; return; }
    var P = (FA === "y" ? ST.y.slice().reverse().concat(ST.ttm ? [ST.ttm] : []) : ST.q.slice().reverse());
    var spec = {eps: ["EPS (KRW)", "#2f91ef", function(p){ return p.v.eps; }, 0], rev: ["Sales (KRW bn)", "#8f6ef0", function(p){ return p.v.rev == null ? null : p.v.rev / 1e9; }, 1], shs: ["Shares Outstanding (mln)", "#22b3c2", function(p){ return p.shs == null ? null : p.shs / 1e6; }, 2]};
    [].forEach.call(box.querySelectorAll("canvas"), function(cv){
      var f = cv.getAttribute("data-f"), s = spec[f], c = canvas(cv), g = c.g, W = c.W, H = c.H;
      var vals = P.map(s[2]), have = vals.filter(function(v){ return v != null; });
      g.font = FONT(500, 11); g.fillStyle = "#c3c6d0"; g.textAlign = "left"; g.textBaseline = "alphabetic"; g.fillText(s[0], 8, 13);
      if (!have.length){ g.fillStyle = "#676f85"; g.font = FONT(400, 11); g.fillText("No data", 8, 40); return; }
      var hi = Math.max.apply(null, have.concat([0])), lo = Math.min.apply(null, have.concat([0])), step = nice((hi - lo) || 1, 5);
      hi = Math.ceil(hi / step) * step; lo = Math.floor(lo / step) * step; if (hi === lo) hi = lo + step;
      var L0 = 8, R = W - 40, Tp = 22, Bt = H - 16, Y = function(v){ return Tp + (hi - v) / (hi - lo) * (Bt - Tp); };
      g.font = FONT(400, 9); g.fillStyle = "#a3a8b9"; g.strokeStyle = "rgba(124,130,152,.15)";
      for (var v = lo; v <= hi + step / 2; v += step){ var yy = Math.round(Y(v)) + .5; g.beginPath(); g.moveTo(L0, yy); g.lineTo(R, yy); g.stroke(); g.textAlign = "left"; g.fillText(num(v, step < 1 ? 1 : 0), R + 5, yy + 3); }
      var nb = P.length, gw = (R - L0) / nb, bw = Math.min(36, gw * .8);
      P.forEach(function(p, i){
        var v2 = vals[i], cx = L0 + gw * (i + .5);
        g.fillStyle = "#a3a8b9"; g.textAlign = "center"; g.font = FONT(400, 9); g.fillText(p.p.replace(/^FY /, ""), cx, H - 4);
        if (v2 == null) return;
        var y0 = Y(Math.max(v2, 0)), h = Math.max(1, Math.abs(Y(v2) - Y(0))), ttm = p.p === "TTM";
        if (ttm){ g.strokeStyle = s[1]; g.lineWidth = 1.5; g.strokeRect(cx - bw / 2 + .75, y0 + .75, bw - 1.5, h - 1.5); g.lineWidth = 1; }
        else { g.fillStyle = v2 < 0 ? "#fb5057" : s[1]; g.fillRect(cx - bw / 2, y0, bw, h); }
        var lab = num(v2, Math.abs(v2) < 100 ? (s[3] ? 1 : 0) : 0); g.font = FONT(600, 9);
        if (g.measureText(lab).width < bw + 8){ g.fillStyle = "#fff"; g.fillText(lab, cx, v2 >= 0 ? Math.max(Tp + 9, y0 + (h > 14 ? 11 : -3)) : y0 + h + 10); }
      });
    });
  }
  [].forEach.call(document.querySelectorAll('.seg[data-g="fa"] button'), function(b){ b.onclick = function(){ FA = b.getAttribute("data-v"); b.parentNode.querySelectorAll("button").forEach(function(x){ x.classList.toggle("on", x === b); }); finBars(); }; });
  finBars();

  /* ── Statements: income statement, balance sheet, cash flow, as on the Finviz quote page ── */
  var ROWS = {
    is: [["Total Revenue","rev",1],["Cost of Goods Sold","cogs"],["Gross Profit","gp",1],["Selling, General and Administrative","sga"],["Research and Development","rnd"],["Operating Income","op",1],["Other Income","oth_inc"],["Other Expense","oth_exp"],["Finance Income","fin_inc"],["Finance Costs","fin_cost"],["Interest Expense","int_exp"],["Equity Method Income","assoc"],["Net Income Before Taxes","pbt",1],["Income Taxes","tax"],["Net Income","ni",1],["Net Income to Owners of the Parent","ni_own"],["EPS (Basic, KRW)","eps",0,"won"],["EPS (Diluted, KRW)","deps",0,"won"],["EBITDA","ebitda"],["Gross Margin","gm",2,"pct"],["Operating Margin","om",0,"pct"],["Net Margin","nmg",0,"pct"],["Shares Outstanding (mln)","shs",0,"mln"]],
    bs: [["Cash and Cash Equivalents","cash"],["Short-Term Investments","sti"],["Trade Receivables","recv"],["Inventories","inv"],["Total Current Assets","ca",1],["Property, Plant and Equipment","ppe"],["Intangible Assets","intang"],["Total Non-Current Assets","nca",1],["Total Assets","assets",1],["Trade Payables","pay"],["Short-Term Borrowings","std"],["Current Portion of Long-Term Debt","cltd"],["Total Current Liabilities","cl",1],["Bonds","bonds"],["Long-Term Borrowings","ltd"],["Total Non-Current Liabilities","ncl",1],["Total Liabilities","liab",1],["Share Capital","capstock"],["Retained Earnings","re"],["Treasury Stock","tsy"],["Equity to Owners of the Parent","eq_own"],["Non-Controlling Interests","nci"],["Total Equity","eq",1],["Total Debt","debt",2],["Net Debt","netdebt"],["Debt/Equity","de",0,"x"]],
    cf: [["Cash from Operating Activities","cfo",1],["Depreciation","dep"],["Amortization","amort"],["Capital Expenditures","capex"],["Purchase of Intangibles","capex_i"],["Cash from Investing Activities","cfi",1],["Dividends Paid","div_paid"],["Share Buybacks","buyback"],["Cash from Financing Activities","cff",1],["Free Cash Flow","fcf",2]]
  };
  var SEC = "is", DM = "v", TF = "y";
  function derived(p){
    var v = Object.assign({}, p.v), sum = function(ks){ var any = false, s = 0; ks.forEach(function(k){ if (v[k] != null){ any = true; s += v[k]; } }); return any ? s : null; };
    if (v.op != null && v.dep != null) v.ebitda = v.op + v.dep + (v.amort || 0);
    if (v.rev){ if (v.gp != null) v.gm = v.gp / v.rev * 100; if (v.op != null) v.om = v.op / v.rev * 100; if (v.ni != null) v.nmg = v.ni / v.rev * 100; }
    v.debt = sum(["std", "cltd", "bonds", "ltd"]); if (v.debt != null) v.netdebt = v.debt - (sum(["cash", "sti"]) || 0);
    if (v.debt != null && v.eq > 0) v.de = v.debt / v.eq;
    if (v.cfo != null) v.fcf = v.cfo - Math.abs(v.capex || 0);
    v.shs = p.shs;
    return v;
  }
  function fmtv(v, unit){ if (v == null || isNaN(v)) return "-"; if (unit === "pct") return num(v, 2); if (unit === "x") return num(v, 2); if (unit === "won") return num(v, 0); if (unit === "mln") return num(v / 1e6, 2); return num(v / 1e9, 2); }
  function spark(vals){
    var vs = vals.filter(function(x){ return x != null; }); if (vs.length < 2) return "";
    var mx = Math.max.apply(null, vs.map(Math.abs)) || 1, n = vals.length, bw = Math.max(2, Math.floor(32 / n) - 1);
    return '<svg width="32" height="16">' + vals.map(function(v, i){ if (v == null) return ""; var h = Math.max(1, Math.abs(v) / mx * 15); return '<rect class="' + (v < 0 ? "n" : "p") + '" x="' + i * (bw + 1) + '" y="' + (16 - h) + '" width="' + bw + '" height="' + h + '"/>'; }).join("") + '</svg>';
  }
  function statements(){
    var tb = $("stt"); if (!tb || !ST) return;
    var P = TF === "y" ? (ST.ttm && SEC !== "bs" ? [ST.ttm] : []).concat(ST.y) : ST.q, V = P.map(derived), lag = TF === "y" ? 1 : 4;
    var h = '<tr class="hd"><td class="n">Period</td><td class="sp"></td>' + P.map(function(p){ return '<td class="vv">' + p.p + '</td>'; }).join("") + '</tr>' +
      '<tr><td class="n">Period End Date</td><td class="sp"></td>' + P.map(function(p){ return '<td class="vv">' + (p.end || "-") + '</td>'; }).join("") + '</tr>';
    ROWS[SEC].forEach(function(r){
      var key = r[1], unit = r[3], raw = V.map(function(v){ return v[key]; });
      if (raw.every(function(x){ return x == null; })) return;
      var shown = raw.map(function(x, i){
        if (DM === "v" || unit === "pct") return x;
        var base = V[i + lag] ? V[i + lag][key] : null; if (P[i].p === "TTM") base = (ST.y[0] && ST.y[1]) ? null : null;
        if (x == null || base == null) return null;
        return DM === "g" ? x - base : (base ? (x - base) / Math.abs(base) * 100 : null);
      });
      var u = DM === "p" && unit !== "pct" ? "pct" : unit;
      h += '<tr class="' + (r[2] === 1 ? "k" : "") + '"><td class="n">' + r[0] + '</td><td class="sp">' + spark(raw.slice().reverse()) + '</td>' + shown.map(function(x){ return '<td class="vv' + (x != null && x < 0 ? " neg" : "") + '">' + fmtv(x, u) + '</td>'; }).join("") + '</tr>';
    });
    if (h.split("<tr").length <= 3) h += '<tr><td class="n">Not yet collected from DART for this company</td><td class="sp"></td>' + P.map(function(){ return '<td class="vv">-</td>'; }).join("") + '</tr>';
    tb.innerHTML = h;
  }
  [].forEach.call(document.querySelectorAll(".stc .lk a"), function(a){ a.onclick = function(e){ e.preventDefault(); SEC = a.getAttribute("data-s"); document.querySelectorAll(".stc .lk a").forEach(function(x){ x.classList.toggle("on", x === a); }); statements(); }; });
  // Data is the default; YoY Growth and YoY Growth % toggle on and off, as on Finviz
  [].forEach.call(document.querySelectorAll('.seg[data-g="dm"] button'), function(b){ b.onclick = function(){ DM = DM === b.getAttribute("data-v") ? "v" : b.getAttribute("data-v"); b.parentNode.querySelectorAll("button").forEach(function(x){ x.classList.toggle("on", x.getAttribute("data-v") === DM); }); statements(); }; });
  [].forEach.call(document.querySelectorAll('.seg[data-g="tf"] button'), function(b){ b.onclick = function(){ TF = b.getAttribute("data-v"); b.parentNode.querySelectorAll("button").forEach(function(x){ x.classList.toggle("on", x === b); }); statements(); }; });
  if ($("csv")) $("csv").onclick = function(){
    var rows = [].map.call($("stt").querySelectorAll("tr"), function(tr){ return [].filter.call(tr.children, function(td){ return !td.classList.contains("sp"); }).map(function(td){ var s = td.textContent.replace(/,/g, ""); return /[",]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }).join(","); });
    var a = document.createElement("a"); a.href = URL.createObjectURL(new Blob(["\ufeff" + rows.join("\n") + "\nvalues in KRW billion unless noted. Source: DART\n"], {type: "text/csv"})); a.download = T + "-" + SEC + "-" + TF + ".csv"; document.body.appendChild(a); a.click(); setTimeout(function(){ a.remove(); }, 3000);
  };
  statements();

  /* ── Revenue and expenses breakdown (Sankey), laid out as on Finviz:
        segments → Revenue → Gross Profit and Cost of Revenue (other income beside) → Net Income and Expenses → expense items.
        Every flow balances on the reported accounts; whatever the accounts do not split is one "Other, net" item. ── */
  var SKY = 0, SKM = "seg";
  function sankeyModel(v, seg){
    var nz = function(x){ return x != null && !isNaN(x) ? x : 0; }, pos = function(x){ return Math.max(0, nz(x)); }, neg = function(x){ return Math.max(0, -nz(x)); };
    var rev = v.rev, ni = v.ni; if (!rev || ni == null) return null;
    var cogs = v.cogs != null ? v.cogs : (v.gp != null ? rev - v.gp : null), gp = cogs != null ? rev - cogs : null;
    var cols = [[], [], [], [], []], links = [], N = {};
    var node = function(id, col, label, val, color, bold){ N[id] = {id: id, col: col, label: label, val: val, color: color, bold: bold, in: 0, out: 0}; cols[col].push(N[id]); };
    var link = function(a, b, val, color){ if (val > 0) links.push({a: a, b: b, val: val, color: color}); };
    var BLUE = "#2f91ef", GREEN = "#00a449", RED = "#fb5057";
    if (seg && seg.length){ seg.forEach(function(x, i){ node("s" + i, 0, x[0], x[1], BLUE); link("s" + i, "rev", x[1], "rgba(47,145,239,.3)"); }); }
    node("rev", 1, "Revenue", rev, BLUE, true);
    // other income items (shown beside gross profit, flowing into the result)
    var inc = [["oth", "Other Income", pos(v.oth_inc)], ["fin", "Finance Income", pos(v.fin_inc)], ["eqm", "Equity Method Income", pos(v.assoc)]].filter(function(x){ return x[2] > 0; });
    inc.forEach(function(x){ node(x[0], 2, x[1], x[2], GREEN); });
    var base;
    if (gp != null){ node("gp", 2, gp >= 0 ? "Gross Profit" : "Gross Loss", Math.abs(gp), gp >= 0 ? GREEN : RED, true); node("cogs", 2, "Cost of Revenue", cogs, RED); link("rev", "gp", pos(gp), "rgba(0,164,73,.3)"); link("rev", "cogs", cogs - neg(gp), "rgba(251,80,87,.3)"); base = gp; }
    else { node("gp", 2, "Revenue", rev, GREEN, true); link("rev", "gp", rev, "rgba(47,145,239,.3)"); base = rev; }
    // expense items; the residual keeps the flows equal to net income exactly
    var ex = [["sga", "Selling, General & Admin", pos(v.sga)], ["oex", "Other Expenses", pos(v.oth_exp)], ["fc", "Finance Costs", pos(v.fin_cost)], ["eql", "Equity Method Loss", neg(v.assoc)], ["tax", "Income Taxes", pos(v.tax)]];
    if (gp == null) ex.unshift(["opx", "Operating Expenses", pos(rev - nz(v.op))]), ex[1][2] = 0;
    var inflow = pos(base) + inc.reduce(function(a, x){ return a + x[2]; }, 0) + neg(ni), known = ex.reduce(function(a, x){ return a + x[2]; }, 0) + pos(ni) + neg(base);
    var resid = inflow - known;
    if (Math.abs(resid) > rev * 0.0005){ if (resid > 0) ex.push(["oth2", "Other, net", resid]); else { node("oin2", 2, "Other, net", -resid, GREEN); inc.push(["oin2", "Other, net", -resid]); } }
    ex = ex.filter(function(x){ return x[2] > 0; });
    var expTot = ex.reduce(function(a, x){ return a + x[2]; }, 0);
    if (ni >= 0) node("ni", 3, "Net Income", ni, GREEN, true); else node("nl", 2, "Net Loss", -ni, RED, true);
    node("exp", 3, "Expenses", expTot, RED, true);
    ex.forEach(function(x){ node(x[0], 4, x[1], x[2], RED); link("exp", x[0], x[2], "rgba(251,80,87,.3)"); });
    // into net income and expenses: gross profit first fills net income, the rest goes to expenses; other income and net loss go to expenses
    var gpPos = pos(base), toNI = Math.min(gpPos, pos(ni));
    link("gp", ni >= 0 ? "ni" : "exp", ni >= 0 ? toNI : 0, "rgba(0,164,73,.3)");
    link("gp", "exp", gpPos - toNI, "rgba(251,80,87,.3)");
    var restNI = pos(ni) - toNI;
    inc.forEach(function(x){ var t = Math.min(x[2], restNI); if (t > 0){ link(x[0], "ni", t, "rgba(0,164,73,.3)"); restNI -= t; } link(x[0], "exp", x[2] - t, "rgba(251,80,87,.3)"); });
    if (ni < 0) link("nl", "exp", -ni, "rgba(251,80,87,.3)");
    return {cols: cols.filter(function(c){ return c.length; }), links: links, N: N};
  }
  function sankey(){
    var cv = $("skc"); if (!cv || !ST || !ST.y.length) return;
    var hd = document.querySelector("#sk .hd");
    // revenue breakdown: DART business report segments or regions (checked against reported revenue), else the profile's segment shares
    var SRC = {seg: QD.dseg || QD.seg || null, reg: QD.dreg || null};
    if (!SRC.seg && SRC.reg) SKM = "reg";
    var prof = SRC[SKM];
    var years = ST.y.filter(function(p){ return p.v.rev && p.v.ni != null; });
    if (!years.length){ var c0 = canvas(cv); c0.g.fillStyle = "#676f85"; c0.g.font = FONT(400, 12); c0.g.fillText("Revenue and net income are not available yet.", 10, 20); return; }
    if (!hd.querySelector(".yrs")){
      var sel = $("sky"); if (sel) sel.parentNode.remove();
      hd.insertAdjacentHTML("beforeend", '<div class="rt">' + ((SRC.seg || SRC.reg) ? '<div class="seg skm"><p>Revenue by</p>' + (SRC.seg ? '<button type="button"' + (SKM === "seg" ? ' class="on"' : '') + ' data-m="seg">Segment</button>' : '') + (SRC.reg ? '<button type="button"' + (SKM === "reg" ? ' class="on"' : '') + ' data-m="reg">Regions</button>' : '') + '</div>' : '') + '<div class="seg yrs"><p>Fiscal Year</p>' + years.slice(0, 6).reverse().map(function(p, i, arr){ return '<button type="button" data-i="' + (arr.length - 1 - i) + '"' + (i === arr.length - 1 ? ' class="on"' : '') + '>' + p.p.replace("FY ", "") + '</button>'; }).join("") + '</div></div>');
      [].forEach.call(hd.querySelectorAll(".skm button"), function(b){ b.onclick = function(){ SKM = b.getAttribute("data-m"); hd.querySelectorAll(".skm button").forEach(function(x){ x.classList.toggle("on", x === b); }); sankey(); }; });
      [].forEach.call(hd.querySelectorAll(".yrs button"), function(b){ b.onclick = function(){ SKY = +b.getAttribute("data-i"); hd.querySelectorAll(".yrs button").forEach(function(x){ x.classList.toggle("on", x === b); }); sankey(); }; });
    }
    var P = years[SKY] || years[0], v = P.v, yr = P.p.replace("FY ", "");
    var seg = null;
    if (prof && prof.year === yr && prof.items && prof.items.length > 1) seg = prof.items.map(function(x){ return [x[0], v.rev * x[1] / 100]; });
    var m = sankeyModel(v, seg), c = canvas(cv), W = c.W, H = c.H;
    if (!m) return;
    var nc = m.cols.length, NW = 14, top = 40, bot = H - 10, gap = 34;
    var colX = m.cols.map(function(_, i){ return 12 + i * (W - 24 - NW) / (nc - 1); });
    var scale = Infinity;
    m.cols.forEach(function(col){ var tot = col.reduce(function(a, n){ return a + n.val; }, 0); scale = Math.min(scale, (bot - top - gap * (col.length - 1)) / (tot || 1)); });
    m.cols.forEach(function(col, ci){
      var y = top; col.forEach(function(n){ n.x = colX[ci]; n.y = y; n.h = Math.max(2, n.val * scale); n.ci = ci; y += n.h + gap; });
    });
    // links: stacked from the top of the source and of the target; each keeps its path for hovering
    m.links.forEach(function(l){
      var A = m.N[l.a], Bn = m.N[l.b], h = l.val * scale, y0 = A.y + A.out, y1 = Bn.y + Bn.in; A.out += h; Bn.in += h;
      var x0 = A.x + NW, x1 = Bn.x, mx = (x0 + x1) / 2, pth = new Path2D();
      pth.moveTo(x0, y0); pth.bezierCurveTo(mx, y0, mx, y1, x1, y1); pth.lineTo(x1, y1 + h); pth.bezierCurveTo(mx, y1 + h, mx, y0 + h, x0, y0 + h); pth.closePath();
      l.path = pth; l.rgb = (l.color.match(/\d+,\s*\d+,\s*\d+/) || ["124,130,152"])[0];
    });
    var fmt = function(x){ var a = Math.abs(x); return "\u20a9" + (a >= 1e12 ? num(x / 1e12, 2) + "T" : a >= 1e9 ? num(x / 1e9, 2) + "B" : num(x / 1e6, 2) + "M"); };
    // hover as on finviz.com: the node or flow under the mouse and everything it touches stay lit, the rest fades
    function draw(act){
      var g = c.g; g.clearRect(0, 0, W, H);
      var on = function(l){ return !act || (act.l ? act.l === l : (l.a === act.n.id || l.b === act.n.id)); };
      var lit = {}; if (act){ if (act.l){ lit[act.l.a] = lit[act.l.b] = 1; } else { lit[act.n.id] = 1; m.links.forEach(function(l){ if (l.a === act.n.id) lit[l.b] = 1; if (l.b === act.n.id) lit[l.a] = 1; }); } }
      m.links.forEach(function(l){ g.fillStyle = "rgba(" + l.rgb + "," + (!act ? .3 : on(l) ? .6 : .1) + ")"; g.fill(l.path); });
      Object.keys(m.N).forEach(function(k){
        var n = m.N[k], dim = act && !lit[k];
        g.globalAlpha = dim ? .35 : 1; g.fillStyle = n.color; g.fillRect(n.x, n.y, NW, n.h);
        var last = n.ci === nc - 1, first = n.ci === 0, lx = first ? n.x : last ? n.x + NW : n.x + NW / 2;
        g.textAlign = first ? "left" : last ? "right" : "center"; g.textBaseline = "alphabetic";
        g.font = FONT(n.bold ? 600 : 400, 13); g.fillStyle = dim ? "#676f85" : n.bold ? "#f3f3f5" : "#c3c6d0"; g.fillText(n.label, lx, n.y - 22);
        g.font = FONT(400, 13); g.fillStyle = dim ? "#676f85" : "#a3a8b9"; g.fillText(fmt(n.val), lx, n.y - 6);
        g.globalAlpha = 1;
      });
    }
    draw(null);
    var tip = document.getElementById("sktip");
    if (!tip){ tip = document.createElement("div"); tip.id = "sktip"; tip.className = "sktip"; document.body.appendChild(tip); }
    var MARGIN = {gp: "Gross Margin", ni: "Net Margin", nl: "Net Margin"};
    function tipFor(act, e){
      var n = act.n || m.N[act.l.b], val = act.l ? act.l.val : n.val, name = act.l ? m.N[act.l.a].label + " \u2192 " + m.N[act.l.b].label : n.label;
      var pctLabel = !act.l && MARGIN[n.id] ? MARGIN[n.id] : "% of Revenue", pv = (n.id === "nl" ? -val : val) / v.rev * 100;
      tip.innerHTML = '<p class="y">FY' + yr + '</p><p class="n">' + esc(name) + '</p><p class="v">' + fmt(val) + '</p>' + (n.id === "rev" && !act.l ? "" : '<div class="m"><span>' + pctLabel + '</span><b>' + num(pv, 1) + '%</b></div>');
      tip.style.display = "block";
      var tw = tip.offsetWidth, th = tip.offsetHeight, px = e.clientX + 16, py = e.clientY + 16;
      if (px + tw > window.innerWidth - 8) px = e.clientX - tw - 16; if (py + th > window.innerHeight - 8) py = e.clientY - th - 16;
      tip.style.left = px + "px"; tip.style.top = py + "px";
    }
    cv.onmousemove = function(e){
      var r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, act = null, g = c.g;
      Object.keys(m.N).some(function(k){ var n = m.N[k]; if (x >= n.x - 4 && x <= n.x + NW + 4 && y >= n.y - 30 && y <= n.y + n.h){ act = {n: n}; return true; } });
      if (!act){ var dpr = window.devicePixelRatio || 1;   // the path is drawn under the dpr scale, so test in device pixels
        for (var i = m.links.length - 1; i >= 0; i--){ if (g.isPointInPath(m.links[i].path, x * dpr, y * dpr)){ act = {l: m.links[i]}; break; } } }
      if (act){ cv.style.cursor = "pointer"; draw(act); tipFor(act, e); } else { cv.style.cursor = "default"; draw(null); tip.style.display = "none"; }
    };
    cv.onmouseleave = function(){ draw(null); tip.style.display = "none"; };
  }
  sankey();

  /* ── Insider buying volume: monthly purchases valued at the day's close, with the close price line ── */
  function insiderChart(){
    var cv = $("ivc"); if (!cv || !DAILY || !(QD.ins || []).length) return;
    var c = canvas(cv), g = c.g, W = c.W, H = c.H, d = DAILY, n = d.t.length, from = Math.max(0, n - 260);
    var close = {}; for (var i = from; i < n; i++) close[ymd(d.t[i])] = d.c[i];
    var keys = Object.keys(close).map(Number).sort();
    var mon = {}; QD.ins.forEach(function(x){ var k = +x[0]; if (k < keys[0]) return; var px = null; for (var j = 0; j < keys.length; j++){ if (keys[j] >= k){ px = close[keys[j]]; break; } } if (px == null) px = close[keys[keys.length - 1]]; var m = Math.floor(k / 100); mon[m] = (mon[m] || 0) + x[1] * px; });
    var L0 = 54, R = W - 64, Tp = 10, Bt = H - 22, lo = Infinity, hi = -Infinity;
    for (var a = from; a < n; a++){ lo = Math.min(lo, d.c[a]); hi = Math.max(hi, d.c[a]); }
    var vmax = Math.max.apply(null, Object.keys(mon).map(function(k){ return mon[k]; }).concat([1]));
    var X = function(i){ return L0 + (i - from) / (n - 1 - from) * (R - L0); }, Y = function(p){ return Tp + (hi - p) / ((hi - lo) || 1) * (Bt - Tp); }, VY = function(v){ return Bt - v / vmax * (Bt - Tp); };
    g.font = FONT(400, 9); g.fillStyle = "#a3a8b9"; g.strokeStyle = "rgba(124,130,152,.12)";
    for (var s = 0; s <= 4; s++){ var p = lo + (hi - lo) * s / 4, yy = Y(p); g.beginPath(); g.moveTo(L0, yy); g.lineTo(R, yy); g.stroke(); g.textAlign = "right"; g.fillText("\u20a9" + num(p), L0 - 6, yy + 3); g.textAlign = "left"; g.fillText(big(vmax * s / 4), R + 6, VY(vmax * s / 4) + 3); }
    var lastM = null;
    for (var t = from; t < n; t++){
      var dk = ymd(d.t[t]), m = Math.floor(dk / 100);
      if (m !== lastM){ g.fillStyle = "#a3a8b9"; g.textAlign = "center"; g.fillText(MON[m % 100 - 1], X(t), H - 6);
        if (mon[m]){ g.fillStyle = "#00a449"; var bh = Bt - VY(mon[m]); g.fillRect(X(t) - 4, VY(mon[m]), 8, bh); }
        lastM = m; }
    }
    g.strokeStyle = "#ffd500"; g.lineWidth = 1; g.beginPath(); for (var u = from; u < n; u++){ if (u === from) g.moveTo(X(u), Y(d.c[u])); else g.lineTo(X(u), Y(d.c[u])); } g.stroke();
    g.save(); g.translate(12, (Tp + Bt) / 2); g.rotate(-Math.PI / 2); g.textAlign = "center"; g.fillStyle = "#676f85"; g.fillText("Close Price", 0, 0); g.restore();
    g.save(); g.translate(W - 8, (Tp + Bt) / 2); g.rotate(Math.PI / 2); g.textAlign = "center"; g.fillStyle = "#676f85"; g.fillText("Insider buying, KRW (shares x close)", 0, 0); g.restore();
  }

  /* ── Section tabs follow the scroll position ── */
  var tabs = [].slice.call(document.querySelectorAll(".qtabs nav a"));
  function mark(){
    var y = window.scrollY + 140, cur = tabs[0];
    tabs.forEach(function(a){ var id = a.getAttribute("href").split("#")[1], el = document.getElementById(id); if (el && !el.hidden && el.getBoundingClientRect().top + window.scrollY <= y) cur = a; });
    tabs.forEach(function(a){ a.classList.toggle("on", a === cur); });
  }
  window.addEventListener("scroll", mark, {passive: true});

  /* Recent quotes for the home page (Finviz keeps the tickers you looked at) */
  try { var rq = JSON.parse(localStorage.getItem("ks_recent") || "[]").filter(function(x){ return x !== T; }); rq.unshift(T); localStorage.setItem("ks_recent", JSON.stringify(rq.slice(0, 12))); } catch(e){}
})();
