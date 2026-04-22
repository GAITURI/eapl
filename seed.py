"""
Run once to set up your database and create an admin user.
Usage: python seed.py
"""
from app import create_app, db
from models import Institution, User, MenuItem

app = create_app()

with app.app_context():
    db.create_all()
    print("✅ Tables created.")

    # Institutions
    if not Institution.query.first():
        uni = Institution(name="Nairobi University", type="university")
        corp = Institution(name="TechCorp Kenya", type="company")
        db.session.add_all([uni, corp])
        db.session.commit()
        print("✅ Institutions seeded.")
    else:
        uni = Institution.query.first()

    # Admin user
    if not User.query.filter_by(email="admin@eatnow.co.ke").first():
        admin = User(
            institution_id=uni.id,
            user_code="ADMIN-001",
            full_name="System Admin",
            email="admin@eatnow.co.ke",
            phone="+254700000000",
            role="admin",
            credit_limit=0,
        )
        admin.set_password("Admin@1234")
        db.session.add(admin)
        db.session.commit()
        print("✅ Admin user created.")
        print("   Email:    admin@eatnow.co.ke")
        print("   Password: Admin@1234")
    else:
        print("ℹ️  Admin already exists.")

    # Sample cashier
    if not User.query.filter_by(email="cashier@eatnow.co.ke").first():
        cashier = User(
            institution_id=uni.id,
            user_code="CASH-001",
            full_name="Jane Cashier",
            email="cashier@eatnow.co.ke",
            phone="+254711111111",
            role="cashier",
            credit_limit=0,
        )
        cashier.set_password("Cashier@1234")
        db.session.add(cashier)
        db.session.commit()
        print("✅ Cashier created — cashier@eatnow.co.ke / Cashier@1234")

    # Sample menu items
    if not MenuItem.query.first():
        items = [
            MenuItem(institution_id=uni.id, name="Ugali & Beef Stew", category="Main", price=150),
            MenuItem(institution_id=uni.id, name="Chapati & Beans", category="Main", price=100),
            MenuItem(institution_id=uni.id, name="Rice & Chicken", category="Main", price=200),
            MenuItem(institution_id=uni.id, name="Mandazi", category="Snack", price=20),
            MenuItem(institution_id=uni.id, name="Samosa", category="Snack", price=30),
            MenuItem(institution_id=uni.id, name="Chai", category="Drink", price=30),
            MenuItem(institution_id=uni.id, name="Fresh Juice", category="Drink", price=80),
            MenuItem(institution_id=uni.id, name="Water (500ml)", category="Drink", price=50),
            MenuItem(institution_id=uni.id, name="Breakfast Special", category="Breakfast", price=120),
            MenuItem(institution_id=uni.id, name="Eggs & Toast", category="Breakfast", price=90),
        ]
        db.session.add_all(items)
        db.session.commit()
        print(f"✅ {len(items)} menu items seeded.")

    print("\n🚀 Setup complete! Run:  flask run")
