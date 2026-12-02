---
name: viral-video
description: Plan, script and render a short-form vertical video (9:16, 15 to 45 seconds) built to stop the scroll and get shared, for any of Abiola's businesses (HopperTax, Wigsmith, Mamaput, Digiceipts, Onterra, Nikstalis and others). Produces a finished MP4 with kinetic captions, animated numbers, a synthesised beat and sound effects, plus a cover frame and a ready-to-post caption kit. Use this whenever the user asks for a viral video, a Reel, a TikTok, a YouTube Short, a promo clip, a social video, "something that will blow up", or wants to market a product or launch with video, even if they do not say "viral".
---

# Viral video

Make a short vertical video for a real business, from angle to finished MP4, rendered locally with `scripts/render.py` (Pillow, numpy, fonttools, ffmpeg).

The thing that makes a video spread is almost never production polish. It is a hook that earns the next two seconds, one idea that pays off, and a reason to send it to a friend. Spend most of the effort on the angle and the script; the renderer handles the rest.

## Workflow

### 1. Pick the project and gather ground truth

- Find the project in Jarvis (`list_projects`, `get_project`) or the user's message. If it has a GitHub repo under CordCraft, attach and clone it: the repo is where the real prices, claims, brand colours and fonts live.
- Collect: what it sells, who buys, price, the one claim you can prove, brand colours (grep the CSS for the most-used hex codes) and brand fonts.
- Every number on screen must trace back to a source: the codebase, the business's own site, or a cited web source. Write the source next to each figure in the post kit. A viral video with a wrong number does lasting damage to a brand, so this step is not optional.

### 2. Choose the angle

Read `references/playbook.md` and pick ONE hook formula. Good angles for a business usually come from:

- Money the viewer is leaving on the table (best for tax, finance, pricing).
- A myth the audience believes, flipped.
- A before and after, or a transformation (best for wigs, food, property, design).
- A timely deadline or rule change.

Write three candidate hooks, score each on curiosity, specificity and relevance to the buyer, and keep the best. State in one line who should share this video and why.

### 3. Script to beats

Use the six-beat structure (about 30 seconds total; scale down for 15 seconds):

| Beat | Time | Job |
|---|---|---|
| Hook | 0 to 3 s | Stop the scroll. Big text, a question or bold claim. |
| Setup | 3 to 7 s | The rule, problem or promise in one line. |
| Proof | 7 to 14 s | A concrete example with real numbers, ideally counting up. |
| Payoff | 14 to 20 s | The result, made visual (strike the old number, reveal the new). |
| Twist | 20 to 25 s | The catch, urgency or deadline. Keeps people to the end. |
| CTA | 25 to 30 s | Brand, price, URL, and a share prompt ("Send this to someone who..."). |

Rules that matter:

- Design for sound off. All meaning lives in the on-screen text.
- At most about 8 words on screen at once, and no more than 3 or 4 seconds per idea.
- Each scene should change something on screen within the first half second.
- Keep important content between roughly 13% and 80% of the frame height. Platform UI covers the top bar, the bottom caption area and the right-hand buttons.

### 4. Write the storyboard and render

- Create `viral-videos/<project>-<angle>/` in the working repo. Put brand fonts in `assets/` (extract inlined webfonts from CSS with fontTools if needed).
- Write `storyboard.json`. The format is in `references/storyboard-format.md`; copy the HopperTax example at `viral-videos/hoppertax-rent-relief/storyboard.json` when one exists, because it shows every feature.
- Preview first (about 5 seconds to render):
  `python <skill>/scripts/render.py storyboard.json preview.mp4 --preview`
- Look at `preview.sheet.jpg` and `preview.cover.jpg` with the Read tool. Check for orphaned single words, text running off the edge, collisions and missing glyphs (the ₦ sign and similar need a `fallback` font). Fix and re-preview.
- Render the final: `python <skill>/scripts/render.py storyboard.json <name>.mp4`. Delete the preview files.
- Verify with ffprobe (1080x1920, 30 fps, H.264 and AAC) and confirm loudness lands near -14 LUFS (`ffmpeg -i x.mp4 -af ebur128 -f null -`). The renderer normalises it.
- Grab three or four frames from the middle of the video and view them. The contact sheet only shows scene ends, so mid-animation bugs hide there.

### 5. Write the post kit

Save `POST-KIT.md` next to the video with:

- The caption (first line repeats the hook; keep it short), five to eight hashtags mixing broad and niche, and the pinned comment.
- Platform notes: best posting window for the audience's time zone, cover frame, and the on-screen text for accessibility.
- Three hook variants to A/B test by re-rendering only the first scene.
- A sources table for every figure in the video.
- What to measure after 48 hours: 3-second hold rate, average watch percentage, shares, saves, and profile or link clicks.

### 6. Deliver

Commit the skill changes and the video folder to the working branch, push, and send the MP4 and cover to the user with SendUserFile. In the reply, give the hook, the one-line rationale and anything that needs the owner's judgement (claims, tone, whether to record a voiceover).

## Going further

- A human face and voice outperform text-only video on most platforms. Suggest that the founder records a voiceover reading the on-screen script, and remux it with ffmpeg over the rendered video, ducking the music.
- Real product footage or photos can be used as scene backgrounds by extending the renderer. Keep the kinetic text on top.
- Make the video into a series: the same format with a new number each week builds recognition faster than one-off videos.

## Source note

This skill was requested from a post by @tuanle on X (status 2127094045239566601). The post could not be fetched from the build environment, so the method here is built on established short-form practice. If the post describes specific steps, prompts or tools, add them to `references/playbook.md` under "Source method" and adjust the workflow.
