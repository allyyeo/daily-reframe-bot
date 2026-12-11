"""Render one phone-shaped PNG card per reframe note, in the style of the approved
day 13 evening test card. Usage: cards.py SCHEDULE.json OUTDIR [day slot ...]"""
import json, os, re, sys
from PIL import Image, ImageDraw, ImageFont

W0, H0 = 380, 680
OUT_W = 1080
SS = 2                                  # supersample factor
S = OUT_W / W0 * SS
F = "/usr/share/fonts/truetype/"
SERIF = F + "liberation/LiberationSerif-Regular.ttf"
SERIF_I = F + "liberation/LiberationSerif-Italic.ttf"
SANS = F + "dejavu/DejaVuSans.ttf"
CJK = F + "wqy/wqy-zenhei.ttc"
EMOJI = F + "noto/NotoColorEmoji.ttf"
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿⌀-⏿]️?|[©®‼⁉™ℹ]️?")
CJK_RE = re.compile("[⺀-鿿豈-﫿＀-￯　-〿]")

PAL = {
    "evening": dict(label="Evening · 5pm", sky="#141030", bands=["#1E1848", "#2E2766", "#4A3C8A", "#8A4A6A"],
                    sun=("#E0805A", "#F2B38E"), sun_y=338, stars="#DCD8FA",
                    hills=["#3A2350", "#24163A", "#120C24"], figure="#120C24",
                    meta="#B8B0EE", title="#F5CE86", body="#F1EFFE", tag="#C9C3F2", rule="#F5CE86"),
    "morning": dict(label="Morning · 5am", sky="#0E1424", bands=["#152036", "#1F3050", "#3A4E74", "#7A6A86"],
                    sun=("#E9A66A", "#F7D3A6"), sun_y=352, stars="#D6E2F5",
                    hills=["#22324C", "#18243A", "#0D1422"], figure="#0D1422",
                    meta="#9FB4D8", title="#F4C98A", body="#EEF2FA", tag="#BFCBE4", rule="#F4C98A"),
    "midday": dict(label="Midday · 12pm", sky="#F6F0E4", bands=["#F3E8D4", "#EFDFC2", "#EAD3AC", "#E3C595"],
                   sun=("#E8A24A", "#F6CF86"), sun_y=150, stars=None,
                   hills=["#C9A77A", "#A9875E", "#F6F0E4"], figure="#3B2E22",
                   meta="#8A6E4E", title="#9A4E1E", body="#2B2118", tag="#6B5640", rule="#9A4E1E"),
}

def s(v): return v * S

_font_cache = {}
def font(path, size):
    key = (path, round(size))
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, round(size))
    return _font_cache[key]

_emoji_cache = {}
def emoji_img(ch, px):
    key = (ch, px)
    if key not in _emoji_cache:
        ef = ImageFont.truetype(EMOJI, 109)
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((0, 0), ch, font=ef, embedded_color=True)
        bb = im.getbbox() or (0, 0, 1, 1)
        im = im.crop(bb)
        r = px / max(im.size)
        _emoji_cache[key] = im.resize((max(1, round(im.size[0] * r)), max(1, round(im.size[1] * r))), Image.LANCZOS)
    return _emoji_cache[key]

def tokens(text):
    """Split into wrap tokens: emoji, single CJK chars, words with trailing space, newlines."""
    out, i = [], 0
    while i < len(text):
        m = EMOJI_RE.match(text, i)
        if m:
            out.append(("emoji", m.group())); i = m.end(); continue
        ch = text[i]
        if ch == "\n":
            out.append(("nl", "")); i += 1; continue
        if CJK_RE.match(ch):
            out.append(("t", ch)); i += 1; continue
        j = i
        while j < len(text) and text[j] not in "\n" and not CJK_RE.match(text[j]) and not EMOJI_RE.match(text, j):
            if text[j] == " ":
                j += 1; break
            j += 1
        out.append(("t", text[i:j])); i = j
    return out

def tok_width(tok, f, size_px):
    kind, t = tok
    if kind == "emoji": return size_px * 1.05
    if kind == "nl": return 0
    return f.getlength(t)

