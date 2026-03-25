from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import date, timedelta
from shaba_dairy.database import get_db
from shaba_dairy.models.cash import CashLedger
from shaba_dairy.routes.auth import get_current_user

# 1. THE ROUTER (The part Python says is missing)
router = APIRouter(prefix="/cash", tags=["Cash Ledger"])

# 2. SCHEMAS
class CashEntryCreate(BaseModel):
    date: date
    daily_sales: float = 0
    purchases: float = 0
    other_expenses: float = 0
    banking_saved: float = 0

class CashEntryResponse(BaseModel):
    id: int
    date: date
    day: str
    cash_bf: float
    daily_sales: float
    cash_total: float
    purchases: float
    other_expenses: float
    banking_saved: float
    balance_cf: float

    class Config:
        from_attributes = True

# 3. ENDPOINTS
@router.post("/entry", response_model=CashEntryResponse)
def create_cash_entry(
    entry: CashEntryCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    existing = db.query(CashLedger).filter(CashLedger.date == entry.date).first()
    if existing:
        raise HTTPException(status_code=400, detail="Cash entry for this date already exists")

    # Auto carry-over from yesterday
    yesterday = entry.date - timedelta(days=1)
    prev = db.query(CashLedger).filter(CashLedger.date == yesterday).first()
    cash_bf = prev.balance_cf if prev else 0

    # Auto calculations
    cash_total = cash_bf + entry.daily_sales
    balance_cf = cash_total - entry.purchases - entry.other_expenses - entry.banking_saved

    record = CashLedger(
        date=entry.date, day=entry.date.strftime("%a"),
        cash_bf=cash_bf, daily_sales=entry.daily_sales,
        cash_total=cash_total, purchases=entry.purchases,
        other_expenses=entry.other_expenses,
        banking_saved=entry.banking_saved,
        balance_cf=balance_cf
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record

@router.get("/history", response_model=list[CashEntryResponse])
def get_cash_history(
    limit: int = 30,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return db.query(CashLedger).order_by(CashLedger.date.desc()).limit(limit).all()
