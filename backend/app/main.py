from fastapi import FastAPI

from .routes.classification import router as classification_router
from .routes.garments import router as garment_router

app = FastAPI(title="StyleSync API", version="0.1.0")
app.include_router(classification_router)
app.include_router(garment_router)


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Welcome to StyleSync!"}


@app.get("/health")
def read_health() -> dict[str, str]:
    return {"status": "healthy"}
