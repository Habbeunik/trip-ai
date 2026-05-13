"""Construct LangChain messages with optional structured trip data attachments."""

from langchain_core.messages import AIMessage

from schemas import TripStructuredDataV1

STRUCTURED_TRIP_DATA_KEY = "trip_structured_data"


# Wrap assistant text with optional TripStructuredData for consumers (API, UI, logging).
def assistant_message_with_structured_data(
    content: str, structured: TripStructuredDataV1 | None = None
) -> AIMessage:
    """Wrap assistant text with optional TripStructuredData for consumers (API, UI, logging)."""
    if structured is None:
        return AIMessage(content=content)
    return AIMessage(
        content=content,
        additional_kwargs={
            STRUCTURED_TRIP_DATA_KEY: structured.model_dump(mode="json"),
        },
    )