def wrap(text, f, size_px, maxw):
    lines, cur, w = [], [], 0
    for tok in tokens(text):
        if tok[0] == "nl":
            lines.append(cur); cur, w = [], 0; continue
        tw = tok_width(tok, f, size_px)
        if cur and w + tw > maxw and tok[1].strip():
            # never start a line with closing CJK punctuation
            if tok[0] == "t" and tok[1] in "，。！？、；：）」』”…" and cur:
                cur.append(tok); lines.append(cur); cur, w = [], 0; continue
            lines.append(cur); cur, w = [], 0
            if tok[1] == " ": continue
        cur.append(tok); w += tw
    if cur: lines.append(cur)
    # trim trailing spaces
    return [[(k, t.rstrip() if n == len(l) - 1 else t) for n, (k, t) in enumerate(l)] for l in lines if l]

def draw_line(im, d, x, y, line, f, size_px, col):
    for kind, t in line:
        if kind == "emoji":
            e = emoji_img(t, round(size_px * 0.95))
            im.paste(e, (round(x), round(y - size_px * 0.85)), e)
            x += size_px * 1.05
        else:
            d.text((x, y), t, fill=col, font=f, anchor="ls"); x += f.getlength(t)

def split_tag(text, lang):
    """Use the last sentence as the italic tagline when the note has 2+ sentences."""
    if "\n" in text.strip():
        head, _, tail = text.strip().rpartition("\n")
        if head and len(tail) <= 90: return head.strip(), tail.strip()
    pat = r"[^.!?]+(?:[.!?]+[\"'”’)]*|$)" if lang == "en" else r"[^。！？]+(?:[。！？]+[”」』）\"'’]*|$)"
    parts = [p.strip() for p in re.findall(pat, text.strip()) if p.strip()]
    if len(parts) >= 2 and len(re.sub(r"\W", "", parts[-1])) < 4:
        return text.strip(), ""
    if len(parts) >= 2 and len(parts[-1]) <= (90 if lang == "en" else 34) and len(" ".join(parts[:-1])) >= 20:
        return (" " if lang == "en" else "").join(parts[:-1]).strip(), parts[-1].strip()
    return text.strip(), ""

def quad(p0, c, p1, n=30):
    return [((1-t)**2*p0[0]+2*(1-t)*t*c[0]+t*t*p1[0], (1-t)**2*p0[1]+2*(1-t)*t*c[1]+t*t*p1[1]) for t in [i/n for i in range(n+1)]]

def scene(d, P):
    def rect(x, y, w, h, c): d.rectangle([s(x), s(y), s(x+w), s(y+h)], fill=c)
    def circ(cx, cy, r, c): d.ellipse([s(cx-r), s(cy-r), s(cx+r), s(cy+r)], fill=c)
    for (y, h), c in zip([(120, 70), (190, 60), (250, 50), (300, 52)], P["bands"]): rect(0, y, 380, h, c)
    circ(268, P["sun_y"], 58, P["sun"][0]); circ(268, P["sun_y"], 40, P["sun"][1])
    if P["stars"]:
        for cx, cy, r in [(34,38,1.6),(88,84,1),(142,28,1.4),(222,64,1),(312,30,2),(352,98,1),(58,146,1),(292,140,1.3),(18,214,1),(120,190,1)]:
            circ(cx, cy, r, P["stars"])
    def hill(start, segs, tail, c):
        pts, cur, ctrl = [start], start, None
        for kind, *a in segs:
            if kind == "Q": cc, p = a
            else: p = a[0]; cc = (2*cur[0]-ctrl[0], 2*cur[1]-ctrl[1])
            pts += quad(cur, cc, p)[1:]; ctrl, cur = cc, p
        d.polygon([(s(x), s(y)) for x, y in pts + tail], fill=c)
    hill((0,352), [("Q",(70,318),(150,340)),("T",(300,326)),("T",(380,334))], [(380,420),(0,420)], P["hills"][0])
    hill((0,378), [("Q",(110,346),(210,372)),("T",(380,362))], [(380,420),(0,420)], P["hills"][1])
    hill((0,400), [("Q",(140,380),(260,398)),("T",(380,394))], [(380,680),(0,680)], P["hills"][2])
    k = P["figure"]
    circ(150, 300, 10, k)
    for pts in [[(143,311),(157,311),(162,356),(138,356)],      # body
                [(156,316),(168,342),(163,345),(152,322)],      # right arm, relaxed
                [(144,318),(132,343),(137,345),(148,324)],      # left arm, relaxed
                [(140,354),(131,386),(138,388),(149,356)],      # legs
                [(154,354),(167,384),(173,380),(160,354)]]:
        d.polygon([(s(x), s(y)) for x, y in pts], fill=k)

