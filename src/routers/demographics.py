import os
from fastapi import APIRouter, HTTPException, Depends
from typing import Annotated
from sqlalchemy.orm import Session
from sqlalchemy import select
from src.database import get_db
from src.models.demographic import (
    Demographic,
    StartDemographicsRequest,
    StartDemographicsResult,
    DemographicsListResponse,
    StatusOccasion,
    DemographicORM,
    ParticipantORM,
)
from uuid import UUID

router = APIRouter(prefix="/demographics", tags=["demographics"])
base_url = os.getenv("BASE_URL", "http://localhost:8090")

DbSession = Annotated[Session, Depends(get_db)]

@router.get("/{demographic_id}", response_model=Demographic, responses={404: {"description": "Demographic not found"}})
def get_demographic_by_id(demographic_id: UUID, db: DbSession):
    """
    Returns a single demographic record by its UUID.
    Raises 404 if the record does not exist.
    """
    row = db.scalar(select(DemographicORM).where(DemographicORM.id == demographic_id))
    if not row:
        raise HTTPException(status_code=404, detail="Demographic not found")
    return row


@router.get("/", response_model=DemographicsListResponse)
def list_demographics_by_group(group_ref: str, db: DbSession):
    """
    Returns all demographic records for a given group_ref.
    The group_ref corresponds to the ethics approval number of an experiment.
    Used by the Experiment module to retrieve all demographics for one experiment.
    """
    rows = db.scalars(select(DemographicORM).where(DemographicORM.group_ref == group_ref)).all()
    return DemographicsListResponse(
        group_ref=group_ref,
        demographics=list(rows)
    )


@router.post("/", response_model=StartDemographicsResult, status_code=201)
def start_demographics(data: StartDemographicsRequest, db: DbSession):
    """
    Starts a new demographic data collection for a participant.
    Called by the Experiment module after the participant confirms paper consent.

    - If the participant_pseudonym is new, the participant is added to the participants table.
    - If the participant already exists, the new record is linked to the existing participant.
    - Returns the demographics_id and a display_url where the participant fills in their data.
    """

    # Add participant if not already registered
    existing = db.scalar(select(ParticipantORM).where(
        ParticipantORM.participant_pseudonym == data.participant_pseudonym
    ))
    if not existing:
        db.add(ParticipantORM(participant_pseudonym=data.participant_pseudonym))

    # Create the demographic record
    demographic = DemographicORM(
        participant_pseudonym=data.participant_pseudonym,
        session_ref=data.session_ref,
        group_ref=data.group_ref,
        language=data.language.value,
    )
    db.add(demographic)
    db.commit()
    db.refresh(demographic)

    display_url = f"{base_url}/d/{demographic.id}"
    return StartDemographicsResult(
        demographics_id=UUID(str(demographic.id)),
        status=StatusOccasion.In_progress,
        display_url=display_url
    )