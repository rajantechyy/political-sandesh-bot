#!/usr/bin/env python3
"""
Political Sandesh Gorakhpur - muft Telegram news bot.

Google News (RSS) se Gorakhpur zone ke 10 zilon / 62 vidhan sabha seaton ki
RAJNEETIK khabrein uthata hai, sirf bharosemand akhbaron/channels ki, aur
Telegram channel par bhejta hai.

Modes:
  python bot.py digest     -> subah/shaam ka poora brief (zila-wise)
  python bot.py breaking   -> pichhle ~3 ghante ki badi khabar ho to turant alert
  python bot.py test       -> channel par ek test message
  python bot.py chatid     -> private channel ka chat id nikalne ke liye

Environment:
  TELEGRAM_BOT_TOKEN   BotFather se mila token
  TELEGRAM_CHAT_ID     @channel_username  ya  -100xxxxxxxxxx
  DRY_RUN=1            Telegram par bhejne ke bajay screen par dikhaye
"""

import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from seats import DISTRICTS

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime.now(timezone.utc)
STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "seen.json")
UA = "Mozilla/5.0 (compatible; PoliticalSandeshBot/1.0)"

# ---------------------------------------------------------------- sources
# Sirf inhi sources ki khabar jayegi (naam ka koi bhi hissa match ho). Accuracy ke liye.
TRUSTED_SOURCES = [
    "amar ujala", "dainik jagran", "jagran", "hindustan", "live hindustan",
    "navbharat times", "times of india", "hindustan times", "indian express",
    "the hindu", "ndtv", "aaj tak", "aajtak", "abp", "zee news", "news18",
    "india tv", "tv9", "dainik bhaskar", "bhaskar", "patrika", "etv bharat",
    "theprint", "the print", "pti", "press trust", "ani", "ians", "up tak",
    "uptak", "jansatta", "outlook", "deccan herald", "the statesman",
    "republic", "lalluram", "news nation", "india today", "economic times",
    "business standard", "the tribune", "tribune", "first post", "firstpost",
    "the quint", "quint", "scroll", "mint", "livemint", "prabhat khabar",
    "swatantra bharat", "dynamite news",
]

# ---------------------------------------------------------------- keywords
# Khabar rajneetik tabhi maani jayegi jab title mein inmein se kuch ho.
POLITICAL_HI = [
    "भाजपा", "बीजेपी", "सपा", "समाजवादी", "बसपा", "कांग्रेस", "निषाद पार्टी",
    "सुभासपा", "अपना दल", "रालोद", "एआईएमआईएम", "आजाद समाज पार्टी", "भीम आर्मी",
    "विधायक", "सांसद", "मंत्री", "मुख्यमंत्री", "सीएम", "योगी", "अखिलेश",
    "मायावती", "राहुल गांधी", "प्रियंका", "मोदी", "प्रधानमंत्री", "रवि किशन",
    "चुनाव", "चुनावी", "प्रत्याशी", "टिकट", "उम्मीदवार", "मतदाता", "मतदान",
    "एसआईआर", "नामांकन", "जिलाध्यक्ष", "प्रदेश अध्यक्ष", "राष्ट्रीय अध्यक्ष",
    "पार्षद", "महापौर", "मेयर", "नगर निगम", "पालिका अध्यक्ष", "जिला पंचायत",
    "ब्लॉक प्रमुख", "ग्राम प्रधान", "राजनीति", "राजनीतिक", "सियासी", "सियासत",
    "दल-बदल", "दलबदल", "इस्तीफा", "घोषणापत्र", "जनसभा", "रैली", "पीडीए",
    "विधानसभा", "लोकसभा", "राज्यसभा", "विधान परिषद", "एमएलसी", "पूर्व मंत्री",
    "पूर्व विधायक", "पूर्व सांसद", "नेता", "राज्यमंत्री", "प्रभारी मंत्री",
]
POLITICAL_EN = [
    "bjp", "samajwadi", "bsp", "congress", "nishad party", "sbsp", "apna dal",
    "aimim", "mla", "mlas", "mp", "mps", "minister", "cm", "yogi", "akhilesh",
    "mayawati", "rahul gandhi", "priyanka", "modi", "ravi kishan", "election",
    "elections", "poll", "polls", "ticket", "candidate", "councillor",
    "councilor", "mayor", "politics", "political", "rally", "manifesto",
    "lok sabha", "assembly", "rajya sabha", "mlc", "sir", "voter", "voters",
]

