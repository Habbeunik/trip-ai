"""LangGraph node functions: preference collection, search, itinerary, and feedback routing."""

import json
from typing import Any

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
from core.node_errors import llm_failure_state
from core.stream_events import emit_assistant_message, emit_structured, emit_token
from features.activities.tools import search_activities
from features.flights.tools import search_flights
from features.lodging.tools import search_hotels

_PREFERENCE_ORDER: tuple[str, ...] = (
    "origin",
    "destination",
    "departure_date",
    "return_date",
    "travelers",
    "budget_per_person_usd",
    "interests",
)


class _TripPreferences(BaseModel):
    """Explicit trip fields required when preference extraction is marked complete."""

    model_config = ConfigDict(extra="forbid")

    origin: str = Field(description="Departure city or airport code.")
    destination: str = Field(description="Trip destination city or region.")
    departure_date: str = Field(description="Departure date (YYYY-MM-DD preferred).")
    return_date: str = Field(description="Return date (YYYY-MM-DD preferred).")
    travelers: int = Field(description="Number of travelers.", ge=1)
    budget_per_person_usd: int = Field(description="Budget per person in USD.", ge=0)
    interests: list[str] = Field(
        default_factory=list,
        description="Interest tags such as food, hiking, museums (may be empty).",
    )


class _PreferenceExtraction(BaseModel):
    """Structured LLM output describing completeness and extracted trip preferences."""

    model_config = ConfigDict(extra="forbid")

    complete: bool = Field(
        description="True only when every required preference field is known from the conversation."
    )
    missing_field: str | None = Field(
        default=None,
        description="Single canonical field name still missing, or null if complete.",
    )
    follow_up_question: str | None = Field(
        default=None,
        description="One short, friendly question only for the missing_field; null if complete.",
    )
    preferences: _TripPreferences | None = Field(
        default=None,
        description="Populated only when complete is true; all trip fields filled.",
    )


class _ChangeIntent(BaseModel):
    """Structured LLM classification of whether the user wants itinerary changes."""

    model_config = ConfigDict(extra="forbid")

    wants_changes: bool = Field(
        description="True if the user wants to revise the trip; false if they are satisfied."
    )
    clarification_reply: str | None = Field(
        default=None,
        description="If intent is unclear, a brief question asking them to answer yes or no.",
    )


def _trip_llm() -> ChatOpenAI:
    """Instantiate the shared gpt-4o chat model used by all reasoning steps."""
    return ChatOpenAI(model="gpt-4o", temperature=0.2)


def _writer():
    return get_stream_writer()


def _stream_assistant_message(text: str) -> None:
    emit_assistant_message(_writer(), text)


def _messages_for_llm(messages: list[BaseMessage]) -> list[BaseMessage]:
    """Trim and normalize message history for reliable extraction prompts."""
    return list(messages)


def _normalize_preferences(raw: dict[str, Any]) -> dict[str, Any]:
    """Coerce extracted preference values into the canonical schema types."""
    interests = raw.get("interests", [])
    if isinstance(interests, str):
        interests = [interests]
    travelers = raw.get("travelers", 1)
    budget = raw.get("budget_per_person_usd", 0)
    return {
        "origin": str(raw["origin"]).strip(),
        "destination": str(raw["destination"]).strip(),
        "departure_date": str(raw["departure_date"]).strip(),
        "return_date": str(raw["return_date"]).strip(),
        "travelers": int(travelers),
        "budget_per_person_usd": int(budget),
        "interests": [str(x).strip() for x in interests if str(x).strip()],
    }


