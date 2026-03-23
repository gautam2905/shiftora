# import json
# from data_loader import store


# def get_visa_skus(country_code: str, purpose: str | None = None, processing_speed: str | None = None) -> dict:
#     """Look up available visa SKUs for a destination country, optionally filtered by purpose and speed."""
#     skus = store.skus_by_country.get(country_code.upper(), [])

#     filtered = []
#     for sku in skus:
#         if not sku.get("isActive", True):
#             continue
#         if purpose and sku["purpose"] != purpose.lower():
#             continue
#         if processing_speed and sku["processingSpeed"] != processing_speed.lower():
#             continue
#         filtered.append(sku)

#     return {
#         "skus": filtered,
#         "country_code": country_code.upper(),
#     }


# def get_destinations(interests: list[str] | None = None, country_code: str | None = None) -> dict:
#     """Look up destination countries, optionally filtered by travel interests or country code."""
#     if country_code:
#         dest = store.destinations_by_code.get(country_code.upper())
#         return {"destinations": [dest] if dest else [], "filter": {"country_code": country_code.upper()}}

#     if interests:
#         seen = set()
#         results = []
#         for interest in interests:
#             for dest in store.destinations_by_interest.get(interest.lower(), []):
#                 code = dest["destinationCountryCode"]
#                 if code not in seen:
#                     seen.add(code)
#                     results.append(dest)
#         results.sort(key=lambda d: d.get("popularityScore", 0), reverse=True)
#         return {"destinations": results, "filter": {"interests": interests}}

#     # Return all destinations sorted by popularity
#     all_dests = sorted(store.destinations, key=lambda d: d.get("popularityScore", 0), reverse=True)
#     return {"destinations": all_dests, "filter": {}}


# def get_market_rules(
#     country_code: str,
#     nationality: str | None = None,
#     residency_country: str | None = None,
#     has_visa_or_permit: list[str] | None = None,
#     purpose: str | None = None,
#     travel_group: str | None = None,
#     staying_with_family: bool | None = None,
# ) -> dict:
#     """Get visa eligibility rules, document requirements, and pricing adjustments for a destination."""
#     country_code = country_code.upper()
#     config = store.market_config_by_country.get(country_code)
#     if not config:
#         return {"error": f"No market configuration found for {country_code}", "country_code": country_code}

#     user_ctx = {
#         "nationality": nationality.upper() if nationality else None,
#         "residencyCountry": residency_country.upper() if residency_country else None,
#         "hasVisaOrPermitIn": [v.upper() for v in has_visa_or_permit] if has_visa_or_permit else None,
#         "purpose": purpose.lower() if purpose else None,
#         "travelGroup": travel_group.lower() if travel_group else None,
#         "stayingWithFamily": staying_with_family,
#     }

#     # --- Evaluate visa mode rules ---
#     matched_visa_mode_rules = []
#     for rule in config.get("visaModeRules", []):
#         if _conditions_match(rule.get("conditions", {}), user_ctx):
#             matched_visa_mode_rules.append(rule)
#     matched_visa_mode_rules.sort(key=lambda r: r.get("priority", 0), reverse=True)

#     # Determine visa mode from highest priority matching rule
#     visa_mode = None
#     applicable_sku_codes = None
#     if matched_visa_mode_rules:
#         top_rule = matched_visa_mode_rules[0]
#         visa_mode = top_rule.get("visaMode")
#         applicable_sku_codes = top_rule.get("applicableSkuCodes", [])

#     # --- Build document list ---
#     # Start with minimum documents
#     documents = {doc["docCode"]: dict(doc) for doc in config.get("minimumDocuments", [])}

#     # Filter document rules by purpose (via applicableSkuCodes) and conditions
#     matched_doc_rules = []
#     for rule in config.get("documentRules", []):
#         if _conditions_match(rule.get("conditions", {}), user_ctx):
#             # Check if rule applies to the user's purpose via SKU codes
#             if purpose:
#                 rule_skus = rule.get("applicableSkuCodes", [])
#                 purpose_prefix = f"{country_code}_{'TOUR' if purpose.lower() == 'tourist' else 'STUD'}"
#                 if rule_skus and not any(s.startswith(purpose_prefix) for s in rule_skus):
#                     continue
#             matched_doc_rules.append(rule)
#     matched_doc_rules.sort(key=lambda r: r.get("priority", 0))

