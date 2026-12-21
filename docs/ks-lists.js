/* Watchlist and Portfolio storage and quotes (shared by watchlist.html, portfolio.html and the quote pages).
   Saved in this browser (localStorage). Quotes from screener.json (stocks) and etf.json (ETFs), both daily or hourly. */
(function(){
  var KEYS = {wl: "ks_wl", pf: "ks_pf"};
  function get(k, d){ try { var v = JSON.parse(localStorage.getItem(KEYS[k]) || "null"); return v || d; } catch(e){ return d; } }
  function put(k, v){ try { localStorage.setItem(KEYS[k], JSON.stringify(v)); return true; } catch(e){ return false; } }
  // Plan limits, as on the pricing page. Only enforced once Elite can actually be bought.
  function elite(){ return !!(window.KS_AUTH && window.KS_AUTH.elite && window.KS_AUTH.elite()); }
  function selling(){ var c = window.KS_CFG || {}; return !!(c.paddleToken && c.api && c.paddleEnv === "production"); }
  function limits(){ var e = elite() || !selling(); return {lists: e ? 20 : 1, items: e ? 100 : 10}; }
  var Q = null, QP = null;
  function quotes(){
    if (Q) return Promise.resolve(Q);
    if (QP) return QP;
    var t = "?ts=" + Math.floor(Date.now() / 600000);
    var one = function(u, etf){ return fetch(u + t).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){
      if (!j) return [];
      var f = j.meta.fields;
      return j.rows.map(function(a){ var o = {}; for (var i = 0; i < f.length; i++) o[f[i]] = a[i]; o.etf = etf; if (etf){ o.mcap = o.aum; o.mcap_usd = o.aum_usd; o.x = "ETF"; if (!o.name) o.name = o.ko; } return o; });
    }).catch(function(){ return []; }); };
    QP = Promise.all([fetch("screener.json" + t).then(function(r){ return r.json(); }).catch(function(){ return null; }), one("etf.json", true)]).then(function(r){
      var m = {}, s = r[0], fx = s && s.meta && s.meta.fx;
      if (s){ var f = s.meta.fields; s.rows.forEach(function(a){ var o = {}; for (var i = 0; i < f.length; i++) o[f[i]] = a[i]; m[o.t] = o; }); }
      r[1].forEach(function(o){ if (!m[o.t]) m[o.t] = o; });
      Q = {map: m, fx: fx || (s && s.meta && s.meta.fx), asof: s && s.meta && (s.meta.updated || s.meta.asof)};
      return Q;
    });
    return QP;
  }
  // "005930, hynix, KODEX 200" → tickers, using the header search list
  function resolve(text, map){
    var out = [], bad = [];
    String(text || "").split(/[,\n;]+/).map(function(s){ return s.trim(); }).filter(Boolean).forEach(function(q){
      var up = q.toUpperCase();
      if (map[up]){ out.push(up); return; }
      var n = q.toLowerCase().replace(/[\s.,&()\-]/g, ""), best = null, score = 9;
      for (var t in map){ var r = map[t], en = String(r.name || "").toLowerCase().replace(/[\s.,&()\-]/g, ""), ko = String(r.ko || "").replace(/\s/g, "");
        var s = en === n || ko === q.replace(/\s/g, "") ? 0 : en.indexOf(n) === 0 || ko.indexOf(q.replace(/\s/g, "")) === 0 ? 1 : 9;
        if (s < score || (s === score && best && (r.mcap || 0) > (map[best].mcap || 0))){ if (s < 9){ score = s; best = t; } } }
      if (best) out.push(best); else bad.push(q);
    });
    return {ok: out, bad: bad};
  }
  window.KSL = {get: get, put: put, limits: limits, selling: selling, quotes: quotes, resolve: resolve};
})();
