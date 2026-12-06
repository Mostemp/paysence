from __future__ import annotations

CATEGORIES = (
    "stock purchase",
    "transport",
    "airtime",
    "school fees",
    "rent",
    "utilities",
    "personal",
    "sales income",
    "other income",
)

OUT_KEYWORD_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("stock purchase", ("stock", "restock", "wholesale", "wholesaler", "depot", "cash & carry", "beverages", "bulk order", "supplier")),
    ("transport", ("kombi", "transport", "fare", "bus", "fuel", "delivery", "taxi")),
    ("airtime", ("airtime", "data bundle", "bundle", "netone", "telecel", "econet")),
    ("school fees", ("school", "fees", "tuition", "college")),
    ("rent", ("rent", "landlord", "lease")),
    ("utilities", ("zesa", "electricity", "zinwa", "water", "power", "token")),
    ("personal", ("groceries", "household", "personal", "food", "clinic", "pharmacy")),
)


def rule_categorise(description: str, direction: str) -> tuple[str, str]:
    """Deterministically map a transaction description + direction to (category, source='rule')."""
    lowered = description.lower()

    if direction == "in":
        if any(kw in lowered for kw in ("sale", "sales", "shop", "cashin", "customer")):
            return "sales income", "rule"
        return "other income", "rule"

    for category, keywords in OUT_KEYWORD_RULES:
        if any(kw in lowered for kw in keywords):
            return category, "rule"

    return "personal", "rule"
