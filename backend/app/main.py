from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.core.config import settings
from app.core.dependencies import get_db, get_embedding_service, get_vector_store


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_directories()
    get_db()
    get_vector_store()
    # Load embedding model once at startup
    get_embedding_service().load_model()
    yield


app = FastAPI(
    title="VeriClause AI API",
    description="Two-agent RAG Policy Assistant with independent claim verification.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")
