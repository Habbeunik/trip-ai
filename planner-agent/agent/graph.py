"""Compile the TripMind LangGraph workflow with checkpointed conversational state."""

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from agent import (
    TripState,
    collect_preferences_node,
    draft_itinerary_node,
    feedback_node,
    present_node,
    route_after_collect,
    route_entry,
    search_node,
)


def _build_trip_planner_graph():
    """Construct and compile the stateful trip planning graph with routing helpers."""
    builder = StateGraph(TripState)
    builder.add_node("collect_preferences", collect_preferences_node)
    builder.add_node("search", search_node)
    builder.add_node("draft_itinerary", draft_itinerary_node)
    builder.add_node("present", present_node)
    builder.add_node("feedback", feedback_node)
    builder.add_conditional_edges(
        START,
        route_entry,
        {
            "collect_preferences": "collect_preferences",
            "feedback": "feedback",
        },
    )
    builder.add_conditional_edges(
        "collect_preferences",
        route_after_collect,
        {
            "search": "search",
            "end": END,
        },
    )
    builder.add_edge("search", "draft_itinerary")
    builder.add_edge("draft_itinerary", "present")
    builder.add_edge("present", END)
    builder.add_edge("feedback", END)
    return builder.compile(checkpointer=MemorySaver())


trip_planner_graph = _build_trip_planner_graph()
