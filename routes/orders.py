from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from datetime import datetime, timezone
from models import db, Order, OrderItem, MenuItem, User

orders_bp = Blueprint("orders", __name__)


@orders_bp.route("/orders")
@login_required
def index():
    page = request.args.get("page", 1, type=int)
    status = request.args.get("status", "")
    search = request.args.get("search", "").strip()

    query = Order.query.order_by(Order.created_at.desc())
    if status:
        query = query.filter(Order.status == status)
    if search:
        query = query.join(User, User.id == Order.customer_id).filter(
            db.or_(User.full_name.ilike(f"%{search}%"), User.user_code.ilike(f"%{search}%"))
        )

    orders = query.paginate(page=page, per_page=20, error_out=False)
    return render_template("orders.html", orders=orders, status=status, search=search)


@orders_bp.route("/orders/new", methods=["GET", "POST"])
@login_required
def new_order():
    if request.method == "POST":
        customer_id = request.form.get("customer_id", type=int)
        notes = request.form.get("notes", "")
        item_ids = request.form.getlist("item_id[]")
        quantities = request.form.getlist("quantity[]")

        customer = User.query.get_or_404(customer_id)

        order = Order(
            customer_id=customer_id,
            cashier_id=current_user.id,
            notes=notes,
            status="open"
        )
        db.session.add(order)
        db.session.flush()

        total = 0.0
        for item_id, qty in zip(item_ids, quantities):
            qty = int(qty)
            if qty <= 0:
                continue
            menu_item = MenuItem.query.get(int(item_id))
            if not menu_item:
                continue
            oi = OrderItem(
                order_id=order.id,
                menu_item_id=menu_item.id,
                quantity=qty,
                unit_price=menu_item.price
            )
            db.session.add(oi)
            total += qty * float(menu_item.price)

        order.total_amount = total
        order.status = "closed"
        order.closed_at = datetime.now(timezone.utc)

        # update customer balance
        customer.current_balance = float(customer.current_balance) + total

        db.session.commit()
        flash(f"Order #{order.id} created for {customer.full_name}. Tab updated.", "success")
        return redirect(url_for("orders.view_order", order_id=order.id))

    customers = User.query.filter_by(role="customer", is_active=True).order_by(User.full_name).all()
    menu_items = MenuItem.query.filter_by(is_available=True).order_by(MenuItem.category, MenuItem.name).all()
    return render_template("new_order.html", customers=customers, menu_items=menu_items)


@orders_bp.route("/orders/<int:order_id>")
@login_required
def view_order(order_id):
    order = Order.query.get_or_404(order_id)
    return render_template("order_detail.html", order=order)


@orders_bp.route("/orders/<int:order_id>/cancel", methods=["POST"])
@login_required
def cancel_order(order_id):
    order = Order.query.get_or_404(order_id)
    if order.status not in ("open", "closed"):
        flash("Cannot cancel this order.", "error")
        return redirect(url_for("orders.view_order", order_id=order_id))
    if order.status == "closed":
        order.customer.current_balance = float(order.customer.current_balance) - float(order.total_amount)
    order.status = "cancelled"
    db.session.commit()
    flash(f"Order #{order.id} cancelled.", "info")
    return redirect(url_for("orders.index"))


@orders_bp.route("/api/customers/search")
@login_required
def search_customers():
    q = request.args.get("q", "").strip()
    users = User.query.filter(
        User.role == "customer",
        User.is_active == True,
        db.or_(User.full_name.ilike(f"%{q}%"), User.user_code.ilike(f"%{q}%"))
    ).limit(10).all()
    return jsonify([{
        "id": u.id,
        "name": u.full_name,
        "code": u.user_code,
        "balance": float(u.current_balance),
        "credit_limit": float(u.credit_limit),
        "available_credit": u.available_credit
    } for u in users])
