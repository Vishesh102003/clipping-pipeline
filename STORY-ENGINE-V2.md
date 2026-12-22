# Story Engine v2 — concept is the product (2026-12-23)

## Diagnosis of v1
Concepts were format × topic templates ("Result first — watch how it got
here", "3 mountain sunrise mistakes") with generic beats ("messy middle",
"wait for it") and identical voiceover for every video. No character want,
no stakes, no obstacle, no twist, no reason to watch to the end.

## Research findings applied
- Distribution is multiplicative: **Stop × Finish × Rewatch × Send**.
- YouTube hook metric = "stayed to watch" vs swiped away; first frame +
  first line + on-screen text must say the same thing, mute-readable.
  https://support.google.com/youtube/answer/9314355
- Hoyos: shock → intrigue → satisfy; clear question + visible progress +
  real obstacle + earned payoff; CTA before payoff; every line adds info.
  https://blog.youtube/creator-and-artist-stories/youtube-shorts-deep-dive/
  https://creatorscience.com/podcast/jenny-hoyos/
- Mosseri: watch time, likes/reach, sends/reach (sends = non-follower reach).
- Loewenstein information gap + Zeigarnik open loops: one main question,
  micro-payoffs every 5-8s, rehook at obstacle (40-60%).
- Berger: high-arousal emotion + practical value + social currency = sends.
- Payoff at 85-95%, shown not explained, end abruptly, loop bridge last 1s.

## What changed in code
- `story_engine.py`: 27 concrete seeded micro-stories (want, constraint,
  progress counter, obstacle, twist, payoff, send-to person, emotion,
  mute first frame, 5 voiceover lines but/therefore). No Vishesh face —
  fictional character only, explicit in every prompt.
- 7-beat retention architecture: STOP 0-1 / QUESTION+STAKES 1-3 /
  PROOF+PROGRESS 3-8 / ESCALATION 8-16 / OBSTACLE-REHOOK 16-24 /
  TWIST+CTA 24-30 / PAYOFF+LOOP 30-35.
- Scoring: story concept now 38% of concept score (100-pt rubric: hook 20,
  curiosity 15, novelty 15, escalation 15, progress 10, payoff 10,
  send/save 10, loop 5). Hard gates: one question, mute frame, visible
  progress, real obstacle, filmable payoff, specific send-to, no face.
- Seeded stories outrank generic templates; unseeded topics are dropped
  when >=8 seeded candidates exist. One story per topic in active queue.
- Old v1 prompt_ready items archived to work/prompt-queue-v1-archive.json;
  2 ready videos kept. Queue refilled to 10, synced to dashboard Prompts.

## Top v2 concepts (verified checklist-passed)
1. He had 10 seconds of wifi to save his whole presentation (89.6)
2. He climbed in the dark for a sunrise that almost did not happen (88.9)
3. The valet parked a supercar. His own bike would not start (88.2)
4. The auto driver knew a shortcut that was not on any map (88.1)
5. He revised everything except the one chapter that came (88.1)
6. Can 500 rupees survive one full week in this city? (88.1)
7. He let AI plan his day. It scheduled things he kept avoiding (87.2)
8. Salary credited at 9 AM. By 9:04 it was already gone (87.2)

## Honest limits
Scores are heuristics until posted data accumulates (stayed-to-watch %,
APV, sends/reach per concept). Seeded library is finite (27 stories);
new seeds must be added as trends/previous-work winners emerge, and
learning lifts will re-rank formats/topics after 30+ posts.

## Faceless AI research addendum
Generic AI spectacle is saturated (~21% AI slop in Kapwing new-account test).
Best pillars: moral twist/karma reversal, mystery/impossible reveal,
relatable POV; transformation loops 20-30% max. YouTube July 2025
inauthentic-content policy: mass-produced/repetitive = ineligible.
Photorealistic AI + realistic voice = disclose AI on YouTube and
Instagram. Our engine already discloses in description, uses original
seeded stories, varied mechanisms/settings/emotions per concept, and
keeps prompts/scripts as originality evidence. Next seed expansion:
moral-twist + mystery stories in one recurring invented world.
