"""
In-memory data models for the placement tracker.

Swap the dict-based store for a real database (Postgres, SQLite) once the
prototype is validated -- the shape of Student / Company / Application is
kept deliberately close to a future ORM model so that move is mechanical.
"""
from __future__ import annotations

import uuid
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


class Student(BaseModel):
    id: str = Field(default_factory=lambda: new_id("stu"))
    name: str
    roll: str
    branch: str
    resume_text: str = ""  # plain-text resume / skills summary, used for matching


class Company(BaseModel):
    id: str = Field(default_factory=lambda: new_id("co"))
    name: str
    role: str
    ctc: float = 0.0
    deadline: Optional[str] = None
    jd_text: str = ""  # job description, used as the RAG query


class Application(BaseModel):
    id: str = Field(default_factory=lambda: new_id("app"))
    student_id: str
    company_id: str
    status: str = "Applied"  # Applied -> Shortlisted -> Interview -> Offered/Rejected


class MatchResult(BaseModel):
    student_id: str
    student_name: str
    score: float
    matched_terms: List[str]
    explanation: str


# --- in-memory "database" -----------------------------------------------
students: Dict[str, Student] = {}
companies: Dict[str, Company] = {}
applications: Dict[str, Application] = {}


def seed():
    """Populate a few rows so the API is demoable immediately."""
    s1 = Student(
        name="Ananya Rao",
        roll="CS21B014",
        branch="CSE",
        resume_text=(
            "Python, FastAPI, React, REST APIs, PostgreSQL, Docker, "
            "built a course-registration web app, interned as backend developer, "
            "familiar with system design and unit testing."
        ),
    )
    s2 = Student(
        name="Vikram Sethi",
        roll="EC21B032",
        branch="ECE",
        resume_text=(
            "Embedded C, microcontrollers, signal processing, MATLAB, "
            "VLSI design, PCB layout, IoT sensor projects, Verilog."
        ),
    )
    s3 = Student(
        name="Meera Iyer",
        roll="CS21B045",
        branch="CSE",
        resume_text=(
            "Java, Spring Boot, SQL, data structures and algorithms, "
            "built a chat application, competitive programming, Git, Linux."
        ),
    )
    for s in (s1, s2, s3):
        students[s.id] = s

    c1 = Company(
        name="Veridian Systems",
        role="Backend Engineer",
        ctc=9.5,
        deadline="2026-08-05",
        jd_text=(
            "Looking for a backend engineer with Python, FastAPI or Django, "
            "REST API design, PostgreSQL, Docker, and cloud deployment experience."
        ),
    )
    c2 = Company(
        name="Cascade Networks",
        role="Embedded Systems Engineer",
        ctc=6.4,
        deadline="2026-07-30",
        jd_text=(
            "Hiring embedded systems engineers with C/C++, microcontrollers, "
            "signal processing, and hardware debugging experience."
        ),
    )
    for c in (c1, c2):
        companies[c.id] = c