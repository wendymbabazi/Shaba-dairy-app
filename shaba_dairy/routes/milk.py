from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import date
from shaba_dairy.database import get_db
from shaba_dairy.models.milk import MilkLedger
from shaba_dairy.routes.auth import get_current_user, admin_only

router = APIRouter(prefix="/milk", tags=["Milk Ledger"])


# --- Schemas (what the app sends and receives) ---

class MilkEntryCreate(BaseModel):
    date: date
    purchased: float = 0
    retail_sales: float = 0
    school: float = 0
    yoghurt: float = 0
    home_use: float = 0
    milk_tea: float = 0
    bonus: float = 0
    sour_loss: float = 0


class MilkEntryResponse(BaseModel):
    id: int
    date: date
    day: str
    opening: float
    purchased: float
    sub_total: float
    retail_sales: float
    school: float
    yoghurt: float
    home_use: float
    milk_tea: float
    bonus: float
    sour_loss: float
    total_out: float
    closing: float

    class Config:
        from_attributes = True


# --- Endpoints ---

@router.post("/entry", response_model=MilkEntryResponse)
def create_milk_entry(
    entry: MilkEntryCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    # Check no duplicate for same date
    existing = db.query(MilkLedger).filter(MilkLedger.date == entry.date).first()
    if existing:
        raise HTTPException(status_code=400, detail="Entry for this date already exists")

    # Auto carry-over: find yesterday's closing as today's opening
    from datetime import timedelta
    yesterday = entry.date - timedelta(days=1)
    prev = db.query(MilkLedger).filter(MilkLedger.date == yesterday).first()
    opening = prev.closing if prev else 0

    # Auto calculations (the reconciliation engine)
    sub_total  = opening + entry.purchased
    total_out  = (entry.retail_sales + entry.school + entry.yoghurt +
                  entry.home_use + entry.milk_tea + entry.bonus + entry.sour_loss)
    closing    = sub_total - total_out
    day_name   = entry.date.strftime("%a")

    record = MilkLedger(
        date=entry.date, day=day_name,
        opening=opening, purchased=entry.purchased,
        sub_total=sub_total, retail_sales=entry.retail_sales,
        school=entry.school, yoghurt=entry.yoghurt,
        home_use=entry.home_use, milk_tea=entry.milk_tea,
        bonus=entry.bonus, sour_loss=entry.sour_loss,
        total_out=total_out, closing=closing
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/today", response_model=MilkEntryResponse)
def get_today(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    today = date.today()
    record = db.query(MilkLedger).filter(MilkLedger.date == today).first()
    if not record:
        raise HTTPException(status_code=404, detail="No entry for today yet")
    return record


@router.get("/history", response_model=list[MilkEntryResponse])
def get_history(
    limit: int = 30,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return db.query(MilkLedger).order_by(MilkLedger.date.desc()).limit(limit).all()


@router.get("/discrepancy")
def check_discrepancy(physical_closing: float, entry_date: date,
                      db: Session = Depends(get_db),
                      current_user=Depends(admin_only)):
    record = db.query(MilkLedger).filter(MilkLedger.date == entry_date).first()
    if not record:
        raise HTTPException(status_code=404, detail="No record for this date")
    diff = record.closing - physical_closing
    return {
        "expected_closing": record.closing,
        "physical_closing": physical_closing,
        "difference": round(diff, 2),
        "status": "OK" if abs(diff) < 0.1 else "DISCREPANCY — investigate"
    }