"""[SYNTHETIC SEED DATA] Fictional brands, followers, comments, and historical drafts.

All names, handles, comments, and interactions below are synthetic demo data
for UrbanThread (t-shirt startup) and BrewBox (coffee subscription creator).
"""

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Brand, Comment, Draft, Follower

BASE_TIME = datetime(2026, 10, 1, 10, 0, tzinfo=timezone.utc)

SYNTHETIC_BRANDS: list[dict[str, str]] = [
    {
        "id": "urbanthread",
        "name": "UrbanThread",
        "workspace_type": "startup",
        "tone": (
            "Warm, concise, transparent streetwear startup voice. Own sizing or shipping issues "
            "directly, offer free size exchanges before refunds or defensive disclaimers, never "
            "use stiff corporate boilerplate."
        ),
        "approval_mode": "manual",
    },
    {
        "id": "brewbox",
        "name": "BrewBox",
        "workspace_type": "creator",
        "tone": (
            "Friendly, knowledgeable specialty-coffee creator voice. Give actionable grind/brew "
            "tips, apologize promptly with replacement bags for stale roasts or shipping delays, "
            "and stay calm and brief with trolls."
        ),
        "approval_mode": "manual",
    },
]

SYNTHETIC_FOLLOWERS: dict[str, list[dict[str, str]]] = {
    "urbanthread": [
        {"id": "ut-ravi", "handle": "@ravi_sharma", "display_name": "Ravi"},
        {"id": "ut-priya", "handle": "@priyanair", "display_name": "Priya Nair"},
        {"id": "ut-liam", "handle": "@liamoc", "display_name": "Liam O'Connor"},
        {"id": "ut-aisha", "handle": "@aisha_k", "display_name": "Aisha Khan"},
        {"id": "ut-kenji", "handle": "@kenji_s", "display_name": "Kenji Sato"},
        {"id": "ut-sofia", "handle": "@sofiarossi", "display_name": "Sofia Rossi"},
        {"id": "ut-kabir", "handle": "@kabirmehta", "display_name": "Kabir Mehta"},
        {"id": "ut-maya", "handle": "@mayalin", "display_name": "Maya Lin"},
    ],
    "brewbox": [
        {"id": "bb-arjun", "handle": "@arjunbrews", "display_name": "Arjun Verma"},
        {"id": "bb-elena", "handle": "@elenapopov", "display_name": "Elena Popov"},
        {"id": "bb-dev", "handle": "@devpatel", "display_name": "Dev Patel"},
        {"id": "bb-chloe", "handle": "@chloemartin", "display_name": "Chloe Martin"},
        {"id": "bb-rohan", "handle": "@rohandas", "display_name": "Rohan Das"},
        {"id": "bb-hannah", "handle": "@hannahkim", "display_name": "Hannah Kim"},
        {"id": "bb-mateo", "handle": "@mateosilva", "display_name": "Mateo Silva"},
        {"id": "bb-ananya", "handle": "@ananya_iyer", "display_name": "Ananya Iyer"},
    ],
}


