from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import db, Payment, User, Order

payments_bp = Blueprint("payments", __name__)

PAYMENT_METHODS = ["mpesa", "bank", "payroll", "cash", "other"]


@payments_bp.route("/payments")
@login_required
def index():
    page = request.args.get("page", 1, type=int)
    payments = Payment.query.order_by(Payment.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    return render_template("payments.html", payments=payments, methods=PAYMENT_METHODS)


@payments_bp.route("/payments/record", methods=["GET", "POST"])
@login_required
def record_payment():
    if request.method == "POST":
        customer_id = request.form.get("customer_id", type=int)
        amount = request.form.get("amount", type=float)
        method = request.form.get("method")
        reference = request.form.get("reference", "").strip()

        if not customer_id or not amount or amount <= 0:
            flash("Invalid payment details.", "error")
            return redirect(url_for("payments.record_payment"))

        customer = User.query.get_or_404(customer_id)

        payment = Payment(
            customer_id=customer_id,
            amount=amount,
            method=method,
            reference=reference,
            recorded_by=current_user.id
        )
        db.session.add(payment)

        # Update balance directly (trigger handles DB-level, but we update ORM too)
        customer.current_balance = max(0.0, float(customer.current_balance) - amount)

        # Mark oldest closed orders as paid
        remaining = amount
        unpaid_orders = Order.query.filter_by(
            customer_id=customer_id, status="closed"
        ).order_by(Order.created_at.asc()).all()

        for order in unpaid_orders:
            if remaining <= 0:
                break
            if remaining >= float(order.total_amount):
                order.status = "paid"
                remaining -= float(order.total_amount)
            else:
                break

        db.session.commit()
        flash(f"Payment of KSh {amount:,.2f} recorded for {customer.full_name}.", "success")
        return redirect(url_for("payments.index"))

    customers = User.query.filter_by(role="customer", is_active=True).order_by(User.full_name).all()
    return render_template("record_payment.html", customers=customers, methods=PAYMENT_METHODS)
