
"""
Terrafi merchant configuration.

These values mirror the existing merchant and Smart Swap
definitions in src/lib/snappi/data.ts and forecast.ts.
"""

MERCHANTS = {
    "public": {
        "name": "Public",
        "category": "Retail",
        "esg": 82,
    },
    "ab": {
        "name": "AB Vassilopoulos",
        "category": "Supermarket",
        "esg": 76,
    },
    "ecowear": {
        "name": "EcoWear",
        "category": "Fashion",
        "esg": 91,
    },
    "greenbean": {
        "name": "Green Bean Café",
        "category": "Coffee",
        "esg": 84,
    },
    "greenpower": {
        "name": "GreenPower Grid",
        "category": "Energy",
        "esg": 87,
    },
    "shell": {
        "name": "Shell",
        "category": "Energy",
        "esg": 42,
    },
    "generic": {
        "name": "Generic Market",
        "category": "Retail",
        "esg": 55,
    },
    "fastfashion": {
        "name": "Fast Fashion Store",
        "category": "Fashion",
        "esg": 28,
    },
}

SWAP_OPTIONS = {
    "fashion": {
        "from_id": "fastfashion",
        "to_id": "ecowear",
        "from_price": 60.0,
        "to_price": 72.0,
    },
    "energy": {
        "from_id": "shell",
        "to_id": "greenpower",
        "from_price": 70.0,
        "to_price": 76.0,
    },
}


def esg_category(score: float) -> str:
    """Return the ESG category using Terrafi's existing thresholds."""
    if score >= 70:
        return "HIGH"
    if score >= 40:
        return "MEDIUM"
    return "LOW"


def snappies_for(amount: float, esg: float) -> int:
    """Calculate Snappies using Terrafi's existing reward rules."""
    category = esg_category(esg)

    rates = {
        "HIGH": 10,
        "MEDIUM": 25,
        "LOW": 0,
    }

    rate = rates[category]

    if amount <= 0 or rate == 0:
        return 0

    return int(amount // rate)


def validate_configuration():
    """Check that all configured swaps reference valid merchants."""
    for swap_id, swap in SWAP_OPTIONS.items():
        assert swap["from_id"] in MERCHANTS, (
            f"Unknown original merchant in {swap_id}"
        )
        assert swap["to_id"] in MERCHANTS, (
            f"Unknown alternative merchant in {swap_id}"
        )
        assert swap["from_price"] > 0
        assert swap["to_price"] > 0

    print("Merchant configuration is valid!")
    print(f"Merchants: {len(MERCHANTS)}")
    print(f"Smart Swaps: {len(SWAP_OPTIONS)}")
