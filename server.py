"""
Julian — local demo server.

Simulates the full pipeline:
  1. Mock LinkedIn + Outlook posts are fetched
  2. Posts are grouped by topic
  3. Each group is summarised into one independent feed card
  4. Cards are served as paginated JSON to the frontend

Run: python server.py
Then open: http://localhost:3000
"""

from flask import Flask, jsonify, send_file, request
from datetime import datetime, timezone, timedelta
import random

app = Flask(__name__)

# ── Mock raw social content ──────────────────────────────────────────────────

RAW_POSTS = [
    # AI & Automation
    {
        "source": "LinkedIn",
        "author": "Maya Patel",
        "topic_key": "ai-automation",
        "text": "Just shipped our internal AI triage tool. Cut support ticket resolution time by 40%. The real unlock was fine-tuning on our own ticket history rather than relying on a generic model.",
    },
    {
        "source": "LinkedIn",
        "author": "Carlos Mendes",
        "topic_key": "ai-automation",
        "text": "Agents are finally crossing from demos to production. The pattern I keep seeing: narrow scope + human-in-the-loop on exceptions. Don't try to automate everything at once.",
    },
    {
        "source": "Outlook",
        "author": "TechCrunch Newsletter",
        "topic_key": "ai-automation",
        "text": "OpenAI, Anthropic, and Google DeepMind each released new agentic capabilities this week. Enterprise adoption is accelerating, with the Fortune 500 leading deployment curves.",
    },
    # Venture Capital
    {
        "source": "LinkedIn",
        "author": "Priya Nair",
        "topic_key": "venture-capital",
        "text": "Q1 venture funding was down 18% YoY but seed rounds held firm. Investors are being cautious at Series B+ while doubling down on early bets.",
    },
    {
        "source": "LinkedIn",
        "author": "David Thornton",
        "topic_key": "venture-capital",
        "text": "Dry powder is still sitting at record highs. The capital is there — LPs just want to see more proof of revenue durability before the next wave of deployments.",
    },
    {
        "source": "Outlook",
        "author": "Pitchbook Weekly",
        "topic_key": "venture-capital",
        "text": "Climate tech and defense tech are the two categories bucking the broader correction. Both sectors saw double-digit funding increases in Q1.",
    },
    # Remote Work
    {
        "source": "LinkedIn",
        "author": "Sofia Andersen",
        "topic_key": "remote-work",
        "text": "RTO mandates are creating talent flight, not productivity gains. Three engineers on my team left after the 4-day office policy was announced. The data doesn't support these mandates.",
    },
    {
        "source": "LinkedIn",
        "author": "James Okafor",
        "topic_key": "remote-work",
        "text": "Hybrid isn't the compromise people think it is — it creates two tiers of employees. Either you're serious about distributed or you're serious about in-person. Halfways breed resentment.",
    },
    # Product Strategy
    {
        "source": "LinkedIn",
        "author": "Rachel Kim",
        "topic_key": "product-strategy",
        "text": "We killed our most-requested feature last month. Turns out 80% of the requests came from 3% of users — our loudest churned segment, not our ideal customers.",
    },
    {
        "source": "LinkedIn",
        "author": "Tom Vasquez",
        "topic_key": "product-strategy",
        "text": "The best product insight I got this quarter came from watching someone struggle to use our onboarding — not from survey data. Stop sending forms. Start watching sessions.",
    },
    {
        "source": "Outlook",
        "author": "Lenny's Newsletter",
        "topic_key": "product-strategy",
        "text": "New research from Reforge: the top predictor of retention at 6 months is whether users hit their 'aha moment' within the first 3 sessions. Activation velocity matters more than we thought.",
    },
    # Climate Tech
    {
        "source": "LinkedIn",
        "author": "Nina Schultz",
        "topic_key": "climate-tech",
        "text": "Solid-state batteries just crossed the 500 Wh/kg threshold in a lab setting. Commercial viability is 3-5 years out, but this is a real milestone for EVs and grid storage.",
    },
    {
        "source": "Outlook",
        "author": "Bloomberg Green",
        "topic_key": "climate-tech",
        "text": "US solar installations hit a new quarterly record. Residential adoption is outpacing grid infrastructure upgrades — a looming bottleneck that regulators are only starting to address.",
    },
    # Developer Tools
    {
        "source": "LinkedIn",
        "author": "Arjun Mehta",
        "topic_key": "developer-tools",
        "text": "AI coding assistants have shifted from autocomplete to reasoning partners. The engineers seeing the biggest productivity gains are the ones who treat the model like a junior collaborator, not a search engine.",
    },
    {
        "source": "LinkedIn",
        "author": "Lena Fischer",
        "topic_key": "developer-tools",
        "text": "Local-first architecture is having its moment. With edge runtimes maturing and sync engines like Electric SQL going stable, building offline-capable apps is no longer an advanced use case.",
    },
    {
        "source": "Outlook",
        "author": "The Pragmatic Engineer",
        "topic_key": "developer-tools",
        "text": "Stack Overflow's annual survey data shows Rust holding its 'most loved' title for the ninth straight year, while TypeScript adoption in enterprise now rivals Java.",
    },
    # Leadership
    {
        "source": "LinkedIn",
        "author": "Michelle Torres",
        "topic_key": "leadership",
        "text": "The best 1:1 I ever had was the one where I said nothing for the first five minutes. The silence made space for my report to surface something she'd been holding for weeks.",
    },
    {
        "source": "LinkedIn",
        "author": "Derek Osei",
        "topic_key": "leadership",
        "text": "Manager effectiveness isn't measured in meetings attended — it's measured in decisions unblocked per week. Track that instead.",
    },
    # Future of Work
    {
        "source": "LinkedIn",
        "author": "Ingrid Larsson",
        "topic_key": "future-of-work",
        "text": "The four-day workweek pilots keep producing the same result: output stays flat or improves, attrition drops. At some point this stops being a pilot and starts being the obvious default.",
    },
    {
        "source": "Outlook",
        "author": "HBR Weekly",
        "topic_key": "future-of-work",
        "text": "New McKinsey research estimates that 30% of current work hours could be automated by 2030. The key differentiator for workers will be the ability to collaborate with AI systems, not compete with them.",
    },
    # Healthcare Tech
    {
        "source": "LinkedIn",
        "author": "Dr. Amara Diallo",
        "topic_key": "healthcare-tech",
        "text": "FDA just cleared our diagnostic model for clinical use. Two years of regulatory work. The model outperforms radiologists on early-stage detection in our validation set — excited to see real-world impact.",
    },
    {
        "source": "Outlook",
        "author": "STAT News",
        "topic_key": "healthcare-tech",
        "text": "Ambient AI documentation tools are cutting physician admin time by 2-3 hours per day in early deployments. Burnout reduction may end up being AI's most important healthcare contribution in the near term.",
    },
]

