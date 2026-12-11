# Daily Reframe card pictures

One 1080-wide PNG per note: `cards/dayNNN-{morning,midday,evening}.png` (day 001 to 365).
Made from `content/schedule.json` on the main branch with `cards/make_cards.py`
(Pillow; Liberation Serif, WenQuanYi Zen Hei and Noto Color Emoji fonts).
The Cloudflare Worker attaches the matching picture to each ntfy alert, and tapping the alert opens it.
