"""Single source of truth for published KCET (E168) closing ranks used by Rank Checker."""

from fastapi import APIRouter

router = APIRouter(tags=["cutoffs"])

KCET_CUTOFFS_DATA = {
    "college_code": "E168",
    "source_url": "https://cetonline.karnataka.gov.in/kea/",
    "years": {
        "2025": {
            "label": "2025 Final (GM)",
            "rows": [
                {"branch": "CSE", "closingRank": 228555},
                {"branch": "AI & ML", "closingRank": 260927},
                {"branch": "ISE", "closingRank": 213400},
                {"branch": "ECE", "closingRank": 241429},
                {"branch": "Mechanical", "closingRank": 144054, "note": "R1 only"},
                {"branch": "Civil", "closingRank": 141360, "note": "R1 only"},
            ],
        },
        "2026": {
            "label": "2026 Prov. R2 (GM)",
            "rows": [
                {"branch": "CSE", "closingRank": 146117},
                {"branch": "AI & ML", "closingRank": 129645},
                {"branch": "ISE", "closingRank": None, "note": "Not listed"},
                {"branch": "ECE", "closingRank": 181665},
                {"branch": "Mechanical", "closingRank": 258028},
                {"branch": "Civil", "closingRank": 273184},
            ],
        },
    },
}


@router.get("/cutoffs")
def get_kcet_cutoffs() -> dict:
    """Returns published KCET E168 cutoff ranks from the single backend source of truth."""
    return KCET_CUTOFFS_DATA
