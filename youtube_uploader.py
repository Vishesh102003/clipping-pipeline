#!/usr/bin/env python3
"""YouTube Shorts uploader (official Data API v3).

OAuth offline flow (Desktop client), channel verification.
SHORTS ENFORCED by default: file must probe as vertical 9:16 and <=180s,
and #Shorts is appended to the description if missing from title+description,
so uploads classify as Shorts, not regular videos. --allow-non-shorts is the
explicit escape hatch for a deliberate long-form upload.

Setup:
  secrets/client_secrets.json   # Desktop OAuth client JSON (never commit/print)
  secrets/token.json            # created after auth, chmod 600

Commands:
  python youtube_uploader.py auth-url          # print consent URL (offline+consent)
  python youtube_uploader.py auth-code CODE_OR_REDIRECT_URL
  python youtube_uploader.py auth-local        # local server flow (same machine browser)
  python youtube_uploader.py verify            # channels.list mine=true, ID must match
  python youtube_uploader.py upload output/clip-9x16.mp4 --title "..." [--description "..."] [--tags a,b]
                                               [--privacy private|unlisted|public] [--publish-at ISO8601Z]
                                               [--thumbnail thumb.jpg]  # auto-attach via thumbnails.set after upload
                                               [--dry-run]  # validate Shorts format + final metadata, no upload
"""
import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

BASE = Path(__file__).resolve().parent
SECRETS_DIR = BASE / "secrets"
CLIENT_SECRETS = SECRETS_DIR / "client_secrets.json"
TOKEN_FILE = SECRETS_DIR / "token.json"
def _expected_channel_id():
    """Expected channel ID from env or local secret file (never committed)."""
    v = os.environ.get("EXPECTED_CHANNEL_ID", "").strip()
    if v:
        return v
    f = SECRETS_DIR / "expected_channel_id.txt"
    return f.read_text().strip() if f.exists() else ""


EXPECTED_CHANNEL_ID = _expected_channel_id()
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]
REDIRECT_URI = "http://localhost:8080/"


def _flow():
    from google_auth_oauthlib.flow import InstalledAppFlow

    if not CLIENT_SECRETS.exists():
        sys.exit(f"Missing {CLIENT_SECRETS} — download Desktop OAuth JSON from Google Cloud Console.")
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS), SCOPES)
    flow.redirect_uri = REDIRECT_URI
    return flow


def _save_token(creds):
    SECRETS_DIR.mkdir(exist_ok=True)
    TOKEN_FILE.write_text(creds.to_json())
    os.chmod(TOKEN_FILE, 0o600)
    print(f"Token saved to {TOKEN_FILE} (refresh token: {'yes' if creds.refresh_token else 'NO — re-run auth with prompt=consent'})")


def load_creds():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    if not TOKEN_FILE.exists():
        sys.exit("Not authorized yet. Run: python youtube_uploader.py auth-url  then auth-code <code>")
    creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        _save_token(creds)
    if not creds.valid:
        sys.exit("Credentials invalid/expired without refresh token. Re-run auth-url + auth-code.")
    return creds


def _proxy_info():
    """httplib2 ProxyInfo from https_proxy env (VM egress proxy).

    Without this, httplib2 tries TLS directly to the plain-HTTP proxy
    (SSL WRONG_VERSION_NUMBER). Credentials are passed through, never printed.
    Returns None when no proxy env is set (e.g. owner's Mac).
    Requires PySocks for httplib2 CONNECT tunnelling.
    """
    raw = (os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
           or os.environ.get("http_proxy") or os.environ.get("HTTP_PROXY"))
    if not raw:
        return None
    import httplib2

    u = urlparse(raw)
    if not u.hostname:
        return None
    return httplib2.ProxyInfo(
        httplib2.socks.PROXY_TYPE_HTTP,
        u.hostname,
        u.port or 3128,
        proxy_user=unquote(u.username) if u.username else None,
        proxy_pass=unquote(u.password) if u.password else None,
    )


