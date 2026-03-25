from fastapi import FastAPI
from shaba_dairy.database import Base, engine
from shaba_dairy.models import milk, cash, product, user
from shaba_dairy.routes import (
    auth_router, 
    milk_router, 
    cash_router, 
    products_router, 
    reports_router
)

# 1. Create the tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Shaba Dairy API", version="1.0")

# 2. Register all your dairy routes
app.include_router(auth_router)
app.include_router(milk_router)
app.include_router(cash_router)
app.include_router(products_router)
app.include_router(reports_router)

@app.get("/")
def root():
    return {"message": "Shaba Dairy API is running"}

@app.get("/health")
def health():
    return {"status": "ok"}
