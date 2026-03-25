from shaba_dairy.database import SessionLocal, Base, engine
from shaba_dairy.models.user import User
from shaba_dairy.core.security import hash_password
from shaba_dairy.models import milk, cash, product, user

Base.metadata.create_all(bind=engine)

db = SessionLocal()

# Check if admin already exists
existing = db.query(User).filter(User.username == "admin").first()
if not existing:
    admin = User(
        username="admin",
        hashed_password=hash_password("shaba2024"),
        role="admin"
    )
    staff = User(
        username="staff",
        hashed_password=hash_password("staff1234"),
        role="staff"
    )
    db.add(admin)
    db.add(staff)
    db.commit()
    print("Created admin user: admin / shaba2024")
    print("Created staff user: staff / staff1234")
else:
    print("Admin already exists")

db.close()