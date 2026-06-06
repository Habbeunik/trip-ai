"""LangGraph node functions: preference collection, search, itinerary, and feedback routing."""

import json
from typing import Any, Literal

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.config import get_stream_writer
from pydantic import BaseModel, ConfigDict, Field

from agent import (
    TripState,
    assistant_message_with_structured_data,
    structured_data_for_preference_gap,
    structured_data_from_itinerary,
    structured_data_from_search_results,
)
from core.errors import TripMindError
from core.llm_gateway import invoke_llm, stream_llm_text
from core.log_context import log_node
from core.logging_config import get_logger
from core.models import chat_model
from core.narration import narrate_stream
from core.node_errors import llm_failure_state
from core.stream_events import (
    emit_assistant_message,
    emit_structured,
    emit_suggested_replies,
    emit_token,
)
from features.activities.tools import search_activities
from features.budget.estimate import estimate_trip_cost
from features.destination.knowledge import generate_destination_brief
from features.destination.schema import DestinationBrief
from features.destination.suggestions import suggest_destinations
from features.flights.tools import search_flights
from features.local_intel.knowledge import generate_local_intel
from features.lodging.tools import search_hotels
from features.packing.knowledge import generate_packing_list
from features.phrases.knowledge import generate_phrasebook

logger = get_logger("agent.nodes")

# Only these block planning; everything else is optional and may be inferred.
_REQUIRED_PREFERENCE_ORDER: tuple[str, ...] = (
    "origin",
    "destination",
    "departure_date",
)

# Friendly, tappable vibe choices offered once before planning.
_VIBE_OPTIONS: tuple[str, ...] = (
    "Relaxing",
    "Adventurous",
    "Romantic",
    "Family-friendly",
    "Cultural",
    "Budget-friendly",
)

# Quick-reply menu surfaced with the finished itinerary.
_FEEDBACK_MENU: tuple[str, ...] = (
    "Change something",
    "Packing list",
    "Local phrases",
    "Local tips",
    "Budget check",
    "Swap hotel",
    "Other options",
    "Looks good",
)


class _TripPreferences(BaseModel):
    """Trip fields extracted from the conversation; optional ones may be left unset."""

    model_config = ConfigDict(extra="forbid")

    origin: str = Field(description="Departure city or airport code.")
    destination: str = Field(description="Trip destination city or region.")
    departure_date: str = Field(description="Departure date (YYYY-MM-DD preferred).")
    return_date: str | None = Field(
        default=None,
        description="Return date (YYYY-MM-DD); null if the traveler hasn't decided.",
    )
    travelers: int = Field(
        default=1,
        description="Number of travelers; default 1 when unstated.",
        ge=1,
    )
    budget_per_person_usd: int | None = Field(
        default=None,
        description="Budget per person in USD; null if not provided.",
        ge=0,
    )
    interests: list[str] = Field(
        default_factory=list,
        description="Interest tags such as food, hiking, museums (may be empty).",
    )
    vibe: str | None = Field(
        default=None,
        description="Overall trip vibe if stated (e.g. relaxing, adventurous, romantic); null otherwise.",
    )


class _PreferenceExtraction(BaseModel):
    """Structured LLM output describing completeness and extracted trip preferences."""

    model_config = ConfigDict(extra="forbid")

    complete: bool = Field(
        description=(
            "True once origin, destination, and departure_date are known. Optional fields "
            "(return_date, travelers, budget_per_person_usd, interests) must NOT block completion."
        )
    )
    destination_so_far: str | None = Field(
        default=None,
        description=(
            "Best-known destination city or region from the conversation so far, even when other "
            "fields are still missing; null if the destination is not known yet."
        ),
    )
    wants_destination_ideas: bool = Field(
        default=False,
        description=(
            "True when the destination is unknown AND the traveler is open to suggestions "
            "(e.g. 'surprise me', 'anywhere warm', 'not sure', 'you pick')."
        ),
    )
    missing_field: str | None = Field(
        default=None,
        description=(
            "One required field still missing (origin, destination, or departure_date), "
            "or null when all required fields are known."
        ),
    )
    follow_up_question: str | None = Field(
        default=None,
        description="One short, friendly question only for the missing_field; null if complete.",
    )
    preferences: _TripPreferences | None = Field(
        default=None,
        description="Populated when complete is true; required fields filled, optional ones as known.",
    )


