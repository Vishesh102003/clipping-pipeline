#!/usr/bin/env python3
"""Gemini-plan layer for the smart algorithm (implemented 2026-12-23).

Six mechanisms, all deterministic + auditable (no fake LLM votes):
1. hook_rubric      - 100pt first-3-seconds rubric
2. niche_scoring    - demand/RPM/saturation/series/sendability per niche
3. quality_gate     - hard gates + threshold; weak concepts never queue
4. swarm_review     - 6 specialist critics, weighted consensus, vetoes,
                      disagreement penalty (roles score different evidence)
5. anti_repetition  - n-gram/Jaccard similarity vs queue+posted, cooldown
6. roadmap_diagnostics - phase (0-30/31-60/61-90) + bottleneck from metrics

Wired into prompt_engine.candidate_pool(): final_score is re-weighted by
hook/niche/swarm and penalised by repetition; gate/veto failures are
dropped before pick_diverse(). Scores are heuristics until real
stayed-to-watch/APV/sends data accumulates (see assess()).
Hard rules inherited: no Vishesh face, original only, AI disclosure,
no account farming, rights-verified sources only.
"""
import math, re
from collections import Counter

def _w(t): return re.findall(r"[a-z0-9']+", (t or "").lower())
def _clamp(x, lo=0, hi=100): return round(max(lo, min(hi, x)), 1)

CURIOSITY = {"why","how","what","wait","nobody","never","secret","exactly",
             "almost","before","after","until","but","except","only"}
STAKES = {"save","lose","lost","gone","last","seconds","minute","rupees",
          "salary","exam","deadline","fail","win","survive","missed"}
EMOTION = {"mom","friend","stranger","kindness","scary","love","shame",
           "proud","angry","funny","cry","helped","alone"}

def hook_rubric(hook="", first_frame="", spine=None):
    """100pt: clarity 20, curiosity gap 20, stakes 15, specificity 15,
    mute-readability 15, emotion/sendability 15."""
    spine = spine or {}
    words = _w(hook); n = len(words)
    clarity = 20 if 5 <= n <= 14 else 14 if 3 <= n <= 18 else 6
    if hook.strip().endswith("?") or words[:1] in (["why"],["how"],["what"],["can"]):
        clarity = min(20, clarity + 2)
    curiosity = min(20, 6 + 4 * len(set(words) & CURIOSITY)
                    + (6 if spine.get("twist") else 0)
                    + (4 if spine.get("obstacle") else 0))
    stakes = min(15, 4 + 4 * len(set(words) & STAKES)
                 + (5 if spine.get("constraint") else 0)
                 + (4 if re.search(r"\d", hook) else 0))
    specificity = min(15, 4 + (6 if re.search(r"\d|%|₹|rupees", hook) else 0)
                      + (5 if spine.get("progress") else 0))
    mute = 15 if first_frame and len(_w(first_frame)) >= 5 else \
           9 if first_frame else 3
    if spine.get("send_to"): mute = min(15, mute + 0)
    emotion = min(15, 5 + 4 * len(set(words) & EMOTION)
                  + (6 if spine.get("send_to") else 0)
                  + (4 if spine.get("emotion") else 0))
    parts = {"clarity": clarity, "curiosity_gap": curiosity, "stakes": stakes,
             "specificity": specificity, "mute_readability": mute,
             "emotion_sendability": emotion}
    total = _clamp(sum(parts.values()))
    weak = [k for k, v in parts.items() if v < 8]
    return {"score": total, "parts": parts, "weak": weak,
            "grade": "A" if total >= 80 else "B" if total >= 65 else
                     "C" if total >= 50 else "D",
            "fix": [f"strengthen {k.replace('_',' ')}" for k in weak]}

# niche: (demand, rpm, saturation[high=bad], series_potential, tier1_fit)
NICHES = {
 "buffering_life": (90, 45, 55, 95, 70), "kindness_twist": (85, 50, 60, 90, 85),
 "mystery_minute": (88, 55, 65, 92, 90), "history_secret": (75, 70, 45, 85, 85),
 "heist_plan": (80, 60, 50, 88, 90), "school_story": (86, 40, 70, 90, 65),
 "money": (92, 95, 80, 80, 85), "education": (78, 85, 60, 82, 80),
 "entertainment": (90, 40, 75, 75, 75), "business": (72, 95, 65, 78, 85),
 "gaming": (94, 45, 85, 80, 80), "podcast": (84, 75, 70, 85, 70),
}
TOPIC_NICHE = [("wifi","buffering_life"),("salary","money"),("battery","buffering_life"),
 ("traffic","buffering_life"),("mom","buffering_life"),("gym","buffering_life"),
 ("hostel","school_story"),("exam","school_story"),("study","education"),
 ("kindness","kindness_twist"),("scary","mystery_minute"),("history","history_secret"),
 ("heist","heist_plan"),("school","school_story"),("legend","history_secret"),
 ("money","money"),("ai tools","business"),("luxury","money"),
 ("mountain","entertainment"),("japan","entertainment"),("christmas","kindness_twist")]

