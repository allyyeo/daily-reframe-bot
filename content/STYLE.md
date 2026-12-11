# Daily Reframe — Writing Guide

The user gets 3 Telegram pushes per day for 365 days (5am / 12pm / 5pm Malaysia time, UTC+8).
Each push = ONE short note that **reframes how she thinks**. Not a quote. Not a definition. A mindset flip.

## Slots
- `morning` (5am) — SET THE FRAME for the day. First principles, positioning, what game am I playing today, priorities, identity.
- `midday` (12pm) — IN THE ARENA. Tactical: incentives, reading people, negotiation, decisions under uncertainty, spotting noise.
- `evening` (5pm) — REVIEW & RECALIBRATE. Feedback, 复盘, attribution, inner game, letting go, what to change tomorrow.

## Language
- Each note is in **ONE language** — `en` or `zh` — whichever conveys the idea best / funniest.
- `zh` notes: punchy, playful, 网络梗 welcome (接盘侠, 韭菜, 画大饼, 恋爱脑, 破防, 上头, 卷王, 摆烂, 打工人, 已读不回, 智商税, PUA, 嘴替...). A tiny English term inside zh is OK only if it's genuinely funnier (rare).
- `en` notes: witty, crisp, modern. Can be dry/funny.
- Aim ~50/50 en/zh across your batch.

## Shape of a great note (40–220 characters)
1. **Hook** — a surprising claim, image, or joke.
2. **Twist** — the real insight / reframe.
3. (Often) **a question or micro-action** she can apply today.
- Use 1–2 emojis max, only where they add flavour.
- Use line breaks (`\n`) sparingly; max 3 short lines.
- No hashtags, no "Remember:", no lecturing, no "as Munger said" name-drop unless the name IS the joke.
- Do NOT copy source posts verbatim — improve them: sharper, funnier, more specific, more actionable.
- Every note must stand alone and be **distinct** — no two notes making the same point with different words.

## Quality bar (examples)
- en / first principles: "Before you copy homework, check if the top student actually passed. Strip it to what must be true — then build up."
- zh / incentives: "别听它说什么，看它让谁数钱 💰。口号可以喊，账本不会演。"
- zh / repeated game: "人生是无限局，不是一锤子买卖。今天占的小便宜，明天连本带利还回去。"
- en / sunk cost: "Sunk cost isn't an investment, it's an ex. You don't owe the bowl of bad noodles a finish just because you're halfway. 🍜"
- zh / feedback: "今天是在努力，还是在自我感动？没有反馈的努力 = 健身房只拍照不练腿 🏋️"
- en / asymmetry: "Hunt for bets where losing costs a hair and winning gets you a new hairstyle. Small downside, big upside — take those all day."
- zh / reading people: "突然对你特别客气？先别感动，查查自己是不是刚变得有用。礼貌是价格的影子。"
- en / systems: "If the same fire keeps starting, stop hiring better firefighters. Ask: what keeps supplying the oxygen?"

## Output format
A JSON array written to the file you're told, each item:
```json
{"slot": "morning|midday|evening", "lang": "en|zh", "model": "short model name in the note's language, e.g. 激励思维 / Second-order thinking", "text": "the note"}
```
Valid JSON only (escape quotes, use \n for line breaks). UTF-8.
