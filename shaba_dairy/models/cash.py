from sqlalchemy import Column, Integer, Float, Date, String
from shaba_dairy.database import Base

class CashLedger(Base):
    __tablename__ = "cash_ledger"

    id             = Column(Integer, primary_key=True, index=True)
    date           = Column(Date, nullable=False, unique=True)
    day            = Column(String(10))
    cash_bf        = Column(Float, default=0)   # Cash brought forward
    daily_sales    = Column(Float, default=0)   # Daily Sales (UGX)
    cash_total     = Column(Float, default=0)   # Cash B/F + Sales
    purchases      = Column(Float, default=0)   # Purchases paid out
    other_expenses = Column(Float, default=0)   # Other Expenses
    banking_saved  = Column(Float, default=0)   # Banked / Saved
    balance_cf     = Column(Float, default=0)   # Balance carried forward