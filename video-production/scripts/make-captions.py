#!/usr/bin/env python3
"""Builds compositions/src/data/captions.json from the Whisper transcripts of the voice clips.

Whisper's word times run early at the start of a clip, so each clip's words are mapped linearly onto the
speech window that ffmpeg's silencedetect finds in the levelled audio (proxy/<clip>.wav or .mp4).
Words are grouped into caption pages of up to 6 words, breaking at punctuation and pauses.
Spelling fixes below only correct Whisper's spelling of what was said; they never change the words.
"""
import json, os, re, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
vp = os.path.dirname(here)
proxy = os.path.expanduser(os.environ.get("FORGE_VIDEO_MEDIA", "~/forge-video-media")) + "/proxy"
clips = ["intro", "outro"] + [f"vo-shot{i}" for i in range(1, 11)]
FIX = [(r"\bForge\b", "FORGE"), (r"\bopen cascade\b", "OpenCascade"), (r"\bOpen Cascade\b", "OpenCascade"),
       (r"(\d)mm\b", r"\1 mm"), (r"(\d)Hz\b", r"\1 Hz"), (r"^2\.?$", "too."), (r"\brecheck(s?)\b", r"re-check\1"),
       (r"^Assemblies$", "Assemblies"), (r"\breruns\b", "re-runs")]

PAGE_FIX = [(r"\bfix it and re-check\b", "“Fix it and re-check”"), (r"\bfine mesh$", "fine-mesh"),
            (r"\b3 to 1\b", "3-to-1")]


def speech_window(path):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0", "-af",
                          "silencedetect=n=-38dB:d=0.35", "-f", "null", "-"], capture_output=True, text=True).stderr
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                               capture_output=True, text=True).stdout)
    ev = re.findall(r"silence_(start|end): ([0-9.]+)", err)
    s0, s1 = 0.0, dur
    if ev and ev[0][0] == "start" and float(ev[0][1]) < 0.3 and len(ev) > 1:
        s0 = float(ev[1][1])
    # last silence that runs to the end
    starts = [float(v) for k, v in ev if k == "start"]
    if starts and (not ev[-1][0] == "end" or float(ev[-1][1]) > dur - 0.05):
        s1 = starts[-1]
    return s0, s1, dur

out = {}
for c in clips:
    d = json.load(open(f"{vp}/transcripts/{c}.json"))
    words = []
    for seg in d["transcription"]:
        t = seg["text"]
        if not t.strip():
            continue
        a, b = seg["offsets"]["from"] / 1000, seg["offsets"]["to"] / 1000
        if t.startswith(" ") or not words:
            words.append({"text": t.strip(), "from": a, "to": b})
        else:
            words[-1]["text"] += t.strip(); words[-1]["to"] = b
    words = [w for w in words if re.search(r"\w", w["text"])]
    src = f"{proxy}/{c}.wav" if os.path.exists(f"{proxy}/{c}.wav") else f"{proxy}/{c}.mp4"
    s0, s1, dur = speech_window(src)
    w0, w1 = words[0]["from"], words[-1]["to"]
    k = (s1 - s0) / (w1 - w0)
    for w in words:
        w["from"] = round(s0 + (w["from"] - w0) * k, 3); w["to"] = round(s0 + (w["to"] - w0) * k, 3)
        for pat, rep in FIX:
            w["text"] = re.sub(pat, rep, w["text"])
    pages, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        brk = nxt is None or len(cur) >= 6 or (re.search(r"[.,?!:;]$", w["text"]) and len(cur) >= 3) \
            or (nxt and nxt["from"] - w["to"] > 0.45)
        if brk:
            text = " ".join(x["text"] for x in cur)
            for pat, rep in PAGE_FIX:
                text = re.sub(pat, rep, text)
            pages.append({"text": text, "from": cur[0]["from"], "to": cur[-1]["to"]})
            cur = []
    out[c] = {"speechStart": round(s0, 3), "speechEnd": round(s1, 3), "duration": round(dur, 3), "pages": pages}
    print(c, round(s0, 2), round(s1, 2), len(pages))
json.dump(out, open(f"{vp}/compositions/src/data/captions.json", "w"), indent=1, ensure_ascii=False)
