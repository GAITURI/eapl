from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import db, User, Institution

users_bp = Blueprint("users", __name__)


@users_bp.route("/users")
@login_required
def index():
    page = request.args.get("page", 1, type=int)
    search = request.args.get("search", "").strip()
    role = request.args.get("role", "")

    query = User.query.order_by(User.full_name)
    if search:
        query = query.filter(
            db.or_(User.full_name.ilike(f"%{search}%"), User.user_code.ilike(f"%{search}%"), User.email.ilike(f"%{search}%"))
        )
    if role:
        query = query.filter(User.role == role)

    users = query.paginate(page=page, per_page=25, error_out=False)
    institutions = Institution.query.all()
    return render_template("users.html", users=users, institutions=institutions, search=search, role=role)


@users_bp.route("/users/add", methods=["GET", "POST"])
@login_required
def add_user():
    institutions = Institution.query.all()
    if request.method == "POST":
        user = User(
            institution_id=request.form.get("institution_id", type=int),
            user_code=request.form.get("user_code", "").strip(),
            full_name=request.form.get("full_name", "").strip(),
            email=request.form.get("email", "").strip().lower(),
            phone=request.form.get("phone", "").strip(),
            role=request.form.get("role", "customer"),
            credit_limit=float(request.form.get("credit_limit", 5000)),
        )
        user.set_password(request.form.get("password", ""))
        db.session.add(user)
        try:
            db.session.commit()
            flash(f"User {user.full_name} added.", "success")
            return redirect(url_for("users.index"))
        except Exception as e:
            db.session.rollback()
            flash(f"Error: {str(e)}", "error")
    return render_template("add_user.html", institutions=institutions)


@users_bp.route("/users/<int:user_id>")
@login_required
def view_user(user_id):
    user = User.query.get_or_404(user_id)
    orders = user.orders_as_customer.order_by(
        __import__("models").Order.created_at.desc()
    ).limit(20).all()
    payments = user.payments.order_by(
        __import__("models").Payment.created_at.desc()
    ).limit(20).all()
    return render_template("user_detail.html", user=user, orders=orders, payments=payments)


@users_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@login_required
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    status = "activated" if user.is_active else "deactivated"
    flash(f"{user.full_name} has been {status}.", "info")
    return redirect(url_for("users.view_user", user_id=user_id))
