#!/usr/bin/env python3
"""
Seed the database with:
  1. Real, source-backed heritage/legal records (publicly documented facts
     with citations — see DATA_SOURCES.md for the full source list).
  2. A small set of CLEARLY LABELLED synthetic demonstration records, used
     only to exercise the moderation/reporting workflow end-to-end. These
     are never presented as real incidents (see docs/DATA_SOURCES.md).

Safe to re-run: existing rows (matched by slug / title) are left untouched
rather than duplicated.

Usage (from repo root, with the backend venv active):
    DATABASE_URL=sqlite:///./backend/dev.db python scripts/seed_data.py
"""
import sys
from datetime import date
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from slugify import slugify  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.models.enums import (  # noqa: E402
    HeritageCategory,
    ReportCategory,
    ReportStatus,
    VerificationStatus,
)
from app.models.legal import LegalResource  # noqa: E402
from app.models.organisation import Organisation  # noqa: E402
from app.models.report import IncidentReport  # noqa: E402
from app.models.temple import RecordSource, Temple  # noqa: E402

# -----------------------------------------------------------------------------
# 1. Real, publicly documented temple records. Sources are genuine, public,
#    and verifiable (UNESCO, ASI, state tourism, Incredible India). Historical
#    descriptions are deliberately brief, widely-attested facts (period,
#    dynasty, UNESCO listing) rather than detailed claims that would need
#    closer sourcing than an MVP seed script can provide — a real deployment
#    should expand these entries with a researcher's citations per field.
# -----------------------------------------------------------------------------
REAL_TEMPLES = [
    {
        "name": "Brihadeeswarar Temple",
        "state": "Tamil Nadu",
        "district": "Thanjavur",
        "heritage_category": HeritageCategory.ANCIENT_TEMPLE,
        "historical_period": "Chola dynasty, completed 1010 CE",
        "historical_background": (
            "Built by Raja Raja Chola I and completed around 1010 CE, Brihadeeswarar Temple is "
            "dedicated to Shiva. It is part of the UNESCO World Heritage Site \"Great Living Chola "
            "Temples\", inscribed in 1987."
        ),
        "architecture_details": (
            "A landmark of Dravidian temple architecture, its vimana (tower) rises approximately "
            "66 metres and is capped by a single monolithic granite block weighing an estimated 80 tonnes."
        ),
        "official_website": "https://www.tnarch.gov.in/",
        "sources": [
            ("UNESCO World Heritage Centre — Great Living Chola Temples", "https://whc.unesco.org/en/list/250/"),
            ("Archaeological Survey of India", "https://asi.nic.in/"),
        ],
    },
    {
        "name": "Meenakshi Amman Temple",
        "state": "Tamil Nadu",
        "district": "Madurai",
        "heritage_category": HeritageCategory.MEDIEVAL_TEMPLE,
        "historical_period": "Present structure largely from the Nayak dynasty, 16th–17th century CE",
        "historical_background": (
            "Dedicated to Meenakshi (a form of Parvati) and Sundareswarar (Shiva), the temple complex "
            "in its current form was largely built by the Nayak rulers of Madurai, with the site's "
            "religious significance attested in much earlier Tamil Sangam-era literature."
        ),
        "architecture_details": (
            "Famed for its elaborately sculpted gopurams (gateway towers); the tallest exceeds 50 metres."
        ),
        "official_website": "https://tourism.tn.gov.in/",
        "sources": [
            ("Tamil Nadu Tourism — Official Portal", "https://tourism.tn.gov.in/"),
            ("Incredible India — Ministry of Tourism, Government of India", "https://www.incredibleindia.gov.in/"),
        ],
    },
    {
        "name": "Konark Sun Temple",
        "state": "Odisha",
        "district": "Puri",
        "heritage_category": HeritageCategory.MEDIEVAL_TEMPLE,
        "historical_period": "13th century CE, Eastern Ganga dynasty",
        "historical_background": (
            "Built around 1250 CE under King Narasimhadeva I, the temple is designed as a colossal "
            "stone chariot of the sun god Surya. It is a UNESCO World Heritage Site, inscribed in 1984."
        ),
        "architecture_details": (
            "The structure is conceived as a chariot with 24 elaborately carved stone wheels, drawn by "
            "seven horses — only one of which survives largely intact today."
        ),
        "official_website": "https://odishatourism.gov.in/",
        "sources": [
            ("UNESCO World Heritage Centre — Sun Temple at Konârak", "https://whc.unesco.org/en/list/246/"),
            ("Archaeological Survey of India — Konark Circle", "https://asi.nic.in/"),
        ],
    },
    {
        "name": "Kashi Vishwanath Temple",
        "state": "Uttar Pradesh",
        "district": "Varanasi",
        "heritage_category": HeritageCategory.ANCIENT_TEMPLE,
        "historical_period": "Current structure built 1780 CE; site of ancient religious significance",
        "historical_background": (
            "One of the twelve Jyotirlinga shrines of Shiva. The present temple structure was built "
            "by Ahilyabai Holkar of Indore in 1780. The adjoining Kashi Vishwanath Corridor was "
            "completed and inaugurated in 2021."
        ),
        "official_website": "https://shrikashivishwanath.org/",
        "sources": [
            ("Shri Kashi Vishwanath Temple Trust — Official Website", "https://shrikashivishwanath.org/"),
            ("Incredible India — Ministry of Tourism, Government of India", "https://www.incredibleindia.gov.in/"),
        ],
    },
    {
        "name": "Somnath Temple",
        "state": "Gujarat",
        "district": "Gir Somnath",
        "heritage_category": HeritageCategory.MODERN_TEMPLE,
        "historical_period": "Present structure reconstructed 1951, on an ancient temple site",
        "historical_background": (
            "Believed to be the first among the twelve Jyotirlinga shrines of Shiva. The present "
            "structure was reconstructed in the Chaulukya style and inaugurated in 1951 under the "
            "initiative of Sardar Vallabhbhai Patel, after the site's earlier temples were repeatedly "
            "destroyed and rebuilt across history."
        ),
        "official_website": "https://somnath.org/",
        "sources": [
            ("Shree Somnath Trust — Official Website", "https://somnath.org/"),
            ("Incredible India — Ministry of Tourism, Government of India", "https://www.incredibleindia.gov.in/"),
        ],
    },
]

