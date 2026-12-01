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
    # प्रचार / संगठन
    "रोड शो", "रोडशो", "पदयात्रा", "जनसंपर्क", "जनसंवाद", "जन चौपाल", "कार्यकर्ता सम्मेलन",
    "बूथ", "पन्ना प्रमुख", "शक्ति केंद्र", "सदस्यता अभियान", "मोर्चा", "प्रकोष्ठ",
    "संगठन", "पार्टी कार्यालय", "उपचुनाव", "प्रचार", "जनाधार", "गठबंधन", "विपक्ष",
    # बड़े नेता
    "केशव मौर्य", "केशव प्रसाद मौर्य", "ब्रजेश पाठक", "पंकज चौधरी", "राजभर",
    "संजय निषाद", "अनुप्रिया पटेल", "शिवपाल", "चंद्रशेखर आजाद", "अमित शाह",
    "नड्डा", "डिंपल यादव", "आजम खान", "ओवैसी",
]
POLITICAL_EN = [
    "bjp", "samajwadi", "bsp", "congress", "nishad party", "sbsp", "apna dal",
    "aimim", "mla", "mlas", "mp", "mps", "minister", "cm", "yogi", "akhilesh",
    "mayawati", "rahul gandhi", "priyanka", "modi", "ravi kishan", "election",
    "elections", "poll", "polls", "ticket", "candidate", "councillor",
    "councilor", "mayor", "politics", "political", "rally", "manifesto",
    "lok sabha", "assembly", "rajya sabha", "mlc", "sir", "voter", "voters",
    "roadshow", "road show", "padyatra", "campaign", "booth", "bypoll", "by-election",
    "defection", "alliance", "opposition", "keshav maurya", "rajbhar", "sanjay nishad",
    "anupriya patel", "shivpal", "chandrashekhar azad", "amit shah", "owaisi",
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


# Sarkari yojnaon ke naam (inmein 'मुख्यमंत्री/प्रधानमंत्री' aata hai par khabar rajneetik nahi hoti)
SCHEMES = re.compile(r"(मुख्यमंत्री|प्रधानमंत्री|सीएम)\s*(सामूहिक विवाह|आवास|कन्या सुमंगला|युवा|किसान|आरोग्य|स्वनिधि|जन आरोग्य|ग्रामीण सड़क|सड़क|उद्यमी|अभ्युदय|डैशबोर्ड|हेल्पलाइन|फेलोशिप|पेंशन|राहत कोष|योजना)")


def is_political(t):
    t = SCHEMES.sub(" ", t)
    return bool(RX_POL_HI.search(t) or RX_POL_EN.search(t))


# 'बांसी विधानसभा चुनाव 2027' jaise profile/explainer page, khabar nahi
GENERIC = re.compile(
    r"(विधानसभा|सीट|assembly|constituency|election)\s*(चुनाव|सीट|election|result|results)?\s*(20\d\d)?\s*$"
    r"|चुनाव परिणाम|election result|विधानसभा सीट का|कौन जीता|who won|candidate list|प्रत्याशियों की सूची|पूरी जानकारी|जानें सबकुछ",
    re.IGNORECASE)


def is_real_news(title):
    words = title.split()
    if len(words) < 6:
        return False
    return not GENERIC.search(title)


def clean_title(title):
    t = re.sub(r"^[A-Za-z ]{3,25} News\s*[:\-]\s*", "", title).strip()
    if re.search(r"(\.\.\.|…)\s*$", t):
        # Google ne headline kaati hai: aakhri adhoora shabd hata kar "…" lagao
        t = re.sub(r"\s*(\.\.\.|…)\s*$", "", t)
        if " " in t:
            t = t.rsplit(" ", 1)[0]
        t = re.sub(r"[;,:\-–]\s*$", "", t).strip() + "…"
        return t
    t = re.sub(r"[;,:\-–]\s*$", "", t).strip()
    if len(t) > 220:
        t = t[:220].rsplit(" ", 1)[0] + "…"
    return t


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
    words = norm_key(re.sub(r"\S*(\.\.\.|…)\s*$", "", title)).split()
    return set(w for w in words if len(w) > 2)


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
        if not is_political(it["title"]) or not is_real_news(it["title"]):
            continue
        dname, seats = locate(it["title"], it["hint"])
        if not dname:
            continue
        tk = tokens(it["title"])
        home = None
        for c in clusters:
            if c["district"] != dname:
                continue
            inter = len(tk & c["tokens"])
            union = len(tk | c["tokens"]) or 1
            small = min(len(tk), len(c["tokens"])) or 1
            if norm_key(it["title"]) == c["key"] or inter / union >= 0.45 or inter / small >= 0.6:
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
    try:
        prune_share(st)
    except Exception as e:
        print(f"[warn] purani share files: {e}", file=sys.stderr)
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, separators=(",", ":"))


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


def send(text, silent=False):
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
                           "disable_web_page_preview": "true",
                           "disable_notification": "true" if silent else "false"})
        time.sleep(1)


def send_card(text, url, silent=True):
    """Ek khabar ka message. Telegram article ki photo + preview chhote dabbe mein daayein dikhata hai."""
    if os.environ.get("DRY_RUN") == "1":
        print("-" * 40 + f"\n[preview: {url}] silent={silent}\n" + text + "\n")
        return
    chat = os.environ.get("TELEGRAM_CHAT_ID", "")
    opts = {"url": url, "prefer_small_media": True, "show_above_text": False}
    tg("sendMessage", {"chat_id": chat, "text": text, "parse_mode": "HTML",
                       "link_preview_options": json.dumps(opts),
                       "disable_notification": "true" if silent else "false"})
    time.sleep(1.2)