# ── Action recommendations per topic ─────────────────────────────────────────

ACTIONS = {
    "ai-automation": [
        {
            "id": "ai-auto-reply",
            "type": "reply",
            "platform": "LinkedIn",
            "target": "Carlos Mendes",
            "label": "Reply to Carlos Mendes",
            "reason": "His take on narrow-scope agents aligns with your focus area.",
            "draft": "Completely agree — scoped automation with human escalation paths is where real ROI shows up. The temptation to automate everything at once is real, but the wins come from boring, repeatable tasks first.",
        },
        {
            "id": "ai-auto-share",
            "type": "share",
            "platform": "LinkedIn",
            "target": None,
            "label": "Share to your network",
            "reason": "AI agent deployment is a high-signal topic for your audience right now.",
            "draft": "Agents are crossing from demos to production. The pattern that works: narrow scope, fine-tuned on your own data, humans in the loop for exceptions. Watching this closely.",
        },
    ],
    "venture-capital": [
        {
            "id": "vc-connect",
            "type": "connect",
            "platform": "LinkedIn",
            "target": "Priya Nair",
            "label": "Connect with Priya Nair",
            "reason": "She posts sharp takes on early-stage markets — relevant to your work.",
            "draft": "Hi Priya — your read on seed vs Series B dynamics this quarter resonated. Would love to stay connected.",
        },
        {
            "id": "vc-reply",
            "type": "reply",
            "platform": "LinkedIn",
            "target": "David Thornton",
            "label": "Reply to David Thornton",
            "reason": "His point on dry powder deployment resonates with current market context.",
            "draft": "The gap between available capital and deployment appetite is historically wide right now. Curious whether you're seeing LP pressure on the timeline side.",
        },
    ],
    "remote-work": [
        {
            "id": "remote-reply",
            "type": "reply",
            "platform": "LinkedIn",
            "target": "Sofia Andersen",
            "label": "Reply to Sofia Andersen",
            "reason": "Her data on talent flight from RTO mandates is worth amplifying.",
            "draft": "The talent flight data keeps coming in and it's consistently one-sided. The orgs winning on this are the ones who made the call explicitly — either committed distributed or committed in-person — rather than defaulting to hybrid as a compromise.",
        },
    ],
    "product-strategy": [
        {
            "id": "product-share",
            "type": "share",
            "platform": "LinkedIn",
            "target": None,
            "label": "Share to your network",
            "reason": "The activation velocity research is highly actionable for product teams.",
            "draft": "New Reforge data: reaching the 'aha moment' in the first 3 sessions predicts 6-month retention better than any individual feature. Activation velocity — not feature depth — is the lever most product teams are underinvesting in.",
        },
        {
            "id": "product-reply",
            "type": "reply",
            "platform": "LinkedIn",
            "target": "Rachel Kim",
            "label": "Reply to Rachel Kim",
            "reason": "Killing the most-requested feature is a counterintuitive but important lesson.",
            "draft": "This is one of the hardest calls in product — the loudest voices in your inbox often aren't your best customers. Segmenting feedback by retention cohort before prioritising is underrated.",
        },
    ],
    "climate-tech": [
        {
            "id": "climate-connect",
            "type": "connect",
            "platform": "LinkedIn",
            "target": "Nina Schultz",
            "label": "Connect with Nina Schultz",
            "reason": "She's tracking battery tech milestones closely — useful signal for your feed.",
            "draft": "Hi Nina — your update on solid-state battery progress was the clearest summary I've seen on the 500 Wh/kg milestone. Would love to follow your work.",
        },
    ],
    "developer-tools": [
        {
            "id": "devtools-reply",
            "type": "reply",
            "platform": "LinkedIn",
            "target": "Arjun Mehta",
            "label": "Reply to Arjun Mehta",
            "reason": "The 'reasoning partner vs search engine' framing is worth engaging with.",
            "draft": "The mental model shift from 'lookup tool' to 'reasoning collaborator' is exactly right. The engineers getting the most out of it are the ones spending time on prompt structure and context framing, not just autocomplete.",
        },
    ],
    "leadership": [
        {
            "id": "leadership-share",
            "type": "share",
            "platform": "LinkedIn",
            "target": None,
            "label": "Share to your network",
            "reason": "The 'decisions unblocked per week' framing is a strong leadership insight.",
            "draft": "The best management metric I've heard recently: decisions unblocked per week. Not meetings attended, not reports reviewed. How many times did you remove a blocker that let someone move forward?",
        },
    ],
    "future-of-work": [
        {
            "id": "fow-reply",
            "type": "reply",
            "platform": "LinkedIn",
            "target": "Ingrid Larsson",
            "label": "Reply to Ingrid Larsson",
            "reason": "The four-day workweek data keeps compounding — worth engaging publicly.",
            "draft": "Every pilot cohort keeps returning the same result. At some point 'we need more data' becomes a stalling position rather than a genuine epistemological stance.",
        },
    ],
    "healthcare-tech": [
        {
            "id": "health-connect",
            "type": "connect",
            "platform": "LinkedIn",
            "target": "Dr. Amara Diallo",
            "label": "Connect with Dr. Amara Diallo",
            "reason": "FDA-cleared diagnostic AI is rare — her work is worth tracking.",
            "draft": "Hi Dr. Diallo — congratulations on the FDA clearance. The validation results you described are a meaningful bar to clear. Would love to follow your work as it moves into clinical use.",
        },
    ],
}

