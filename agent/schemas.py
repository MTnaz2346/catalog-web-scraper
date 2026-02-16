"""Pydantic models for structured course catalogue output."""

from pydantic import BaseModel, Field


class Course(BaseModel):
    """A single university course."""

    course_id: str = Field(
        description="Course identifier, e.g. 'CS 101', 'MATH 241'"
    )
    course_title: str = Field(
        description="Human-readable course title"
    )
    course_description: str = Field(
        description="Full course description text"
    )
    prerequisites: list[str] = Field(
        default_factory=list,
        description="List of prerequisite course IDs, e.g. ['CS 100', 'MATH 140']",
    )


class CourseCatalogueResult(BaseModel):
    """Final structured output returned by the agent."""

    university: str = Field(description="Name of the university")
    department: str = Field(description="Department or major name")
    courses: list[Course] = Field(description="All parsed courses")
    url: str = Field(description="Original catalogue URL that was parsed")
    notes: str = Field(
        default="",
        description="Any caveats, warnings, or issues encountered during parsing",
    )
