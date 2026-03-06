import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import engine
from models.base import Base
from routers import agents, reports, tasks, ws
from routers import memory, knowledge, stats
from services.heartbeat_checker import heartbeat_checker_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    checker_task = asyncio.create_task(heartbeat_checker_loop())
    yield
    checker_task.cancel()


app = FastAPI(title="ContinuousAI", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agents.router)
app.include_router(tasks.router)
app.include_router(reports.router)
app.include_router(memory.router)
app.include_router(knowledge.router)
app.include_router(stats.router)
app.include_router(ws.router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}