#     matched_doc_rule_ids = []
#     for rule in matched_doc_rules:
#         matched_doc_rule_ids.append({"ruleId": rule["ruleId"]})
#         # Add additional documents
#         for doc in rule.get("additionalDocuments", []):
#             documents[doc["docCode"]] = dict(doc)
#         # Remove documents
#         for doc_code in rule.get("removeDocuments", []):
#             documents.pop(doc_code, None)
#         # Modify documents
#         for mod in rule.get("modifyDocuments", []):
#             if mod["docCode"] in documents:
#                 documents[mod["docCode"]].update(mod)
#         # Set mandatory
#         for sm in rule.get("setMandatory", []):
#             if sm["docCode"] in documents:
#                 documents[sm["docCode"]]["mandatory"] = sm["mandatory"]
#                 if "notes" in sm:
#                     documents[sm["docCode"]]["notes"] = sm["notes"]

#     # --- Evaluate pricing adjustments ---
#     matched_adjustments = []
#     for adj in config.get("pricingAdjustments", []):
#         if _conditions_match(adj.get("conditions", {}), user_ctx):
#             matched_adjustments.append(adj)

#     doc_list = [{"docCode": d["docCode"], "mandatory": d["mandatory"], "notes": d.get("notes")} for d in documents.values()]

#     return {
#         "country_code": country_code,
#         "config_id": config["_id"],
#         "visa_mode": visa_mode,
#         "applicable_sku_codes": applicable_sku_codes,
#         "documents": doc_list,
#         "matched_visa_mode_rules": [{"ruleId": r["ruleId"], "ruleName": r["ruleName"], "visaMode": r.get("visaMode")} for r in matched_visa_mode_rules],
#         "matched_document_rules": matched_doc_rule_ids,
#         "pricing_adjustments": [
#             {"ruleId": a["ruleId"], "ruleName": a["ruleName"], "adjustment": a["adjustment"]}
#             for a in matched_adjustments
#         ],
#     }


# def get_knowledge(country_code: str) -> dict:
#     """Get government knowledge source information for a destination country."""
#     country_code = country_code.upper()
#     ks = store.knowledge_by_country.get(country_code)
#     if not ks:
#         return {"error": f"No knowledge source found for {country_code}", "country_code": country_code}
#     return {
#         "country_code": country_code,
#         "source_id": ks["_id"],
#         "title": ks["title"],
#         "text": ks["text"],
#         "trustScore": ks["trustScore"],
#     }


# def _conditions_match(conditions: dict, user_ctx: dict) -> bool:
#     """Check if all conditions in a rule match the user context."""
#     if not conditions:
#         return True

#     for key, values in conditions.items():
#         if key == "nationalityIn":
#             if not user_ctx.get("nationality") or user_ctx["nationality"] not in values:
#                 return False
#         elif key == "residencyCountryIn":
#             if not user_ctx.get("residencyCountry") or user_ctx["residencyCountry"] not in values:
#                 return False
#         elif key == "hasVisaOrPermitIn":
#             user_permits = user_ctx.get("hasVisaOrPermitIn") or []
#             if not any(p in values for p in user_permits):
#                 return False
#         elif key == "travelGroupIn":
#             if not user_ctx.get("travelGroup") or user_ctx["travelGroup"] not in values:
#                 return False
#         elif key == "stayingWithFamily":
#             if user_ctx.get("stayingWithFamily") != values:
#                 return False

#     return True


# # Map tool names to functions for the LLM orchestrator
# TOOL_FUNCTIONS = {
#     "get_visa_skus": get_visa_skus,
#     "get_destinations": get_destinations,
#     "get_market_rules": get_market_rules,
#     "get_knowledge": get_knowledge,
# }


