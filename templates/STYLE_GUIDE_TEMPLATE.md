# <Style name> — Reel Style Guide

> Made from <N> reference reels with the `reel-style-guide` skill on <date>.
> **Measured** = numbers from `analyze_reels.py` (every frame at 30 fps). **Observed** = read from the contact sheets.
> Analysis files: `style_analysis/` (summary.md, per-reel metrics.json and sheets).

## 0. References
| Reel | Creator / group | Length | Topic | Notes |
|---|---|---|---|---|
| | | | | |

Groups: <A = …, B = …> (describe each group separately below when they differ).

## 1. Canvas & export — Measured
- Aspect / resolution / fps of the references: …
- Export target for my reels: … (e.g. 1080×1920, 30 fps constant)
- Loudness of the references: … LUFS integrated, … dBTP peak → target: …
- Safe zones (platform UI): keep text inside … (Observed on the sheets: where their captions sit)

## 2. Pacing — Measured
| Metric | Group A | Group B | Target for my reels |
|---|---|---|---|
| Length | | | |
| Hard cuts / min | | | |
| Visual changes / min (approx.) | | | |
| Median shot length | | | |
| Shot length p10–p90 | | | |
| Micro cuts < 0.5 s | | | |
| Static seconds % | | | |
| Longest stretch without a visual change | | | |

Beat map (time → what happens), from the timeline sheets + transcript:
1. 0–3 s: …
2. …

## 3. Motion & transitions — Observed (confirmed on the timeline sheets)
- Transition types and how often: …
- Camera: push-ins / flyovers / static / punch-ins on face …
- What changes every ~N seconds when there is no cut: …

## 4. Voice & script pace — Measured
| Reel | Words | WPM overall | WPM active speech | WPM first 10 s | First word at | Pauses > 0.5 s |
|---|---|---|---|---|---|---|
| | | | | | | |

Rules: speed target, pauses, register (language mix, "tum"/"aap", jargon), no slow intros …

## 5. Hook formulas — Observed (transcripts + hook sheets)
1. **<Name>** (reel …): "<fill-in-the-blank pattern>"
2. …
First 3 seconds on screen: …

## 6. Colours — Measured (palette) + Observed (text / accents ≈)
- Group A background / midtones / highlight / text: `#…` …
- Group B …
- Semantic colours (good / bad / highlight / numbers): …

## 7. Typography & on-screen text — Observed
- Fonts (type, weight, case; closest free fonts): …
- Captions: position (% of height), words per chunk, highlight rule, shadow/outline/pill …
- Cards / labels / callouts: …

## 8. Layouts & recurring elements — Observed
- Layouts used and when: …
- Branding: corner tags, handle, episode number, progress bar, logo …

## 9. Sound — Measured + Observed
- Music bed level vs voice, SFX on cuts/labels, silence use …

## 10. Ending & call to action — Observed
- How the last 5–10 s go: …

## 11. Recipe for my next reel
- Format: … (face cam / faceless, length)
- Pace: … words per minute, a visual change every … s, hard cut every … s
- Hook: formula #…, first visual …
- Text: font …, captions …, highlight colour …
- Palette: …
- Sound: … LUFS, music …, SFX …
- Checklist before export: …

## 12. Do / Don't
| Do | Don't |
|---|---|
| | |

## 13. How this was measured
- `analyze_reels.py`: every frame at 30 fps (colour-histogram + pixel jumps → hard cuts; 1/3-s change peaks → visual
  changes), 2 frames/s k-means palette, FFmpeg loudnorm, faster-whisper <model> word timestamps (<language>).
- Contact sheets: middle frame of every shot, one frame every 2 s, first 3 s at 5 fps.
- Limits: hard-cut counts miss continuous camera moves and soft transitions; small pop-ins can be missed by the
  visual-change count; transcripts can contain errors; fonts and text colours are judged by eye.