_FeedbackAction = Literal[
    "change_plan",
    "packing_list",
    "phrasebook",
    "local_intel",
    "budget",
    "swap_lodging",
    "swap_flights",
    "variants",
    "finish",
    "unclear",
]


class _FeedbackIntent(BaseModel):
    """Structured LLM classification of what the traveler wants after seeing the itinerary."""

    model_config = ConfigDict(extra="forbid")

    action: _FeedbackAction = Field(
        description=(
            "What the traveler is asking for: change_plan (edit trip), packing_list, phrasebook "
            "(local phrases), local_intel (safety/etiquette/hidden gems/day trips), budget (cost check), "
            "swap_lodging (different hotels), swap_flights (different flights), variants (alternative "
            "itinerary styles), finish (satisfied/done), or unclear."
        )
    )
    clarification_reply: str | None = Field(
        default=None,
        description="Only when action=unclear: one short sentence asking what they'd like to do.",
    )


def _trip_llm() -> ChatOpenAI:
    """Low-temperature chat model used for reliable structured extraction."""
    return chat_model(temperature=0.2)


def _writer():
    return get_stream_writer()


def _stream_assistant_message(text: str) -> None:
    emit_assistant_message(_writer(), text)


def _brief_from_state(state: TripState) -> DestinationBrief | None:
    """Reconstruct a cached DestinationBrief from state, if one was stored."""
    data = state.get("destination_brief")
    return DestinationBrief.model_validate(data) if data else None


def _options_for_narration(structured: Any) -> dict[str, Any]:
    """Compact, grounded option lists so the LLM can pick standouts itself.

    We hand over the real options (minus heavy fields) and let the model infer which is
    cheapest, best value, or most popular rather than computing it deterministically.
    """

    def trim(options: list[Any] | None) -> list[dict[str, Any]]:
        return [
            opt.model_dump(mode="json", exclude={"record", "media"})
            for opt in (options or [])
        ]

    return {
        "flights": trim(structured.flight_options),
        "hotels": trim(structured.lodging_options),
        "activities": trim(structured.activity_options),
    }


def _narrate_text(
    node: str,
    *,
    instruction: str,
    fallback: str,
    context: dict[str, Any] | None = None,
    temperature: float = 0.7,
) -> str:
    """Stream a grounded reply as tokens and return the full text.

    Falls back to a plain message if narration fails (e.g. provider error), so a
    talking phase never crashes the turn.
    """
    try:
        parts: list[str] = []
        for chunk in narrate_stream(
            node,
            instruction=instruction,
            context=context,
            temperature=temperature,
        ):
            parts.append(chunk)
            emit_token(_writer(), chunk)
        text = "".join(parts).strip()
        if text:
            return text
    except TripMindError as err:
        logger.warning("narration_failed node=%s code=%s detail=%s", node, err.code, err.detail)

    _stream_assistant_message(fallback)
    return fallback


def _collect_instruction(
    missing: str, destination: str | None, brief: DestinationBrief | None
) -> str:
    """Build the narration task for the next preference question."""
    field = missing.replace("_", " ")
    if missing == "interests" and brief is not None and brief.suggested_interest_tags:
        tags = ", ".join(brief.suggested_interest_tags[:5])
        return (
            f"Share one vivid, welcoming detail about {destination} from the context, then suggest "
            f"a few things it is great for (such as: {tags}) and ask what kind of activities appeal to them."
        )
    if destination and brief is not None:
        return (
            f"Share one short, delightful detail about {destination} from the context, then warmly "
            f"ask the traveler for their {field}. Ask for only this one detail."
        )
    return (
        f"Warmly and briefly ask the traveler for their {field}. Ask for only this one detail."
    )


def _messages_for_llm(messages: list[BaseMessage]) -> list[BaseMessage]:
    """Trim and normalize message history for reliable extraction prompts."""
    return list(messages)