# ── Social media raw posts ────────────────────────────────────────────────────

SOCIAL_RAW_POSTS = [
    # Creator Economy
    {
        "source": "Instagram",
        "author": "@techwithalex",
        "topic_key": "creator-economy",
        "text": "Just hit 100k followers and the brand deal inquiries tripled overnight. The creator economy is real — but so is the gatekeeping. Most deals go to 500k+ unless you have a very specific niche.",
    },
    {
        "source": "X",
        "author": "@creativefutures",
        "topic_key": "creator-economy",
        "text": "The creator middle class is finally emerging. $5-50k/month from a combination of subscriptions, brand deals, and digital products. This is the cohort that will define content for the next decade.",
    },
    {
        "source": "Facebook",
        "author": "Creator Economy Forum",
        "topic_key": "creator-economy",
        "text": "Facebook's creator monetization tools are closing the gap with YouTube. Stars, subscriptions, and in-stream ads now combine for meaningful revenue for mid-tier creators.",
    },
    # Platform Algorithm Shifts
    {
        "source": "Instagram",
        "author": "@growthstudio",
        "topic_key": "platform-algorithms",
        "text": "Instagram's latest algo update is heavily favoring Reels over static posts. Reach on static dropped 40% for most accounts this month. Adapt or get buried.",
    },
    {
        "source": "X",
        "author": "@algowatcher",
        "topic_key": "platform-algorithms",
        "text": "X's recommendation algorithm now weighs Premium subscribers 4x more heavily in reply rankings. Organic reach for non-subscribers has quietly dropped 30% since Q3.",
    },
    {
        "source": "Facebook",
        "author": "Digital Marketing Pulse",
        "topic_key": "platform-algorithms",
        "text": "Meta's unified ad algorithm across Facebook and Instagram is showing a 15-25% efficiency gain for advertisers running cross-platform campaigns vs. single-platform.",
    },
    # Short-form Video
    {
        "source": "Instagram",
        "author": "@reelstrategy",
        "topic_key": "short-form-video",
        "text": "Reels under 15 seconds are getting 3x the reach of 60-second ones right now. Counter-intuitive — but the completion rate signal is everything in the algo.",
    },
    {
        "source": "X",
        "author": "@videofirst_media",
        "topic_key": "short-form-video",
        "text": "Video posts on X now get 10x more impressions than text posts on average. The platform is quietly becoming a short-form video destination, not just a text feed.",
    },
    # Social Commerce
    {
        "source": "Instagram",
        "author": "@shopnative",
        "topic_key": "social-commerce",
        "text": "Instagram checkout is finally converting. Brands running native checkout vs link-in-bio are seeing 2-3x conversion rate improvements. Friction removal works.",
    },
    {
        "source": "Facebook",
        "author": "Commerce Insider",
        "topic_key": "social-commerce",
        "text": "Facebook Shops GMV hit a new all-time high in Q1. The combination of Groups + Marketplace + Shops is creating a closed-loop social commerce ecosystem that's hard to replicate.",
    },
    # Community Building
    {
        "source": "Facebook",
        "author": "Community Builders Network",
        "topic_key": "community-building",
        "text": "Facebook Groups with daily prompts see 4x engagement vs passive groups. The community managers who win are the ones who show up every day — not the ones with the best tools.",
    },
    {
        "source": "Instagram",
        "author": "@communitycraft",
        "topic_key": "community-building",
        "text": "Close Friends lists are becoming micro-community tools. Creators using them for exclusive content report 60-70% open rates vs 5-10% for main feed posts.",
    },
]

