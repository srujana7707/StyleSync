from fastapi import FastAPI

app = FastAPI(title="StyleSync API", version="0.1.0")


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Welcome to StyleSync!"}


@app.get("/health")
def read_health() -> dict[str, str]:
    return {"status": "healthy"}