# -----------------------------------------------------------------------------
# 2. Real, publicly accessible legal resources. URLs point to official
#    government/judiciary sources.
# -----------------------------------------------------------------------------
REAL_LEGAL_RESOURCES = [
    {
        "title": "Article 25 — Freedom of conscience and free profession, practice and propagation of religion",
        "category": "constitutional_provision",
        "source_organisation": "India Code (Legislative Department, Ministry of Law and Justice)",
        "original_url": "https://www.indiacode.nic.in/handle/123456789/1362",
        "publication_date": date(1950, 1, 26),
        "short_explanation": (
            "Subject to public order, morality and health, all persons are equally entitled to "
            "freedom of conscience and the right to freely profess, practise and propagate religion."
        ),
        "jurisdiction": "India",
    },
    {
        "title": "Article 26 — Freedom to manage religious affairs",
        "category": "constitutional_provision",
        "source_organisation": "India Code (Legislative Department, Ministry of Law and Justice)",
        "original_url": "https://www.indiacode.nic.in/handle/123456789/1362",
        "publication_date": date(1950, 1, 26),
        "short_explanation": (
            "Every religious denomination has the right to establish and maintain institutions for "
            "religious and charitable purposes, manage its own affairs in matters of religion, and "
            "own and administer property in accordance with law."
        ),
        "jurisdiction": "India",
    },
    {
        "title": "The Places of Worship (Special Provisions) Act, 1991",
        "category": "central_law",
        "source_organisation": "India Code (Legislative Department, Ministry of Law and Justice)",
        "original_url": "https://www.indiacode.nic.in/handle/123456789/1992",
        "publication_date": date(1991, 9, 18),
        "short_explanation": (
            "Prohibits conversion of the religious character of any place of worship from what it "
            "was on 15 August 1947, and provides for maintenance of that religious character, with "
            "specified exceptions."
        ),
        "jurisdiction": "India",
    },
    {
        "title": "The Ancient Monuments and Archaeological Sites and Remains Act, 1958",
        "category": "central_law",
        "source_organisation": "Archaeological Survey of India / India Code",
        "original_url": "https://www.indiacode.nic.in/handle/123456789/1543",
        "publication_date": date(1958, 8, 28),
        "short_explanation": (
            "Provides for the preservation of ancient and historical monuments and archaeological "
            "sites and remains of national importance, and regulates archaeological excavations."
        ),
        "jurisdiction": "India",
    },
    {
        "title": "The Ancient Monuments and Archaeological Sites and Remains (Amendment and Validation) Act, 2010",
        "category": "central_law",
        "source_organisation": "India Code (Legislative Department, Ministry of Law and Justice)",
        "original_url": "https://www.indiacode.nic.in/handle/123456789/2012",
        "publication_date": date(2010, 3, 29),
        "short_explanation": (
            "Introduced \"prohibited\" and \"regulated\" areas around centrally protected monuments to "
            "restrict construction activity that could damage their heritage value."
        ),
        "jurisdiction": "India",
    },
]

# -----------------------------------------------------------------------------
# 3. Real, verifiable organisations with public official websites only.
# -----------------------------------------------------------------------------
REAL_ORGANISATIONS = [
    {
        "name": "Archaeological Survey of India (ASI)",
        "category": "research_institution",
        "description": "The premier Government of India organisation for archaeological research and protection of cultural monuments.",
        "website": "https://asi.nic.in/",
        "source_url": "https://asi.nic.in/",
    },
    {
        "name": "Indian National Trust for Art and Cultural Heritage (INTACH)",
        "category": "heritage_conservation",
        "description": "A non-profit organisation working on heritage awareness, conservation and documentation across India.",
        "website": "https://www.intach.org/",
        "source_url": "https://www.intach.org/",
    },
    {
        "name": "National Legal Services Authority (NALSA)",
        "category": "legal_aid",
        "description": "Statutory body constituted to provide free legal aid to eligible persons and organise Lok Adalats.",
        "website": "https://nalsa.gov.in/",
        "source_url": "https://nalsa.gov.in/",
    },
]