def youtube_service(creds=None):
    import httplib2
    from google_auth_httplib2 import AuthorizedHttp
    from googleapiclient.discovery import build

    # VM egress proxy MITMs TLS with its own CA (SSL_CERT_FILE bundle);
    # httplib2 ignores env CA by default -> CERTIFICATE_VERIFY_FAILED.
    ca = os.environ.get("SSL_CERT_FILE") or "/run/hatch/egress-tls/ca-bundle.pem"
    raw_http = httplib2.Http(proxy_info=_proxy_info(), timeout=60,
                             ca_certs=ca if Path(ca).exists() else None)
    # CRITICAL: YouTube resumable uploads answer each non-final chunk with
    # "308 Resume Incomplete" + Range header and NO Location header.
    # googleapiclient.build_http() excludes 308 from httplib2 redirect codes,
    # but we build our own Http (for the VM proxy), so do it here too —
    # otherwise httplib2 treats 308 as a redirect and raises
    # RedirectMissingLocation on any file larger than one chunk.
    try:
        raw_http.redirect_codes = raw_http.redirect_codes - {308}
    except AttributeError:
        pass
    http = AuthorizedHttp(creds or load_creds(), http=raw_http)
    return build("youtube", "v3", http=http, cache_discovery=True)


def verify_channel(service=None):
    """Return channel dict; abort if it is not the expected channel."""
    service = service or youtube_service()
    resp = service.channels().list(part="id,snippet", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        sys.exit("No channel returned for this account — wrong Google account?")
    ch = items[0]
    cid, title = ch["id"], ch["snippet"]["title"]
    handle = ch["snippet"].get("customUrl", "")
    print(f"Connected channel: {title} {handle} ({cid})")
    if EXPECTED_CHANNEL_ID and cid != EXPECTED_CHANNEL_ID:
        sys.exit("CHANNEL MISMATCH: connected channel is not the expected "
                 "channel. Refusing to upload. Revoke access and re-auth "
                 "choosing the expected channel.")
    print("Channel verified ✓" if EXPECTED_CHANNEL_ID
          else "Channel connected (no EXPECTED_CHANNEL_ID set — set env or "
               "secrets/expected_channel_id.txt to enforce)")
    return ch


SHORTS_MAX_SECONDS = 180  # YouTube Shorts limit (3 min)
SHORTS_RATIO = 9 / 16


def probe_video(path):
    """ffprobe -> (display_width, display_height, duration_s). Exits if incomplete."""
    import subprocess as _sp

    r = _sp.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                 "-show_entries", "stream=width,height,duration:stream_tags=rotate"
                                  ":stream_side_data=rotation:format=duration",
                 "-of", "json", str(path)], capture_output=True, text=True)
    try:
        data = json.loads(r.stdout)
        stream = data["streams"][0]
        w, h = int(stream["width"]), int(stream["height"])
        rotation = 0
        for sd in stream.get("side_data_list", []):
            rotation = abs(int(sd.get("rotation", 0))) % 180
        rotation = rotation or abs(int(stream.get("tags", {}).get("rotate", 0))) % 180
        if rotation == 90:  # stored landscape, displayed portrait (or vice versa)
            w, h = h, w
        duration = float(data.get("format", {}).get("duration") or stream["duration"])
    except Exception:
        sys.exit(f"File not a complete MP4 (moov missing, still exporting?): {path}")
    return w, h, duration


def validate_shorts(path):
    """Refuse anything YouTube would classify as a regular video."""
    w, h, duration = probe_video(path)
    ratio = w / h if h else 0
    if duration <= 0 or duration > SHORTS_MAX_SECONDS:
        sys.exit(f"NOT A SHORT: duration {duration:.1f}s exceeds {SHORTS_MAX_SECONDS}s limit: {path}")
    if w >= h or not (0.50 <= ratio <= 0.60):
        sys.exit(f"NOT A SHORT: {w}x{h} is not vertical 9:16: {path}")
    print(f"Shorts check OK: {w}x{h} (9:16), {duration:.1f}s (<= {SHORTS_MAX_SECONDS}s)")
    return w, h, duration


