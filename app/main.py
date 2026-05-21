from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from app.api import departments
from app.core.logging import setup_logging
from app.db.session import engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    setup_logging()
    yield
    await engine.dispose()


app = FastAPI(
    title="Organizational Structure API",
    description="API for departments and employees tree",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(
    departments.router,
    prefix="/departments",
    tags=["departments"],
)


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000)