SOCIAL_TOPIC_LABELS = {
    "creator-economy":    "Creator Economy",
    "platform-algorithms": "Platform Algorithm Shifts",
    "short-form-video":   "Short-Form Video",
    "social-commerce":    "Social Commerce",
    "community-building": "Community Building",
}

SOCIAL_SUMMARIES = {
    "creator-economy": (
        "The creator middle class is taking shape — independent creators combining subscriptions, "
        "brand deals, and digital products are finding sustainable $5-50k/month business models. "
        "Facebook's creator monetization is narrowing the gap with YouTube, while brand deal access "
        "remains largely gated behind the 500k follower threshold for generalist accounts."
    ),
    "platform-algorithms": (
        "All three major platforms adjusted their algorithms this cycle in favor of paid users and "
        "video content. Instagram reach on static posts dropped 40% following a Reels-first update, "
        "X is weighting Premium subscriber replies 4x higher, and Meta's cross-platform ad algorithm "
        "is delivering 15-25% efficiency gains for advertisers running unified campaigns."
    ),
    "short-form-video": (
        "Short-form video is dominating reach across every platform. Instagram Reels under 15 seconds "
        "outperform 60-second videos by 3x due to completion rate signals, while video posts on X "
        "generate 10x the impressions of text. Content strategy that ignores video is leaving the "
        "majority of its potential reach untapped."
    ),
    "social-commerce": (
        "Native social commerce is converting at measurable multiples over link-based flows. "
        "Instagram's native checkout delivers 2-3x conversion rate improvements for brands vs. "
        "link-in-bio, while Facebook Shops hit a GMV record in Q1 — reinforcing that reducing "
        "friction between discovery and purchase is the most reliable lever in social retail."
    ),
    "community-building": (
        "The highest-performing social communities share one pattern: daily presence by managers, "
        "not passive group structure. Facebook Groups with daily prompts show 4x engagement vs. "
        "passive counterparts. On Instagram, Close Friends lists are evolving into micro-community "
        "tools with 60-70% open rates — far outpacing main feed distribution."
    ),
}

SOCIAL_ACTIONS = {
    "creator-economy": [
        {
            "id": "creator-post-x",
            "type": "post",
            "platform": "X",
            "target": None,
            "label": "Post on X",
            "reason": "Creator economy momentum is a high-signal topic for your audience right now.",
            "draft": "The creator middle class is real now. Subscriptions + brand deals + digital products — not relying on any single one. The $5-50k/month range is becoming a scalable model, not a lucky outcome.",
        },
        {
            "id": "creator-reply-ig",
            "type": "reply",
            "platform": "Instagram",
            "target": "@techwithalex",
            "label": "Reply to @techwithalex",
            "reason": "The niche vs. scale tension in creator deals is worth engaging with publicly.",
            "draft": "The gatekeeping at sub-500k is real but the niche play is increasingly the better long-term bet. Depth over breadth for brand relationships that actually last.",
        },
    ],
    "platform-algorithms": [
        {
            "id": "algo-repost-x",
            "type": "repost",
            "platform": "X",
            "target": "@algowatcher",
            "label": "Repost @algowatcher",
            "reason": "The Premium subscriber weighting data is high-signal for your followers.",
            "draft": None,
        },
        {
            "id": "algo-post-instagram",
            "type": "post",
            "platform": "Instagram",
            "target": None,
            "label": "Post a Reel about this",
            "reason": "Commenting on algo shifts via the platform itself makes the point vividly.",
            "draft": "Static reach is down 40% this month. If you're not adapting your content mix toward Reels, the algorithm is quietly burying you. Not a prediction — it's already happening.",
        },
    ],
    "short-form-video": [
        {
            "id": "video-reel",
            "type": "story",
            "platform": "Instagram",
            "target": None,
            "label": "Post a Reel (under 15s)",
            "reason": "Sub-15s Reels are getting 3x reach right now — ideal timing to publish.",
            "draft": "Short-form isn't just a format — it's the algorithm's native language. Under 15 seconds, strong hook, high completion rate. Adapt the message to the medium.",
        },
    ],
    "social-commerce": [
        {
            "id": "commerce-post-fb",
            "type": "post",
            "platform": "Facebook",
            "target": None,
            "label": "Post to Facebook",
            "reason": "Social commerce growth is directly relevant to your business network.",
            "draft": "Native checkout is closing the gap between social discovery and purchase. Brands still routing through link-in-bio are leaving measurable conversion on the table.",
        },
        {
            "id": "commerce-follow-ig",
            "type": "follow",
            "platform": "Instagram",
            "target": "@shopnative",
            "label": "Follow @shopnative",
            "reason": "They're consistently first with native commerce data — worth tracking.",
            "draft": None,
        },
    ],
    "community-building": [
        {
            "id": "community-reply-fb",
            "type": "reply",
            "platform": "Facebook",
            "target": "Community Builders Network",
            "label": "Reply in Community Builders Network",
            "reason": "Daily presence as the core community mechanic is worth reinforcing.",
            "draft": "The daily prompt pattern is the most underrated thing in community building. It's not about the platform — it's about the ritual. Show up with a question every morning and the community starts showing up for each other.",
        },
    ],
}

