"""Tests for Pydantic schemas."""

import pytest
from pydantic import ValidationError

from agent.schemas import Course, CourseCatalogueResult


class TestCourse:
    def test_valid_course_full(self):
        course = Course(
            course_id="CS 101",
            course_title="Introduction to Computer Science",
            course_description="An introductory course covering fundamentals.",
            prerequisites=["MATH 100"],
        )
        assert course.course_id == "CS 101"
        assert course.prerequisites == ["MATH 100"]

    def test_valid_course_no_prereqs(self):
        course = Course(
            course_id="CS 100",
            course_title="Intro to Programming",
            course_description="Learn to code.",
        )
        assert course.prerequisites == []

    def test_missing_required_field(self):
        with pytest.raises(ValidationError):
            Course(
                course_id="CS 101",
                # missing course_title and course_description
            )

    def test_serialization_round_trip(self):
        course = Course(
            course_id="MATH 241",
            course_title="Calculus III",
            course_description="Multivariable calculus.",
            prerequisites=["MATH 141", "MATH 240"],
        )
        data = course.model_dump()
        restored = Course(**data)
        assert restored == course


class TestCourseCatalogueResult:
    def test_valid_result(self):
        result = CourseCatalogueResult(
            university="University of Maryland",
            department="Computer Science",
            courses=[
                Course(
                    course_id="CMSC 131",
                    course_title="Object-Oriented Programming I",
                    course_description="Introduction to OOP using Java.",
                    prerequisites=[],
                ),
                Course(
                    course_id="CMSC 132",
                    course_title="Object-Oriented Programming II",
                    course_description="Continuation of OOP.",
                    prerequisites=["CMSC 131"],
                ),
            ],
            url="https://example.edu/cs-courses",
        )
        assert len(result.courses) == 2
        assert result.notes == ""

    def test_empty_courses_allowed(self):
        result = CourseCatalogueResult(
            university="Test Uni",
            department="Test Dept",
            courses=[],
            url="https://example.edu",
            notes="No courses found on this page.",
        )
        assert result.courses == []

    def test_json_export(self):
        result = CourseCatalogueResult(
            university="MIT",
            department="EECS",
            courses=[
                Course(
                    course_id="6.001",
                    course_title="Structure and Interpretation of Computer Programs",
                    course_description="Classic CS course.",
                )
            ],
            url="https://example.edu",
        )
        json_str = result.model_dump_json()
        assert "6.001" in json_str
        assert "MIT" in json_str
