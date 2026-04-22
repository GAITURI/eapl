from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager


class Institution(db.Model):
    __tablename__ = "institutions"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # university | company
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    users = db.relationship("User", back_populates="institution", lazy="dynamic")
    menu_items = db.relationship("MenuItem", back_populates="institution", lazy="dynamic")


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"), nullable=True)
    user_code = db.Column(db.String(50), unique=True, nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    role = db.Column(db.String(20), nullable=False, default="customer")
    password_hash = db.Column(db.Text, nullable=False)
    credit_limit = db.Column(db.Numeric(10, 2), default=5000.00)
    current_balance = db.Column(db.Numeric(10, 2), default=0.00)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    institution = db.relationship("Institution", back_populates="users")
    orders_as_customer = db.relationship("Order", foreign_keys="Order.customer_id", back_populates="customer", lazy="dynamic")
    orders_as_cashier = db.relationship("Order", foreign_keys="Order.cashier_id", back_populates="cashier", lazy="dynamic")
    payments = db.relationship("Payment", foreign_keys="Payment.customer_id", back_populates="customer", lazy="dynamic")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def available_credit(self):
        return float(self.credit_limit) - float(self.current_balance)

    @property
    def balance_status(self):
        ratio = float(self.current_balance) / float(self.credit_limit) if float(self.credit_limit) > 0 else 0
        if ratio >= 0.9:
            return "critical"
        elif ratio >= 0.6:
            return "warning"
        return "good"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class MenuItem(db.Model):
    __tablename__ = "menu_items"
    id = db.Column(db.Integer, primary_key=True)
    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"))
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(80))
    price = db.Column(db.Numeric(10, 2), nullable=False)
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    institution = db.relationship("Institution", back_populates="menu_items")
    order_items = db.relationship("OrderItem", back_populates="menu_item")


class Order(db.Model):
    __tablename__ = "orders"
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    cashier_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(db.String(20), default="open")  # open | closed | paid | cancelled
    total_amount = db.Column(db.Numeric(10, 2), default=0.00)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    closed_at = db.Column(db.DateTime(timezone=True))

    customer = db.relationship("User", foreign_keys=[customer_id], back_populates="orders_as_customer")
    cashier = db.relationship("User", foreign_keys=[cashier_id], back_populates="orders_as_cashier")
    items = db.relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

    def recalculate_total(self):
        self.total_amount = sum(item.subtotal for item in self.items)

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items)


class OrderItem(db.Model):
    __tablename__ = "order_items"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    menu_item_id = db.Column(db.Integer, db.ForeignKey("menu_items.id"), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)

    order = db.relationship("Order", back_populates="items")
    menu_item = db.relationship("MenuItem", back_populates="order_items")

    @property
    def subtotal(self):
        return float(self.quantity) * float(self.unit_price)


class Payment(db.Model):
    __tablename__ = "payments"
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    method = db.Column(db.String(30), nullable=False)  # mpesa | bank | payroll | cash | other
    reference = db.Column(db.String(100))
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    customer = db.relationship("User", foreign_keys=[customer_id], back_populates="payments")
    recorder = db.relationship("User", foreign_keys=[recorded_by])


class BillingCycle(db.Model):
    __tablename__ = "billing_cycles"
    id = db.Column(db.Integer, primary_key=True)
    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"))
    cycle_name = db.Column(db.String(100), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    is_closed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    institution = db.relationship("Institution")