def ensure_shorts_metadata(title, description, tags):
    """Guarantee #Shorts in title/description (YouTube's Shorts marker)."""
    import re as _re

    tags = list(tags or [])
    if not _re.search(r"#shorts\b", f"{title}\n{description}", _re.IGNORECASE):
        description = (description.rstrip() + "\n#Shorts").strip()
        print("Added #Shorts to description (was missing)")
    if not any(t.lower() == "shorts" for t in tags):
        tags.append("Shorts")
    return title, description, tags


UPLOAD_HISTORY = BASE / "upload-history.json"
DAILY_UPLOAD_LIMIT = 100  # API ceiling (videos.insert/day); Advanced features verified 2026-12-23, no self-imposed cap


def upload_guard(privacy="public", publish_at=None, allow_private_test=False):
    """Rolling-24h guard: max 100 uploads (API ceiling) (private/unlisted/scheduled count too).
    Refuses private/unlisted test uploads unless explicitly allowed — they burn
    the same slots as public Shorts. Returns (used, next_slot_utc)."""
    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone.utc)
    if privacy != "public" and not publish_at and not allow_private_test:
        sys.exit("PRIVATE TEST BLOCKED: private/unlisted uploads count toward the "
                 "daily channel limit. Use --dry-run, or --allow-private-test if deliberate.")
    data = json.loads(UPLOAD_HISTORY.read_text()) if UPLOAD_HISTORY.exists() else {"uploads": []}
    limit = int(data.get("limit_per_24h", DAILY_UPLOAD_LIMIT))
    times = []
    for u in data.get("uploads", []):
        try:
            times.append(datetime.fromisoformat(u["uploadedAt"].replace("Z", "+00:00")))
        except Exception:
            pass
    recent = sorted(t for t in times if now - t < timedelta(hours=24))
    cooldown = data.get("cooldown_until_utc")
    if cooldown:
        cd = datetime.fromisoformat(cooldown.replace("Z", "+00:00"))
        if now < cd:
            sys.exit(f"UPLOAD LIMIT COOLDOWN: wait until {cd.strftime('%Y-%m-%d %H:%M UTC')} "
                     f"(19:15 IST) — queue after reset, do not retry early.")
    if len(recent) >= limit:
        nxt = recent[0] + timedelta(hours=24)
        sys.exit(f"UPLOAD LIMIT GUARD: {len(recent)}/{limit} uploads in rolling 24h. "
                 f"Next slot {nxt.strftime('%Y-%m-%d %H:%M UTC')}. Queue after reset.")
    print(f"Upload guard OK: {len(recent)}/{limit} used in rolling 24h")
    return len(recent), None


