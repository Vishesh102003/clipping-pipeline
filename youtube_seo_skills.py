"""YouTube SEO skills, clean-room from 4 open-source tools in Vishesh's
screenshot (verified 2026-12-24, all MIT):
- pauling-ai/youtube-mcp-server: Data+Analytics+Reporting APIs, 40 tools,
  autocomplete/trending SEO, retention, bulk reporting.
- adityaarsharma/youtube-marketing-skills: 21 commands (ideate/script/seo/
  batch-seo/audit), 3 title variants + 20 tags; live volume via DataForSEO (PAID).
- BizMapper/Open-Tube-SEO: offline extension, SEO scoring, keyword research,
  competitor compare, local title/tag generation.
- every-app/open-seo: keyword volume/KD/CPC via DataForSEO (~5c/search PAID),
  rank tracking, MCP. Code free, data is not.
Adopted free/locally: autocomplete keyword discovery (no quota), keyword
opportunity proxy score (NOT search volume - never invent volume), SEO
score 0-100, 3 title variants, channel audit/outlier/plateau, batch-SEO
rescue plan. Blocked honestly: true volume/KD needs DataForSEO paid key;
retention/Viewed%/APV needs yt-analytics.readonly OAuth scope (current
token: upload+readonly only); bulk metadata push needs youtube force-ssl
scope. Those need owner re-auth / paid key approval, never faked.
"""
import json, re, statistics, urllib.parse, urllib.request

TOOLS = [
 {"name":"youtube-mcp-server","repo":"pauling-ai/youtube-mcp-server","license":"MIT",
  "adopted":["autocomplete SEO discovery","trending/category plan","retention analytics plan","bulk reporting from ledger"],
  "blocked":"Analytics API retention needs yt-analytics.readonly scope re-auth"},
 {"name":"youtube-marketing-skills","repo":"adityaarsharma/youtube-marketing-skills","license":"MIT",
  "adopted":["ideate from autocomplete","3 title variants","20 ordered tags","batch-SEO rescue of lowest videos","channel audit"],
  "blocked":"live keyword volume via DataForSEO is paid; bulk push needs force-ssl scope"},
 {"name":"OpenTube SEO","repo":"BizMapper/Open-Tube-SEO","license":"MIT",
  "adopted":["SEO score 0-100","keyword extraction","competitor title compare"],
  "blocked":"browser extension itself not installable in pipeline; scoring adopted instead"},
 {"name":"OpenSEO","repo":"every-app/open-seo","license":"MIT",
  "adopted":["keyword opportunity prioritisation (volume proxy + difficulty proxy + intent)"],
  "blocked":"true volume/KD/CPC = DataForSEO paid data (~$0.05/search); never invent metrics"},
]

def autocomplete(seed, hl="en", gl="IN", timeout=10):
    """Free YouTube autocomplete (suggestqueries, ds=yt). No quota, no key.
    Returns ranked suggestions; rank is a demand proxy, not volume."""
    q = urllib.parse.quote((seed or "").strip())
    url = f"https://suggestqueries.google.com/complete/search?client=youtube&ds=yt&hl={hl}&gl={gl}&q={q}"
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8","ignore")
    m = re.search(r"\[.*\]", raw, re.S)
    data = json.loads(m.group(0)) if m else []
    sugg = [s[0] for s in (data[1] if len(data)>1 else []) if s and s[0]]
    return {"seed":seed,"suggestions":sugg,"source":"youtube autocomplete (free, no quota)",
            "honest_limit":"rank = demand proxy only; YouTube exposes no raw search volume via public API"}

def keyword_opportunity(seed, suggestions=None):
    """OpenSEO-style prioritisation with free proxies. Opportunity =
    autocomplete rank (demand) x specificity (lower difficulty proxy)."""
    sugg = suggestions if suggestions is not None else autocomplete(seed)["suggestions"]
    out=[]
    for i,s in enumerate(sugg):
        words=len(s.split())
        demand=max(0,100-i*7)                      # rank decay
        difficulty=max(10,90-(words-2)*18)         # longer tail = easier
        intent="story/entertainment" if any(w in s for w in ("story","kahani","funny","comedy")) else "general"
        out.append({"keyword":s,"demand_proxy":demand,"difficulty_proxy":difficulty,
                    "opportunity":round(demand*(110-difficulty)/100,1),"intent":intent,
                    "volume":"unknown - paid DataForSEO only, not invented"})
    return sorted(out,key=lambda x:-x["opportunity"])

