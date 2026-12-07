"""
Shared enums.

IMPORTANT (safety-by-design, not just policy):
Nowhere in this schema is there a field for an alleged perpetrator's religion,
caste, ethnicity or community. `IncidentReport` records WHAT happened, WHERE,
and WHEN, with evidence — never WHO (by identity group) is blamed. This is a
deliberate, structural safeguard against the platform being repurposed for
profiling or targeting, and it must not be worked around by adding free-text
fields that re-introduce it (see docs/SECURITY.md and docs/KNOWN_LIMITATIONS.md).
"""
import enum


class UserRole(str, enum.Enum):
    PUBLIC_VISITOR = "public_visitor"          # unauthenticated / default
    REGISTERED_USER = "registered_user"
    VERIFIED_CONTRIBUTOR = "verified_contributor"
    TEMPLE_REPRESENTATIVE = "temple_representative"
    RESEARCHER = "researcher"
    MODERATOR = "moderator"
    ADMINISTRATOR = "administrator"


class VerificationStatus(str, enum.Enum):
    UNVERIFIED = "unverified"
    PENDING_REVIEW = "pending_review"
    VERIFIED = "verified"
    REJECTED = "rejected"
    NEEDS_MORE_EVIDENCE = "needs_more_evidence"


class RecordType(str, enum.Enum):
    """Distinguishes evidentiary weight — used on property/legal records."""
    VERIFIED_OFFICIAL_RECORD = "verified_official_record"
    SUBMITTED_UNVERIFIED_DOCUMENT = "submitted_unverified_document"
    USER_ALLEGATION = "user_allegation"
    PENDING_INVESTIGATION = "pending_investigation"
    CLOSED_RESOLVED = "closed_resolved"


class ReportCategory(str, enum.Enum):
    DAMAGE_TO_HERITAGE_STRUCTURE = "damage_to_heritage_structure"
    THEFT_OR_VANDALISM = "theft_or_vandalism"
    THREATS_OR_HARASSMENT = "threats_or_harassment"
    ACCESS_OR_WORSHIP_DIFFICULTY = "access_or_worship_difficulty"
    PROPERTY_DISPUTE = "property_dispute"
    PUBLIC_FACILITY_ISSUE = "public_facility_issue"
    OTHER = "other"


class ReportStatus(str, enum.Enum):
    SUBMITTED = "submitted"
    UNDER_MODERATION = "under_moderation"
    NEEDS_MORE_EVIDENCE = "needs_more_evidence"
    VERIFIED = "verified"
    REJECTED = "rejected"
    DUPLICATE = "duplicate"
    RESOLVED = "resolved"


class HeritageCategory(str, enum.Enum):
    ANCIENT_TEMPLE = "ancient_temple"
    MEDIEVAL_TEMPLE = "medieval_temple"
    MODERN_TEMPLE = "modern_temple"
    MONASTERY_MATH = "monastery_math"
    PILGRIMAGE_SITE = "pilgrimage_site"
    MANUSCRIPT_COLLECTION = "manuscript_collection"
    INSCRIPTION = "inscription"
    OTHER_HERITAGE = "other_heritage"


class ConsentType(str, enum.Enum):
    TERMS_OF_SERVICE = "terms_of_service"
    PRIVACY_POLICY = "privacy_policy"
    DATA_USE_FOR_ANALYTICS = "data_use_for_analytics"
    DATA_USE_FOR_MODEL_TRAINING = "data_use_for_model_training"
    MARKETING_COMMUNICATION = "marketing_communication"


class DatasetLicense(str, enum.Enum):
    PUBLIC_DOMAIN = "public_domain"
    GOVERNMENT_OPEN_DATA = "government_open_data"
    CC_BY = "cc_by"
    CC_BY_SA = "cc_by_sa"
    PERMISSION_GRANTED = "permission_granted"
    INTERNAL_SYNTHETIC_DEMO = "internal_synthetic_demo"
    RESTRICTED_SEE_SOURCE = "restricted_see_source"
