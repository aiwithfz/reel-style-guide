# 🎞 Reel Style Guide — an AI agent skill that studies viral reels and writes your style guide

Give your AI agent a folder of reference reels (Instagram Reels, YouTube Shorts, TikTok). It measures them
**frame by frame at 30 fps** and writes a reusable **`STYLE_GUIDE.md`** you (or the agent) can follow for every new video:

* ✂️ **Pacing** — shot lengths, hard cuts per minute, visual changes per minute, micro cuts, static seconds
* 🎨 **Colours** — the palette as hex codes, dark/light theme, accent colours
* 🗣️ **Voice** — words per minute (overall, while speaking, first 10 seconds), pauses, the hook sentence
* 🔊 **Sound** — loudness (LUFS), true peak, silences
* 🔤 **Text & layout** — fonts, caption position, highlight colours, cards, transitions (the agent reads these
  from contact sheets the script makes)
* 🪝 **Hook formulas** — fill-in-the-blank patterns from how the references open
* 🧾 A **"Recipe for my next reel"** with concrete targets

Works with **Claude Code**, **Google Antigravity** and any agent that reads `SKILL.md` skills.
Everything runs on your own computer.

▶️ **Watch the full video (Hindi):** [Google Antigravity Made My Faceless Reel for FREE (No Paid Claude)](https://youtu.be/_gxYZVCTKE4)

📝 **From the Antigravity video?** All 8 prompts I used are in
[`prompts/antigravity-video-editing-prompts.md`](prompts/antigravity-video-editing-prompts.md). Each one is shown exactly as typed, plus a copy-paste version.

---

## What you need

| | |
|---|---|
| **FFmpeg** (with ffprobe) on PATH | [ffmpeg.org/download](https://ffmpeg.org/download.html) — Windows: `winget install Gyan.FFmpeg` |
| **Python 3.9+** with **numpy** | `pip install numpy` |
| *optional* **faster-whisper** | speech speed + hook text (uses an NVIDIA GPU if available, else the CPU) |
| *optional* **opencv-python** or **Pillow** | time labels on the contact sheets |

Easiest: let your agent check and install them — the skill asks before installing anything.

## Install the skill

**Just ask your agent** (that's how it's done in the video):

> Install this skill from https://github.com/aiwithfz/reel-style-guide — explain first whether it runs any script, then install.

Or copy the folder yourself so that `SKILL.md` sits directly inside it:

| Agent | Folder |
|---|---|
| Claude Code (all projects) | `~/.claude/skills/reel-style-guide/` |
| Claude Code (one project) | `<project>/.claude/skills/reel-style-guide/` |
| Google Antigravity (one project) | `<project>/.agents/skills/reel-style-guide/` (older versions: `.agent/skills/`) |
| Google Antigravity (all projects) | `~/.gemini/config/skills/reel-style-guide/` (older: `~/.gemini/antigravity/skills/`) |
| Other agents | their skills folder, usually `.agents/skills/` |

```bash
git clone https://github.com/aiwithfz/reel-style-guide ~/.claude/skills/reel-style-guide
```

Start a new chat after installing so the agent sees the skill.

## Use it

Put 3–10 reference reels in a folder (e.g. `1_Reference/`) and tell your agent:

> Study the reels in `1_Reference` with the reel-style-guide skill — shot lengths, scene cuts, colours, fonts,
> text style, how the hook is written, how fast they talk — and save a style guide I can reuse.

You get:

```
STYLE_GUIDE.md                 ← the guide
style_analysis/
  summary.md                   ← one table for all reels + their hooks
  <reel>/metrics.json          ← every shot, pacing, motion, palette, loudness, speech numbers
  <reel>/shots_01.jpg          ← middle frame of every shot, with time + length
  <reel>/timeline_01.jpg       ← one frame every 2 seconds
  <reel>/hook.jpg              ← the first 3 seconds, 5 frames per second
  <reel>/transcript.txt        ← word-timed transcript (with faster-whisper)
```

Then, for your next video: *"Make my next reel following STYLE_GUIDE.md."*

### Run the script yourself (no agent)

```bash
python scripts/analyze_reels.py 1_Reference --out style_analysis
python scripts/analyze_reels.py 1_Reference --out style_analysis --language hi --model medium
python scripts/analyze_reels.py clip1.mp4 clip2.mp4 --transcribe off
```

| Option | Meaning |
|---|---|
| `--fps 30` | analysis frame rate |
| `--language hi` / `en` | speech language (Hinglish: `hi` writes Devanagari, `en` Latin letters) |
| `--model small` | faster-whisper model: tiny, base, small, medium, large-v3 |
| `--transcribe auto\|on\|off` | speech analysis (auto = if faster-whisper is installed) |
| `--timeline-every 2` | seconds between timeline-sheet frames |
| `--cut-threshold 0.35` | how big a colour jump counts as a hard cut |

Speed: about 15 seconds per minute of video, plus transcription.

## Hinglish mein quick start

1. Apne agent (Claude Code / Antigravity) ko bolo: *"Is skill ko install karo: https://github.com/aiwithfz/reel-style-guide"*
2. Reference reels ek folder mein daalo (3–10 reels).
3. Bolo: *"reel-style-guide skill se in reels ko study karo aur STYLE_GUIDE.md bana do."*
4. Agla reel: *"STYLE_GUIDE.md follow karke meri next reel banao."*

## Honest limits

* **Measured** numbers come from the script (every frame for cuts and motion). **Fonts, captions, layouts and
  transitions are judged by the agent from contact sheets** — samples, not every frame. The guide labels which is which.
* Hard-cut counts miss continuous camera moves and soft transitions (common in 3D explainer reels);
  "visual changes per minute" catches more but is approximate — the agent checks it on the timeline sheets.
* Transcripts can contain errors, especially for mixed languages.
* Use references **for study**. Don't re-upload or copy other creators' footage, music or scripts.

## Privacy

The script runs locally and uploads nothing. faster-whisper downloads its speech model from Hugging Face the first
time. Your agent of course sees the numbers, sheets and transcripts it reads.

---

Made by **aiwithfz.ai** · MIT License
