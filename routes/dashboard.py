from flask import Blueprint, render_template
from flask_login import login_required, current_user
from sqlalchemy import func, cast, Date
from datetime import datetime, timedelta, timezone
from models import db, Order, Payment, User, OrderItem, MenuItem

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def index():
    today = datetime.now(timezone.utc).date()
    month_start = today.replace(day=1)

    # --- Today stats ---
    new_orders_today = Order.query.filter(
        cast(Order.created_at, Date) == today,
        Order.status != "cancelled"
    ).count()

    total_orders_today = Order.query.filter(
        cast(Order.created_at, Date) == today
    ).count()

    revenue_today = db.session.query(func.coalesce(func.sum(Order.total_amount), 0)).filter(
        cast(Order.created_at, Date) == today,
        Order.status.in_(["closed", "paid"])
    ).scalar()

    outstanding_today = db.session.query(func.coalesce(func.sum(Order.total_amount), 0)).filter(
        cast(Order.created_at, Date) == today,
        Order.status == "closed"
    ).scalar()

    # --- Month stats ---
    monthly_revenue = db.session.query(func.coalesce(func.sum(Payment.amount), 0)).filter(
        cast(Payment.created_at, Date) >= month_start
    ).scalar()

    total_outstanding = db.session.query(func.coalesce(func.sum(User.current_balance), 0)).filter(
        User.role == "customer"
    ).scalar()

    # --- Recent orders (last 10) ---
    recent_orders = (
        Order.query
        .filter(Order.status != "cancelled")
        .order_by(Order.created_at.desc())
        .limit(10)
        .all()
    )

    # --- Top menu items this month ---
    top_items = (
        db.session.query(
            MenuItem.name,
            func.sum(OrderItem.quantity).label("total_qty"),
            func.sum(OrderItem.quantity * MenuItem.price ).label("total_revenue")
        )
        .join(OrderItem, OrderItem.menu_item_id == MenuItem.id)
        .join(Order, Order.id == OrderItem.order_id)
        .filter(cast(Order.created_at, Date) >= month_start)
        .group_by(MenuItem.name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(5)
        .all()
    )

    # --- High balance customers (top 5) ---
    high_balance_users = (
        User.query
        .filter(User.role == "customer", User.current_balance > 0)
        .order_by(User.current_balance.desc())
        .limit(5)
        .all()
    )

    # --- 7-day order trend ---
    trend = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        count = Order.query.filter(
            cast(Order.created_at, Date) == day,
            Order.status != "cancelled"
        ).count()
        trend.append({"day": day.strftime("%a"), "count": count})

    # --- Recent payments ---
    recent_payments = (
        Payment.query
        .order_by(Payment.created_at.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "dashboard.html",
        new_orders_today=new_orders_today,
        total_orders_today=total_orders_today,
        revenue_today=float(revenue_today),
        outstanding_today=float(outstanding_today),
        monthly_revenue=float(monthly_revenue),
        total_outstanding=float(total_outstanding),
        recent_orders=recent_orders,
        top_items=top_items,
        high_balance_users=high_balance_users,
        trend=trend,
        recent_payments=recent_payments,
    )
