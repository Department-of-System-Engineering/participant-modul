import os
from fastapi import APIRouter, HTTPException, Depends
from typing import Annotated
from src.database import get_db
from src.models.demographic import (
    Demographic,
    StartDemographicsRequest,
    StartDemographicsResult,
    DemographicsListResponse,
    StatusOccasion,
)
from uuid import UUID
import psycopg2.extensions

router = APIRouter(prefix="/demographics", tags=["demographics"])
base_url = os.getenv("BASE_URL", "http://localhost:8090")


def get_db_dependency():
    """Provides a database connection via FastAPI dependency injection."""
    with get_db() as conn:
        yield conn


# Type alias for dependency injection
DbConn = Annotated[psycopg2.extensions.connection, Depends(get_db_dependency)]


@router.get("/{demographic_id}", response_model=Demographic, responses={404: {"description": "Demographic not found"}})
def get_demographic_by_id(demographic_id: UUID, conn: DbConn):
    """
    Returns a single demographic record by its UUID.
    Raises 404 if the record does not exist.
    """
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT id, participant_pseudonym, session_ref, group_ref, language,
                status, age, sex, occupation, major, started_at, completed_at, api_key_id
            FROM demographics 
            WHERE id = %s
        """, (str(demographic_id),))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Demographic not found")
        return dict(row)


@router.get("/", response_model=DemographicsListResponse)
def list_demographics_by_group(group_ref: str, conn: DbConn):
    """
    Returns all demographic records for a given group_ref.
    The group_ref corresponds to the ethics approval number of an experiment.
    Used by the Experiment module to retrieve all demographics for one experiment.
    """
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT id, participant_pseudonym, session_ref, group_ref, language, 
                status, age, sex, occupation, major, started_at, completed_at, api_key_id
            FROM demographics 
            WHERE group_ref = %s
        """, (group_ref,))  
        rows = cursor.fetchall()
        return DemographicsListResponse(
            group_ref=group_ref,
            demographics=[Demographic(**dict(row)) for row in rows]
        )


@router.post("/", response_model=StartDemographicsResult, status_code=201)
def start_demographics(data: StartDemographicsRequest, conn: DbConn):
    """
    Starts a new demographic data collection for a participant.
    Called by the Experiment module after the participant confirms paper consent.

    - If the participant_pseudonym is new, the participant is added to the participants table.
    - If the participant already exists, the new record is linked to the existing participant.
    - Returns the demographics_id and a display_url where the participant fills in their data.
    """
    with conn.cursor() as cursor:
        cursor.execute("INSERT INTO participants (participant_pseudonym) VALUES (%s) ON CONFLICT DO NOTHING", (data.participant_pseudonym,))
        cursor.execute("INSERT INTO demographics (participant_pseudonym, session_ref, group_ref, language) VALUES (%s, %s, %s, %s) RETURNING id", (data.participant_pseudonym, data.session_ref, data.group_ref, data.language.value))
        row = dict(cursor.fetchone() or {})
        demographics_id = UUID(str(row["id"]))
        display_url = f"{base_url}/d/{demographics_id}"
        return StartDemographicsResult(
            demographics_id=demographics_id,
            status=StatusOccasion.In_progress,
            display_url=display_url
        )