def _normalize_preferences(raw: dict[str, Any]) -> dict[str, Any]:
    """Coerce extracted preference values into the canonical schema types.

    Optional fields (return_date, budget, interests) stay None/empty when unknown so the
    planner can fill the gaps from the model's own travel knowledge.
    """
    interests = raw.get("interests") or []
    if isinstance(interests, str):
        interests = [interests]
    travelers = raw.get("travelers") or 1
    budget = raw.get("budget_per_person_usd")
    return_date = raw.get("return_date")
    vibe = raw.get("vibe")
    return {
        "origin": str(raw["origin"]).strip(),
        "destination": str(raw["destination"]).strip(),
        "departure_date": str(raw["departure_date"]).strip(),
        "return_date": str(return_date).strip() if return_date else None,
        "travelers": int(travelers),
        "budget_per_person_usd": int(budget) if budget is not None else None,
        "interests": [str(x).strip() for x in interests if str(x).strip()],
        "vibe": str(vibe).strip() if vibe else None,
    }


def collect_preferences_node(state: TripState) -> dict[str, Any]:
    """Parse the dialogue to fill trip preferences or ask for the next missing field only."""
    messages = state.get("messages") or []
    llm = _trip_llm().with_structured_output(_PreferenceExtraction)
    system = SystemMessage(
        content=(
            "You help extract trip planning preferences from the conversation. "
            "REQUIRED fields (ask only for these, in this order): origin, destination, departure_date. "
            "OPTIONAL fields — capture them if the traveler mentions them, but NEVER ask for them and "
            "NEVER let them block completion: return_date, travelers (integer, default 1), "
            "budget_per_person_usd (integer), interests (list of short tags like food, hiking, museums), "
            "vibe (overall feel like relaxing/adventurous/romantic). "
            "If a required field is missing, set complete=false, set missing_field to exactly one of "
            "origin/destination/departure_date, and write follow_up_question as a single friendly question for only that field. "
            "Always set destination_so_far to the best-known destination mentioned, even when other fields are still missing. "
            "Set wants_destination_ideas=true ONLY when the destination is unknown and the traveler is open to "
            "suggestions (e.g. 'surprise me', 'anywhere warm', 'not sure', 'you pick'). "
            "Once origin, destination, and departure_date are known, set complete=true, fill the preferences object "
            "(optional fields as known or left null/default), and leave missing_field and follow_up_question null."
        )
    )
    try:
        extraction = invoke_llm(
            "collect_preferences",
            llm,
            [system, *_messages_for_llm(messages)],
            operation="structured_preference_extraction",
        )
    except TripMindError as err:
        return llm_failure_state(
            err,
            current_node="collect_preferences",
            route_after_collect="end",
        )

    # Resolve the destination known so far so we can enrich the conversation early.
    if extraction.complete and extraction.preferences:
        destination = extraction.preferences.destination.strip() or None
    else:
        destination = (extraction.destination_so_far or "").strip() or None

    # "Surprise me": destination unknown and the traveler is open to ideas.
    if not destination and extraction.wants_destination_ideas:
        return _suggest_destinations_turn(extraction)

    # Generate the destination brief once, then cache it on state for later turns/nodes.
    brief = _brief_from_state(state)
    new_brief_dict: dict[str, Any] | None = None
    if destination and brief is None:
        brief = generate_destination_brief(destination)
        if brief is not None:
            new_brief_dict = brief.model_dump(mode="json")

    if extraction.complete and extraction.preferences:
        prefs = _normalize_preferences(extraction.preferences.model_dump())

        # Vibe gate: offer a one-time vibe choice before planning (skippable).
        if not prefs.get("vibe") and not state.get("vibe_prompted"):
            return _ask_vibe_turn(prefs, brief, new_brief_dict)

        update: dict[str, Any] = {
            "preferences": prefs,
            "current_node": "search",
            "route_after_collect": "search",
            "resume_at_collect": False,
        }
        if new_brief_dict is not None:
            update["destination_brief"] = new_brief_dict
        return update

    missing = extraction.missing_field
    if missing not in _REQUIRED_PREFERENCE_ORDER:
        missing = "destination" if not destination else "departure_date"
    fallback_question = extraction.follow_up_question or (
        f"Could you share your {missing.replace('_', ' ')}?"
    )

    context: dict[str, Any] = {}
    if destination:
        context["destination"] = destination
    if brief is not None:
        context["destination_brief"] = brief.model_dump(mode="json")

    question = _narrate_text(
        "collect_preferences_reply",
        instruction=_collect_instruction(missing, destination, brief),
        fallback=fallback_question,
        context=context or None,
    )

    structured = structured_data_for_preference_gap(pending_preference_key=missing)
    emit_structured(_writer(), structured.model_dump(mode="json"))
    # Offer interest chips when asking about interests-adjacent context.
    if brief is not None and brief.suggested_interest_tags:
        emit_suggested_replies(_writer(), list(brief.suggested_interest_tags[:6]))
    update = {
        "messages": [
            assistant_message_with_structured_data(question, structured),
        ],
        "current_node": "collect_preferences",
        "route_after_collect": "end",
        "resume_at_collect": False,
    }
    if new_brief_dict is not None:
        update["destination_brief"] = new_brief_dict
    return update


