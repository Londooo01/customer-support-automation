"""
Customer support ticket classifier.
Classifies incoming messages, assigns priority, and generates a response.
"""

import logging

# --- Logging setup ---
# basicConfig is intentionally omitted here so callers (apps, servers, test
# suites) can configure handlers and formatting. The module only emits records.

logger = logging.getLogger(__name__)

# --- Constants ---

DAMAGED_ITEM = "damaged_item"
MISSING_ITEM = "missing_item"
ORDER_STATUS = "order_status"
REFUND_REQUEST = "refund_request"
GENERAL_INQUIRY = "general_inquiry"

# Priority order (highest → lowest); first match wins.
PRIORITY_ORDER = [
    (REFUND_REQUEST,  "High"),
    (DAMAGED_ITEM,    "Medium-High"),
    (MISSING_ITEM,    "Medium"),
    (ORDER_STATUS,    "Low"),
    (GENERAL_INQUIRY, "Low"),
]

# Multiple response variants per ticket type for future use.
# Index 0 is always used to keep responses deterministic and testable.
RESPONSE_VARIANTS: dict[str, list[str]] = {
    DAMAGED_ITEM: [
        "We're really sorry your item arrived damaged. "
        "Could you send us a photo? We'll arrange a replacement or full refund right away.",

        "That's not the experience we want you to have — we apologise for the damaged item. "
        "Please share a photo and we'll sort out a replacement or refund immediately.",
    ],
    MISSING_ITEM: [
        "We're sorry to hear something was missing from your order. "
        "Let us know which item didn't arrive and we'll ship it out as quickly as possible.",

        "Apologies for the missing item! Tell us what's missing and we'll get it sent to you straight away.",
    ],
    ORDER_STATUS: [
        "Happy to help with your tracking. "
        "Could you share your order number so we can pull up the latest status for you?",

        "We'll track that down for you right away — just drop us your order number and we'll check immediately.",
    ],
    REFUND_REQUEST: [
        "We're sorry the order didn't work out. "
        "Please share your order number and the reason for the return and we'll get the refund process started.",

        "No problem at all — we'll make this right. "
        "Send us your order number and a brief reason for the return and we'll handle it promptly.",
    ],
    GENERAL_INQUIRY: [
        "Thanks for getting in touch! Our team will review your message and get back to you shortly.",

        "We've received your message and one of our support agents will follow up with you soon. "
        "Thanks for reaching out!",
    ],
}


# --- Core functions ---

def classify_ticket(message: str) -> list[str]:
    """
    Detect issue types from a customer message using priority-aware intent matching.

    Higher-priority intents (e.g. refund) short-circuit further classification
    to prevent conflicting or redundant ticket types.

    Returns a list of ticket-type constants. Defaults to [GENERAL_INQUIRY].
    """
    if not message or not message.strip():
        logger.warning("Empty or whitespace-only message received — defaulting to general_inquiry.")
        return [GENERAL_INQUIRY]

    text = message.lower()[:1000]
    issues: list[str] = []

    # Refund — highest priority, short-circuits everything else.
    # "where is my refund" is a refund issue, not a tracking issue.
    REFUND_KEYWORDS = {"refund", "money back", "charge back", "chargeback", "reimburse"}
    if any(kw in text for kw in REFUND_KEYWORDS):
        logger.info("Classified ticket types: [refund_request] (short-circuited on refund intent)")
        return [REFUND_REQUEST]

    # Damaged item
    DAMAGED_KEYWORDS = {"damaged", "broken", "cracked", "defective", "not working", "arrived broken"}
    if any(kw in text for kw in DAMAGED_KEYWORDS):
        issues.append(DAMAGED_ITEM)

    # Missing item — only if not already classified as damaged.
    # "missing piece" on a broken item shouldn't double-classify.
    MISSING_KEYWORDS = {"missing", "not received", "didn't arrive", "never arrived", "not in the box", "wasn't in the box"}
    if DAMAGED_ITEM not in issues and any(kw in text for kw in MISSING_KEYWORDS):
        issues.append(MISSING_ITEM)

    # Order status — only if no higher-priority issue detected.
    ORDER_KEYWORDS = {"where", "tracking", "when will", "estimated delivery", "shipped yet", "dispatch"}
    if not issues and any(kw in text for kw in ORDER_KEYWORDS):
        issues.append(ORDER_STATUS)

    result = issues if issues else [GENERAL_INQUIRY]
    logger.info("Classified ticket types: %s", result)
    return result


def assign_priority(ticket_types: list[str]) -> str:
    """
    Return the highest applicable priority for a set of ticket types.

    Falls back to "Low" if no match is found (should not happen in normal use).
    """
    for ticket_type, priority in PRIORITY_ORDER:
        if ticket_type in ticket_types:
            logger.info("Assigned priority: %s (matched on '%s')", priority, ticket_type)
            return priority

    logger.warning("No priority match found for ticket types %s — defaulting to Low.", ticket_types)
    return "Low"


def generate_response(ticket_types: list[str]) -> str:
    """
    Build a single customer-facing response covering all detected ticket types.

    Always uses the first variant for determinism and testability.
    Falls back to a safe default if a ticket type has no defined response.
    """
    FALLBACK = "We've received your message and a member of our team will follow up shortly."

    paragraphs: list[str] = []
    for ticket in ticket_types:
        variants = RESPONSE_VARIANTS.get(ticket)
        if not variants:
            logger.warning("No response variant found for ticket type '%s' — using fallback.", ticket)
            paragraphs.append(FALLBACK)
        else:
            paragraphs.append(variants[0])

    logger.info("Response generated for ticket types: %s", ticket_types)
    return "\n\n".join(paragraphs)


# --- Entry point ---

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    user_message = input("Enter customer message: ")

    ticket_types = classify_ticket(user_message)
    priority = assign_priority(ticket_types)
    response = generate_response(ticket_types)

    print(f"\nDetected Issues : {ticket_types}")
    print(f"Priority Level  : {priority}")
    print(f"\nResponse:\n{response}")