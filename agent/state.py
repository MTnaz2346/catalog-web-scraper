"""Agent state definition for the ReAct course catalogue agent."""

from typing import Annotated

from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class AgentState(TypedDict):
    """State carried through the LangGraph agent graph.

    Attributes:
        messages: Chat message history (managed by LangGraph's message reducer).
        url: The catalogue URL being parsed.
    """

    messages: Annotated[list, add_messages]
    url: str