# ── Pipeline: group → summarise ──────────────────────────────────────────────

TOPIC_LABELS = {
    "ai-automation":    "AI & Automation",
    "venture-capital":  "Venture Capital",
    "remote-work":      "Remote Work & Culture",
    "product-strategy": "Product Strategy",
    "climate-tech":     "Climate Tech",
    "developer-tools":  "Developer Tools",
    "leadership":       "Leadership",
    "future-of-work":   "Future of Work",
    "healthcare-tech":  "Healthcare Tech",
}

SUMMARIES = {
    "ai-automation": (
        "AI agents are crossing from proof-of-concept into production, with enterprises "
        "reporting 30–40% efficiency gains in narrow, well-scoped deployments. The winning "
        "pattern is fine-tuning on proprietary data and keeping humans in the loop for edge "
        "cases — not end-to-end automation. OpenAI, Anthropic, and Google DeepMind all "
        "released new agentic capabilities this week, accelerating adoption across the Fortune 500."
    ),
    "venture-capital": (
        "Q1 venture funding contracted 18% year-over-year at growth stages, but seed activity "
        "held steady as investors bet on early-stage durability. Record levels of dry powder "
        "remain undeployed — LPs are demanding proof of revenue resilience before the next "
        "deployment wave. Climate tech and defense tech are the standout exceptions, both posting "
        "double-digit funding increases against the broader pullback."
    ),
    "remote-work": (
        "Return-to-office mandates are producing talent flight, not the productivity gains "
        "executives anticipated. Engineers and senior ICs are disproportionately leaving after "
        "in-office requirements are enforced. Industry observers argue the root issue is "
        "structural: hybrid models often create two-tier workforces, and companies need to "
        "commit clearly to one model or the other to avoid compounding resentment."
    ),
    "product-strategy": (
        "High-performing product teams are learning to ignore their loudest users. Killing "
        "the most-requested feature can increase retention when those requests come from a "
        "churned minority rather than core customers. New Reforge research reinforces that "
        "activation velocity — reaching the 'aha moment' within three sessions — is the "
        "strongest predictor of six-month retention, outweighing any single feature investment."
    ),
    "climate-tech": (
        "Solid-state batteries crossed the 500 Wh/kg threshold in a lab setting this week, "
        "a milestone that puts commercial EV and grid-storage applications 3–5 years closer. "
        "Meanwhile, US solar installations hit a new quarterly record, though residential "
        "adoption is now outpacing grid infrastructure upgrades — a bottleneck that "
        "regulators are only beginning to address."
    ),
    "developer-tools": (
        "The most productive engineering teams are treating AI coding assistants as reasoning "
        "partners rather than autocomplete engines, with pair-programming workflows unlocking "
        "the largest measured gains. Local-first architecture is also gaining serious traction "
        "as edge runtimes mature. Stack Overflow's annual survey shows TypeScript adoption in "
        "enterprise now rivals Java, while Rust claims its ninth consecutive 'most loved' title."
    ),
    "leadership": (
        "The most effective managers this quarter are being measured less on meetings run and "
        "more on decisions unblocked per week — a framing shift that's surfacing hidden "
        "organizational debt. Practitioners are also rediscovering the value of silence in "
        "1:1s: intentional pauses give reports space to surface concerns they'd otherwise "
        "hold back, improving signal quality for managers."
    ),
    "future-of-work": (
        "Four-day workweek pilots continue to show output parity or improvement alongside "
        "significant attrition drops, building a case for broader adoption. New McKinsey "
        "research estimates 30% of current work hours could be automated by 2030, with "
        "the key differentiator for workers being the ability to collaborate with AI systems — "
        "not compete with them."
    ),
    "healthcare-tech": (
        "AI diagnostic tools are reaching clinical deployment, with one FDA-cleared model "
        "outperforming radiologists on early-stage detection in validation. Separately, ambient "
        "AI documentation tools are cutting physician administrative time by 2–3 hours per day "
        "in early rollouts — emerging as one of AI's most immediately impactful healthcare "
        "contributions by addressing clinician burnout directly."
    ),
}


# ── Events raw posts ──────────────────────────────────────────────────────────