def niche_scoring(topic="", fmt_niche="entertainment", series_name=""):
    t = (topic or "").lower()
    niche = next((n for k, n in TOPIC_NICHE if k in t), fmt_niche)
    if series_name:
        key = re.sub(r"[^a-z]+", "_", series_name.lower()).strip("_")
        if key in NICHES: niche = key
    demand, rpm, sat, series, tier1 = NICHES.get(niche, NICHES["entertainment"])
    score = _clamp(.30*demand + .20*rpm + .20*(100-sat) + .15*series + .15*tier1)
    return {"niche": niche, "score": score,
            "parts": {"demand": demand, "rpm": rpm, "saturation": sat,
                      "series_potential": series, "tier1_fit": tier1},
            "rule": "one niche per series; RPM raises revenue/view, never reach; "
                    "saturation penalised so crowded niches must win on story"}

def _ngrams(words, n=2):
    return set(zip(words, words[1:])) if len(words) > 1 else set()
def _sim(a, b):
    wa, wb = _w(a), _w(b)
    if not wa or not wb: return 0.0
    ja = len(set(wa) & set(wb)) / max(1, len(set(wa) | set(wb)))
    na, nb = _ngrams(wa), _ngrams(wb)
    ng = len(na & nb) / max(1, len(na | nb)) if na and nb else 0
    return round(.55*ja + .45*ng, 3)

def anti_repetition(pkg, existing):
    """Similarity vs active queue + posted. >0.62 = near-duplicate (block);
    penalty scales from 0.30. Same topic/format/series add cooldown load."""
    hook, topic = pkg.get("hook",""), pkg.get("topic","")
    worst, worst_id = 0.0, None
    topic_n = fmt_n = series_n = 0
    my_series = (pkg.get("series") or {}).get("name","")
    for e in existing or []:
        s = max(_sim(hook, e.get("hook","")), _sim(topic, e.get("topic","")))
        if s > worst: worst, worst_id = s, e.get("prompt_id")
        topic_n += e.get("topic") == topic
        fmt_n += e.get("format") == pkg.get("format")
        series_n += bool(my_series) and (e.get("series") or {}).get("name") == my_series
    penalty = _clamp(max(0, worst - .30) * 45 + max(0, topic_n-1)*4
                     + max(0, fmt_n-2)*2, 0, 30)
    return {"max_similarity": worst, "nearest": worst_id,
            "topic_repeats": topic_n, "format_repeats": fmt_n,
            "series_repeats": series_n, "penalty": penalty,
            "blocked": worst >= .62,
            "rule": "vary winners, never duplicate; template repetition = "
                    "inauthentic-content risk"}

def swarm_review(pkg):
    """6 critics, each scoring different evidence. Rights/originality and
    hook critics hold vetoes. Disagreement (stdev) penalises consensus."""
    spine = pkg.get("story_spine") or {}
    parts = pkg.get("score_parts") or {}
    hook = hook_rubric(pkg.get("hook",""), spine.get("first_frame",""), spine)
    niche = niche_scoring(pkg.get("topic",""), pkg.get("format",""),
                          (pkg.get("series") or {}).get("name",""))
    checklist = pkg.get("checklist") or {}
    critics = {
      "hook_critic": hook["score"],
      "retention_critic": _clamp(.5*parts.get("loop",60)
                                 + .5*parts.get("story_concept",60)),
      "share_critic": _clamp(.6*parts.get("share",60) + .4*parts.get("save",50)),
      "money_critic": niche["score"],
      "originality_critic": 95 if checklist.get("original_concept")
                            and checklist.get("no_ip_or_likeness")
                            and checklist.get("no_vishesh_face") else 20,
      "production_critic": _clamp(parts.get("feasibility",70)),
    }
    weights = {"hook_critic":.28,"retention_critic":.24,"share_critic":.16,
               "money_critic":.12,"originality_critic":.12,"production_critic":.08}
    mean = sum(critics[k]*weights[k] for k in critics)
    var = sum(weights[k]*(critics[k]-mean)**2 for k in critics)
    disagreement = round(math.sqrt(var), 1)
    consensus = _clamp(mean - max(0, disagreement-12)*.5)
    vetoes = []
    if critics["originality_critic"] < 50: vetoes.append("originality/rights veto")
    if critics["hook_critic"] < 45: vetoes.append("hook veto (<45)")
    if critics["retention_critic"] < 45: vetoes.append("retention veto (<45)")
    return {"critics": critics, "consensus": consensus,
            "disagreement": disagreement, "vetoes": vetoes,
            "hook_rubric": hook, "niche": niche,
            "verdict": "ship" if consensus >= 65 and not vetoes else
                       "revise" if not vetoes else "kill"}

