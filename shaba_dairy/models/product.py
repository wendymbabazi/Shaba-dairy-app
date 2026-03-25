from sqlalchemy import Column, Integer, Float, Date, String
from shaba_dairy.database import Base

class Product(Base):
    __tablename__ = "products"

    id           = Column(Integer, primary_key=True, index=True)
    name         = Column(String(100), nullable=False)  # e.g. Yoghurt 220ml
    package_size = Column(String(50))                   # e.g. 220ml, 1L
    selling_price= Column(Float, default=0)             # What staff charges
    cost_price   = Column(Float, default=0)             # What admin paid
    notes        = Column(String(200))
    is_active    = Column(Integer, default=1)           # 1=active, 0=hidden


class SupplyLog(Base):
    __tablename__ = "supply_log"

    id         = Column(Integer, primary_key=True, index=True)
    date       = Column(Date, nullable=False)
    day        = Column(String(10))
    item       = Column(String(150))   # Item / Description
    qty        = Column(Float, default=0)
    unit       = Column(String(30))    # pcs, kg, litre
    unit_cost  = Column(Float, default=0)
    total_cost = Column(Float, default=0)