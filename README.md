# Daily Reframe Bot 🧠

365 days of short mindset reframes — **3 notifications a day** (5:00 AM, 12:00 PM, 5:00 PM Pacific) pushed to your Telegram.

- **1,095 unique notes** (zero repeats all year) across 10 themes: Game Theory, Incentives & Reading People, First Principles, Systems Thinking, Strategy & Positioning, Decisions & Probability, Focus & Execution, Inner Game, Negotiation & Communication, and Learning & Mental Models.
- **Bilingual mix:** 549 English + 546 Mandarin. Each note is in whichever language delivers the punchline best, and **every day mixes both languages**.
- **3 slots with distinct jobs:**
  - 🌅 **5:00 AM** — Set the frame (first principles, positioning, priorities)
  - ☀️ **12:00 PM** — In the arena (incentives, game theory, reading people, decisions)
  - 🌇 **5:00 PM** — Recalibrate (systems, feedback, 复盘, inner game)

---

## 3-Minute Setup (Telegram + GitHub)

### Step 1 — Create your Telegram bot
1. Open Telegram and search for **`@BotFather`** (verified blue check).
2. Send `/newbot`.
3. Pick a display name (e.g. `Daily Reframe`) and a username ending in `bot` (e.g. `ally_reframe_bot`).
4. Copy the **bot token** BotFather gives you (looks like `123456789:AAH...`).
5. Tap the link to your new bot and press **Start** (or send `hi`).

### Step 2 — Add the bot token to GitHub Secrets
1. Go to this repo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**.
2. Name: `TELEGRAM_BOT_TOKEN`
3. Secret: paste your bot token → **Add secret**.

### Step 3 — Get your Chat ID & add it
1. Go to the **Actions** tab → click **Find my Telegram chat ID** → **Run workflow**.
2. Open the finished run → copy the `CHAT ID:` number (e.g. `987654321`).
3. Go back to **Settings → Secrets and variables → Actions → New repository secret**:
   - Name: `TELEGRAM_CHAT_ID`
   - Secret: paste that number → **Add secret**.

### Step 4 — Test it!
Go to **Actions → Daily Reframe → Run workflow**, pick `morning` and `day: 1`, and hit **Run workflow**. Your phone should ping within ~30 seconds. 🎉

---

## Android Tips
- Open the bot chat in Telegram → tap the bot's name → **Notifications → Customize** to pick a distinct sound.
- **Pin** the chat so it stays easy to revisit.
- In Android Settings → Apps → Telegram → Battery → set to **Unrestricted** so pushes aren't delayed.

## Customizing
- **Timezone / start date:** edit `TZ_NAME` and `START_DATE` in `.github/workflows/daily-reframe.yml`.
- **Add or edit notes:** edit any file in `content/raw/*.json`, then run `python3 scripts/build_schedule.py` to rebuild `content/schedule.json`.
- **Note on GitHub cron timing:** GitHub Actions scheduled workflows can occasionally run 5–15 minutes after the scheduled minute during peak load. The script fires 3 minutes early and sleeps until the exact minute when GitHub is on time, and covers both PST and PDT automatically.
