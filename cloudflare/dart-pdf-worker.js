/**
 * Korean Stocks DART PDF 중계 (Cloudflare Worker, 무료)
 *
 * 방문자 브라우저는 DART PDF를 직접 받을 수 없음 (DART는 자기 다운로드 창에서 누른 요청에만 파일을 줌).
 * 이 Worker가 DART 다운로드 창을 거쳐 PDF를 받아 koreanstocks.net 사이트에 넘겨준다.
 *
 * 사용: GET https://<worker 주소>/?rcp=접수번호14자리&dcm=문서번호&name=파일이름
 * 차트: GET https://<worker 주소>/chart?s=005930.KS&r=1d|5d|2y|10y  (종목 페이지 주가 차트, Yahoo Finance 시세. 당일 분봉 1분, 일봉 15분 캐시)
 * 뉴스: GET /news?s=005930&l=en|ko  (네이버 증권 종목 뉴스 제목과 링크, 영문은 DEEPL_KEY 비밀값이 있으면 번역, 30분 캐시)
 * 애널리스트: GET /analyst?s=005930&l=en|ko  (네이버 증권 컨센서스 목표주가와 투자의견, 증권사 리포트 목록, 6시간 캐시)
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
    // 번역이 실패한 영문 결과나 빈 결과는 1분만 보관해 곧 다시 시도
    const short = !data || data._retry;
    if (data) delete data._retry;
    body = JSON.stringify(data || { items: [] });
    if (cache) {
      const toCache = new Response(body, { headers: { "Content-Type": "application/json", "Cache-Control": `public, max-age=${short ? 60 : ttl}` } });
      ctx && ctx.waitUntil ? ctx.waitUntil(cache.put(cacheKey, toCache)) : await cache.put(cacheKey, toCache);
    }
  }
  return new Response(body, { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=300", ...cors(origin) } });
}

// ── 네이버 증권 (모바일 API) ───────────────────────────────────────────
// 응답 형식이 바뀌어도 버티도록 키 이름을 여러 후보로 찾는다. 못 찾으면 빈 결과와 원문 앞부분(raw)을 돌려 점검할 수 있게 함
const NAVER = "https://m.stock.naver.com";
const pick = (o, ks) => { for (const k of ks) if (o && o[k] != null && o[k] !== "") return o[k]; return null; };
function walk(x, f, out = []) {
  if (Array.isArray(x)) x.forEach(v => walk(v, f, out));
  else if (x && typeof x === "object") { if (f(x)) out.push(x); Object.values(x).forEach(v => walk(v, f, out)); }
  return out;
}
function kstEpoch(s) {
  const d = String(s || "").replace(/\D/g, "");
  if (d.length < 8) return null;
  const t = Date.UTC(+d.slice(0, 4), +d.slice(4, 6) - 1, +d.slice(6, 8), +(d.slice(8, 10) || 0), +(d.slice(10, 12) || 0)) - 9 * 3600e3;
  return Math.floor(t / 1000);
}
async function naverJson(path) {
  const r = await fetch(NAVER + path, { headers: { "User-Agent": UA, "Referer": NAVER + "/", "Accept": "application/json" } });
  const text = await r.text();
  let j = null; try { j = JSON.parse(text); } catch (e) {}
  return { ok: r.ok, j, raw: text.slice(0, 1500) };
}
// 제목 번역: 비밀값 DEEPL_KEY가 있으면 DeepL, 없고 Workers AI 연결(AI)이 있으면 Cloudflare 번역 모델(m2m100). 둘 다 없으면 한국어 원문 그대로
async function translate(env, texts) {
  if (!texts.length) return null;
  const key = env && env.DEEPL_KEY;
  if (key) {
    const host = key.endsWith(":fx") ? "https://api-free.deepl.com" : "https://api.deepl.com";
    const body = new URLSearchParams(); texts.forEach(t => body.append("text", t)); body.append("source_lang", "KO"); body.append("target_lang", "EN-US");
    const r = await fetch(host + "/v2/translate", { method: "POST", headers: { "Authorization": "DeepL-Auth-Key " + key }, body });
    if (r.ok) { const j = await r.json(); return (j.translations || []).map(x => x.text); }
  }
  if (env && env.AI) {
    const out = await Promise.all(texts.map(t => env.AI.run("@cf/meta/m2m100-1.2b", { text: t, source_lang: "korean", target_lang: "english" })
      .then(r => (r && r.translated_text) || null).catch(() => null)));
    return out.some(Boolean) ? out.map((x, i) => x || texts[i]) : null;
  }
  return null;
}

// 종목 뉴스: 네이버 증권 종목 뉴스 (제목, 언론사, 시각, 네이버 뉴스 링크. 본문은 가져오지 않음)
async function news(u, origin, ctx, env) {
  const s = u.searchParams.get("s") || "", lang = u.searchParams.get("l") === "ko" ? "ko" : "en";
  if (!/^\d{6}$/.test(s)) return fail("잘못된 종목", 400, origin);
  return cachedJson(`nnews/${s}/${lang}`, 1800, origin, ctx, async () => {
    const res = await naverJson(`/api/news/stock/${s}?pageSize=20&page=1`);
    const rows = walk(res.j, o => pick(o, ["title", "tit", "articleTitle"]) && (pick(o, ["articleId", "aid"]) || pick(o, ["linkUrl", "url", "link"])));
    const seen = new Set(), items = [];
    for (const o of rows) {
      const oid = pick(o, ["officeId", "oid", "officeNo"]), aid = pick(o, ["articleId", "aid"]);
      const url = oid && aid ? `https://n.news.naver.com/mnews/article/${oid}/${aid}` : pick(o, ["linkUrl", "url", "link"]);
      const title = String(pick(o, ["title", "tit", "articleTitle"]) || "").replace(/<[^>]+>/g, "").replace(/&quot;/g, '"').replace(/&amp;/g, "&").trim();
      if (!title || !url || seen.has(url)) continue;
      seen.add(url);
      items.push({ ko: title, t: title, u: url, s: pick(o, ["officeName", "officeHname", "press", "source"]) || "", d: kstEpoch(pick(o, ["datetime", "dt", "dateTime", "wdt", "date"])) });
      if (items.length >= 20) break;
    }
    if (!items.length) return { items: [], raw: res.raw };
    if (lang === "en") {
      const tr = await translate(env, items.map(x => x.ko));
      if (tr) items.forEach((x, i) => { x.t = tr[i] || x.ko; });
      items.forEach(x => { x.tr = !!tr; });
      if (!tr) { items.sort((a, b) => (b.d || 0) - (a.d || 0)); return { items, _retry: true }; }
    }
    items.sort((a, b) => (b.d || 0) - (a.d || 0));
    return { items };
  });
}

// 애널리스트: 네이버 증권 종목 통합 정보의 컨센서스(목표주가 평균, 투자의견 평균)와 증권사 리포트 목록
async function analyst(u, origin, ctx, env) {
  const s = u.searchParams.get("s") || "", lang = u.searchParams.get("l") === "ko" ? "ko" : "en";
  if (!/^\d{6}$/.test(s)) return fail("잘못된 종목", 400, origin);
  return cachedJson(`nana/${s}/${lang}`, 21600, origin, ctx, async () => {
    const res = await naverJson(`/api/stock/${s}/integration`);
    const j = res.j || {};
    const ci = walk(j, o => pick(o, ["priceTargetMean", "targetPrice"]) != null && pick(o, ["recommMean", "recommendMean"]) != null)[0] || {};
    const num = x => { const v = parseFloat(String(x == null ? "" : x).replace(/,/g, "")); return isNaN(v) ? null : v; };
    const reps = walk(j, o => pick(o, ["bnm", "brokerName", "brokerage"]) && pick(o, ["tit", "title"])).slice(0, 20).map(o => {
      const id = pick(o, ["id", "nid", "researchId"]);
      return { d: kstEpoch(pick(o, ["wdt", "writeDate", "date", "dt"])), f: pick(o, ["bnm", "brokerName", "brokerage"]), ko: pick(o, ["tit", "title"]), t: pick(o, ["tit", "title"]),
               u: id ? `https://finance.naver.com/research/company_read.naver?nid=${id}` : null };
    });
    const out = { tmean: num(pick(ci, ["priceTargetMean", "targetPrice"])), rmean: num(pick(ci, ["recommMean", "recommendMean"])), asof: pick(ci, ["createDate", "date"]), reps };
    if (out.tmean == null && !reps.length) return { reps: [], raw: res.raw };
    if (lang === "en" && reps.length) {
      const tr = await translate(env, reps.map(x => x.ko));
      if (tr) reps.forEach((x, i) => { x.t = tr[i] || x.ko; }); else out._retry = true;
    }
    return out;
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
    if (u.pathname === "/news") return news(u, origin, ctx, env);
    if (u.pathname === "/analyst") return analyst(u, origin, ctx, env);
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