EVENTS_RAW_POSTS = [
    # AI & Tech Summits
    {
        "source": "LinkedIn",
        "author": "TechConf Official",
        "topic_key": "tech-summits",
        "text": "AI Summit NYC is back May 14-15. Two days of keynotes, workshops, and demos from the teams building the next generation of enterprise AI. Early-bird ends Friday.",
    },
    {
        "source": "Facebook",
        "author": "Cornell Tech Events",
        "topic_key": "tech-summits",
        "text": "Cornell Tech Open House — May 22nd, Roosevelt Island campus. Graduate research demos, faculty presentations, and industry partnership announcements. Registration open now.",
    },
    {
        "source": "Outlook",
        "author": "Events Calendar",
        "topic_key": "tech-summits",
        "text": "You're invited: Google I/O 2026 watch party hosted by the NYC Developer Collective, May 20th. Streaming live with live commentary, food, and Q&A.",
    },
    # Networking & Meetups
    {
        "source": "Facebook",
        "author": "NYC Tech Founders",
        "topic_key": "networking-events",
        "text": "Founders & Funders Mixer — April 25th at Loft @ 600 Madison. 150 founders, 30 investors, open bar. RSVP closes Thursday. No pitch decks, just conversations.",
    },
    {
        "source": "LinkedIn",
        "author": "Women in Tech NYC",
        "topic_key": "networking-events",
        "text": "Women in AI Leadership Dinner — May 1st. Hosted by 2 VPs from Google DeepMind and a partner at a16z. Limited to 40 attendees. Apply by April 26.",
    },
    # Hackathons
    {
        "source": "LinkedIn",
        "author": "Hack@Cornell",
        "topic_key": "hackathons",
        "text": "BigRed//Hacks 2026 — May 3-4, Cornell Ithaca campus. 36 hours, $10k in prizes, sponsored by Jane Street, Citadel, and AWS. Applications close April 28.",
    },
    {
        "source": "Facebook",
        "author": "MLH Official",
        "topic_key": "hackathons",
        "text": "HackMIT 2026 applications are open. 1,000 hackers, 24 hours, $50k+ in prizes. New this year: dedicated AI/Agents track with mentors from Anthropic and OpenAI.",
    },
]

EVENTS_TOPIC_LABELS = {
    "tech-summits":      "AI & Tech Summits",
    "networking-events": "Networking & Mixers",
    "hackathons":        "Hackathons",
}

EVENTS_SUMMARIES = {
    "tech-summits": (
        "Several major AI events are converging in May. AI Summit NYC runs May 14-15 with a focus "
        "on enterprise deployments, Cornell Tech's Open House lands May 22nd on Roosevelt Island, "
        "and a Google I/O watch party is set for May 20th via the NYC Developer Collective. "
        "Early registration is still open for all three."
    ),
    "networking-events": (
        "Two high-signal networking events are coming up in the next two weeks. The Founders & Funders "
        "Mixer on April 25th brings 150 founders and 30 investors to Midtown — no pitch decks, "
        "conversations only. The Women in AI Leadership Dinner on May 1st is capped at 40 attendees "
        "with speakers from Google DeepMind and a16z — application closes April 26."
    ),
    "hackathons": (
        "Two major hackathons are open for applications this month. BigRed//Hacks 2026 runs May 3-4 "
        "at Cornell Ithaca with $10k in prizes and sponsors including Jane Street and AWS — "
        "applications close April 28. HackMIT 2026 is also accepting applications, featuring a new "
        "AI/Agents track with mentors from Anthropic and OpenAI alongside $50k+ in prizes."
    ),
}

EVENTS_ACTIONS = {
    "tech-summits": [
        {
            "id": "summit-rsvp-linkedin",
            "type": "post",
            "platform": "LinkedIn",
            "target": None,
            "label": "Post about attending AI Summit NYC",
            "reason": "Announcing attendance signals active involvement in the AI community.",
            "draft": "Looking forward to AI Summit NYC on May 14-15. Planning to focus on the enterprise agent deployment sessions — happy to connect with anyone else who'll be there.",
        },
    ],
    "networking-events": [
        {
            "id": "mixer-rsvp-fb",
            "type": "reply",
            "platform": "Facebook",
            "target": "NYC Tech Founders",
            "label": "RSVP to Founders & Funders Mixer",
            "reason": "RSVP deadline is Thursday — high-signal event worth attending.",
            "draft": "Planning to attend — looking forward to the conversations.",
        },
        {
            "id": "women-ai-apply",
            "type": "message",
            "platform": "LinkedIn",
            "target": "Women in Tech NYC",
            "label": "Apply to Women in AI Leadership Dinner",
            "reason": "Application closes April 26 — capped at 40 attendees.",
            "draft": "Hi — I'd love to apply for the Women in AI Leadership Dinner on May 1st. I work at the intersection of AI and product, and would value the conversation with the speakers from DeepMind and a16z.",
        },
    ],
    "hackathons": [
        {
            "id": "bighacks-apply",
            "type": "post",
            "platform": "LinkedIn",
            "target": None,
            "label": "Share BigRed//Hacks with your network",
            "reason": "Applications close April 28 — worth amplifying to your network.",
            "draft": "BigRed//Hacks 2026 at Cornell is accepting applications through April 28. $10k in prizes, Jane Street + AWS as sponsors, 36-hour format. If you're a student — apply.",
        },
    ],
}

# ── Academic raw posts ─────────────────────────────────────────────────────────

