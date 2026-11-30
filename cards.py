"""
Google News jaisi tasveer (image card) banana.
HTML -> Chrome (Playwright) -> PNG. Telegram par photo + 'पूरी खबर' buttons ke saath jaata hai.
"""
import html
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"

SRC_COLORS = {
    "अमर उजाला": "#d32f2f", "दैनिक जागरण": "#c62828", "हिन्दुस्तान": "#1565c0",
    "दैनिक भास्कर": "#ef6c00", "नवभारत टाइम्स": "#ad1457", "आज तक": "#b71c1c",
    "एबीपी न्यूज़": "#283593", "पत्रिका": "#6a1b9a", "ईटीवी भारत": "#00695c",
    "न्यूज़18": "#c2185b", "टाइम्स ऑफ इंडिया": "#d32f2f", "यूपी तक": "#e65100",
}
PALETTE = ["#1a73e8", "#188038", "#a142f4", "#e37400", "#d93025", "#12b5cb"]

FONT_CSS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Hind:wght@400;500;600;700&family=Noto+Sans+Devanagari:wght@400;600;700&display=block" rel="stylesheet">
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: #eef1f5; font-family: 'Hind', 'Noto Sans Devanagari', 'Poppins', 'FreeSans', sans-serif;
       color: #1f1f1f; -webkit-font-smoothing: antialiased; }