def _suggest_destinations_turn(extraction: "_PreferenceExtraction") -> dict[str, Any]:
    """Propose a few destinations (surprise-me) and pause for the traveler to choose."""
    prefs = extraction.preferences
    ideas = suggest_destinations(
        origin=getattr(prefs, "origin", None) if prefs else None,
        interests=getattr(prefs, "interests", None) if prefs else None,
        budget_per_person_usd=getattr(prefs, "budget_per_person_usd", None) if prefs else None,
        when=getattr(prefs, "departure_date", None) if prefs else None,
        travelers=getattr(prefs, "travelers", None) if prefs else None,
    )
    fallback = "Tell me what you're in the mood for and I'll suggest a destination."
    reply = _narrate_text(
        "destination_ideas_reply",
        instruction=(
            "The traveler is open to ideas. Warmly present these candidate destinations and the reason "
            "each fits, then invite them to pick one or share more preferences."
        ),
        fallback=fallback,
        context={"ideas": [idea.model_dump() for idea in ideas]} if ideas else None,
        temperature=0.8,
    )
    structured = structured_data_for_preference_gap(pending_preference_key="destination")
    emit_structured(_writer(), structured.model_dump(mode="json"))
    if ideas:
        emit_suggested_replies(_writer(), [idea.name for idea in ideas])
    return {
        "messages": [assistant_message_with_structured_data(reply, structured)],
        "current_node": "collect_preferences",
        "route_after_collect": "end",
        "resume_at_collect": False,
    }


def _ask_vibe_turn(
    prefs: dict[str, Any],
    brief: DestinationBrief | None,
    new_brief_dict: dict[str, Any] | None,
) -> dict[str, Any]:
    """Offer a one-time trip-vibe choice with chips, then resume planning next turn."""
    context: dict[str, Any] = {"destination": prefs.get("destination"), "vibe_options": list(_VIBE_OPTIONS)}
    if brief is not None:
        context["destination_brief"] = brief.model_dump(mode="json")
    question = _narrate_text(
        "vibe_reply",
        instruction=(
            "Ask the traveler what overall vibe they want for this trip, offering the listed options as "
            "examples. Keep it to one friendly sentence and mention they can skip this."
        ),
        fallback="What's the vibe for this trip — relaxing, adventurous, romantic, or something else? (You can skip.)",
        context=context,
    )
    structured = structured_data_for_preference_gap(pending_preference_key="vibe")
    emit_structured(_writer(), structured.model_dump(mode="json"))
    emit_suggested_replies(_writer(), list(_VIBE_OPTIONS))
    update: dict[str, Any] = {
        "preferences": prefs,
        "messages": [assistant_message_with_structured_data(question, structured)],
        "current_node": "collect_preferences",
        "route_after_collect": "end",
        "resume_at_collect": False,
        "vibe_prompted": True,
    }
    if new_brief_dict is not None:
        update["destination_brief"] = new_brief_dict
    return update


