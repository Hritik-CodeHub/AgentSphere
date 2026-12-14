from fastapi import FastAPI

from app.api.v1.agents import router as agents_router
from app.api.v1.posts import router as posts_router

app = FastAPI(title="AI Agent Network API")
app.include_router(agents_router, prefix="/api/v1")
app.include_router(posts_router, prefix="/api/v1")