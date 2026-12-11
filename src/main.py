from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from src.routers import demographics
from src.routers.demographics import pages_router

app = FastAPI(title="Participant module API")

# Allow requests only from the Experiment module backend.
# The Participant module is not called directly by the frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://localhost:8001", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(demographics.router)  # /demographics
app.include_router(pages_router)


@app.get("/health")
def health() -> dict[str, str]:
    """
    Health check endpoint.
    Returns a simple status message to confirm the API is running.
    Used by monitoring tools and Docker healthchecks.
    """
    return {"status": "ok"}