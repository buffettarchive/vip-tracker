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
  // Korea Exchange market holidays (weekdays only). Verified dates only: KRX year-end closing Dec 31, 2026
  // and public holidays announced for 2027. First session of the year opens at 10:00 KST.
  var CLOSED = {"2026-12-31":1,"2027-01-01":1,"2027-02-08":1,"2027-02-09":1,"2027-03-01":1,"2027-05-03":1,"2027-05-05":1,"2027-07-19":1,"2027-09-14":1,"2027-09-15":1,"2027-09-16":1};
  var LATE = {"2027-01-04":600};
  function status(){
    var el = document.getElementById("fv-status"); if (!el) return;
    var k = kst(), m = k.getHours() * 60 + k.getMinutes(), wd = k.getDay();
    var ymd = k.getFullYear() + "-" + ("0" + (k.getMonth() + 1)).slice(-2) + "-" + ("0" + k.getDate()).slice(-2);
    var open = wd > 0 && wd < 6 && !CLOSED[ymd] && m >= (LATE[ymd] || 540) && m < 930;
    var MON = ["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"], DAY = ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"];
    var h = k.getHours() % 12 || 12, mm = ("0" + k.getMinutes()).slice(-2);
    var when = KO ? (k.getMonth() + 1) + "월 " + k.getDate() + "일 (" + "일월화수목금토".charAt(wd) + ") " + (k.getHours() < 12 ? "오전 " : "오후 ") + h + ":" + mm + " KST"
                  : DAY[wd] + " " + MON[k.getMonth()] + " " + k.getDate() + ", " + h + ":" + mm + " " + (k.getHours() < 12 ? "AM" : "PM") + " KST";
    el.innerHTML = '<span class="dot' + (open ? " open" : "") + '"></span><span>' + (open ? T("Market Open", "장중") : T("Market Closed", "장 마감")) + '</span><span class="sep"></span><span>' + when + '</span>';
  }
  status(); setInterval(status, 30000);

  // Ticker search: code, English name, Korean name, Korean initials (ㅅㅅㅈㅈ), common short names, plus stock lists
  var LIST = null, LISTS = [], loading = null;
  function load(){
    if (LIST) return Promise.resolve(LIST);
    if (!loading) loading = Promise.all([
      fetch(ROOT + "stock/search.json").then(function(r){ return r.json(); }),
      fetch(ROOT + "list/titles.json").then(function(r){ return r.ok ? r.json() : []; }).catch(function(){ return []; })
    ]).then(function(a){ LIST = a[0]; LISTS = a[1] || []; return LIST; }).catch(function(){ loading = null; return []; });
    return loading;
  }
  function norm(s){ return String(s || "").toLowerCase().replace(/[\s.,&()\-]/g, ""); }
  var CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ";
  function cho(s){ var o = ""; for (var i = 0; i < s.length; i++){ var c = s.charCodeAt(i) - 0xAC00; o += (c >= 0 && c < 11172) ? CHO[Math.floor(c / 588)] : s[i]; } return o; }
  // Short names people type (Korean market slang and English abbreviations)
  var ALIAS = {"삼전":"005930","하닉":"000660","하이닉스":"000660","삼바":"207940","엘엔솔":"373220","엘솔":"373220","lges":"373220","현차":"005380","기아차":"000270","셀트":"068270",
    "포스코":"005490","posco":"005490","네이버":"035420","카카오뱅크":"323410","카뱅":"323410","한화에어로":"012450","두산에너빌":"034020",
    "hmm":"011200","kepco":"015760","kbfg":"105560","shg":"055550"};
  function find(q){
    q = q.trim(); if (!q || !LIST) return [];
    var n = norm(q), isCho = /^[ㄱ-ㅎ]+$/.test(n), al = ALIAS[n], out = [];
    for (var i = 0; i < LIST.length; i++){
      var r = LIST[i], t = r[0], en = norm(r[1]), ko = norm(r[2]), s = -1;
      if (t === q.toUpperCase() || (al && t === al)) s = 0;
      else if (t.indexOf(n.toUpperCase()) === 0) s = 1;
      else if (isCho){ var c = cho(ko); if (c.indexOf(n) === 0) s = 2; else if (c.indexOf(n) > 0) s = 4; }
      else if (en.indexOf(n) === 0 || ko.indexOf(n) === 0) s = 2;
      else if ((" " + String(r[1]).toLowerCase()).indexOf(" " + q.toLowerCase()) >= 0) s = 3;
      else if (en.indexOf(n) > 0 || ko.indexOf(n) > 0) s = 4;
      if (s >= 0) out.push([s, i, r]);
    }
    out.sort(function(a, b){ return a[0] - b[0] || a[1] - b[1]; });
    return out.slice(0, 8).map(function(x){ return x[2]; });
  }
  function findLists(q){
    var w = q.trim().toLowerCase().split(/\s+/).filter(function(x){ return x.length > 1 && !/^(korean|korea|stocks?|etfs?|the|of|and)$/.test(x); });
    if (!w.length) return [];
    return LISTS.filter(function(l){ var t = l[1].toLowerCase(); return w.every(function(x){ return t.indexOf(x.replace(/s$/, "")) >= 0; }); }).slice(0, 3);
  }
  var RSK = "ks_rs";
  function rsGet(){ try { var v = JSON.parse(localStorage.getItem(RSK) || "[]"); return Array.isArray(v) ? v.filter(function(x){ return typeof x === "string" && /^[0-9A-Z]{6}$/.test(x); }) : []; } catch (e){ return []; } }
  function rsAdd(t){ try { var v = rsGet().filter(function(x){ return x !== t; }); v.unshift(t); localStorage.setItem(RSK, JSON.stringify(v.slice(0, 8))); } catch (e){} }
  var box = document.querySelector(".fv-search");
  if (box){
    var inp = box.querySelector("input"), sr = box.querySelector(".fv-sr"), act = 0, items = [];
    inp.setAttribute("autocomplete", "off"); inp.setAttribute("role", "combobox"); inp.setAttribute("aria-autocomplete", "list"); inp.setAttribute("aria-expanded", "false");
    sr.setAttribute("role", "listbox");
    var byT = function(t){ for (var i = 0; i < LIST.length; i++) if (LIST[i][0] === t) return LIST[i]; return null; };
    var row = function(r){ return '<span class="t">' + r[0] + '</span><span class="n">' + esc(KO ? (r[2] || r[1]) : r[1]) + (KO ? "" : ' <span class="k">' + esc(r[2]) + '</span>') + '</span><span class="k">' + esc(r[3]) + '</span>'; };
    function open(on){ sr.classList.toggle("open", on); inp.setAttribute("aria-expanded", on ? "true" : "false"); }
    function draw(){
      var q = inp.value.trim(), h = "";
      items = [];
      if (!q){
        var rs = rsGet().map(byT).filter(Boolean).slice(0, 6);
        if (!rs.length){ open(false); return; }
        h = '<div class="hd">' + T("Recent searches", "최근 검색") + '<button type="button" class="clr">' + T("Clear", "지우기") + '</button></div>';
        rs.forEach(function(r){ items.push({href: stock(r[0]), t: r[0]}); h += '<a href="' + stock(r[0]) + '" data-t="' + r[0] + '">' + row(r) + '</a>'; });
      } else {
        var ls = findLists(q), res = find(q).slice(0, ls.length ? 6 : 8);
        res.forEach(function(r){ items.push({href: stock(r[0]), t: r[0]}); h += '<a href="' + stock(r[0]) + '" data-t="' + r[0] + '">' + row(r) + '</a>'; });
        if (ls.length){
          h += '<div class="hd">' + T("Stock lists", "종목 목록") + '</div>';
          ls.forEach(function(l){ items.push({href: ROOT + "list/" + l[0] + "/"}); h += '<a class="ls" href="' + ROOT + "list/" + l[0] + '/"><span class="t">' + T("List", "목록") + '</span><span class="n">' + esc(l[1]) + '</span><span class="k">' + l[2] + '</span></a>'; });
        }
        if (!items.length) h = '<div class="empty">' + T("No matches for ", "검색 결과 없음: ") + '<b>' + esc(q) + '</b>. ' + T("Try a 6-digit code, an English or Korean name, or ", "6자리 코드, 영문이나 한글 이름으로 찾거나 ") + '<a href="' + ROOT + (KO ? "ko/" : "") + 'screener.html">' + T("open the screener", "스크리너에서 찾아 보세요") + '</a>.</div>';
      }
      sr.innerHTML = h; act = 0; mark(); open(true);
      var c = sr.querySelector(".clr"); if (c) c.addEventListener("mousedown", function(e){ e.preventDefault(); try { localStorage.removeItem(RSK); } catch (x){} open(false); });
    }
    function mark(){ [].forEach.call(sr.querySelectorAll("a[href]:not(.empty a)"), function(a, i){ a.classList.toggle("on", i === act); a.setAttribute("role", "option"); a.setAttribute("aria-selected", i === act ? "true" : "false"); }); }
    function go(i){ var it = items[i]; if (!it) return; if (it.t) rsAdd(it.t); if (window.gtag) gtag("event", "search", {search_term: inp.value}); location.href = it.href; }
    sr.addEventListener("mouseover", function(e){ var a = e.target.closest && e.target.closest("a"); if (!a) return; var L = [].slice.call(sr.querySelectorAll("a[href]:not(.empty a)")), i = L.indexOf(a); if (i >= 0){ act = i; mark(); } });
    sr.addEventListener("click", function(e){ var a = e.target.closest && e.target.closest("a[data-t]"); if (a) rsAdd(a.getAttribute("data-t")); });
    inp.addEventListener("focus", function(){ load().then(draw); });
    inp.addEventListener("input", function(){ load().then(draw); });
    inp.addEventListener("keydown", function(e){
      if (e.isComposing || e.keyCode === 229) return;          // 한글 입력 중의 Enter, 방향키는 입력기 몫
      var n = items.length;
      if (e.key === "ArrowDown"){ if (!sr.classList.contains("open")) { load().then(draw); } else if (n){ act = (act + 1) % n; mark(); } e.preventDefault(); }
      else if (e.key === "ArrowUp" && n){ act = (act - 1 + n) % n; mark(); e.preventDefault(); }
      else if (e.key === "Enter"){ e.preventDefault(); load().then(function(){ if (!sr.classList.contains("open")) draw(); go(Math.min(act, items.length - 1)); }); }
      else if (e.key === "Escape"){ if (sr.classList.contains("open")) open(false); else { inp.value = ""; inp.blur(); } }
    });
    document.addEventListener("click", function(e){ if (!box.contains(e.target)) open(false); });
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
    var qc = (location.search.match(/[?&]cur=(usd|krw)\b/i) || [])[1];      // 공유 주소의 통화(?cur=usd)가 이 화면에서는 우선 (저장된 설정은 그대로)
    if (qc) cur = qc.toUpperCase();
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

  // 한국어판에서 같은 사이트 링크가 영문판으로 빠지지 않게 (페이지들이 base href="/"라 "screener.html?s=gain" 같은 상대 주소가 영문판을 가리킴).
  // 한국어판이 있는 화면만 /ko/로 바꾸고, 머리말의 English 전환 링크는 그대로
  if (KO) (function(){
    var KOP = {"": 1, "index.html": 1, "account.html": 1, "calendar.html": 1, "charts.html": 1, "dashboard.html": 1, "etf.html": 1, "exports.html": 1, "groups.html": 1, "guru.html": 1,
      "insider.html": 1, "map.html": 1, "news.html": 1, "portfolio.html": 1, "pricing.html": 1, "screener.html": 1, "vip.html": 1, "watchlist.html": 1, "compare/": 1};
    function fix(a){
      if (!a || !a.getAttribute || a.closest(".fv-lang") || a.target === "_blank") return;
      var raw = a.getAttribute("href"); if (!raw || raw.charAt(0) === "#" || /^[a-z]+:/i.test(raw)) return;
      var u; try { u = new URL(a.href, location.href); } catch (e) { return; }
      if (u.origin !== location.origin || u.pathname.indexOf("/ko/") === 0) return;
      var name = u.pathname.replace(/^\//, "");
      if (!KOP[name]) return;
      a.setAttribute("href", "/ko/" + name + u.search + u.hash);
    }
    var on = function(e){ var a = e.target && e.target.closest && e.target.closest("a[href]"); if (a) fix(a); };
    ["pointerdown", "focusin", "click", "auxclick"].forEach(function(ev){ document.addEventListener(ev, on, true); });
  })();

  // Quote page Watchlist button: add or remove in place (first watchlist, this browser) instead of leaving the page.
  // Falls back to the watchlist page when the list is full under the plan limits
  (function(){
    var a = document.querySelector('a.btn[href*="watchlist.html?add="]'); if (!a) return;
    var t = (a.getAttribute("href").match(/add=([0-9A-Z]{6})/) || [])[1]; if (!t) return;
    var rd = function(){ try { var v = JSON.parse(localStorage.getItem("ks_wl") || "[]"); return Array.isArray(v) ? v : []; } catch (x) { return []; } };
    var lim = function(){ var c = window.KS_CFG || {}, selling = !!(c.paddleToken && c.api && c.paddleEnv === "production"), elite = !!(window.KS_AUTH && window.KS_AUTH.elite && window.KS_AUTH.elite()); return selling && !elite ? 10 : 100; };
    var icon = a.querySelector("svg"), txt = function(on){ return on ? T("In Watchlist", "관심종목에 있음") : T("Watchlist", "관심종목"); };
    function has(){ var W = rd(); return !!(W[0] && (W[0].t || []).some(function(p){ return p[0] === t; })); }
    function paint(){ var on = has(); a.lastChild.nodeType === 3 ? (a.lastChild.nodeValue = txt(on)) : a.appendChild(document.createTextNode(txt(on))); a.classList.toggle("on", on); a.title = on ? T("Remove from watchlist", "관심종목에서 빼기") : T("Add to watchlist", "관심종목에 추가"); if (icon) icon.style.fill = on ? "#f5c542" : ""; }
    a.addEventListener("click", function(e){
      var W = rd(); if (!W.length) W.push({n: T("My watchlist 1", "내 관심종목 1"), d: "", t: []});
      var w = W[0]; w.t = w.t || [];
      var i = -1; w.t.forEach(function(p, k){ if (p[0] === t) i = k; });
      if (i >= 0) w.t.splice(i, 1);
      else if (w.t.length >= lim()) return;          // 한도: 관심종목 화면에서 안내
      else w.t.push([t, 0]);
      e.preventDefault();
      try { localStorage.setItem("ks_wl", JSON.stringify(W)); } catch (x) { return; }
      paint();
      if (window.gtag) gtag("event", i >= 0 ? "watchlist_remove" : "watchlist_add", {ticker: t});
    });
    paint();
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
  // 스크리너 자료 {meta, rows}: 열 단위 파일(gzip 약 20% 작음)을 먼저, 없거나 깨지면 행 단위 파일
  function screenerData(ts){
    var q = "?t=" + (ts || Math.floor(Date.now() / 300000));
    return fetch(ROOT + "screener.c.json" + q).then(function(r){ if (!r.ok) throw r.status; return r.json(); }).then(function(j){
      var C = j.cols; if (!C || !j.meta || C.length !== j.meta.fields.length) throw 0;
      var n = C.length ? C[0].length : 0, rows = new Array(n);
      for (var i = 0; i < n; i++){ var a = new Array(C.length); for (var k = 0; k < C.length; k++) a[k] = C[k][i]; rows[i] = a; }
      return {meta: j.meta, rows: rows};
    }).catch(function(){ return fetch(ROOT + "screener.json" + q).then(function(r){ return r.json(); }); });
  }
  window.FV = { org: org, KO: KO, T: T, esc: esc, vol: vol, pct: pct, spct: spct, price: price, cls: cls, stock: stock, kst: kst, screenerData: screenerData };
})();