def collect_preferences_node(state: TripState) -> dict[str, Any]:
    """Parse the dialogue to fill trip preferences or ask for the next missing field only."""
    messages = state.get("messages") or []
    llm = _trip_llm().with_structured_output(_PreferenceExtraction)
    system = SystemMessage(
        content=(
            "You help extract trip planning preferences from the conversation. "
            "Required fields (in this order if asking): origin, destination, departure_date, "
            "return_date, travelers (integer), budget_per_person_usd (integer), interests (list of short tags like food, hiking, museums). "
            "If anything is missing, set complete=false, set missing_field to exactly one canonical key from that list, "
            "and write follow_up_question as a single friendly question for only that field. "
            "When everything is present, set complete=true, fill the preferences object with all fields, "
            "and leave missing_field and follow_up_question null."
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

    if extraction.complete and extraction.preferences:
        prefs = _normalize_preferences(extraction.preferences.model_dump())
        return {
            "preferences": prefs,
            "current_node": "search",
            "route_after_collect": "search",
            "resume_at_collect": False,
        }

    missing = extraction.missing_field
    if missing not in _PREFERENCE_ORDER:
        missing = "origin"
    question = extraction.follow_up_question or (
        f"Could you share your {missing.replace('_', ' ')}?"
    )
    structured = structured_data_for_preference_gap(pending_preference_key=missing)
    _stream_assistant_message(question)
    emit_structured(_writer(), structured.model_dump(mode="json"))
    return {
        "messages": [
            assistant_message_with_structured_data(question, structured),
        ],
        "current_node": "collect_preferences",
        "route_after_collect": "end",
        "resume_at_collect": False,
    }


def search_node(state: TripState) -> dict[str, Any]:
    """Run flight, hotel, and activity tools sequentially and stash structured mock results."""
    with log_node("search"):
        return _search_node(state)


def _search_node(state: TripState) -> dict[str, Any]:
    prefs = state.get("preferences") or {}
    origin = prefs["origin"]
    destination = prefs["destination"]
    dep = prefs["departure_date"]
    ret = prefs["return_date"]
    travelers = int(prefs["travelers"])
    interests = list(prefs.get("interests") or [])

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
    summary = "Here are updated flight, hotel, and activity options for your trip."
    _stream_assistant_message(summary)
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

    llm = _trip_llm()
    payload = {
        "preferences": prefs,
        "flights": flights,
        "hotels": hotels,
        "activities": activities,
    }
    system = SystemMessage(
        content=(
            "You are an expert travel planner. Using ONLY the provided JSON data, write a clear "
            "day-by-day itinerary string for the trip. Use this format:\n\n"
            "Day 1 — Arrival\n"
            "  Flight: [concise details: airline, times, price]\n"
            "  Hotel: [name, neighborhood, nightly rate, stars]\n"
            "  Evening: [one activity]\n"
            "Day 2 — Exploration\n"
            "  Morning: [activity]\n"
            "  Afternoon: [activity]\n"
            "  Evening: [activity]\n"
            "(Add more days if the stay spans additional full days between departure and return dates; "
            "infer night count from dates.)\n"
            "Keep prices in USD. Be specific but concise. Output plain text only, no JSON."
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
    """Attach the finalized itinerary and change-offer prompt as the latest assistant turn."""
    itinerary = (state.get("itinerary") or "").strip()
    body = f"{itinerary}\n\nWould you like to change anything?"
    prefs = state.get("preferences") or {}
    flights = state.get("flights") or []
    hotels = state.get("hotels") or []
    activities = state.get("activities") or []
    structured = structured_data_from_itinerary(
        prefs, itinerary, flights, hotels, activities
    )
    footer = "\n\nWould you like to change anything?"
    emit_token(_writer(), footer)
    emit_structured(_writer(), structured.model_dump(mode="json"))
    return {
        "messages": [assistant_message_with_structured_data(body, structured)],
        "current_node": "awaiting_feedback",
    }


def feedback_node(state: TripState) -> dict[str, Any]:
    """Interpret the user's reply after the itinerary to decide replanning versus ending the session."""
    messages = state.get("messages") or []
    llm = _trip_llm().with_structured_output(_ChangeIntent)
    system = SystemMessage(
        content=(
            "The assistant just showed a full trip itinerary and asked: 'Would you like to change anything?' "
            "Classify the user's latest message. wants_changes=true for yes, edits, or new constraints; "
            "wants_changes=false for no, looks good, or thanks. If unclear, set clarification_reply with "
            "one short sentence asking for a clear yes or no."
        )
    )
    try:
        intent = invoke_llm(
            "feedback",
            llm,
            [system, *_messages_for_llm(messages)],
            operation="change_intent_classification",
        )
    except TripMindError as err:
        return llm_failure_state(err, current_node="awaiting_feedback")

    if intent.clarification_reply:
        _stream_assistant_message(intent.clarification_reply)
        return {
            "messages": [AIMessage(content=intent.clarification_reply)],
            "current_node": "awaiting_feedback",
        }

    if intent.wants_changes:
        reply = (
            "Sure — tell me what you'd like to change (dates, city, budget, interests, or party size)."
        )
        _stream_assistant_message(reply)
        return {
            "messages": [AIMessage(content=reply)],
            "current_node": "collect_preferences",
            "resume_at_collect": True,
        }

    reply = "Wonderful — enjoy your trip! You can close the session whenever you're ready."
    _stream_assistant_message(reply)
    return {
        "messages": [AIMessage(content=reply)],
        "current_node": "done",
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
