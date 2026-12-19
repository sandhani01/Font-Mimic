from __future__ import annotations

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from .api.routes.auth import router as auth_router
from .api.routes.backgrounds import router as backgrounds_router
from .api.routes.datasets import router as datasets_router
from .api.routes.defaults import router as defaults_router
from .api.routes.health import router as health_router
from .api.routes.renders import router as renders_router
from .api.routes.users import router as users_router
from .api.routes.fonts import router as fonts_router
from .api.routes.samples import router as samples_router
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .config import get_settings
from .workspace import cleanup_stale_workspaces, prepare_workspace_runtime

settings = get_settings()

app = FastAPI(
    title=settings.api_title,
    version="0.2.0",
)

cors_origins = settings.cors_origins or ["*"]
allow_wildcard_origin = "*" in cors_origins and not settings.cors_origin_regex

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=not allow_wildcard_origin,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.on_event("startup")
def on_startup() -> None:
    prepare_workspace_runtime()
    cleanup_stale_workspaces()


@app.on_event("shutdown")
def on_shutdown() -> None:
    pass


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    # If frontend built files exist, SPA route catchall handles "/"
    frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if frontend_dist.exists() and (frontend_dist / "index.html").exists():
        return FileResponse(frontend_dist / "index.html")
    return RedirectResponse(url="/docs", status_code=307)


app.include_router(health_router, prefix="/api/v1")
app.include_router(defaults_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(backgrounds_router, prefix="/api/v1")
app.include_router(datasets_router, prefix="/api/v1")
app.include_router(renders_router, prefix="/api/v1")
app.include_router(fonts_router, prefix="/api/v1")
app.include_router(samples_router, prefix="/api/v1")

# Mount React static files if built
frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if frontend_dist.exists() and (frontend_dist / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=str(frontend_dist / "assets")), name="assets")

    @app.get("/{catchall:path}", include_in_schema=False)
    async def serve_spa(request: Request, catchall: str):
        if catchall.startswith("api/") or catchall.startswith("docs") or catchall == "openapi.json":
            # Pass through to default handlers
            raise HTTPException(status_code=404, detail="Not Found")
            
        target = frontend_dist / catchall
        if target.is_file():
            return FileResponse(target)
            
        return FileResponse(frontend_dist / "index.html")

