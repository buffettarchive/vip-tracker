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

  // English names of Korean brokers and newspapers (Naver Finance shows them in Korean)
  var ORG = {"키움증권":"Kiwoom Securities","미래에셋증권":"Mirae Asset Securities","삼성증권":"Samsung Securities","NH투자증권":"NH Investment & Securities","한국투자증권":"Korea Investment & Securities",
    "KB증권":"KB Securities","신한투자증권":"Shinhan Securities","하나증권":"Hana Securities","대신증권":"Daishin Securities","메리츠증권":"Meritz Securities","유안타증권":"Yuanta Securities Korea",
    "교보증권":"Kyobo Securities","하이투자증권":"Hi Investment & Securities","LS증권":"LS Securities","이베스트투자증권":"eBest Investment & Securities","유진투자증권":"Eugene Investment & Securities",
    "DB금융투자":"DB Financial Investment","DB증권":"DB Securities","IBK투자증권":"IBK Securities","한화투자증권":"Hanwha Investment & Securities","SK증권":"SK Securities","현대차증권":"Hyundai Motor Securities",
    "신영증권":"Shinyoung Securities","BNK투자증권":"BNK Securities","상상인증권":"Sangsangin Securities","부국증권":"Bookook Securities","다올투자증권":"Daol Investment & Securities",
    "케이프투자증권":"Cape Investment & Securities","iM증권":"iM Securities","한양증권":"Hanyang Securities","리딩투자증권":"Leading Investment & Securities","흥국증권":"Heungkuk Securities",
    "한국IR협의회":"Korea IR Service","한국경제":"Korea Economic Daily","매일경제":"Maeil Business Newspaper","연합뉴스":"Yonhap News","연합인포맥스":"Yonhap Infomax","머니투데이":"Money Today",
    "이데일리":"eDaily","서울경제":"Seoul Economic Daily","파이낸셜뉴스":"Financial News","헤럴드경제":"Herald Business","아시아경제":"Asia Economy","조선비즈":"Chosun Biz","뉴스1":"News1",
    "뉴시스":"Newsis","한국경제TV":"Korea Economic TV","머니S":"Money S","비즈니스워치":"Business Watch","디지털타임스":"Digital Times","전자신문":"Electronic Times","매경이코노미":"Maekyung Economy",
    "조선일보":"Chosun Ilbo","중앙일보":"JoongAng Ilbo","동아일보":"Dong-A Ilbo","한겨레":"Hankyoreh","경향신문":"Kyunghyang Shinmun","이투데이":"Etoday","데일리안":"Dailian","블로터":"Bloter",
    "더벨":"The Bell","아이뉴스24":"iNews24","지디넷코리아":"ZDNet Korea","아주경제":"Aju Business Daily","노컷뉴스":"Nocut News","한국일보":"Hankook Ilbo","국민일보":"Kukmin Ilbo",
    "세계일보":"Segye Ilbo","서울신문":"Seoul Shinmun","문화일보":"Munhwa Ilbo","채널A":"Channel A","TV조선":"TV Chosun","이코노미스트":"Economist Korea","더구루":"The Guru","인베스트조선":"Invest Chosun",
    "더팩트":"The Fact","디지털데일리":"Digital Daily","한경비즈니스":"Hankyung Business","비즈워치":"BizWatch","코리아중앙데일리":"Korea JoongAng Daily","부산일보":"Busan Ilbo",
    "국제신문":"Kookje Shinmun","매일신문":"Maeil Shinmun","신동아":"Shin Dong-A","주간동아":"Weekly Donga","스포츠동아":"Sports Donga","kbc광주방송":"KBC Gwangju Broadcasting","주간조선":"Weekly Chosun",
    "조세일보":"Joseilbo","스포츠경향":"Sports Kyunghyang","데일리e스포츠":"Daily eSports","연합뉴스TV":"Yonhap News TV","대구MBC":"Daegu MBC","한겨레21":"Hankyoreh 21","오마이뉴스":"OhmyNews",
    "스포츠서울":"Sports Seoul","마이데일리":"MyDaily","스포츠조선":"Sports Chosun"};
  function org(n){ n = String(n || "").trim(); return KO ? n : ORG[n] || ORG[n.replace(/\s+/g, "")] || n; }


  // Copy Table: buttons with data-copy="CSS selector of a table" copy it as a Markdown table (pastes cleanly into Reddit, Discord, Notion, Sheets)
  document.addEventListener("click", function(e){
    var b = e.target.closest && e.target.closest("[data-copy]"); if (!b) return;
    var tb = document.querySelector(b.getAttribute("data-copy")); if (!tb) return;
    var rows = [].slice.call(tb.querySelectorAll("tr")).filter(function(r){ return r.offsetParent !== null; }).map(function(r){
      return [].slice.call(r.children).map(function(c){ return c.innerText.replace(/\s+/g, " ").replace(/\|/g, "/").trim(); }); }).filter(function(r){ return r.join("").length; });
    if (!rows.length) return;
    var n = Math.max.apply(null, rows.map(function(r){ return r.length; }));
    var line = function(r){ while (r.length < n) r.push(""); return "| " + r.join(" | ") + " |"; };
    var md = [line(rows[0]), "|" + Array(n + 1).join(" --- |")].concat(rows.slice(1).map(line)).join("\n") + "\n\n" + location.href.split("#")[0];
    var done = function(){ var t = b.textContent; b.textContent = KO ? "복사됨" : "Copied"; setTimeout(function(){ b.textContent = t; }, 1500); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(md).then(done, function(){});
    else { var ta = document.createElement("textarea"); ta.value = md; document.body.appendChild(ta); ta.select(); try { document.execCommand("copy"); done(); } catch (x) {} ta.remove(); }
  });

  // KRW / USD: statement tables (cells with data-k = value in won, header cell data-unit="krwb") switch between KRW billions and USD millions
  (function(){
    var cur = "KRW", fx = null, busy = false;
    try { cur = localStorage.getItem("ks_cur") === "USD" ? "USD" : "KRW"; } catch (x) {}
    var fmt = function(v){ return v.toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}); };
    window.KS_CUR = function(){ return cur; };
    function apply(){
      if (busy) return; busy = true;
      var usd = cur === "USD" && fx;
      [].forEach.call(document.querySelectorAll('[data-unit="krwb"]'), function(c){ c.textContent = usd ? "USD Millions" : "KRW Billions"; });
      [].forEach.call(document.querySelectorAll("td[data-k]"), function(c){ var k = c.getAttribute("data-k"); if (k === "" || isNaN(+k)) return; var v = usd ? +k / fx / 1e6 : +k / 1e9; var t = fmt(v); if (c.textContent !== t) c.textContent = t; });
      [].forEach.call(document.querySelectorAll("[data-cur]"), function(b){ b.innerHTML = '<span class="' + (cur === "KRW" ? "on" : "") + '">KRW</span><span class="' + (cur === "USD" ? "on" : "") + '">USD</span>'; });
      busy = false;
    }
    function getFx(cb){
      if (fx) return cb();
      fetch("/market.json").then(function(r){ return r.json(); }).then(function(m){ var q = m && m.quotes && m.quotes["USD/KRW"]; fx = q && (q.price || q.prev_close) || null; cb(); }).catch(function(){ cb(); });
    }
    document.addEventListener("click", function(e){
      var b = e.target.closest && e.target.closest("[data-cur]"); if (!b) return;
      cur = cur === "KRW" ? "USD" : "KRW";
      try { localStorage.setItem("ks_cur", cur); } catch (x) {}
      getFx(function(){ apply(); try { document.dispatchEvent(new CustomEvent("ks:cur", {detail: cur})); } catch (x) {} });
    });
    var go = function(){
      if (!document.querySelector("[data-cur]")) return;
      if (cur === "USD") getFx(apply); else apply();
      var t = null;
      new MutationObserver(function(){ if (busy || cur !== "USD") return; clearTimeout(t); t = setTimeout(apply, 50); }).observe(document.body, {childList: true, subtree: true});
    };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", go); else go();
  })();

  // Recently viewed quotes and the first watchlist, one row under the menu (saved in this browser, no sign in)
  (function(){
    var rd = function(k, d){ try { return JSON.parse(localStorage.getItem(k) || "null") || d; } catch (x) { return d; } };
    var b = document.body, t = b && b.getAttribute("data-t");
    var R = rd("ks_recent", []).filter(function(x){ return typeof x === "string" && /^[0-9A-Z]{6}$/.test(x); });   // stock.js keeps this list
    var W = rd("ks_wl", []), wt = (W[0] && W[0].t || []).map(function(x){ return x[0]; }).slice(0, 8);
    var rs = R.filter(function(x){ return x !== t; }).slice(0, 8);
    var nav = document.querySelector(".fv-nav");
    if (!nav || (!rs.length && !wt.length)) return;
    var a = function(x){ return '<a href="/stock/' + x + '/">' + x + "</a>"; };
    var d = document.createElement("div"); d.className = "fv-recent";
    d.innerHTML = '<div class="fv-rc">' + (rs.length ? "<b>" + (KO ? "최근 본 종목" : "Recent") + "</b>" + rs.map(a).join("") : "") +
      (wt.length ? '<b><a href="' + (KO ? "/ko/" : "/") + 'watchlist.html">' + (KO ? "관심종목" : "Watchlist") + "</a></b>" + wt.map(a).join("") : "") + "</div>";
    nav.parentNode.insertBefore(d, nav.nextSibling);
  })();

  // Compare: add any Korean stock to the peer table on a quote page (same columns, current values)
  (function(){
    var box = document.getElementById("compare"), q = document.getElementById("cmpq"), go = document.getElementById("cmpgo");
    if (!box || !q || !go) return;
    var M = null, P = null;
    var load = function(){ if (P) return P; P = fetch("/stock/q/cmp.json").then(function(r){ return r.json(); }).then(function(j){ var f = j.meta.fields; M = j.rows.map(function(a){ var o = {}; for (var i = 0; i < f.length; i++) o[f[i]] = a[i]; return o; }); }); return P; };
    var n2 = function(v){ return v == null || v <= 0 ? "-" : v.toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}); };
    var pn = function(v){ return v == null ? "-" : v.toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}) + "%"; };
    var cap = function(v){ return !v ? "-" : v >= 1e9 ? "$" + (v / 1e9).toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}) + "B" : "$" + Math.round(v / 1e6).toLocaleString("en-US") + "M"; };
    var add = function(){
      var s = q.value.trim(); if (!s) return;
      load().then(function(){
        var u = s.toUpperCase(), k = s.toLowerCase().replace(/[\s.,&()\-]/g, ""), best = null;
        M.forEach(function(r){
          var en = String(r.name || "").toLowerCase().replace(/[\s.,&()\-]/g, ""), ko = String(r.ko || "").replace(/\s/g, "");
          var sc = r.t === u || en === k || ko === s.replace(/\s/g, "") ? 0 : en.indexOf(k) === 0 || ko.indexOf(s.replace(/\s/g, "")) === 0 ? 1 : en.indexOf(k) >= 0 ? 2 : 9;
          if (sc < 9 && (!best || sc < best[0] || (sc === best[0] && (r.mcap || 0) > (best[1].mcap || 0)))) best = [sc, r];
        });
        if (!best) { q.value = ""; q.placeholder = KO ? "찾지 못함" : "Not found"; return; }
        var r = best[1], tb = box.querySelector("tbody");
        if (tb.querySelector('a[href="stock/' + r.t + '/"]')) { q.value = ""; return; }
        var sg = r.sg == null ? "-" : '<span class="' + (r.sg > 0 ? "up" : r.sg < 0 ? "dn" : "") + '">' + pn(r.sg) + "</span>";
        var tr = document.createElement("tr");
        tr.innerHTML = '<td><a href="stock/' + r.t + '/">' + r.t + '</a></td><td class="ell2">' + esc(r.name || "") + '</td><td class="r">' + cap(r.mcap_usd) + '</td><td class="r">' + n2(r.pe) + '</td><td class="r">' + n2(r.pb) + '</td><td class="r">' + pn(r.roe) + '</td><td class="r">' + pn(r.om) + '</td><td class="r">' + sg + '</td><td class="r">' + pn(r.dy) + "</td>";
        tb.appendChild(tr); q.value = "";
      });
    };
    go.onclick = add;
    q.addEventListener("keydown", function(e){ if (e.key === "Enter") add(); });
  })();
  window.FV = { org: org, KO: KO, T: T, esc: esc, vol: vol, pct: pct, spct: spct, price: price, cls: cls, stock: stock, kst: kst };
})();
