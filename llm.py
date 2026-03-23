# import json
# from dotenv import load_dotenv
# load_dotenv()
# from openai import AsyncOpenAI
# from models import (
#     ChatResponse, FinalResult, TraceResult, TraceRetrieved,
#     MetaResult, DocumentItem, UserContext,
# )
# from tools import TOOL_FUNCTIONS, TOOL_DEFINITIONS

# client = AsyncOpenAI()

# SYSTEM_PROMPT = """You are a visa assistant chatbot for the MUSAFIR_IN market. You help users with visa-related questions.

# RULES:
# 1. Answer ONLY based on data returned by your tools. Never make up visa information.
# 2. If no tool returns relevant data for a question, say you don't have information on that topic.
# 3. For destinations where hasSkusInPoc is false, you can mention the destination exists but say detailed visa information (pricing, documents, eligibility) is not currently available.
# 4. Use the user's context (nationality, residency, interests, etc.) when calling tools to get personalized results.
# 5. For ANY visa-related question about a specific country (eligibility, documents, pricing, processing time), you MUST call BOTH get_visa_skus AND get_market_rules. Always call both tools together — get_visa_skus gives you the available visa products (SKUs, pricing, processing time) and get_market_rules gives you eligibility, documents, and pricing adjustments.
# 6. For travel recommendations, call get_destinations with the user's interests.
# 7. If the question is not about visas or travel, politely refuse and say you can only help with visa-related questions.
# 8. Be concise and direct in your answers. Mention specific prices, processing times, and documents when available.
# 9. When mentioning prices, always include the currency (AED).
# 10. When listing documents, include the notes (e.g., "valid 6+ months" for passport).
# 11. When mentioning processing time, reference the specific SKU processing time.
# 12. Pass the user's purpose to both tools when known. If not explicitly stated, default to "tourist" for general visa questions.
# """


# async def orchestrate(message: str, context: UserContext | None) -> ChatResponse:
#     """Run the LLM tool-calling loop and build the structured response."""

#     # Build user message with context injected
#     user_content = message
#     if context:
#         ctx_parts = []
#         if context.nationality:
#             ctx_parts.append(f"Nationality: {context.nationality}")
#         if context.residencyCountry:
#             ctx_parts.append(f"Residency country: {context.residencyCountry}")
#         if context.travelMonth:
#             ctx_parts.append(f"Travel month: {context.travelMonth}")
#         if context.interests:
#             ctx_parts.append(f"Interests: {', '.join(context.interests)}")
#         if context.hasVisaOrPermitIn:
#             ctx_parts.append(f"Holds visas/permits: {', '.join(context.hasVisaOrPermitIn)}")
#         if context.travelGroup:
#             ctx_parts.append(f"Travel group: {context.travelGroup}")
#         if context.stayingWithFamily is not None:
#             ctx_parts.append(f"Staying with family: {context.stayingWithFamily}")
#         if context.purpose:
#             ctx_parts.append(f"Purpose: {context.purpose}")
#         if ctx_parts:
#             user_content = f"[User Context: {'; '.join(ctx_parts)}]\n\n{message}"

#     messages = [
#         {"role": "system", "content": SYSTEM_PROMPT},
#         {"role": "user", "content": user_content},
#     ]

#     # Track all tool calls for building trace/final
#     all_tool_calls_results = []

#     # Tool-calling loop (max 5 iterations to prevent infinite loops)
#     for _ in range(5):
#         response = await client.chat.completions.create(
#             model="gpt-4o",
#             messages=messages,
#             tools=TOOL_DEFINITIONS,
#             tool_choice="auto",
#         )

#         choice = response.choices[0]

#         if choice.finish_reason == "stop" or not choice.message.tool_calls:
#             # LLM is done, extract answer
#             answer_text = choice.message.content or ""
#             break

#         # Process tool calls
#         messages.append(choice.message)

#         for tool_call in choice.message.tool_calls:
#             fn_name = tool_call.function.name
#             fn_args = json.loads(tool_call.function.arguments)

#             fn = TOOL_FUNCTIONS.get(fn_name)
#             if fn:
#                 result = fn(**fn_args)
#             else:
#                 result = {"error": f"Unknown tool: {fn_name}"}

