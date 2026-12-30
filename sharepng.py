"""sharepng.py - 수출 발표 요약 공유용 이미지 (1200x630 PNG, 영문과 한국어)

build_exports_report.py가 부름. 값은 그 스크립트가 넘기는 발표 자료(품목별 수출, 전년 대비, 노출 종목)만 씀.
한국어 이미지는 한글 글꼴(Noto Sans CJK)이 있을 때만 만듦.
"""
import glob
import os

from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
BG, PANEL, LINE = (26, 29, 36), (34, 38, 47), (60, 65, 80)
TX, TX2, MUT = (243, 243, 245), (195, 198, 208), (138, 145, 163)
UP, DN, BLUE = (52, 192, 98), (251, 80, 87), (87, 174, 251)


def _font(lang, bold, size):
    if lang == "ko":
        for p in glob.glob("/usr/share/fonts/**/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/**/NotoSansCJK-Regular.ttc", recursive=True):
            return ImageFont.truetype(p, size, index=1)          # 1 = KR
        return None
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def has_font(lang):
    return _font(lang, False, 12) is not None


def _fit(d, text, font, width):
    while d.textlength(text, font=font) > width and len(text) > 4:
        text = text[:-2].rstrip() + "…"
    return text


def make(path, lang, title, total_usd, total_yoy, items, stocks, stock_head):
    """items: [(이름, 전년 대비 %)] 최대 8개, stocks: [(종목코드, 이름, 12개월 추정 수출 $)] 최대 5개"""
    F = lambda b, s: _font(lang, b, s)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((48, 36), _fit(d, title, F(True, 34), W - 96), font=F(True, 34), fill=TX)
    big = f"${total_usd / 1e9:,.1f}B"
    d.text((48, 92), big, font=F(True, 64), fill=TX)
    bw = d.textlength(big, font=F(True, 64))
    yo = f"{total_yoy:+.1f}%" + (" 전년 대비" if lang == "ko" else " YoY")
    d.text((48 + bw + 24, 120), yo, font=F(True, 34), fill=UP if total_yoy >= 0 else DN)
    # 왼쪽: 품목별 전년 대비 막대
    x0, y0, lw = 48, 200, 640
    d.rounded_rectangle((x0 - 16, y0 - 16, x0 + lw, H - 72), 10, fill=PANEL)
    d.text((x0, y0 - 4), "품목별 전년 대비" if lang == "ko" else "Exports by item, YoY", font=F(True, 20), fill=TX2)
    m = max([abs(v) for _, v in items] + [1])
    lab_w, bar_x, bar_w, rh = 230, x0 + 240, lw - 260 - 90, 36
    zero = bar_x + (bar_w * 0.15 if any(v < 0 for _, v in items) else 0)
    span = bar_x + bar_w - zero
    for i, (nm, v) in enumerate(items[:8]):
        y = y0 + 34 + i * rh
        d.text((x0, y + 4), _fit(d, nm, F(False, 19), lab_w), font=F(False, 19), fill=TX)
        if v >= 0:
            d.rectangle((zero, y + 8, zero + max(2, span * v / m), y + 26), fill=UP)
        else:
            neg = (zero - bar_x) * abs(v) / max([abs(x) for _, x in items if x < 0] + [1])
            d.rectangle((zero - max(2, neg), y + 8, zero, y + 26), fill=DN)
        d.text((bar_x + bar_w + 12, y + 4), f"{v:+.1f}%", font=F(True, 19), fill=UP if v >= 0 else DN)
    # 오른쪽: 노출 종목
    x1 = x0 + lw + 32
    d.rounded_rectangle((x1, y0 - 16, W - 32, H - 72), 10, fill=PANEL)
    d.text((x1 + 16, y0 - 4), _fit(d, stock_head, F(True, 20), W - 64 - x1), font=F(True, 20), fill=TX2)
    for i, (t, nm, ttm) in enumerate(stocks[:5]):
        y = y0 + 34 + i * 52
        d.text((x1 + 16, y), t, font=F(True, 20), fill=BLUE)
        nx = x1 + 16 + d.textlength(t, font=F(True, 20)) + 14
        amt = f"${ttm / 1e9:,.1f}B" if ttm >= 1e9 else f"${ttm / 1e6:,.0f}M"
        d.text((nx, y), _fit(d, nm, F(False, 20), W - 48 - nx), font=F(False, 20), fill=TX)
        d.text((nx, y + 24), (f"12개월 추정 수출 {amt}" if lang == "ko" else f"Est. exports, 12M: {amt}"), font=F(False, 15), fill=MUT)
    d.line((32, H - 52, W - 32, H - 52), fill=LINE, width=1)
    d.text((48, H - 42), "koreanstocks.net", font=F(True, 22), fill=BLUE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, "PNG", optimize=True)
    return path