ACADEMIC_RAW_POSTS = [
    # Assignments Due
    {
        "source": "Canvas",
        "author": "CS 4820: Algorithm Design",
        "topic_key": "assignments-due",
        "text": "Problem Set 5 posted — due April 22 at 11:59 PM. Covers network flow, bipartite matching, and NP-completeness reductions. Submit as a single PDF to Gradescope. Office hours this week: Tue 2–4 PM, Thu 3–5 PM (Gates 416).",
    },
    {
        "source": "Canvas",
        "author": "INFO 3300: Data-Driven Web Applications",
        "topic_key": "assignments-due",
        "text": "Project Milestone 2 due April 24. Deliver your interactive D3.js visualization with a 500-word design rationale. Peer reviews open April 24 and are due April 26 — check the rubric before reviewing.",
    },
    {
        "source": "Canvas",
        "author": "CS 4701: AI Practicum",
        "topic_key": "assignments-due",
        "text": "Lab 7 (Reinforcement Learning) released today. Due May 1. Partner submissions allowed — post in the partner-finding thread if you need one. Prof. Chen's office hours: Mon/Wed 3–4:30 PM in Gates 310.",
    },
    # Study & Collaboration
    {
        "source": "Canvas",
        "author": "CS 4820 Study Group Thread",
        "topic_key": "study-collaboration",
        "text": "Forming a study group for the Algorithm Design midterm on April 28. Planning to meet Sunday and Tuesday evenings in Uris Library. DM @maya_s or @aaronl to join — capped at 6 people.",
    },
    {
        "source": "Handshake",
        "author": "Engineering Learning Initiatives",
        "topic_key": "study-collaboration",
        "text": "Free peer tutoring for CS 4820 is now available Tue/Thu 7–9 PM in Rhodes 407. No appointment needed. Tutors have taken the course and passed with distinction. Drop in anytime during the window.",
    },
    # Academic Opportunities
    {
        "source": "Handshake",
        "author": "Cornell Career Services",
        "topic_key": "academic-opportunities",
        "text": "Jane Street Summer 2026 applications close April 30. Quantitative research and software engineering tracks available. Virtual info session April 23 at 5 PM — register via Handshake. Full-time offers often follow.",
    },
    {
        "source": "Handshake",
        "author": "Cornell AI Lab (CAIS)",
        "topic_key": "academic-opportunities",
        "text": "Undergraduate research positions open for Fall 2026. Work directly with PhD students on LLM alignment and multi-agent systems. Commitment: 10 hrs/week, for-credit or stipend available. Applications close May 5.",
    },
]

ACADEMIC_TOPIC_LABELS = {
    "assignments-due":        "Assignments Due",
    "study-collaboration":    "Study & Collaboration",
    "academic-opportunities": "Academic Opportunities",
}

ACADEMIC_SUMMARIES = {
    "assignments-due": (
        "Three deadlines are converging this week. CS 4820 Problem Set 5 (network flow and "
        "NP-completeness) is due April 22 — office hours Tue/Thu in Gates 416. INFO 3300 Milestone 2 "
        "with peer reviews is due April 24/26 respectively. CS 4701 Lab 7 on Reinforcement Learning "
        "drops today with a May 1 deadline; partner submissions are allowed."
    ),
    "study-collaboration": (
        "A CS 4820 midterm study group is forming for April 28 — capped at 6 and meeting Sun/Tue "
        "evenings in Uris Library. Free peer tutoring through Engineering Learning Initiatives is "
        "also available Tue/Thu 7–9 PM in Rhodes 407 with no appointment required. Both options "
        "overlap on the same course material."
    ),
    "academic-opportunities": (
        "Two high-signal opportunities are closing this month. Jane Street's Summer 2026 "
        "applications (quant research and SWE tracks) close April 30 — virtual info session April 23. "
        "Cornell AI Lab's undergraduate research program for Fall 2026 closes May 5, offering "
        "10 hrs/week on LLM alignment and multi-agent systems with for-credit or stipend options."
    ),
}

ACADEMIC_ACTIONS = {
    "assignments-due": [
        {
            "id": "ps5-ask-prof",
            "type": "message",
            "platform": "Canvas",
            "target": "Prof. Kleinberg (CS 4820)",
            "label": "Ask Prof. Kleinberg about PS 5",
            "reason": "Problem Set 5 is due April 22 — good time to clarify blockers on the reduction proofs.",
            "draft": "Hi Prof. Kleinberg — on Problem 3, I've established the polynomial reduction in one direction, but I'm unsure whether the gadget construction needs to handle weighted edges differently than unweighted. Could you clarify at office hours or reply here? Thank you.",
        },
        {
            "id": "info3300-find-partner",
            "type": "message",
            "platform": "Canvas",
            "target": "INFO 3300 classmates",
            "label": "Find a project partner (INFO 3300)",
            "reason": "Milestone 2 is due April 24 — pairing up now saves time on design rationale.",
            "draft": "Looking for an INFO 3300 Milestone 2 partner. I'm planning a D3.js force-directed graph visualization on social network data. Reply here or message me directly — deadline is April 24.",
        },
    ],
    "study-collaboration": [
        {
            "id": "join-study-group",
            "type": "message",
            "platform": "Canvas",
            "target": "CS 4820 Study Group",
            "label": "Join the Algorithm Design study group",
            "reason": "Midterm is April 28 — joining now gives max prep time with the group.",
            "draft": "Hey — I'd love to join for the midterm prep. I've been working through Spring 2024 past exams and have notes on the network flow and matching sections. When's the Sunday session? Happy to bring problem sets.",
        },
        {
            "id": "schedule-tutoring",
            "type": "message",
            "platform": "Canvas",
            "target": "CS 4820 classmates",
            "label": "Share free tutoring info with classmates",
            "reason": "Free CS 4820 tutoring Tue/Thu 7–9 PM is underutilized — worth amplifying.",
            "draft": "Quick note for anyone struggling with CS 4820 — ELI is running free tutoring Tue/Thu 7–9 PM in Rhodes 407 with no appointment needed. Tutors have taken the course. More helpful than I expected.",
        },
    ],
    "academic-opportunities": [
        {
            "id": "jane-street-apply",
            "type": "message",
            "platform": "Handshake",
            "target": "Jane Street Recruiting",
            "label": "Apply to Jane Street Summer Internship",
            "reason": "Applications close April 30 — info session is April 23 at 5 PM.",
            "draft": "Submitting my application for the Jane Street quantitative research track. I'm a junior in CS with coursework in algorithms, probability, and ML. Attending the April 23 info session — looking forward to learning more about the research environment.",
        },
        {
            "id": "cornell-ai-lab-apply",
            "type": "message",
            "platform": "Handshake",
            "target": "Cornell AI Lab (CAIS)",
            "label": "Apply for CAIS undergraduate research",
            "reason": "Research applications close May 5 — LLM alignment work aligns directly with your interests.",
            "draft": "I'm a junior in CS interested in the Fall 2026 undergraduate research position. I've completed CS 4701 and have been independently reading papers on multi-agent coordination and reward modeling. I'd welcome the chance to discuss fit with the current lab projects.",
        },
    ],
}