# Breaking ke liye "badi" khabar ke shabd (niyukti, dal-badal, istifa, viral, aadi)
BIG_HI = [
    "इस्तीफा", "इस्तीफे", "निलंबित", "बर्खास्त", "निष्कासित", "पार्टी से निकाले",
    "नियुक्त", "मनोनीत", "नियुक्ति", "बनाए गए", "बनाया गया", "बने जिलाध्यक्ष",
    "जिलाध्यक्ष बने", "अध्यक्ष बने", "मंत्री बने", "टिकट", "प्रत्याशी घोषित",
    "उम्मीदवार घोषित", "में शामिल", "पार्टी छोड़", "का दामन", "गिरफ्तार",
    "निधन", "एफआईआर", "मुकदमा दर्ज", "लाठीचार्ज", "बवाल", "वायरल",
    "सोशल मीडिया", "पोस्ट पर", "विवादित बयान", "बड़ा झटका",
]
BIG_EN = [
    "resign", "resigns", "resigned", "suspended", "expelled", "appointed",
    "nominated", "ticket", "joins", "joined", "quits", "arrested",
    "fir", "dies", "passes away", "viral", "controversial", "setback",
]

# Ek hi naam ke kai jagah hone wale seat-naam: inhe tabhi maana jayega jab zila bhi likha ho
AMBIGUOUS = {"गोपालपुर", "लालगंज", "मधुबन", "रुद्रपुर", "रामपुर कारखाना", "बांसी",
             "Gopalpur", "Lalganj", "Madhuban", "Rudrapur", "Bansi", "Mau", "Hata",
             "Itwa", "Sagri", "Siswa", "Khadda"}

DEV = "ऀ-ॿ"


def hi_regex(words, full_word=False):
    # Hindi: aage koi Devanagari akshar na ho (taaki 'प्रधान' 'अप्रधान' na pakde).
    tail = f"(?![{DEV}])" if full_word else ""
    alts = "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))
    return re.compile(f"(?<![{DEV}])(?:{alts}){tail}")


def en_regex(words):
    alts = "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))
    return re.compile(rf"\b(?:{alts})\b", re.IGNORECASE)


RX_POL_HI, RX_POL_EN = hi_regex(POLITICAL_HI), en_regex(POLITICAL_EN)
RX_BIG_HI, RX_BIG_EN = hi_regex(BIG_HI), en_regex(BIG_EN)


def is_political(t):
    return bool(RX_POL_HI.search(t) or RX_POL_EN.search(t))


def is_big(t):
    return bool(RX_BIG_HI.search(t) or RX_BIG_EN.search(t))


# Location matchers: district -> (regex for district names, [(seat label, regex, ambiguous)])
LOC = {}
for dname, d in DISTRICTS.items():
    d_rx_hi = hi_regex(d["hi"], full_word=True)
    d_rx_en = en_regex([dname, dname.replace(" ", "")])
    seats = []
    for num, en, his in d["seats"]:
        names_hi = [h for h in his]
        pat = hi_regex(names_hi, full_word=True).pattern
        if en.lower() not in (dname.lower(), "mau"):  # 'Deoria' seat = 'Deoria' zila, isliye sirf Hindi 'सदर'
            pat += "|" + en_regex([en]).pattern
        rx = re.compile(pat, re.IGNORECASE)
        amb = en in AMBIGUOUS or any(h in AMBIGUOUS for h in his)
        seats.append((f"{his[0]} ({num})", rx, amb))
    LOC[dname] = (d_rx_hi, d_rx_en, seats)