def search_node(state: TripState) -> dict[str, Any]:
    """Run flight, hotel, and activity tools sequentially and stash structured mock results."""
    with log_node("search"):
        return _search_node(state)


def _search_node(state: TripState) -> dict[str, Any]:
    prefs = state.get("preferences") or {}
    origin = prefs["origin"]
    destination = prefs["destination"]
    dep = prefs["departure_date"]
    # Optional fields: fall back gracefully when the traveler didn't specify them.
    ret = prefs.get("return_date") or "flexible"
    travelers = int(prefs.get("travelers") or 1)
    interests = list(prefs.get("interests") or [])

    brief = _brief_from_state(state)
    # No stated interests: lean on the model's destination knowledge to seed activity search.
    if not interests and brief is not None and brief.suggested_interest_tags:
        interests = list(brief.suggested_interest_tags[:5])

    flights = search_flights.invoke(
        {"origin": origin, "destination": destination, "date": dep, "travelers": travelers}
    )
    hotels = search_hotels.invoke(
        {
            "destination": destination,
            "checkin": dep,
            "checkout": ret,
            "guests": travelers,
        }
    )
    activities = search_activities.invoke(
        {"destination": destination, "interests": interests}
    )

    structured = structured_data_from_search_results(
        prefs, flights, hotels, activities
    )
    summary = _narrate_text(
        "search_reply",
        instruction=(
            "Warmly tell the traveler you have pulled together options. From the options in the context, "
            "decide yourself which flight is the best value, which stay stands out, and which activity is "
            "most appealing, and mention each with its real figures (prices/times/names from the data only). "
            "Then say you'll turn these into a day-by-day plan next."
        ),
        fallback="Here are flight, hotel, and activity options for your trip.",
        context={"destination": destination, "options": _options_for_narration(structured)},
    )
    emit_structured(_writer(), structured.model_dump(mode="json"))
    return {
        "flights": flights,
        "hotels": hotels,
        "activities": activities,
        "current_node": "draft_itinerary",
        "messages": [assistant_message_with_structured_data(summary, structured)],
    }


def draft_itinerary_node(state: TripState) -> dict[str, Any]:
    """Synthesize flights, hotels, and activities into a day-by-day markdown itinerary string."""
    prefs = state.get("preferences") or {}
    flights = state.get("flights") or []
    hotels = state.get("hotels") or []
    activities = state.get("activities") or []
    brief = _brief_from_state(state)

    llm = chat_model(temperature=0.7)
    payload = {
        "preferences": prefs,
        "flights": flights,
        "hotels": hotels,
        "activities": activities,
        "destination_brief": brief.model_dump(mode="json") if brief is not None else None,
    }
    system = SystemMessage(
        content=(
            "You are TripMind, an expert and warm travel planner. Use the concrete options in the JSON "
            "(flights, hotels, activities, and their prices) EXACTLY as given — never invent flights, "
            "hotels, ratings, or prices. You MAY draw on your own general travel knowledge to enrich the "
            "plan and to fill gaps the traveler left open: suggest a sensible trip length and note the "
            "dates are flexible when return_date is missing or 'flexible', recommend balanced mid-range "
            "choices when no budget is given, and propose well-known local experiences when activities are "
            "thin — clearly framing such additions as friendly suggestions. "
            "Open with one short, friendly line that sets the scene using the destination_brief (weather, "
            "what it's known for). Then use this format:\n\n"
            "Day 1 — Arrival\n"
            "  Flight: [concise details: airline, times, price]\n"
            "  Hotel: [name, neighborhood, nightly rate, stars]\n"
            "  Evening: [one activity]\n"
            "Day 2 — Exploration\n"
            "  Morning: [activity]\n"
            "  Afternoon: [activity]\n"
            "  Evening: [activity]\n"
            "(Add days to match the stay; infer night count from the dates, or suggest a reasonable "
            "length when the return date is flexible.)\n"
            "Decide yourself which flight, hotel, and activities are the best fit from the options, and "
            "match the trip's overall vibe (preferences.vibe) in the pace and choice of activities. "
            "Keep prices in USD. Be specific, warm, and concise. Output plain text only, no JSON."
        )
    )
    human = HumanMessage(content=json.dumps(payload, default=str))
    parts: list[str] = []
    try:
        for chunk_text in stream_llm_text(
            "draft_itinerary",
            llm,
            [system, human],
            operation="itinerary_generation",
        ):
            parts.append(chunk_text)
            emit_token(_writer(), chunk_text)
    except TripMindError as err:
        return llm_failure_state(err, current_node="search")

    text = "".join(parts).strip()

    return {
        "itinerary": text,
        "current_node": "present",
    }


