from fastapi import FastAPI

from backend.app.api.router import api_router

app = FastAPI(
    title="Data quality",
    description = "Automated data quality",
    version = "0.1"
)

app.include_router(api_router)

@app.get("/",tags=["Root"])
async def root():
    return {"message":"Welcome to the party"}