def render(day, slot, note, total, path):
    P = PAL[slot]
    im = Image.new("RGB", (round(W0*S), round(H0*S)), P["sky"])
    d = ImageDraw.Draw(im)
    scene(d, P)
    lang = note.get("lang", "en")
    zh = lang == "zh"
    body_f, tag_f, title_f = (CJK, CJK, CJK) if zh else (SERIF, SERIF_I, SERIF)
    body, tag = split_tag(note["text"], lang)
    title = note.get("model") or ""
    x0, maxw = 36, 380 - 36 - 30
    # fit: shrink sizes until everything sits between y=440 and y=666
    for scale in [1, .95, .9, .85, .8, .75, .7, .65, .6]:
        ts, bs, gs = 32*scale, 21*scale, 16*scale
        tf, bf, gf = font(title_f, s(ts)), font(body_f, s(bs)), font(tag_f, s(gs))
        tl = wrap(title, tf, s(ts), s(maxw))
        bl = wrap(body, bf, s(bs), s(maxw))
        gl = wrap(tag, gf, s(gs), s(maxw)) if tag else []
        th, bh, gh = ts*1.15, bs*1.33, gs*1.38
        need = 13 + 20 + len(tl)*th + 14 + len(bl)*bh + (22 + len(gl)*gh if gl else 0)
        if need <= 666 - 440: break
    # bottom-align the block so short notes keep the approved layout
    y = max(452, 666 - need + 13)
    meta = f"{P['label']} · day {day}"
    mf = font(SANS, s(13)); cx = s(x0)
    for ch in meta:
        d.text((cx, s(y)), ch, fill=P["meta"], font=mf, anchor="ls"); cx += mf.getlength(ch) + s(1)
    y += 20 + ts
    for l in tl:
        draw_line(im, d, s(x0), s(y), l, tf, s(ts), P["title"]); y += th
    y += 14 + bs - th + (bh - bs)
    for l in bl:
        draw_line(im, d, s(x0), s(y), l, bf, s(bs), P["body"]); y += bh
    if gl:
        y += -bh + 22
        d.line([s(x0), s(y), s(x0+34), s(y)], fill=P["rule"], width=round(s(1)))
        y += 26
        for l in gl:
            draw_line(im, d, s(x0), s(y), l, gf, s(gs), P["tag"]); y += gh
    im = im.resize((OUT_W, round(H0 * OUT_W / W0)), Image.LANCZOS)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.size[0]-1, im.size[1]-1], radius=round(24*OUT_W/W0), fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.paste(im, (0, 0), mask)
    out = out.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    out.save(path, optimize=True)

def main():
    sched = json.load(open(sys.argv[1], encoding="utf-8"))
    outdir = sys.argv[2]; os.makedirs(outdir, exist_ok=True)
    picks = sys.argv[3:]
    jobs = [(int(picks[i]), picks[i+1]) for i in range(0, len(picks), 2)] if picks else \
           [(d["day"], sl) for d in sched for sl in ("morning", "midday", "evening")]
    for day, slot in jobs:
        render(day, slot, sched[day-1][slot], len(sched), os.path.join(outdir, f"day{day:03d}-{slot}.png"))
    print("rendered", len(jobs))

if __name__ == "__main__":
    main()