def send_photo(png_path, caption="", buttons=None, silent=True):
    """Tasveer + neeche 'पूरी खबर' buttons."""
    if os.environ.get("DRY_RUN") == "1":
        print(f"[PHOTO {png_path}] silent={silent}\n{caption}\nbuttons={buttons}\n")
        return
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    fields = {"chat_id": os.environ.get("TELEGRAM_CHAT_ID", ""), "caption": caption,
              "parse_mode": "HTML", "disable_notification": "true" if silent else "false"}
    if buttons:
        fields["reply_markup"] = json.dumps({"inline_keyboard": [[b] for b in buttons]}, ensure_ascii=False)
    boundary = "----psbot" + hashlib.sha1(png_path.encode()).hexdigest()[:12]
    body = b""
    for k, v in fields.items():
        body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n").encode()
    with open(png_path, "rb") as f:
        img = f.read()
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"card.png\"\r\n"
             f"Content-Type: image/png\r\n\r\n").encode() + img + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendPhoto", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                r.read()
            break
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="ignore")
            if e.code == 429:
                time.sleep(json.loads(txt).get("parameters", {}).get("retry_after", 5) + 1)
                continue
            raise RuntimeError(f"sendPhoto {e.code}: {txt}")
    time.sleep(1.2)


# Google News ka link asli akhbar ke link mein badalna (taaki photo aur sahi page khule)
_DECODER = None


def real_url(gurl):
    global _DECODER
    if "news.google.com" not in gurl or os.environ.get("DRY_RUN") == "1":
        return gurl
    _load_decoder()
    if not _DECODER:
        DECODE_STATS["fail"] += 1
        return gurl
    return _decode(gurl)


def _load_decoder():
    global _DECODER
    if _DECODER is None:
        try:
            from googlenewsdecoder import gnewsdecoder
        except ImportError:
            try:
                import subprocess
                subprocess.run([sys.executable, "-m", "pip", "install", "-q", "googlenewsdecoder"],
                               check=True, timeout=180)
                from googlenewsdecoder import gnewsdecoder
            except Exception as e:
                print(f"[warn] decoder nahi mila: {e}", file=sys.stderr)
                gnewsdecoder = False
        _DECODER = gnewsdecoder
    return _DECODER


def _decode(gurl):
    why = ""
    for attempt in range(3):  # Google kabhi 'thoda ruko' bolta hai: ruk kar dobara
        try:
            r = _DECODER(gurl, interval=1 + attempt * 2)
            # decoder kabhi "status" aur kabhi "success" naam se jawab deta hai: dono maano
            if r and (r.get("status") or r.get("success")) and r.get("decoded_url"):
                DECODE_STATS["ok"] += 1
                return r["decoded_url"]
            why = (r or {}).get("message") or str(r)
        except Exception as e:
            why = repr(e)
        time.sleep(2 + attempt * 4)
    DECODE_STATS["fail"] += 1
    print(f"[warn] asli link nahi mila ({why[:200]}): {gurl[:90]}", file=sys.stderr)
    return gurl


DECODE_STATS = {"ok": 0, "fail": 0}