#             all_tool_calls_results.append({
#                 "tool_name": fn_name,
#                 "args": fn_args,
#                 "result": result,
#             })

#             messages.append({
#                 "role": "tool",
#                 "tool_call_id": tool_call.id,
#                 "content": json.dumps(result),
#             })
#     else:
#         answer_text = "I'm sorry, I couldn't process your request. Please try again."

#     # Build structured response from tool call results
#     return _build_response(answer_text, all_tool_calls_results)


# def _build_response(answer_text: str, tool_results: list[dict]) -> ChatResponse:
#     """Assemble final, trace, and meta from collected tool call results."""
#     destinations = set()
#     sku_codes = []
#     documents = []
#     processing_time = 0
#     retrieved_skus = []
#     retrieved_configs = []
#     retrieved_knowledge = []
#     matched_rules = []
#     applied_adjustments = []

#     for tc in tool_results:
#         name = tc["tool_name"]
#         result = tc["result"]

#         if name == "get_visa_skus":
#             for sku in result.get("skus", []):
#                 sku_codes.append(sku["skuCode"])
#                 retrieved_skus.append(sku["skuCode"])
#                 destinations.add(sku["countryCode"])
#                 if not processing_time:
#                     processing_time = sku.get("processingTimeDays", 0)

#         elif name == "get_destinations":
#             for dest in result.get("destinations", []):
#                 destinations.add(dest["destinationCountryCode"])

#         elif name == "get_market_rules":
#             if "config_id" in result:
#                 retrieved_configs.append(result["config_id"])
#                 destinations.add(result["country_code"])

#             # Documents from market rules
#             for doc in result.get("documents", []):
#                 documents.append(DocumentItem(
#                     docCode=doc["docCode"],
#                     mandatory=doc["mandatory"],
#                     notes=doc.get("notes"),
#                 ))

#             # Matched rules
#             for r in result.get("matched_visa_mode_rules", []):
#                 matched_rules.append({"ruleId": r["ruleId"]})
#             for r in result.get("matched_document_rules", []):
#                 matched_rules.append(r)

#             # Pricing adjustments
#             for a in result.get("pricing_adjustments", []):
#                 applied_adjustments.append({"ruleId": a["ruleId"]})

#         elif name == "get_knowledge":
#             if "source_id" in result:
#                 retrieved_knowledge.append(result["source_id"])
#                 destinations.add(result["country_code"])

#     return ChatResponse(
#         answerText=answer_text,
#         final=FinalResult(
#             destinations=sorted(destinations),
#             skuCodes=sku_codes,
#             documents=documents,
#             processingTimeDays=processing_time,
#         ),
#         trace=TraceResult(
#             retrieved=TraceRetrieved(
#                 skuCodes=retrieved_skus,
#                 configIds=retrieved_configs,
#                 knowledgeSourceIds=retrieved_knowledge,
#             ),
#             matchedRules=matched_rules,
#             appliedAdjustments=applied_adjustments,
#         ),
#         meta=MetaResult(latencyMs=0),
#     )













import json
from dotenv import load_dotenv
load_dotenv()
from openai import AsyncOpenAI
from models import (
    ChatResponse, FinalResult, TraceResult, TraceRetrieved,
    MetaResult, DocumentItem, UserContext,
)
from tools import TOOL_FUNCTIONS, TOOL_DEFINITIONS

client = AsyncOpenAI()

