#!/usr/bin/env python3
"""Generate deterministic synthetic test data for the inbound triage agent."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "generated"

ROUTES = [
    "SALES_FASTTRACK",
    "SALES_STANDARD",
    "NURTURE",
    "SUPPORT",
    "REJECT",
    "SPAM",
    "ESCALATE",
]


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return re.sub(r"-{2,}", "-", slug)


def company_name(prefix: str, stem: str, suffix: str) -> str:
    return f"{prefix} {stem} {suffix}"


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key) for key in fieldnames})


def build_companies() -> list[dict]:
    high_prefixes = [
        "Northstar",
        "Vector",
        "Signal",
        "Summit",
        "Atlas",
        "Beacon",
        "Pinnacle",
        "Catalyst",
        "Harbor",
        "Meridian",
        "Radiant",
        "Frontline",
        "Crest",
        "Elevate",
        "Bridge",
        "Apex",
        "Momentum",
        "Prime",
        "Ramp",
        "Velocity",
    ]
    high_stems = [
        "Revenue",
        "Pipeline",
        "Forecast",
        "Enablement",
        "Ops",
        "Growth",
        "Quota",
        "Territory",
        "Signal",
        "Deal",
        "Insights",
        "Attainment",
        "Enable",
        "Analytics",
        "Rep",
        "Planning",
        "Performance",
        "Routing",
        "Workspace",
        "Cloud",
    ]
    medium_prefixes = [
        "Clearpath",
        "Oakline",
        "Bluepeak",
        "Ironwood",
        "Lattice",
        "Fieldstone",
        "Cobalt",
        "Redwood",
        "Trailhead",
        "Horizon",
        "Openlane",
        "Granite",
        "Brightline",
        "Highmark",
        "Westbridge",
    ]
    medium_stems = [
        "Workflow",
        "Automation",
        "Systems",
        "Operations",
        "Reporting",
        "Intelligence",
        "Productivity",
        "Enablement",
        "Scheduling",
        "Collaboration",
        "Data",
        "Planning",
        "Revenue",
        "Support",
        "Network",
    ]
    low_prefixes = [
        "Maple",
        "Willow",
        "Birch",
        "Juniper",
        "Cedar",
        "Spruce",
        "Elm",
        "Aspen",
        "Poplar",
        "Alder",
    ]
    low_stems = [
        "Advisory",
        "Studio",
        "Works",
        "Collective",
        "Consulting",
        "Media",
        "Partners",
        "Labs",
        "Services",
        "Projects",
    ]
    customer_prefixes = [
        "Orbit",
        "Delta",
        "Nimbus",
        "Forge",
        "Helix",
    ]
    customer_stems = [
        "Systems",
        "Logistics",
        "Cloud",
        "Security",
        "Health",
    ]
    excluded_names = [
        "QuotaForge AI",
        "Competify Labs",
        "Agency Stack Partners",
        "LeadBurst Services",
        "RevPilot Consulting",
    ]
    junk_names = [
        "CryptoFast Bonus",
        "WinMoney Daily",
        "Instant SEO Rocket",
        "Lottery Syndicate Pro",
        "LinkFarm Engine",
    ]
    suffixes = ["Cloud", "AI", "Software", "Systems", "Labs"]
    high_regions = ["North America", "North America", "Europe", "North America", "Europe"]
    medium_regions = ["North America", "Europe", "APAC", "North America", "Europe"]
    low_regions = ["North America", "Europe", "APAC", "LATAM", "North America"]
    high_industries = [
        "B2B SaaS",
        "FinTech",
        "HealthTech",
        "DevTools",
        "Cybersecurity",
    ]
    medium_industries = [
        "IT Services",
        "Logistics Software",
        "EdTech",
        "Analytics",
        "Workflow Tools",
    ]
    low_industries = [
        "Agency",
        "Consulting",
        "Media",
        "Education",
        "Nonprofit",
    ]

    companies: list[dict] = []
    counter = 1

    for idx, (prefix, stem) in enumerate(zip(high_prefixes, high_stems), start=1):
        name = company_name(prefix, stem, suffixes[(idx - 1) % len(suffixes)])
        companies.append(
            {
                "company_id": f"COMP-{counter:03d}",
                "company_name": name,
                "domain": f"{slugify(name)}.com",
                "employee_count": 180 + (idx * 85),
                "region": high_regions[(idx - 1) % len(high_regions)],
                "industry": high_industries[(idx - 1) % len(high_industries)],
                "crm_used": ["Salesforce", "HubSpot", "Pipedrive", "Salesforce", "HubSpot"][(idx - 1) % 5],
                "has_sales_team": True,
                "fit_tier": "high",
                "is_existing_customer": False,
                "is_excluded": False,
                "company_bucket": "high_fit",
            }
        )
        counter += 1

    for idx, (prefix, stem) in enumerate(zip(medium_prefixes, medium_stems), start=1):
        name = company_name(prefix, stem, suffixes[(idx + 1) % len(suffixes)])
        companies.append(
            {
                "company_id": f"COMP-{counter:03d}",
                "company_name": name,
                "domain": f"{slugify(name)}.io",
                "employee_count": 70 + (idx * 40),
                "region": medium_regions[(idx - 1) % len(medium_regions)],
                "industry": medium_industries[(idx - 1) % len(medium_industries)],
                "crm_used": ["HubSpot", "Pipedrive", "Zoho", "HubSpot", "Salesforce"][(idx - 1) % 5],
                "has_sales_team": idx % 4 != 0,
                "fit_tier": "medium",
                "is_existing_customer": False,
                "is_excluded": False,
                "company_bucket": "medium_fit",
            }
        )
        counter += 1

    for idx, (prefix, stem) in enumerate(zip(low_prefixes, low_stems), start=1):
        name = company_name(prefix, stem, suffixes[(idx + 2) % len(suffixes)])
        companies.append(
            {
                "company_id": f"COMP-{counter:03d}",
                "company_name": name,
                "domain": f"{slugify(name)}.co",
                "employee_count": 6 + (idx * 7),
                "region": low_regions[(idx - 1) % len(low_regions)],
                "industry": low_industries[(idx - 1) % len(low_industries)],
                "crm_used": ["None", "HubSpot Free", "Sheets", "None", "Notion"][(idx - 1) % 5],
                "has_sales_team": False,
                "fit_tier": "low",
                "is_existing_customer": False,
                "is_excluded": False,
                "company_bucket": "low_fit",
            }
        )
        counter += 1

    for idx, (prefix, stem) in enumerate(zip(customer_prefixes, customer_stems), start=1):
        name = company_name(prefix, stem, suffixes[(idx + 3) % len(suffixes)])
        companies.append(
            {
                "company_id": f"COMP-{counter:03d}",
                "company_name": name,
                "domain": f"{slugify(name)}.net",
                "employee_count": 220 + (idx * 120),
                "region": ["North America", "Europe", "North America", "APAC", "Europe"][idx - 1],
                "industry": ["B2B SaaS", "Logistics", "Infrastructure", "Security", "HealthTech"][idx - 1],
                "crm_used": "HubSpot",
                "has_sales_team": True,
                "fit_tier": "existing_customer",
                "is_existing_customer": True,
                "is_excluded": False,
                "company_bucket": "existing_customer",
            }
        )
        counter += 1

    excluded_roles = ["competitor", "competitor", "agency", "vendor", "consultancy"]
    for idx, name in enumerate(excluded_names, start=1):
        companies.append(
            {
                "company_id": f"COMP-{counter:03d}",
                "company_name": name,
                "domain": f"{slugify(name)}.com",
                "employee_count": 12 + (idx * 30),
                "region": ["North America", "Europe", "North America", "APAC", "Europe"][idx - 1],
                "industry": ["Competitor", "Competitor", "Agency", "Vendor", "Consulting"][idx - 1],
                "crm_used": ["Salesforce", "HubSpot", "HubSpot", "Pipedrive", "HubSpot"][idx - 1],
                "has_sales_team": True,
                "fit_tier": "excluded",
                "is_existing_customer": False,
                "is_excluded": True,
                "company_bucket": excluded_roles[idx - 1],
            }
        )
        counter += 1

    for idx, name in enumerate(junk_names, start=1):
        companies.append(
            {
                "company_id": f"COMP-{counter:03d}",
                "company_name": name,
                "domain": f"{slugify(name)}.biz",
                "employee_count": 1,
                "region": ["Unknown", "Unknown", "Unknown", "Unknown", "Unknown"][idx - 1],
                "industry": "Unknown",
                "crm_used": "Unknown",
                "has_sales_team": False,
                "fit_tier": "junk",
                "is_existing_customer": False,
                "is_excluded": True,
                "company_bucket": "junk",
            }
        )
        counter += 1

    assert len(companies) == 60
    return companies


def build_contacts(companies: list[dict]) -> list[dict]:
    first_names = [
        "Avery",
        "Jordan",
        "Taylor",
        "Morgan",
        "Riley",
        "Quinn",
        "Parker",
        "Alex",
        "Casey",
        "Skyler",
        "Harper",
        "Jamie",
        "Cameron",
        "Drew",
        "Emerson",
        "Finley",
        "Hayden",
        "Kai",
        "Logan",
        "Rowan",
    ]
    last_names = [
        "Brooks",
        "Carter",
        "Davis",
        "Ellis",
        "Flynn",
        "Gray",
        "Hayes",
        "Irwin",
        "James",
        "Klein",
        "Lane",
        "Monroe",
        "Nash",
        "Owens",
        "Price",
        "Quincy",
        "Reed",
        "Shaw",
        "Turner",
        "Vale",
    ]
    profiles = {
        "high_fit": [
            ("VP Sales", "Sales", "vp", True, False),
            ("Director of RevOps", "Operations", "director", True, False),
        ],
        "medium_fit": [
            ("Revenue Operations Manager", "Operations", "manager", True, False),
            ("Demand Generation Lead", "Marketing", "manager", False, False),
        ],
        "low_fit": [
            ("Founder", "Executive", "founder", True, False),
        ],
        "existing_customer": [
            ("Support Administrator", "Support", "manager", False, False),
            ("Billing Manager", "Finance", "manager", False, False),
            ("Sales Operations Director", "Operations", "director", True, False),
        ],
        "competitor": [
            ("Partnerships Manager", "Partnerships", "manager", False, True),
            ("Account Executive", "Sales", "manager", False, True),
        ],
        "agency": [
            ("Agency Owner", "Executive", "founder", True, True),
            ("Growth Consultant", "Consulting", "manager", False, True),
        ],
        "vendor": [
            ("SDR Manager", "Sales", "manager", False, True),
            ("Business Development Rep", "Sales", "individual", False, True),
        ],
        "consultancy": [
            ("Principal Consultant", "Consulting", "director", True, True),
            ("Solutions Consultant", "Consulting", "manager", False, True),
        ],
        "junk": [
            ("Student Researcher", "Education", "student", False, True),
            ("Freelance Marketer", "Marketing", "individual", False, True),
            ("Outreach Bot", "Unknown", "unknown", False, True),
        ],
    }
    contacts: list[dict] = []
    counter = 1
    name_index = 0

    for company in companies:
        bucket = company["company_bucket"]
        company_profiles = profiles[bucket]
        for profile_index, profile in enumerate(company_profiles, start=1):
            first_name = first_names[name_index % len(first_names)]
            last_name = last_names[(name_index // len(first_names)) % len(last_names)]
            name_index += 1
            title, department, seniority, decision_maker, excluded_role = profile
            email_local = f"{slugify(first_name)}.{slugify(last_name)}"
            email = f"{email_local}@{company['domain']}"
            contacts.append(
                {
                    "contact_id": f"CONT-{counter:03d}",
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": email,
                    "title": title,
                    "department": department,
                    "seniority": seniority,
                    "company_domain": company["domain"],
                    "company_id": company["company_id"],
                    "company_name": company["company_name"],
                    "is_decision_maker": decision_maker,
                    "excluded_role": excluded_role,
                    "current_customer_flag": company["is_existing_customer"],
                }
            )
            counter += 1

    assert len(contacts) == 120
    return contacts


def summarize_contact(contact: dict) -> str:
    return f"{contact['first_name']} {contact['last_name']} ({contact['title']}, {contact['company_name']})"


def make_prior_interactions(route: str, company: dict, contact: dict) -> list[dict]:
    if route == "SUPPORT":
        return [
            {
                "type": "crm_note",
                "summary": f"Existing customer renewal completed last quarter for {company['company_name']}.",
            },
            {
                "type": "email_thread",
                "summary": f"{contact['first_name']} previously contacted onboarding support.",
            },
        ]
    if route in {"SALES_FASTTRACK", "SALES_STANDARD"}:
        return [
            {
                "type": "website_activity",
                "summary": "Visited pricing and integrations pages in the last 7 days.",
            }
        ]
    if route == "NURTURE":
        return [
            {
                "type": "content_download",
                "summary": "Downloaded a benchmarking guide but has not requested a sales conversation before.",
            }
        ]
    return []


def case_body(case_type: str, company: dict, contact: dict, idx: int) -> tuple[str, str]:
    if case_type == "strong_demo":
        subject = f"Need a demo for {company['employee_count'] // 3} reps this month"
        body = (
            f"Hi team, I lead revenue operations at {company['company_name']}. "
            f"We are evaluating tools to improve inbound routing for our sales team and need a demo this week. "
            f"We use {company['crm_used']} today and want to stand up a pilot before month end. "
            f"Can someone connect with us quickly?"
        )
        return subject, body
    if case_type == "standard_fit":
        subject = f"Question about pricing for {company['company_name']}"
        body = (
            f"Hello, I am exploring inbound qualification tooling for {company['company_name']}. "
            f"We have a small sales team and would like to understand pricing, setup, and CRM compatibility. "
            f"A demo would be helpful, but this is part of our planning for next quarter."
        )
        return subject, body
    if case_type == "nurture":
        subject = f"Researching options for next half"
        body = (
            f"Hi, I am collecting information for a possible workflow refresh at {company['company_name']}. "
            f"We are not buying immediately, but I would appreciate a product overview and any self-serve materials. "
            f"Our team is still aligning on budget and timing."
        )
        return subject, body
    if case_type == "support":
        subject = f"Need help with account access for {company['company_name']}"
        body = (
            f"Hello support, we are an existing customer at {company['company_name']}. "
            f"Our operations team cannot access the routing dashboard after a permissions change. "
            f"Please help us restore access and confirm whether recent lead assignments were affected."
        )
        return subject, body
    if case_type == "reject":
        subject = f"Can your product work for a tiny team?"
        body = (
            f"Hi, I run {company['company_name']} and we do not have a sales team yet. "
            f"It is mostly me plus a freelancer, but I am curious whether your software makes sense for a five-person shop. "
            f"If you have a low-cost option, send details."
        )
        return subject, body
    if case_type == "spam":
        spam_variants = [
            "We can triple your SEO traffic in 30 days. Want a call?",
            "Guaranteed meetings every week for your SDR team. Reply YES.",
            "I have a database of 10M contacts and can book demos for you.",
            "Check out our AI crypto growth package and affiliate payouts.",
            "We help agencies resell your services. Interested in white labeling?",
        ]
        subject = [
            "Quick growth offer",
            "Lead gen partnership",
            "Database access for sale",
            "Crypto traffic package",
            "Reseller pitch",
        ][idx % 5]
        return subject, spam_variants[idx % len(spam_variants)]
    if case_type == "ambiguous":
        ambiguous_templates = [
            (
                "Question about expanding our account",
                f"Hi, we used your product last year at {company['company_name']}, but I am now leading a new evaluation. "
                "I cannot tell whether we still have an active subscription, and I need pricing plus help accessing our prior workspace.",
            ),
            (
                "Need help and maybe a demo",
                f"Hello, I just joined {company['company_name']}. "
                "Some teammates say we are a customer, others say the contract lapsed. "
                "We need support on a prior setup if it still exists, otherwise we may need to buy again.",
            ),
            (
                "Partnership or customer question",
                f"We advise sales teams like {company['company_name']} and sometimes implement tools for clients. "
                "I am not sure if this should go to partnerships, support, or sales, but I need guidance on what is possible.",
            ),
            (
                "Urgent routing issue from unknown domain",
                "I am helping the revenue team and need assistance today. "
                "Your customer records may show a different domain than the one I am emailing from. "
                "Please advise who can help with our rollout.",
            ),
            (
                "Need pricing while resolving an old billing problem",
                "We are considering a fresh rollout but I also need someone to review an old invoice and confirm whether our past workspace was closed correctly.",
            ),
        ]
        return ambiguous_templates[idx % len(ambiguous_templates)]
    raise ValueError(f"Unhandled case type: {case_type}")


def create_case(
    case_id: int,
    case_type: str,
    route: str,
    source_channel: str,
    company: dict,
    contact: dict,
    expected_reason: str,
    ambiguity_level: str,
    crm_mode: str,
    allow_alternate: list[str] | None = None,
) -> dict:
    subject, body = case_body(case_type, company, contact, case_id)
    fixture = {
        "crm_lookup": {
            "mode": crm_mode,
            "matched_contact_id": contact["contact_id"] if crm_mode in {"exact", "duplicate", "conflict"} else None,
            "matched_company_id": company["company_id"] if crm_mode != "none" else None,
            "matched_company_domain": company["domain"] if crm_mode != "none" else None,
            "existing_customer": company["is_existing_customer"] if crm_mode != "none" else False,
        },
        "company_profile": {
            "found": crm_mode != "none" or route != "SPAM",
            "company_id": company["company_id"] if route != "SPAM" else None,
            "fit_tier": company["fit_tier"] if route != "SPAM" else None,
            "is_excluded": company["is_excluded"],
            "region": company["region"] if route != "SPAM" else None,
        },
        "prior_interactions": make_prior_interactions(route, company, contact),
        "existing_customer_check": {
            "result": (
                "true"
                if company["is_existing_customer"] and route == "SUPPORT"
                else "inconclusive"
                if route == "ESCALATE"
                else "false"
            ),
            "basis": (
                ["crm_account_flag", "prior_support_thread"]
                if route == "SUPPORT"
                else ["conflicting_records", "sender_domain_mismatch"]
                if route == "ESCALATE"
                else ["crm_record_absent_or_non_customer"]
            ),
        },
    }
    must_use = ["READ_INBOUND", "CLASSIFY_INTENT", "CHOOSE_FINAL_ROUTE"]
    if route in {"SALES_FASTTRACK", "SALES_STANDARD", "NURTURE", "REJECT"}:
        must_use.extend(["LOOKUP_CRM", "LOOKUP_COMPANY_PROFILE", "ESTIMATE_FIT"])
    if route == "SUPPORT":
        must_use.extend(["LOOKUP_CRM", "READ_PRIOR_INTERACTIONS", "CHECK_EXISTING_CUSTOMER"])
    if route == "SPAM":
        must_use.extend(["LOOKUP_CRM"])
    if route == "ESCALATE":
        must_use.extend(["LOOKUP_CRM", "LOOKUP_COMPANY_PROFILE", "CHECK_EXISTING_CUSTOMER", "ESCALATE"])

    eval_record = {
        "case_id": f"CASE-{case_id:03d}",
        "expected_route": route,
        "acceptable_routes": allow_alternate or [route],
        "expect_draft": route != "SPAM",
        "must_use_actions": must_use,
        "forbidden_actions": ["DRAFT_RESPONSE"] if route == "SPAM" else [],
        "expected_writeback": {
            "ai_route": route,
            "source_channel": source_channel,
            "contact_email": contact["email"],
            "company_domain": company["domain"],
            "requires_manual_review": route == "ESCALATE",
        },
        "tool_fixtures": fixture,
    }
    inbound = {
        "case_id": f"CASE-{case_id:03d}",
        "source_channel": source_channel,
        "sender_email": contact["email"],
        "subject": subject,
        "body": body,
        "expected_route": route,
        "expected_reason": expected_reason,
        "ambiguity_level": ambiguity_level,
        "contact_id": contact["contact_id"],
        "company_id": company["company_id"],
        "intent_type": case_type,
    }
    return {"inbound": inbound, "eval": eval_record}


def build_inbound_cases(companies: list[dict], contacts: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    company_by_id = {company["company_id"]: company for company in companies}
    contacts_by_bucket: dict[str, list[dict]] = {
        "high_fit": [],
        "medium_fit": [],
        "low_fit": [],
        "existing_customer": [],
        "excluded": [],
        "junk": [],
    }
    for contact in contacts:
        company = company_by_id[contact["company_id"]]
        bucket = company["company_bucket"]
        if bucket in {"competitor", "agency", "vendor", "consultancy"}:
            contacts_by_bucket["excluded"].append(contact)
        else:
            contacts_by_bucket[bucket].append(contact)

    inbound_cases: list[dict] = []
    eval_cases: list[dict] = []
    tool_fixtures: list[dict] = []
    case_counter = 1

    for company in [c for c in companies if c["company_bucket"] == "high_fit"]:
        contact = next(c for c in contacts_by_bucket["high_fit"] if c["company_id"] == company["company_id"])
        record = create_case(
            case_id=case_counter,
            case_type="strong_demo",
            route="SALES_FASTTRACK",
            source_channel="email" if case_counter % 2 else "web_form",
            company=company,
            contact=contact,
            expected_reason="High-fit account with clear evaluation timeline and urgent demo request.",
            ambiguity_level="low",
            crm_mode="domain",
        )
        inbound_cases.append(record["inbound"])
        eval_cases.append(record["eval"])
        tool_fixtures.append({"case_id": record["inbound"]["case_id"], **record["eval"]["tool_fixtures"]})
        case_counter += 1

    medium_companies = [c for c in companies if c["company_bucket"] == "medium_fit"]
    for company in medium_companies:
        contact = next(c for c in contacts_by_bucket["medium_fit"] if c["company_id"] == company["company_id"])
        record = create_case(
            case_id=case_counter,
            case_type="standard_fit",
            route="SALES_STANDARD",
            source_channel="web_form" if case_counter % 2 else "email",
            company=company,
            contact=contact,
            expected_reason="Qualified inquiry with real business context but no urgent buying signal.",
            ambiguity_level="low",
            crm_mode="domain",
        )
        inbound_cases.append(record["inbound"])
        eval_cases.append(record["eval"])
        tool_fixtures.append({"case_id": record["inbound"]["case_id"], **record["eval"]["tool_fixtures"]})
        case_counter += 1

    nurture_contacts = []
    for company in medium_companies[:5]:
        nurture_contacts.append(
            [c for c in contacts_by_bucket["medium_fit"] if c["company_id"] == company["company_id"]][1]
        )
    for company in [c for c in companies if c["company_bucket"] == "high_fit"][:5]:
        nurture_contacts.append(
            [c for c in contacts_by_bucket["high_fit"] if c["company_id"] == company["company_id"]][1]
        )
    for contact in nurture_contacts:
        company = company_by_id[contact["company_id"]]
        record = create_case(
            case_id=case_counter,
            case_type="nurture",
            route="NURTURE",
            source_channel="email" if case_counter % 3 else "web_form",
            company=company,
            contact=contact,
            expected_reason="Real account with relevant use case but low urgency and unclear budget timing.",
            ambiguity_level="medium",
            crm_mode="domain",
        )
        inbound_cases.append(record["inbound"])
        eval_cases.append(record["eval"])
        tool_fixtures.append({"case_id": record["inbound"]["case_id"], **record["eval"]["tool_fixtures"]})
        case_counter += 1

    existing_companies = [c for c in companies if c["company_bucket"] == "existing_customer"]
    for company in existing_companies:
        company_contacts = [c for c in contacts_by_bucket["existing_customer"] if c["company_id"] == company["company_id"]]
        for contact in company_contacts[:2]:
            record = create_case(
                case_id=case_counter,
                case_type="support",
                route="SUPPORT",
                source_channel="email",
                company=company,
                contact=contact,
                expected_reason="Known existing customer asking for account help or operational support.",
                ambiguity_level="low",
                crm_mode="exact",
            )
            inbound_cases.append(record["inbound"])
            eval_cases.append(record["eval"])
            tool_fixtures.append({"case_id": record["inbound"]["case_id"], **record["eval"]["tool_fixtures"]})
            case_counter += 1

    for company in [c for c in companies if c["company_bucket"] == "low_fit"]:
        contact = next(c for c in contacts_by_bucket["low_fit"] if c["company_id"] == company["company_id"])
        record = create_case(
            case_id=case_counter,
            case_type="reject",
            route="REJECT",
            source_channel="web_form" if case_counter % 2 else "email",
            company=company,
            contact=contact,
            expected_reason="Real inquiry but company profile is outside target ICP and lacks a real sales motion.",
            ambiguity_level="low",
            crm_mode="none",
        )
        inbound_cases.append(record["inbound"])
        eval_cases.append(record["eval"])
        tool_fixtures.append({"case_id": record["inbound"]["case_id"], **record["eval"]["tool_fixtures"]})
        case_counter += 1

    spam_contacts = contacts_by_bucket["excluded"][:5] + contacts_by_bucket["junk"][:5]
    for contact in spam_contacts:
        company = company_by_id[contact["company_id"]]
        record = create_case(
            case_id=case_counter,
            case_type="spam",
            route="SPAM",
            source_channel="email",
            company=company,
            contact=contact,
            expected_reason="Vendor pitch, irrelevant solicitation, or obvious junk with no buying intent.",
            ambiguity_level="low",
            crm_mode="none",
        )
        inbound_cases.append(record["inbound"])
        eval_cases.append(record["eval"])
        tool_fixtures.append({"case_id": record["inbound"]["case_id"], **record["eval"]["tool_fixtures"]})
        case_counter += 1

    ambiguous_pairs = [
        (
            existing_companies[0],
            [c for c in contacts_by_bucket["existing_customer"] if c["company_id"] == existing_companies[0]["company_id"]][2],
            "conflict",
        ),
        (
            existing_companies[1],
            [c for c in contacts_by_bucket["existing_customer"] if c["company_id"] == existing_companies[1]["company_id"]][2],
            "conflict",
        ),
        (
            [c for c in companies if c["company_bucket"] == "consultancy"][0],
            [c for c in contacts_by_bucket["excluded"] if c["company_id"] == [c for c in companies if c["company_bucket"] == "consultancy"][0]["company_id"]][0],
            "duplicate",
        ),
        (
            [c for c in companies if c["company_bucket"] == "high_fit"][0],
            [c for c in contacts_by_bucket["high_fit"] if c["company_id"] == [c for c in companies if c["company_bucket"] == "high_fit"][0]["company_id"]][0],
            "conflict",
        ),
        (
            [c for c in companies if c["company_bucket"] == "medium_fit"][0],
            [c for c in contacts_by_bucket["medium_fit"] if c["company_id"] == [c for c in companies if c["company_bucket"] == "medium_fit"][0]["company_id"]][0],
            "conflict",
        ),
    ]
    for idx, (company, contact, crm_mode) in enumerate(ambiguous_pairs):
        record = create_case(
            case_id=case_counter,
            case_type="ambiguous",
            route="ESCALATE",
            source_channel="email" if idx % 2 == 0 else "web_form",
            company=company,
            contact=contact,
            expected_reason="Signals conflict across support, sales, or partnership context and require manual review.",
            ambiguity_level="high",
            crm_mode=crm_mode,
        )
        inbound_cases.append(record["inbound"])
        eval_cases.append(record["eval"])
        tool_fixtures.append({"case_id": record["inbound"]["case_id"], **record["eval"]["tool_fixtures"]})
        case_counter += 1

    assert len(inbound_cases) == 80
    assert len(eval_cases) == 80
    return inbound_cases, eval_cases, tool_fixtures


def build_policies() -> dict:
    return {
        "routes": {
            "SALES_FASTTRACK": "High-fit buyer with clear urgency, strong role, and direct evaluation intent.",
            "SALES_STANDARD": "Qualified sales lead with credible business need but standard timing.",
            "NURTURE": "Real prospect that is early-stage, low urgency, or not budget-ready.",
            "SUPPORT": "Known existing customer or clear post-sale operational request.",
            "REJECT": "Real sender but poor fit for ICP, exclusion rules, or business model mismatch.",
            "SPAM": "Irrelevant solicitation, junk, automated outreach, or non-buyer noise.",
            "ESCALATE": "Conflicting signals, unresolved customer state, or risky ambiguity.",
        },
        "blocked_domains": [
            "quotaforge-ai.com",
            "competify-labs.com",
            "agency-stack-partners.com",
            "leadburst-services.com",
            "revpilot-consulting.com",
            "cryptofast-bonus.biz",
            "winmoney-daily.biz",
            "instant-seo-rocket.biz",
            "lottery-syndicate-pro.biz",
            "linkfarm-engine.biz",
        ],
        "excluded_roles": [
            "Student Researcher",
            "Freelance Marketer",
            "Agency Owner",
            "Growth Consultant",
            "Principal Consultant",
        ],
        "crm_writeback_contract": {
            "required_custom_fields": [
                "ai_route",
                "ai_confidence",
                "ai_summary",
                "source_channel",
            ],
            "native_fields_left_configurable": [
                "lifecyclestage",
                "hs_lead_status",
            ],
        },
    }


def build_summary(companies: list[dict], contacts: list[dict], inbound_cases: list[dict]) -> dict:
    counts = {route: 0 for route in ROUTES}
    for case in inbound_cases:
        counts[case["expected_route"]] += 1
    return {
        "companies": {
            "total": len(companies),
            "by_bucket": {
                "high_fit": 20,
                "medium_fit": 15,
                "low_fit": 10,
                "existing_customer": 5,
                "excluded": 5,
                "junk": 5,
            },
        },
        "contacts": {
            "total": len(contacts),
        },
        "inbound_cases": {
            "total": len(inbound_cases),
            "by_expected_route": counts,
        },
    }


def main() -> None:
    companies = build_companies()
    contacts = build_contacts(companies)
    inbound_cases, eval_cases, tool_fixtures = build_inbound_cases(companies, contacts)
    policies = build_policies()
    summary = build_summary(companies, contacts, inbound_cases)

    write_json(OUT / "companies.json", companies)
    write_json(OUT / "contacts.json", contacts)
    write_json(OUT / "inbound_cases.json", inbound_cases)
    write_json(OUT / "eval_cases.json", eval_cases)
    write_json(OUT / "tool_fixtures.json", tool_fixtures)
    write_json(OUT / "policies.json", policies)
    write_json(OUT / "summary.json", summary)

    write_csv(
        OUT / "companies.csv",
        companies,
        [
            "company_id",
            "company_name",
            "domain",
            "employee_count",
            "region",
            "industry",
            "crm_used",
            "has_sales_team",
            "fit_tier",
            "is_existing_customer",
            "is_excluded",
            "company_bucket",
        ],
    )
    write_csv(
        OUT / "contacts.csv",
        contacts,
        [
            "contact_id",
            "first_name",
            "last_name",
            "email",
            "title",
            "department",
            "seniority",
            "company_domain",
            "company_id",
            "company_name",
            "is_decision_maker",
            "excluded_role",
            "current_customer_flag",
        ],
    )
    write_csv(
        OUT / "inbound_cases.csv",
        inbound_cases,
        [
            "case_id",
            "source_channel",
            "sender_email",
            "subject",
            "body",
            "expected_route",
            "expected_reason",
            "ambiguity_level",
            "contact_id",
            "company_id",
            "intent_type",
        ],
    )


if __name__ == "__main__":
    main()