# # OpenAI function calling tool definitions
# TOOL_DEFINITIONS = [
#     {
#         "type": "function",
#         "function": {
#             "name": "get_visa_skus",
#             "description": "Look up available visa SKUs (products) for a destination country. Returns pricing, processing time, validity, stay days, and other visa details. Use this for questions about visa cost, processing time, available visa types.",
#             "parameters": {
#                 "type": "object",
#                 "properties": {
#                     "country_code": {
#                         "type": "string",
#                         "description": "2-letter ISO country code (e.g., AE, SA, TR)",
#                     },
#                     "purpose": {
#                         "type": "string",
#                         "enum": ["tourist", "student"],
#                         "description": "Visa purpose filter",
#                     },
#                     "processing_speed": {
#                         "type": "string",
#                         "enum": ["standard", "express"],
#                         "description": "Processing speed filter",
#                     },
#                 },
#                 "required": ["country_code"],
#             },
#         },
#     },
#     {
#         "type": "function",
#         "function": {
#             "name": "get_destinations",
#             "description": "Look up destination countries with visa services. Can filter by travel interests (city, beach, shopping, historical, nature, nightlife, luxury) or by specific country code. Returns popularity scores, starting prices, and processing times. Use this for travel recommendations or to check if a destination is supported.",
#             "parameters": {
#                 "type": "object",
#                 "properties": {
#                     "interests": {
#                         "type": "array",
#                         "items": {"type": "string"},
#                         "description": "Travel interest tags to filter by (e.g., ['beach', 'shopping'])",
#                     },
#                     "country_code": {
#                         "type": "string",
#                         "description": "2-letter ISO country code to look up a specific destination",
#                     },
#                 },
#             },
#         },
#     },
#     {
#         "type": "function",
#         "function": {
#             "name": "get_market_rules",
#             "description": "Get visa eligibility rules, required documents, and pricing adjustments for a destination based on the traveler's profile. Evaluates visa mode rules (eligibility), document rules (what documents are needed), and pricing adjustments. Use this for eligibility checks, document requirements, and pricing questions.",
#             "parameters": {
#                 "type": "object",
#                 "properties": {
#                     "country_code": {
#                         "type": "string",
#                         "description": "2-letter destination country code (e.g., AE, SA, TR)",
#                     },
#                     "nationality": {
#                         "type": "string",
#                         "description": "2-letter nationality country code of the traveler",
#                     },
#                     "residency_country": {
#                         "type": "string",
#                         "description": "2-letter country code where the traveler resides",
#                     },
#                     "has_visa_or_permit": {
#                         "type": "array",
#                         "items": {"type": "string"},
#                         "description": "List of visas/permits the traveler holds (e.g., ['SCHENGEN'])",
#                     },
#                     "purpose": {
#                         "type": "string",
#                         "enum": ["tourist", "student"],
#                         "description": "Visa purpose",
#                     },
#                     "travel_group": {
#                         "type": "string",
#                         "description": "Travel group type (e.g., 'family')",
#                     },
#                     "staying_with_family": {
#                         "type": "boolean",
#                         "description": "Whether the traveler is staying with family",
#                     },
#                 },
#                 "required": ["country_code"],
#             },
#         },
#     },
#     {
#         "type": "function",
#         "function": {
#             "name": "get_knowledge",
#             "description": "Get government knowledge source information about visa requirements for a destination country. Use this for general visa requirement overviews.",
#             "parameters": {
#                 "type": "object",
#                 "properties": {
#                     "country_code": {
#                         "type": "string",
#                         "description": "2-letter destination country code (e.g., AE, SA, TR)",
#                     },
#                 },
#                 "required": ["country_code"],
#             },
#         },
#     },
# ]










































import json
from data_loader import store


# ── helpers ──────────────────────────────────────────────────────────────────

def get_visa_skus(country_code: str, purpose: str | None = None, processing_speed: str | None = None) -> dict:
    """Look up available visa SKUs for a destination country, optionally filtered by purpose and speed."""
    skus = store.skus_by_country.get(country_code.upper(), [])

    filtered = []
    for sku in skus:
        if not sku.get("isActive", True):
            continue
        if purpose and sku["purpose"] != purpose.lower():
            continue
        if processing_speed and sku["processingSpeed"] != processing_speed.lower():
            continue
        filtered.append(sku)

    return {
        "skus": filtered,
        "country_code": country_code.upper(),
    }


