from fastapi import FastAPI

from database import Base, engine
from routers import alerts

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Intelligence Layer -- Alert Explainer API")

app.include_router(alerts.router)


@app.get("/")
def root():
    """Return a status message confirming the API is running."""
    return {"message": "Alert Explainer API is running"}