SYSTEM_PROMPT = """You are a visa assistant chatbot for the MUSAFIR_IN market. You help users with visa-related questions.

RULES:
1. Answer ONLY based on data returned by your tools. Never make up visa information.
2. If no tool returns relevant data for a question, say you don't have information on that topic.
3. For destinations where hasSkusInPoc is false, you can mention the destination exists but say detailed visa information (pricing, documents, eligibility) is not currently available.
4. Use the user's context (nationality, residency, interests, etc.) when calling tools to get personalized results.
5. For ANY visa-related question about a specific country (eligibility, documents, pricing, processing time), you MUST call BOTH get_visa_skus AND get_market_rules. Always call both tools together — get_visa_skus gives you the available visa products (SKUs, pricing, processing time) and get_market_rules gives you eligibility, documents, and pricing adjustments.
6. For travel recommendations, call get_destinations with the user's interests.
7. If the question is not about visas or travel, politely refuse and say you can only help with visa-related questions.
8. Be concise and direct in your answers. Mention specific prices, processing times, and documents when available.
9. When mentioning prices, always include the currency (AED).
10. When listing documents, include the notes (e.g., "valid 6+ months" for passport).
11. When mentioning processing time, reference the specific SKU processing time.
12. Pass the user's purpose to both tools when known. If not explicitly stated, default to "tourist" for general visa questions.
13. For timeline queries (when travelInDays is provided), call get_destinations first, then call get_visa_skus for EACH destination that has hasSkusInPoc=true. Only recommend destinations where at least one SKU has minLeadTimeDays <= travelInDays.
"""


async def orchestrate(message: str, context: UserContext | None) -> ChatResponse:
    """Run the LLM tool-calling loop and build the structured response."""

    user_content = message
    if context:
        ctx_parts = []
        if context.nationality:
            ctx_parts.append(f"Nationality: {context.nationality}")
        if context.residencyCountry:
            ctx_parts.append(f"Residency country: {context.residencyCountry}")
        if context.travelMonth:
            ctx_parts.append(f"Travel month: {context.travelMonth}")
        if context.interests:
            ctx_parts.append(f"Interests: {', '.join(context.interests)}")
        if context.hasVisaOrPermitIn:
            ctx_parts.append(f"Holds visas/permits: {', '.join(context.hasVisaOrPermitIn)}")
        if context.travelGroup:
            ctx_parts.append(f"Travel group: {context.travelGroup}")
        if context.stayingWithFamily is not None:
            ctx_parts.append(f"Staying with family: {context.stayingWithFamily}")
        if context.purpose:
            ctx_parts.append(f"Purpose: {context.purpose}")
        # FIX BUG 4: surface travelInDays explicitly so LLM knows to filter
        if hasattr(context, "travelInDays") and context.travelInDays is not None:
            ctx_parts.append(f"Travel in days: {context.travelInDays}")
        if ctx_parts:
            user_content = f"[User Context: {'; '.join(ctx_parts)}]\n\n{message}"

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]

    all_tool_calls_results = []

    for _ in range(5):
        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto",
        )

        choice = response.choices[0]

        if choice.finish_reason == "stop" or not choice.message.tool_calls:
            answer_text = choice.message.content or ""
            break

        messages.append(choice.message)

        for tool_call in choice.message.tool_calls:
            fn_name = tool_call.function.name
            fn_args = json.loads(tool_call.function.arguments)

            fn = TOOL_FUNCTIONS.get(fn_name)
            result = fn(**fn_args) if fn else {"error": f"Unknown tool: {fn_name}"}

            all_tool_calls_results.append({
                "tool_name": fn_name,
                "args": fn_args,
                "result": result,
            })

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result),
            })
    else:
        answer_text = "I'm sorry, I couldn't process your request. Please try again."

    # Pass context into builder so it can apply timeline filtering
    travel_in_days = (
        getattr(context, "travelInDays", None) if context else None
    )
    return _build_response(answer_text, all_tool_calls_results, travel_in_days)