def record_upload(video_id, privacy):
    from datetime import datetime, timezone
    data = json.loads(UPLOAD_HISTORY.read_text()) if UPLOAD_HISTORY.exists() else {"limit_per_24h": DAILY_UPLOAD_LIMIT, "uploads": []}
    data.setdefault("uploads", []).append(
        {"videoId": video_id, "uploadedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "privacy": privacy})
    data.pop("cooldown_until_utc", None)
    UPLOAD_HISTORY.write_text(json.dumps(data, indent=1))


def upload_video(file_path, title, description="", tags=None, category_id="22", privacy="private",
                 publish_at=None, allow_non_shorts=False, dry_run=False, thumbnail=None,
                 allow_private_test=False):
    """Upload a Short. publish_at (ISO8601 UTC) => private now, YouTube auto-publishes then."""
    from googleapiclient.http import MediaFileUpload

    path = Path(file_path)
    if not path.exists() or path.stat().st_size < 10_000:
        sys.exit(f"File missing/too small (export incomplete?): {path}")
    # Completeness is proven by ffprobe in validate_shorts/probe_video below,
    # so no large size floor: a short, compressible Short can legitimately
    # be well under 100 KB.
    if allow_non_shorts:
        probe_video(path)  # still refuse incomplete files
        print("WARNING: --allow-non-shorts given; uploading as regular video format")
    else:
        validate_shorts(path)
        title, description, tags = ensure_shorts_metadata(title, description, tags)
    if publish_at:
        from datetime import datetime, timezone, timedelta
        try:
            when = datetime.fromisoformat(publish_at.replace("Z","+00:00"))
        except ValueError:
            sys.exit(f"Bad --publish-at {publish_at!r}; use ISO8601 UTC e.g. 2026-12-22T13:00:00Z")
        if when <= datetime.now(timezone.utc) + timedelta(seconds=60):
            sys.exit("--publish-at must be >60s in future; use --privacy public for overdue posts")
        publish_at = when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not title.strip():
        sys.exit("Empty --title")
    thumb_path = Path(thumbnail) if thumbnail else None
    if thumb_path is not None:
        if not thumb_path.exists() or thumb_path.stat().st_size == 0:
            sys.exit(f"Thumbnail file missing/empty: {thumb_path}")
        if thumb_path.stat().st_size > 2 * 1024 * 1024:
            sys.exit(f"Thumbnail over YouTube's 2MB limit: {thumb_path} ({thumb_path.stat().st_size} bytes)")
    if not dry_run:
        upload_guard(privacy=privacy, publish_at=publish_at, allow_private_test=allow_private_test)
    if dry_run:
        print(f"DRY RUN (no upload): title={title[:100]!r} description={description!r} "
              f"tags={tags} privacy={'private' if publish_at else privacy} publishAt={publish_at} "
              f"thumbnail={thumb_path}")
        return None
    service = youtube_service()
    verify_channel(service)
    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags or [],
            "categoryId": category_id,
        },
        "status": {
            "privacyStatus": "private" if publish_at else privacy,
            "selfDeclaredMadeForKids": False,
            **({"publishAt": publish_at} if publish_at else {}),
        },
    }
    media = MediaFileUpload(str(path), chunksize=8*1024*1024, resumable=True, mimetype="video/mp4")
    request = service.videos().insert(part="snippet,status", body=body, media_body=media)
    import time as _time
    import httplib2
    from googleapiclient.errors import HttpError
    response, retries = None, 0
    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                print(f"Upload {int(status.progress() * 100)}%")
                retries = 0  # progress made; reset consecutive-failure budget
        except (HttpError, ConnectionError, TimeoutError, OSError,
                httplib2.HttpLib2Error) as e:
            # Same resumable session: googleapiclient marks _in_error_state and
            # the next next_chunk() queries the server Range first, so retrying
            # here can never create a duplicate video.
            code = getattr(getattr(e, "resp", None), "status", None)
            if code not in (500, 502, 503, 504) and isinstance(e, HttpError):
                raise
            retries += 1
            if retries > 5:
                raise
            wait = min(60, 2 ** retries)
            print(f"Upload retry {retries}/5 in {wait}s ({e})")
            _time.sleep(wait)
    vid = response["id"]
    record_upload(vid, body['status']['privacyStatus'])
    print(f"Uploaded video privacy={body['status']['privacyStatus']} publishAt={publish_at}: https://youtube.com/shorts/{vid} (id={vid})")
    if thumb_path is not None:
        # thumbnails.set is allowed under the youtube.upload scope we already
        # hold. The video is already uploaded: a thumbnail failure must never
        # fail the post or trigger a re-upload. Note the Shorts feed often
        # still picks its own frame; the custom thumbnail shows on
        # search/watch surfaces.
        try:
            mime = "image/png" if thumb_path.suffix.lower() == ".png" else "image/jpeg"
            service.thumbnails().set(
                videoId=vid,
                media_body=MediaFileUpload(str(thumb_path), mimetype=mime),
            ).execute()
            print(f"Thumbnail attached to {vid}: {thumb_path}")
        except Exception as e:
            print(f"Thumbnail attach FAILED for {vid} (video itself is uploaded OK): {e}")
    return vid


