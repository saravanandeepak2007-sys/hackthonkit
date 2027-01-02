from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Backend Lab")

class HealthResponse(BaseModel):
    status: Literal["ok"]

@app.get("/health", response_model=HealthResponse)
def health():
    return {"status": "ok"}
