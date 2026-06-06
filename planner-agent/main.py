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
from core.stream_sink import ConsoleStreamRenderer

_THREAD_ID = "tripmind-terminal-session"
logger = get_logger("main")


def main() -> None:
    """Run the interactive terminal loop until the user finishes or interrupts."""
    load_dotenv()
    configure_logging()
    logger.info("tripmind_terminal_start")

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

            turn_id = str(uuid.uuid4())
            logger.info("turn_start user_message=%r", user_text)
            renderer = ConsoleStreamRenderer()
            final_state: dict | None = None

            try:
                with log_turn(thread_id=_THREAD_ID, turn_id=turn_id):
                    for event in run_turn_stream(
                        trip_planner_graph,
                        user_text=user_text,
                        config=config,
                    ):
                        if event.get("type") == EVENT_TURN_END:
                            final_state = event.get("state")
                            continue
                        renderer.handle(event)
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
