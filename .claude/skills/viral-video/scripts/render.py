#!/usr/bin/env python3
"""Render a vertical short-form video from a JSON storyboard.

Usage:
    python render.py storyboard.json out.mp4 [--preview]

--preview renders at half resolution and 15 fps for a fast check.

Outputs, next to out.mp4:
    out.mp4           H.264 + AAC, 9:16, ready for Reels, TikTok and Shorts
    out.cover.jpg     cover frame (the hook, fully built)
    out.sheet.jpg     contact sheet: one frame per scene, for QA

Dependencies: Pillow, numpy, fonttools, ffmpeg on PATH.
See ../references/storyboard-format.md for the storyboard schema.
"""
import json, math, os, subprocess, sys, wave
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

try:
    from fontTools.ttLib import TTFont
except ImportError:  # fallback glyph detection is skipped without fontTools
    TTFont = None

SR = 44100
SPEC_DIR = "."

# --------------------------------------------------------------------------
# Easing


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_out_back(t, s=1.9):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# --------------------------------------------------------------------------
# Fonts (variable axes + per-glyph fallback, so ₦ and similar always render)


class FontSet:
    def __init__(self, fonts_spec):
        self.spec = fonts_spec
        self._cmaps = {}

    def _path(self, key):
        p = self.spec[key]["path"]
        return p if os.path.isabs(p) else os.path.join(SPEC_DIR, p)

    def cmap(self, key):
        if key not in self._cmaps:
            self._cmaps[key] = set(TTFont(self._path(key)).getBestCmap()) if TTFont else None
        return self._cmaps[key]

    @lru_cache(maxsize=256)
    def get(self, key, size):
        f = ImageFont.truetype(self._path(key), size)
        axes = self.spec[key].get("axes")
        if axes and TTFont:
            tt = TTFont(self._path(key))
            if "fvar" in tt:
                vals = [axes.get(a.axisTag, a.defaultValue) for a in tt["fvar"].axes]
                f.set_variation_by_axes(vals)
        return f

    def runs(self, text, key):
        """Split text into (substring, fontkey) runs using the fallback font
        for any glyph the primary font lacks."""
        fb = self.spec[key].get("fallback") or ("fallback" if "fallback" in self.spec else None)
        cm = self.cmap(key)
        if not fb or cm is None:
            return [(text, key)]
        out = []
        for ch in text:
            k = key if (ord(ch) in cm or ch == " ") else fb
            if out and out[-1][1] == k:
                out[-1] = (out[-1][0] + ch, k)
            else:
                out.append((ch, k))
        return out


def text_width(fs, text, key, size):
    return sum(fs.get(k, size).getlength(s) for s, k in fs.runs(text, key))


def wrap(fs, text, key, size, max_w):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split(" "):
            trial = (cur + " " + word).strip()
            if cur and text_width(fs, trial, key, size) > max_w:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        lines.append(cur)
    return lines


def render_text_block(fs, text, key, size, color, max_w, align="center",
                      box=None, box_text=None, line_gap=1.12, shadow=True):
    """Return an RGBA image of a (wrapped) text block, optionally in a pill."""
    lines = wrap(fs, text, key, size, max_w)
    ascent, descent = fs.get(key, size).getmetrics()
    lh = int((ascent + descent) * line_gap)
    widths = [text_width(fs, l, key, size) for l in lines]
    w = int(max(widths) if widths else 1)
    h = lh * len(lines)
    padx, pady = (int(size * 0.45), int(size * 0.22)) if box else (int(size * 0.1), int(size * 0.1))
    W, H = w + 2 * padx, h + 2 * pady
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if box:
        d.rounded_rectangle([0, 0, W - 1, H - 1], radius=int(min(H, size) * 0.42), fill=box)
    fill = box_text if box else color
    for i, line in enumerate(lines):
        x = padx + (0 if align == "left" else (w - widths[i]) / 2)
        y = pady + i * lh
        for s, k in fs.runs(line, key):
            f = fs.get(k, size)
            # baseline-align fallback runs with the primary font
            dy = ascent - f.getmetrics()[0]
            if shadow and not box:
                d.text((x + 3, y + dy + 5), s, font=f, fill=(0, 0, 0, 110))
            d.text((x, y + dy), s, font=f, fill=fill)
            x += f.getlength(s)
    return img


# --------------------------------------------------------------------------
# Background


