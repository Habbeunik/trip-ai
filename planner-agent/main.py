"""Terminal entrypoint that drives the TripMind LangGraph agent."""

import json
import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
os.chdir(_ROOT)

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from agent import STRUCTURED_TRIP_DATA_KEY, trip_planner_graph

_THREAD_ID = "tripmind-terminal-session"


def _print_new_assistant_messages(previous: list[BaseMessage], current: list[BaseMessage]) -> None:
    """Render assistant turns that appeared since the last graph invocation."""
    if len(current) <= len(previous):
        return
    for msg in current[len(previous) :]:
        if not isinstance(msg, AIMessage):
            continue
        if msg.content:
            text = msg.content if isinstance(msg.content, str) else str(msg.content)
            print(f"\nTripMind:\n{text}\n")
        trip_blob = msg.additional_kwargs.get(STRUCTURED_TRIP_DATA_KEY)
        if trip_blob is not None:
            print("[trip_structured_data]\n")
            print(json.dumps(trip_blob, indent=2, ensure_ascii=False))
            print()


def main() -> None:
    """Run the interactive terminal loop until the user finishes or interrupts."""
    load_dotenv()
    if not os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY") == "your_key_here":
        print("Set a valid OPENAI_API_KEY in .env before running TripMind.")
        sys.exit(1)

    print("TripMind — AI Trip Planner")
    print("Describe your trip; answer follow-ups when asked. Ctrl+C to exit.\n")

    config = {"configurable": {"thread_id": _THREAD_ID}}
    prior_messages: list[BaseMessage] = []

    try:
        while True:
            user_text = input("You: ").strip()
            if not user_text:
                continue

            result = trip_planner_graph.invoke(
                {"messages": [HumanMessage(content=user_text)]},
                config,
            )
            messages = list(result.get("messages") or [])
            _print_new_assistant_messages(prior_messages, messages)
            prior_messages = messages

            if result.get("current_node") == "done":
                break
    except KeyboardInterrupt:
        print("\nTripMind: Goodbye — safe travels!")


if __name__ == "__main__":
    main()
