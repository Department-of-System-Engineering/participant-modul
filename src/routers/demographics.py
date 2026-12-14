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
    CompleteRequest,
    DemographicsListResponse,
    StatusOccasion,
    DemographicORM,
    ParticipantORM,
)
from datetime import datetime, timezone
from uuid import UUID
from fastapi.responses import HTMLResponse
from fastapi import status, Request
from fastapi.templating import Jinja2Templates

pages_router = APIRouter(tags=["pages"])

router = APIRouter(prefix="/demographics", tags=["demographics"])
base_url = os.getenv("BASE_URL", "http://localhost:8090")

DbSession = Annotated[Session, Depends(get_db)]

@router.get("/{demographic_id}", response_model=Demographic, responses={status.HTTP_404_NOT_FOUND: {"description": "Demographic not found"}})
def get_demographic_by_id(demographic_id: UUID, db: DbSession):
    """
    Returns a single demographic record by its UUID.
    Raises 404 if the record does not exist.
    """
    row = db.scalar(select(DemographicORM).where(DemographicORM.id == demographic_id))
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demographic not found")
    return row


@router.get("/", response_model=DemographicsListResponse ,status_code=status.HTTP_200_OK)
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


@router.post("/", response_model=StartDemographicsResult, status_code=status.HTTP_201_CREATED)
def start_demographics(data: StartDemographicsRequest, db: DbSession):
    """
    Starts a new demographic data collection for a participant.
    Called by the Experiment module after the participant confirms paper consent.

    - If the participant_pseudonym is new, the participant is added to the participants table.
    - If the participant already exists, the new record is linked to the existing participant.
    - Returns the demographics_id and a display_url where the participant fills in their data.
    """
    existing = db.scalar(select(ParticipantORM).where(
        ParticipantORM.participant_pseudonym == data.participant_pseudonym
    ))
    if not existing:
        db.add(ParticipantORM(participant_pseudonym=data.participant_pseudonym))
        db.flush()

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
        status=StatusOccasion.IN_PROGRESS,
        display_url=display_url
    )

@pages_router.get("/d/{demographic_id}", response_class=HTMLResponse, include_in_schema=False, responses={status.HTTP_404_NOT_FOUND: {"description": "Not found"}})
def demographics_form(demographic_id: UUID, db: DbSession, request: Request):
    """
    Participant-facing form for filling in demographic data.
    """
    row = db.scalar(select(DemographicORM).where(DemographicORM.id == demographic_id))
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    
    lang = str(row.language)
    labels = {
        "hu": {"title": "Demográfiai adatok", "age": "Életkor", "sex": "Nem", "male": "Férfi", "female": "Nő", "occupation": "Foglalkozás", "major": "Szak", "submit": "Tovább"},
        "en": {"title": "Demographics", "age": "Age", "sex": "Sex", "male": "Male", "female": "Female", "occupation": "Occupation", "major": "Major", "submit": "Next"},
    }
    l = labels.get(lang, labels["en"])

    templates = Jinja2Templates(directory="templates/")
    return templates.TemplateResponse(
        "demographics.html",
        context={
            "request": request,
            "lang": lang,
            "l": l,
            "demographic_id": demographic_id,
        },
    )

@pages_router.post("/demographics/{demographic_id}/complete", response_model=dict[str, str], status_code=status.HTTP_200_OK)
def complete_demographics(demographic_id: UUID, data: CompleteRequest, db: DbSession):
    """
    Completes a demographic data collection by saving the participant's data
    and setting the status to completed.
    """
    row = db.scalar(select(DemographicORM).where(DemographicORM.id == demographic_id))
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    row.age = data.age                              # type: ignore
    row.sex = data.sex.value                        # type: ignore
    row.occupation = data.occupation                # type: ignore
    row.major = data.major                          # type: ignore
    row.status = StatusOccasion.COMPLETED.value     # type: ignore
    row.completed_at = datetime.now(timezone.utc)   # type: ignore
    db.commit()
    return {"status": "completed"}