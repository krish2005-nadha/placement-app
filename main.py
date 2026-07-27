"""
Placement Drive & Application Tracker -- FastAPI backend.

Run with:
    uvicorn main:app --reload --port 8000

Endpoints:
    GET  /students                 list students
    POST /students                 add a student (with resume text)
    GET  /companies                list companies
    POST /companies                add a company (with JD text)
    GET  /applications             list applications
    POST /applications             log an application
    PATCH /applications/{id}       update an application's status
    GET  /match/{company_id}       RAG-ranked students for a company's JD
    GET  /dashboard                summary stats for the dashboard view
    POST /ask                      FAQ bot (Tanglish-aware, refuses politely)
"""
from __future__ import annotations

from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import models
from models import Student, Company, Application, MatchResult
from rag_engine import rank_students_for_company
from faq_bot import answer_query

app = FastAPI(title="Placement Drive & Application Tracker")

# Wide-open CORS for the prototype -- tighten this before shipping past a demo.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

models.seed()


# --- request bodies --------------------------------------------------------
class StudentIn(BaseModel):
    name: str
    roll: str
    branch: str
    resume_text: str = ""


class CompanyIn(BaseModel):
    name: str
    role: str
    ctc: float = 0.0
    deadline: Optional[str] = None
    jd_text: str = ""


class ApplicationIn(BaseModel):
    student_id: str
    company_id: str
    status: str = "Applied"


class StatusUpdate(BaseModel):
    status: str


class AskIn(BaseModel):
    query: str


# --- students ---------------------------------------------------------------
@app.get("/students", response_model=List[Student])
def list_students():
    return list(models.students.values())


@app.post("/students", response_model=Student)
def add_student(payload: StudentIn):
    student = Student(**payload.model_dump())
    models.students[student.id] = student
    return student


# --- companies ---------------------------------------------------------------
@app.get("/companies", response_model=List[Company])
def list_companies():
    return list(models.companies.values())


@app.post("/companies", response_model=Company)
def add_company(payload: CompanyIn):
    company = Company(**payload.model_dump())
    models.companies[company.id] = company
    return company


# --- applications --------------------------------------------------------
@app.get("/applications", response_model=List[Application])
def list_applications():
    return list(models.applications.values())


@app.post("/applications", response_model=Application)
def add_application(payload: ApplicationIn):
    if payload.student_id not in models.students:
        raise HTTPException(404, "Student not found")
    if payload.company_id not in models.companies:
        raise HTTPException(404, "Company not found")
    application = Application(**payload.model_dump())
    models.applications[application.id] = application
    return application


@app.patch("/applications/{application_id}", response_model=Application)
def update_application_status(application_id: str, payload: StatusUpdate):
    application = models.applications.get(application_id)
    if not application:
        raise HTTPException(404, "Application not found")
    application.status = payload.status
    return application


# --- RAG matching ------------------------------------------------------------
@app.get("/match/{company_id}", response_model=List[MatchResult])
def match_students(company_id: str):
    company = models.companies.get(company_id)
    if not company:
        raise HTTPException(404, "Company not found")
    return rank_students_for_company(list(models.students.values()), company.jd_text)


# --- dashboard ----------------------------------------------------------
@app.get("/dashboard")
def dashboard():
    apps = list(models.applications.values())
    offered = [a for a in apps if a.status == "Offered"]
    placed_ids = {a.student_id for a in offered}
    total_students = len(models.students)
    return {
        "companies": len(models.companies),
        "applications": len(apps),
        "shortlisted_or_further": len(
            [a for a in apps if a.status in ("Shortlisted", "Interview", "Offered")]
        ),
        "offers": len(offered),
        "placement_rate": round(len(placed_ids) / total_students * 100, 1) if total_students else 0.0,
    }


# --- FAQ bot -------------------------------------------------------------
@app.post("/ask")
def ask(payload: AskIn):
    return answer_query(
        payload.query,
        list(models.companies.values()),
        list(models.students.values()),
    )