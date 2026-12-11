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

pages_router = APIRouter(tags=["pages"])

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
        db.flush()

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

@pages_router.get("/d/{demographic_id}", response_class=HTMLResponse, include_in_schema=False)
def demographics_form(demographic_id: UUID, db: DbSession):
    """
    Participant-facing form for filling in demographic data.
    """
    row = db.scalar(select(DemographicORM).where(DemographicORM.id == demographic_id))
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    
    lang = str(row.language)
    labels = {
        "hu": {"title": "Demográfiai adatok", "age": "Életkor", "sex": "Nem", "male": "Férfi", "female": "Nő", "occupation": "Foglalkozás", "major": "Szak", "submit": "Tovább"},
        "en": {"title": "Demographics", "age": "Age", "sex": "Sex", "male": "Male", "female": "Female", "occupation": "Occupation", "major": "Major", "submit": "Next"},
    }
    l = labels.get(lang, labels["en"])
    
    return f"""<!DOCTYPE html>
                    <html lang="{lang}">
                    <head>
                    <meta charset="utf-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1">
                    <title>{l["title"]}</title>
                    <style>
                    body {{ margin: 0; font-family: 'IBM Plex Sans', system-ui, sans-serif; background: #F4F5F7; color: #1B1F24; }}
                    main {{ max-width: 480px; margin: 40px auto; padding: 0 24px; display: flex; flex-direction: column; gap: 20px; }}
                    section {{ background: #fff; border: 1px solid #D9DDE3; border-radius: 12px; padding: 32px; display: flex; flex-direction: column; gap: 16px; }}
                    label {{ font-size: 14px; font-weight: 500; display: flex; flex-direction: column; gap: 6px; }}
                    input, select {{ min-height: 44px; padding: 0 12px; border: 1px solid #C3C9D1; border-radius: 8px; font: inherit; font-size: 15px; }}
                    button {{ min-height: 52px; padding: 0 32px; border-radius: 8px; background: #2457C5; color: #fff; font: inherit; font-size: 17px; font-weight: 500; border: none; cursor: pointer; align-self: flex-end; }}
                    button:disabled {{ opacity: 0.5; cursor: not-allowed; }}
                    </style>
                    </head>
                    <body>
                    <main>
                    <section>
                    <h1 style="margin:0;font-size:24px;font-weight:600">{l["title"]}</h1>
                    <label>{l["age"]} *<input type="number" id="age" min="1" max="120" required></label>
                    <label>{l["sex"]} *
                    <select id="sex" required>
                        <option value="">—</option>
                        <option value="m">{l["male"]}</option>
                        <option value="f">{l["female"]}</option>
                    </select>
                    </label>
                    <label>{l["occupation"]}<input type="text" id="occupation"></label>
                    <label>{l["major"]}<input type="text" id="major"></label>
                    </section>
                    <button id="btn" disabled onclick="submit()">{l["submit"]}</button>
                    </main>
                    <script>
                    const fields = ['age','sex'];
                    fields.forEach(id => document.getElementById(id).addEventListener('input', check));
                    function check() {{
                    const ok = document.getElementById('age').value && document.getElementById('sex').value;
                    document.getElementById('btn').disabled = !ok;
                    }}
                    async function submit() {{
                    const body = {{
                        age: parseInt(document.getElementById('age').value),
                        sex: document.getElementById('sex').value,
                        occupation: document.getElementById('occupation').value || null,
                        major: document.getElementById('major').value || null,
                    }};
                    await fetch('/demographics/{demographic_id}/complete', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body: JSON.stringify(body)}});
                    document.body.innerHTML = '<main><section><p style="font-size:18px">✓ Köszönjük!</p></section></main>';
                    }}
                    </script>
                    </body>
                    </html>"""

@pages_router.post("/demographics/{demographic_id}/complete", status_code=200)
def complete_demographics(demographic_id: UUID, data: CompleteRequest, db: DbSession):
    row = db.scalar(select(DemographicORM).where(DemographicORM.id == demographic_id))
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    setattr(row, "age", data.age)
    setattr(row, "sex", data.sex.value)
    setattr(row, "occupation", data.occupation)
    setattr(row, "major", data.major)
    setattr(row, "status", StatusOccasion.Completed.value)
    setattr(row, "completed_at", datetime.now(timezone.utc))
    db.commit()
    return {"status": "completed"}