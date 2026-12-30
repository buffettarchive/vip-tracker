"""build_feed.py - 영문 RSS (docs/feed.xml)와 복사용 한 줄 초안 (docs/feed-latest.txt)

항목:
  - 최신 수출 발표 요약 (/exports-report/)
  - 이번 주 내부자 장내 매수 상위 10건 (금액 순, docs/insider_all.json)
  - 이번 주 대형 공급계약 (매출액 대비 10% 이상, screener_cache/contracts.json)
외부 게시는 하지 않음. 피드와 초안 파일만 만든다.
"""
import datetime as dt
import html
import json
import os
import re

SITE = "https://koreanstocks.net"
KST = dt.timezone(dt.timedelta(hours=9))


def load(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def krw(v):
    a = abs(v)
    return f"\u20a9{v / 1e12:,.2f}T" if a >= 1e12 else f"\u20a9{v / 1e9:,.1f}B" if a >= 1e9 else f"\u20a9{v / 1e6:,.0f}M"


def rfc822(d):
    return d.strftime("%a, %d %b %Y %H:%M:%S +0900")


def main():
    now = dt.datetime.now(KST)
    week_start = (now - dt.timedelta(days=now.weekday())).date()          # 이번 주 월요일
    since_d = (now - dt.timedelta(days=7)).date()
    since = since_d.isoformat()
    span = f"{since_d:%b %-d} to {now:%b %-d}"
    scr = load("docs/screener.json", {})
    F = scr.get("meta", {}).get("fields", [])
    names = {r[0]: r[1] for r in scr.get("rows", [])} if F else {}
    items = []

    # 1) 수출 발표 요약
    lt = ""
    try:
        lt = open("docs/exports-report/latest.txt", encoding="utf-8").read().strip()
    except Exception:
        pass
    m = re.search(r"(https://\S+/exports-report/([^/]+)/)$", lt)
    if m:
        title = lt[:lt.index(" The KRX stocks")] if " The KRX stocks" in lt else lt[:lt.index(" Customs data")] if " Customs data" in lt else lt.replace(m.group(1), "").strip()
        items.append({"title": title, "link": m.group(1), "guid": m.group(1), "date": now, "desc": title})

    # 2) 내부자 장내 매수 상위 10
    rows = [r for r in load("docs/insider_all.json", {}).get("rows", []) if r[1] >= since and r[7] == "Buy" and r[8] and r[9]]
    rows.sort(key=lambda r: -(r[8] * abs(r[9])))
    if rows:
        top = rows[:10]
        lines = [f"{names.get(r[2], r[3])} ({r[2]}): {krw(r[8] * abs(r[9]))}" for r in top]
        tot = sum(r[8] * abs(r[9]) for r in rows)
        title = f"Korean insider buying, {span}: {len(rows)} purchases, {krw(tot)}"
        items.append({"title": title, "link": f"{SITE}/insider.html", "guid": f"{SITE}/insider.html#w{week_start:%Y%m%d}",
                      "date": now, "desc": "<br>".join(html.escape(x) for x in lines)})

    # 3) 대형 공급계약
    big = []
    for t, L in (load("screener_cache/contracts.json", {}).get("by") or {}).items():
        for c in L:
            if (c.get("d") or "") >= since and c.get("pct") is not None and float(c["pct"]) >= 10 and c.get("amt"):
                big.append((t, c))
    big.sort(key=lambda x: -float(x[1]["pct"]))
    if big:
        lines = []
        for t, c in big[:10]:
            cp = c.get("cp_en") or ""
            cp = cp if cp and not re.search(r"[가-힣]", cp) else ""
            lines.append(f"{names.get(t, t)} ({t}): {krw(float(c['amt']))}, {float(c['pct']):,.1f}% of sales" + (f", {cp}" if cp else ""))
        title = f"Large Korean supply contracts, {span}: {len(big)} at 10% of sales or more"
        items.append({"title": title, "link": f"{SITE}/screener.html?s=ctnew", "guid": f"{SITE}/screener.html?s=ctnew#w{week_start:%Y%m%d}",
                      "date": now, "desc": "<br>".join(html.escape(x) for x in lines)})

    # 기존 피드 항목을 이어 붙임 (같은 guid는 새 것으로), 최근 30개
    old = []
    try:
        x = open("docs/feed.xml", encoding="utf-8").read()
        for it in re.findall(r"<item>(.*?)</item>", x, re.S):
            g = re.search(r"<guid[^>]*>(.*?)</guid>", it)
            if g and g.group(1) not in {i["guid"] for i in items}:
                old.append(it)
    except Exception:
        pass
    new = "".join(
        f"<item><title>{html.escape(i['title'])}</title><link>{i['link']}</link><guid isPermaLink=\"false\">{i['guid']}</guid>"
        f"<pubDate>{rfc822(i['date'])}</pubDate><description><![CDATA[{i['desc']}]]></description></item>" for i in items)
    body = new + "".join(f"<item>{it}</item>" for it in old[:max(0, 30 - len(items))])
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
           f"<title>koreanstocks</title><link>{SITE}/</link><description>Korean stocks in English: exports, insider buying and supply contracts.</description>"
           f'<language>en-us</language><atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>'
           f"<lastBuildDate>{rfc822(now)}</lastBuildDate>{body}</channel></rss>\n")
    # 내용이 같으면 쓰지 않음 (빌드 시각만 다른 커밋 방지)
    try:
        prev = open("docs/feed.xml", encoding="utf-8").read()
        if re.sub(r"<lastBuildDate>.*?</lastBuildDate>|<pubDate>.*?</pubDate>", "", prev) == re.sub(r"<lastBuildDate>.*?</lastBuildDate>|<pubDate>.*?</pubDate>", "", xml):
            print("[feed] 변경 없음")
            return
    except Exception:
        pass
    open("docs/feed.xml", "w", encoding="utf-8").write(xml)
    drafts = [f"{i['title'].rstrip('.')}. {i['link']}" for i in items]
    # 수출 발표 공유 이미지 (영문, 한국어): 게시할 때 첨부
    if m:
        for fn in ("share.png", "share-ko.png"):
            if os.path.exists(f"docs/exports-report/{m.group(2)}/{fn}"):
                drafts.append(f"Image: {m.group(1)}{fn}")
    open("docs/feed-latest.txt", "w", encoding="utf-8").write("\n".join(drafts) + "\n")
    print(f"[feed] 항목 {len(items)}개 + 이전 {len(old)}개")
    for d in drafts:
        print("  ", d)


if __name__ == "__main__":
    main()