def cmd_auth_url(_args):
    flow = _flow()
    url, state = flow.authorization_url(access_type="offline", prompt="consent",
                                         include_granted_scopes="true")
    # PKCE verifier must survive to the separate auth-code process
    pending = SECRETS_DIR / ".oauth_pending.json"
    pending.write_text(json.dumps({"code_verifier": flow.code_verifier, "state": state}))
    os.chmod(pending, 0o600)
    print("Open this URL, sign in as channel owner, select the expected channel, approve:")
    print(url)
    print("\nBrowser will redirect to http://localhost:8080/?code=... (page may fail to load — that's fine).")
    print("Copy the full redirect URL (or just the code) and run:")
    print("  python youtube_uploader.py auth-code '<paste here>'")


def cmd_auth_code(args):
    raw = args.code.strip()
    code = raw
    if raw.startswith("http"):
        qs = parse_qs(urlparse(raw).query)
        if "code" not in qs:
            sys.exit("No code= found in that URL.")
        code = qs["code"][0]
    flow = _flow()
    pending = SECRETS_DIR / ".oauth_pending.json"
    if pending.exists():
        flow.code_verifier = json.loads(pending.read_text()).get("code_verifier")
    flow.fetch_token(code=code)
    pending.unlink(missing_ok=True)
    _save_token(flow.credentials)
    verify_channel(youtube_service(flow.credentials))


def cmd_auth_local(_args):
    flow = _flow()
    creds = flow.run_local_server(port=8080, access_type="offline", prompt="consent",
                                  open_browser=False)
    _save_token(creds)
    verify_channel(youtube_service(creds))


def cmd_verify(_args):
    verify_channel()


