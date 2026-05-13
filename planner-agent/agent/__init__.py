"""LangGraph agent package for TripMind."""

from .message_adapters import (
    STRUCTURED_TRIP_DATA_KEY,
    assistant_message_with_structured_data,
)
from .state import TripState
from .trip_structured_builders import (
    structured_data_for_preference_gap,
    structured_data_from_itinerary,
    structured_data_from_search_results,
    structured_data_lodging_subset,
)
from .nodes import (
    collect_preferences_node,
    draft_itinerary_node,
    feedback_node,
    present_node,
    route_after_collect,
    route_entry,
    search_node,
)

__all__ = [
    "STRUCTURED_TRIP_DATA_KEY",
    "TripState",
    "assistant_message_with_structured_data",
    "collect_preferences_node",
    "draft_itinerary_node",
    "feedback_node",
    "present_node",
    "route_after_collect",
    "route_entry",
    "search_node",
    "structured_data_for_preference_gap",
    "structured_data_from_itinerary",
    "structured_data_from_search_results",
    "structured_data_lodging_subset",
    "trip_planner_graph",
]


# Lazy export avoids import cycle: graph imports this package, so graph is not imported at init.
def __getattr__(name: str):
    """Load heavy graph export on first attribute access only."""
    if name == "trip_planner_graph":
        from .graph import trip_planner_graph

        return trip_planner_graph
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
