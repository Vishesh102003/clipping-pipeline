"""Script/prompt/video quality layer v3 (2026-12-23).

Why quality was low: prompts said "photorealistic" once, then gave the
generator no camera, lens, light, skin, motion, continuity or audio
direction; scripts repeated the same loop line and generic beats.
This adds director-grade, checkable direction. Muse avatar + fictional
human faces only; never owner face; no Kokoro.
"""
import re

CAMERA_GRAMMAR = [
    "ECU/extreme close-up, 35mm, eye-level, subject fills 70% frame, "
    "mid-action, shallow depth of field f/2.8",
    "medium close-up, 35mm, slight push-in, fictional lead face + Muse "
    "avatar both readable, progress counter in frame",
    "insert close-up of hands/counter/object, then reaction close-up, "
    "rack focus counter->face",
    "medium shot, handheld micro-movement (not shaky), 24mm, environment "
    "visible, action crosses frame",
    "over-shoulder toward obstacle, then whip-pan to lead reaction, "
    "Muse avatar pointing at problem",
    "two-shot, lead + fictional supporting face, twist object centre, "
    "slow dolly-in",
    "match first-frame composition exactly, reaction close-up, hold "
    "0.5s on payoff emotion for loop",
]
LIGHTING = ("motivated natural light only (window/practical/street), soft "
            "key on faces, gentle fill, no flat frontal flash, warm "
            "skin tones, teal-leaning shadows, cinematic contrast, "
            "no blown highlights")
SKIN_REALISM = ("photorealistic fictional humans: visible skin texture "
                "and pores, natural imperfections, individual hair "
                "strands, realistic eyes with catchlights, natural lip "
                "movement, correct hands with five fingers, fabric "
                "weave and wrinkles, no plastic/CGI/cartoon skin")
MOTION = ("real physics and weight, natural gait and gestures, lip-sync "
          "to voiceover beats, no morphing, no face drift, no floating "
          "objects, cuts on action every 2-3s, no dead air")
CONTINUITY = ("continuity lock: same fictional lead face, hairstyle, "
              "wardrobe, location dressing and Muse avatar size/cape/cap "
              "in every shot; Muse avatar is a soft 3D plush in the "
              "same light and shadows as the humans, never a sticker")
AUDIO_DESIGN = ("audio: clear Hinglish voiceover front and centre, room "
                "tone under dialogue, one diegetic SFX per beat (door, "
                "notification, footsteps), original music ducked -8dB "
                "under voice, loudness -14 LUFS, no silence >0.4s")
NEGATIVE_V3 = ("no owner face, no real-person likeness, no celebrity, "
               "no plastic skin, no CGI/cartoon/anime humans, no morphing "
               "faces, no extra fingers, no distorted hands, no gibberish "
               "text, no logos, no watermark, no faceless lead, no "
               "sticker-like avatar, no flat lighting")
QUALITY_BLOCK = (f"QUALITY: {SKIN_REALISM}. {LIGHTING}. {MOTION}. "
                 f"{CONTINUITY}. {AUDIO_DESIGN}.")
QUALITY_SHORT = ("QUALITY: photoreal skin/pores/hair, 35mm shallow DOF, "
                 "motivated natural light, real physics, same fictional "
                 "faces/wardrobe every shot, Muse plush in same light/"
                 "shadow, lip-sync, SFX per beat, music ducked, -14 LUFS")

FILLER = re.compile(r"\b(um+|uh+|basically|actually|literally|you know|"
                    r"in this video|welcome back|hello guys)\b", re.I)
CONCRETE = re.compile(r"(\d+|percent|rupees|seconds|minutes|AM|PM|"
                      r"counter|bar|clock|phone|door|train|salary)", re.I)

def script_qc(lines, duration=35):
    """Checkable script quality: timing, concreteness, turns, filler."""
    lines = [str(x).strip() for x in (lines or []) if str(x).strip()]
    words = [len(re.findall(r"[\w']+", x)) for x in lines]
    total = sum(words)
    # Speech fills ~65% of runtime; rest is SFX/reaction/payoff holds.
    wps = total / max(duration * 0.65, 1)
    issues = []
    if not (2.0 <= wps <= 3.2):
        issues.append(f"pace {wps:.1f} words/s outside 2.0-3.2")
    if lines and words[0] > 14:
        issues.append("hook line >14 words; first 3s must land")
    if sum(1 for x in lines if CONCRETE.search(x)) < 3:
        issues.append("under 3 concrete number/object lines; vague script")
    if not any(re.search(r"\b(but|then|until|except|so)\b", x, re.I)
               for x in lines[1:]):
        issues.append("no but/therefore turn after hook")
    if any(FILLER.search(x) for x in lines):
        issues.append("filler/intro language present")
    if len(lines) < 5:
        issues.append("under 5 beats; story will feel thin")
    score = max(0, 100 - 18 * len(issues))
    return {"score": score, "ok": score >= 70, "words": total,
            "words_per_sec": round(wps, 2), "line_words": words,
            "issues": issues,
            "rule": "concrete numbers/objects, but/therefore turns, "
                    "hook <=14 words, 2.0-3.2 w/s, no filler"}

def shot_direction(index, visual):
    cam = CAMERA_GRAMMAR[min(index, len(CAMERA_GRAMMAR) - 1)]
    return {"camera": cam, "lighting": LIGHTING,
            "prompt": f"{visual}. Camera: {cam}. {QUALITY_BLOCK} "
                      f"Avoid: {NEGATIVE_V3}."}

def generation_plan(duration=35):
    return {"clips": "generate in 3 stitched clips (hook 0-12s, obstacle "
                     "12-24s, payoff 24-35s), same reference faces/"
                     "wardrobe/avatar in each; never one vague take",
            "reference_first": "lock fictional lead + Muse avatar "
                               "reference frame before clip 1",
            "reject_if": ["face morphs or changes identity",
                          "Muse avatar missing/sticker-like",
                          "hands/fingers distorted",
                          "gibberish readable text or logos",
                          "plastic/CGI skin or cartoon humans",
                          "lip-sync off or silence >0.4s",
                          "first frame not mute-readable"],
            "accept_only": "photorealistic humans + plush Muse in same "
                           "light, payoff shown, last frame loops to first"}

if __name__ == "__main__":
    import json
    print(json.dumps(script_qc([
        "10 seconds of wifi. One presentation. 99 percent uploaded.",
        "Then the router died. And mom chose this moment to video call.",
        "He ran to the balcony, one bar of signal.",
        "89, 97, 99, the neighbour wifi saved him.",
        "100 percent. Meeting joined. Which is exactly why"]), indent=1))
