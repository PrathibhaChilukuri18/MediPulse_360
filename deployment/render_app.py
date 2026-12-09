from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from backend.main import app as backend_app


BASE = Path(__file__).resolve().parents[1]


class ReactStaticFiles(StaticFiles):

    async def get_response(self, path, scope):

        try:
            return await super().get_response(path, scope)

        except HTTPException as error:

            if (
                error.status_code == 404
                and "." not in Path(path).name
            ):
                return await super().get_response(
                    "index.html", scope
                )

            raise


@asynccontextmanager
async def lifespan(app):

    async with backend_app.router.lifespan_context(backend_app):
        yield


app = FastAPI(
    title="MediPulse 360 Cloud",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=lifespan
)


@app.get("/healthz")
def health():
    return {"status": "healthy"}


app.mount("/api", backend_app)

app.mount(
    "/",
    ReactStaticFiles(
        directory=BASE / "frontend" / "dist",
        html=True
    ),
    name="frontend"
)