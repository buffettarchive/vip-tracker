/**
 * Korean Stocks DART PDF 중계 (Cloudflare Worker, 무료)
 *
 * 방문자 브라우저는 DART PDF를 직접 받을 수 없음 (DART는 자기 다운로드 창에서 누른 요청에만 파일을 줌).
 * 이 Worker가 DART 다운로드 창을 거쳐 PDF를 받아 koreanstocks.net 사이트에 넘겨준다.
 *
 * 사용: GET https://<worker 주소>/?rcp=접수번호14자리&dcm=문서번호&name=파일이름
 * 차트: GET https://<worker 주소>/chart?s=005930.KS&r=1d|5d|2y|10y  (종목 페이지 주가 차트, Yahoo Finance 시세. 당일 분봉 1분, 일봉 15분 캐시)
 * 뉴스: GET /news?q=영문회사명  (Google News RSS 영문 기사 제목과 링크, 30분 캐시)
 * 애널리스트: GET /analyst?s=005930.KS  (Yahoo Finance 목표주가, 투자의견 분포, 의견 변경 이력, 6시간 캐시)
 * 안전장치: DART 공시 PDF만, 허용된 사이트(koreanstocks.net, 구 buffettarchive.co.kr)에서 온 요청만 처리. 같은 공시는 하루 동안 캐시.
 */

const ALLOWED_ORIGINS = [
  "https://koreanstocks.net",
  "https://www.koreanstocks.net",
  "https://www.buffettarchive.co.kr",
  "https://buffettarchive.co.kr",
];
const DART = "https://dart.fss.or.kr";
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36";

function cors(origin) {
  const ok = ALLOWED_ORIGINS.includes(origin);
  return {
    "Access-Control-Allow-Origin": ok ? origin : ALLOWED_ORIGINS[0],
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Access-Control-Expose-Headers": "Content-Disposition",
    "Vary": "Origin",
  };
}

function fail(msg, status, origin) {
  return new Response(JSON.stringify({ error: msg }), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", ...cors(origin) },
  });
}

function cookiesFrom(res) {
  let list = [];
  if (typeof res.headers.getSetCookie === "function") list = res.headers.getSetCookie();
  else if (res.headers.get("set-cookie")) list = [res.headers.get("set-cookie")];
  return list.map(c => c.split(";")[0]).filter(Boolean).join("; ");
}

