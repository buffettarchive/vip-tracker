/* koreanstocks shared script: market status, ticker search, number formats.
   Layout and behavior follow finviz.com (dark). */
(function(){
  var KO = document.documentElement.lang === "ko";
  var ROOT = "/";
  function T(en, ko){ return KO ? ko : en; }
  function esc(s){ return String(s == null ? "" : s).replace(/[&<>"']/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]; }); }

  // Numbers, as Finviz prints them
  function vol(v){ if (v == null || isNaN(v)) return "-"; v = +v; return v >= 1e9 ? (v/1e9).toFixed(2) + "B" : v >= 1e6 ? (v/1e6).toFixed(2) + "M" : v >= 1e3 ? (v/1e3).toFixed(2) + "K" : String(Math.round(v)); }
  function pct(v){ return v == null || isNaN(v) ? "-" : (+v).toFixed(2) + "%"; }
  function spct(v){ return v == null || isNaN(v) ? "-" : (v > 0 ? "+" : "") + (+v).toFixed(2) + "%"; }
  function price(v){ return v == null || isNaN(v) ? "-" : (+v).toLocaleString("en-US", {maximumFractionDigits: v < 1000 ? 2 : 0}); }
  function cls(v){ return v > 0 ? "up" : v < 0 ? "dn" : ""; }
  function stock(t){ return ROOT + "stock/" + t + "/"; }

  // Market status, Korea Exchange regular session 09:00 to 15:30 KST on weekdays
  function kst(){ var d = new Date(); return new Date(d.getTime() + (d.getTimezoneOffset() + 540) * 60000); }
  function status(){
    var el = document.getElementById("fv-status"); if (!el) return;
    var k = kst(), m = k.getHours() * 60 + k.getMinutes(), wd = k.getDay();
    var open = wd > 0 && wd < 6 && m >= 540 && m < 930;
    var MON = ["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"], DAY = ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"];
    var h = k.getHours() % 12 || 12, mm = ("0" + k.getMinutes()).slice(-2);
    var when = KO ? (k.getMonth() + 1) + "월 " + k.getDate() + "일 (" + "일월화수목금토".charAt(wd) + ") " + (k.getHours() < 12 ? "오전 " : "오후 ") + h + ":" + mm + " KST"
                  : DAY[wd] + " " + MON[k.getMonth()] + " " + k.getDate() + ", " + h + ":" + mm + " " + (k.getHours() < 12 ? "AM" : "PM") + " KST";
    el.innerHTML = '<span class="dot' + (open ? " open" : "") + '"></span><span>' + (open ? T("Market Open", "장중") : T("Market Closed", "장 마감")) + '</span><span class="sep"></span><span>' + when + '</span>';
  }
  status(); setInterval(status, 30000);

  // Ticker search: code, English name or Korean name
  var LIST = null, loading = null;
  function load(){
    if (LIST) return Promise.resolve(LIST);
    if (!loading) loading = fetch(ROOT + "stock/search.json").then(function(r){ return r.json(); }).then(function(d){ LIST = d; return d; }).catch(function(){ loading = null; return []; });
    return loading;
  }
  function norm(s){ return String(s || "").toLowerCase().replace(/[\s.,&()\-]/g, ""); }
  function find(q){
    q = q.trim(); if (!q || !LIST) return [];
    var n = norm(q), out = [];
    for (var i = 0; i < LIST.length; i++){
      var r = LIST[i], t = r[0], en = norm(r[1]), ko = norm(r[2]), s = -1;
      if (t === q) s = 0;
      else if (t.indexOf(n) === 0) s = 1;
      else if (en.indexOf(n) === 0 || ko.indexOf(n) === 0) s = 2;
      else if (en.indexOf(n) > 0 || ko.indexOf(n) > 0) s = 3;
      if (s >= 0) out.push([s, i, r]);
    }
    out.sort(function(a, b){ return a[0] - b[0] || a[1] - b[1]; });
    return out.slice(0, 10).map(function(x){ return x[2]; });
  }
  var box = document.querySelector(".fv-search");
  if (box){
    var inp = box.querySelector("input"), sr = box.querySelector(".fv-sr"), act = 0, res = [];
    function draw(){
      if (!inp.value.trim()){ sr.classList.remove("open"); return; }
      res = find(inp.value); act = 0;
      sr.innerHTML = res.length ? res.map(function(r, i){
        return '<a href="' + stock(r[0]) + '"' + (i === 0 ? ' class="on"' : '') + '><span class="t">' + r[0] + '</span><span class="n">' + esc(KO ? (r[2] || r[1]) : r[1]) + (KO ? "" : ' <span class="k">' + esc(r[2]) + '</span>') + '</span><span class="k">' + esc(r[3]) + '</span></a>';
      }).join("") : '<div class="empty">' + T("No matches", "검색 결과가 없습니다") + '</div>';
      sr.classList.add("open");
    }
    function mark(){ [].forEach.call(sr.querySelectorAll("a"), function(a, i){ a.classList.toggle("on", i === act); }); }
    inp.addEventListener("focus", function(){ load().then(draw); });
    inp.addEventListener("input", function(){ load().then(draw); });
    inp.addEventListener("keydown", function(e){
      if (e.key === "ArrowDown" && res.length){ act = (act + 1) % res.length; mark(); e.preventDefault(); }
      else if (e.key === "ArrowUp" && res.length){ act = (act - 1 + res.length) % res.length; mark(); e.preventDefault(); }
      else if (e.key === "Enter"){
        e.preventDefault();
        load().then(function(){ res = find(inp.value); if (res.length){ if (window.gtag) gtag("event", "search", {search_term: inp.value}); location.href = stock(res[Math.min(act, res.length - 1)][0]); } });
      } else if (e.key === "Escape"){ sr.classList.remove("open"); inp.blur(); }
    });
    document.addEventListener("click", function(e){ if (!box.contains(e.target)) sr.classList.remove("open"); });
    document.addEventListener("keydown", function(e){
      if (e.key === "/" && document.activeElement && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)){ e.preventDefault(); inp.focus(); }
    });
  }

  window.FV = { KO: KO, T: T, esc: esc, vol: vol, pct: pct, spct: spct, price: price, cls: cls, stock: stock, kst: kst };
})();
