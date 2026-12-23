"""Smart signals layer (2026-12-23, REA clean-room).

Paid clippers (Opus/Vizard/Klap/Submagic class) do not win on captions
alone: they rank moments with audio/visual/reaction signals, keep one
niche/series identity, vary hooks, and close the loop with retention
analytics. Our pipeline scored text only, repeated "Wait for the end:"
hooks, and mixed random niches (kids rhymes + football + roast), so the
channel taught YouTube no audience. This module adds, free/CPU-only:

- media signals via ffmpeg: silence ratio, loudness/dynamic range,
  scene-cut rate, first-frame brightness/contrast (mute-scroll QC)
- retention proxy from speech pace + silence + dynamics + cuts
- niche classification + channel-fit gate (pillar consistency)
- hook-template risk vs recent hooks (anti mass-template)
- experiment plan: checkpoints + scale/kill rules (never duplicate-post)
- posting-mix guard: niche caps per day, pillar share

No owner face, no Kokoro, no copied code/branding from any platform.
"""
import json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent

PILLARS = {
    "buffering_life": ["wifi", "buffering", "phone", "salary", "hostel",
                       "mom", "gym", "office", "presentation", "bored"],
    "kindness_twist": ["kind", "help", "stranger", "karma", "gave", "poor"],
    "mystery_minute": ["secret", "mystery", "hidden", "nobody", "truth"],
    "money_work": ["money", "job", "remote", "rupees", "income", "work"],
    "comedy_reaction": ["funny", "laugh", "roast", "meme", "joke"],
    "football_drama": ["football", "derby", "locker", "captain",
                       "rival", "transfer", "matchday"],
}
OFF_PILLAR = {
    "kids_rhymes": ["baby shark", "nursery", "rhyme", "wheels on the bus",
                    "cocomelon", "mommy shark"],
    "celebrity_sport": ["ronaldo", "cr7", "messi", "footballer"],
    "luxury_challenge": ["lamborghini", "lambo", "millionaire challenge"],
}

def _words(t): return re.findall(r"[a-z\u0900-\u097f']+", (t or "").lower())

def niche_classify(text, hook=""):
    blob = ((text or "") + " " + (hook or "")).lower()
    scores = {}
    for name, kws in {**PILLARS, **OFF_PILLAR}.items():
        scores[name] = sum(2 if " " in k and k in blob else
                           1 if k in _words(blob) else 0 for k in kws)
    best = max(scores, key=scores.get) if scores else "unknown"
    if scores.get(best, 0) == 0:
        return {"niche": "unknown", "pillar": False, "scores": scores,
                "fit": 50, "note": "no pillar keywords; classify manually"}
    pillar = best in PILLARS
    return {"niche": best, "pillar": pillar, "scores": scores,
            "fit": 90 if pillar else 25,
            "note": ("on-pillar" if pillar else
                     "off-pillar: random niche resets audience learning; "
                     "post only as campaign/permission with own commentary")}

def hook_template_risk(hook, recent_hooks=None):
    """Repeated prefixes ('Wait for the end:') = mass-template signal."""
    h = (hook or "").strip().lower()
    prefix = " ".join(h.split(":")[0].split()[:4])
    recent = [str(x).strip().lower() for x in (recent_hooks or [])]
    same = sum(1 for r in recent
               if " ".join(r.split(":")[0].split()[:4]) == prefix and prefix)
    generic = bool(re.match(r"(wait for the end|watch till|you won'?t "
                            r"believe|pov[: ])", h))
    risk = min(100, same * 30 + (35 if generic else 0))
    return {"prefix": prefix, "same_prefix_recent": same,
            "generic_opener": generic, "risk": risk,
            "ok": risk < 60,
            "fix": ("rewrite hook from the clip's own stakes/number/"
                    "question; rotate angle" if risk >= 60 else "")}

def _ffmpeg(args, timeout=120):
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", *args],
                           capture_output=True, text=True, timeout=timeout)
        return r.stderr + r.stdout
    except Exception as e:  # never block export on QC
        return f"ERROR {e}"

def analyze_media(path, start=0.0, end=None):
    """Audio/visual signals for a segment. All optional, fail-soft."""
    if not path or not Path(path).exists():
        return {"available": False, "reason": "no media file"}
    dur = (float(end) - float(start)) if end else None
    seg = ["-ss", str(start)] + (["-t", str(dur)] if dur else []) + ["-i", str(path)]
    out = _ffmpeg([*seg, "-af", "silencedetect=noise=-35dB:d=0.4,"
                   "volumedetect", "-f", "null", "-"])
    silences = [float(x) for x in
                re.findall(r"silence_duration: ([\d.]+)", out)]
    mean_db = re.search(r"mean_volume: (-?[\d.]+) dB", out)
    max_db = re.search(r"max_volume: (-?[\d.]+) dB", out)
    scene = _ffmpeg([*seg, "-vf", "select='gt(scene,0.4)',metadata=print",
                     "-an", "-f", "null", "-"])
    cuts = len(re.findall(r"lavfi\.scene_score", scene))
    first = _ffmpeg(["-ss", str(float(start) + 0.5), "-i", str(path),
                     "-frames:v", "1", "-vf", "signalstats,metadata=print",
                     "-f", "null", "-"])
    yavg = re.search(r"lavfi\.signalstats\.YAVG=([\d.]+)", first)
    ydif = re.search(r"lavfi\.signalstats\.YDIF=([\d.]+)", first)
    total_silence = round(sum(silences), 2)
    return {"available": True,
            "silence_sec": total_silence,
            "silence_ratio": round(total_silence / dur, 3) if dur else None,
            "mean_volume_db": float(mean_db.group(1)) if mean_db else None,
            "max_volume_db": float(max_db.group(1)) if max_db else None,
            "dynamic_range_db": (round(float(max_db.group(1)) -
                                       float(mean_db.group(1)), 1)
                                 if mean_db and max_db else None),
            "scene_cuts": cuts,
            "cuts_per_min": round(cuts / (dur / 60), 1) if dur else None,
            "first_frame_yavg": float(yavg.group(1)) if yavg else None,
            "first_frame_ydif": float(ydif.group(1)) if ydif else None}

