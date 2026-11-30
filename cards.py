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
#card { width: 980px; padding: 22px; background: #eef1f5; }
.box { background: #fff; border-radius: 22px; padding: 26px 30px 10px; box-shadow: 0 1px 3px rgba(0,0,0,.08); }
.boxhead { display: flex; align-items: center; justify-content: space-between;
           padding-bottom: 16px; border-bottom: 1.5px solid #dadce0; }
.boxhead h2 { font-size: 30px; font-weight: 600; letter-spacing: -.2px; }
.boxhead h2 .chev { color: #5f6368; margin-left: 8px; font-weight: 500; }
.boxhead .date { font-size: 19px; color: #5f6368; }
.grid { display: grid; grid-template-columns: 1fr 1fr; }
.item { display: flex; gap: 18px; padding: 22px 0; border-bottom: 1px solid #e8eaed; min-height: 170px; }
.item:nth-child(odd) { padding-right: 26px; border-right: 1px solid #e8eaed; }
.item:nth-child(even) { padding-left: 26px; }
.item.last { border-bottom: none; }
.grid.one { grid-template-columns: 1fr; }
.grid.one .item { border-right: none; padding-right: 0; }
.txt { flex: 1; display: flex; flex-direction: column; }
.src { display: flex; align-items: center; gap: 9px; font-size: 19px; font-weight: 600; color: #202124; margin-bottom: 8px; }
.logo { width: 26px; height: 26px; border-radius: 7px; color: #fff; font-size: 15px; font-weight: 700;
        display: flex; align-items: center; justify-content: center; }
.num { color: #9aa0a6; font-weight: 500; }
.hl { font-size: 24px; line-height: 1.38; font-weight: 500; color: #1a0dab; flex: 1;
      display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.meta { margin-top: 10px; font-size: 17px; color: #5f6368; display: flex; flex-wrap: wrap; gap: 6px 10px; align-items: center; }
.tag { padding: 2px 10px; border-radius: 20px; font-size: 15px; font-weight: 600; }
.tag.red { background: #fce8e6; color: #c5221f; } .tag.org { background: #fef3e0; color: #b06000; }
.tag.gry { background: #f1f3f4; color: #3c4043; } .tag.sw { background: #e8f0fe; color: #1967d2; }
.thumb { width: 128px; height: 128px; border-radius: 16px; overflow: hidden; flex: none;
         background: linear-gradient(135deg, #dfe6ef, #c3cfdd); display: flex; align-items: center; justify-content: center;
         font-size: 44px; color: #fff; font-weight: 700; }
.thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
.foot { text-align: right; font-size: 15px; color: #9aa0a6; padding: 12px 4px 0; }

/* header banner */
.ban { background: #183a2f; border-radius: 24px; padding: 36px 40px 30px; color: #fff; border-top: 7px solid #c9a96e; }
.kick { color: #d8b878; font-size: 20px; font-weight: 600; }
.ban h1 { font-size: 50px; line-height: 1.2; font-weight: 700; margin: 14px 0 8px; }
.ban .sub { font-size: 22px; color: #d6e2dc; }
.ban hr { border: none; border-top: 1px solid rgba(255,255,255,.18); margin: 26px 0 20px; }
.row { display: flex; justify-content: space-between; font-size: 21px; color: #e6eee9; }
.chips { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 22px; }
.chip { background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.18); border-radius: 30px;
        padding: 6px 16px; font-size: 19px; }
.chip b { color: #d8b878; margin-left: 4px; }
.chip.q { opacity: .55; }
.brk { background: #c5221f; color: #fff; border-radius: 22px 22px 0 0; padding: 16px 30px; font-size: 26px; font-weight: 700; letter-spacing: .5px; }
.box.b { border-radius: 0 0 22px 22px; }
</style>
"""


def og_image(url):
    """Akhbar ke page se uski mukhya photo (og:image) ka link."""
    if not url or "news.google.com" in url:
        return None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "hi,en;q=0.8"})
        with urllib.request.urlopen(req, timeout=12) as r:
            raw = r.read(400_000).decode("utf-8", errors="ignore")
        for pat in (r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]+content=["\']([^"\']+)',
                    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image',
                    r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)'):
            m = re.search(pat, raw, re.IGNORECASE)
            if m:
                img = html.unescape(m.group(1)).strip()
                if img.startswith("//"):
                    img = "https:" + img
                if img.startswith("http"):
                    return img
    except Exception as e:
        print(f"[warn] og:image nahi mila: {url[:60]} :: {e}", file=sys.stderr)
    return None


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
    <div class="meta">{tags}<span>{_e(it['ago'])}</span></div>
  </div>
  <div class="thumb" style="background:linear-gradient(135deg,{col}55,{col}aa)">{_e(first)}{thumb}</div>
</div>"""


def district_html(name, date_str, items, breaking=False):
    n = len(items)
    last_from = n - (2 if n % 2 == 0 else 1)
    body = "".join(item_html(it, i + 1, last=(i >= last_from)) for i, it in enumerate(items))
    grid_cls = "grid" if n > 1 else "grid one"
    top = '<div class="brk">🚨 ब्रेकिंग न्यूज़</div>' if breaking else ""
    return f"""<!doctype html><html><head><meta charset="utf-8">{FONT_CSS}</head><body>
<div id="card">{top}<div class="box{' b' if breaking else ''}">
  <div class="boxhead"><h2>{_e(name)} की राजनीतिक खबरें<span class="chev">›</span></h2>
       <span class="date">{_e(date_str)}</span></div>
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
    page = _browser().new_page(viewport={"width": 1024, "height": 800}, device_scale_factor=1.4)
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
