"""Paid-clipping campaign auto-apply system.

Finds/ranks verified free India-eligible clipping platforms, builds a join
queue for a browser agent, and decides per-campaign take/skip by expected
value. It never pays to join, never does KYC/ID/UPI entry (owner-only),
never submits the same post to two campaigns, and treats below-floor
views as $0. Reel DfzV0HZzLRU (Vyro/MrBeast) is one input, not proof:
rates are per-campaign and must be re-read on the live brief.
"""
import json, os
from growth import campaign_score

# tier: join_now = free + India payout verified in Dec 2026 research
#       check_first = caveat (geo/audience/crypto/fee) before joining
PLATFORMS=[
 {"name":"Vyro","tier":"join_now","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"$0.75-2.10/1k live Dec 2026; MrBeast cards $1/1k","fee_pct":0,
  "min_views":5000,"withdraw":"$10 help / $25 terms, Whop, 7-10d after campaign ends",
  "join_url":"https://vyro.com","note":"Reel platform. 18+, photo ID + Indian bank via Whop. Bio-code link cuts rate 25%. Locked campaigns pay $0."},
 {"name":"Content Rewards","tier":"join_now","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"median ~$1-1.50/1k","fee_pct":10,"min_views":None,
  "withdraw":"from $1 via Whop","join_url":"https://contentrewards.com",
  "note":"Already joined (My Mini Christmas, Modo Rips); source links still missing. Submit <=30 min after posting. ~2% campaigns pay India $0 - check brief."},
 {"name":"Whop Campaigns","tier":"join_now","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"per campaign via ContentRewards (Whop Clips moved to ContentRewards.com)","fee_pct":10,"min_views":None,
  "withdraw":"Whop payout to Indian bank (no UPI listed), $1 to Whop balance / ~$10 payout min","join_url":"https://contentrewards.com",
  "note":"IG Da7vYEQEtBY @theobsession. Whop = payout/KYC rail, campaigns live on ContentRewards; India is a Whop payout country, ~98% campaigns paid Indian views full rate Nov 2026, rest $0 - check brief geo. Already joined via Content Rewards, do not duplicate-join. 18+, ID+bank owner-only. TikTok leg n/a India."},
 {"name":"Musubi","tier":"join_now","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"per campaign, live median ~Rs40/1k Dec 2026","fee_pct":5,"min_views":None,
  "withdraw":"UPI from Rs10, <=48h","join_url":"https://musubiclip.com",
  "note":"India-first, no follower minimum, Reels+Shorts. Best first rupee payout."},
 {"name":"INDclipping","tier":"join_now","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"Rs30-100/1k","fee_pct":0,"min_views":5000,
  "withdraw":"UPI from Rs500, 24-48h","join_url":None,
  "note":"No clipper fee, bio-code verify, Reels+Shorts+FB. Some campaigns need short application."},
 {"name":"Ssemble Clip Rewards","tier":"join_now","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"~$0.35-4/1k own campaigns","fee_pct":0,"min_views":1000,
  "withdraw":"Stripe from $10, payable 5d after posting","join_url":None,
  "note":"Low 1k floor suits small channel. Editor free only first video/campaign; do not buy plan."},
 {"name":"Clipping.net","tier":"join_now","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"~$0.40-3/1k","fee_pct":0,"min_views":1000,
  "withdraw":"PayPal/USDT/USDC auto at cycle close","join_url":None,
  "note":"Discord sign-in, bio code. English campaigns may need 50%+ English audience."},
 {"name":"ClipConnect India","tier":"join_now","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"Rs10-100/1k","fee_pct":10,"min_views":None,
  "withdraw":"UPI from Rs500","join_url":None,"note":"KYC+UPI at signup (owner-only)."},
 {"name":"ClipGrow","tier":"join_now","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"fixed per approved edit","fee_pct":0,"min_views":0,
  "withdraw":"monthly UPI","join_url":None,
  "note":"They post on their pages - best no-audience option."},
 {"name":"Clipster","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"$0.10-4/1k, most $1","fee_pct":5,"min_views":None,
  "withdraw":"from $50, IMPS India","join_url":None,
  "note":"Rejects South-Asia-targeted clips: English/global only."},
 {"name":"Picsart Earn","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"base per post + bonuses","fee_pct":None,"min_views":0,
  "withdraw":"Stripe, 30d hold","join_url":None,"note":"Account 30+ days."},
 {"name":"IndClip","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"per campaign","fee_pct":10,"min_views":None,
  "withdraw":"manual bank/UPI","join_url":None,"note":"Shorts only."},
 {"name":"Clipadi","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"Rs20-80/1k example","fee_pct":None,"min_views":None,
  "withdraw":"UPI from Rs100","join_url":None,"note":"Verify live brief."},
 {"name":"Cluvi","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"Rs25 floor claimed","fee_pct":0,"min_views":None,
  "withdraw":"UPI","join_url":None,"note":"Ceiling claims unverified."},
 {"name":"ClipRaft","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"per campaign","fee_pct":None,"min_views":None,
  "withdraw":"UPI from Rs100","join_url":None,"note":"Verify live brief."},
 {"name":"Dashrize","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"per campaign","fee_pct":15,"min_views":None,
  "withdraw":"UPI","join_url":None,"note":"Highest fee; last priority."},
 {"name":"Rupees Clipping","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"per campaign","fee_pct":0,"min_views":None,
  "withdraw":"bank on settlement, TDS shown","join_url":None,"note":"Manual settlement."},
 {"name":"Cliptocash","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"per campaign","fee_pct":None,"min_views":None,
  "withdraw":"weekly Stripe/Whop","join_url":None,"note":"Verify India payout live."},
 {"name":"ClipFarm","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"$0.15-2/1k","fee_pct":None,"min_views":None,
  "withdraw":"per campaign","join_url":None,"note":"Low rates."},
 {"name":"viral.app","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"median $15/video + $1/1k","fee_pct":None,"min_views":None,
  "withdraw":"per job","join_url":None,"note":"Apply per job; check country on each."},
 {"name":"DareBay","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"per campaign","fee_pct":None,"min_views":0,
  "withdraw":"USDT TON","join_url":None,"note":"Crypto tax caution; owner decision."},
 {"name":"Promote.fun","tier":"check_first","join_fee":0,"india_pays":True,"kyc":"owner",
  "rate":"$0.50-3/1k","fee_pct":None,"min_views":None,
  "withdraw":"USDC Solana at campaign end","join_url":None,"note":"Crypto; owner decision."},
 {"name":"Clipip","tier":"check_first","join_fee":11,"india_pays":True,"kyc":"owner",
  "rate":"~Rs10/1k","fee_pct":None,"min_views":100,
  "withdraw":"UPI after budget, PAN KYC","join_url":None,
  "note":"Per-campaign fee + 500 followers + Trial Reels: skip until owner approves fee."},
]

