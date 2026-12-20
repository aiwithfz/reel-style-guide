---
name: reel-style-guide
description: Study reference reels or short videos (Instagram Reels, YouTube Shorts, TikTok) frame by frame and write a reusable STYLE_GUIDE.md with measured numbers — shot lengths, cuts and visual changes per minute, motion, colour palette (hex), loudness, speaking speed — plus hook formulas, caption/text style, layouts and transitions read from contact sheets. Use when the user gives reference videos and asks to study their style, make a style guide, analyse reels, or match a new video to references.
---

# Reel style guide

Turns a folder of reference videos into a `STYLE_GUIDE.md` that an editor (human or AI) can follow for the next video.
Two kinds of evidence go into it, and the guide must keep them apart:

- **Measured** — numbers from `scripts/analyze_reels.py`: it decodes **every frame at 30 fps** for cuts and motion,
  2 frames per second for colours, FFmpeg loudnorm for loudness, faster-whisper word timestamps for speech.
- **Observed** — what you see on the contact sheets it makes (fonts, captions, layouts, transitions, branding).
  The sheets are samples (every shot's middle frame, a frame every 2 s, the first 3 s at 5 fps). Say "seen on the
  sheets", never "watched every frame".

## Steps

1. **Inputs.** Ask for the reference folder if it was not given (3–10 videos works best). Ask what the guide is for
   (their next reel's topic, face cam or faceless, language) if it is not clear — it shapes the "Recipe" section.

2. **Tools.** Check `ffmpeg -version`, `ffprobe -version`, and `python -c "import numpy"`.
   Optional: `opencv-python` or `Pillow` (time labels on sheets), `faster-whisper` (speech speed, hook text).
   If something is missing, tell the user what and why, and **ask before installing**. Prefer a virtual environment:
   `python -m venv .venv` then `.venv/bin/pip install -r <skill>/requirements.txt` (Windows: `.venv\Scripts\pip`).
   Never install into the system Python without asking.

3. **Measure.** Run (the analysis takes ~15 s per minute of video, plus transcription):
   ```
   python <skill>/scripts/analyze_reels.py <reference folder> --out style_analysis
   ```
   Useful options: `--language hi` / `--language en` (speech language; Hinglish with `hi` comes out in Devanagari,
   with `en` in Latin letters — word counts work either way), `--model small|medium|large-v3`, `--transcribe off`,
   `--timeline-every 1` (denser timeline sheets). Run it in the background if there are many long videos.

4. **Look.** Read `style_analysis/summary.md` first. Then, for **every** reel, open and actually look at
   `hook.jpg`, every `shots_NN.jpg` and every `timeline_NN.jpg`, and read `transcript.txt`. Write down per reel:
   - text: font family type (serif / sans / condensed / mono), weight, case, size relative to the frame, position
     (% of height), words per caption, highlight colour, outline/shadow/pill/card;
   - layouts: full-screen video, split screen, face cam, picture-in-picture, diagrams, UI cards, B-roll;
   - transitions: hard cut, continuous camera move, wipe, zoom/punch-in, flash, dissolve — confirm them on the
     timeline sheets (the script's cut count **misses continuous camera moves and soft transitions**; its
     "visual changes per minute" catches more but is approximate);
   - recurring elements: corner tags, handle, episode number, progress bar, logo, end card;
   - the hook (first 3 s visual + first sentence) and the ending / call to action.

5. **Group.** If the references come from different creators or looks, describe each group separately and only
   then write a combined recommendation. Never average two different styles into one fake style.

6. **Write `STYLE_GUIDE.md`** from `templates/STYLE_GUIDE_TEMPLATE.md` (in the user's project, or where they ask).
   Rules:
   - Every number comes from `metrics.json` / `summary.md` and names its reel. Never invent or round up numbers.
   - Label sections or lines **Measured** or **Observed**. Colours read off the sheets are approximate (`≈#F2CB7C`).
   - Hooks and scripts: write fill-in-the-blank **formulas**, not copies of their lines. Transcripts can have errors.
   - The "Recipe for my next reel" section gives concrete targets (length, cuts or changes per minute, words per
     minute, caption rules, palette, loudness) adapted to the user's own format (e.g. face cam vs faceless).
   - Finish with "How this was measured" (tools, fps, what was sampled, known limits).

7. **Report** to the user: where the guide is, the 5 most important findings, what is measured vs observed, and
   anything you could not check (no audio, transcription off, a file that failed). Keep `style_analysis/` — the guide
   points to its sheets.

## Notes

- References are for **study only**. Don't copy their footage, characters, music or exact scripts into new videos.
- Everything runs locally. faster-whisper downloads its model once from Hugging Face on first use.
- Re-running on more references later: run the script again on the new files into the same `--out` folder, then
  update the guide (the summary is rewritten for the files in that run, so pass all files when you want one table).
