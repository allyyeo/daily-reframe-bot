# Daily Reframe 🧠

365 days of mindset reframes — **3 native phone notifications a day** (5:00 AM, 12:00 PM, 5:00 PM Pacific). Tap any notification to open a clean, auto-themed visual card.

- **Live visual app:** https://allyyeo.github.io/daily-reframe-bot/
- **Auto time-of-day themes:**
  - 🌅 **5:00 AM** — Calm Dawn Dark (easy on early-morning eyes)
  - ☀️ **12:00 PM** — Warm Editorial Paper (parchment & ink)
  - 🌇 **5:00 PM** — Dusk Twilight (calm evening review)
- **1,095 unique notes** (549 English + 546 Mandarin, zero repeats, every day mixes both languages).

---

## Setup: Cloudflare Workers + ntfy (On-the-second, 100% Free)

### Step 1 — Install `ntfy` on Android (30 sec)
1. Install **ntfy** from the Google Play Store (free, open source, no login needed).
2. Open ntfy → tap **`+`** → type a **private, unique topic name** (e.g. `ally-reframe-7392`) → tap **Subscribe**.
3. Set Android Settings → Apps → ntfy → Battery → **Unrestricted**.

### Step 2 — Deploy the Cloudflare Worker (2 min)
1. Go to [dash.cloudflare.com](https://dash.cloudflare.com) (free account).
2. In the left sidebar: **Compute (Workers) → Workers & Pages → Create → Create Worker**.
3. Name it `daily-reframe-notifier` → click **Deploy** → click **Edit code**.
4. Replace the default code with [`cloudflare/worker.js`](cloudflare/worker.js) → click **Deploy**.
5. Click **Settings → Variables and Secrets → Add**:
   - **Type:** Secret · **Name:** `NTFY_TOPIC` · **Value:** your topic name (e.g. `ally-reframe-7392`)
   - *(Optional)* Add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` too if you also want Telegram messages with an **"Open Visual Card"** button.
6. Click **Settings → Trigger Events → Cron Triggers → Add** and add these 3 crons (covers both PST & PDT automatically):
   - `0 12,13 * * *` *(5:00 AM Pacific)*
   - `0 19,20 * * *` *(12:00 PM Pacific)*
   - `0 0,1 * * *` *(5:00 PM Pacific)*

### Step 3 — Test it in 1 click!
Open in your browser:
`https://daily-reframe-notifier.<your-subdomain>.workers.dev/test?slot=morning&day=1`

Your Android phone will ping immediately — **tap the notification** and it opens straight into the visual card! 🎉