# -----------------------------------------------------------------------------
# 4. SYNTHETIC DEMONSTRATION DATA ONLY — used solely to exercise the incident
#    report moderation workflow end to end in a fresh deployment. These are
#    NOT real incidents. Clearly labelled in both the description text and a
#    dedicated marker so they can never be mistaken for genuine reports.
# -----------------------------------------------------------------------------
SYNTHETIC_DEMO_REPORTS = [
    {
        "category": ReportCategory.PUBLIC_FACILITY_ISSUE,
        "approximate_location": "[SYNTHETIC DEMO DATA] Example Town, Example District",
        "description": (
            "[SYNTHETIC DEMO DATA — NOT A REAL INCIDENT] This record exists only to demonstrate the "
            "report submission and moderation workflow in a freshly deployed instance. Example: "
            "drinking water facility near a temple entrance reported as non-functional."
        ),
        "status": ReportStatus.SUBMITTED,
    },
    {
        "category": ReportCategory.DAMAGE_TO_HERITAGE_STRUCTURE,
        "approximate_location": "[SYNTHETIC DEMO DATA] Example Village, Example District",
        "description": (
            "[SYNTHETIC DEMO DATA — NOT A REAL INCIDENT] This record exists only to demonstrate "
            "moderation of a report that has progressed to 'needs more evidence'. Example: weathering "
            "damage to an outer wall reported without supporting photographs."
        ),
        "status": ReportStatus.NEEDS_MORE_EVIDENCE,
    },
]


def _unique_slug(db, name: str) -> str:
    base = slugify(name)
    candidate = base
    suffix = 1
    while db.query(Temple).filter(Temple.slug == candidate).first() is not None:
        suffix += 1
        candidate = f"{base}-{suffix}"
    return candidate


def seed_temples(db):
    created = 0
    for entry in REAL_TEMPLES:
        if db.query(Temple).filter(Temple.name == entry["name"]).first():
            continue
        temple = Temple(
            name=entry["name"],
            slug=_unique_slug(db, entry["name"]),
            state=entry["state"],
            district=entry["district"],
            heritage_category=entry["heritage_category"],
            historical_period=entry.get("historical_period"),
            historical_background=entry.get("historical_background"),
            architecture_details=entry.get("architecture_details"),
            official_website=entry.get("official_website"),
            verification_status=VerificationStatus.VERIFIED,
        )
        db.add(temple)
        db.flush()
        for source_name, source_url in entry["sources"]:
            db.add(RecordSource(temple_id=temple.id, source_name=source_name, source_url=source_url))
        created += 1
    db.commit()
    return created


def seed_legal_resources(db):
    created = 0
    for entry in REAL_LEGAL_RESOURCES:
        if db.query(LegalResource).filter(LegalResource.title == entry["title"]).first():
            continue
        db.add(
            LegalResource(
                title=entry["title"],
                category=entry["category"],
                source_organisation=entry["source_organisation"],
                original_url=entry["original_url"],
                publication_date=entry.get("publication_date"),
                last_verified_date=date.today(),
                short_explanation=entry["short_explanation"],
                jurisdiction=entry["jurisdiction"],
                verification_status=VerificationStatus.VERIFIED,
            )
        )
        created += 1
    db.commit()
    return created


def seed_organisations(db):
    created = 0
    for entry in REAL_ORGANISATIONS:
        if db.query(Organisation).filter(Organisation.name == entry["name"]).first():
            continue
        db.add(
            Organisation(
                name=entry["name"],
                category=entry["category"],
                description=entry.get("description"),
                website=entry.get("website"),
                source_url=entry.get("source_url"),
                contact_publication_consent=False,
                verification_status=VerificationStatus.VERIFIED,
            )
        )
        created += 1
    db.commit()
    return created


def seed_synthetic_demo_reports(db):
    created = 0
    for entry in SYNTHETIC_DEMO_REPORTS:
        if db.query(IncidentReport).filter(IncidentReport.description == entry["description"]).first():
            continue
        db.add(
            IncidentReport(
                category=entry["category"],
                approximate_location=entry["approximate_location"],
                description=entry["description"],
                status=entry["status"],
                is_anonymous=True,
                reporter_consent_given=True,
                is_public=False,  # synthetic demo data must never appear in public analytics
            )
        )
        created += 1
    db.commit()
    return created


def main() -> int:
    db = SessionLocal()
    try:
        t = seed_temples(db)
        l = seed_legal_resources(db)
        o = seed_organisations(db)
        r = seed_synthetic_demo_reports(db)
        print(f"Seeded: {t} temples, {l} legal resources, {o} organisations, {r} synthetic demo reports.")
        print("See DATA_SOURCES.md for full source attribution.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