def ago(dt):
    mins = max(1, int((NOW - dt).total_seconds() // 60))
    if mins < 60:
        return f"{mins} मिनट पहले"
    hrs = mins // 60
    if hrs < 24:
        return f"{hrs} घंटे पहले" if hrs > 1 else "1 घंटा पहले"
    return f"{hrs // 24} दिन पहले"


def esc(s):
    return html.escape(s, quote=False)


# ---------------------------------------------------------------- card format
PARTIES = [
    ("भाजपा", r"भाजपा|बीजेपी|\bBJP\b"), ("सपा", r"(?<![\u0900-\u097F])सपा(?![\u0900-\u097F])|समाजवादी|\bSP\b|Samajwadi"),
    ("बसपा", r"बसपा|\bBSP\b"), ("कांग्रेस", r"कांग्रेस|Congress"), ("सुभासपा", r"सुभासपा|\bSBSP\b"),
    ("निषाद पार्टी", r"निषाद पार्टी|Nishad Party"), ("अपना दल", r"अपना दल|Apna Dal"),
    ("आसपा", r"आजाद समाज पार्टी|आसपा|भीम आर्मी"), ("AIMIM", r"एआईएमआईएम|ओवैसी|AIMIM"),
]
CATEGORIES = [  # (label, keywords) - pehla match jeetega
    ("🔄 दल-बदल", r"में शामिल|का दामन|पार्टी छोड़|छोड़कर|छोड़ी|ज्वाइन|\bjoins?\b|\bquits?\b"),
    ("❌ इस्तीफा / कार्रवाई", r"इस्तीफ|निलंबित|निष्कासित|बर्खास्त|पार्टी से निकाल|resign|suspend|expel"),
    ("🪑 नियुक्ति", r"नियुक्त|मनोनीत|बनाए गए|बनाया गया|जिलाध्यक्ष बने|अध्यक्ष बने|मंत्री बने|appointed|nominated"),
    ("🎟️ टिकट / चुनाव", r"टिकट|प्रत्याशी|उम्मीदवार|चुनाव|मतदाता|मतदान|एसआईआर|बूथ|नामांकन|election|poll|ticket|voter"),
    ("📱 सोशल मीडिया", r"वायरल|सोशल मीडिया|पोस्ट|वीडियो|viral"),
    ("✊ धरना / विरोध", r"धरना|प्रदर्शन|घेराव|ज्ञापन|विरोध|हंगामा|बवाल|protest"),
    ("🗣️ बयान / हमला", r"बोले|कहा|हमला|निशाना|तंज|आरोप|पलटवार|बयान|slams|attacks|says"),
    ("🚗 दौरा / कार्यक्रम", r"दौरा|पहुंचे|सम्मेलन|जनसभा|रैली|बैठक|चौपाल|लोकार्पण|शिलान्यास|उद्घाटन|शुभारंभ|सुनीं|visit|rally"),
]
HI_MONTHS = ["जनवरी", "फरवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त",
             "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]


def hi_date(dt, with_time=False):
    s = f"{dt.day} {HI_MONTHS[dt.month-1]} {dt.year}"
    if with_time:
        h = dt.hour % 12 or 12
        s += f", {h}:{dt.minute:02d} {'AM' if dt.hour < 12 else 'PM'}"
    return s


def category(t):
    for label, rx in CATEGORIES:
        if re.search(rx, t, re.IGNORECASE):
            return label
    return "🏛️ राजनीति"


def parties_in(t):
    return [name for name, rx in PARTIES if re.search(rx, t)]


def party_switch(t):
    """'भाजपा छोड़कर ... सपा में शामिल' -> ('भाजपा', 'सपा')"""
    frm = to = None
    for name, rx in PARTIES:
        if re.search(f"(?:{rx})\\s*(?:को\\s*)?(?:छोड़|से इस्तीफ)", t):
            frm = name
        if re.search(f"(?:{rx})\\s*(?:में शामिल|का दामन|ज्वाइन|की सदस्यता)", t):
            to = name
    return (frm, to) if to else None


def importance(c):
    if len(c["sources"]) >= 3 or (is_big(c["title"]) and len(c["sources"]) >= 2):
        return "🔴 बड़ी खबर"
    if is_big(c["title"]) or len(c["sources"]) == 2:
        return "🟠 अहम"
    return "🟢 सामान्य"


# ================================================================ DESIGN
# Brief ka design yahan chuniye:  "google"  |  "saaf"  |  "akhbar"  |  "card"
STYLE = "google"
MAX_PER_DISTRICT = 4   # har zile mein zyada se zyada kitni khabrein

SRC_HI = {
    "amar ujala": "अमर उजाला", "dainik jagran": "दैनिक जागरण", "jagran": "दैनिक जागरण",
    "live hindustan": "हिन्दुस्तान", "hindustan times": "हिंदुस्तान टाइम्स", "hindustan": "हिन्दुस्तान",
    "dainik bhaskar": "दैनिक भास्कर", "navbharat times": "नवभारत टाइम्स", "aaj tak": "आज तक",
    "aajtak": "आज तक", "abp": "एबीपी न्यूज़", "patrika": "पत्रिका", "etv bharat": "ईटीवी भारत",
    "news18": "न्यूज़18", "zee news": "ज़ी न्यूज़", "india tv": "इंडिया टीवी", "tv9": "टीवी9",
    "jansatta": "जनसत्ता", "up tak": "यूपी तक", "uptak": "यूपी तक", "ndtv": "एनडीटीवी",
    "times of india": "टाइम्स ऑफ इंडिया", "dynamite news": "डाइनामाइट न्यूज़",
}


def src_hi(name):
    n = name.lower()
    for k, v in SRC_HI.items():
        if k in n:
            return v
    return name


def dot(c):
    imp = importance(c)
    return "🔴" if imp.startswith("🔴") else "🟠" if imp.startswith("🟠") else "⚪"


def meta(c):
    """Ek khabar ki saari jaankari, saaf roop mein."""
    t = c["title"]
    sw = party_switch(t)
    src, link = c["sources"][0]
    more = f" +{len(c['sources'])-1}" if len(c["sources"]) > 1 else ""
    return {
        "dot": dot(c),
        "cat": category(t).split(" ", 1)[1],  # emoji hata kar
        "title": esc(clean_title(t)),
        "switch": f"{esc(sw[0] or '?')} → {esc(sw[1])}" if sw else "",
        "seat": esc(", ".join(x.split(" (")[0] for x in c["seats"])),
        "src": f'<a href="{html.escape(link, quote=True)}">{esc(src_hi(src))}{more} ↗</a>',
        "time": c["pub"].astimezone(IST).strftime("%I:%M %p").lstrip("0"),
        "district": esc(DISTRICTS[c["district"]]["hi"][0]),
    }


def item_saaf(c):
    m = meta(c)
    sub = [x for x in (m["switch"], f"सीट: {m['seat']}" if m["seat"] else "", m["src"]) if x]
    return f"{m['dot']} <b>{m['title']}</b>\n      {' · '.join(sub)}"


def item_card(c):
    m = meta(c)
    top = f"┌ {m['dot']} {m['cat']}" + (f" · सीट: {m['seat']}" if m["seat"] else "")
    body = [f"│ <b>{m['title']}</b>"]
    if m["switch"]:
        body.append(f"│ {m['switch']}")
    return "\n".join([top] + body + [f"└ {m['src']} · {m['time']}"])


def item_akhbar(c, with_district=False):
    m = meta(c)
    seat = f" ({m['seat']})" if m["seat"] else ""
    pre = f"<b>{m['district']}:</b> " if with_district else ""
    return f"{pre}{m['title']}{seat} {m['src']}"


def google_card(c, breaking=False):
    """Google News jaisa: akhbar ka naam, headline (link), chhoti jaankari, kitni der pehle."""
    m = meta(c)
    src, glink = c["sources"][0]
    url = real_url(glink)
    more = f" +{len(c['sources'])-1}" if len(c["sources"]) > 1 else ""
    top = f"📰 <b>{esc(src_hi(src))}</b>{more}  ·  📍 {m['district']}"
    if breaking:
        top = "🚨 <b>ब्रेकिंग</b>  ·  " + top
    tags = [x for x in (f"{m['dot']} {m['cat']}", m["switch"], f"सीट: {m['seat']}" if m["seat"] else "") if x]
    text = (f"{top}\n\n"
            f'<a href="{html.escape(url, quote=True)}"><b>{m["title"]}</b></a>\n\n'
            f"{' · '.join(tags)}\n"
            f"🕐 {ago(c['pub'])}")
    return text, url


_CD = {}


def card_data(c):
    """Image card ke liye ek khabar: asli link, photo, tags. (ek baar banake yaad rakhte hain)"""
    if c["id"] not in _CD:
        _CD[c["id"]] = _card_data(c)
    return _CD[c["id"]]


def _card_data(c):
    m = meta(c)
    src, glink = c["sources"][0]
    url = real_url(glink)
    import cards
    short = re.sub(r"\s*(\.\.\.|…)\s*$", "", c["title"]).strip()
    info = cards.page_info(url, short)
    title = clean_title(c["title"])
    full = (info.get("full_title") or "").strip()
    if full and len(full) >= len(title.rstrip("…")):
        title = clean_title(full) if len(full) <= 220 else full[:220].rsplit(" ", 1)[0] + "…"
    pub = c["pub"]
    real = info.get("published")
    if real and real < pub:  # akhbar ki asli tareekh Google se purani ho to wahi sahi
        pub = real
    c["real_pub"] = real
    return {
        "src": src_hi(src) + (f" +{len(c['sources'])-1}" if len(c["sources"]) > 1 else ""),
        "src_plain": src_hi(src),
        "title": title, "ago": ago(pub), "published": real,
        "img": info.get("img"), "desc": info.get("desc", ""), "dot": m["dot"], "cat": m["cat"],
        "switch": party_switch(c["title"]) and "{} → {}".format(*[x or "?" for x in party_switch(c["title"])]),
        "seat": ", ".join(x.split(" (")[0] for x in c["seats"]), "url": url,
    }


# Kitni purani khabar nahi bhejni (akhbar ke page par likhi asli tareekh se)
FRESH_HOURS_DIGEST = 24
FRESH_HOURS_BREAKING = 6


def is_fresh(c, hours):
    """Page par likhi tareekh 'hours' se purani ho to khabar baasi hai. Tareekh na mile to Google wali maano."""
    real = card_data(c).get("published")
    if real is None:
        return True
    return real >= NOW - timedelta(hours=hours)


# ---------------------------------------------------------------- web app data
APP_DAYS = 7      # app mein kitne din ki khabrein
APP_MAX = 700


def app_add(st, clusters):
    """Web app ke liye khabrein data/seen.json ke 'news' mein jodna."""
    news = {n["id"]: n for n in st.get("news", [])}
    for c in clusters:
        cd = _CD.get(c["id"], {})
        sw = party_switch(c["title"])
        item = {
            "id": c["id"],
            "t": clean_title(c["title"]),
            "d": cd.get("desc", ""),
            "img": cd.get("img") or "",
            "u": cd.get("url") or c["sources"][0][1],
            "s": [{"n": src_hi(n), "u": u} for n, u in c["sources"][:4]],
            "z": c["district"],
            "zh": DISTRICTS[c["district"]]["hi"][0],
            "seat": [x.split(" (")[0] for x in c["seats"]],
            "p": c["pub"].isoformat(),
            "imp": {"🔴": 3, "🟠": 2}.get(dot(c), 1),
            "cat": category(c["title"]).split(" ", 1)[1],
            "sw": f"{sw[0] or '?'} → {sw[1]}" if sw else "",
        }
        old = news.get(c["id"])
        if old:  # purani jaankari na khoyein
            for k in ("d", "img"):
                item[k] = item[k] or old.get(k, "")
            if not cd.get("url"):
                item["u"] = old.get("u", item["u"])
            item["imp"] = max(item["imp"], old.get("imp", 1))
        news[c["id"]] = item
    cutoff = (NOW - timedelta(days=APP_DAYS)).isoformat()
    keep = sorted((n for n in news.values() if n["p"] >= cutoff), key=lambda n: n["p"], reverse=True)
    st["news"] = keep[:APP_MAX]
    st["updated"] = NOW.isoformat()


CARD_MAX = 2  # ek photo mein kitni khabrein (zyada hon to photo lambi hokar dhundhli ho jaati hai)


def caption_for(dname, items, breaking=False, part=None):
    """Photo ke neeche poori khabar, padhne layak (Telegram caption 1024 akshar tak).
    part = (yeh hissa, kul hisse, zile ki kul khabrein)"""
    if breaking:
        tail = ""
    elif part and part[1] > 1:
        tail = f" · {khabar(part[2])} ({part[0]}/{part[1]})"
    else:
        tail = f" · {khabar(len(items))}"
    head = ("🚨 <b>ब्रेकिंग · " if breaking else "📍 <b>") + f"{esc(dname)}</b>" + tail
    budget = 1000 - len(head) - 40
    per = max(120, budget // max(1, len(items)))
    blocks = []
    for i, it in enumerate(items, 1):
        num = "" if len(items) == 1 else f"{i}. "
        b = f"{num}<b>{esc(it['title'])}</b>"
        room = per - len(it["title"]) - 12
        if it.get("desc") and room > 40:
            d = it["desc"] if len(it["desc"]) <= room else it["desc"][:room].rsplit(" ", 1)[0] + "…"
            b += f"\n{esc(d)}"
        blocks.append(b)
    cap = head + "\n\n" + "\n\n".join(blocks) + "\n\n👇 पूरी खबर: नीचे बटन दबाएं"
    while len(cap) > 1024 and blocks:  # suraksha
        blocks = [re.sub(r"\n[^\n]*$", "", b) if "\n" in b else b for b in blocks]
        cap = head + "\n\n" + "\n\n".join(blocks) + "\n\n👇 पूरी खबर: नीचे बटन दबाएं"
        if all("\n" not in b for b in blocks):
            cap = cap[:1020] + "…"
            break
    return cap


def buttons_for(items):
    out = []
    for i, it in enumerate(items, 1):
        short = it["title"] if len(it["title"]) <= 34 else it["title"][:33].rsplit(" ", 1)[0] + "…"
        out.append({"text": f"{i}. {it['src_plain']} · {short}", "url": it["url"]})
    return out


WA_MAX = 2000  # button ke link ki lambai ki seema (bahut lamba link Telegram mana kar sakta hai)


def _wa_len(s):
    return len(urllib.parse.quote(s, safe=""))


# ---------------------------------------------------------------- WhatsApp share page
# Har card ki photo + ek chhota page GitHub Pages par (k/ folder). WhatsApp us page ka
# link dekh kar yahi card preview mein dikhata hai.
SHARE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "k")
SHARE_DAYS = 7


def share_base():
    """https://<owner>.github.io/<repo>/  (GitHub Actions mein apne aap pata chalta hai)"""
    base = os.environ.get("SHARE_BASE_URL", "").strip()
    if base:
        return base.rstrip("/") + "/"
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" not in repo:
        return ""
    owner, name = repo.split("/", 1)
    if name.lower() == f"{owner.lower()}.github.io":
        return f"https://{owner.lower()}.github.io/"
    return f"https://{owner.lower()}.github.io/{name}/"


def _share_image(png_path, out_base):
    """WhatsApp ke liye saaf photo: JPG, 1200px tak chaudi, ~450KB se kam."""
    try:
        try:
            from PIL import Image
        except ImportError:
            import subprocess
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pillow"], check=True, timeout=180)
            from PIL import Image
        im = Image.open(png_path).convert("RGB")
        if im.width > 1200:
            im = im.resize((1200, round(im.height * 1200 / im.width)), Image.LANCZOS)
        out = out_base + ".jpg"
        for q in (92, 88, 82, 75):  # text saaf rahe; WhatsApp ke liye ~450KB tak
            im.save(out, "JPEG", quality=q, optimize=True, progressive=True, subsampling=0)
            if os.path.getsize(out) <= 450_000:
                break
        return out
    except Exception as e:
        print(f"[warn] jpg nahi bana, png hi rakh rahe: {e}", file=sys.stderr)
        import shutil
        out = out_base + ".png"
        shutil.copyfile(png_path, out)
        return out


def _share_html(title, desc, img_url, page_url, dname, items, breaking):
    a = lambda s: html.escape(s or "", quote=True)
    rows = "".join(
        f'<a class="it" href="{a(it["url"])}"><b>{a(it["title"])}</b>'
        f'<span>{a(it.get("src_plain", ""))} · पूरी खबर पढ़ें ↗</span></a>'
        for it in items)
    return f"""<!doctype html>
<html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{a(title)}</title>
<meta name="description" content="{a(desc)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="पॉलिटिकल संदेश · गोरखपुर ज़ोन">
<meta property="og:title" content="{a(title)}">
<meta property="og:description" content="{a(desc)}">
<meta property="og:url" content="{a(page_url)}">
<meta property="og:image" content="{a(img_url)}">
<meta property="og:image:secure_url" content="{a(img_url)}">
<meta property="og:image:alt" content="{a(title)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{a(img_url)}">
<style>
body{{margin:0;background:#eef1f5;font-family:system-ui,'Noto Sans Devanagari',sans-serif;color:#111}}
.w{{max-width:640px;margin:0 auto;padding:14px}}
img{{width:100%;border-radius:14px;display:block}}
.it{{display:block;background:#fff;border-radius:12px;padding:12px 14px;margin-top:10px;text-decoration:none;color:#1a3fb0}}
.it span{{display:block;color:#666;font-size:13px;margin-top:4px}}
.f{{text-align:center;color:#888;font-size:12px;margin:16px 0}}
</style></head><body><div class="w">
<img src="{a(img_url)}" alt="{a(title)}">
{rows}
<div class="f">🗳️ पॉलिटिकल संदेश · गोरखपुर ज़ोन</div>
</div></body></html>
"""


def make_share(st, key, png_path, dname, items, breaking=False):
    """Card ki photo + page k/ mein likhna. Page ka link lautata hai (na ban sake to '')."""
    base = share_base()
    if not base or not png_path or not os.path.exists(png_path):
        return ""
    try:
        os.makedirs(SHARE_DIR, exist_ok=True)
        for ext in (".jpg", ".png", ".html"):  # isi key ki purani files hata do
            p = os.path.join(SHARE_DIR, key + ext)
            if os.path.exists(p):
                os.remove(p)
        img = _share_image(png_path, os.path.join(SHARE_DIR, key))
        img_url = base + "k/" + os.path.basename(img)
        page_url = base + f"k/{key}.html"
        first = items[0]["title"]
        title = (f"🚨 ब्रेकिंग · {dname}: " if breaking else f"📍 {dname}: ") + first
        if len(items) > 1:
            title += f" (+{len(items)-1} खबरें)"
        desc = items[0].get("desc") or " | ".join(it["title"] for it in items[1:3]) or "पॉलिटिकल संदेश · गोरखपुर ज़ोन"
        with open(os.path.join(SHARE_DIR, key + ".html"), "w", encoding="utf-8") as f:
            f.write(_share_html(title, desc, img_url, page_url, dname, items, breaking))
        st.setdefault("share", {})[key] = NOW.isoformat()
        out = os.environ.get("GITHUB_OUTPUT")
        if out:
            with open(out, "a") as f:
                f.write("share=1\n")
        return page_url
    except Exception as e:
        print(f"[warn] share page nahi bana: {e}", file=sys.stderr)
        return ""


def prune_share(st):
    """SHARE_DAYS se purani photo/page hata do, taaki repo halka rahe."""
    cutoff = (NOW - timedelta(days=SHARE_DAYS)).isoformat()
    sh = st.setdefault("share", {})
    for key in [k for k, ts in sh.items() if ts < cutoff]:
        for ext in (".jpg", ".png", ".html"):
            p = os.path.join(SHARE_DIR, key + ext)
            if os.path.exists(p):
                os.remove(p)
        sh.pop(key, None)


def wa_text(dname, items, breaking=False, share_url=""):
    """WhatsApp ke liye wahi khabar, WhatsApp wale bold (*...*) aur poore link ke saath."""
    def plain(s):
        return s.replace("*", "")

    head = (f"🚨 *ब्रेकिंग · {plain(dname)}*" if breaking
            else f"📍 *{plain(dname)}* · {khabar(len(items))}")
    foot = "\n\n🗳️ पॉलिटिकल संदेश · गोरखपुर ज़ोन"

    if share_url:  # ek hi link: WhatsApp usi ka card-preview banayega
        def build_s(tmax=None):
            ts = []
            for i, it in enumerate(items, 1):
                t = plain(it["title"])
                if tmax and len(t) > tmax:
                    t = t[:tmax].rsplit(" ", 1)[0] + "…"
                ts.append(("" if len(items) == 1 else f"{i}. ") + f"*{t}*")
            return head + "\n\n" + "\n\n".join(ts) + f"\n\n🔗 पूरी खबर: {share_url}" + foot

        for tmax in (None, 90, 50):
            txt = build_s(tmax)
            if _wa_len(txt) <= WA_MAX:
                return txt
        return txt

    def build(with_desc, tmax=None):
        blocks = []
        for i, it in enumerate(items, 1):
            num = "" if len(items) == 1 else f"{i}. "
            t = plain(it["title"])
            if tmax and len(t) > tmax:
                t = t[:tmax].rsplit(" ", 1)[0] + "…"
            b = f"{num}*{t}*"
            if with_desc and it.get("desc"):
                d = it["desc"] if len(it["desc"]) <= 160 else it["desc"][:160].rsplit(" ", 1)[0] + "…"
                b += f"\n{plain(d)}"
            b += f"\n🔗 {it['url']}"
            blocks.append(b)
        return head + "\n\n" + "\n\n".join(blocks) + foot

    for opts in ((True, None), (False, None), (False, 70), (False, 40)):
        txt = build(*opts)
        if _wa_len(txt) <= WA_MAX:
            return txt
    return txt


def wa_button(dname, items, breaking=False, share_url=""):
    """Ek tap: WhatsApp khulega, khabar pehle se likhi hogi, bas contact chuniye."""
    url = "https://wa.me/?text=" + urllib.parse.quote(wa_text(dname, items, breaking, share_url), safe="")
    return {"text": "📲 WhatsApp पर भेजें", "url": url}


def fmt_item(c, n=None):  # breaking ke liye
    if STYLE == "card":
        return item_card(c)
    return item_saaf(c)


def score(c):
    return (len(c["sources"]) * 2 + (2 if is_big(c["title"]) else 0) + (1 if c["seats"] else 0), c["pub"])


def khabar(n):
    return f"{n} खबर" if n == 1 else f"{n} खबरें"


def run_digest():
    st = load_state()
    last = datetime.fromisoformat(st["last_digest"]) if st["last_digest"] else None
    since = last if last and NOW - last < timedelta(hours=16) else NOW - timedelta(hours=13)
    since -= timedelta(minutes=30)  # thoda overlap, duplicate state se rukega
    all_found = collect("digest", since)
    clusters = [c for c in all_found if c["id"] not in st["digest_seen"]]

    now_ist = NOW.astimezone(IST)
    when = "सुबह" if now_ist.hour < 14 else "शाम"
    by_d = {}
    for c in clusters:
        by_d.setdefault(c["district"], []).append(c)
    stale = []
    for d in list(by_d):
        keep = []
        for c in sorted(by_d[d], key=score, reverse=True):
            if len(keep) >= MAX_PER_DISTRICT:
                break
            try:
                fresh = is_fresh(c, FRESH_HOURS_DIGEST)
            except Exception as e:
                print(f"[warn] tareekh check: {e}", file=sys.stderr)
                fresh = True
            (keep if fresh else stale).append(c)
        if keep:
            by_d[d] = keep
        else:
            del by_d[d]
    if stale:
        print(f"purani khabrein chhodi: {len(stale)}")
    shown = [c for d in by_d.values() for c in d]
    quiet = [DISTRICTS[d]["hi"][0] for d in DISTRICTS if d not in by_d]
    order = [d for d in DISTRICTS if d in by_d]

    if STYLE == "google":
        try:
            import cards
            date_str = f"{hi_date(now_ist)} · {when}"
            hdr = cards.header_html(f"{when} का ब्रीफ", hi_date(now_ist), len(shown),
                                    [(DISTRICTS[d]["hi"][0], len(by_d[d])) for d in order], quiet)
            send_photo(cards.render(hdr), caption=f"🗳️ <b>पॉलिटिकल संदेश · गोरखपुर ज़ोन</b>\n{date_str} · {khabar(len(shown))}",
                       silent=False)
            for d in order:
                all_items = [card_data(c) for c in by_d[d]]
                dhi = DISTRICTS[d]["hi"][0]
                # Ek photo mein CARD_MAX khabrein: lambi photo Telegram dabakar dhundhli kar deta hai
                parts = [all_items[i:i + CARD_MAX] for i in range(0, len(all_items), CARD_MAX)]
                for pi, items in enumerate(parts, 1):
                    png = cards.render(cards.district_html(dhi, date_str, items))
                    key = "d" + hashlib.sha1(f"{d}|{now_ist:%Y-%m-%d}|{when}|{pi}".encode()).hexdigest()[:12]
                    surl = make_share(st, key, png, dhi, items)
                    send_photo(png, caption=caption_for(dhi, items,
                                                        part=(pi, len(parts), len(all_items))),
                               buttons=buttons_for(items) + [wa_button(dhi, items, share_url=surl)],
                               silent=True)
            cards.close()
        except Exception as e:  # tasveer na bane to text wala design
            print(f"[warn] image card fail, text bhej rahe: {e}", file=sys.stderr)
            for d in order:
                send(f"📍 <b>{esc(DISTRICTS[d]['hi'][0])}</b> · {khabar(len(by_d[d]))}\n\n" +
                     "\n\n".join(item_saaf(c) for c in by_d[d]), silent=True)

    elif STYLE == "akhbar":
        top = sorted(shown, key=score, reverse=True)[:3]
        L = ["━━━━━━━━━━━━━━━━━━",
             "   🗳️ <b>पॉलिटिकल संदेश</b>",
             f"   गोरखपुर ज़ोन · {hi_date(now_ist)} · {when}",
             "━━━━━━━━━━━━━━━━━━"]
        if not shown:
            L.append("\nआज ज़ोन में कोई खास राजनीतिक खबर नहीं।")
        else:
            L.append("\n<b>आज की बड़ी खबरें</b>")
            L += [f"{i}. {item_akhbar(c, True)}" for i, c in enumerate(top, 1)]
            top_ids = {c["id"] for c in top}
            L.append("\n────── <b>ज़िलेवार</b> ──────")
            for d in order:
                rest = [c for c in by_d[d] if c["id"] not in top_ids]
                if rest:
                    L.append(f"\n<b>{esc(DISTRICTS[d]['hi'][0])}</b>")
                    L += [f"• {item_akhbar(c)}" for c in rest]
        if quiet:
            L.append(f"\n<i>शांत: {esc(', '.join(quiet))}</i>")
        send("\n".join(L))

    elif STYLE == "card":
        head = [f"🗳️ <b>पॉलिटिकल संदेश · गोरखपुर ज़ोन</b>",
                f"{hi_date(now_ist)} · {when} का ब्रीफ · {khabar(len(shown))}"]
        if quiet:
            head.append(f"\n<i>शांत: {esc(', '.join(quiet))}</i>")
        send("\n".join(head))
        for d in order:
            msg = f"📍 <b>{esc(DISTRICTS[d]['hi'][0])}</b> · {khabar(len(by_d[d]))}\n\n"
            msg += "\n\n".join(item_card(c) for c in by_d[d])
            send(msg)

    else:  # saaf
        L = [f"🗳️ <b>पॉलिटिकल संदेश · गोरखपुर ज़ोन</b>",
             f"{hi_date(now_ist)} · {when} · {khabar(len(shown))}"]
        if not shown:
            L.append("\nआज ज़ोन में कोई खास राजनीतिक खबर नहीं।")
        for d in order:
            L.append(f"\n▍<b>{esc(DISTRICTS[d]['hi'][0])}</b>\n")
            L.append("\n\n".join(item_saaf(c) for c in by_d[d]))
        if quiet and shown:
            L.append(f"\n— <i>शांत: {esc(', '.join(quiet))}</i>")
        send("\n".join(L))

    for c in clusters:
        st["digest_seen"][c["id"]] = NOW.isoformat()
    st["last_digest"] = NOW.isoformat()
    try:
        app_add(st, all_found)  # app mein sab khabrein, chahe Telegram par pehle ja chuki hon
    except Exception as e:
        print(f"[warn] app data: {e}", file=sys.stderr)
    save_state(st)
    print(f"digest: {len(shown)} khabrein")
    print(f"asli link: {DECODE_STATS['ok']} mile, {DECODE_STATS['fail']} nahi mile")


def run_breaking():
    st = load_state()
    clusters = collect("breaking", NOW - timedelta(hours=3))
    picks = []
    for c in clusters:
        if c["id"] in st["breaking_seen"]:
            continue
        if is_big(c["title"]) or len(c["sources"]) >= 3:
            picks.append(c)
    picks = sorted(picks, key=lambda c: c["pub"], reverse=True)
    fresh_picks = []
    for c in picks:
        if len(fresh_picks) >= 5:
            break
        try:
            ok = is_fresh(c, FRESH_HOURS_BREAKING)
        except Exception as e:
            print(f"[warn] tareekh check: {e}", file=sys.stderr)
            ok = True
        if ok:
            fresh_picks.append(c)
        else:  # purani khabar: dobara check na ho
            st["breaking_seen"][c["id"]] = NOW.isoformat()
    picks = fresh_picks
    for c in picks:
        if STYLE == "google":
            try:
                import cards
                it = card_data(c)
                png = cards.render(cards.district_html(DISTRICTS[c["district"]]["hi"][0],
                                                       hi_date(NOW.astimezone(IST)), [it], breaking=True))
                surl = make_share(st, "b" + c["id"][:12], png, DISTRICTS[c["district"]]["hi"][0], [it],
                                  breaking=True)
                send_photo(png, caption=caption_for(DISTRICTS[c["district"]]["hi"][0], [it], breaking=True),
                           buttons=buttons_for([it]) + [wa_button(DISTRICTS[c["district"]]["hi"][0], [it],
                                                                   breaking=True, share_url=surl)],
                           silent=False)
            except Exception as e:
                print(f"[warn] breaking card fail: {e}", file=sys.stderr)
                text, url = google_card(c, breaking=True)
                send_card(text, url, silent=False)
        else:
            send(f"🚨 <b>ब्रेकिंग · {esc(DISTRICTS[c['district']]['hi'][0])}</b>\n\n" + fmt_item(c))
        st["breaking_seen"][c["id"]] = NOW.isoformat()
    try:
        app_add(st, clusters)
    except Exception as e:
        print(f"[warn] app data: {e}", file=sys.stderr)
    save_state(st)
    print(f"breaking: {len(picks)} alert")
    print(f"asli link: {DECODE_STATS['ok']} mile, {DECODE_STATS['fail']} nahi mile")


def run_test():
    send("✅ <b>पॉलिटिकल संदेश · गोरखपुर ज़ोन</b> बॉट जुड़ गया है।\n"
         "सुबह 7:30 और शाम 6:30 बजे ब्रीफ आएगा, और बड़ी राजनीतिक खबर पर तुरंत 🚨 ब्रेकिंग।")


def run_linktest():
    """Sirf jaanch: pichhli khabron ke Google link asli link mein badalte hain ya nahi. Telegram par kuch nahi jaata."""
    import cards
    st = load_state()
    news = [n for n in st.get("news", []) if "news.google.com" in n.get("u", "")]
    news = sorted(news, key=lambda n: n["p"], reverse=True)[:5]
    _load_decoder()
    try:
        import googlenewsdecoder
        print("decoder version:", getattr(googlenewsdecoder, "__version__", "?"))
    except Exception as e:
        print("decoder import:", repr(e))
    if not news:
        print("Koi Google link nahi mila jaanchne ko.")
    for n in news:
        print("=" * 50)
        print("Khabar :", n["t"][:80])
        g = n["u"]
        _load_decoder()
        try:
            r = _DECODER(g, interval=1) if _DECODER else None
        except Exception as e:
            r = {"status": False, "message": repr(e)}
        print("Decoder:", json.dumps(r, ensure_ascii=False)[:400])
        # seedha Google link kholne par kya aata hai
        try:
            req = urllib.request.Request(g, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                                                     "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = resp.read(300000).decode("utf-8", "ignore")
                print("Google page:", resp.status, resp.geturl()[:120], "| size", len(body),
                      "| data-n-a-sg" if "data-n-a-sg" in body else "| (sg nahi)",
                      "| consent" if "consent.google" in resp.geturl() else "")
        except Exception as e:
            print("Google page error:", repr(e)[:200])
        u = r.get("decoded_url") if r and (r.get("status") or r.get("success")) else ""
        if u:
            info = cards.page_info(u, n["t"])
            print("Asli link:", u[:120])
            print("Poori headline:", (info["full_title"] or "-")[:120])
            print("Asli tareekh:", info["published"])
        time.sleep(3)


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
     "chatid": run_chatid, "linktest": run_linktest}.get(mode, run_digest)()
