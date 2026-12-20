import json, sys
spec = json.load(open("spec.json"))
qa = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else {}
KM = sys.argv[2] if len(sys.argv) > 2 else "0:00|0:12|0:26"
k0, k1, k2 = KM.split("|")
CAP = ("TL;DR: Big Tech can pay for AI data centers with outside investors and debt, then rent the buildings back.\n\n"
       "One-liner: \"Meta will rent its new AI campus from a company it owns just 20% of.\"\n\n"
       "Knowledge pearl: The Fed's Nov. 2026 report says Big Tech's leases that haven't started yet top $1 trillion, undiscounted.\n\n"
       "Educational only, not financial advice.\n\n"
       "Follow @bonusbraincell for one bonus braincell per scroll.\n\n"
       "#BBFollowTheMoney #AI #datacenters #bonds #explained")
YT_T = "How Big Tech pays for AI data centers (Meta's $27B deal)"
YT_D = f"""Big Tech can pay for AI data centers with outside investors and borrowed money, then rent the buildings back.

Meta's Hyperion campus in Louisiana (about $27 billion) is owned by a joint venture: funds managed by Blue Owl own 80%, Meta 20%, and part of Blue Owl's money was borrowed from bond investors such as PIMCO. Meta signed leases with a four-year initial term and options to extend, plus a capped residual value guarantee covering the first 16 years. The Fed says AI-related debt issuance topped $680 billion by October 2026, up from $130 billion in 2023, and reports on Dec. 17, 2026 (CNBC, TokenPost) said lenders are getting more selective, with data-center bond (ABS) spreads up from Q1.

Key moments
{k0} Meta won't own most of its AI campus
{k1} Who owns it: 80/20
{k2} The AI borrowing boom and who holds the debt

Sources:
- Meta, "Meta Announces Joint Venture with Funds Managed by Blue Owl Capital to Develop Hyperion Data Center" (Oct. 21, 2025): https://investor.atmeta.com/investor-news/press-release-details/2025/Meta-Announces-Joint-Venture-with-Funds-Managed-by-Blue-Owl-Capital-to-Develop-Hyperion-Data-Center/default.aspx
- Federal Reserve, Financial Stability Report (Nov. 2026), Box 2.2: https://www.federalreserve.gov/publications/2026-november-financial-stability-report-borrowing-by-businesses-and-households.htm
- CNBC, "Wall Street is growing wary of AI debt" (Dec. 17, 2026): https://www.cnbc.com/2026/12/17/ai-data-center-debt-financing-banks.html
- TokenPost, "Lenders Tighten Terms for AI Data Center Financing" (Dec. 17, 2026): https://www.tokenpost.com/news/business/77116
Figures as of Dec. 17-20, 2026.

Educational only, not financial advice.
More in this series: Follow the Money playlist on our channel.
Narration uses a synthetic (AI) voice. Graphics are original.
#shorts #AI #finance"""
TAGS = ["how big tech pays for ai data centers", "ai data center financing", "meta hyperion blue owl", "ai debt", "data center bonds",
        "joint venture explained", "ai bubble debt", "Follow the Money", "explained", "who holds ai debt"]
PIN = "Should the next one explain how a bond \"spread\" works, the number lenders just raised?"
rec = dict(spec["record"])
post = {
 "post_id": spec["post_id"], "candidate_id": "NEWS-20261220A", "slot_date": spec["slot_date"], "slot": "A", "mode": "CALENDAR",
 "title": spec["title"], "series": spec["series"], "lane": "news", "narrator": qa.get("narrator", "am_fenrir"), "look": "studio3d",
 "look_reason": "Business/finance deal with no geography: the ownership, debt and rent flows work best as physical objects (campus on an 80/20 joint-venture pedestal, bond certificates, rent coins, to-scale bars); S3D routing for money without a map.",
 "design_system": "studio3d", "workflow": "studio3d", "status": "ready_to_upload", "duration_s": qa.get("duration_s"),
 "caption_instagram": CAP, "caption_tiktok": CAP, "youtube_title": YT_T, "youtube_description": YT_D, "youtube_tags": TAGS,
 "pinned_comment": PIN, "is_ai_generated": True,
 "qa": {"qa_passed": bool(qa.get("pass_")), "qa_report": qa,
        "fact_check": {"verdict": "PASS", "rounds": 2, "claims_checked": 33, "swaps": 0,
                       "checker": "fresh general-purpose agent (WebFetch only); round 1 FAIL with 4 must-fix (Fed attribution of 'not just Big Tech's problem', 'this week' timing of spreads, 'built on borrowed money' overstatement, CNBC credit), all fixed; round 2 PASS"},
        "editorial_gate": "PASS (0 warnings)"},
 "record": rec, "platforms": {}, "vidiq_post_id": None,
 "package_folder": "Ready to Upload/2026-12-20_BB-20261220-051_how-big-tech-pays-for-ai-data-centers",
}
rec["render_review_status"] = "qa_passed" if qa.get("pass_") else "rendered"
json.dump(post, open("post.json", "w"), indent=1, ensure_ascii=False)
print(len(YT_T), "title chars")
