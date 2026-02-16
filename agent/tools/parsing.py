"""LLM-powered course extraction tool.

Takes raw page text and uses a structured-output LLM call to parse it
into a list of Course objects.  This is intentionally a separate tool so
the ReAct agent can decide *when* to parse (after enough content is visible).
"""

from __future__ import annotations

import json
import os

from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from agent.schemas import Course


class CourseList(BaseModel):
    """Wrapper used for structured output extraction."""

    courses: list[Course] = Field(description="List of courses extracted from the text")


def _get_extraction_llm() -> ChatGoogleGenerativeAI:
    """Instantiate the extraction model (can be a cheaper/faster variant)."""
    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0,
    )


@tool
async def parse_courses(raw_text: str) -> str:
    """Parse raw page text into structured Course objects using an LLM.

    Call this tool when you have extracted enough text from the page and
    want to convert it into structured course data.

    Args:
        raw_text: The raw text content from a course catalogue page.

    Returns:
        JSON string of extracted courses.
    """
    llm = _get_extraction_llm()
    structured_llm = llm.with_structured_output(CourseList)

    prompt = (
        "You are a precise data extractor.  Given the following raw text from a "
        "university course catalogue page, extract every course mentioned.\n\n"
        "For each course provide:\n"
        "- course_id: The course code/number (e.g. 'CS 101', 'MATH 241')\n"
        "- course_title: The full course title\n"
        "- course_description: The complete description text\n"
        "- prerequisites: A list of prerequisite course IDs.  If none are "
        "mentioned, return an empty list.  Normalize IDs to the format used "
        "in the catalogue (e.g. 'CS 101').\n\n"
        "Extract ONLY courses that are explicitly listed.  Do not invent courses.\n\n"
        f"--- RAW TEXT ---\n{raw_text}\n--- END ---"
    )

    try:
        result: CourseList = await structured_llm.ainvoke(prompt)
        return json.dumps(
            [c.model_dump() for c in result.courses],
            indent=2,
        )
    except Exception as e:
        return f"ERROR parsing courses: {e}"
