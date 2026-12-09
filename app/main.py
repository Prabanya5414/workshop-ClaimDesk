
from fastapi import FastAPI
from app.routers.claims import router as claims_router
from app.routers.auth import router as auth_router
from app.routers.notifications import router as notifications_router
from create_test_users import seed_test_users
app = FastAPI(
    title="ClaimDesk API",
    description="Employee Expense Reimbursement Management API",
    version="1.0.0"
)

app.include_router(claims_router)
app.include_router(auth_router)
app.include_router(notifications_router)
seed_test_users()
@app.get("/")
async def root():
    return {
        "message": "Welcome to ClaimDesk API",
        "status": "Application is running"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy"
    }