#card { width: 760px; padding: 18px; background: #eef1f5; }
.box { background: #fff; border-radius: 26px; padding: 26px 30px 12px; box-shadow: 0 1px 3px rgba(0,0,0,.08); }
.boxhead { display: flex; flex-direction: column; gap: 4px;
           padding-bottom: 16px; border-bottom: 2px solid #dadce0; }
.boxhead h2 { font-size: 38px; font-weight: 700; letter-spacing: -.2px; }
.boxhead h2 .chev { color: #5f6368; margin-left: 6px; font-weight: 500; }
.boxhead .date { font-size: 22px; color: #5f6368; white-space: nowrap; }
.grid, .grid.one { display: block; }
.item { display: flex; gap: 22px; padding: 26px 0; border-bottom: 1.5px solid #e8eaed; }
.item.last { border-bottom: none; }
.txt { flex: 1; display: flex; flex-direction: column; min-width: 0; }
.src { display: flex; align-items: center; gap: 10px; font-size: 25px; font-weight: 600; color: #202124; margin-bottom: 10px; }
.logo { width: 34px; height: 34px; border-radius: 9px; color: #fff; font-size: 20px; font-weight: 700;
        display: flex; align-items: center; justify-content: center; }
.num { color: #9aa0a6; font-weight: 500; }
.hl { font-size: 33px; line-height: 1.38; font-weight: 600; color: #1a0dab; }
.desc { font-size: 25px; line-height: 1.45; color: #3c4043; margin-top: 10px;
        display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.meta { margin-top: 14px; font-size: 22px; color: #5f6368; display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; }
.tag { padding: 3px 14px; border-radius: 22px; font-size: 21px; font-weight: 600; }
.tag.red { background: #fce8e6; color: #c5221f; } .tag.org { background: #fef3e0; color: #b06000; }
.tag.gry { background: #f1f3f4; color: #3c4043; } .tag.sw { background: #e8f0fe; color: #1967d2; }
.thumb { width: 190px; height: 190px; border-radius: 20px; overflow: hidden; flex: none; position: relative;
         display: flex; align-items: center; justify-content: center; font-size: 70px; color: #fff; font-weight: 700; }
.thumb img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block; }
.foot { text-align: right; font-size: 19px; color: #9aa0a6; padding: 12px 4px 4px; }

/* header banner */
.ban { background: #183a2f; border-radius: 24px; padding: 36px 40px 30px; color: #fff; border-top: 7px solid #c9a96e; }
.kick { color: #d8b878; font-size: 23px; font-weight: 600; }
.ban h1 { font-size: 54px; line-height: 1.2; font-weight: 700; margin: 14px 0 8px; }
.ban .sub { font-size: 26px; color: #d6e2dc; }
.ban hr { border: none; border-top: 1px solid rgba(255,255,255,.18); margin: 26px 0 20px; }
.row { display: flex; justify-content: space-between; font-size: 25px; color: #e6eee9; }
.chips { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 22px; }
.chip { background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.18); border-radius: 30px;
        padding: 7px 18px; font-size: 23px; }
.chip b { color: #d8b878; margin-left: 4px; }
.chip.q { opacity: .55; }
.brk { background: #c5221f; color: #fff; border-radius: 26px 26px 0 0; padding: 18px 30px; font-size: 32px; font-weight: 700; letter-spacing: .5px; }
.box.b { border-radius: 0 0 22px 22px; }
</style>
"""


def _meta(raw, names):
    for n in names:
        for pat in (rf'<meta[^>]+(?:property|name)=["\']{n}["\'][^>]*content=["\']([^"\']+)',
                    rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\']{n}["\']'):
            m = re.search(pat, raw, re.IGNORECASE)
            if m:
                return html.unescape(m.group(1)).strip()
    return ""


def page_meta(url, title=""):
    """Akhbar ke page se (photo ka link, 1-2 line ka saaransh)."""
    if not url or "news.google.com" in url:
        return None, ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "hi,en;q=0.8"})
        with urllib.request.urlopen(req, timeout=12) as r:
            raw = r.read(600_000).decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"[warn] page nahi khula: {url[:70]} :: {e}", file=sys.stderr)
        return None, ""
    img = _meta(raw, ["og:image:secure_url", "og:image", "twitter:image"])
    if img.startswith("//"):
        img = "https:" + img
    if not img.startswith("http"):
        img = None
    desc = _meta(raw, ["og:description", "description", "twitter:description"])
    desc = re.sub(r"\s+", " ", desc).strip()
    # agar saaransh headline jaisa hi hai to bekaar
    if desc and title and (desc[:40] == title[:40] or len(desc) < 25):
        desc = ""
    return img, desc


_HI_SITES = ("अमर उजाला", "दैनिक जागरण", "जागरण", "हिन्दुस्तान", "हिंदुस्तान", "लाइव हिन्दुस्तान",
             "नवभारत टाइम्स", "दैनिक भास्कर", "भास्कर", "पत्रिका", "आज तक", "एबीपी", "न्यूज़18", "ज़ी न्यूज़")
# Aakhir ka " | Azamgarh News - Dainik Bhaskar" jaisa hissa (angrezi akshar ya akhbar ka naam)
_SUFFIX = re.compile(r"\s*[|\-–—]\s*([^|\-–—]{2,45})$")
_PREFIX = re.compile(r"^[A-Za-z ]{3,25} News\s*[:\-]\s*")


def _norm(s):
    return re.sub(r"[^\w\u0900-\u097F]+", "", _PREFIX.sub("", (s or "")).lower())


def _strip_site(t):
    for _ in range(3):
        m = _SUFFIX.search(t)
        if not m:
            break
        seg = m.group(1).strip()
        if re.search(r"[\u0900-\u097F]", seg) and not any(x in seg for x in _HI_SITES):
            break  # Hindi hissa = headline ka hi hissa, mat kaato
        t = t[:m.start()].rstrip()
    return t


def _full_title(raw, short):
    """Akhbar ke page se poori headline. Sirf tab jab woh Google wali headline se hi shuru ho."""
    title_tag = re.search(r"<title[^>]*>(.*?)</title>", raw, re.S | re.I)
    head = _norm(short)[:25]
    if not head:
        return ""
    for cand in (_meta(raw, ["og:title", "twitter:title"]), html.unescape(title_tag.group(1)) if title_tag else ""):
        cand = re.sub(r"\s+", " ", cand or "").strip()
        if not cand:
            continue
        c = _strip_site(cand)
        if _norm(c).startswith(head) and len(_norm(c)) >= len(_norm(short)):
            return _PREFIX.sub("", c).strip()
    return ""


_DATE_KEYS = ["article:published_time", "og:article:published_time", "article:modified_time",
              "publish-date", "pubdate", "publishdate", "date"]


def _published(raw):
    """Khabar asal mein kab chhapi (page ke andar likhi tareekh). datetime ya None."""
    from datetime import datetime, timezone
    vals = [_meta(raw, [k]) for k in _DATE_KEYS[:2] + _DATE_KEYS[3:]]
    vals += re.findall(r'"datePublished"\s*:\s*"([^"]+)"', raw)[:3]
    vals += re.findall(r'itemprop=["\']datePublished["\'][^>]*content=["\']([^"\']+)', raw)[:2]
    for v in vals:
        v = (v or "").strip()
        if not v:
            continue
        try:
            dt = datetime.fromisoformat(v.replace("Z", "+00:00").replace(" ", "T", 1))
        except ValueError:
            continue
        if dt.tzinfo is None:
            from datetime import timedelta
            dt = dt.replace(tzinfo=timezone(timedelta(hours=5, minutes=30)))  # Bharat ka samay maano
        return dt.astimezone(timezone.utc)
    return None


def page_info(url, title=""):
    """page_meta jaisa, saath mein poori headline aur asli chhapne ki tareekh.
    -> dict(img, desc, full_title, published)"""
    out = {"img": None, "desc": "", "full_title": "", "published": None}
    if not url or "news.google.com" in url:
        return out
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "hi,en;q=0.8"})
        with urllib.request.urlopen(req, timeout=12) as r:
            raw = r.read(600_000).decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"[warn] page nahi khula: {url[:70]} :: {e}", file=sys.stderr)
        return out
    img = _meta(raw, ["og:image:secure_url", "og:image", "twitter:image"])
    if img.startswith("//"):
        img = "https:" + img
    out["img"] = img if img.startswith("http") else None
    out["full_title"] = _full_title(raw, title)
    desc = re.sub(r"\s+", " ", _meta(raw, ["og:description", "description", "twitter:description"])).strip()
    t = out["full_title"] or title
    if desc and t and (desc[:40] == t[:40] or len(desc) < 25):
        desc = ""
    out["desc"] = desc
    out["published"] = _published(raw)
    return out


def og_image(url):
    return page_meta(url)[0]


def color_for(src):
    return SRC_COLORS.get(src) or PALETTE[sum(map(ord, src)) % len(PALETTE)]


def _e(s):
    return html.escape(s or "", quote=True)


def item_html(it, n, last=False):
    """it: dict(src, title, ago, img, dot, cat, switch, seat)"""
    col = color_for(it["src"])
    first = (it["src"] or "?").strip()[:1]
    tone = {"🔴": "red", "🟠": "org"}.get(it["dot"], "gry")
    tags = f'<span class="tag {tone}">{_e(it["cat"])}</span>'
    if it.get("switch"):
        tags += f'<span class="tag sw">{_e(it["switch"])}</span>'
    if it.get("seat"):
        tags += f'<span class="tag gry">सीट: {_e(it["seat"])}</span>'
    thumb = (f'<img src="{_e(it["img"])}" onerror="this.remove()">' if it.get("img") else "")
    return f"""
<div class="item{' last' if last else ''}">
  <div class="txt">
    <div class="src"><span class="logo" style="background:{col}">{_e(first)}</span>{_e(it['src'])}
         <span class="num">· {n}</span></div>
    <div class="hl">{_e(it['title'])}</div>
    {f'<div class="desc">{_e(it["desc"])}</div>' if it.get("desc") else ""}
    <div class="meta">{tags}<span>{_e(it['ago'])}</span></div>
  </div>
  {f'<div class="thumb" style="background:linear-gradient(135deg,{col}55,{col}aa)">{_e(first)}{thumb}</div>' if it.get("img") else ""}
</div>"""


def district_html(name, date_str, items, breaking=False):
    n = len(items)
    body = "".join(item_html(it, i + 1, last=(i == n - 1)) for i, it in enumerate(items))
    grid_cls = "grid" if n > 1 else "grid one"
    top = '<div class="brk">🚨 ब्रेकिंग न्यूज़</div>' if breaking else ""
    return f"""<!doctype html><html><head><meta charset="utf-8">{FONT_CSS}</head><body>
<div id="card">{top}<div class="box{' b' if breaking else ''}">
  <div class="boxhead"><h2>📍 {_e(name)}<span class="chev">›</span></h2>
       <span class="date">राजनीतिक खबरें · {_e(date_str)}</span></div>
  <div class="{grid_cls}">{body}</div>
  <div class="foot">पॉलिटिकल संदेश · गोरखपुर ज़ोन</div>
</div></div></body></html>"""


def header_html(title_when, date_str, total, counts, quiet):
    chips = "".join(f'<span class="chip">📍 {_e(d)}<b>{c}</b></span>' for d, c in counts)
    chips += "".join(f'<span class="chip q">{_e(d)}</span>' for d in quiet)
    return f"""<!doctype html><html><head><meta charset="utf-8">{FONT_CSS}</head><body>
<div id="card"><div class="ban">
  <div class="kick">दैनिक राजनीतिक ब्रीफ · {_e(title_when)}</div>
  <h1>🗳️ पॉलिटिकल संदेश<br>गोरखपुर ज़ोन</h1>
  <div class="sub">आपके 10 ज़िलों की राजनीति, एक नज़र में</div>
  <hr>
  <div class="row"><span>📅 {_e(date_str)}</span><span><b>{total}</b> खबरें</span></div>
  <div class="chips">{chips}</div>
</div></div></body></html>"""


# ---------------------------------------------------------------- rendering
_PW = None


def _browser():
    global _PW
    if _PW:
        return _PW[1]
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True, timeout=300)
        from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    browser = None
    for kw in ({"channel": "chrome"}, {}):  # GitHub par Chrome pehle se hota hai
        try:
            browser = pw.chromium.launch(**kw)
            break
        except Exception:
            continue
    if browser is None:
        subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"],
                       check=True, timeout=600)
        browser = pw.chromium.launch()
    _PW = (pw, browser)
    return browser


def render(html_str):
    """HTML -> PNG file path"""
    page = _browser().new_page(viewport={"width": 800, "height": 800}, device_scale_factor=1.5)
    try:
        page.set_content(html_str, wait_until="networkidle", timeout=30000)
    except Exception:
        pass  # kuch photo na aaye to bhi chalo
    try:
        page.evaluate("document.fonts.ready")
    except Exception:
        pass
    out = tempfile.mktemp(suffix=".png")
    page.locator("#card").screenshot(path=out)
    page.close()
    return out


def close():
    global _PW
    if _PW:
        try:
            _PW[1].close()
            _PW[0].stop()
        except Exception:
            pass
        _PW = None
