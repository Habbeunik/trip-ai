"""Terminal entrypoint that drives the TripMind LangGraph agent."""

import os
import sys
import uuid
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
os.chdir(_ROOT)

from dotenv import load_dotenv
from langchain_core.messages import BaseMessage

from agent import trip_planner_graph
from agent.runner import run_turn_stream
from core.errors import TripMindError, map_exception
from core.log_context import log_turn
from core.logging_config import configure_logging, get_logger
from core.stream_events import EVENT_TURN_END
from core.stream_sink import ConsoleStreamRenderer, StreamFormatter

_THREAD_ID = "tripmind-terminal-session"
logger = get_logger("main")


def _print_intro() -> None:
    """Greet the traveler and give clear, concrete ways to start the conversation."""
    print("=" * 64)
    print("  TripMind — your AI travel concierge")
    print("=" * 64)
    print(
        "\nTell me about a trip and I'll plan it end to end — flights, stays,\n"
        "activities, and a day-by-day itinerary.\n"
    )
    print("To get started, just say something like:")
    print('  • "Trip from NYC to Lisbon, leaving July 12 for a week"')
    print('  • "Romantic getaway to Kyoto in spring, budget $2000 each"')
    print('  • "Surprise me — somewhere warm and walkable in October"')
    print(
        "\nThe only things I really need are where you're starting from, where\n"
        "you'd like to go, and roughly when. Everything else is optional —\n"
        "I'll suggest the rest.\n"
    )
    print(
        "Once you have a plan, you can also ask for a packing list, local\n"
        "phrases, safety tips, a budget check, or to swap the hotel or flights.\n"
    )
    print("Type your trip below. Press Ctrl+C anytime to exit.\n")


def main() -> None:
    """Run the interactive terminal loop until the user finishes or interrupts."""
    load_dotenv()
    configure_logging()
    logger.info("tripmind_terminal_start")

    if not os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY") == "your_key_here":
        print("Set a valid OPENAI_API_KEY in .env before running TripMind.")
        sys.exit(1)

    _print_intro()

    config = {"configurable": {"thread_id": _THREAD_ID}}
    prior_messages: list[BaseMessage] = []

    try:
        while True:
            user_text = input("You: ").strip()
            if not user_text:
                continue

            turn_id = str(uuid.uuid4())
            logger.info("turn_start user_message=%r", user_text)
            renderer = ConsoleStreamRenderer()
            # Console defaults to live markdown streaming; set TRIPMIND_CONSOLE_FORMAT=plain
            # (or html) to render whole formatted messages instead.
            formatter = StreamFormatter(os.getenv("TRIPMIND_CONSOLE_FORMAT", "markdown"))
            final_state: dict | None = None

            try:
                with log_turn(thread_id=_THREAD_ID, turn_id=turn_id):
                    for event in run_turn_stream(
                        trip_planner_graph,
                        user_text=user_text,
                        config=config,
                    ):
                        if event.get("type") == EVENT_TURN_END:
                            for flushed in formatter.finalize():
                                renderer.handle(flushed)
                            final_state = event.get("state")
                            continue
                        for out_event in formatter.process(event):
                            renderer.handle(out_event)
            except TripMindError as err:
                print(f"\nTripMind:\n{err.user_message}\n")
                logger.error(
                    "turn_failed code=%s recoverable=%s detail=%s",
                    err.code,
                    err.recoverable,
                    err.detail,
                )
                continue
            except Exception as exc:
                err = map_exception(exc, context="main:graph_stream")
                print(f"\nTripMind:\n{err.user_message}\n")
                logger.error("turn_unhandled detail=%s", err.detail, exc_info=exc)
                continue
            finally:
                renderer.finish_turn()

            if final_state is None:
                continue

            messages = list(final_state.get("messages") or [])
            prior_messages = messages
            logger.info(
                "turn_ok current_node=%s message_count=%d",
                final_state.get("current_node"),
                len(messages),
            )

            if final_state.get("current_node") == "done":
                break
    except KeyboardInterrupt:
        print("\nTripMind: Goodbye — safe travels!")
        logger.info("tripmind_terminal_exit reason=keyboard_interrupt")


if __name__ == "__main__":
    main()