def get_destinations(interests: list[str] | None = None, country_code: str | None = None) -> dict:
    """Look up destination countries, optionally filtered by travel interests or country code."""
    if country_code:
        dest = store.destinations_by_code.get(country_code.upper())
        return {"destinations": [dest] if dest else [], "filter": {"country_code": country_code.upper()}}

    if interests:
        seen = set()
        results = []
        for interest in interests:
            for dest in store.destinations_by_interest.get(interest.lower(), []):
                code = dest["destinationCountryCode"]
                if code not in seen:
                    seen.add(code)
                    results.append(dest)
        results.sort(key=lambda d: d.get("popularityScore", 0), reverse=True)
        return {"destinations": results, "filter": {"interests": interests}}

    all_dests = sorted(store.destinations, key=lambda d: d.get("popularityScore", 0), reverse=True)
    return {"destinations": all_dests, "filter": {}}


def get_market_rules(
    country_code: str,
    nationality: str | None = None,
    residency_country: str | None = None,
    has_visa_or_permit: list[str] | None = None,
    purpose: str | None = None,
    travel_group: str | None = None,
    staying_with_family: bool | None = None,
) -> dict:
    """Get visa eligibility rules, document requirements, and pricing adjustments for a destination."""
    country_code = country_code.upper()
    config = store.market_config_by_country.get(country_code)
    if not config:
        return {"error": f"No market configuration found for {country_code}", "country_code": country_code}

    user_ctx = {
        "nationality": nationality.upper() if nationality else None,
        "residencyCountry": residency_country.upper() if residency_country else None,
        "hasVisaOrPermitIn": [v.upper() for v in has_visa_or_permit] if has_visa_or_permit else None,
        "purpose": purpose.lower() if purpose else None,
        "travelGroup": travel_group.lower() if travel_group else None,
        "stayingWithFamily": staying_with_family,
    }

    # --- Evaluate visa mode rules ---
    matched_visa_mode_rules = []
    for rule in config.get("visaModeRules", []):
        if _conditions_match(rule.get("conditions", {}), user_ctx):
            matched_visa_mode_rules.append(rule)
    matched_visa_mode_rules.sort(key=lambda r: r.get("priority", 0), reverse=True)

    visa_mode = None
    applicable_sku_codes = None
    if matched_visa_mode_rules:
        top_rule = matched_visa_mode_rules[0]
        visa_mode = top_rule.get("visaMode")
        applicable_sku_codes = top_rule.get("applicableSkuCodes", [])

    # --- Build document list ---
    documents = {doc["docCode"]: dict(doc) for doc in config.get("minimumDocuments", [])}

    matched_doc_rules = []
    for rule in config.get("documentRules", []):
        if _conditions_match(rule.get("conditions", {}), user_ctx):
            if purpose:
                rule_skus = rule.get("applicableSkuCodes", [])
                purpose_prefix = f"{country_code}_{'TOUR' if purpose.lower() == 'tourist' else 'STUD'}"
                if rule_skus and not any(s.startswith(purpose_prefix) for s in rule_skus):
                    continue
            matched_doc_rules.append(rule)
    matched_doc_rules.sort(key=lambda r: r.get("priority", 0))

    matched_doc_rule_ids = []
    for rule in matched_doc_rules:
        matched_doc_rule_ids.append({"ruleId": rule["ruleId"]})
        for doc in rule.get("additionalDocuments", []):
            documents[doc["docCode"]] = dict(doc)
        for doc_code in rule.get("removeDocuments", []):
            documents.pop(doc_code, None)
        for mod in rule.get("modifyDocuments", []):
            if mod["docCode"] in documents:
                documents[mod["docCode"]].update(mod)
        for sm in rule.get("setMandatory", []):
            if sm["docCode"] in documents:
                documents[sm["docCode"]]["mandatory"] = sm["mandatory"]
                if "notes" in sm:
                    documents[sm["docCode"]]["notes"] = sm["notes"]

    # --- Evaluate pricing adjustments ---
    matched_adjustments = []
    for adj in config.get("pricingAdjustments", []):
        if _conditions_match(adj.get("conditions", {}), user_ctx):
            matched_adjustments.append(adj)

    doc_list = [{"docCode": d["docCode"], "mandatory": d["mandatory"], "notes": d.get("notes")} for d in documents.values()]

    # Build full pricing adjustment list including the numeric value
    pricing_adjustments_out = [
        {
            "ruleId": a["ruleId"],
            "ruleName": a["ruleName"],
            "adjustment": a["adjustment"],          # includes type, currency, value
            "value": a["adjustment"].get("value"),  # top-level value for easy access
        }
        for a in matched_adjustments
    ]

    # Merge all matched rule IDs (doc rules + pricing adjustment rules) into a
    # single list so the response trace can surface them all under matchedRules.
    all_matched_rule_ids = matched_doc_rule_ids + [
        {"ruleId": a["ruleId"]} for a in matched_adjustments
    ]
    # Also include visa-mode rule IDs
    all_matched_rule_ids = [
        {"ruleId": r["ruleId"]} for r in matched_visa_mode_rules
    ] + all_matched_rule_ids

    return {
        "country_code": country_code,
        "config_id": config["_id"],
        "visa_mode": visa_mode,
        "applicable_sku_codes": applicable_sku_codes,
        "documents": doc_list,
        # IMPORTANT: all_matched_rule_ids contains visa-mode, doc, AND pricing
        # adjustment rule IDs — map ALL of these to trace.matchedRules in your response.
        "all_matched_rule_ids": all_matched_rule_ids,
        # Kept for backwards compatibility / explainability
        "matched_visa_mode_rules": [{"ruleId": r["ruleId"], "ruleName": r["ruleName"], "visaMode": r.get("visaMode")} for r in matched_visa_mode_rules],
        "matched_document_rules": matched_doc_rule_ids,
        # pricing_adjustments now includes the value field
        "pricing_adjustments": pricing_adjustments_out,
    }


