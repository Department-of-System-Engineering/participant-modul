from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime
from typing import Optional
from enum import StrEnum
from sqlalchemy import Column, Text, Integer, DateTime, func
from sqlalchemy.dialects.postgresql import UUID as SAUUID
from sqlalchemy import text
from src.database import Base

# Enums
class OccasionLanguage(StrEnum):
    """
    Supported languages for participant-facing screens.
    - EN: English
    - HU: Hungarian
    """
    EN = "en"
    HU = "hu"

class StatusOccasion(StrEnum):
    """
    Lifecycle status of a demographic data collection.
    - in_progress: the participant has not yet completed the form
    - completed: the participant has submitted their demographic data
    """
    In_progress = "in_progress"
    Completed = "completed"

class SexAllocation(StrEnum):
    """
    Biological sex of the participant.
    - male: m
    - female: f
    """
    male = "m"
    female = "f"


# --- ORM models (SQLAlchemy) ---
class ParticipantORM(Base):
    """
    Maps to the participants table.
    A participant is registered automatically on their first demographic data collection.
    participant_pseudonym is the unique identifier shared across all three modules.
    """
    __tablename__ = "participants"

    participant_pseudonym = Column(Text, primary_key=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class DemographicORM(Base):
    """
    Maps to the demographics table.
    Stores the demographic data collected from participants.
    Each row represents one demographic data collection for one participant in one session.
    age, sex, occupation and major are filled in by the participant via the display_url form.
    """
    __tablename__ = "demographics"

    id = Column(SAUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    api_key_id = Column(SAUUID(as_uuid=True))
    participant_pseudonym = Column(Text, nullable=False)
    session_ref = Column(Text, nullable=False)
    group_ref = Column(Text, nullable=False)
    language = Column(Text, nullable=False)
    status = Column(Text, nullable=False, server_default="in_progress")
    age = Column(Integer)
    sex = Column(Text)
    occupation = Column(Text)
    major = Column(Text)
    started_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at = Column(DateTime(timezone=True))


# --- Request models (sent by the Experiment module) ---
class StartDemographicsRequest(BaseModel):
    """
    Request model for starting a demographic data collection.
    Called by the Experiment module after the participant confirms paper consent.
    - participant_pseudonym: unique identifier shared across all three modules
    - session_ref: the Experiment module's session ID
    - group_ref: the ethics approval number of the experiment
    - language: the language of the participant-facing form
    """
    participant_pseudonym: str
    session_ref: str
    group_ref: str
    language: OccasionLanguage

class CompleteRequest(BaseModel):
    age: int
    sex: SexAllocation
    occupation: Optional[str] = None
    major: Optional[str] = None


# --- Response models (returned by the backend) ---
class DemographicData(BaseModel):
    """
    The demographic data filled in by the participant.
    age and sex are required; occupation and major are optional.
    """
    age: int
    sex: SexAllocation
    occupation: Optional[str] = None
    major: Optional[str] = None

class Demographic(BaseModel):
    """
    Full demographic record response model.
    - age, sex, occupation, major are None until the participant completes the form
    - completed_at is None while the status is in_progress
    - api_key_id identifies which API key was used to start the data collection
    """
    id: UUID
    participant_pseudonym: str
    session_ref: str
    group_ref: str
    language: OccasionLanguage
    status: StatusOccasion = Field(default=StatusOccasion.In_progress)
    age: Optional[int] = None
    sex: Optional[SexAllocation] = None
    occupation: Optional[str] = None
    major: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    api_key_id: Optional[UUID] = None
    class Config:
        from_attributes = True

class StartDemographicsResult(BaseModel):
    """
    Response model returned after starting a demographic data collection.
    - demographics_id: used by the Experiment module to poll the status
    - display_url: the URL where the participant fills in their demographic data
    """
    demographics_id: UUID
    status: StatusOccasion
    display_url: str

class DemographicsListResponse(BaseModel):
    """
    Response model for listing all demographic records for a given group_ref.
    Used by the Experiment module to retrieve all demographics for one experiment.
    """
    group_ref: str
    demographics: list[Demographic]