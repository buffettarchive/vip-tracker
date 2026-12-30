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
    // 열 단위 파일(screener.c.json, etf.c.json)을 먼저, 없거나 깨지면 행 단위 파일
    var cols = function(j){ var C = j && j.cols; if (!C || !j.meta || C.length !== j.meta.fields.length) throw 0; var n = C.length ? C[0].length : 0, rows = new Array(n);
      for (var i = 0; i < n; i++){ var a = new Array(C.length); for (var k = 0; k < C.length; k++) a[k] = C[k][i]; rows[i] = a; } return {meta: j.meta, rows: rows}; };
    var get2 = function(u){ return fetch(u.replace(".json", ".c.json") + t).then(function(r){ if (!r.ok) throw 0; return r.json(); }).then(cols).catch(function(){ return fetch(u + t).then(function(r){ return r.ok ? r.json() : null; }); }); };
    var one = function(u, etf){ return get2(u).then(function(j){
      if (!j) return [];
      var f = j.meta.fields;
      return j.rows.map(function(a){ var o = {}; for (var i = 0; i < f.length; i++) o[f[i]] = a[i]; o.etf = etf; if (etf){ o.mcap = o.aum; o.mcap_usd = o.aum_usd; o.x = "ETF"; if (!o.name) o.name = o.ko; } return o; });
    }).catch(function(){ return []; }); };
    QP = Promise.all([get2("screener.json").catch(function(){ return null; }), one("etf.json", true)]).then(function(r){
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
  // Backup and restore: watchlists and portfolios live only in this browser, so a file keeps them across browsers and devices
  function backupUI(el){
    if (!el) return;
    var KO = document.documentElement.lang === "ko", T = function(e, k){ return KO ? k : e; };
    el.innerHTML = '<button type="button" class="bt" id="bkb" title="' + T("Download watchlists and portfolios as a file", "관심종목과 포트폴리오를 파일로 받기") + '">' + T("Back Up", "백업") + '</button>'
      + '<button type="button" class="bt" id="bkr">' + T("Restore", "복원") + '</button><input type="file" id="bkf" accept=".json,application/json" hidden><span class="msg" id="bkm"></span>';
    var m = function(t, ok){ var x = el.querySelector("#bkm"); x.textContent = t; x.className = "msg" + (ok ? " ok" : ""); };
    el.querySelector("#bkb").onclick = function(){
      var d = {app: "koreanstocks", v: 1, saved: new Date().toISOString(), wl: get("wl", []), pf: get("pf", [])};
      var a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(d, null, 1)], {type: "application/json"}));
      a.download = "koreanstocks-backup-" + d.saved.slice(0, 10) + ".json"; document.body.appendChild(a); a.click(); setTimeout(function(){ a.remove(); }, 3000);
    };
    el.querySelector("#bkr").onclick = function(){ el.querySelector("#bkf").click(); };
    el.querySelector("#bkf").onchange = function(){
      var f = this.files && this.files[0]; if (!f) return;
      var rd = new FileReader();
      rd.onload = function(){
        var d; try { d = JSON.parse(rd.result); } catch (e) { m(T("This file is not a koreanstocks backup.", "koreanstocks 백업 파일이 아닙니다.")); return; }
        var okList = function(x, k){ return Array.isArray(x) && x.every(function(l){ return l && typeof l === "object" && typeof l.n === "string" && Array.isArray(l[k]); }); };
        if (!d || d.app !== "koreanstocks" || !okList(d.wl || [], "t") || !okList(d.pf || [], "tx")){ m(T("This file is not a koreanstocks backup.", "koreanstocks 백업 파일이 아닙니다.")); return; }
        var nw = (d.wl || []).length, np = (d.pf || []).length;
        if (!confirm(T("Replace the watchlists and portfolios in this browser with the backup (" + nw + " watchlists, " + np + " portfolios)?", "이 브라우저의 관심종목과 포트폴리오를 백업 내용(관심종목 " + nw + "개, 포트폴리오 " + np + "개)으로 바꿀까요?"))) return;
        if (put("wl", d.wl || []) && put("pf", d.pf || [])) location.reload(); else m(T("Could not save in this browser.", "이 브라우저에 저장하지 못했습니다."));
      };
      rd.readAsText(f);
    };
  }
  window.KSL = {get: get, put: put, limits: limits, selling: selling, quotes: quotes, resolve: resolve, backupUI: backupUI};
})();