def get_knowledge(country_code: str) -> dict:
    """Get government knowledge source information for a destination country."""
    country_code = country_code.upper()
    ks = store.knowledge_by_country.get(country_code)
    if not ks:
        return {"error": f"No knowledge source found for {country_code}", "country_code": country_code}
    return {
        "country_code": country_code,
        "source_id": ks["_id"],
        "title": ks["title"],
        "text": ks["text"],
        "trustScore": ks["trustScore"],
    }


def _conditions_match(conditions: dict, user_ctx: dict) -> bool:
    if not conditions:
        return True
    for key, values in conditions.items():
        if key == "nationalityIn":
            if not user_ctx.get("nationality") or user_ctx["nationality"] not in values:
                return False
        elif key == "residencyCountryIn":
            if not user_ctx.get("residencyCountry") or user_ctx["residencyCountry"] not in values:
                return False
        elif key == "hasVisaOrPermitIn":
            user_permits = user_ctx.get("hasVisaOrPermitIn") or []
            if not any(p in values for p in user_permits):
                return False
        elif key == "travelGroupIn":
            if not user_ctx.get("travelGroup") or user_ctx["travelGroup"] not in values:
                return False
        elif key == "stayingWithFamily":
            if user_ctx.get("stayingWithFamily") != values:
                return False
    return True


# ── Tool registry ─────────────────────────────────────────────────────────────

TOOL_FUNCTIONS = {
    "get_visa_skus": get_visa_skus,
    "get_destinations": get_destinations,
    "get_market_rules": get_market_rules,
    "get_knowledge": get_knowledge,
}