def retention_proxy(text, duration, media=None, hook=""):
    """0-100 proxy until real Viewed%/APV exists. Heuristic, labelled."""
    dur = max(float(duration or 0), 1.0)
    wpm = len(_words(text)) / dur * 60
    score, reasons = 50.0, []
    if 130 <= wpm <= 190: score += 15; reasons.append(f"speech {wpm:.0f}wpm in range")
    elif wpm < 90: score -= 15; reasons.append(f"slow speech {wpm:.0f}wpm")
    elif wpm > 230: score -= 8; reasons.append(f"rushed {wpm:.0f}wpm")
    if 25 <= dur <= 50: score += 10; reasons.append("25-50s sweet spot")
    elif dur > 60: score -= 12; reasons.append("over 60s")
    first = " ".join(_words(text)[:8])
    if re.search(r"\b(why|how|wait|stop|never|secret|\d+)\b", first):
        score += 8; reasons.append("hook words in first line")
    m = media or {}
    if m.get("available"):
        sr = m.get("silence_ratio")
        if sr is not None:
            if sr > 0.25: score -= 18; reasons.append(f"dead air {sr:.0%}")
            elif sr > 0.12: score -= 8; reasons.append(f"silence {sr:.0%}")
            else: score += 6; reasons.append("tight audio")
        dr = m.get("dynamic_range_db")
        if dr is not None:
            if dr >= 12: score += 8; reasons.append("audio peaks = reaction moments")
            elif dr < 5: score -= 6; reasons.append("flat audio")
        cpm = m.get("cuts_per_min")
        if cpm is not None:
            if 4 <= cpm <= 20: score += 6; reasons.append("visual change pace ok")
            elif cpm < 2: score -= 8; reasons.append("static visuals")
        y = m.get("first_frame_yavg")
        if y is not None and (y < 35 or y > 225):
            score -= 10; reasons.append("first frame too dark/bright for mute scroll")
    return {"score": round(max(0, min(100, score))),
            "wpm": round(wpm), "reasons": reasons,
            "note": "proxy only; replace with Viewed%/APV from Studio"}

def experiment_plan(hook="", niche="unknown"):
    return {"checkpoints_h": [2, 24, 72],
            "record": ["views", "viewed_pct", "apv_pct", "shares",
                       "comments", "subs_gained"],
            "scale_if": "viewed>=70% and APV>=80% at 24h -> make Part 2 / "
                        "same series next slot, pin either/or comment",
            "fix_if": "viewed<50% -> hook/first-frame problem, new angle "
                      "next video (never duplicate-post same clip)",
            "kill_if": "APV<50% -> pacing/story problem, shorten + "
                       "re-hook earlier in next edit",
            "ab_axes_next_part": ["hook angle", "title", "cover text",
                                  "posting slot"],
            "niche": niche}

def posting_mix_guard(recent_niches=None, new_niche="unknown"):
    recent = list(recent_niches or [])
    same = recent.count(new_niche)
    pillar_share = (sum(1 for n in recent if n in PILLARS) /
                    len(recent)) if recent else 1.0
    warnings = []
    if same >= 2: warnings.append(f"already {same} {new_niche} recently; rotate")
    if recent and pillar_share < 0.6:
        warnings.append("pillar share <60%: channel identity diluting")
    if new_niche in OFF_PILLAR:
        warnings.append("off-pillar niche; campaign/permission + commentary only")
    return {"ok": not warnings, "warnings": warnings,
            "pillar_share_recent": round(pillar_share, 2)}

def smart_package(clip, recent_hooks=None, recent_niches=None,
                  analyze=False):
    text, hook = clip.get("text", ""), clip.get("hook", "")
    dur = float(clip.get("end", 0)) - float(clip.get("start", 0))
    media = (analyze_media(clip.get("source_path") or clip.get("source"),
                           clip.get("start", 0), clip.get("end"))
             if analyze else {"available": False, "reason": "text-only pass"})
    niche = niche_classify(text, hook)
    return {"niche": niche,
            "hook_template": hook_template_risk(hook, recent_hooks),
            "media_signals": media,
            "retention_proxy": retention_proxy(text, dur, media, hook),
            "experiment": experiment_plan(hook, niche["niche"]),
            "posting_mix": posting_mix_guard(recent_niches, niche["niche"])}

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == "analyze":
        print(json.dumps(analyze_media(sys.argv[2],
                         float(sys.argv[3]) if len(sys.argv) > 3 else 0,
                         float(sys.argv[4]) if len(sys.argv) > 4 else None),
                         indent=1))
    else:
        print(json.dumps(smart_package(
            {"text": "Wait why did my salary vanish in 3 days bro",
             "hook": "Wait for the end: salary gone", "start": 0, "end": 35},
            recent_hooks=["Wait for the end: x"] * 3), indent=1))