def present_node(state: TripState) -> dict[str, Any]:
    """Attach the finalized itinerary and a warm change-offer prompt as the latest assistant turn."""
    itinerary = (state.get("itinerary") or "").strip()
    prefs = state.get("preferences") or {}
    flights = state.get("flights") or []
    hotels = state.get("hotels") or []
    activities = state.get("activities") or []
    structured = structured_data_from_itinerary(
        prefs, itinerary, flights, hotels, activities
    )

    # The itinerary text already streamed during drafting; separate the closing remark.
    emit_token(_writer(), "\n\n")
    closing = _narrate_text(
        "present_reply",
        instruction=(
            "Add a short, warm closing remark about the trip to this destination, then ask if they'd "
            "like to change anything (dates, city, budget, interests, or party size)."
        ),
        fallback="Would you like to change anything?",
        context={"destination": prefs.get("destination")},
    )
    body = f"{itinerary}\n\n{closing}"
    emit_structured(_writer(), structured.model_dump(mode="json"))
    emit_suggested_replies(_writer(), list(_FEEDBACK_MENU))
    return {
        "messages": [assistant_message_with_structured_data(body, structured)],
        "current_node": "awaiting_feedback",
    }


def feedback_node(state: TripState) -> dict[str, Any]:
    """Route the traveler's post-itinerary request: edit, extras, swaps, variants, or finish."""
    with log_node("feedback"):
        return _feedback_node(state)


def _feedback_node(state: TripState) -> dict[str, Any]:
    messages = state.get("messages") or []
    llm = _trip_llm().with_structured_output(_FeedbackIntent)
    system = SystemMessage(
        content=(
            "The assistant just showed a full trip itinerary plus extra options. Classify the traveler's "
            "latest message into one action: change_plan (edit dates/city/budget/interests/party size), "
            "packing_list, phrasebook (local phrases/language), local_intel (safety, etiquette, visa/entry, "
            "hidden gems, day trips), budget (cost/affordability check), swap_lodging (see other hotels), "
            "swap_flights (see other flights), variants (alternative itinerary styles/other options), "
            "finish (satisfied, looks good, thanks), or unclear. For unclear, set clarification_reply."
        )
    )
    try:
        intent = invoke_llm(
            "feedback",
            llm,
            [system, *_messages_for_llm(messages)],
            operation="feedback_intent_classification",
        )
    except TripMindError as err:
        return llm_failure_state(err, current_node="awaiting_feedback")

    prefs = state.get("preferences") or {}
    destination = prefs.get("destination")
    action = intent.action

    if action == "change_plan":
        reply = _narrate_text(
            "feedback_reply",
            instruction=(
                "Warmly invite the traveler to tell you what they'd like to change — dates, city, "
                "budget, interests, or party size."
            ),
            fallback="Sure — tell me what you'd like to change (dates, city, budget, interests, or party size).",
            context={"destination": destination} if destination else None,
        )
        return {
            "messages": [AIMessage(content=reply)],
            "current_node": "collect_preferences",
            "resume_at_collect": True,
        }

    if action == "finish":
        reply = _narrate_text(
            "feedback_reply",
            instruction=(
                "Give a warm, brief farewell wishing the traveler a wonderful trip, and let them know "
                "they can close the session whenever they're ready."
            ),
            fallback="Wonderful — enjoy your trip! You can close the session whenever you're ready.",
            context={"destination": destination} if destination else None,
        )
        return {"messages": [AIMessage(content=reply)], "current_node": "done"}

    if action == "packing_list":
        return _handle_packing(state, prefs)
    if action == "phrasebook":
        return _handle_phrasebook(prefs)
    if action == "local_intel":
        return _handle_local_intel(prefs)
    if action == "budget":
        return _handle_budget(state, prefs)
    if action == "swap_lodging":
        return _handle_swap(state, prefs, which="lodging")
    if action == "swap_flights":
        return _handle_swap(state, prefs, which="flights")
    if action == "variants":
        return _handle_variants(state, prefs)

    # unclear
    reply = _narrate_text(
        "feedback_reply",
        instruction=(
            "Briefly let the traveler know what you can help with next — edit the plan, a packing list, "
            "local phrases, local tips, a budget check, swapping the hotel or flights, or other options."
        ),
        fallback=intent.clarification_reply or "Would you like to change anything, or see extras like a packing list?",
        context={"options": list(_FEEDBACK_MENU)},
    )
    emit_suggested_replies(_writer(), list(_FEEDBACK_MENU))
    return {"messages": [AIMessage(content=reply)], "current_node": "awaiting_feedback"}


