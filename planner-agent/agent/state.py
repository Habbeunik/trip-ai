"""Shared LangGraph state shape for the trip planner agent."""

from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class TripState(TypedDict, total=False):
    """Holds conversation, preferences, tool results, itinerary, and routing hints."""

    messages: Annotated[list[BaseMessage], add_messages]
    preferences: dict
    destination_brief: dict
    flights: list[dict]
    hotels: list[dict]
    activities: list[dict]
    itinerary: str
    current_node: str
    route_after_collect: str
    resume_at_collect: bool
    vibe_prompted: bool