def quality_gate(pkg, swarm=None, repetition=None):
    """Hard gate before queueing. Fail = dropped, with exact reasons."""
    swarm = swarm or swarm_review(pkg)
    checklist = pkg.get("checklist") or {}
    fails = [k for k, v in checklist.items() if not v]
    reasons = []
    if fails: reasons.append(f"checklist failed: {', '.join(fails)}")
    if swarm["vetoes"]: reasons += swarm["vetoes"]
    if swarm["consensus"] < 60: reasons.append(f"swarm consensus {swarm['consensus']} < 60")
    if swarm["hook_rubric"]["score"] < 55:
        reasons.append(f"hook rubric {swarm['hook_rubric']['score']} < 55")
    if repetition and repetition["blocked"]:
        reasons.append(f"near-duplicate similarity {repetition['max_similarity']}")
    if not (pkg.get("story_spine") or {}).get("payoff"):
        reasons.append("no filmable payoff")
    return {"passed": not reasons, "reasons": reasons,
            "consensus": swarm["consensus"],
            "hook_score": swarm["hook_rubric"]["score"],
            "niche_score": swarm["niche"]["score"]}

def roadmap_diagnostics(posted=0, metrics=None, queue_active=0):
    """Phase + bottleneck. metrics: viewed_pct, apv_pct, sends_per_1k,
    saves_per_1k, comments_per_1k, subs_per_1k (any may be missing)."""
    m = metrics or {}
    phase = ("0-30 prove format" if posted < 30 else
             "31-60 double down winners" if posted < 60 else
             "61-90 monetise + series")
    bottlenecks = []
    if m.get("viewed_pct") is not None and m["viewed_pct"] < 65:
        bottlenecks.append(("hook", "viewed% <65: first frame/line/text misaligned; "
                            "raise hook-rubric bar, mute-test frame 1"))
    if m.get("apv_pct") is not None and m["apv_pct"] < 75:
        bottlenecks.append(("retention", "APV <75: payoff too late or dead air; "
                            "micro-payoff every 5-8s, payoff 85-95%"))
    if m.get("sends_per_1k") is not None and m["sends_per_1k"] < 5:
        bottlenecks.append(("sends", "sends/1k <5: no specific send-to person; "
                            "relatable POV + named friend framing"))
    if m.get("saves_per_1k") is not None and m["saves_per_1k"] < 3:
        bottlenecks.append(("saves", "saves/1k <3: add checklist/countdown utility"))
    if posted < 30:
        bottlenecks.append(("data", f"{posted}/30 posts: learning lifts still noise; "
                            "post 1 strong original/day, record features"))
    if queue_active < 10:
        bottlenecks.append(("supply", f"queue {queue_active}/10: run ensure"))
    actions = {
      "0-30 prove format": ["1 strong/day, 35s, series consistency",
                            "kill formats with viewed%<50 after 3 tries",
                            "campaign clips only with brief+geo pass"],
      "31-60 double down winners": ["70% budget to top-2 series by sends/APV",
                                    "sequels to winners, anti-repetition on",
                                    "raise quality gate to consensus>=70"],
      "61-90 monetise + series": ["sponsor/affiliate only tools actually used",
                                  "direct deals for podcasters/coaches",
                                  "productise pipeline learnings (Marc Lou layer)"],
    }[phase]
    return {"phase": phase, "posted": posted, "queue_active": queue_active,
            "bottlenecks": [{"area": a, "diagnosis": d} for a, d in bottlenecks],
            "next_actions": actions,
            "honest": "thresholds are heuristics until channel data accumulates"}
