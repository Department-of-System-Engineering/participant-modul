from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from src.database import init_db, close_db
from src.routers import demographics


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages the application lifecycle.
    - Startup: initializes the database connection (init_db)
    - Shutdown: closes the database connection (close_db)
    Both are no-ops with psycopg2, but kept for consistency
    and future extensibility (e.g. switching to an async ORM).
    """
    await init_db()
    try:
        yield
    finally:
        await close_db()


app = FastAPI(
    title="Participant module API",
    lifespan=lifespan
)

# Allow requests only from the Experiment module backend.
# The Participant module is not called directly by the frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(demographics.router)  # /demographics


@app.get("/health")
def health() -> dict[str, str]:
    """
    Health check endpoint.
    Returns a simple status message to confirm the API is running.
    Used by monitoring tools and Docker healthchecks.
    """
    return {"status": "ok"}