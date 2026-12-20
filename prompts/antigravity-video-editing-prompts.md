# Prompts from the video: "Google Antigravity Video Editing — FREE Faceless Reel"

These are the **8 prompts I actually typed** in the video, in order, copied from Antigravity's own chat history
(19 Dec 2026, 19:10 → 19:58 IST, model **Gemini Hydrogen (High)**, one chat in an empty project folder).

Each step has:
- **As typed in the video**: word for word, typos included.
- **Copy-paste version**: the same request, written a bit more clearly, for you to paste.

Times like `▶ 3:30` are the matching chapters in the video.

---

## 1. Can it edit videos? `▶ 3:30`

**As typed in the video**
```
bhai simple question first. can you edit videos? like i want instagram reels, my face cam from iphone + animations on top, like those explainer reels. possible from this folder or not?
```

**Copy-paste version**
```
Simple question first: can you edit videos from this folder? I want Instagram reels: my iPhone face cam with animations on top, like explainer reels. Check which tools are installed (ffmpeg, ffprobe, python, node, npm) and tell me what is missing.
```

## 2. Install the tools `▶ 5:06`

**As typed in the video**
```
Install all suggested one , also install hyper frame , remotion , whisper
```

**Copy-paste version**
```
Install all the tools you suggested. Also install HyperFrames (https://github.com/heygen-com/hyperframes), Remotion and Whisper (faster-whisper). Use my GPU if one is available, and tell me what each one is for.
```

## 3. Add the animate skill `▶ 6:49`

**As typed in the video**
```
one more skill bhai, https://github.com/cth9191/animate . its a claude plugin but inside there is a skill folder. read it first, tell me what it does and if it can work here in antigravity, then install it in this project
```

**Copy-paste version**
```
One more skill: https://github.com/cth9191/animate. It's a Claude plugin, but there is a skill folder inside. Read it first, tell me what it does, whether it runs any scripts, and whether it can work here in Antigravity. Then install it in this project.
```

## 4. Check the project folders `▶ 6:49`

I made three folders first: `1_Reference` (reference reels), `2_Fac_cam_raw` (my raw clip / audio) and `3_final_video`.

**As typed in the video**
```
I have created three folder inside current folder go & check this
```

**Copy-paste version**
```
I created three folders in this project: 1_Reference, 2_Fac_cam_raw and 3_final_video. Check them and tell me what you will use each one for.
```

## 5. Study the reference reels → style guide `▶ 8:09 – 11:51`

**As typed in the video**
```
i added reference reels in references folder. watch them and tell me what each one is about and how its edited. ok now study them properly. shot lengths, scene cuts, colours, fonts, text style, how the hook is written, how fast they talk. save it all as a style guide i can reuse later. Analyse at 30 FPS
```

**Copy-paste version**
```
I added reference reels to the 1_Reference folder. Watch them and tell me what each one is about and how it's edited. Then study them properly at 30 fps: shot lengths, scene cuts, colours (hex codes), fonts, text style, how the hook is written and how fast they talk. Save it all as STYLE_GUIDE.md so I can reuse it later. Tell me honestly what you measured and what you only sampled.
```

> 💡 **Shortcut:** install the **reel-style-guide** skill from this repo and just say
> *"Study the reels in 1_Reference with the reel-style-guide skill and write STYLE_GUIDE.md."*
> It measures every frame at 30 fps and makes contact sheets for the agent to check.

## 6. Topic ideas `▶ 11:51`

**As typed in the video**
```
give me 5 reel topic ideas in this style.
```

**Copy-paste version**
```
Give me 5 reel topic ideas in this style. The hook should be something everyone has faced. Hinglish, about 1 minute each. For each one, say which look from the style guide fits.
```

## 7. Write the script `▶ 11:51`

I picked idea #4 from its list.

**As typed in the video**
```
. How FASTag Reads a Battery-Less Sticker in Milliseconds (Tech + Infra · Warm-Dark Gold or Blueprint Navy) - Provide full 40 to 60 seconds script
```

**Copy-paste version**
```
Let's do idea 4: "How FASTag Reads a Battery-Less Sticker in Milliseconds" (Tech + Infra, Warm-Dark Gold or Blueprint Navy look). Write the full 40–60 second script in Hinglish, following STYLE_GUIDE.md: hook formula, speaking speed and beat map.
```

## 8. Make the faceless reel `▶ 13:57`

**As typed in the video**
```
I will not my face cam , you use this script and generate video . For voice type use the existing the audio pitch
```

**Copy-paste version**
```
I won't give you my face cam. Use this script and make the whole reel yourself: AI voice-over (match the pitch of the audio file in 2_Fac_cam_raw), Remotion scenes, text and sound effects, following STYLE_GUIDE.md. Export 1080x1920, 30 fps, to 3_final_video.
```

---

**Result:** a 57.8-second faceless Hindi reel. It used an edge-tts voice (`hi-IN-MadhurNeural`), Remotion scenes and an SFX
bed, and the whole session used about 4 % of the weekly limit. For a free alternative voice, I also showed ElevenLabs
(elevenlabs.io) in the video.

Made by **aiwithfz.ai** · part of [reel-style-guide](../README.md)
