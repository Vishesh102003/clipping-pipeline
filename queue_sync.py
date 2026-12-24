"""Realtime queue truth: a YouTube-scheduled post IS live once its
publishAt passes, even if the dashboard row still says 'scheduled'.
Dashboard must derive status this way + poll, instead of waiting for a
manual status write that never comes (YouTube auto-publishes server-side).
"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path

def _parse(ts):
    if not ts: return None
    try: return datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError: return None

def derive_status(post, now=None):
    status = (post or {}).get("status", "")
    if status != "scheduled":
        return status
    when = _parse(post.get("scheduledAt") or post.get("publishAt"))
    now_dt = _parse(now) if isinstance(now, str) else (now or datetime.now(timezone.utc))
    if when and now_dt and when <= now_dt:
        return "posted"
    return "scheduled"

def queue_summary(posts, now=None):
    now_dt = _parse(now) if isinstance(now, str) else (now or datetime.now(timezone.utc))
    live = upcoming = queued = 0
    next_at = None
    for p in posts or []:
        d = derive_status(p, now_dt)
        if d == "posted": live += 1
        elif d == "scheduled":
            upcoming += 1
            when = _parse(p.get("scheduledAt") or p.get("publishAt"))
            if when and (next_at is None or when < next_at): next_at = when
        elif d == "queued": queued += 1
    return {"live": live, "upcoming": upcoming, "queued": queued,
            "next_at": next_at.isoformat() if next_at else None,
            "rule": "scheduled + publishAt<=now => posted/live; dashboard polls 30s and derives, never waits for manual flip"}

if __name__ == "__main__":
    ledger = json.loads((Path(__file__).parent / "posted-ledger.json").read_text() or "{}")
    posts = [{"status": "scheduled", "scheduledAt": v.get("scheduledAt"),
              "videoId": v.get("videoId")} for v in ledger.values()]
    print(json.dumps(queue_summary(posts), indent=1))
