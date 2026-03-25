from shaba_dairy.database import SessionLocal, Base, engine
from shaba_dairy.models.product import Product
from shaba_dairy.models import milk, cash, product, user

Base.metadata.create_all(bind=engine)
db = SessionLocal()

products = [
    {"name": "Raw Milk",              "package_size": "1L",    "selling_price": 1600,  "cost_price": 0,    "notes": "Per litre retail"},
    {"name": "Yoghurt waved bottle",  "package_size": "220ml", "selling_price": 500,   "cost_price": 140,  "notes": "Per bottle"},
    {"name": "Yoghurt jerrycan",      "package_size": "1L",    "selling_price": 1000,  "cost_price": 0,    "notes": "Per litre"},
    {"name": "Yoghurt jerrycan",      "package_size": "3L",    "selling_price": 6000,  "cost_price": 2000, "notes": "3L total"},
    {"name": "Yoghurt jerrycan",      "package_size": "5L",    "selling_price": 11000, "cost_price": 2200, "notes": "5L total"},
    {"name": "Vanilla flavour",       "package_size": "lot",   "selling_price": 20000, "cost_price": 0,    "notes": "Per lot"},
    {"name": "Strawberry flavour",    "package_size": "lot",   "selling_price": 17500, "cost_price": 0,    "notes": "Per lot"},
]

for p in products:
    exists = db.query(Product).filter(
        Product.name == p["name"],
        Product.package_size == p["package_size"]
    ).first()
    if not exists:
        db.add(Product(**p))

db.commit()
print(f"Seeded {len(products)} products from your Pricing Reference sheet")
db.close()