"""Application entry point: uvicorn app.main:app"""
import mimetypes
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .ai.advisor import llm_configured, provider_info
from .config import BACKEND_DIR, settings
from .database import Base, engine
from .routers import analytics, auth, decisions, projects, reports, risks, tasks

# Some Windows machines map .js to text/plain in the registry, which leaves a blank page.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)  # creates missing tables; does not migrate existing ones
    yield


app = FastAPI(title="Smart Priority Matrix API", lifespan=lifespan)
for module in (auth, projects, tasks, risks, decisions, analytics, reports):
    app.include_router(module.router)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    if request.url.path not in ("/docs", "/redoc"):  # those pages load scripts from a CDN
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; "
            "base-uri 'self'; form-action 'self'"
        )
    if settings.production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


@app.get("/api/health")
def health():
    return {"status": "ok", "ai": "model" if llm_configured() else "rule-based",
            "provider": provider_info()}


# After `npm run build`, the backend also serves the website.
DIST = BACKEND_DIR.parent / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(DIST / "index.html")
