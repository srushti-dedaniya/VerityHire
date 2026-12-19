"""Pydantic schemas for Phase B resumes, job descriptions, analyses, and batch screening."""

from typing import Literal
from pydantic import BaseModel, Field


class ParseJDRequest(BaseModel):
    title: str | None = Field(default=None, max_length=250)
    raw_description: str = Field(min_length=20, max_length=50000)


class CreateJobRequest(BaseModel):
    title: str = Field(min_length=2, max_length=250)
    company_name: str | None = Field(default=None, max_length=200)
    raw_description: str = Field(min_length=20, max_length=50000)


class StudentAnalysisRequest(BaseModel):
    resume_id: str
    job_description_id: str | None = None
    job_title: str | None = Field(default=None, max_length=250)
    job_description_text: str | None = Field(default=None, max_length=50000)


class SuggestionDecisionRequest(BaseModel):
    decision: Literal["accepted", "rejected", "pending"]


class CreateBatchScreeningRequest(BaseModel):
    title: str = Field(min_length=2, max_length=250)
    job_description_id: str | None = None
    job_title: str | None = Field(default=None, max_length=250)
    company_name: str | None = Field(default=None, max_length=200)
    raw_description: str | None = Field(default=None, max_length=50000)