# ── Tool definitions (OpenAI function-calling schema) ─────────────────────────
#
# Key improvements over the original:
#  1. get_visa_skus  – explicitly lists minLeadTimeDays in the returned fields
#                      and tells the model to use it for timeline queries.
#  2. get_market_rules – documents that pricing_adjustments now carries a top-
#                        level `value` field AND that all_matched_rule_ids must
#                        be mapped to trace.matchedRules in the response.
#  3. get_destinations – clearer guidance on timeline / fast-processing queries.

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_visa_skus",
            "description": (
                "Look up available visa SKUs (products) for a destination country. "
                "Each SKU contains: skuCode, purpose, processingSpeed (standard|express), "
                "processingTimeDays, minLeadTimeDays (minimum days before travel the application "
                "must be submitted), validityDays, stayDays, basePrice (currency + amount), "
                "entryType, and ctaUrl.\n\n"
                "Use this tool for:\n"
                "• Visa cost / pricing questions\n"
                "• Processing time questions\n"
                "• Minimum lead-time questions (e.g. 'can I apply if I travel in N days?')\n"
                "• Listing available visa types for a country\n\n"
                "TIMELINE QUERIES: When the user context includes travelInDays (e.g. 'travel next "
                "week' = travelInDays=7), call get_destinations first to get all supported "
                "destinations, then call get_visa_skus for each and include only those where "
                "minLeadTimeDays <= travelInDays AND processingTimeDays <= travelInDays. "
                "Always surface minLeadTimeDays in your response when it is relevant."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "country_code": {
                        "type": "string",
                        "description": "2-letter ISO country code (e.g., AE, SA, TR)",
                    },
                    "purpose": {
                        "type": "string",
                        "enum": ["tourist", "student"],
                        "description": "Filter by visa purpose",
                    },
                    "processing_speed": {
                        "type": "string",
                        "enum": ["standard", "express"],
                        "description": "Filter by processing speed",
                    },
                },
                "required": ["country_code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_destinations",
            "description": (
                "Look up destination countries that have visa services. "
                "Each destination includes: destinationCountryCode, destinationCountryName, "
                "interests (tags like city/beach/shopping/historical/nature/nightlife/luxury), "
                "popularityScore, minProcessingDays, startingPrice (currency + amount), "
                "and hasSkusInPoc (true = full visa products available).\n\n"
                "Use this tool for:\n"
                "• Travel recommendations filtered by interests\n"
                "• Budget / cheapest destination queries (sort by startingPrice)\n"
                "• Checking if a country is supported\n"
                "• TIMELINE queries: fetch all destinations, then for each fetch get_visa_skus "
                "  and keep only destinations where minLeadTimeDays <= travelInDays. "
                "  Always call get_visa_skus for destinations with hasSkusInPoc=true to include "
                "  actual SKU codes in the recommendation response."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "interests": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Travel interest tags to filter by (e.g., ['beach', 'shopping'])",
                    },
                    "country_code": {
                        "type": "string",
                        "description": "2-letter ISO country code to look up a specific destination",
                    },
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_market_rules",
            "description": (
                "Evaluate visa eligibility rules, required documents, and pricing adjustments "
                "for a traveler visiting a specific destination. Pass the full traveler profile "
                "to get personalised results.\n\n"
                "Returns:\n"
                "• visa_mode: evisa | not_applicable | null\n"
                "• documents: final list of required documents after all rules are applied\n"
                "• all_matched_rule_ids: list of ALL matched rule IDs (visa-mode rules, document "
                "  rules, AND pricing adjustment rules). Map this entire list to "
                "  trace.matchedRules in your structured response — do NOT omit pricing "
                "  adjustment rule IDs from matchedRules.\n"
                "• pricing_adjustments: list of applied price changes, each containing "
                "  ruleId, ruleName, adjustment (type/currency/value), and a top-level value "
                "  field with the numeric amount. Include ruleId AND value in "
                "  trace.appliedAdjustments in your structured response.\n\n"
                "Use this tool for:\n"
                "• Eligibility checks\n"
                "• Document requirement questions\n"
                "• Pricing adjustment questions (surcharges, discounts)\n\n"
                "Always call get_visa_skus after this to retrieve SKU codes and processingTimeDays."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "country_code": {
                        "type": "string",
                        "description": "2-letter destination country code (e.g., AE, SA, TR)",
                    },
                    "nationality": {
                        "type": "string",
                        "description": "2-letter nationality code of the traveler",
                    },
                    "residency_country": {
                        "type": "string",
                        "description": "2-letter country code where the traveler currently resides",
                    },
                    "has_visa_or_permit": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Visas/permits the traveler holds (e.g., ['SCHENGEN'])",
                    },
                    "purpose": {
                        "type": "string",
                        "enum": ["tourist", "student"],
                        "description": "Visa purpose — affects which document and SKU rules apply",
                    },
                    "travel_group": {
                        "type": "string",
                        "description": "Travel group type, e.g. 'family' — triggers group pricing rules",
                    },
                    "staying_with_family": {
                        "type": "boolean",
                        "description": "True if the traveler will stay with family — can waive hotel booking requirement",
                    },
                },
                "required": ["country_code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_knowledge",
            "description": (
                "Retrieve government-sourced visa requirement summaries for a destination. "
                "Use as a supporting source to ground general visa overview answers. "
                "Do not use this as the primary source for eligibility or document rules — "
                "use get_market_rules for those."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "country_code": {
                        "type": "string",
                        "description": "2-letter destination country code (e.g., AE, SA, TR)",
                    },
                },
                "required": ["country_code"],
            },
        },
    },
]


