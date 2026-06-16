from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .ai import provider_status
from .config import get_settings
from .database import init_db
from .routers import auth, generate, public, sites

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Site Creator API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(sites.router)
app.include_router(generate.router)
app.include_router(public.router)


@app.get("/api/health", tags=["health"])
def health() -> dict:
    ready, label = provider_status()
    return {
        "status": "ok",
        "provider": settings.llm_provider,
        "ai_configured": ready,
        "provider_detail": label,
    }
