from sqlalchemy import Column, Integer, Float, Date, String
from shaba_dairy.database import Base

class MilkLedger(Base):
    __tablename__ = "milk_ledger"

    id           = Column(Integer, primary_key=True, index=True)
    date         = Column(Date, nullable=False, unique=True)
    day          = Column(String(10))
    opening      = Column(Float, default=0)   # Opening (L)
    purchased    = Column(Float, default=0)   # Purchased (L)
    sub_total    = Column(Float, default=0)   # Opening + Purchased
    retail_sales = Column(Float, default=0)   # Retail Sales (L)
    school       = Column(Float, default=0)   # School (L)
    yoghurt      = Column(Float, default=0)   # To Yoghurt production
    home_use     = Column(Float, default=0)   # Home Use (L)
    milk_tea     = Column(Float, default=0)   # Milk Tea (L)
    bonus        = Column(Float, default=0)   # Bonus (L)
    sour_loss    = Column(Float, default=0)   # Sour / Loss (L)
    total_out    = Column(Float, default=0)   # Total Out (calculated)
    closing      = Column(Float, default=0)   # Closing Balance (L)