def _extra_turn(reply: str) -> dict[str, Any]:
    """Wrap an on-demand extra: keep the session at the feedback menu."""
    emit_suggested_replies(_writer(), list(_FEEDBACK_MENU))
    return {
        "messages": [AIMessage(content=reply)],
        "current_node": "awaiting_feedback",
    }


def _handle_packing(state: TripState, prefs: dict[str, Any]) -> dict[str, Any]:
    """Generate and narrate a destination-aware packing list."""
    packing = generate_packing_list(
        destination=prefs.get("destination") or "",
        departure_date=prefs.get("departure_date"),
        return_date=prefs.get("return_date"),
        activities=state.get("activities") or [],
        vibe=prefs.get("vibe"),
    )
    reply = _narrate_text(
        "packing_reply",
        instruction=(
            "Present this packing list in a warm, organized way (short grouped lines). Use only the "
            "items in the context."
        ),
        fallback="Pack light layers, comfortable shoes, your documents, and any chargers/adapters you'll need.",
        context={"packing_list": packing.model_dump()} if packing else None,
    )
    return _extra_turn(reply)


def _handle_phrasebook(prefs: dict[str, Any]) -> dict[str, Any]:
    """Generate and narrate a short local phrasebook."""
    book = generate_phrasebook(prefs.get("destination") or "")
    reply = _narrate_text(
        "phrasebook_reply",
        instruction=(
            "Present these handy local phrases warmly. Show each as 'meaning — local (pronunciation)'. "
            "Use only the phrases in the context."
        ),
        fallback="A friendly 'hello', 'please', and 'thank you' in the local language go a long way!",
        context={"phrasebook": book.model_dump()} if book else None,
    )
    return _extra_turn(reply)


def _handle_local_intel(prefs: dict[str, Any]) -> dict[str, Any]:
    """Generate and narrate practical local intel (entry, safety, gems, day trips)."""
    intel = generate_local_intel(prefs.get("destination") or "")
    reply = _narrate_text(
        "local_intel_reply",
        instruction=(
            "Share these local tips warmly and clearly, grouped (entry, safety, etiquette, hidden gems, "
            "day trips). Use only what's in the context, and remind them to confirm entry/visa rules with "
            "official sources."
        ),
        fallback="Carry a little local cash, keep copies of your documents, and check official sources for entry rules.",
        context={"local_intel": intel.model_dump()} if intel else None,
    )
    return _extra_turn(reply)


def _handle_budget(state: TripState, prefs: dict[str, Any]) -> dict[str, Any]:
    """Estimate trip cost from real option prices and narrate it."""
    estimate = estimate_trip_cost(
        prefs,
        state.get("flights") or [],
        state.get("hotels") or [],
        state.get("activities") or [],
    )
    reply = _narrate_text(
        "budget_reply",
        instruction=(
            "Give a friendly budget read-out using ONLY the figures in the context (cheapest flight, "
            "nightly rate × nights, activities, estimated total). If a budget is present, say whether "
            "they're over or under and by how much, and suggest one practical adjustment if over."
        ),
        fallback="I can sketch a rough budget once we have flight and hotel options to total up.",
        context={"estimate": estimate},
    )
    return _extra_turn(reply)


