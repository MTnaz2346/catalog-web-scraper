"""LangGraph ReAct agent graph for course catalogue parsing."""

from __future__ import annotations

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent

from agent.prompts import SYSTEM_PROMPT
from agent.schemas import CourseCatalogueResult
from agent.tools.browser import (
    click_element,
    extract_page_text,
    get_page_links,
    get_page_snapshot,
    navigate_to_url,
    wait_for_content,
)
from agent.tools.parsing import parse_courses

load_dotenv()

# All tools available to the agent
TOOLS = [
    navigate_to_url,
    extract_page_text,
    get_page_links,
    click_element,
    wait_for_content,
    get_page_snapshot,
    parse_courses,
]


def build_graph():
    """Construct and return the compiled LangGraph ReAct agent.

    Returns:
        A compiled LangGraph StateGraph that can be invoked with
        ``{"messages": [("user", "Parse courses from <URL>")]}``.
        The final state will contain a ``structured_response`` key
        with a ``CourseCatalogueResult`` instance.
    """
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0,
    )

    graph = create_react_agent(
        model=llm,
        tools=TOOLS,
        response_format=CourseCatalogueResult,
        prompt=SYSTEM_PROMPT,
    )

    return graph


# Pre-built graph instance for convenience
graph = build_graph()