def locate(title, hint_district=None):
    """Title mein kaunsa zila / kaunsi seat hai. (district, [seats]) ya (None, [])"""
    for dname, (rx_hi, rx_en, seats) in LOC.items():
        d_hit = bool(rx_hi.search(title) or rx_en.search(title))
        seat_hits = []
        for label, rx, amb in seats:
            if rx.search(title) and (not amb or d_hit or hint_district == dname):
                seat_hits.append(label)
        if d_hit or seat_hits:
            return dname, seat_hits
    return None, []


# ---------------------------------------------------------------- fetching
def gnews(query, lang="hi"):
    if lang == "hi":
        params = {"q": query, "hl": "hi", "gl": "IN", "ceid": "IN:hi"}
    else:
        params = {"q": query, "hl": "en-IN", "gl": "IN", "ceid": "IN:en"}
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=25) as r:
                return parse_rss(r.read())
        except Exception as e:  # network hiccup: thoda ruk kar dobara
            print(f"[warn] fetch fail ({attempt+1}/3): {query[:60]} :: {e}", file=sys.stderr)
            time.sleep(2 + attempt * 3)
    return []


def parse_rss(raw):
    out = []
    root = ET.fromstring(raw)
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        src_el = it.find("source")
        source = (src_el.text or "").strip() if src_el is not None else ""
        try:
            pub = parsedate_to_datetime(it.findtext("pubDate") or "")
            if pub.tzinfo is None:
                pub = pub.replace(tzinfo=timezone.utc)
        except Exception:
            continue
        if source and title.endswith(" - " + source):
            title = title[: -len(" - " + source)].strip()
        out.append({"title": html.unescape(title), "link": link, "source": source, "pub": pub})
    return out


def trusted(source):
    s = source.lower()
    return any(t in s for t in TRUSTED_SOURCES)


def norm_key(title):
    t = re.sub(r"^[\w\s]{2,25} news\s*[:\-]\s*", "", title, flags=re.IGNORECASE)
    t = re.sub(r"[^\w\s\u0900-\u097F]", " ", t.lower())
    t = re.sub(r"[\u0964\u0965]", " ", t)  # Hindi purn viram
    return " ".join(t.split())


def tokens(title):
    return set(w for w in norm_key(title).split() if len(w) > 2)


def build_queries(mode):
    hrs = "1d" if mode == "digest" else "3h"
    pol_hi = "(भाजपा OR सपा OR बसपा OR कांग्रेस OR विधायक OR सांसद OR मंत्री OR चुनाव OR नेता OR राजनीति)"
    pol_en = "(BJP OR SP OR BSP OR Congress OR MLA OR MP OR minister OR election OR politics)"
    qs = []
    for dname, d in DISTRICTS.items():
        names = " OR ".join(f'"{h}"' for h in d["hi"])
        qs.append((f"({names}) {pol_hi} when:{hrs}", "hi", dname))
        qs.append((f'"{dname}" {pol_en} when:{hrs}', "en", dname))
        if mode == "digest":
            for num, en, his in d["seats"]:
                qs.append((f'"{his[0]}" {d["hi"][0]} when:{hrs}', "hi", dname))
    return qs