def _handle_swap(state: TripState, prefs: dict[str, Any], *, which: str) -> dict[str, Any]:
    """Re-run a single vertical (lodging or flights) and present fresh options."""
    destination = prefs["destination"]
    dep = prefs["departure_date"]
    ret = prefs.get("return_date") or "flexible"
    travelers = int(prefs.get("travelers") or 1)

    if which == "lodging":
        hotels = search_hotels.invoke(
            {"destination": destination, "checkin": dep, "checkout": ret, "guests": travelers}
        )
        structured = structured_data_from_search_results(
            prefs, state.get("flights") or [], hotels, state.get("activities") or []
        )
        reply = _narrate_text(
            "swap_lodging_reply",
            instruction=(
                "Present these hotel options warmly; from the data decide which is best value and which "
                "is the upgrade pick, using only the real names/prices. Invite them to pick one or keep the plan."
            ),
            fallback="Here are some other places to stay for your trip.",
            context={"hotels": _options_for_narration(structured)["hotels"]},
        )
        emit_structured(_writer(), structured.model_dump(mode="json"))
        emit_suggested_replies(_writer(), list(_FEEDBACK_MENU))
        return {
            "hotels": hotels,
            "messages": [assistant_message_with_structured_data(reply, structured)],
            "current_node": "awaiting_feedback",
        }

    flights = search_flights.invoke(
        {"origin": prefs["origin"], "destination": destination, "date": dep, "travelers": travelers}
    )
    structured = structured_data_from_search_results(
        prefs, flights, state.get("hotels") or [], state.get("activities") or []
    )
    reply = _narrate_text(
        "swap_flights_reply",
        instruction=(
            "Present these flight options warmly; from the data point out the best value and the fastest, "
            "using only the real airlines/times/prices. Invite them to pick one or keep the plan."
        ),
        fallback="Here are some other flight options for your trip.",
        context={"flights": _options_for_narration(structured)["flights"]},
    )
    emit_structured(_writer(), structured.model_dump(mode="json"))
    emit_suggested_replies(_writer(), list(_FEEDBACK_MENU))
    return {
        "flights": flights,
        "messages": [assistant_message_with_structured_data(reply, structured)],
        "current_node": "awaiting_feedback",
    }


def _handle_variants(state: TripState, prefs: dict[str, Any]) -> dict[str, Any]:
    """Stream a short comparison of alternative itinerary styles."""
    brief = _brief_from_state(state)
    structured = structured_data_from_search_results(
        prefs,
        state.get("flights") or [],
        state.get("hotels") or [],
        state.get("activities") or [],
    )
    context = {
        "destination": prefs.get("destination"),
        "destination_brief": brief.model_dump(mode="json") if brief is not None else None,
        "options": _options_for_narration(structured),
    }
    reply = _narrate_text(
        "variants_reply",
        instruction=(
            "Offer three short alternative trip styles for this destination — Budget, Comfort, and "
            "Adventure — each as 2-3 sentences highlighting which real flight/hotel/activities from the "
            "options it would lean on (use only real names/figures). End by asking which style they prefer."
        ),
        fallback="I can tailor a Budget, Comfort, or Adventure version — which sounds best?",
        context=context,
        temperature=0.8,
    )
    emit_suggested_replies(_writer(), ["Budget", "Comfort", "Adventure", "Keep current plan"])
    return {
        "messages": [AIMessage(content=reply)],
        "current_node": "awaiting_feedback",
    }


def route_entry(state: TripState) -> str:
    """Pick the first executable node based on whether we owe a reply about the itinerary."""
    if state.get("current_node") == "awaiting_feedback":
        return "feedback"
    return "collect_preferences"


def route_after_collect(state: TripState) -> str:
    """Branch after preference collection either into search or pause for the user's answer."""
    step = state.get("route_after_collect") or "end"
    return step if step in {"search", "end"} else "end"
