# Storyboard format

`scripts/render.py` reads one JSON file. Relative font paths resolve from the storyboard's folder.

## Top level

```json
{
  "size": [1080, 1920],
  "fps": 30,
  "music": { "bpm": 104, "volume": 0.55 },
  "brand": { ... },
  "scenes": [ ... ]
}
```

`music` set to `null` gives sound effects only.

## brand

```json
"brand": {
  "colors": { "bg": "#0e1f1a", "bg2": "#1f4d41", "accent": "#e4c661",
              "text": "#faf8f2", "muted": "#93ceb7", "danger": "#e0604f" },
  "fonts": {
    "head": { "path": "assets/Brand.ttf", "axes": { "wght": 800 }, "fallback": "num" },
    "body": { "path": "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf" },
    "num":  { "path": "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf" }
  },
  "handle": "example.com"
}
```

- `bg` and `bg2` make the default gradient. `accent` colours the progress bar. `muted` colours the handle.
- `axes` sets variable font axes by tag (`wght`, `opsz` and so on).
- `fallback` names another font key that draws any glyph the primary font lacks. Inter Display covers the ₦, € and £ signs.

## scenes

```json
{ "id": "hook", "dur": 2.8, "bg": "deep", "bg2": "bg2", "blocks": [ ... ] }
```

`bg` and `bg2` take a colour name or a hex code. Each scene starts with a whoosh (the first with a low hit) and a slight zoom punch.

## blocks

| Key | Meaning | Default |
|---|---|---|
| `text` | The words. `\n` forces a line break. Use `{n}` with `count`. | required |
| `font` | Font key | `head` (`num` for counters) |
| `size` | Pixel size at 1080 wide | 100 |
| `color` | Colour name or hex | `text` |
| `x`, `y` | Centre position as a fraction of width and height | 0.5, 0.5 |
| `max_w` | Wrap width as a fraction of 1080 | 0.86 |
| `at` | Seconds after the scene starts | 0 |
| `anim` | `rise`, `pop`, `fade`, `type` (wipe reveal) or `none` | `rise` |
| `box`, `box_text` | Draws a rounded pill in `box` with the text in `box_text` | none |
| `count` | `{ "from": 0, "to": 54000, "prefix": "₦", "suffix": "", "dur": 1.2 }` | none |
| `strike` | `{ "at": 2.0, "color": "danger" }` dims the block and draws a line through it | none |
| `sfx` | Overrides the automatic sound: `hit`, `pop`, `whoosh`, `ding`, `tick` | auto |

Automatic sounds: `pop` animations play a pop, counters tick and end on a ding, strikes play a pop.

## Layout guide (fractions of height)

- 0.13 and above: keep clear (platform top bar).
- 0.22 to 0.75: main content.
- 0.80 and below: keep clear of key content (captions and buttons).
- Headlines 110 to 170 px, supporting lines 48 to 70 px, fine print at least 34 px.