def seo_score(title="",description="",tags=None,keyword=""):
    """OpenTube-style 0-100 SEO score with fixes."""
    tags=tags or []; t=(title or "").lower(); k=(keyword or "").lower()
    checks={}
    checks["keyword_in_title"]=bool(k and k in t)
    checks["keyword_front_loaded"]=bool(k and t.find(k)>=0 and t.find(k)<=25)
    checks["title_length_30_60"]=30<=len(title or "")<=60
    checks["hook_word_or_number"]=bool(re.search(r"\d|\?|wait|never|secret|galti|kyun|kaise|ruk|twist|end",t))
    checks["description_100_plus"]=len(description or "")>=100
    checks["keyword_in_description"]=bool(k and k in (description or "").lower())
    checks["tags_10_20"]=10<=len(tags)<=20
    checks["hashtags_3_5"]=3<=len(re.findall(r"#\w+",description or ""))<=5
    score=round(100*sum(checks.values())/len(checks))
    fixes=[name.replace("_"," ") for name,ok in checks.items() if not ok]
    return {"score":score,"checks":checks,"fixes":fixes,
            "grade":"A" if score>=85 else "B" if score>=65 else "C" if score>=45 else "D"}

def title_variants(keyword, hook=""):
    """youtube-marketing-skills /youtube-seo: 3 variants, keyword + curiosity."""
    kw=(keyword or "").strip(); base=(hook or kw).strip().rstrip(".")
    v=[f"{base} | {kw.title()}"[:60],
       f"Wait for the end… {base}"[:60],
       f"{kw.title()}: {base} — sach me?"[:60]]
    seen=[]; 
    for x in v:
        if x.lower() not in [s.lower() for s in seen]: seen.append(x)
    return seen

def ordered_tags(keyword, suggestions=None, n=20):
    sugg=suggestions or []
    tags=[]
    for s in [keyword]+list(sugg):
        s=(s or "").strip().lower()
        if s and s not in tags: tags.append(s)
    for extra in ("hindi shorts","shorts","viral shorts","hindi story","funny hindi",
                  keyword+" shorts",keyword+" video","hindi comedy","relatable hindi",
                  "desi funny","indian funny story","kahani hindi","moral story hindi"):
        if extra not in tags: tags.append(extra)
    return tags[:n]

def channel_audit(rows):
    """Rows: [{title,views,likes,comments}]. Outlier + plateau detection."""
    views=[int(r.get("views",0)) for r in rows] or [0]
    med=statistics.median(views); mx=max(views)
    outliers=[r for r in rows if med and int(r.get("views",0))>=max(10*med,50)]
    return {"videos":len(rows),"total_views":sum(views),"median_views":med,"max_views":mx,
            "zero_comment_videos":sum(1 for r in rows if not r.get("comments")),
            "outliers":[{"title":r.get("title"),"views":r.get("views")} for r in outliers],
            "plateau":bool(med<=5 and len(rows)>=20),
            "verdict":("PLATEAU: median <=5 over 20+ videos - change identity/format, "
                       "SEO alone will not rescue reused/mixed content") if med<=5 and len(rows)>=20
                      else "distribution alive; scale outlier format"}

def batch_seo_rescue(rows, keyword="hindi funny story", limit=10):
    """Lowest performers first, proposed new title/tags. Dry-run only:
    pushing metadata needs youtube force-ssl OAuth scope (owner re-auth)."""
    lowest=sorted(rows,key=lambda r:int(r.get("views",0)))[:limit]
    return {"dry_run":True,"push_blocked":"needs youtube force-ssl scope re-auth by owner",
            "items":[{"title":r.get("title"),"views":r.get("views"),
                      "new_titles":title_variants(keyword, r.get("title","")),
                      "tags":ordered_tags(keyword)} for r in lowest]}

def analytics_scope_plan():
    return {"current_scopes":["youtube.upload","youtube.readonly"],
            "needed_for_retention":"https://www.googleapis.com/auth/yt-analytics.readonly",
            "needed_for_bulk_seo_push":"https://www.googleapis.com/auth/youtube.force-ssl",
            "unlocks":["Viewed % / APV / retention curve per video","audience demographics",
                       "bulk title/description/tag updates","traffic sources"],
            "owner_step":"one re-auth consent with expanded scopes; never paste tokens in chat"}

def seo_skills_package(clip, live=False):
    hook=clip.get("hook",""); text=clip.get("text","")
    seed=clip.get("seo_seed") or clip.get("niche_seed") or "hindi funny story"
    sugg=[]
    if live:
        try: sugg=autocomplete(seed)["suggestions"]
        except Exception: sugg=[]
    kw=(sugg[0] if sugg else seed).lower()
    titles=title_variants(kw, hook)
    tags=ordered_tags(kw, sugg)
    desc=(clip.get("caption") or hook or kw)
    return {"tools":TOOLS,"seed":seed,"keyword":kw,"suggestions":sugg,
            "opportunities":keyword_opportunity(seed,sugg) if sugg else [],
            "title_variants":titles,"tags":tags,
            "seo":seo_score(titles[0] if titles else "",desc,tags,kw),
            "analytics_scope":analytics_scope_plan(),
            "honest_limits":"no invented search volume; DataForSEO/OpenSEO volume is paid; retention needs analytics scope"}
