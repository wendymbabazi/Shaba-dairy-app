from sqlalchemy import Column, Integer, String
from shaba_dairy.database import Base

class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    username      = Column(String(50), unique=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    role          = Column(String(20), default="staff")  # "admin" or "staff"
    is_active     = Column(Integer, default=1)