def collect(mode, since):
    raw = []
    for q, lang, dname in build_queries(mode):
        for item in gnews(q, lang):
            item["hint"] = dname
            raw.append(item)
        time.sleep(0.6)

    clusters = []  # har cluster = ek khabar, kai sources
    for it in sorted(raw, key=lambda x: x["pub"]):
        if it["pub"] < since or it["pub"] > NOW + timedelta(minutes=10):
            continue
        if not trusted(it["source"]):
            continue
        if not is_political(it["title"]):
            continue
        dname, seats = locate(it["title"], it["hint"])
        if not dname:
            continue
        tk = tokens(it["title"])
        home = None
        for c in clusters:
            inter = len(tk & c["tokens"])
            union = len(tk | c["tokens"]) or 1
            small = min(len(tk), len(c["tokens"])) or 1
            if norm_key(it["title"]) == c["key"] or inter / union >= 0.5 or inter / small >= 0.75:
                home = c
                break
        if home:
            if it["source"] not in [s for s, _ in home["sources"]]:
                home["sources"].append((it["source"], it["link"]))
            home["seats"] = sorted(set(home["seats"]) | set(seats))
        else:
            clusters.append({
                "key": norm_key(it["title"]), "tokens": tk, "title": it["title"],
                "district": dname, "seats": seats, "pub": it["pub"],
                "sources": [(it["source"], it["link"])],
            })
    for c in clusters:
        c["id"] = hashlib.sha1(c["key"].encode()).hexdigest()[:16]
    return clusters


# ---------------------------------------------------------------- state
def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            st = json.load(f)
    except Exception:
        st = {}
    st.setdefault("breaking_seen", {})
    st.setdefault("digest_seen", {})
    st.setdefault("last_digest", None)
    return st


def save_state(st):
    cutoff = (NOW - timedelta(days=4)).isoformat()
    for k in ("breaking_seen", "digest_seen"):
        st[k] = {i: ts for i, ts in st[k].items() if ts >= cutoff}
    st.pop("seen", None)
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1, sort_keys=True)


# ---------------------------------------------------------------- telegram
def tg(method, payload):
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        sys.exit("TELEGRAM_BOT_TOKEN set nahi hai")
    data = urllib.parse.urlencode(payload).encode()
    url = f"https://api.telegram.org/bot{token}/{method}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="ignore")
            if e.code == 429:
                wait = json.loads(body).get("parameters", {}).get("retry_after", 5)
                time.sleep(wait + 1)
                continue
            sys.exit(f"Telegram error {e.code}: {body}")
        except Exception as e:
            print(f"[warn] telegram retry: {e}", file=sys.stderr)
            time.sleep(3)
    sys.exit("Telegram par bhej nahi paaye")


def send(text):
    if os.environ.get("DRY_RUN") == "1":
        print("=" * 60 + "\n" + text + "\n")
        return
    chat = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not chat:
        sys.exit("TELEGRAM_CHAT_ID set nahi hai")
    # 4096 ki seema: lines ke hisaab se tukde
    chunks, cur = [], ""
    for line in text.split("\n"):
        if len(cur) + len(line) + 1 > 3900:
            chunks.append(cur)
            cur = ""
        cur += line + "\n"
    if cur.strip():
        chunks.append(cur)
    for ch in chunks:
        tg("sendMessage", {"chat_id": chat, "text": ch, "parse_mode": "HTML",
                           "disable_web_page_preview": "true"})
        time.sleep(1)


def esc(s):
    return html.escape(s, quote=False)


def fmt_item(c, with_district=False):
    clean = re.sub(r"^[A-Za-z ]{3,25} News\s*[:\-]\s*", "", c["title"])
    title = esc(clean)
    seat = f"  🏛️ {esc(', '.join(c['seats']))}" if c["seats"] else ""
    dist = f"📍 {esc(DISTRICTS[c['district']]['hi'][0])}  " if with_district else ""
    srcs = ", ".join(f'<a href="{html.escape(l, quote=True)}">{esc(s)}</a>' for s, l in c["sources"][:3])
    t = c["pub"].astimezone(IST).strftime("%d %b, %I:%M %p")
    return f"• {dist}<b>{title}</b>{seat}\n   — {srcs} · {t}"