def cmd_stats(_args):
    """Analytics feedback loop, automatic: pull public stats for every posted
    Short in posted-ledger.json, diagnose, save analytics-ledger.json.
    Viewed%/APV/shares/saves need YouTube Analytics API (not granted), so
    those stay manual in the dashboard; views/likes/comments are automatic."""
    from growth import analytics_feedback
    ledger_path = Path(__file__).parent / "posted-ledger.json"
    ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
    ids = [v["videoId"] for v in ledger.values() if v.get("videoId")]
    if not ids:
        print("No posted videos in ledger yet"); return
    svc = youtube_service(); verify_channel(svc)
    resp = svc.videos().list(part="statistics,snippet", id=",".join(ids[:50])).execute()
    out = {}
    for item in resp.get("items", []):
        st = item.get("statistics", {})
        metrics = {"views": int(st.get("viewCount", 0)),
                   "likes": int(st.get("likeCount", 0)),
                   "comments": int(st.get("commentCount", 0))}
        out[item["id"]] = {"title": item["snippet"]["title"], **metrics,
                           **analytics_feedback(metrics)}
        print(item["id"], metrics, out[item["id"]]["diagnosis"])
    (Path(__file__).parent / "analytics-ledger.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1))
    print(f"Saved analytics for {len(out)} videos -> analytics-ledger.json")


def cmd_upload(args):
    tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags else []
    title, description, publish_at = args.title, args.description, args.publish_at
    # GROWTH SIDECAR (written by pipeline export): SEO title/description/tags,
    # pinned comment, prime-time posting slot, checklist — applied here, not
    # just displayed. Explicit CLI flags still win over the sidecar.
    sidecar = Path(args.growth_json) if args.growth_json else Path(str(args.file) + ".growth.json")
    if sidecar.exists() and not args.no_growth:
        g = json.loads(sidecar.read_text())
        if not g.get("checklist_passed") and not args.force_checklist:
            failed = [k for k, v in (g.get("checklist") or {}).items() if not v]
            sys.exit(f"CHECKLIST FAILED {failed} in {sidecar} — fix clip or --force-checklist")
        title = title or g.get("title", "")
        if description in ("", "#Shorts"):
            description = g.get("description", description)
        tags = tags or list(g.get("tags") or [])
        if not publish_at and not args.post_now and g.get("post_at_utc"):
            publish_at = g["post_at_utc"]
            print(f"Growth posting slot applied: {g.get('post_at_ist')} ({publish_at})")
        print(f"Growth sidecar applied: grade={g.get('grade')} score={g.get('virality_score')} "
              f"hook={g.get('hook')!r} captions_burned={g.get('captions_burned')}")
        if not args.thumbnail and g.get("thumbnail") and Path(g["thumbnail"]).exists():
            args.thumbnail = g["thumbnail"]  # auto-generated at export
            print(f"Thumbnail auto-attached from sidecar: {args.thumbnail}")
        if g.get("pinned_comment"):
            print(f"PIN THIS COMMENT after publish (API cannot pin): {g['pinned_comment']}")
    elif not args.no_growth:
        print("WARNING: no growth sidecar — exporting via pipeline applies SEO/captions/checklist")
    if not title:
        sys.exit("Empty --title and no growth sidecar title")
    vid = upload_video(args.file, title, description, tags, privacy=args.privacy,
                 publish_at=publish_at, allow_non_shorts=args.allow_non_shorts,
                 dry_run=args.dry_run, thumbnail=args.thumbnail,
                 allow_private_test=args.allow_private_test)
    if vid and sidecar.exists() and not args.no_growth:
        # Record features for autopilot learning loop (what earned views?)
        try:
            g = json.loads(sidecar.read_text())
            feat_path = Path(__file__).parent / "posted-features.json"
            feats = json.loads(feat_path.read_text()) if feat_path.exists() else {}
            feats[vid] = {"hook": g.get("hook"), "hook_angle": g.get("hook_angle"),
                          "grade": g.get("grade"), "virality_score": g.get("virality_score"),
                          "subscores": g.get("subscores"),
                          "duration_sec": g.get("duration_sec"),
                          "post_at_ist": g.get("post_at_ist"),
                          "file": str(args.file)}
            feat_path.write_text(json.dumps(feats, ensure_ascii=False, indent=1))
            print(f"Features recorded for learning loop: {vid}")
        except Exception as e:
            print(f"Feature record failed (upload OK): {e}")


def main():
    p = argparse.ArgumentParser(description="YouTube uploader (private test only)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("auth-url").set_defaults(fn=cmd_auth_url)
    a = sub.add_parser("auth-code"); a.add_argument("code"); a.set_defaults(fn=cmd_auth_code)
    sub.add_parser("auth-local").set_defaults(fn=cmd_auth_local)
    sub.add_parser("verify").set_defaults(fn=cmd_verify)
    sub.add_parser("stats").set_defaults(fn=cmd_stats)
    u = sub.add_parser("upload")
    u.add_argument("file"); u.add_argument("--title", default="")
    u.add_argument("--description", default="#Shorts"); u.add_argument("--tags", default="")
    u.add_argument("--privacy", choices=["private","unlisted","public"], default="private")
    u.add_argument("--publish-at", default=None, help="ISO8601 UTC e.g. 2026-12-22T13:00:00Z; uploads private, auto-publishes then")
    u.add_argument("--allow-non-shorts", action="store_true",
                   help="explicitly upload as regular video (skips 9:16/<=180s/#Shorts enforcement)")
    u.add_argument("--thumbnail", default=None,
                   help="JPG/PNG (<=2MB) auto-attached via thumbnails.set right after upload")
    u.add_argument("--dry-run", action="store_true", help="validate Shorts format + final metadata, upload nothing")
    u.add_argument("--growth-json", default=None, help="growth sidecar (default: <file>.growth.json)")
    u.add_argument("--no-growth", action="store_true", help="ignore growth sidecar/checklist/slot")
    u.add_argument("--post-now", action="store_true", help="ignore sidecar prime-time slot, post immediately")
    u.add_argument("--force-checklist", action="store_true")
    u.add_argument("--allow-private-test", action="store_true",
                   help="deliberate private/unlisted test (burns a 10/24h slot)")
    u.set_defaults(fn=cmd_upload)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
