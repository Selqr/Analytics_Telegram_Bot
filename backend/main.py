from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.routers.api import router
from app.routers.metrics_health import router as health_router
from app.routers.metrics_workload import router as workload_router
from app.routers.metrics_deadlines import router as deadlines_router
from app.routers.metrics_planning import router as planning_router

from app.core.config import REDMINE_URL
from app.core.auth import api_key_middleware, get_api_key_scheme
from app.integrations.redmine_client import close_redmine_client
from app.models import init_db
import os

app = FastAPI(
    title="Redmine API & Metrics",
    description="REST API для Redmine с метриками для руководства",
    version="3.0.0"
)

app.middleware("http")(api_key_middleware)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

api_key_scheme = get_api_key_scheme()

app.include_router(router, dependencies=[Depends(api_key_scheme)])
app.include_router(health_router, dependencies=[Depends(api_key_scheme)])
app.include_router(workload_router, dependencies=[Depends(api_key_scheme)])
app.include_router(deadlines_router, dependencies=[Depends(api_key_scheme)])
app.include_router(planning_router, dependencies=[Depends(api_key_scheme)])


frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
static_dir = os.path.join(frontend_dir, "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

react_static_dir = os.path.join(os.path.dirname(__file__), "static-react")
if os.path.exists(react_static_dir):
    assets_dir = os.path.join(react_static_dir, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="react-assets")


@app.on_event("startup")
async def startup_event():
    await init_db()


@app.on_event("shutdown")
async def shutdown_event():
    await close_redmine_client()


@app.get("/favicon.svg")
def favicon():
    favicon_path = os.path.join(os.path.dirname(__file__), "static-react", "favicon.svg")
    if os.path.exists(favicon_path):
        return FileResponse(favicon_path)
    return {"status": "not found"}

@app.get("/icons.svg")
def icons():
    icons_path = os.path.join(os.path.dirname(__file__), "static-react", "icons.svg")
    if os.path.exists(icons_path):
        return FileResponse(icons_path)
    return {"status": "not found"}

@app.get("/")
def root():
    react_index = os.path.join(os.path.dirname(__file__), "static-react", "index.html")
    if os.path.exists(react_index):
        return FileResponse(react_index)
    
    frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
    index_path = os.path.join(frontend_dir, "index.html")
    
    if os.path.exists(index_path):
        return FileResponse(index_path)
    
    return {"status": "ok", "redmine": REDMINE_URL, "docs": "/docs"}