def _build_urbanthread_comments() -> list[dict[str, Any]]:
    """Generate 60 synthetic comments (50 historical decided, 10 new) for UrbanThread."""
    # Curated key story arcs + varied synthetic interactions across 6 weeks
    curated_decided: list[dict[str, Any]] = [
        {
            "follower_id": "ut-ravi",
            "platform": "instagram",
            "text": "Bought the Heavyweight Tee in size M and it runs way too small around the shoulders.",
            "days_offset": 5,
            "draft_text": "Per our size chart, all measurements are listed before checkout and shrinks vary by wash.",
            "decision": "rejected",
            "final_text": "Hey Ravi, sorry our M ran tight on you! DM us your order # and we'll ship a free L exchange today.",
            "follower_reaction": "positive",
        },
        {
            "follower_id": "ut-ravi",
            "platform": "instagram_dm",
            "text": "Got the size L exchange today—fits great now and the cotton feels super solid!",
            "days_offset": 11,
            "draft_text": "So glad the L fits right, Ravi! Thanks for giving us a shot to make it right.",
            "decision": "approved",
            "final_text": "So glad the L fits right, Ravi! Thanks for giving us a shot to make it right.",
            "follower_reaction": "positive",
        },
        {
            "follower_id": "ut-priya",
            "platform": "instagram",
            "text": "My order #UT412 has been stuck in transit for 6 days with no tracking update.",
            "days_offset": 12,
            "draft_text": "Hi Priya, courier hubs had a backlog this week—DMing you a priority tracking link and Rs 300 credit.",
            "decision": "approved",
            "final_text": "Hi Priya, courier hubs had a backlog this week—DMing you a priority tracking link and Rs 300 credit.",
            "follower_reaction": "positive",
        },
        {
            "follower_id": "ut-liam",
            "platform": "x",
            "text": "Why are your organic tees $38 when fast-fashion tees cost $12?",
            "days_offset": 14,
            "draft_text": "Fair question Liam! We use 260gsm organic combed cotton and fair-wage stitching—happy to share mill details.",
            "decision": "approved",
            "final_text": "Fair question Liam! We use 260gsm organic combed cotton and fair-wage stitching—happy to share mill details.",
            "follower_reaction": "positive",
        },
        {
            "follower_id": "ut-kabir",
            "platform": "x",
            "text": "Garbage overpriced merch, nobody buys this scam lol",
            "days_offset": 16,
            "draft_text": "Actually our customers love our quality and you clearly haven't even tried our shirts!",
            "decision": "rejected",
            "final_text": "No hard feelings, Kabir—always happy to answer any fabric or pricing questions if you're curious.",
            "follower_reaction": "neutral",
        },
        {
            "follower_id": "ut-aisha",
            "platform": "instagram",
            "text": "Wore the Sage Boxy Tee on a flight to Delhi—zero wrinkles and super breathable!",
            "days_offset": 18,
            "draft_text": "Love hearing that, Aisha! That 260gsm knit really holds up on travel days.",
            "decision": "approved",
            "final_text": "Love hearing that, Aisha! That 260gsm knit really holds up on travel days.",
            "follower_reaction": "positive",
        },
    ]

    templates = [
        ("ut-kenji", "instagram", "Does the Acid Wash Tee shrink after cold wash?", "Pre-shrunk cotton, Kenji! Cold wash + hang dry keeps the exact boxy drape.", "approved", "positive"),
        ("ut-sofia", "tiktok", "When are you restocking Olive Cargo Tees in XS?", "Olive XS drops next Friday at 6 PM—want us to DM you the early link, Sofia?", "approved", "positive"),
        ("ut-maya", "instagram", "Shipping to Singapore took 9 days last time, faster option?", "We added DHL Express to Singapore this month, Maya—3–4 business days now!", "edited", "positive"),
        ("ut-priya", "instagram_dm", "Received #UT412 finally—love the packaging and fit!", "Yay Priya! Enjoy the tee, and that Rs 300 credit stays active for your next drop.", "approved", "positive"),
        ("ut-liam", "x", "Do you offer bundle pricing if I grab 3 basic tees?", "Yes! Any 3 Essential Tees auto-apply 15% off at checkout, Liam.", "approved", "positive"),
        ("ut-aisha", "instagram", "Is size S true to size for a relaxed women's fit?", "Yes Aisha—S gives a relaxed drape, or XS for a closer shoulder fit.", "approved", "positive"),
        ("ut-kenji", "x", "Collar ribbing on the Black Tee stayed crisp after 10 washes.", "That heavyweight 1x1 rib collar is our favorite detail too, Kenji. Appreciate you!", "approved", "positive"),
        ("ut-sofia", "instagram", "Any student discount available?", "Not yet Sofia, though our 3-pack bundle saves 15% all year round.", "edited", "neutral"),
        ("ut-maya", "instagram_dm", "Can I swap my size L Charcoal Tee for M before it ships?", "Caught it before dispatch, Maya! Switched your order to size M.", "approved", "positive"),
        ("ut-kabir", "x", "Still waiting to see proof your cotton is actually organic.", "Happy to share our GOTS mill certificate—just sent the link over, Kabir.", "approved", "neutral"),
        ("ut-ravi", "instagram", "Do the hoodies follow the same sizing as the Heavyweight Tees?", "Good catch Ravi—hoodies fit true-to-size, unlike the slightly snug M tee batch from October.", "approved", "positive"),
    ]

    comments: list[dict[str, Any]] = []
    for idx, item in enumerate(curated_decided, start=1):
        comments.append(
            {
                "id": f"ut-c-{idx:03d}",
                "follower_id": item["follower_id"],
                "platform": item["platform"],
                "text": item["text"],
                "created_at": BASE_TIME + timedelta(days=item["days_offset"], hours=idx),
                "status": "decided",
                "historical_draft": {
                    "draft_text": item["draft_text"],
                    "decision": item["decision"],
                    "final_text": item["final_text"],
                    "follower_reaction": item["follower_reaction"],
                },
            }
        )

    # Fill up to 50 historical decided comments
    total_decided = 50
    for idx in range(len(curated_decided) + 1, total_decided + 1):
        tpl = templates[(idx - len(curated_decided) - 1) % len(templates)]
        cycle = (idx - 1) // len(templates)
        text = tpl[2] if cycle == 0 else f"{tpl[2]} (Batch #{cycle + 1} follow-up)"
        comments.append(
            {
                "id": f"ut-c-{idx:03d}",
                "follower_id": tpl[0],
                "platform": tpl[1],
                "text": text,
                "created_at": BASE_TIME + timedelta(days=18 + (idx // 2), hours=(idx % 12)),
                "status": "decided",
                "historical_draft": {
                    "draft_text": tpl[3],
                    "decision": tpl[4],
                    "final_text": tpl[3],
                    "follower_reaction": tpl[5],
                },
            }
        )

    # 10 fresh "new" comments (51..60), including Ravi's return!
    new_comments: list[tuple[str, str, str]] = [
        ("ut-ravi", "instagram", "Hey! Thinking of ordering the new Sand Crewneck Tee—should I grab M or size up to L?"),
        ("ut-priya", "instagram", "Just ordered the Cobalt Tee in M—hope sizing isn't tight like some batches!"),
        ("ut-liam", "x", "My order #UT890 says label created 4 days ago, any update?"),
        ("ut-aisha", "instagram", "Love the new drop colors! Are the boxy tees still 260gsm?"),
        ("ut-kenji", "tiktok", "Can you do free shipping to Tokyo on 2 tees or is there a minimum?"),
        ("ut-sofia", "instagram", "Your drop sold out in 20 minutes, when is the restock?"),
        ("ut-kabir", "x", "Bet these shrink into crop tops after one wash lol"),
        ("ut-maya", "instagram_dm", "Can I combine two orders #UT891 and #UT892 so they ship together?"),
        ("ut-ravi", "instagram_dm", "Also, do you have the Olive Heavyweight back in L?"),
        ("ut-priya", "instagram", "Which color hides coffee spills best haha, Charcoal or Espresso?"),
    ]
    for offset, (fid, plat, text) in enumerate(new_comments, start=1):
        idx = total_decided + offset
        comments.append(
            {
                "id": f"ut-c-{idx:03d}",
                "follower_id": fid,
                "platform": plat,
                "text": text,
                "created_at": BASE_TIME + timedelta(days=44 + offset, hours=2),
                "status": "new",
                "historical_draft": None,
            }
        )
    return comments


def _build_brewbox_comments() -> list[dict[str, Any]]:
    """Generate 60 synthetic comments (50 historical decided, 10 new) for BrewBox."""
    curated_decided: list[dict[str, Any]] = [
        {
            "follower_id": "bb-arjun",
            "platform": "instagram",
            "text": "My October Ethiopian single-origin bag arrived roasted 3 weeks ago instead of fresh.",
            "days_offset": 4,
            "draft_text": "3 weeks is still within normal shelf life and totally fine to drink.",
            "decision": "rejected",
            "final_text": "Arjun, that's on us—we aim for <5 days off-roast! Sending a fresh roasted bag tomorrow free.",
            "follower_reaction": "positive",
        },
        {
            "follower_id": "bb-arjun",
            "platform": "instagram_dm",
            "text": "Fresh Ethiopian bag landed today—blueberry aroma on V60 is unreal!",
            "days_offset": 9,
            "draft_text": "So glad it hit the spot, Arjun! 93C water + medium-fine grind makes those berries pop.",
            "decision": "approved",
            "final_text": "So glad it hit the spot, Arjun! 93C water + medium-fine grind makes those berries pop.",
            "follower_reaction": "positive",
        },
        {
            "follower_id": "bb-elena",
            "platform": "youtube",
            "text": "What grind setting works best for the Chikmagalur Honey roast in an AeroPress?",
            "days_offset": 11,
            "draft_text": "Try 16 clicks on a Comandante (medium-fine), 15g coffee to 230g water, 2:00 steep!",
            "decision": "approved",
            "final_text": "Try 16 clicks on a Comandante (medium-fine), 15g coffee to 230g water, 2:00 steep!",
            "follower_reaction": "positive",
        },
        {
            "follower_id": "bb-dev",
            "platform": "x",
            "text": "Is the creator tasting box $24 every two weeks or monthly?",
            "days_offset": 13,
            "draft_text": "You can toggle bi-weekly or monthly anytime in one click, Dev—$24 includes shipping!",
            "decision": "approved",
            "final_text": "You can toggle bi-weekly or monthly anytime in one click, Dev—$24 includes shipping!",
            "follower_reaction": "positive",
        },
        {
            "follower_id": "bb-rohan",
            "platform": "x",
            "text": "Instant coffee tastes the same and costs a tenth of this hipster nonsense.",
            "days_offset": 15,
            "draft_text": "If you actually knew anything about specialty coffee you wouldn't drink instant.",
            "decision": "rejected",
            "final_text": "Totally fair if quick convenience wins for you, Rohan—enjoy your morning cup!",
            "follower_reaction": "neutral",
        },
    ]

    templates = [
        ("bb-chloe", "instagram", "Can I pause my subscription while traveling for 3 weeks?", "Yep! Hit 'Skip Next Roast' in your portal anytime, Chloe.", "approved", "positive"),
        ("bb-hannah", "tiktok", "Loving the new Colombia Pink Bourbon—tastes like peach tea!", "Right?! Best lot of our autumn lineup, Hannah. Glad you're loving it!", "approved", "positive"),
        ("bb-mateo", "instagram", "Box #BB209 delayed at customs—any way to track?", "Checking with our courier partner now, Mateo—DMing you the live link.", "edited", "positive"),
        ("bb-ananya", "youtube", "Do you sell whole bean only or also espresso grind?", "Both! Pick Whole Bean or Espresso/Filter grind right on the bag page, Ananya.", "approved", "positive"),
        ("bb-elena", "instagram", "Tried your AeroPress recipe—sweetest cup I've brewed all month!", "Awesome to hear, Elena! Next drop has a washed Kenya lot you'll love too.", "approved", "positive"),
        ("bb-dev", "x", "Do gift subscriptions auto-renew?", "Nope—gift boxes stop automatically after the 3 or 6 months you pick.", "approved", "positive"),
        ("bb-hannah", "instagram", "Any decaf options coming soon?", "Swiss Water Decaf Colombia launches next Tuesday, Hannah!", "approved", "positive"),
        ("bb-mateo", "instagram_dm", "Replacement bag arrived fast, zero issues now.", "Thanks for your patience, Mateo! Happy brewing.", "approved", "positive"),
        ("bb-ananya", "instagram", "Price for a single 250g bag without subscription?", "$16 single bag or $13.50/bag on the creator subscription, Ananya.", "edited", "neutral"),
        ("bb-rohan", "x", "Still think $24 for beans is wild.", "All good Rohan—our direct-trade farm premiums are where most of it goes.", "approved", "neutral"),
    ]

    comments: list[dict[str, Any]] = []
    for idx, item in enumerate(curated_decided, start=1):
        comments.append(
            {
                "id": f"bb-c-{idx:03d}",
                "follower_id": item["follower_id"],
                "platform": item["platform"],
                "text": item["text"],
                "created_at": BASE_TIME + timedelta(days=item["days_offset"], hours=idx),
                "status": "decided",
                "historical_draft": {
                    "draft_text": item["draft_text"],
                    "decision": item["decision"],
                    "final_text": item["final_text"],
                    "follower_reaction": item["follower_reaction"],
                },
            }
        )

    total_decided = 50
    for idx in range(len(curated_decided) + 1, total_decided + 1):
        tpl = templates[(idx - len(curated_decided) - 1) % len(templates)]
        cycle = (idx - 1) // len(templates)
        text = tpl[2] if cycle == 0 else f"{tpl[2]} (Drop #{cycle + 1})"
        comments.append(
            {
                "id": f"bb-c-{idx:03d}",
                "follower_id": tpl[0],
                "platform": tpl[1],
                "text": text,
                "created_at": BASE_TIME + timedelta(days=17 + (idx // 2), hours=(idx % 12)),
                "status": "decided",
                "historical_draft": {
                    "draft_text": tpl[3],
                    "decision": tpl[4],
                    "final_text": tpl[3],
                    "follower_reaction": tpl[5],
                },
            }
        )

    new_comments: list[tuple[str, str, str]] = [
        ("bb-arjun", "instagram", "Hey! Thinking of trying the new Kenya AA lot—how fresh are the roast dates this week?"),
        ("bb-elena", "youtube", "Got the Colombia Pink Bourbon—should I grind finer for V60 compared to the Chikmagalur?"),
        ("bb-dev", "x", "My November box #BB774 has been stuck in dispatch for 4 days, what's going on?"),
        ("bb-chloe", "instagram", "Back from travel! Can I unpause my bi-weekly box before Thursday's roast?"),
        ("bb-hannah", "tiktok", "Is the Swiss Water Decaf good for milk drinks or better black?"),
        ("bb-mateo", "instagram", "Do you offer a 1kg bag discount for home espresso setups?"),
        ("bb-rohan", "x", "Bet your 'fresh roast' is just repackaged supermarket beans lol"),
        ("bb-ananya", "instagram_dm", "Can I switch my next box from Espresso grind to Whole Bean?"),
        ("bb-arjun", "instagram_dm", "Also, any tasting notes on the Guatemala Gesha micro-lot?"),
        ("bb-elena", "instagram", "Best water temperature for the Kenya AA pour-over?"),
    ]
    for offset, (fid, plat, text) in enumerate(new_comments, start=1):
        idx = total_decided + offset
        comments.append(
            {
                "id": f"bb-c-{idx:03d}",
                "follower_id": fid,
                "platform": plat,
                "text": text,
                "created_at": BASE_TIME + timedelta(days=44 + offset, hours=3),
                "status": "new",
                "historical_draft": None,
            }
        )
    return comments


def seed_synthetic_data(db: Session) -> dict[str, Any]:
    """Idempotently populate SQLite with synthetic brands, followers, comments, and historical drafts."""
    brand_builders = {
        "urbanthread": _build_urbanthread_comments,
        "brewbox": _build_brewbox_comments,
    }

    summary: dict[str, Any] = {"brands": 0, "followers": 0, "comments": 0, "historical_drafts": 0}

    for brand_data in SYNTHETIC_BRANDS:
        brand_id = brand_data["id"]
        brand = db.execute(select(Brand).where(Brand.id == brand_id)).scalar_one_or_none()
        if brand is None:
            brand = Brand(**brand_data)
            db.add(brand)
            summary["brands"] += 1
        else:
            brand.name = brand_data["name"]
            brand.workspace_type = brand_data["workspace_type"]
            brand.tone = brand_data["tone"]
            brand.approval_mode = brand_data["approval_mode"]

        for f_data in SYNTHETIC_FOLLOWERS[brand_id]:
            follower = db.execute(
                select(Follower).where(Follower.brand_id == brand_id, Follower.id == f_data["id"])
            ).scalar_one_or_none()
            if follower is None:
                db.add(Follower(brand_id=brand_id, **f_data))
                summary["followers"] += 1

        for c_data in brand_builders[brand_id]():
            comment = db.execute(
                select(Comment).where(Comment.brand_id == brand_id, Comment.id == c_data["id"])
            ).scalar_one_or_none()
            if comment is None:
                comment = Comment(
                    id=c_data["id"],
                    brand_id=brand_id,
                    follower_id=c_data["follower_id"],
                    platform=c_data["platform"],
                    text=c_data["text"],
                    created_at=c_data["created_at"],
                    status=c_data["status"],
                )
                db.add(comment)
                summary["comments"] += 1

            hist = c_data["historical_draft"]
            if hist is not None:
                existing_draft = db.execute(
                    select(Draft).where(Draft.brand_id == brand_id, Draft.comment_id == c_data["id"])
                ).first()
                if existing_draft is None:
                    db.add(
                        Draft(
                            comment_id=c_data["id"],
                            brand_id=brand_id,
                            draft_text=hist["draft_text"],
                            used_memory=False,
                            memories_used=[],
                            model="synthetic-seed",
                            created_at=c_data["created_at"] + timedelta(minutes=5),
                            decision=hist["decision"],
                            final_text=hist["final_text"],
                            follower_reaction=hist["follower_reaction"],
                            decided_at=c_data["created_at"] + timedelta(minutes=15),
                        )
                    )
                    summary["historical_drafts"] += 1

    db.commit()
    return summary
