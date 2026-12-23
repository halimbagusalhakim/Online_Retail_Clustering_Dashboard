SEGMENTS = {
    "High-Value Customers": {
        "description": "All ordered at least nine times, and most bought in the last 30 days.",
        "actions": [
            "Give them a dedicated contact",
            "Offer new products to them first",
            "Get in touch when a regular order is late",
        ],
    },
    "Loyal Customers": {
        "description": "Most ordered at least six times and bought in the last 90 days.",
        "actions": [
            "Suggest product bundles to raise order value",
            "Offer volume discounts",
            "Move the biggest spenders to high-value service",
        ],
    },
    "At-Risk Customers": {
        "description": "Most ordered at least three times, but nearly all have been quiet for over 90 days.",
        "actions": [
            "Send a win-back offer on products they bought before",
            "Contact the biggest spenders personally",
            "Ask why they stopped ordering",
        ],
    },
    "Developing Customers": {
        "description": "Nearly all bought in the last 90 days, but most placed three orders or fewer.",
        "actions": [
            "Follow up soon after the latest order",
            "Recommend products that go with past purchases",
            "Offer an incentive for the next order",
        ],
    },
    "Dormant Customers": {
        "description": "Most ordered only once and have been quiet for more than six months.",
        "actions": [
            "Include them in low-cost email campaigns only",
            "Use seasonal offers to test interest",
            "Stop paid outreach if there is no response",
        ],
    },
}


def short_name(segment):
    return segment.removesuffix(" Customers")