# ---------------------------------------------------------------- modes
def run_digest():
    st = load_state()
    last = datetime.fromisoformat(st["last_digest"]) if st["last_digest"] else None
    since = last if last and NOW - last < timedelta(hours=16) else NOW - timedelta(hours=13)
    since -= timedelta(minutes=30)  # thoda overlap, duplicate state se rukega
    clusters = [c for c in collect("digest", since) if c["id"] not in st["digest_seen"]]

    now_ist = NOW.astimezone(IST)
    label = "☀️ Subah ka Brief" if now_ist.hour < 14 else "🌙 Shaam ka Brief"
    head = (f"🗳️ <b>Political Sandesh Gorakhpur – {label}</b>\n"
            f"📅 {now_ist.strftime('%d %b %Y, %I:%M %p')} | 10 zile · 62 seatein\n")

    if not clusters:
        send(head + "\nPichhle brief ke baad zone mein koi khaas rajneetik khabar nahi aayi.")
    else:
        by_d = {}
        for c in clusters:
            by_d.setdefault(c["district"], []).append(c)
        # sabse zyada sources wali khabrein = top
        top = sorted(clusters, key=lambda c: (len(c["sources"]), c["pub"]), reverse=True)[:3]
        lines = [head, "🔥 <b>Top khabrein</b>"]
        lines += [fmt_item(c, with_district=True) for c in top]
        top_ids = {c["id"] for c in top}
        for dname in sorted(by_d, key=lambda d: -len(by_d[d])):
            rest = [c for c in sorted(by_d[dname], key=lambda c: c["pub"], reverse=True)
                    if c["id"] not in top_ids][:10]
            if not rest:
                continue
            lines.append(f"\n📍 <b>{esc(DISTRICTS[dname]['hi'][0])} ({esc(dname)})</b>")
            lines += [fmt_item(c) for c in rest]
        quiet = [DISTRICTS[d]["hi"][0] for d in DISTRICTS if d not in by_d]
        if quiet:
            lines.append(f"\n😶 Koi khaas khabar nahi: {esc(', '.join(quiet))}")
        lines.append("\n<i>Sirf bharosemand akhbaron/channels ki khabrein. Link khol kar poori khabar padhein.</i>")
        send("\n".join(lines))

    for c in clusters:
        st["digest_seen"][c["id"]] = NOW.isoformat()
    st["last_digest"] = NOW.isoformat()
    save_state(st)
    print(f"digest: {len(clusters)} khabrein")


def run_breaking():
    st = load_state()
    clusters = collect("breaking", NOW - timedelta(hours=3))
    picks = []
    for c in clusters:
        if c["id"] in st["breaking_seen"]:
            continue
        if is_big(c["title"]) or len(c["sources"]) >= 3:
            picks.append(c)
    picks = sorted(picks, key=lambda c: c["pub"], reverse=True)[:5]
    for c in picks:
        send(f"🚨 <b>BREAKING | {esc(DISTRICTS[c['district']]['hi'][0])}</b>\n\n" + fmt_item(c))
        st["breaking_seen"][c["id"]] = NOW.isoformat()
    # jo dikh gayi par badi nahi thi, unhe bhi yaad rakho taaki baar-baar na jaanchein
    save_state(st)
    print(f"breaking: {len(picks)} alert")


def run_test():
    send("✅ <b>Political Sandesh Gorakhpur</b> bot jud gaya hai.\n"
         "Subah 7:30 aur shaam 6:30 baje brief aayega, aur badi rajneetik khabar par turant 🚨 BREAKING.")


def run_chatid():
    res = tg("getUpdates", {"allowed_updates": json.dumps(["channel_post", "message"])})
    seen = set()
    for u in res.get("result", []):
        msg = u.get("channel_post") or u.get("message") or {}
        ch = msg.get("chat", {})
        if ch and ch.get("id") not in seen:
            seen.add(ch.get("id"))
            print(f"CHAT ID: {ch.get('id')}   naam: {ch.get('title') or ch.get('username')}")
    if not seen:
        print("Kuch nahi mila. Bot ko channel ka admin banayein, channel mein koi bhi message post karein, phir dobara chalayein.")


if __name__ == "__main__":
    mode = (sys.argv[1] if len(sys.argv) > 1 else "digest").lower()
    {"digest": run_digest, "breaking": run_breaking, "test": run_test,
     "chatid": run_chatid}.get(mode, run_digest)()
