"""CompetitorIQ — models.py

Pydantic models for structured LLM output.
"""
from pydantic import BaseModel, Field


class CompanyProfile(BaseModel):
    name: str = Field(default="Unknown", description="Company name")
    industry: str = Field(default="Not stated on website", description="Industry")
    services: list[str] = Field(default_factory=list, description="Main products and services")
    target_customer: str = Field(default="", description="Target customer")
    pricing: str = Field(default="Not stated on website", description="Pricing")
    usp: str = Field(default="", description="Unique selling point")
    tone: str = Field(default="", description="Brand tone")


class Competitor(BaseModel):
    name: str
    website: str
    reason: str = Field(default="", description="Why this is a direct competitor")


class CompetitorList(BaseModel):
    competitors: list[Competitor] = Field(default_factory=list)
