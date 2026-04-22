from flask import Blueprint, render_template, request, make_response
from flask_login import login_required
from sqlalchemy import func, cast, Date
from datetime import datetime, date, timezone
from models import db, Order, OrderItem, Payment, User, MenuItem

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/reports")
@login_required
def index():
    return render_template("reports.html")


@reports_bp.route("/reports/individual")
@login_required
def individual():
    user_id = request.args.get("user_id", type=int)
    start = request.args.get("start", "")
    end = request.args.get("end", "")

    customers = User.query.filter_by(role="customer", is_active=True).order_by(User.full_name).all()
    user = None
    orders = []
    payments = []
    summary = {}

    if user_id:
        user = User.query.get(user_id)
        order_q = Order.query.filter_by(customer_id=user_id).filter(Order.status != "cancelled")
        payment_q = Payment.query.filter_by(customer_id=user_id)

        if start:
            start_dt = datetime.strptime(start, "%Y-%m-%d")
            order_q = order_q.filter(Order.created_at >= start_dt)
            payment_q = payment_q.filter(Payment.created_at >= start_dt)
        if end:
            end_dt = datetime.strptime(end, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            order_q = order_q.filter(Order.created_at <= end_dt)
            payment_q = payment_q.filter(Payment.created_at <= end_dt)

        orders = order_q.order_by(Order.created_at.desc()).all()
        payments = payment_q.order_by(Payment.created_at.desc()).all()

        total_billed = sum(float(o.total_amount) for o in orders)
        total_paid = sum(float(p.amount) for p in payments)
        summary = {
            "total_orders": len(orders),
            "total_billed": total_billed,
            "total_paid": total_paid,
            "net_balance": total_billed - total_paid,
        }

    return render_template(
        "report_individual.html",
        customers=customers,
        user=user,
        orders=orders,
        payments=payments,
        summary=summary,
        start=start,
        end=end,
    )


@reports_bp.route("/reports/overall")
@login_required
def overall():
    start = request.args.get("start", "")
    end = request.args.get("end", "")

    order_q = Order.query.filter(Order.status != "cancelled")
    payment_q = Payment.query

    if start:
        start_dt = datetime.strptime(start, "%Y-%m-%d")
        order_q = order_q.filter(Order.created_at >= start_dt)
        payment_q = payment_q.filter(Payment.created_at >= start_dt)
    if end:
        end_dt = datetime.strptime(end, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
        order_q = order_q.filter(Order.created_at <= end_dt)
        payment_q = payment_q.filter(Payment.created_at <= end_dt)

    orders = order_q.all()
    total_billed = sum(float(o.total_amount) for o in orders)
    total_paid = float(db.session.query(func.coalesce(func.sum(Payment.amount), 0)).scalar())
    total_outstanding = float(db.session.query(func.coalesce(func.sum(User.current_balance), 0)).filter(User.role == "customer").scalar())

    # Top customers by spend
    top_customers = (
        db.session.query(User.full_name, User.user_code, func.sum(Order.total_amount).label("total"))
        .join(Order, Order.customer_id == User.id)
        .filter(Order.status != "cancelled")
        .group_by(User.id, User.full_name, User.user_code)
        .order_by(func.sum(Order.total_amount).desc())
        .limit(10)
        .all()
    )

    # Top menu items
    top_items = (
        db.session.query(MenuItem.name, MenuItem.category, func.sum(OrderItem.quantity).label("qty"), func.sum(OrderItem.subtotal).label("revenue"))
        .join(OrderItem, OrderItem.menu_item_id == MenuItem.id)
        .group_by(MenuItem.id, MenuItem.name, MenuItem.category)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(10)
        .all()
    )

    # Daily trend for the selected/default period
    daily = (
        db.session.query(cast(Order.created_at, Date).label("day"), func.count(Order.id).label("count"), func.sum(Order.total_amount).label("total"))
        .filter(Order.status != "cancelled")
        .group_by(cast(Order.created_at, Date))
        .order_by(cast(Order.created_at, Date))
        .limit(30)
        .all()
    )

    # Payment method breakdown
    method_breakdown = (
        db.session.query(Payment.method, func.sum(Payment.amount).label("total"))
        .group_by(Payment.method)
        .all()
    )

    return render_template(
        "report_overall.html",
        total_billed=total_billed,
        total_paid=total_paid,
        total_outstanding=total_outstanding,
        top_customers=top_customers,
        top_items=top_items,
        daily=daily,
        method_breakdown=method_breakdown,
        start=start,
        end=end,
    )