async function fetchPdf(rcp, dcm) {
  const viewer = `${DART}/dsaf001/main.do?rcpNo=${rcp}`;
  const popup = `${DART}/pdf/download/main.do?rcp_no=${rcp}&dcm_no=${dcm}`;
  const base = { "User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9" };

  // 1) DART 다운로드 창을 연다 (쿠키와 실제 PDF 링크 확보)
  const r1 = await fetch(popup, { headers: { ...base, "Referer": viewer } });
  const cookie = cookiesFrom(r1);
  const html = await r1.text();
  const m = html.match(/href\s*=\s*["']([^"']*pdf\.do[^"']*)["']/i);
  const pdfUrl = m
    ? new URL(m[1].replace(/&amp;/g, "&"), DART).href
    : `${DART}/pdf/download/pdf.do?rcp_no=${rcp}&dcm_no=${dcm}`;

  // 2) 다운로드 창에서 누른 것처럼 PDF 요청
  const r2 = await fetch(pdfUrl, {
    headers: { ...base, "Referer": popup, ...(cookie ? { "Cookie": cookie } : {}) },
  });
  const buf = await r2.arrayBuffer();
  const head = new Uint8Array(buf.slice(0, 5));
  const isPdf = String.fromCharCode(...head) === "%PDF-";
  if (!r2.ok || !isPdf) throw new Error(`DART 응답이 PDF가 아님 (${r2.status}, ${buf.byteLength}바이트)`);
  return buf;
}

// 종목 페이지와 홈 지수 차트(^KS11 코스피, ^KQ11 코스닥, ^KS200 코스피200): Yahoo Finance 시세를 가볍게 줄여 전달 (브라우저는 Yahoo를 직접 읽을 수 없음)
// r: 1d(당일 5분봉), 5d(1주일 15분봉), 2y(일봉, 1개월~1년 보기와 이동평균용), 10y(주봉, 3년과 10년 보기)
const RANGES = {
  "1d": ["1d", "5m", 60], "5d": ["5d", "15m", 300], "2y": ["2y", "1d", 900], "10y": ["10y", "1wk", 3600],
  "1mo": ["1mo", "1d", 900], "3mo": ["3mo", "1d", 900], "6mo": ["6mo", "1d", 900], "1y": ["1y", "1d", 900], "5y": ["5y", "1wk", 3600],
};

async function chart(u, origin, ctx) {
  const s = u.searchParams.get("s") || "";
  const r = u.searchParams.get("r") || "1y";
  if (!/^(\d{6}\.(KS|KQ)|\^(KS11|KQ11|KS200))$/.test(s) || !RANGES[r]) return fail("잘못된 종목 또는 기간", 400, origin);
  const [range, interval, ttl] = RANGES[r];
  const cacheKey = new Request(`https://cache.local/chart2/${s}/${r}`);
  const cache = typeof caches !== "undefined" ? caches.default : null;
  let body = null;
  if (cache) {
    const hit = await cache.match(cacheKey);
    if (hit) body = await hit.text();
  }
  if (!body) {
    const y = await fetch(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(s)}?range=${range}&interval=${interval}&includePrePost=false`,
      { headers: { "User-Agent": UA, "Accept": "application/json" } });
    if (!y.ok) return fail(`Yahoo 응답 ${y.status}`, 502, origin);
    const j = await y.json();
    const res = j && j.chart && j.chart.result && j.chart.result[0];
    if (!res || !res.timestamp) return fail("시세 없음", 404, origin);
    const q = res.indicators.quote[0], out = { s, r, i: interval, t: [], o: [], h: [], l: [], c: [], v: [] };
    const rd = x => Math.round(x * 100) / 100;
    res.timestamp.forEach((ts, k) => {
      if (q.close[k] == null) return;
      out.t.push(ts); out.c.push(rd(q.close[k]));
      out.o.push(rd(q.open[k] != null ? q.open[k] : q.close[k])); out.h.push(rd(q.high[k] != null ? q.high[k] : q.close[k]));
      out.l.push(rd(q.low[k] != null ? q.low[k] : q.close[k])); out.v.push(q.volume[k] || 0);
    });
    const m = res.meta || {};
    out.prev = m.chartPreviousClose != null ? m.chartPreviousClose : (m.previousClose != null ? m.previousClose : null);
    out.at = m.regularMarketTime || null;
    body = JSON.stringify(out);
    if (cache) {
      const toCache = new Response(body, { headers: { "Content-Type": "application/json", "Cache-Control": `public, max-age=${ttl}` } });
      ctx && ctx.waitUntil ? ctx.waitUntil(cache.put(cacheKey, toCache)) : await cache.put(cacheKey, toCache);
    }
  }
  return new Response(body, {
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": `public, max-age=${Math.min(ttl, 300)}`, ...cors(origin) },
  });
}

// 캐시를 거쳐 JSON 응답 (make가 null을 돌려주면 빈 결과도 짧게 캐시)
async function cachedJson(key, ttl, origin, ctx, make) {
  const cacheKey = new Request(`https://cache.local/${key}`);
  const cache = typeof caches !== "undefined" ? caches.default : null;
  let body = null;
  if (cache) { const hit = await cache.match(cacheKey); if (hit) body = await hit.text(); }
  if (!body) {
    let data = null;
    try { data = await make(); } catch (e) { data = null; }
    body = JSON.stringify(data || { items: [] });
    if (cache) {
      const toCache = new Response(body, { headers: { "Content-Type": "application/json", "Cache-Control": `public, max-age=${data ? ttl : 300}` } });
      ctx && ctx.waitUntil ? ctx.waitUntil(cache.put(cacheKey, toCache)) : await cache.put(cacheKey, toCache);
    }
  }
  return new Response(body, { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=300", ...cors(origin) } });
}

// 종목 뉴스: Google News RSS 검색 (영문 기사). 제목, 링크, 언론사, 시각만 전달하고 본문은 가져오지 않음
async function news(u, origin, ctx) {
  const q = (u.searchParams.get("q") || "").trim();
  if (!/^[A-Za-z0-9 .&'\-]{2,60}$/.test(q)) return fail("잘못된 검색어", 400, origin);
  return cachedJson(`news/${encodeURIComponent(q.toLowerCase())}`, 1800, origin, ctx, async () => {
    const r = await fetch(`https://news.google.com/rss/search?q=${encodeURIComponent('"' + q + '"')}&hl=en-US&gl=US&ceid=US:en`, { headers: { "User-Agent": UA } });
    if (!r.ok) return null;
    const xml = await r.text(), items = [];
    const dec = x => x.replace(/<!\[CDATA\[|\]\]>/g, "").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'").trim();
    for (const m of xml.matchAll(/<item>([\s\S]*?)<\/item>/g)) {
      const b = m[1], g = t => { const x = b.match(new RegExp(`<${t}[^>]*>([\\s\\S]*?)<\\/${t}>`)); return x ? dec(x[1]) : ""; };
      const src = g("source"), title = g("title").replace(new RegExp(`\\s+-\\s+${src.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}$`), "");
      const d = Date.parse(g("pubDate"));
      if (title && g("link")) items.push({ t: title, u: g("link"), s: src, d: isNaN(d) ? null : Math.floor(d / 1000) });
      if (items.length >= 30) break;
    }
    items.sort((a, b) => (b.d || 0) - (a.d || 0));
    return { items };
  });
}

// 애널리스트: Yahoo Finance quoteSummary (쿠키와 crumb가 필요)
async function yahooCrumb() {
  const r1 = await fetch("https://fc.yahoo.com", { headers: { "User-Agent": UA }, redirect: "manual" });
  const ck = (r1.headers.get("set-cookie") || "").split(";")[0];
  const r2 = await fetch("https://query2.finance.yahoo.com/v1/test/getcrumb", { headers: { "User-Agent": UA, "Cookie": ck } });
  const crumb = r2.ok ? (await r2.text()).trim() : "";
  return { ck, crumb };
}
async function analyst(u, origin, ctx) {
  const s = u.searchParams.get("s") || "";
  if (!/^\d{6}\.(KS|KQ)$/.test(s)) return fail("잘못된 종목", 400, origin);
  return cachedJson(`analyst/${s}`, 21600, origin, ctx, async () => {
    const { ck, crumb } = await yahooCrumb();
    if (!crumb) return null;
    const r = await fetch(`https://query2.finance.yahoo.com/v10/finance/quoteSummary/${s}?modules=financialData,recommendationTrend,upgradeDowngradeHistory&crumb=${encodeURIComponent(crumb)}`,
      { headers: { "User-Agent": UA, "Cookie": ck } });
    if (!r.ok) return null;
    const j = await r.json(), q = j && j.quoteSummary && j.quoteSummary.result && j.quoteSummary.result[0];
    if (!q) return null;
    const fd = q.financialData || {}, raw = x => (x && typeof x === "object" ? x.raw : x) ?? null;
    return {
      n: raw(fd.numberOfAnalystOpinions), key: fd.recommendationKey || null, mean: raw(fd.recommendationMean),
      tmean: raw(fd.targetMeanPrice), thigh: raw(fd.targetHighPrice), tlow: raw(fd.targetLowPrice), price: raw(fd.currentPrice),
      trend: ((q.recommendationTrend || {}).trend || []).map(t => ({ p: t.period, sb: t.strongBuy, b: t.buy, h: t.hold, s: t.sell, ss: t.strongSell })),
      hist: ((q.upgradeDowngradeHistory || {}).history || []).slice(0, 30).map(h => ({ d: h.epochGradeDate, f: h.firm, to: h.toGrade, fr: h.fromGrade, a: h.action })),
    };
  });
}

export default {
  async fetch(request, env, ctx) {
    const origin = request.headers.get("Origin") || "";
    if (request.method === "OPTIONS") return new Response(null, { headers: cors(origin) });
    if (request.method !== "GET") return fail("GET만 지원", 405, origin);

    // 다른 사이트에서의 사용 차단
    const referer = request.headers.get("Referer") || "";
    const fromSite = ALLOWED_ORIGINS.includes(origin) || ALLOWED_ORIGINS.some(o => referer.startsWith(o + "/") || referer === o);
    if (!fromSite) return fail("허용되지 않은 사이트", 403, origin);

    const u = new URL(request.url);
    if (u.pathname === "/chart") return chart(u, origin, ctx);
    if (u.pathname === "/news") return news(u, origin, ctx);
    if (u.pathname === "/analyst") return analyst(u, origin, ctx);
    const rcp = u.searchParams.get("rcp") || "";
    const dcm = u.searchParams.get("dcm") || "";
    const name = (u.searchParams.get("name") || rcp).replace(/[\\/:*?"<>|]/g, " ").slice(0, 120);
    if (!/^\d{14}$/.test(rcp) || !/^\d{1,12}$/.test(dcm)) return fail("잘못된 공시번호", 400, origin);

    // 같은 공시는 Cloudflare 캐시에서 바로 응답 (DART 부담 및 무료 한도 절약)
    const cacheKey = new Request(`https://cache.local/pdf/${rcp}/${dcm}`);
    const cache = typeof caches !== "undefined" ? caches.default : null;
    let buf = null;
    if (cache) {
      const hit = await cache.match(cacheKey);
      if (hit) buf = await hit.arrayBuffer();
    }
    if (!buf) {
      try {
        buf = await fetchPdf(rcp, dcm);
      } catch (e) {
        return fail(String(e.message || e), 502, origin);
      }
      if (cache) {
        const toCache = new Response(buf, { headers: { "Content-Type": "application/pdf", "Cache-Control": "public, max-age=86400" } });
        ctx && ctx.waitUntil ? ctx.waitUntil(cache.put(cacheKey, toCache)) : await cache.put(cacheKey, toCache);
      }
    }

    return new Response(buf, {
      headers: {
        "Content-Type": "application/pdf",
        "Content-Disposition": `attachment; filename*=UTF-8''${encodeURIComponent(name)}.pdf`,
        "Cache-Control": "private, max-age=3600",
        ...cors(origin),
      },
    });
  },
};
