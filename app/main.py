
from fastapi import FastAPI
from sqlalchemy import text

from app.db.session import engine
from app.routers.claims import router as claims_router
from app.routers.auth import router as auth_router
from app.routers.notifications import router as notifications_router

app = FastAPI(
    title="ClaimDesk API",
    description="Employee Expense Reimbursement Management API",
    version="1.0.0"
)

app.include_router(claims_router)
app.include_router(auth_router)
app.include_router(notifications_router)


@app.get("/")
async def root():
    return {
        "message": "Welcome to ClaimDesk API",
        "status": "Application is running"
    }


@app.get("/health")
async def health_check():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {
        "status": "healthy"
    }
