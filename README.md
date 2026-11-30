# Political Sandesh Gorakhpur: muft Telegram news bot

Yeh bot Gorakhpur zone ke **10 zilon aur 62 vidhan sabha seaton** ki **rajneetik khabrein** aapke Telegram channel par bhejta hai:

- ☀️ **Subah 7:30** aur 🌙 **shaam 6:30** ka poora brief, zila-wise. Har khabar ke saath seat ka naam aur akhbar ka link hota hai.
- 🚨 **Breaking:** subah 7 se raat 10 baje tak har ghante check hota hai. Istifa, niyukti, dal-badal, ticket, viral video ya vivadit bayan jaisi badi khabar milte hi turant post hoti hai.
- Sirf **bharosemand sources** ki khabar aati hai: Amar Ujala, Dainik Jagran, Hindustan, NBT, TOI, Aaj Tak, ABP, ETV Bharat aadi. Sources ki list `bot.py` mein `TRUSTED_SOURCES` mein hai.
- **Koi fees nahi:** GitHub Actions (muft) + Google News + Telegram. Na Claude chahiye, na koi subscription.

---

## Ek baar ka setup (15 minute)

### 1. Telegram bot banaiye
1. Telegram mein **@BotFather** kholiye, `/newbot` bhejiye, naam dijiye (jaise `Political Sandesh Bot`) aur username dijiye (jo `bot` par khatam ho).
2. BotFather ek **token** dega (`123456789:AAH...`). Ise sambhal kar rakhiye aur kisi ko mat dijiye.
3. Apne channel **Political_Sandesh_Gorakhpur** mein jaiye: **Manage Channel → Administrators → Add Admin**. Apna bot chuniye aur **Post Messages** ON rakhiye.

### 2. Channel ka ID
- **Channel public hai** (uska link `t.me/kuchh_naam` hai): ID hai `@kuchh_naam`
- **Channel private hai:** neeche step 4 mein `chatid` chalayiye, ID mil jayega (`-100...` jaisa).

### 3. GitHub par daaliye
1. https://github.com par muft account banaiye.
2. **New repository** banaiye, naam jaise `political-sandesh-bot`. **Public** rakhenge to Actions bilkul muft aur unlimited hain. Private mein bhi har mahine 2000 minute muft milte hain, aur yeh bot lagbhag 600-700 minute hi lega.
3. **Add file → Upload files** karke is zip ki **saari files aur folders** daaliye: `bot.py`, `seats.py`, `data/seen.json`, `.github/workflows/news.yml`.
   > `.github` folder chhupa hua ho sakta hai. Agar upload na ho to **Add file → Create new file** mein naam `.github/workflows/news.yml` likhiye aur file ka content paste kar dijiye.
4. Repo mein **Settings → Secrets and variables → Actions → New repository secret** kholiye aur do secret banaiye:
   - `TELEGRAM_BOT_TOKEN` = BotFather wala token
   - `TELEGRAM_CHAT_ID` = `@channel_username` (ya `-100...`)

### 4. Chalu kijiye
1. Repo mein **Actions** tab kholiye. Agar poochhe to "I understand… enable" dabaiye.
2. **Political Sandesh News → Run workflow** par jaiye, mode `test` likhiye aur Run dabaiye. Channel par ✅ wala message aa jana chahiye.
   - Private channel ho to pehle channel mein koi bhi message post kariye, phir mode `chatid` se chalaiye. Run ke log mein `CHAT ID: -100...` dikhega. Use `TELEGRAM_CHAT_ID` secret mein daal dijiye.
3. Turant ek brief dekhna ho to mode `digest` se chalaiye.

Bas. Iske baad sab apne-aap chalega.

---

## Badlav kaise karein
- **Seat ya zila jodna/hatana:** `seats.py` badaliye.
- **Samay badalna:** `.github/workflows/news.yml` mein `cron` badaliye. Yeh UTC mein hota hai, IST = UTC + 5:30.
- **Breaking kis baat par aaye:** `bot.py` mein `BIG_HI` / `BIG_EN` ki list badaliye.
- **Koi source jodna:** `TRUSTED_SOURCES` mein naam jod dijiye.

## Dhyan rakhne wali baatein
- GitHub ka schedule kabhi-kabhi **5-20 minute late** chalta hai.
- Khabar akhbar ki **asli headline aur link** ke saath jaati hai. Bot apni taraf se kuch nahi likhta, isliye galat khabar banne ka khatra nahi hai. Kabhi koi kam-zaroori khabar aa jaye ya koi chhoot jaye, to keywords badal kar sudhaar sakte hain.
- **Twitter/X aur Facebook** seedhe muft mein nahi padhe ja sakte, kyunki unki API paid hai. Social media wali baat jab akhbar/channel mein chhapti hai ("video viral", "post par bawal"), tab woh breaking mein aa jaati hai.
- Public repo mein 60 din tak koi badlav na ho to GitHub schedule rok sakta hai. Bot har run par `seen.json` save karta hai, isliye aamtaur par aisa nahi hoga. Agar ruk jaye to Actions tab mein **Enable workflow** dabaiye.