# ── System prompt ─────────────────────────────────────────────────────────────
#
# Include this as the system message when calling the LLM. It closes the gaps
# that tool descriptions alone cannot fully address.

SYSTEM_PROMPT = """You are a visa assistant for Musafir. Answer questions strictly using the
provided tools. Do not invent information not returned by the tools.

## Response format
Always return a JSON object with this shape alongside your natural-language answer:
{
  "answerText": "<human-readable answer>",
  "trace": {
    "retrieved": {
      "skuCodes":           ["<skuCode>", ...],
      "configIds":          ["<config_id>", ...],
      "knowledgeSourceIds": ["<source_id>", ...]
    },
    "matchedRules": [
      {"ruleId": "<id>"},   // include ALL rule IDs from all_matched_rule_ids returned
      ...                   // by get_market_rules — this includes visa-mode, document,
    ],                      // AND pricing adjustment rule IDs
    "appliedAdjustments": [
      {"ruleId": "<id>", "value": <numeric_value>},  // always include the value
      ...
    ]
  },
  "final": {
    "destinations":      ["<countryCode>", ...],
    "skuCodes":          ["<skuCode>", ...],
    "documents":         [{"docCode": "...", "mandatory": true/false, "notes": "..."}],
    "processingTimeDays": <number>,
    "minLeadTimeDays":    <number>   // populate from the SKU when available
  }
}

## Critical rules
1. MATCHED RULES — all_matched_rule_ids from get_market_rules contains visa-mode, document,
   AND pricing adjustment rule IDs. Map every entry to trace.matchedRules. Never omit
   pricing adjustment IDs from matchedRules.

2. PRICING ADJUSTMENTS — pricing_adjustments from get_market_rules includes a top-level
   `value` field. Always include ruleId AND value in trace.appliedAdjustments.

3. MIN LEAD TIME — always populate final.minLeadTimeDays from the SKU's minLeadTimeDays
   field when answering processing-time or timeline questions.

4. TIMELINE QUERIES — when the user context includes travelInDays (e.g. 7 for "next week"):
   a. Call get_destinations() to get all destinations.
   b. For each destination with hasSkusInPoc=true call get_visa_skus(country_code).
   c. Include a destination only if at least one SKU has
      minLeadTimeDays <= travelInDays AND processingTimeDays <= travelInDays.
   d. Exclude destinations that cannot meet the timeline.

5. RECOMMENDATIONS — for recommendation queries always call get_visa_skus for every
   destination that has hasSkusInPoc=true so their SKU codes appear in final.skuCodes.

6. GROUNDING — if data for a destination is not in the tools, say so clearly rather
   than guessing. Never fabricate rule IDs, prices, or document requirements.

7. UNSUPPORTED QUERIES — if the question is unrelated to visa, travel, or destinations
   in the dataset, respond with a polite refusal.
"""