def eligibility(p):
    if (p.get("join_fee") or 0)>0:
        return {"ok":False,"action":"skip_paid_join","why":"Never pay to join/apply."}
    if not p.get("india_pays"):
        return {"ok":False,"action":"skip_india_zero","why":"India views/payout not verified."}
    return {"ok":True,"action":"browser_join_owner_kyc" if p.get("kyc")=="owner" else "browser_join",
            "why":"Free + India payout; ID/UPI/bank steps are owner-only."}

def _score(p):
    s=50
    s+=20 if p["tier"]=="join_now" else 0
    s-= (p.get("fee_pct") or 0)
    mv=p.get("min_views")
    s+=15 if mv==0 else 10 if mv and mv<=1000 else 0 if mv and mv>=5000 else 5
    s+=10 if "UPI" in p["withdraw"] or "Rs10" in p["withdraw"] else 5
    return round(s)

def build_queue(joined=()):
    joined=set(joined or ())
    out=[]
    for p in PLATFORMS:
        if p["name"] in joined: continue
        e=eligibility(p)
        if not e["ok"]: continue
        out.append({"platform":p["name"],"score":_score(p),"tier":p["tier"],
          "rate":p["rate"],"withdraw":p["withdraw"],"join_url":p["join_url"],
          "next_step":e["action"],"note":p["note"]})
    return sorted(out,key=lambda x:-x["score"])

def decide_campaign(c,expected_views=8000):
    """Take/skip one live campaign. Below min_views floor pays $0 (Vyro rule:
    payment counts views above the floor)."""
    cs=campaign_score(c)
    floor=float(c.get("min_views") or 0)
    cpm=float(c.get("india_cpm",c.get("cpm") or 0) or 0)
    fee=float(c.get("fee_pct",10) or 0)
    payable=max(0.0,float(expected_views)-floor)
    ev=min(float(c.get("cap") or 200),payable/1000*cpm)*(1-fee/100)*0.8
    verdict="SKIP" if cs["hard_rejects"] or ev<=0 else ("TAKE" if cs["score"]>=60 else "MAYBE")
    return {"verdict":verdict,"score":cs["score"],"ev_usd":round(ev,2),
            "hard_rejects":cs["hard_rejects"],"reasons":cs["reasons"],
            "rule":"One post = one campaign once; submit inside window; #ad disclosure; brief tags/handles exact."}

def write_queue(path=None,joined=("Content Rewards","Whop Campaigns")):
    path=path or os.path.join(os.path.dirname(__file__),"campaign-join-queue.json")
    q=build_queue(joined)
    with open(path,"w") as f: json.dump({"joined":list(joined),"queue":q},f,indent=1)
    return path,q

if __name__=="__main__":
    import sys
    if len(sys.argv)>1 and sys.argv[1]=="queue":
        path,q=write_queue()
        print(path)
        for x in q: print(x["score"],x["platform"],"-",x["next_step"])
    else:
        print("usage: campaign_autoapply.py queue")