def _build_feed():
    """Build the processed feed from all raw posts (professional + social + events + academic)."""
    from collections import defaultdict

    now = datetime.now(timezone.utc)
    feed = []
    i = 0

    def _append_category(raw_posts, topic_labels, summaries, actions_map, category):
        nonlocal i
        grouped = defaultdict(list)
        for post in raw_posts:
            grouped[post["topic_key"]].append(post)
        for key, posts in grouped.items():
            sources = sorted({p["source"] for p in posts})
            ts = now - timedelta(minutes=i * 28 + random.randint(0, 12))
            feed.append({
                "id": key,
                "category": category,
                "topic": topic_labels.get(key, key.replace("-", " ").title()),
                "summary": summaries.get(key, "Summary not available."),
                "sources": sources,
                "source_count": len(posts),
                "timestamp": ts.isoformat(),
                "raw_posts": [
                    {"source": p["source"], "author": p["author"], "text": p["text"]}
                    for p in posts
                ],
                "actions": actions_map.get(key, []),
            })
            i += 1

    _append_category(RAW_POSTS,        TOPIC_LABELS,        SUMMARIES,        ACTIONS,        "professional")
    _append_category(SOCIAL_RAW_POSTS, SOCIAL_TOPIC_LABELS, SOCIAL_SUMMARIES, SOCIAL_ACTIONS, "social")
    _append_category(EVENTS_RAW_POSTS, EVENTS_TOPIC_LABELS, EVENTS_SUMMARIES, EVENTS_ACTIONS, "events")
    _append_category(ACADEMIC_RAW_POSTS, ACADEMIC_TOPIC_LABELS, ACADEMIC_SUMMARIES, ACADEMIC_ACTIONS, "academic")

    return feed


_FEED_CACHE = None


def _get_feed():
    global _FEED_CACHE
    if _FEED_CACHE is None:
        _FEED_CACHE = _build_feed()
    return _FEED_CACHE


# ── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return send_file("index.html")


@app.route("/api/feed")
def api_feed():
    """
    Paginated feed endpoint.
    Query params:
      page  — 0-indexed page number (default: 0)
      limit — items per page (default: 5)
    """
    try:
        page  = max(0, int(request.args.get("page",  0)))
        limit = max(1, min(20, int(request.args.get("limit", 5))))
    except ValueError:
        page, limit = 0, 5

    feed  = _get_feed()
    start = page * limit
    end   = start + limit
    slice_ = feed[start:end]

    return jsonify({
        "items":       slice_,
        "page":        page,
        "total":       len(feed),
        "has_more":    end < len(feed),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    })


@app.route("/api/action", methods=["POST"])
def api_action():
    """
    Simulate Julian executing an approved action.
    Body: { "action_id": str, "type": str, "draft": str, "target": str }
    """
    import time
    data = request.get_json(silent=True) or {}
    action_id = data.get("action_id", "")
    action_type = data.get("type", "")
    # Simulate work (in production this calls the connector)
    time.sleep(0.8)
    return jsonify({
        "ok": True,
        "action_id": action_id,
        "message": f"Julian executed: {action_type} ({action_id})",
    })


@app.route("/api/action", methods=["OPTIONS"])
def api_action_options():
    return "", 204


@app.route("/api/refresh", methods=["POST"])
def api_refresh():
    """Force-refresh the feed cache (simulates a new Julian run)."""
    global _FEED_CACHE
    _FEED_CACHE = None
    feed = _get_feed()
    return jsonify({"ok": True, "total": len(feed)})


if __name__ == "__main__":
    import threading, webbrowser
    print("\n  GU.ai demo running at http://localhost:3000\n")
    threading.Timer(1.0, lambda: webbrowser.open("http://localhost:3000")).start()
    app.run(host="0.0.0.0", port=3000, debug=False)
