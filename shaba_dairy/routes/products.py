from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import date
from shaba_dairy.database import get_db
from shaba_dairy.models.product import Product, SupplyLog
from shaba_dairy.routes.auth import get_current_user, admin_only

router = APIRouter(prefix="/products", tags=["Products & Pricing"])


class ProductCreate(BaseModel):
    name: str
    package_size: str
    selling_price: float
    cost_price: float
    notes: str = ""


class ProductResponse(BaseModel):
    id: int
    name: str
    package_size: str
    selling_price: float
    cost_price: float
    notes: str = ""
    is_active: int

    class Config:
        from_attributes = True


class SupplyCreate(BaseModel):
    date: date
    item: str
    qty: float
    unit: str
    unit_cost: float


@router.post("/", response_model=ProductResponse)
def add_product(
    product: ProductCreate,
    db: Session = Depends(get_db),
    current_user=Depends(admin_only)   # admin only
):
    record = Product(**product.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/", response_model=list[ProductResponse])
def list_products(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)  # staff can read
):
    return db.query(Product).filter(Product.is_active == 1).all()


@router.put("/{product_id}/price")
def update_price(
    product_id: int,
    selling_price: float,
    cost_price: float,
    db: Session = Depends(get_db),
    current_user=Depends(admin_only)   # admin only
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    product.selling_price = selling_price
    product.cost_price = cost_price
    db.commit()
    return {"message": f"Price updated for {product.name}"}


@router.post("/supply")
def log_supply(
    supply: SupplyCreate,
    db: Session = Depends(get_db),
    current_user=Depends(admin_only)
):
    total = supply.qty * supply.unit_cost
    record = SupplyLog(
        date=supply.date,
        day=supply.date.strftime("%a"),
        item=supply.item,
        qty=supply.qty,
        unit=supply.unit,
        unit_cost=supply.unit_cost,
        total_cost=total
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"message": "Supply logged", "total_cost": total}


@router.get("/supply/history")
def supply_history(
    db: Session = Depends(get_db),
    current_user=Depends(admin_only)
):
    rows = db.query(SupplyLog).order_by(SupplyLog.date.desc()).limit(50).all()
    return rows