def make_gradient(W, H, c1, c2):
    a, b = np.array(hex_rgb(c1), float), np.array(hex_rgb(c2), float)
    y = np.linspace(0, 1, H)[:, None, None]
    x = np.linspace(0, 1, W)[None, :, None]
    t = np.clip(0.75 * y + 0.25 * x, 0, 1)
    arr = a * (1 - t) + b * t
    # vignette
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
    arr *= (1 - 0.35 * np.clip(r, 0, 1) ** 2)[..., None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")


def make_blob(size, color, alpha=90):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([size * 0.2, size * 0.2, size * 0.8, size * 0.8],
                               fill=hex_rgb(color) + (alpha,))
    return im.filter(ImageFilter.GaussianBlur(size * 0.12))


# --------------------------------------------------------------------------
# Audio synthesis (beat bed + auto sound effects)


def synth_audio(total, music, events, path):
    n = int(total * SR) + SR
    mix = np.zeros(n)
    t_all = np.arange(n) / SR
    rng = np.random.default_rng(7)

    def add(sig, at, gain=1.0):
        i = int(at * SR)
        j = min(n, i + len(sig))
        if i < n:
            mix[i:j] += sig[: j - i] * gain

    if music:
        bpm = music.get("bpm", 104)
        beat = 60 / bpm
        vol = music.get("volume", 0.55)
        roots = [55.0, 43.65, 65.41, 49.0]  # A1 F1 C2 G1: Am F C G
        kt = np.arange(int(0.32 * SR)) / SR
        kick = np.sin(2 * np.pi * (45 * kt + 70 * (1 - np.exp(-kt * 30)) / 30)) * np.exp(-kt * 9)
        ht = np.arange(int(0.05 * SR)) / SR
        hat = rng.standard_normal(len(ht))
        hat = np.diff(hat, prepend=0) * np.exp(-ht * 80) * 0.25
        nb = int(total / beat) + 2
        duck = np.ones(n)
        for b in range(nb):
            at = b * beat
            add(kick, at, 0.9 * vol)
            add(hat, at + beat / 2, 0.6 * vol)
            i = int(at * SR)
            m = min(n - i, int(0.22 * SR))
            if m > 0:
                duck[i:i + m] = np.minimum(duck[i:i + m], 0.35 + 0.65 * np.linspace(0, 1, m))
        bar = beat * 4
        pad = np.zeros(n)
        for k in range(int(total / bar) + 2):
            r = roots[k % 4]
            i, j = int(k * bar * SR), min(n, int((k + 1) * bar * SR))
            if i >= n:
                break
            tt = t_all[i:j] - k * bar
            env = np.minimum(1, tt * 4) * np.minimum(1, (bar - tt) * 4)
            bass = np.sin(2 * np.pi * r * tt) + 0.3 * np.sin(2 * np.pi * 2 * r * tt)
            chord = sum(np.sin(2 * np.pi * r * 4 * m_ * tt) for m_ in (1, 1.189, 1.498)) / 3
            pad[i:j] += (0.55 * bass + 0.12 * chord) * env
        mix += pad * duck * 0.5 * vol

    for kind, at in events:
        if kind == "whoosh":
            L = int(0.4 * SR)
            tt = np.arange(L) / SR
            noise = rng.standard_normal(L)
            sweep = np.convolve(noise, np.ones(12) / 12, "same")
            env = np.sin(np.pi * tt / 0.4) ** 2
            add(sweep * env * 0.35, max(0, at - 0.15))
        elif kind == "pop":
            L = int(0.09 * SR)
            tt = np.arange(L) / SR
            f = 900 - 4000 * tt
            add(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 40) * 0.3, at)
        elif kind == "tick":
            L = int(0.015 * SR)
            add(rng.standard_normal(L) * np.exp(-np.arange(L) / SR * 400) * 0.12, at)
        elif kind == "hit":
            L = int(0.6 * SR)
            tt = np.arange(L) / SR
            add(np.sin(2 * np.pi * (38 * tt + 60 * (1 - np.exp(-tt * 20)) / 20)) * np.exp(-tt * 5) * 0.9, at)
        elif kind == "ding":
            L = int(0.7 * SR)
            tt = np.arange(L) / SR
            sig = (np.sin(2 * np.pi * 1318.5 * tt) + 0.5 * np.sin(2 * np.pi * 1975.5 * tt)) * np.exp(-tt * 6)
            add(sig * 0.22, at)

    mix = mix[: int(total * SR)]
    peak = np.max(np.abs(mix)) or 1
    mix = np.tanh(mix / peak * 1.4) * 0.85
    fade = int(0.4 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    data = (mix * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


# --------------------------------------------------------------------------
# Main render


def main():
    global SPEC_DIR
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    preview = "--preview" in sys.argv
    if len(args) != 2:
        print(__doc__)
        sys.exit(1)
    spec_path, out = args
    SPEC_DIR = os.path.dirname(os.path.abspath(spec_path))
    spec = json.load(open(spec_path))

    W, H = spec.get("size", [1080, 1920])
    fps = spec.get("fps", 30)
    scale = 1.0
    if preview:
        scale, fps = 0.5, 15
    W, H = int(W * scale), int(H * scale)
    S = lambda v: int(v * scale)

    brand = spec["brand"]
    col = brand["colors"]
    C = lambda name: hex_rgb(col.get(name, name)) if not str(name).startswith("#") else hex_rgb(name)
    fs = FontSet(brand["fonts"])

    scenes = spec["scenes"]
    starts, t = [], 0.0
    for sc in scenes:
        starts.append(t)
        t += sc["dur"]
    total = t

    # backgrounds per (bg, bg2) pair
    bg_cache = {}

    def bg_for(sc):
        k = (sc.get("bg", "bg"), sc.get("bg2", "bg2"))
        if k not in bg_cache:
            bg_cache[k] = make_gradient(W, H, col.get(k[0], k[0]), col.get(k[1], k[1]))
        return bg_cache[k]

    blob_a = make_blob(S(1100), col.get("accent", "#ffffff"), 55)
    blob_b = make_blob(S(1300), col.get("muted", "#888888"), 45)

    # sound events derived from the storyboard
    events = []
    for i, sc in enumerate(scenes):
        events.append(("hit" if i == 0 else "whoosh", starts[i]))
        for b in sc.get("blocks", []):
            at = starts[i] + b.get("at", 0)
            anim = b.get("anim", "rise")
            if b.get("sfx"):
                events.append((b["sfx"], at))
            elif anim == "pop":
                events.append(("pop", at))
            if "count" in b:
                d = b["count"].get("dur", 1.2)
                k = 0.0
                while k < d:
                    events.append(("tick", at + k))
                    k += 0.06 + 0.1 * (k / d) ** 2
                events.append(("ding", at + d))
            if "strike" in b:
                events.append(("pop", starts[i] + b["strike"]["at"]))

    block_cache = {}

    def block_img(b, text):
        key = (id(b), text)
        if key not in block_cache:
            block_cache[key] = render_text_block(
                fs, text, b.get("font", "head"), S(b.get("size", 100)),
                C(b.get("color", "text")), S(b.get("max_w", 0.86) * 1080),
                align=b.get("align", "center"),
                box=C(b["box"]) if b.get("box") else None,
                box_text=C(b.get("box_text", "bg")))
        return block_cache[key]

    def fmt_count(c, v):
        s = f"{int(round(v)):,}"
        return f"{c.get('prefix', '')}{s}{c.get('suffix', '')}"

    def draw_frame(tg):
        # which scene
        i = max(k for k in range(len(scenes)) if starts[k] <= tg) if tg >= 0 else 0
        sc, ts = scenes[i], tg - starts[i]
        frame = bg_for(sc).copy().convert("RGBA")
        # drifting blobs
        bx = int(W * 0.5 + W * 0.35 * math.sin(tg * 0.35)) - blob_a.width // 2
        by = int(H * 0.25 + H * 0.06 * math.cos(tg * 0.5)) - blob_a.height // 2
        frame.paste(blob_a, (bx, by), blob_a)
        bx = int(W * 0.4 + W * 0.3 * math.cos(tg * 0.27)) - blob_b.width // 2
        by = int(H * 0.8 + H * 0.05 * math.sin(tg * 0.4)) - blob_b.height // 2
        frame.paste(blob_b, (bx, by), blob_b)

        for b in sc.get("blocks", []):
            at = b.get("at", 0)
            if ts < at:
                continue
            lt = ts - at
            anim = b.get("anim", "rise")
            text = b["text"]
            if "count" in b:
                c = b["count"]
                p = ease_out_cubic(clamp(lt / c.get("dur", 1.2)))
                v = c.get("from", 0) + (c["to"] - c.get("from", 0)) * p
                text = text.replace("{n}", fmt_count(c, v)) if "{n}" in text else fmt_count(c, v)
                img = render_text_block(
                    fs, text, b.get("font", "num"), S(b.get("size", 120)),
                    C(b.get("color", "accent")), S(b.get("max_w", 0.9) * 1080),
                    box=C(b["box"]) if b.get("box") else None,
                    box_text=C(b.get("box_text", "bg")))
            elif anim == "type":
                # left-to-right wipe reveal: reads as typing, works for any wrap
                full = block_img(b, text)
                p = clamp(lt / max(0.01, b.get("type_dur", len(text) * 0.035)))
                img = Image.new("RGBA", full.size, (0, 0, 0, 0))
                cw = int(full.width * p)
                if cw > 0:
                    img.paste(full.crop((0, 0, cw, full.height)), (0, 0))
            else:
                img = block_img(b, text)

            alpha, sc_f, dy = 1.0, 1.0, 0
            if anim == "pop":
                p = clamp(lt / 0.38)
                sc_f = 0.55 + 0.45 * ease_out_back(p)
                alpha = clamp(lt / 0.12)
            elif anim == "rise":
                p = ease_out_cubic(clamp(lt / 0.45))
                dy = int((1 - p) * S(70))
                alpha = p
            elif anim == "fade":
                alpha = clamp(lt / 0.4)
            # exit: everything in the scene fades in the last 0.12 s
            alpha *= clamp((sc["dur"] - ts) / 0.12)
            if "strike" in b and ts >= b["strike"]["at"]:
                alpha *= 0.55
            if sc_f != 1.0:
                img = img.resize((max(1, int(img.width * sc_f)), max(1, int(img.height * sc_f))), Image.LANCZOS)
            if alpha < 1:
                a = img.getchannel("A").point(lambda v: int(v * alpha))
                img = img.copy()
                img.putalpha(a)
            cx = int(b.get("x", 0.5) * W)
            cy = int(b.get("y", 0.5) * H) + dy
            frame.alpha_composite(img, (cx - img.width // 2, cy - img.height // 2))
            if "strike" in b and ts >= b["strike"]["at"]:
                p = ease_out_cubic(clamp((ts - b["strike"]["at"]) / 0.3))
                base = block_img(b, text)
                x0 = cx - base.width // 2
                d = ImageDraw.Draw(frame)
                d.line([x0, cy, x0 + int(base.width * p), cy],
                       fill=C(b["strike"].get("color", "danger")), width=S(12))

        # retention progress bar + handle
        d = ImageDraw.Draw(frame)
        d.rectangle([0, 0, W, S(10)], fill=(255, 255, 255, 40))
        d.rectangle([0, 0, int(W * tg / total), S(10)], fill=C("accent"))
        if brand.get("handle"):
            hf = brand.get("handle_font", "body")
            himg = render_text_block(fs, brand["handle"], hf, S(40), C("muted"), W, shadow=False)
            frame.alpha_composite(himg, ((W - himg.width) // 2, H - S(150)))
        # scene-cut punch: brief zoom on the first frames of a scene
        if i > 0 and ts < 0.12:
            z = 1 + 0.04 * (1 - ts / 0.12)
            zw, zh = int(W * z), int(H * z)
            frame = frame.resize((zw, zh), Image.BILINEAR).crop(
                ((zw - W) // 2, (zh - H) // 2, (zw - W) // 2 + W, (zh - H) // 2 + H))
        return frame.convert("RGB")

    base = os.path.splitext(out)[0]
    wav = base + ".wav"
    synth_audio(total, spec.get("music", {"bpm": 104}), events, wav)

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    nframes = int(round(total * fps))
    for f in range(nframes):
        ff.stdin.write(draw_frame(f / fps).tobytes())
        if f % fps == 0:
            print(f"\r  frame {f}/{nframes}", end="", flush=True)
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    print(f"\r  wrote {out} ({total:.1f}s, {nframes} frames)")

    # cover = hook scene, fully built; contact sheet = end of each scene
    cover_t = min(scenes[0]["dur"] - 0.2, max([b.get("at", 0) for b in scenes[0].get("blocks", [])] + [0]) + 0.6)
    draw_frame(cover_t).save(base + ".cover.jpg", quality=92)
    thumbs = [draw_frame(starts[k] + scenes[k]["dur"] - 0.15).resize((W // 4, H // 4)) for k in range(len(scenes))]
    sheet = Image.new("RGB", (len(thumbs) * (W // 4 + 10) + 10, H // 4 + 20), (20, 20, 20))
    for k, th in enumerate(thumbs):
        sheet.paste(th, (10 + k * (W // 4 + 10), 10))
    sheet.save(base + ".sheet.jpg", quality=85)
    print(f"  wrote {base}.cover.jpg and {base}.sheet.jpg")


if __name__ == "__main__":
    main()
