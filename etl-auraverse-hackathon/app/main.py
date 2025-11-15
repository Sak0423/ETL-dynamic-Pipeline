from fastapi import FastAPI
from app.api.ingest import router as ingest_router

app = FastAPI(title="ETL Auraverse - Minimal")

app.include_router(ingest_router, prefix="")

@app.get("/health")
async def health():
    return {"status": "ok"}