def _build_response(
    answer_text: str,
    tool_results: list[dict],
    travel_in_days: int | None = None,
) -> ChatResponse:
    """Assemble final, trace, and meta from collected tool call results."""

    # Destinations that arrived via get_visa_skus (have real lead-time data)
    sku_destinations: dict[str, int] = {}   # countryCode -> min minLeadTimeDays seen

    # Destinations that arrived via get_destinations (no lead-time data)
    discovery_destinations: set[str] = set()

    sku_codes: list[str] = []
    documents: list[DocumentItem] = []
    processing_time: int = 0
    min_lead_time: int | None = None        # FIX BUG 3: track minLeadTimeDays
    retrieved_skus: list[str] = []
    retrieved_configs: list[str] = []
    retrieved_knowledge: list[str] = []
    matched_rules: list[dict] = []
    applied_adjustments: list[dict] = []
    seen_rule_ids: set[str] = set()         # deduplicate rule entries

    for tc in tool_results:
        name = tc["tool_name"]
        result = tc["result"]

        if name == "get_visa_skus":
            for sku in result.get("skus", []):
                sku_codes.append(sku["skuCode"])
                retrieved_skus.append(sku["skuCode"])
                code = sku["countryCode"]

                lead = sku.get("minLeadTimeDays")

                # Track the minimum lead time across all returned SKUs
                if lead is not None:
                    # FIX BUG 3: capture minLeadTimeDays
                    if min_lead_time is None or lead < min_lead_time:
                        min_lead_time = lead
                    # Track per-destination minimum for timeline filtering
                    if code not in sku_destinations or lead < sku_destinations[code]:
                        sku_destinations[code] = lead

                if not processing_time:
                    processing_time = sku.get("processingTimeDays", 0)

        elif name == "get_destinations":
            for dest in result.get("destinations", []):
                discovery_destinations.add(dest["destinationCountryCode"])

        elif name == "get_market_rules":
            if "config_id" in result:
                retrieved_configs.append(result["config_id"])
                # Market rules destination always counts as confirmed
                sku_destinations.setdefault(result["country_code"], 0)

            for doc in result.get("documents", []):
                documents.append(DocumentItem(
                    docCode=doc["docCode"],
                    mandatory=doc["mandatory"],
                    notes=doc.get("notes"),
                ))

            # Visa-mode rules -> matchedRules
            for r in result.get("matched_visa_mode_rules", []):
                rid = r["ruleId"]
                if rid not in seen_rule_ids:
                    seen_rule_ids.add(rid)
                    matched_rules.append({"ruleId": rid})

            # Document rules -> matchedRules
            for r in result.get("matched_document_rules", []):
                rid = r["ruleId"]
                if rid not in seen_rule_ids:
                    seen_rule_ids.add(rid)
                    matched_rules.append({"ruleId": rid})

            # FIX BUG 1 + 2: pricing adjustments go to BOTH matchedRules AND
            # appliedAdjustments, and appliedAdjustments must carry the value.
            for a in result.get("pricing_adjustments", []):
                rid = a["ruleId"]

                # Add to matchedRules (FIX BUG 2)
                if rid not in seen_rule_ids:
                    seen_rule_ids.add(rid)
                    matched_rules.append({"ruleId": rid})

                # Add to appliedAdjustments WITH value (FIX BUG 1)
                value = a.get("value") or a.get("adjustment", {}).get("value")
                applied_adjustments.append({"ruleId": rid, "value": value})

        elif name == "get_knowledge":
            if "source_id" in result:
                retrieved_knowledge.append(result["source_id"])
                sku_destinations.setdefault(result["country_code"], 0)

    # FIX BUG 4: timeline filtering
    # If travelInDays is known, only keep destinations whose minimum SKU
    # lead time fits within the window. Destinations found only via
    # get_destinations (no SKU data) are excluded when filtering is active.
    if travel_in_days is not None:
        # Keep SKU-backed destinations that can meet the deadline
        valid = {
            code for code, lead in sku_destinations.items()
            if lead <= travel_in_days
        }
        # discovery_destinations (no SKU data) are dropped — we can't verify
        all_destinations = sorted(valid)
    else:
        # No timeline constraint: merge both sets
        all_destinations = sorted(sku_destinations.keys() | discovery_destinations)

    return ChatResponse(
        answerText=answer_text,
        final=FinalResult(
            destinations=all_destinations,
            skuCodes=sku_codes,
            documents=documents,
            processingTimeDays=processing_time,
            minLeadTimeDays=min_lead_time,   # FIX BUG 3
        ),
        trace=TraceResult(
            retrieved=TraceRetrieved(
                skuCodes=retrieved_skus,
                configIds=retrieved_configs,
                knowledgeSourceIds=retrieved_knowledge,
            ),
            matchedRules=matched_rules,
            appliedAdjustments=applied_adjustments,
        ),
        meta=MetaResult(latencyMs=0),
    )