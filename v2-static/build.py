#!/usr/bin/env python3
"""Split the master v2 file into per-route pages with unique SEO metadata.

Input:  master.html (all views in one file — the editable source)
Output: pricing.html, about.html, technology.html, pilot.html, terms.html,
        privacy.html + a rewritten index.html — each carrying ONLY its own
        view (one H1, no duplicate content), its own title/description/
        canonical/OG, and page-appropriate JSON-LD.

Run after editing the master, commit the outputs (no build step on deploy).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
BASE = "https://regentprotocol.org"

ROUTES = {
    "home": {
        "path": "/", "file": "index.html",
        "title": "Regent Protocol — Financial authorization for AI agents",
        "desc": "Regent is the financial authorization and compliance layer for AI agents that move money: verifiable identity, spending mandates, risk controls, and tamper-evident audit evidence.",
    },
    "pricing": {
        "path": "/pricing", "file": "pricing.html",
        "title": "Pricing — Regent Protocol",
        "desc": "Regent never takes a percentage of a payment. Free up to 2 agents; Plus $9 a month; Business $12 per governed agent a month; platforms $0.50 per agent; banks from $30,000 a year. Checking a receipt is free, always.",
    },
    "about": {
        "path": "/about", "file": "about.html",
        "title": "About — Regent Protocol",
        "desc": "The team and thesis behind Regent Protocol: autonomy needs accountability — verifiable identity, enforced limits, and evidence anyone can check.",
    },
    "technology": {
        "path": "/technology", "file": "technology.html",
        "title": "Technology — Regent Protocol",
        "desc": "The architecture behind verifiable agent finance: Solana settlement programs, Merkle-anchored audit evidence, the Guardian risk engine, and a Python SDK. Live on devnet.",
    },
    "pilot": {
        "path": "/pilot", "file": "pilot.html",
        "title": "Pilot Program — Regent Protocol",
        "desc": "A structured 14-day pilot: identity, mandates, and audit evidence in front of your agents' financial actions — with our engineers in the loop. Apply online.",
    },
    "terms": {
        "path": "/terms", "file": "terms.html",
        "title": "Terms of Use — Regent Protocol",
        "desc": "Terms of Use for Regent Protocol: what the Services are and are not, your responsibility for your agents, receipts, the beta, plans and prices, retention, liability and disputes.",
    },
    "privacy": {
        "path": "/privacy", "file": "privacy.html",
        "title": "Privacy Policy — Regent Protocol",
        "desc": "How Regent Protocol collects, uses, and safeguards personal data across the website and services.",
    },
    "platform": {"path": "/platform", "file": "platform.html",
        "title": "Platform — Regent Protocol",
        "desc": "The complete system: AgentID, Mandates, Guardian, Audit Chain, and the Control Panel — one decision path for AI agents that move money."},
    "agent-id": {"path": "/platform/agent-id", "file": "platform-agent-id.html",
        "title": "AgentID — Regent Protocol",
        "desc": "A verifiable identity for every agent, connected to a responsible party — KMS-signed, DID-addressed, anchored on Solana devnet."},
    "mandates-page": {"path": "/platform/mandates", "file": "platform-mandates.html",
        "title": "Mandates — Regent Protocol",
        "desc": "Programmable spending rules enforced before execution: amounts, destinations, time windows, approvals, per-entity budgets. Try the simulator."},
    "guardian": {"path": "/platform/guardian", "file": "platform-guardian.html",
        "title": "Guardian — Regent Protocol",
        "desc": "Rule and behavioural risk signals on every action: allow, hold for a human, or stop — inside the authorization path."},
    "audit-chain": {"path": "/platform/audit-chain", "file": "platform-audit-chain.html",
        "title": "Audit Chain — Regent Protocol",
        "desc": "Tamper-evident evidence: hashes, Merkle batches, on-chain commitments — verifiable without trusting Regent or the operator."},
    "control-panel": {"path": "/platform/control-panel", "file": "platform-control-panel.html",
        "title": "Control Panel — Regent Protocol",
        "desc": "Human oversight for autonomous agents: monitoring, investigation, mandate review, and the kill switch."},
    "solutions": {"path": "/solutions", "file": "solutions.html",
        "title": "Solutions — Regent Protocol",
        "desc": "Agentic payments, fintech platforms, treasury & custody, compliance & risk — where the mandate gate and the evidence chain go to work."},
    "agentic-payments": {"path": "/solutions/agentic-payments", "file": "solutions-agentic-payments.html",
        "title": "Agentic Payments — Regent Protocol",
        "desc": "Pre-execution mandate enforcement, approval conditions, and anchored evidence for autonomous payments."},
    "fintech-platforms": {"path": "/solutions/fintech-platforms", "file": "solutions-fintech-platforms.html",
        "title": "Fintech Platforms — Regent Protocol",
        "desc": "Per-customer AgentIDs and account-scoped mandates for customer-facing agents — with a verifiable trail per customer."},
    "treasury-custody": {"path": "/solutions/treasury-custody", "file": "solutions-treasury-custody.html",
        "title": "Treasury & Custody — Regent Protocol",
        "desc": "Value, counterparty, time-window, and multi-party approval policies enforced in the execution path."},
    "compliance-risk": {"path": "/solutions/compliance-risk", "file": "solutions-compliance-risk.html",
        "title": "Compliance & Risk — Regent Protocol",
        "desc": "Case reconstruction from a single record: action, responsible context, policy, decision, evidence — independently verifiable."},
    "developers": {"path": "/developers", "file": "developers.html",
        "title": "Developers — Regent Protocol",
        "desc": "From SDK to a first verified action in one sitting: Python SDK, REST API, devnet sandbox. pip install regent."},
    "security": {"path": "/security", "file": "security.html",
        "title": "Security — Regent Protocol",
        "desc": "Security posture stated precisely: no bearer secrets on agents, fail-closed enforcement, structural tamper-evidence — and honest assurance statuses."},
    "trust": {"path": "/trust", "file": "trust.html",
        "title": "Trust Center — Regent Protocol",
        "desc": "Due-diligence statuses in one table: what runs on devnet today, what is planned, and where the evidence lives."},
    "blog": {"path": "/blog", "file": "blog.html",
        "title": "Guides — Regent Protocol",
        "desc": "Definition-grade guides to agent finance: Know Your Agent, verified actions, tamper-evident audit trails."},
    "post-kya": {"path": "/blog/what-is-know-your-agent", "file": "blog-what-is-know-your-agent.html",
        "title": "What is Know Your Agent (KYA)?",
        "desc": "KYA connects an autonomous agent to a responsible context, a financial mandate, and a verifiable audit history — a product framework, not a regulatory standard.",
        "article": True},
    "post-verified-actions": {"path": "/blog/verified-actions-vs-api-calls", "file": "blog-verified-actions-vs-api-calls.html",
        "title": "Why we price the agent, not the action",
        "desc": "Regent prices the agent under control: never a percentage of a payment, never a fee that depends on the decision. Why the old per-action meter was dropped.",
        "article": True},
    "post-tamper-evident": {"path": "/blog/tamper-evident-audit-trails", "file": "blog-tamper-evident-audit-trails.html",
        "title": "What makes an audit trail tamper-evident?",
        "desc": "Hash on receipt, Merkle batching, on-chain anchoring, independent verification — and what each layer does not promise.",
        "article": True},
}

ORG_LD = {
    "@context": "https://schema.org", "@type": "Organization",
    "name": "Regent Protocol", "url": BASE, "logo": f"{BASE}/logo-icon.png",
    "email": "info@regentprotocol.org",
    "sameAs": [
        "https://www.linkedin.com/company/regentprotocol/",
        "https://x.com/whoigital",
        "https://www.youtube.com/@regentprotocol",
        "https://github.com/abay94/regent-platform",
    ],
}

# Offers mirror the launch pricing published on the page (24.11.2026): the same five
# plans, the same units. Structured data must never advertise a price the page does not show.
PRICING_LD = {
    "@context": "https://schema.org", "@type": "Product",
    "name": "Regent Protocol", "description": ROUTES["pricing"]["desc"],
    "brand": {"@type": "Brand", "name": "Regent Protocol"},
    "offers": [
        {"@type": "Offer", "name": "Free", "price": "0", "priceCurrency": "USD"},
        {"@type": "Offer", "name": "Plus", "price": "9", "priceCurrency": "USD",
         "priceSpecification": {"@type": "UnitPriceSpecification", "price": "9",
                                "priceCurrency": "USD", "unitText": "month"}},
        {"@type": "Offer", "name": "Business", "price": "12", "priceCurrency": "USD",
         "priceSpecification": {"@type": "UnitPriceSpecification", "price": "12",
                                "priceCurrency": "USD", "unitText": "governed agent per month"}},
        {"@type": "Offer", "name": "Platform", "price": "0.50", "priceCurrency": "USD",
         "priceSpecification": {"@type": "UnitPriceSpecification", "price": "0.50",
                                "priceCurrency": "USD", "unitText": "governed agent per month"}},
        {"@type": "Offer", "name": "Banks and regulated companies", "price": "30000", "priceCurrency": "USD",
         "priceSpecification": {"@type": "UnitPriceSpecification", "price": "30000",
                                "priceCurrency": "USD", "unitText": "year"}},
    ],
}


# The footer's one-line description, where a page says it differently from master.html
# (27.11.2026). The pricing page is where a beta tester goes from /beta, so it tells the
# beta's story: an agent spending within its owner's budget, approved with a passkey. The
# other pages keep master's line. The build stops if the line is not found exactly once.
FOOTER_LINE = re.compile(r'(<div style="max-width: 60ch; margin-bottom: 8px;">)[^<]*(</div>)')
FOOTER_LINES = {
    "pricing": "Authority for agents that spend. Your agent pays within the budget you approved "
               "with your passkey. Anything above it waits for you. Every decision leaves a "
               "signed receipt you can check without us.",
}


def faq_ld(view_html: str) -> dict | None:
    """FAQPage from the VISIBLE <details class="faq"> content only (§9.2)."""
    items = []
    for m in re.finditer(r'<details class="faq">\s*<summary>(.*?)</summary>\s*<div class="a">(.*?)</div>', view_html, re.S):
        q = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        a = re.sub(r"<[^>]+>", " ", m.group(2)).strip()
        a = re.sub(r"\s+", " ", a)
        items.append({"@type": "Question", "name": q,
                      "acceptedAnswer": {"@type": "Answer", "text": a}})
    if not items:
        return None
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": items}


def main() -> None:
    master = (HERE / "master.html").read_text()

    # locate every view block
    blocks: dict[str, str] = {}
    for name in ROUTES:
        m = re.search(rf'<div id="view-{name}"[^>]*>[\s\S]*?</div><!-- /view-{name} -->', master)
        if not m:
            sys.exit(f"view-{name} not found in master")
        blocks[name] = m.group(0)

    for name, r in ROUTES.items():
        page = master
        # keep only this view, visible
        for other, blk in blocks.items():
            if other == name:
                shown = re.sub(rf'(<div id="view-{name}")\s+hidden(>)', r"\1\2", blk)
                page = page.replace(blk, shown)
            else:
                page = page.replace(blk, "")
        # this page's own footer line, if it has one
        if name in FOOTER_LINES:
            page, n = FOOTER_LINE.subn(lambda m: m.group(1) + FOOTER_LINES[name] + m.group(2), page)
            if n != 1:
                sys.exit(f"footer line for {name}: found {n} times in master, expected once")
        # unique metadata
        page = re.sub(r"<title>.*?</title>", f"<title>{r['title']}</title>", page, count=1)
        page = re.sub(r'(<meta name="description" content=")[^"]*(">)', rf"\g<1>{r['desc']}\g<2>", page, count=1)
        page = re.sub(r'(<meta property="og:title" content=")[^"]*(">)', rf"\g<1>{r['title']}\g<2>", page, count=1)
        page = re.sub(r'(<meta property="og:description" content=")[^"]*(">)', rf"\g<1>{r['desc']}\g<2>", page, count=1)
        canonical = BASE + ("" if r["path"] == "/" else r["path"])
        head_extra = [
            f'<link rel="canonical" href="{canonical}/">' if r["path"] == "/" else f'<link rel="canonical" href="{canonical}">',
            f'<meta property="og:url" content="{canonical}">',
            f'<meta property="og:image" content="{BASE}/og-image.png">',
            '<meta property="og:type" content="website">',
        ]
        # structured data: Organization everywhere; page-specific on top
        lds = [ORG_LD]
        if r.get("article"):
            lds.append({"@context": "https://schema.org", "@type": "BlogPosting",
                "headline": r["title"], "description": r["desc"],
                "author": {"@type": "Person", "name": "Abay Aubakirov", "jobTitle": "Co-founder & CTO"},
                "publisher": {"@type": "Organization", "name": "Regent Protocol", "url": BASE},
                "datePublished": "2026-08-28", "dateModified": "2026-08-28",
                "mainEntityOfPage": canonical})
        if name == "pricing":
            lds.append(PRICING_LD)
        if name in ("home", "pricing", "pilot", "platform"):
            ld = faq_ld(blocks[name])
            if ld:
                lds.append(ld)
        for ld in lds:
            head_extra.append('<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>")
        page = page.replace("</head>", "\n".join(head_extra) + "\n</head>", 1)
        # cross-page nav: real paths (crawlable); same-page anchors stay hashes
        for other, ro in ROUTES.items():
            if other != name:
                page = page.replace(f'href="#/{other}"', f'href="{ro["path"]}"')
            else:
                page = page.replace(f'href="#/{other}"', 'href="#"')
        (HERE / r["file"]).write_text(page)
        print(f"{r['file']:16} {len(page):7} bytes  ld={len(lds)}")


if __name__ == "__main__":
    main()
    # the built pages are what visitors read: refuse to leave a forbidden phrase in them
    import check_phrases
    sys.exit(check_phrases.main())
