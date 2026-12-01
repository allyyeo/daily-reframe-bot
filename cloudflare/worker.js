/**
 * Daily Reframe — Cloudflare Worker (on-the-second Cron Trigger)
 *
 * Fires at exact 5:00 AM, 12:00 PM, 5:00 PM Pacific (auto-handles PST/PDT).
 * Supports:
 *   - ntfy (recommended for Android): native phone notification; tapping opens
 *     the visual card directly in one tap! Set secret/var: NTFY_TOPIC
 *   - Telegram (optional): sends note + "Open Visual Card" button.
 *     Set secrets: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
 *
 * Manual test URL:
 *   https://<your-worker>.workers.dev/test?slot=morning&day=1
 */

const SITE_URL = "https://allyyeo.github.io/daily-reframe-bot/";
const SCHEDULE_URL = `${SITE_URL}schedule.json`;
const START_DATE = "2026-11-29";
const TZ = "America/Los_Angeles";

const SLOTS = {
  morning: { hour: 5, label: "5AM", emoji: "🌅", tag: "Set the frame" },
  midday:  { hour: 12, label: "12PM", emoji: "☀️", tag: "In the arena" },
  evening: { hour: 17, label: "5PM", emoji: "🌇", tag: "Recalibrate" },
};

function getPacificParts(date = new Date()) {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat("en-CA", {
      timeZone: TZ,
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

async function sendNtfy(topic, title, body, clickUrl) {
  const res = await fetch(`https://ntfy.sh/${encodeURIComponent(topic)}`, {
    method: "POST",
    headers: {
      Title: title,
      Click: clickUrl,
      Priority: "default",
      Tags: "sparkles",
      Actions: `view, Open Visual Card, ${clickUrl}`,
    },
    body,
  });
  if (!res.ok) throw new Error(`ntfy failed: ${res.status} ${await res.text()}`);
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

async function dispatchSlot(env, slot, overrideDay = null) {
  const res = await fetch(SCHEDULE_URL);
  if (!res.ok) throw new Error(`Could not fetch schedule: ${res.status}`);
  const schedule = await res.json();

  const { dateStr } = getPacificParts();
  const day = overrideDay || getDayNumber(dateStr, schedule.length);
  const note = schedule[day - 1][slot];
  const cfg = SLOTS[slot];

  // Note: ntfy HTTP Title header must be ASCII-safe; keep emoji + model in body if non-ASCII
  const displayTitle = `${cfg.emoji} ${cfg.label} · ${note.model}`;
  const asciiTitle = `Daily Reframe - ${cfg.label} (Day ${day}/365)`;
  const clickUrl = `${SITE_URL}?day=${day}&slot=${slot}`;

  const sent = [];

  if (env.NTFY_TOPIC) {
    const ntfyBody = `${note.model}\n${note.text}`;
    await sendNtfy(env.NTFY_TOPIC, asciiTitle, ntfyBody, clickUrl);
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

  return { day, slot, sent, clickUrl, note };
}

export default {
  async scheduled(event, env, ctx) {
    const { hour } = getPacificParts(new Date(event.scheduledTime));
    const slot = detectSlotForHour(hour);
    if (!slot) {
      console.log(`Pacific hour=${hour}: not a send slot (DST pair), skipping.`);
      return;
    }
    const result = await dispatchSlot(env, slot);
    console.log("Sent:", JSON.stringify(result));
  },

  async fetch(request, env) {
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
    return Response.redirect(SITE_URL, 302);
  },
};
