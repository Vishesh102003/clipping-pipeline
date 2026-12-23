"""Signal fusion v2: moment ranking like paid clippers, free/CPU.

Paid/OSS winners fuse loudness peaks, scene cuts, speech pace and
emotion words on a 0.5s grid with robust (median/MAD) z-scores, then
rank sliding windows. Text-only scoring misses reaction moments.
Also: dialogue escalation QC (football-drama format: cold open ->
interrogation -> rival escalation -> final roast callback).
Clean-room, no copied code. Heuristics until Viewed%/APV data exists.
"""
import re, statistics

EMOTION = {"wait","never","secret","lost","won","goal","roast","angry",
           "shock","last","again","nobody","yourself","benched","derby"}

def robust_z(values):
    vals=[float(v) for v in values]
    if not vals: return []
    med=statistics.median(vals)
    mad=statistics.median([abs(v-med) for v in vals]) or 1.0
    return [round(0.6745*(v-med)/mad,3) for v in vals]

def fuse_grid(grid, weights=None):
    """grid: [{t,loudness,scene,words,emotion}] at 0.5s steps."""
    w=weights or {"loudness":0.35,"scene":0.25,"words":0.2,"emotion":0.2}
    if not grid: return []
    cols={k:robust_z([g.get(k,0) for g in grid]) for k in w}
    out=[]
    for i,g in enumerate(grid):
        score=sum(w[k]*max(cols[k][i],-2) for k in w)
        out.append({**g,"fusion":round(score,3),
                    "z":{k:cols[k][i] for k in w}})
    return out

def rank_moments(fused, duration, window=35, top=5):
    """Sliding-window rank; non-max suppression (no overlapping picks)."""
    if not fused: return []
    step=(fused[1]["t"]-fused[0]["t"]) if len(fused)>1 else 0.5
    win=max(1,int(window/step)); cands=[]
    for i in range(0,max(1,len(fused)-win+1)):
        seg=fused[i:i+win]
        # reward early peak (hook) + mean energy + peak
        early=max((s["fusion"] for s in seg[:6]),default=0)
        score=(sum(s["fusion"] for s in seg)/len(seg)
               +0.5*max(s["fusion"] for s in seg)+0.4*early)
        cands.append({"start":round(fused[i]["t"],1),
                      "end":round(min(duration,fused[i]["t"]+window),1),
                      "score":round(score,3),
                      "peak_t":max(seg,key=lambda s:s["fusion"])["t"]})
    cands.sort(key=lambda c:-c["score"]); picked=[]
    for c in cands:
        if all(c["end"]<=p["start"] or c["start"]>=p["end"] for p in picked):
            picked.append(c)
        if len(picked)>=top: break
    return picked

def grid_from_transcript(words, duration):
    """words: [{start,end,text}] -> 0.5s grid (loudness/scene optional)."""
    n=max(1,int(duration/0.5)); grid=[]
    for i in range(n):
        t=i*0.5; seg=[w for w in words if t<=w.get("start",0)<t+0.5]
        text=" ".join(w.get("text","") for w in seg).lower()
        grid.append({"t":t,"loudness":-25,"scene":0,"words":len(seg),
                     "emotion":sum(1 for w in re.findall(r"[a-z']+",text)
                                   if w in EMOTION)})
    return grid

def escalation_qc(lines):
    """Dialogue drama QC: stakes, but/therefore turns, roast callback."""
    text=" ".join(lines or []); low=text.lower(); score=0; notes=[]
    if re.search(r"\b(lost|derby|rival|again|last minute)\b",low):
        score+=25; notes.append("rivalry stakes")
    turns=len(re.findall(r"\b(but|therefore|wait|so)\b",low))
    score+=min(25,turns*8); notes.append(f"{turns} escalation turns")
    if lines and re.search(r"\byou\b.*\byourself\b|\byour fault\b",
                           lines[-1].lower()):
        score+=25; notes.append("final roast flips on lead")
    q=sum(1 for l in lines if "?" in l or "!" in l)
    score+=min(15,q*5)
    if len(lines)>=4 and all(len(l.split())<=14 for l in lines):
        score+=10; notes.append("punchy lines <=14w")
    return {"score":min(100,score),"ok":score>=60,"notes":notes}
