/**
 * Daily Reframe — Cloudflare Worker (on-the-second Cron Trigger)
 *
 * Fires at exact 5:00 AM, 12:00 PM, 5:00 PM in TZ (default: Asia/Kuala_Lumpur, UTC+8).
 * Cron triggers run in UTC, so they must be 0 21 * * *, 0 4 * * * and 0 9 * * *
 * (see wrangler.toml). If they are set to other hours, nothing is sent.
 * Supports:
 *   - ntfy (recommended for Android): native phone notification; tapping opens
 *     the visual card directly in one tap! Set secret: NTFY_TOPIC
 *   - Telegram (optional): sends note + "Open Visual Card" button.
 *     Set secrets: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
 *
 * Manual test URL:
 *   https://<your-worker>.workers.dev/test?slot=midday&day=2
 */

const SITE_URL = "https://allyyeo.github.io/daily-reframe-bot/";
const SCHEDULE_URL = `${SITE_URL}schedule.json`;
// One phone-shaped picture per note, kept on the repo's "cards" branch.
const CARD_BASE = "https://raw.githubusercontent.com/allyyeo/daily-reframe-bot/cards/cards/";
const START_DATE = "2026-11-29";
const DEFAULT_TZ = "Asia/Kuala_Lumpur"; // UTC+8 (no DST)

const SLOTS = {
  morning: { hour: 5, label: "5AM", emoji: "🌅" },
  midday:  { hour: 12, label: "12PM", emoji: "☀️" },
  evening: { hour: 17, label: "5PM", emoji: "🌇" },
};

function getLocalParts(tz, date = new Date()) {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat("en-CA", {
      timeZone: tz,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    })
      .formatToParts(date)
      .map((p) => [p.type, p.value])
  );
  return {
    dateStr: `${parts.year}-${parts.month}-${parts.day}`,
    hour: parseInt(parts.hour, 10) % 24,
  };
}

function getDayNumber(dateStr, totalDays) {
  const toUtc = (s) => {
    const [y, m, d] = s.split("-").map(Number);
    return Date.UTC(y, m - 1, d);
  };
  const diff = Math.floor((toUtc(dateStr) - toUtc(START_DATE)) / 86400000);
  return (((diff % totalDays) + totalDays) % totalDays) + 1;
}

function detectSlotForHour(hour) {
  for (const [name, cfg] of Object.entries(SLOTS)) {
    if (cfg.hour === hour) return name;
  }
  return null;
}

function cleanTopic(raw) {
  return String(raw || "")
    .trim()
    .replace(/^https?:\/\/ntfy\.sh\//i, "")
    .replace(/^\/+|\/+$/g, "");
}

function cardUrl(day, slot) {
  return `${CARD_BASE}day${String(day).padStart(3, "0")}-${slot}.png`;
}

async function sendNtfy(rawTopic, title, body, clickUrl, imageUrl) {
  const topic = cleanTopic(rawTopic);
  if (!topic) throw new Error("NTFY_TOPIC is empty");
  const res = await fetch(`https://ntfy.sh/${encodeURIComponent(topic)}`, {
    method: "POST",
    headers: {
      Title: title,
      Click: clickUrl,
      Priority: "default",
      Tags: "sparkles",
      Attach: imageUrl,
      Filename: imageUrl.split("/").pop(),
    },
    body,
  });
  if (!res.ok) throw new Error(`ntfy failed (${res.status}): ${await res.text()}`);
}

async function sendTelegram(token, chatId, title, body, day, clickUrl) {
  const text = `${title}\n\n${body}\n\n— Day ${day}/365`;
  const res = await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      chat_id: chatId,
      text,
      disable_web_page_preview: true,
      reply_markup: {
        inline_keyboard: [[{ text: "✨ Open Visual Card", url: clickUrl }]],
      },
    }),
  });
  const data = await res.json();
  if (!data.ok) throw new Error(`Telegram failed: ${JSON.stringify(data)}`);
}

async function dispatchSlot(env, slot, overrideDay = null, when = new Date()) {
  const tz = env.TZ || DEFAULT_TZ;
  const res = await fetch(SCHEDULE_URL, {
    headers: { "User-Agent": "daily-reframe-worker/1.0" },
    cf: { cacheTtl: 0 },
  });
  if (!res.ok) throw new Error(`Could not fetch schedule (${res.status})`);
  const schedule = await res.json();

  const { dateStr } = getLocalParts(tz, when);
  const day = overrideDay || getDayNumber(dateStr, schedule.length);
  const note = schedule[day - 1][slot];
  const cfg = SLOTS[slot];

  const displayTitle = `${cfg.emoji} ${cfg.label} · ${note.model}`;
  const asciiTitle = `Daily Reframe - ${cfg.label} (Day ${day}/365)`;
  const imageUrl = cardUrl(day, slot);
  // Tapping the alert opens the bare card picture.
  const clickUrl = imageUrl;

  const sent = [];

  if (env.NTFY_TOPIC) {
    const ntfyBody = `${note.model}\n${note.text}`;
    await sendNtfy(env.NTFY_TOPIC, asciiTitle, ntfyBody, clickUrl, imageUrl);
    sent.push("ntfy");
  }

  if (env.TELEGRAM_BOT_TOKEN && env.TELEGRAM_CHAT_ID) {
    await sendTelegram(
      env.TELEGRAM_BOT_TOKEN,
      env.TELEGRAM_CHAT_ID,
      displayTitle,
      note.text,
      day,
      clickUrl
    );
    sent.push("telegram");
  }

  return { day, slot, tz, sent, clickUrl, note };
}

export default {
  async scheduled(event, env, ctx) {
    const tz = env.TZ || DEFAULT_TZ;
    const when = new Date(event.scheduledTime);
    const { hour } = getLocalParts(tz, when);
    const slot = detectSlotForHour(hour);
    if (!slot) {
      console.log(
        `cron "${event.cron}" fired at local hour ${hour} (${tz}): not a send slot, skipping. ` +
          "Check the cron triggers match wrangler.toml."
      );
      return;
    }
    const result = await dispatchSlot(env, slot, null, when);
    console.log("Sent:", JSON.stringify(result));
  },

  async fetch(request, env) {
    try {
      const url = new URL(request.url);
      if (url.pathname === "/test") {
        if (env.TEST_KEY && url.searchParams.get("key") !== env.TEST_KEY) {
          return new Response("Unauthorized", { status: 401 });
        }
        const slot = url.searchParams.get("slot") || "morning";
        const dayParam = parseInt(url.searchParams.get("day") || "", 10);
        const day = Number.isFinite(dayParam) && dayParam >= 1 && dayParam <= 365 ? dayParam : null;
        if (!SLOTS[slot]) return new Response("Invalid slot", { status: 400 });

        const result = await dispatchSlot(env, slot, day);
        return Response.json({ ok: true, ...result });
      }
      if (url.pathname === "/status") {
        const tz = env.TZ || DEFAULT_TZ;
        const { dateStr, hour } = getLocalParts(tz);
        return Response.json({
          ok: true,
          tz,
          localDate: dateStr,
          localHour: hour,
          expectedCronsUtc: ["0 21 * * *", "0 4 * * *", "0 9 * * *"],
          hasNtfyTopic: Boolean(env.NTFY_TOPIC),
        });
      }
      return Response.redirect(SITE_URL, 302);
    } catch (err) {
      return Response.json(
        {
          ok: false,
          error: err?.message || String(err),
          hasNtfyTopic: Boolean(env?.NTFY_TOPIC),
        },
        { status: 500 }
      );
    }
  },
};
