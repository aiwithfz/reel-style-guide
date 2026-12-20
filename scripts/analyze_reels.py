#!/usr/bin/env python3
"""
analyze_reels.py - measure reference reels frame by frame and write the numbers a style guide needs.

For every video it writes (in OUT/<video name>/):
  metrics.json      canvas, fps, every shot (start/end/length), cuts per minute, motion, colour palette,
                    loudness, and (if faster-whisper is installed) words per minute + the hook text
  shots_NN.jpg      contact sheet: the middle frame of every shot, with its time
  hook.jpg          the first 3 seconds, one frame every 0.2 s
  transcript.txt    word-timed transcript (only with faster-whisper)
and in OUT/:
  summary.md        one table across all reels + hooks (read this first)
  summary.json      the same data for scripts

Needs: Python 3.9+, numpy, FFmpeg + ffprobe on PATH.
Optional: opencv-python or Pillow (time labels on the sheets), faster-whisper (speech speed + hook text).

Usage:
  python analyze_reels.py REFERENCE_FOLDER_OR_FILES... --out style_analysis
  python analyze_reels.py refs/ --out style_analysis --transcribe off
  python analyze_reels.py refs/ --out style_analysis --language hi --model small
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

import numpy as np

VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi")


# ----------------------------------------------------------------------------- helpers
def run(cmd, binary=False):
    p = subprocess.run(cmd, capture_output=True)
    if not binary:
        return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
    return p.returncode, p.stdout, p.stderr


def need(tool):
    try:
        subprocess.run([tool, "-version"], capture_output=True, check=True)
    except Exception:
        sys.exit(f"ERROR: '{tool}' was not found on PATH. Install FFmpeg (it includes ffprobe) and try again.")


def fmt_t(s):
    return f"{int(s // 60)}:{s % 60:05.2f}"


def probe(path):
    code, out, err = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path])
    if code != 0:
        raise RuntimeError(f"ffprobe failed: {err.strip()[:200]}")
    d = json.loads(out)
    v = next((s for s in d["streams"] if s.get("codec_type") == "video"), None)
    a = next((s for s in d["streams"] if s.get("codec_type") == "audio"), None)
    if v is None:
        raise RuntimeError("no video stream")
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(float(sd["rotation"]))
    rot = int(v.get("tags", {}).get("rotate", rot) or rot)
    if abs(rot) % 180 == 90:
        w, h = h, w
    num, den = (v.get("avg_frame_rate") or v.get("r_frame_rate") or "30/1").split("/")
    fps = float(num) / float(den) if float(den) else 30.0
    dur = float(d["format"].get("duration") or v.get("duration") or 0)
    return {
        "width": w, "height": h, "fps": round(fps, 3), "duration_s": round(dur, 2),
        "video_codec": v.get("codec_name"), "pix_fmt": v.get("pix_fmt"),
        "color_transfer": v.get("color_transfer"),
        "audio": None if a is None else {
            "codec": a.get("codec_name"), "sample_rate": int(a.get("sample_rate", 0) or 0),
            "channels": a.get("channels")},
        "size_mb": round(float(d["format"].get("size", 0)) / 1e6, 1),
    }


def aspect_label(w, h):
    r = w / h
    for name, val in (("9:16", 9 / 16), ("4:5", 4 / 5), ("1:1", 1.0), ("16:9", 16 / 9), ("4:3", 4 / 3)):
        if abs(r - val) < 0.02:
            return name
    return f"{w}:{h}"


# ----------------------------------------------------------------------------- frames
def frame_stream(path, fps, w, h):
    """Yield small RGB frames (h, w, 3) at a constant analysis fps."""
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-an", "-vf", f"fps={fps},scale={w}:{h}:flags=area",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n = w * h * 3
    try:
        while True:
            buf = p.stdout.read(n)
            if len(buf) < n:
                break
            yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    finally:
        p.stdout.close()
        p.wait()


def grab_frames(path, fps, idx, w, h):
    """Return {frame_index: RGB image} for the given analysis-fps frame numbers (one decode pass)."""
    if not idx:
        return {}
    idx = sorted(set(idx))
    out = {}
    for k in range(0, len(idx), 60):  # keep the select expression short
        part = idx[k:k + 60]
        expr = "+".join(f"eq(n\\,{i})" for i in part)
        cmd = ["ffmpeg", "-v", "error", "-i", path, "-an", "-vf",
               f"fps={fps},select='{expr}',scale={w}:{h}:flags=lanczos",
               "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        code, raw, err = run(cmd, binary=True)
        n = w * h * 3
        for j, i in enumerate(part):
            if (j + 1) * n <= len(raw):
                out[i] = np.frombuffer(raw[j * n:(j + 1) * n], np.uint8).reshape(h, w, 3)
    return out


# ----------------------------------------------------------------------------- shots + motion
def analyse_frames(path, fps, sw, sh, cut_thr):
    hist_d, pix_d, samples, tiny = [], [], [], []
    prev_h = prev_l = None
    for i, f in enumerate(frame_stream(path, fps, sw, sh)):
        g = f[..., 1].astype(np.float32)
        tiny.append(g[: g.shape[0] // 5 * 5, : g.shape[1] // 5 * 5].reshape(g.shape[0] // 5, 5, g.shape[1] // 5, 5).mean((1, 3)))
        q = (f >> 5).astype(np.int32)
        hist = np.bincount((q[..., 0] * 64 + q[..., 1] * 8 + q[..., 2]).ravel(), minlength=512).astype(np.float32)
        hist /= hist.sum()
        luma = f[..., 0] * 0.299 + f[..., 1] * 0.587 + f[..., 2] * 0.114
        if prev_h is None:
            hist_d.append(0.0)
            pix_d.append(0.0)
        else:
            hist_d.append(float(0.5 * np.abs(hist - prev_h).sum()))
            pix_d.append(float(np.abs(luma - prev_l).mean() / 255.0))
        prev_h, prev_l = hist, luma
        if i % max(1, int(round(fps / 2))) == 0:  # 2 samples per second for the palette
            samples.append(f[::3, ::3].reshape(-1, 3))
    hd, pd = np.array(hist_d), np.array(pix_d)
    nfr = len(hd)

    # hard cuts: a jump far above the local level (histogram OR pixel change)
    cuts = []
    for i in range(1, nfr):
        lo = max(1, i - 15)
        base_h = np.median(hd[lo:i]) if i > lo else 0.0
        base_p = np.median(pd[lo:i]) if i > lo else 0.0
        is_cut = (hd[i] > cut_thr and hd[i] > 3 * base_h + 0.05) or \
                 (pd[i] > 0.16 and pd[i] > 4 * base_p + 0.04 and hd[i] > cut_thr * 0.5)
        if is_cut:
            if cuts and i - cuts[-1] < 4:  # two "cuts" closer than 4 frames = one cut (keep the bigger)
                if hd[i] > hd[cuts[-1]]:
                    cuts[-1] = i
                continue
            cuts.append(i)

    bounds = [0] + cuts + [nfr]
    shots = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        if b > a:
            shots.append({"start_f": a, "end_f": b, "start_s": round(a / fps, 2),
                          "len_f": b - a, "len_s": round((b - a) / fps, 2)})

    # motion per second (mean luma change between frames, cuts excluded)
    pm = pd.copy()
    for c in cuts:
        pm[c] = np.nan
    per_sec = []
    step = int(round(fps))
    for s in range(0, nfr, step):
        seg = pm[s:s + step]
        seg = seg[~np.isnan(seg)]
        if len(seg):
            per_sec.append(float(seg.mean()))
    per_sec = np.array(per_sec) if per_sec else np.zeros(1)
    motion = {
        "static_seconds_pct": round(100 * float((per_sec < 0.004).mean()), 1),
        "moving_seconds_pct": round(100 * float((per_sec >= 0.004).mean()), 1),
        "high_motion_seconds_pct": round(100 * float((per_sec >= 0.03).mean()), 1),
        "median_motion": round(float(np.median(per_sec)), 4),
        "note": "static < 0.004 mean luma change per frame (≈ 1/255); high ≥ 0.03",
    }
    # visual changes: hard cuts + big changes inside a shot (new card / scene on the same background, wipes,
    # dissolves). Measured on a tiny grey image compared with the frame 1/3 s earlier; peaks only.
    lag = max(1, int(round(fps / 3)))
    T = np.array(tiny)
    dl = np.zeros(nfr)
    if nfr > lag:
        dl[lag:] = np.abs(T[lag:] - T[:-lag]).mean((1, 2)) / 255.0
    changes = list(cuts)
    win = int(round(fps * 2))
    for i in range(lag, nfr):
        a, b = max(0, i - lag), min(nfr, i + lag + 1)
        if dl[i] < 0.045 or dl[i] < dl[a:b].max():
            continue
        if dl[i] < 1.6 * np.median(dl[max(0, i - win):min(nfr, i + win)]):
            continue  # part of a steady camera move, not a new beat
        changes.append(i - lag // 2)
    changes.sort()
    beats = []
    for c in changes:
        if not beats or c - beats[-1] >= int(round(fps * 0.5)):
            beats.append(c)
    motion["visual_changes"] = len(beats)
    motion["visual_changes_per_min"] = round(len(beats) / (nfr / fps / 60.0), 1) if nfr else 0
    gaps = np.diff([0] + beats + [nfr]) / fps
    motion["median_gap_between_changes_s"] = round(float(np.median(gaps)), 2)
    motion["longest_gap_without_change_s"] = round(float(gaps.max()), 2)
    motion["visual_change_times_s"] = [round(b / fps, 2) for b in beats]
    motion["note"] += ("; visual changes = hard cuts + big on-screen changes within a shot (approximate; "
                       "check them on the timeline sheets)")
    pix = np.concatenate(samples) if samples else np.zeros((1, 3), np.uint8)
    return nfr, shots, motion, pix


def shot_stats(shots, fps, dur):
    L = np.array([s["len_s"] for s in shots]) if shots else np.zeros(1)
    n_cuts = max(0, len(shots) - 1)
    return {
        "shots": len(shots),
        "cuts": n_cuts,
        "cuts_per_min": round(n_cuts / (dur / 60.0), 1) if dur else 0,
        "median_shot_s": round(float(np.median(L)), 2),
        "mean_shot_s": round(float(L.mean()), 2),
        "p10_shot_s": round(float(np.percentile(L, 10)), 2),
        "p90_shot_s": round(float(np.percentile(L, 90)), 2),
        "shortest_s": round(float(L.min()), 2),
        "longest_s": round(float(L.max()), 2),
        "micro_cuts_under_0_5s": int((L < 0.5).sum()),
        "shots_over_4s": int((L > 4).sum()),
        "first_cut_s": shots[1]["start_s"] if len(shots) > 1 else None,
    }


# ----------------------------------------------------------------------------- colour
def palette(pix, k=8, seed=7):
    rng = np.random.default_rng(seed)
    X = pix.astype(np.float32)
    if len(X) > 60000:
        X = X[rng.choice(len(X), 60000, replace=False)]
    # k-means++ start
    C = [X[rng.integers(len(X))]]
    for _ in range(1, k):
        d = np.min(((X[:, None, :] - np.array(C)[None]) ** 2).sum(-1), axis=1)
        C.append(X[rng.choice(len(X), p=d / d.sum())] if d.sum() > 0 else X[rng.integers(len(X))])
    C = np.array(C)
    for _ in range(15):
        lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
        for j in range(k):
            m = X[lab == j]
            if len(m):
                C[j] = m.mean(0)
    lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
    share = np.bincount(lab, minlength=k) / len(lab)
    order = np.argsort(-share)
    cols = []
    for j in order:
        r, g, b = [int(round(v)) for v in C[j]]
        mx, mn = max(r, g, b), min(r, g, b)
        cols.append({"hex": f"#{r:02X}{g:02X}{b:02X}", "share_pct": round(100 * float(share[j]), 1),
                     "lightness": round((mx + mn) / 510, 2),
                     "saturation": round(0 if mx == 0 else (mx - mn) / mx, 2)})
    lum = (X[:, 0] * 0.299 + X[:, 1] * 0.587 + X[:, 2] * 0.114) / 255
    mx, mn = X.max(1), X.min(1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    accents = [c for c in cols if c["saturation"] > 0.45 and 0.25 < c["lightness"] < 0.85]
    return {
        "dominant": cols,
        "accent_candidates": [c["hex"] for c in accents],
        "mean_luminance": round(float(lum.mean()), 3),
        "theme": "dark" if lum.mean() < 0.35 else ("light" if lum.mean() > 0.6 else "mid"),
        "mean_saturation": round(float(sat.mean()), 3),
        "note": "k-means on 2 frames per second; exact text/UI colours are best read from the contact sheets",
    }


# ----------------------------------------------------------------------------- audio
def audio_stats(path):
    code, out, err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af",
                          "silencedetect=n=-35dB:d=0.3,loudnorm=print_format=json", "-f", "null", "-"])
    res = {}
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    if m:
        j = json.loads(m.group(0))
        res = {"integrated_lufs": float(j["input_i"]), "true_peak_dbtp": float(j["input_tp"]),
               "loudness_range_lu": float(j["input_lra"])}
    sil = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", err)]
    res["silences_over_0_3s"] = len(sil)
    res["silence_total_s"] = round(sum(sil), 2)
    return res


# ----------------------------------------------------------------------------- speech
_WHISPER = None


def get_whisper(model_size):
    global _WHISPER
    if _WHISPER is not None:
        return _WHISPER
    # Windows: make pip-installed NVIDIA DLLs (cuBLAS / cuDNN) visible before importing faster-whisper
    for d in glob.glob(os.path.join(sys.prefix, "Lib", "site-packages", "nvidia", "*", "bin")):
        try:
            os.add_dll_directory(d)
        except Exception:
            pass
        os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
    from faster_whisper import WhisperModel  # noqa
    try:
        m = WhisperModel(model_size, device="cuda", compute_type="float16")
        list(m.transcribe(np.zeros(16000, np.float32))[0])
        dev = "cuda"
    except Exception:
        m = WhisperModel(model_size, device="cpu", compute_type="int8")
        dev = "cpu"
    _WHISPER = (m, dev)
    return _WHISPER


def speech_stats(path, model_size, language, outdir):
    code, raw, err = run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], binary=True)
    if not raw:
        return {"error": "no audio"}
    audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    model, dev = get_whisper(model_size)
    segs, info = model.transcribe(audio, vad_filter=True, word_timestamps=True, language=language or None)
    words = []
    lines = []
    for s in segs:
        lines.append(f"[{fmt_t(s.start)} - {fmt_t(s.end)}] {s.text.strip()}")
        for w in (s.words or []):
            if w.word.strip():
                words.append((w.start, w.end, w.word.strip()))
    with open(os.path.join(outdir, "transcript.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    dur = len(audio) / 16000.0
    if not words:
        return {"device": dev, "language": info.language, "words": 0}
    # active speech = word spans merged when the gap is < 0.35 s
    spans = []
    for a, b, _ in words:
        if spans and a - spans[-1][1] < 0.35:
            spans[-1][1] = max(spans[-1][1], b)
        else:
            spans.append([a, b])
    active = sum(b - a for a, b in spans)
    first10 = [w for w in words if w[0] < 10.0]
    gaps = [words[i + 1][0] - words[i][1] for i in range(len(words) - 1)]
    return {
        "device": dev,
        "language": info.language,
        "words": len(words),
        "wpm_overall": round(len(words) / (dur / 60), 1) if dur else 0,
        "wpm_active": round(len(words) / (active / 60), 1) if active else 0,
        "wpm_first_10s": round(len(first10) / (10 / 60), 1),
        "first_word_s": round(words[0][0], 2),
        "speech_share_pct": round(100 * active / dur, 1) if dur else 0,
        "pauses_over_0_5s": int(sum(g > 0.5 for g in gaps)),
        "hook_text_first_10s": " ".join(w[2] for w in first10),
        "last_10s_text": " ".join(w[2] for w in words if w[0] > dur - 10),
    }


# ----------------------------------------------------------------------------- contact sheets
def _label(img, text):
    try:
        import cv2  # noqa
        cv2.rectangle(img, (0, 0), (10 + 11 * len(text), 24), (0, 0, 0), -1)
        cv2.putText(img, text, (5, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        return img
    except Exception:
        pass
    try:
        from PIL import Image, ImageDraw  # noqa
        im = Image.fromarray(img)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 10 + 7 * len(text), 18], fill=(0, 0, 0))
        d.text((4, 3), text, fill=(255, 255, 255))
        return np.array(im)
    except Exception:
        return img


def write_jpg(img, path):
    h, w = img.shape[:2]
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                        "-i", "-", "-q:v", "3", path], input=np.ascontiguousarray(img).tobytes(), capture_output=True)
    return p.returncode == 0


def sheet(tiles, labels, cols, path):
    th, tw = tiles[0].shape[:2]
    rows = (len(tiles) + cols - 1) // cols
    canvas = np.full((rows * (th + 4) + 4, cols * (tw + 4) + 4, 3), 24, np.uint8)
    for k, (t, lab) in enumerate(zip(tiles, labels)):
        r, c = divmod(k, cols)
        t = _label(np.array(t, copy=True), lab)
        canvas[4 + r * (th + 4):4 + r * (th + 4) + th, 4 + c * (tw + 4):4 + c * (tw + 4) + tw] = t
    write_jpg(canvas, path)


def make_sheets(path, fps, shots, W, H, outdir, nfr, every=2.0):
    tw = 270 if W <= H else 384
    th = int(round(tw * H / W / 2)) * 2
    mids = [(s["start_f"] + s["end_f"]) // 2 for s in shots]
    hook_idx = list(range(0, int(3 * fps), max(1, int(round(fps / 5)))))
    tl_idx = list(range(0, nfr, max(1, int(round(fps * every)))))
    frames = grab_frames(path, fps, mids + hook_idx + tl_idx, tw, th)
    files = []
    per = 36 if W <= H else 24
    cols = 6 if W <= H else 4
    for p0 in range(0, len(shots), per):
        tiles, labels = [], []
        for k in range(p0, min(len(shots), p0 + per)):
            if mids[k] in frames:
                tiles.append(frames[mids[k]])
                labels.append(f"#{k + 1} {fmt_t(shots[k]['start_s'])} {shots[k]['len_s']}s")
        if tiles:
            fn = os.path.join(outdir, f"shots_{p0 // per + 1:02d}.jpg")
            sheet(tiles, labels, cols, fn)
            files.append(os.path.basename(fn))
    tl = [i for i in tl_idx if i in frames]
    tper = 48 if W <= H else 30
    tcols = 8 if W <= H else 5
    for p0 in range(0, len(tl), tper):
        part = tl[p0:p0 + tper]
        fn = os.path.join(outdir, f"timeline_{p0 // tper + 1:02d}.jpg")
        sheet([frames[i][::2, ::2] for i in part], [fmt_t(i / fps) for i in part], tcols, fn)
        files.append(os.path.basename(fn))
    ht = [frames[i] for i in hook_idx if i in frames]
    if ht:
        sheet(ht, [f"{i / fps:.1f}s" for i in hook_idx if i in frames], 5, os.path.join(outdir, "hook.jpg"))
        files.append("hook.jpg")
    return files


# ----------------------------------------------------------------------------- main
def analyse(path, args):
    name = os.path.splitext(os.path.basename(path))[0]
    outdir = os.path.join(args.out, name)
    os.makedirs(outdir, exist_ok=True)
    info = probe(path)
    W, H = info["width"], info["height"]
    sw = 160
    sh = int(round(sw * H / W / 2)) * 2
    print(f"  probing done: {W}x{H} {info['fps']} fps {info['duration_s']} s", flush=True)
    nfr, shots, motion, pix = analyse_frames(path, args.fps, sw, sh, args.cut_threshold)
    dur = nfr / args.fps
    print(f"  frames: {nfr} at {args.fps} fps, shots: {len(shots)}", flush=True)
    m = {
        "file": os.path.basename(path),
        "canvas": {**info, "aspect": aspect_label(W, H)},
        "analysis_fps": args.fps,
        "frames_analysed": nfr,
        "pacing": shot_stats(shots, args.fps, dur),
        "motion": motion,
        "palette": palette(pix),
        "audio": audio_stats(path) if info["audio"] else None,
        "speech": None,
        "shots": shots,
    }
    if args.transcribe != "off" and info["audio"]:
        try:
            m["speech"] = speech_stats(path, args.model, args.language, outdir)
            print(f"  speech: {m['speech'].get('words', 0)} words", flush=True)
        except ImportError:
            m["speech"] = {"skipped": "faster-whisper is not installed (pip install faster-whisper)"}
            if args.transcribe == "on":
                raise
        except Exception as e:
            m["speech"] = {"error": str(e)[:300]}
    m["sheets"] = make_sheets(path, args.fps, shots, W, H, outdir, nfr, args.timeline_every)
    with open(os.path.join(outdir, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
    return m


def summary(results, out):
    rows = []
    hdr = ("| Reel | Canvas | Length | Shots | Cuts/min | Visual changes/min | Median shot | p10–p90 | <0.5 s cuts | Static s % "
           "| LUFS | WPM active | WPM first 10 s | Theme | Top colours |")
    rows.append(hdr)
    rows.append("|" + "---|" * (hdr.count("|") - 1))
    for m in results:
        c, p, mo, pa = m["canvas"], m["pacing"], m["motion"], m["palette"]
        sp = m.get("speech") or {}
        au = m.get("audio") or {}
        rows.append(
            f"| {m['file']} | {c['width']}x{c['height']} {c['aspect']} {c['fps']:g} fps | {c['duration_s']} s "
            f"| {p['shots']} | {p['cuts_per_min']} | {mo['visual_changes_per_min']} | {p['median_shot_s']} s | {p['p10_shot_s']}–{p['p90_shot_s']} s "
            f"| {p['micro_cuts_under_0_5s']} | {mo['static_seconds_pct']} | {au.get('integrated_lufs', '–')} "
            f"| {sp.get('wpm_active', '–')} | {sp.get('wpm_first_10s', '–')} | {pa['theme']} "
            f"| {' '.join(d['hex'] for d in pa['dominant'][:5])} |")
    lines = ["# Reference reel measurements", "",
             "Measured by `analyze_reels.py` (every frame at the analysis fps for cuts and motion; 2 frames/s for colour; "
             "FFmpeg loudnorm for loudness; faster-whisper word timestamps for speech). Fonts, text placement, "
             "transitions and layouts are NOT measured — read them from the contact sheets.", "", *rows, ""]
    hooks = [m for m in results if (m.get("speech") or {}).get("hook_text_first_10s")]
    if hooks:
        lines += ["## Hooks (first 10 seconds, as transcribed)", ""]
        for m in hooks:
            lines.append(f"- **{m['file']}** — first word at {m['speech']['first_word_s']} s: "
                         f"\"{m['speech']['hook_text_first_10s']}\"")
        lines.append("")
    lines += ["## Files", ""]
    for m in results:
        base = os.path.splitext(m["file"])[0]
        lines.append(f"- {m['file']}: `{base}/metrics.json`, sheets: " + ", ".join(f"`{base}/{s}`" for s in m["sheets"]))
    with open(os.path.join(out, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump([{k: v for k, v in m.items() if k != "shots"} for m in results], f, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser(description="Measure reference reels for a style guide.")
    ap.add_argument("inputs", nargs="+", help="video files and/or folders with videos")
    ap.add_argument("--out", default="style_analysis", help="output folder (default: style_analysis)")
    ap.add_argument("--fps", type=float, default=30.0, help="analysis frame rate (default 30)")
    ap.add_argument("--cut-threshold", type=float, default=0.35, help="colour-histogram jump that counts as a cut (0-1)")
    ap.add_argument("--timeline-every", type=float, default=2.0, help="seconds between timeline-sheet frames (default 2)")
    ap.add_argument("--transcribe", choices=["auto", "on", "off"], default="auto",
                    help="speech speed + hook text with faster-whisper (auto = if installed)")
    ap.add_argument("--model", default="small", help="faster-whisper model (tiny/base/small/medium/large-v3)")
    ap.add_argument("--language", default=None, help="speech language code, e.g. en, hi (default: auto-detect)")
    args = ap.parse_args()
    need("ffmpeg")
    need("ffprobe")
    files = []
    for x in args.inputs:
        if os.path.isdir(x):
            files += sorted(os.path.join(x, f) for f in os.listdir(x) if f.lower().endswith(VIDEO_EXT))
        elif os.path.isfile(x):
            files.append(x)
    if not files:
        sys.exit("ERROR: no video files found in the inputs.")
    os.makedirs(args.out, exist_ok=True)
    results = []
    for i, f in enumerate(files, 1):
        print(f"[{i}/{len(files)}] {os.path.basename(f)}", flush=True)
        try:
            results.append(analyse(f, args))
        except Exception as e:
            print(f"  FAILED: {e}", flush=True)
    if not results:
        sys.exit("ERROR: every file failed.")
    summary(results, args.out)
    print(f"done: {len(results)}/{len(files)} reels -> {os.path.join(args.out, 'summary.md')}")


if __name__ == "__main__":
    main()
